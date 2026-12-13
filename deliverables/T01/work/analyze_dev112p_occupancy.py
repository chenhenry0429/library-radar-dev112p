"""Replay the six T01 recordings and evaluate a calibrated occupancy baseline."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import struct

import numpy as np

from check_dev112p_capture import read_integer


PROJECT = Path(__file__).resolve().parent.parent
CAPTURES = PROJECT / "outputs" / "DEV112P_formal"
REPORT = PROJECT / "outputs" / "DEV112P_offline"
RUN_IDS = ("P01", "P02", "P03", "P04", "邻座活动", "过道走动")
LABELED = ("P02", "P04")
CONTROLS = ("邻座活动", "过道走动")
FRAMES_PER_WINDOW = 5
MIN_SCALE_DB = 1.0
LOCAL_REFERENCE_S = (2.0, 12.0)


@dataclass
class Run:
    name: str
    period: float
    groups: int
    complete: int
    start: np.ndarray
    end: np.ndarray
    features: np.ndarray
    marks: dict[str, float]
    labels: np.ndarray


def power_profile(samples):
    power = np.mean(np.sum(samples ** 2, axis=-1), axis=2)
    return (10 * np.log10(1 + power)).ravel()


def read_frames(folder, *, profile_builder=power_profile):
    config = (folder / "FILE_Radar_Config.ini").read_bytes()
    if not re.search(rb"(?mi)^DataType\s*=\s*1dfft[ \t]*\r?$", config):
        raise ValueError(f"Expected 1DFFT data in {folder}")
    bins = read_integer(config, b"1DFFTOutputCols")
    chirps = read_integer(config, b"ChirpsPerFrame")
    chips = read_integer(config, b"ChipCount")
    period = read_integer(config, b"FrameTimeUS") / 1_000_000
    if chirps % 2 or not period:
        raise ValueError("Expected even chirp count and positive frame period")
    words = struct.Struct(f">{bins * 2}h")
    signal = np.empty((chips, 2, chirps, bins * 2), dtype=np.int16)
    seen = set()
    frame_number = None
    group_sizes = []
    indices, profiles = [], []

    def finish_group():
        group_index = len(group_sizes)
        group_sizes.append(len(seen))
        if len(seen) == chips * 2 * chirps:
            # Separate odd/even chirps with TX polling enabled. Pool powers
            # within each group without assuming a TX antenna ordering.
            samples = signal.astype(np.float64).reshape(chips, 2, chirps // 2, 2, bins, 2)
            profiles.append(profile_builder(samples))
            indices.append(group_index)

    data = (folder / "RadarData_1.dat").read_bytes()
    offset = 0
    while offset < len(data):
        if data[offset:offset + 4] != b"ICLH" or offset + 12 > len(data):
            raise ValueError(f"Invalid wrapper at byte {offset}")
        size = int.from_bytes(data[offset + 4:offset + 6], "little")
        kind = data[offset + 6]
        start = offset + 8
        end = start + size
        if data[end:end + 4] != b"ICLT":
            raise ValueError(f"Invalid wrapper tail at byte {end}")
        offset = end + 4
        if kind != 0:
            continue
        if size != words.size + 8 or data[start] != 0xAA or data[end - 1] != 0x55:
            raise ValueError(f"Invalid FFT packet at byte {start}")
        tag, high, low = data[start + 1:start + 4]
        if ((tag >> 4) & 7) != 3 or ((high & 7) << 8) + low != bins + 1:
            raise ValueError(f"Invalid FFT header at byte {start}")
        iq = words.unpack_from(data, start + 4)
        if (sum(iq) & 0xFFFF) != int.from_bytes(data[end - 4:end - 2], "big"):
            raise ValueError(f"Checksum mismatch at byte {start}")
        counter, chip = data[end - 2] >> 4, data[end - 2] & 3
        rx = tag >> 7
        chirp = (((high >> 3) & 1) << 8) | ((tag & 15) << 4) | (high >> 4)
        if frame_number is not None and counter != frame_number:
            if (counter - frame_number) % 16 != 1:
                raise ValueError(f"Non-consecutive frame counter at byte {start}")
            finish_group()
            seen.clear()
        frame_number = counter
        key = (chip, rx, chirp)
        if chip >= chips or chirp >= chirps or key in seen:
            raise ValueError(f"Invalid or duplicated sample position at byte {start}")
        signal[key] = iq
        seen.add(key)
    if seen:
        finish_group()
    if not indices or np.any(np.diff(indices) != 1):
        raise ValueError(f"Missing complete groups inside recording {folder}")
    return period, len(group_sizes), np.array(indices), np.stack(profiles)


def read_windows(folder):
    period, groups, indices, profiles = read_frames(folder)
    window_count = len(indices) // FRAMES_PER_WINDOW
    count = window_count * FRAMES_PER_WINDOW
    if not count:
        raise ValueError(f"No complete windows in {folder}")
    start = indices[:count:FRAMES_PER_WINDOW] * period
    end = (indices[FRAMES_PER_WINDOW - 1:count:FRAMES_PER_WINDOW] + 1) * period
    features = np.median(profiles[:count].reshape(window_count, FRAMES_PER_WINDOW, -1), axis=1)
    return period, groups, len(indices), start, end, features


def load_run(root, name):
    folder, = root.glob(f"T01_{name}_R01_*")
    period, groups, complete, start, end, features = read_windows(folder)
    notes = (folder / "采集记录.md").read_text(encoding="utf-8-sig")
    marks = {action: float(second) for second, action in
             re.findall(r"(?m)^\| (\d+(?:\.\d+)?) \| (.+?) \|[ \t]*$", notes)}
    labels = np.full(len(start), "", dtype="<U16")
    if name in LABELED:
        # Only use intervals anchored by actual stopwatch events. The initial
        # sit-down approach is not marked, so it is omitted from scoring.
        stable, forward, upright, back, leave, seated_again = [
            marks[key] for key in ("坐稳", "前倾到位", "回正", "后靠到位", "离座", "返回坐稳")
        ]
        intervals = [
            ("自然坐姿", stable + 2, forward - 2),
            ("前倾", forward + 2, upright - 2),
            ("后靠", back + 2, leave - 2),
            ("空座", leave + 2, seated_again - 3),
            ("返回后坐姿", seated_again + 2, end[-1] - 2),
        ]
        for label, lower, upper in intervals:
            labels[(start >= lower) & (end <= upper)] = label
    elif name in CONTROLS:
        if "组员确认，本轮 T01 目标座全程空着" not in notes:
            raise ValueError(f"Missing confirmation of the empty target seat in {folder}")
        labels[:] = "空座"
    return Run(name, period, groups, complete, start, end, features, marks, labels)


def occupancy_score(features, reference, scale):
    return np.sqrt(np.mean(((features - reference) / scale) ** 2, axis=-1))


def empty_reference(empty_features):
    reference = np.median(empty_features, axis=0)
    mad = np.median(np.abs(empty_features - reference), axis=0)
    scale = np.maximum(MIN_SCALE_DB, 1.4826 * mad)
    return reference, scale


def choose_threshold(scores, occupied):
    unique = np.unique(scores)
    thresholds = np.r_[np.nextafter(unique[0], -np.inf),
                       (unique[:-1] + unique[1:]) / 2, unique[-1]]
    predictions = scores[None, :] > thresholds[:, None]
    misses = np.count_nonzero(~predictions[:, occupied], axis=1)
    false_alarms = np.count_nonzero(predictions[:, ~occupied], axis=1)
    # Balanced error with exact integer arithmetic. Break ties in favor of
    # fewer empty-seat false alarms and then the widest calibration margin.
    loss = misses * int((~occupied).sum()) + false_alarms * int(occupied.sum())
    margin = np.min(np.abs(thresholds[:, None] - scores), axis=1)
    best = np.lexsort((-margin, false_alarms, loss))[0]
    return float(thresholds[best])


def threshold_for_runs(runs, scores_by_name):
    scores = np.concatenate([scores_by_name[r.name][r.labels != ""] for r in runs])
    occupied = np.concatenate([r.labels[r.labels != ""] != "空座" for r in runs])
    return choose_threshold(scores, occupied)


def fixed_reference_scores(calibration_runs, replay_runs):
    empty = np.concatenate([r.features[r.labels == "空座"] for r in calibration_runs])
    reference = empty_reference(empty)
    return {r.name: occupancy_score(r.features, *reference) for r in replay_runs}


def local_reference_scores(run):
    lower, upper = LOCAL_REFERENCE_S
    mask = (run.start >= lower) & (run.end <= upper)
    if not np.any(mask):
        raise ValueError(f"No windows in the opening calibration interval for {run.name}")
    return occupancy_score(run.features, *empty_reference(run.features[mask]))


def consecutive_alarms(run, active, scores):
    edges = np.flatnonzero(np.diff(np.r_[False, active, False]))
    return [
        {"start_s": float(run.start[a]), "end_s": float(run.end[b - 1]),
         "windows": int(b - a), "peak_score": float(scores[a:b].max())}
        for a, b in edges.reshape(-1, 2)
    ]


def replay(run, scores, threshold, evaluation_start_s=0):
    evaluated_labels = np.where(run.start >= evaluation_start_s, run.labels, "")
    predicted = scores > threshold
    segments = {}
    for label in sorted(set(evaluated_labels) - {""}):
        mask = evaluated_labels == label
        segments[label] = {
            "windows": int(mask.sum()),
            "predicted_occupied": int(predicted[mask].sum()),
            "score_min": float(scores[mask].min()),
            "score_median": float(np.median(scores[mask])),
            "score_max": float(scores[mask].max()),
        }
    return {
        "name": run.name, "frame_period_s": run.period,
        "frame_groups": run.groups, "complete_groups": run.complete,
        "windows": len(scores), "start_s": float(run.start[0]),
        "end_s": float(run.end[-1]),
        "events_s": run.marks,
        "threshold": threshold, "evaluation_start_s": evaluation_start_s,
        "segments": segments,
        "empty_alarms": consecutive_alarms(run, predicted & (evaluated_labels == "空座"), scores),
        "window_scores": [
            {"start_s": float(a), "end_s": float(b), "score": float(s),
             "predicted_occupied": bool(p), "label": label or None}
            for a, b, s, p, label in zip(run.start, run.end, scores, predicted, evaluated_labels)
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path, default=CAPTURES)
    parser.add_argument("--out", type=Path, default=REPORT)
    args = parser.parse_args()
    runs = {name: load_run(args.captures, name) for name in RUN_IDS}
    training = [runs[name] for name in LABELED]
    fixed_folds, local_folds = {}, {}
    local_runs = {name: runs[name] for name in (*LABELED, *CONTROLS)}
    local_scores = {name: local_reference_scores(run) for name, run in local_runs.items()}
    local_eval_start = LOCAL_REFERENCE_S[1]
    for calibration, test in (training, training[::-1]):
        fixed_scores = fixed_reference_scores([calibration], [calibration, test])
        fixed_cutoff = threshold_for_runs([calibration], fixed_scores)
        local_cutoff = threshold_for_runs([calibration], local_scores)
        fixed_folds[test.name] = {"calibrated_on": calibration.name,
                                 **replay(test, fixed_scores[test.name], fixed_cutoff)}
        local_folds[test.name] = {"calibrated_on": calibration.name,
                                 **replay(test, local_scores[test.name], local_cutoff,
                                          local_eval_start)}
    fixed_scores = fixed_reference_scores(training, runs.values())
    fixed_cutoff = threshold_for_runs(training, fixed_scores)
    local_cutoff = threshold_for_runs(training, local_scores)
    result = {
        "frames_per_window": FRAMES_PER_WINDOW,
        "min_scale_db": MIN_SCALE_DB,
        "calibrated_on": list(LABELED),
        "fixed_reference": {
            "cross_participant": fixed_folds,
            "threshold": fixed_cutoff,
            "replays": {name: replay(run, fixed_scores[name], fixed_cutoff)
                        for name, run in runs.items()},
        },
        "local_reference": {
            "calibration_interval_s": LOCAL_REFERENCE_S,
            "cross_participant": local_folds,
            "threshold": local_cutoff,
            "replays": {name: replay(run, local_scores[name], local_cutoff, local_eval_start)
                        for name, run in local_runs.items()},
        },
    }
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / "占座回放结果.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for method in ("fixed_reference", "local_reference"):
        analysis = result[method]
        print(method, "joint threshold", analysis["threshold"])
        for name, entry in analysis["cross_participant"].items():
            totals = {label: (stats["predicted_occupied"], stats["windows"])
                      for label, stats in entry["segments"].items()}
            print(name, "held out", entry["threshold"], totals)
        for name in CONTROLS:
            entry = analysis["replays"][name]
            print(name, entry["segments"], entry["empty_alarms"])


if __name__ == "__main__":
    main()
