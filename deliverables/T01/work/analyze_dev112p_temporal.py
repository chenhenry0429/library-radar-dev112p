"""Evaluate frame-to-frame radar features on recorded T01 trials."""

import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from analyze_dev112p_occupancy import (
    CAPTURES,
    CONTROLS,
    FRAMES_PER_WINDOW,
    LABELED,
    LOCAL_REFERENCE_S,
    PROJECT,
    REPORT,
    Run,
    empty_reference,
    load_run,
    power_profile,
    read_frames,
    read_windows,
)
from analyze_dev112p_range_bins import balanced_error, evaluate, load_retest, threshold_on
from check_dev112p_capture import read_integer


STATIC_FILE = REPORT / "距离分箱实验结果.json"
RETESTS = PROJECT / "outputs" / "DEV112P_retests"
EMPTY = "空座"


def frame_statistics(samples):
    """Keep TX chirp parity separate when forming a complex mean."""
    power = power_profile(samples)
    mean_iq = samples.mean(axis=2).reshape(-1, 2)
    return np.column_stack((power, mean_iq))


def window_features(folder, run):
    period, groups, indices, stats = read_frames(folder, profile_builder=frame_statistics)
    window_count = run.features.shape[0]
    usable = window_count * FRAMES_PER_WINDOW
    frame_starts = indices[:usable:FRAMES_PER_WINDOW] * period
    if groups != run.groups or not np.array_equal(frame_starts, run.start):
        raise ValueError(f"Frames disagree with the saved window layout for {run.name}")
    stats = stats[:usable].reshape(window_count, FRAMES_PER_WINDOW, -1, 3)
    power_steps = np.diff(stats[..., 0], axis=1)
    iq_steps = np.diff(stats[..., 1:], axis=1)
    return {
        "功率帧间变化": np.log1p(np.mean(power_steps ** 2, axis=1)),
        "复数 I/Q 帧间变化": np.log1p(np.mean(np.sum(iq_steps ** 2, axis=-1), axis=1)),
    }


def temporal_scores(run, features, bin_count, first_bin, *, by_bin=False):
    low, high = LOCAL_REFERENCE_S
    opening = (run.start >= low) & (run.end <= high)
    if not opening.any():
        raise ValueError(f"No opening reference windows for {run.name}")
    reference, scale = empty_reference(features[opening])
    # Positive deviation indicates more frame-to-frame variation than at start.
    excess = np.maximum((features - reference) / scale, 0)
    energy = excess ** 2
    aggregate = np.sqrt(np.mean(energy, axis=1))
    if not by_bin:
        return aggregate, {}
    # Range-bin columns are contiguous inside each chip/RX/chirp-parity channel.
    isolated = np.sqrt(energy.reshape(len(run.start), -1, bin_count).mean(axis=1))
    return aggregate, {f"I/Q Bin {first_bin + column}": isolated[:, column]
                       for column in range(bin_count)}


def range_scores(run, bin_count, bin2_column):
    low, high = LOCAL_REFERENCE_S
    opening = (run.start >= low) & (run.end <= high)
    reference, scale = empty_reference(run.features[opening])
    residual = ((run.features - reference) / scale).reshape(len(run.start), -1, bin_count)
    return {
        "全部分箱强度": np.sqrt(np.mean(residual ** 2, axis=(1, 2))),
        "Bin 2 强度": np.sqrt(np.mean(residual[..., bin2_column] ** 2, axis=1)),
    }


def load_chair(folder):
    period, groups, complete, start, end, features = read_windows(folder)
    previous = json.loads((folder / "空椅移位回放.json").read_text(encoding="utf-8"))
    labels = np.full(len(start), "", dtype="<U16")
    masks = {}
    for name, segment in previous["segments"].items():
        if name == "开场原位空座":
            continue
        low, high = segment["interval_s"]
        mask = (start >= low) & (end <= high)
        if int(mask.sum()) != segment["windows"]:
            raise ValueError(f"Chair test label mismatch for {name}")
        masks[name] = mask
        labels[mask] = "自然坐姿" if name == "自然坐姿" else EMPTY
    return Run("空椅移位", period, groups, complete, start, end, features,
               previous["timestamps_s"], labels), masks


def analyze(*, by_bin=False):
    formal = [load_run(CAPTURES, person) for person in LABELED]
    controls = [load_run(CAPTURES, name) for name in CONTROLS]
    sources = {run.name: next(CAPTURES.glob(f"T01_{run.name}_R01_*"))
               for run in [*formal, *controls]}
    retests = []
    for index, person in enumerate(LABELED, start=1):
        folder, = RETESTS.glob(f"T01_复测{index:02}_*")
        run = load_retest(folder, person)
        retests.append(run)
        sources[run.name] = folder
    folder, = RETESTS.glob("T01_空椅移位_R01_*")
    chair, chair_masks = load_chair(folder)
    sources[chair.name] = folder
    all_runs = [*formal, *retests, *controls, chair]
    config = (sources[formal[0].name] / "FILE_Radar_Config.ini").read_bytes()
    if any((folder / "FILE_Radar_Config.ini").read_bytes() != config
           for folder in sources.values()):
        raise ValueError("Expected the same acquisition configuration for all trials")
    bin_count = read_integer(config, b"1DFFTOutputCols")
    first_bin = read_integer(config, b"1DFFTOutputStartCol")
    bin2_column = 2 - first_bin
    if not 0 <= bin2_column < bin_count:
        raise ValueError("Capture configuration does not save Bin 2")
    scores = {}
    for run in all_runs:
        for method, values in range_scores(run, bin_count, bin2_column).items():
            scores.setdefault(method, {})[run.name] = values
        for method, values in window_features(sources[run.name], run).items():
            aggregate, isolated = temporal_scores(
                run, values, bin_count, first_bin,
                by_bin=by_bin and method == "复数 I/Q 帧间变化",
            )
            scores.setdefault(method, {})[run.name] = aggregate
            for name, score in isolated.items():
                scores.setdefault(name, {})[run.name] = score

    baseline = json.loads(STATIC_FILE.read_text(encoding="utf-8"))["results"]
    results = {}
    for method, values in scores.items():
        cutoff = threshold_on(formal, values)
        if method in ("全部分箱强度", "Bin 2 强度"):
            key = "全部分箱" if method == "全部分箱强度" else "Bin 2"
            if not np.isclose(cutoff, baseline[key]["threshold"]):
                raise ValueError(f"Baseline cutoff mismatch for {method}")
        results[method] = {
            "threshold": cutoff,
            "retests": {run.name: evaluate(run, values[run.name], cutoff) for run in retests},
            "interference": {run.name: evaluate(run, values[run.name], cutoff) for run in controls},
            "chair": evaluate(chair, values[chair.name], cutoff),
            "chair_by_section": {
                name: evaluate(replace(chair, labels=np.where(mask, chair.labels, "")),
                               values[chair.name], cutoff)
                for name, mask in chair_masks.items()
            },
        }
        if by_bin:
            cross = {}
            for index, run in enumerate(formal):
                training = formal[1 - index]
                threshold = threshold_on([training], values)
                cross[run.name] = {
                    "trained_on": training.name,
                    "threshold": threshold,
                    **evaluate(run, values[run.name], threshold),
                }
            results[method]["formal_cross_participant"] = cross
            results[method]["formal_balanced_error"] = balanced_error(list(cross.values()))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--by-bin", action="store_true", help="also evaluate I/Q variation by range bin")
    args = parser.parse_args()
    results = analyze(by_bin=args.by_bin)
    data = {
        "threshold_training_recordings": LABELED,
        "opening_reference_s": LOCAL_REFERENCE_S,
        "frames_per_window": FRAMES_PER_WINDOW,
        "second_retest_assigned_P04_by_run_order": True,
        "results": results,
    }
    output_name = "IQ分箱回放结果.json" if args.by_bin else "帧间变化回放结果.json"
    out = args.out or REPORT / output_name
    if args.by_bin:
        candidates = [name for name in results if name.startswith("I/Q Bin ")]
        selected = min(candidates, key=lambda name: results[name]["formal_balanced_error"])
        data["selected_iq_bin_using_formal_only"] = selected
        print(f"Best I/Q bin on formal recordings: {selected}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for method, result in results.items():
        print(method, f"threshold={result['threshold']:.4f}")
        groups = {**result["retests"], **result["interference"], "空椅移位": result["chair"]}
        for name, stats in groups.items():
            print(f"  {name}: FP {stats['false_positives']}/{stats['empty_windows']}, "
                  f"FN {stats['false_negatives']}/{stats['occupied_windows']}")


if __name__ == "__main__":
    main()
