"""Compare annotated, stable DEV112P posture intervals on held-out cycles."""

import argparse
import json
from pathlib import Path

import numpy as np


POSES = ("reference", "forward", "backward")


def clock_alignment(marker_file):
    markers = json.loads(marker_file.read_text(encoding="utf-8"))["markers"]
    if len(markers) < 3:
        raise ValueError("Provide first and last sync markers plus at least one independent check marker")
    nominal = np.array([mark["nominal_time_s"] for mark in markers], dtype=float)
    stopwatch = np.array([mark["stopwatch_s"] for mark in markers], dtype=float)
    if not (np.isfinite(nominal).all() and np.isfinite(stopwatch).all()
            and (np.diff(nominal) > 0).all() and (np.diff(stopwatch) > 0).all()):
        raise ValueError("Sync marker times must be finite and increasing in both clocks")
    scale = (stopwatch[-1] - stopwatch[0]) / (nominal[-1] - nominal[0])
    offset = stopwatch[0] - nominal[0] * scale
    residuals = stopwatch[1:-1] - (nominal[1:-1] * scale + offset)
    if np.max(np.abs(residuals)) > 0.2 + 1e-9:
        raise ValueError(f"Independent sync marker residual exceeds ±0.2 s: {residuals.tolist()}")
    return offset, scale, residuals.tolist()


def window_features(recording, offset_s, clock_scale=1.0):
    fields = json.loads((recording / "field_annotations.json").read_text(encoding="utf-8"))
    windows = fields["stable_windows"]
    with np.load(recording / "raw.npz", allow_pickle=False) as data:
        complete = data["valid_chirps"].all(axis=(1, 2, 3))
        raw = data["raw_data"][complete].astype(np.float32)
        times = data["nominal_time_s"][complete] * clock_scale + offset_s

    iq = raw[..., 0] + 1j * raw[..., 1]
    frames, chips, receivers, chirps, bins = iq.shape
    if chirps % 2 or bins < 3:
        raise ValueError("Expected an even chirp count and at least three range bins")
    profile = iq.reshape(frames, chips, receivers, chirps // 2, 2, bins).mean(axis=3)
    amplitude = np.abs(profile)
    non_leakage = amplitude[..., 1:]
    centroid = (non_leakage * np.arange(1, bins)).sum(axis=-1) / np.maximum(
        non_leakage.sum(axis=-1), 1e-6
    )
    log_profile = np.log((non_leakage + 1) / (amplitude[..., :1] + 1))
    phase_product = profile[..., 1:3] * profile[..., :1].conj()
    relative_phase = phase_product / np.maximum(np.abs(phase_product), 1e-6)
    features = {
        "range_centroid": centroid,
        "bin1_level": log_profile[..., 0],
        "range_level": log_profile,
        "bin1_2_phase": np.stack([relative_phase.real, relative_phase.imag], axis=-1),
    }
    meta = json.loads((recording / "meta.json").read_text(encoding="utf-8"))
    bin_coordinates = np.asarray(meta["axis_coordinates"]["range_fft_bin"])
    mask = np.isin(bin_coordinates, (2, 3, 4))
    if np.count_nonzero(mask) == 3:
        roi_amplitude = amplitude[..., mask]
        features["bin2_4_centroid"] = (roi_amplitude * bin_coordinates[mask]).sum(axis=-1) / np.maximum(
            roi_amplitude.sum(axis=-1), 1e-6
        )

    labels = []
    cycles = []
    counts = []
    rows = {name: [] for name in features}
    for index, window in enumerate(windows):
        selected = (times >= window["start_s"] + 2) & (times < window["end_s"] - 2)
        if np.count_nonzero(selected) < 15:
            raise ValueError(f"Window {index + 1} has fewer than 15 complete interior frames")
        labels.append(window["pose"])
        cycles.append(window.get("cycle", index // 4 + 1))
        counts.append(int(selected.sum()))
        for name, matrix in features.items():
            rows[name].append(np.median(matrix[selected], axis=0).ravel())

    if set(labels) != set(POSES) or len(set(cycles)) < 3:
        raise ValueError("Need at least three annotated cycles with all three posture labels")
    return np.asarray(labels), np.asarray(cycles), counts, {
        name: np.vstack(values) for name, values in rows.items()
    }


def classify(train, train_labels, test):
    scale = train.std(axis=0)
    positive_scale = scale[scale > 0]
    floor = max(float(np.median(positive_scale)) * 0.2, 1e-6) if len(positive_scale) else 1e-6
    scale = np.maximum(scale, floor)
    means = np.asarray([train[train_labels == pose].mean(axis=0) for pose in POSES])
    distance = np.mean(((test[:, None, :] - means[None, :, :]) / scale) ** 2, axis=2)
    return np.asarray(POSES)[distance.argmin(axis=1)]


def evaluate(recording, offset_s, clock_scale=1.0, feature=None):
    labels, cycles, counts, features = window_features(recording, offset_s, clock_scale)
    if feature is not None:
        if feature not in features:
            raise ValueError(f"Required feature {feature} is unavailable in this recording")
        features = {feature: features[feature]}
    scores = {}
    for name, matrix in features.items():
        prediction = labels.copy()
        for cycle in sorted(set(cycles)):
            held_out = cycles == cycle
            if set(labels[~held_out]) != set(POSES):
                raise ValueError(f"Cycle {cycle} leaves a missing posture in its training split")
            prediction[held_out] = classify(matrix[~held_out], labels[~held_out], matrix[held_out])
        scores[name] = {
            "correct": int((prediction == labels).sum()),
            "by_pose": {
                pose: [int(((labels == pose) & (prediction == pose)).sum()), int((labels == pose).sum())]
                for pose in POSES
            },
            "prediction": prediction.tolist(),
        }
    return {
        "assumed_stopwatch_minus_nominal_s": offset_s,
        "stopwatch_seconds_per_nominal_second": clock_scale,
        "stable_windows": len(labels),
        "interior_frames_by_window": counts,
        "labels": labels.tolist(),
        "scores": scores,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    sync = parser.add_mutually_exclusive_group()
    sync.add_argument("--offset", type=float, nargs="+")
    sync.add_argument("--sync-markers", type=Path, help="JSON with matching stopwatch_s and nominal_time_s marks")
    parser.add_argument("--feature", choices=("bin2_4_centroid",))
    args = parser.parse_args()
    if args.sync_markers:
        try:
            offset, scale, residuals = clock_alignment(args.sync_markers)
        except ValueError as error:
            parser.error(str(error))
        result = evaluate(args.recording, offset, scale, args.feature)
        result["independent_marker_residuals_s"] = residuals
        print(json.dumps(result, indent=2))
    else:
        offsets = args.offset if args.offset is not None else [-1, 0, 1]
        print(json.dumps([evaluate(args.recording, value, feature=args.feature) for value in offsets], indent=2))
