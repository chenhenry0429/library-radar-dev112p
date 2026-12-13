"""Compare single range bins against the existing full-spectrum occupancy score."""

import argparse
import json
from pathlib import Path
import re

import numpy as np

from analyze_dev112p_occupancy import (
    CAPTURES,
    CONTROLS,
    LABELED,
    LOCAL_REFERENCE_S,
    PROJECT,
    REPORT,
    Run,
    choose_threshold,
    empty_reference,
    load_run,
    read_windows,
)
from check_dev112p_capture import read_integer


def load_retest(folder, participant):
    period, groups, complete, start, end, features = read_windows(folder)
    notes = (folder / "采集记录.md").read_text(encoding="utf-8-sig")
    marks = {action: float(seconds) for seconds, action in
             re.findall(r"(?m)^\| (\d+(?:\.\d+)?) \| (.+?) \|[ \t]*$", notes)}
    stable, back, first_far, returned, second_far = [
        marks[event] for event in ("首次坐稳", "后靠到位", "第一次走远", "返回坐稳", "第二次走远")
    ]
    if not LOCAL_REFERENCE_S[1] < stable < back < first_far < returned < second_far < end[-1]:
        raise ValueError(f"Invalid stopwatch event order in {folder}")
    intervals = (
        ("自然坐姿", stable + 2, back - 5),
        ("后靠", back + 2, first_far - 5),
        ("空座", first_far + 2, returned - 5),
        ("返回后坐姿", returned + 2, second_far - 5),
        ("空座", second_far + 2, end[-1] - 2),
    )
    labels = np.full(len(start), "", dtype="<U16")
    for label, lower, upper in intervals:
        mask = (start >= lower) & (end <= upper)
        if not mask.any():
            raise ValueError(f"No complete windows for {label} at {lower:.2f} s in {folder}")
        labels[mask] = label
    return Run(f"{participant} 复测", period, groups, complete, start, end, features, marks, labels)


def standardized_profiles(run, bin_count):
    lower, upper = LOCAL_REFERENCE_S
    opening = (run.start >= lower) & (run.end <= upper)
    if not opening.any():
        raise ValueError(f"No windows for empty-seat reference in {run.name}")
    reference, scale = empty_reference(run.features[opening])
    return ((run.features - reference) / scale).reshape(len(run.start), -1, bin_count)


def eval_mask(run):
    return (run.labels != "") & (run.start >= LOCAL_REFERENCE_S[1])


def threshold_on(training, scores):
    score = np.concatenate([scores[r.name][eval_mask(r)] for r in training])
    occupied = np.concatenate([r.labels[eval_mask(r)] != "空座" for r in training])
    return choose_threshold(score, occupied)


def evaluate(run, scores, threshold):
    mask = eval_mask(run)
    active = scores > threshold
    results = {}
    for label in sorted(set(run.labels[mask])):
        selected = mask & (run.labels == label)
        values = scores[selected]
        occupied = label != "空座"
        results[str(label)] = {
            "windows": int(selected.sum()),
            "errors": int((active[selected] != occupied).sum()),
            "score_min": float(values.min()),
            "score_median": float(np.median(values)),
            "score_max": float(values.max()),
        }
    empty = results.get("空座", {"windows": 0, "errors": 0})
    seated = [stats for label, stats in results.items() if label != "空座"]
    return {
        "false_positives": empty["errors"],
        "empty_windows": empty["windows"],
        "false_negatives": sum(s["errors"] for s in seated),
        "occupied_windows": sum(s["windows"] for s in seated),
        "segments": results,
    }


def balanced_error(metrics):
    false_positives = sum(m["false_positives"] for m in metrics)
    empty = sum(m["empty_windows"] for m in metrics)
    false_negatives = sum(m["false_negatives"] for m in metrics)
    occupied = sum(m["occupied_windows"] for m in metrics)
    return (false_positives / empty + false_negatives / occupied) / 2


def analyze(captures, retests):
    formal = [load_run(captures, person) for person in LABELED]
    controls = [load_run(captures, name) for name in CONTROLS]
    repeated = []
    for index, person in enumerate(LABELED, start=1):
        folder, = retests.glob(f"T01_复测{index:02}_*")
        repeated.append(load_retest(folder, person))
    runs = [*formal, *repeated, *controls]
    config_paths = [next(captures.glob(f"T01_{r.name}_R01_*")) / "FILE_Radar_Config.ini"
                    for r in [*formal, *controls]]
    config_paths.extend(next(retests.glob(f"T01_复测{i:02}_*")) / "FILE_Radar_Config.ini"
                        for i in range(1, len(repeated) + 1))
    config = config_paths[0].read_bytes()
    if any(path.read_bytes() != config for path in config_paths[1:]):
        raise ValueError("Range bins cannot be compared across different capture configurations")
    first_bin = read_integer(config, b"1DFFTOutputStartCol")
    bin_count = read_integer(config, b"1DFFTOutputCols")
    profiles = {r.name: standardized_profiles(r, bin_count) for r in runs}

    # Rank bins using the two formal recordings only. Retest and interference
    # labels are used for evaluation after the preferred bin is fixed.
    candidates = {"全部分箱": slice(None)}
    candidates.update({f"Bin {i + first_bin}": slice(i, i + 1) for i in range(bin_count)})
    result = {}
    for name, columns in candidates.items():
        scores = {run: np.sqrt(np.mean(profile[..., columns] ** 2, axis=(1, 2)))
                  for run, profile in profiles.items()}
        threshold = threshold_on(formal, scores)
        cross = {}
        for i, run in enumerate(formal):
            training = formal[1 - i]
            cutoff = threshold_on([training], scores)
            cross[run.name] = {
                "trained_on": training.name,
                "threshold": cutoff,
                **evaluate(run, scores[run.name], cutoff),
            }
        result[name] = {
            "threshold": threshold,
            "formal_cross_participant": cross,
            "formal_balanced_error": balanced_error(list(cross.values())),
            "retests": {r.name: evaluate(r, scores[r.name], threshold) for r in repeated},
            "controls": {r.name: evaluate(r, scores[r.name], threshold) for r in controls},
        }
    preferred = min(list(candidates)[1:], key=lambda name: result[name]["formal_balanced_error"])
    return {
        "opening_reference_s": LOCAL_REFERENCE_S,
        "calibration_recordings": LABELED,
        "selected_bin_using_formal_only": preferred,
        "participant_note": "The second retest is assigned P04 by the agreed run order.",
        "results": result,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path, default=CAPTURES)
    parser.add_argument("--retests", type=Path, default=PROJECT / "outputs" / "DEV112P_retests")
    parser.add_argument("--out", type=Path, default=REPORT / "距离分箱实验结果.json")
    args = parser.parse_args()
    result = analyze(args.captures, args.retests)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(result["selected_bin_using_formal_only"])
    for name, stats in result["results"].items():
        scores = [f"{stats['formal_balanced_error']:.3f}", f"{stats['threshold']:.3f}"]
        for experiment in ("retests", "controls"):
            for run in stats[experiment].values():
                scores.append(f"{run['false_positives']}/{run['empty_windows']},"
                              f"{run['false_negatives']}/{run['occupied_windows']}")
        print(name, *scores)


if __name__ == "__main__":
    main()
