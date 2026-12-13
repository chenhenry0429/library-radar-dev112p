"""Read a B handover segment without enabling pickle. Requires NumPy only."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

KEYS = {"timestamps", "frame_ids", "raw_data"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def check_arrays(timestamps, frame_ids, raw_data):
    t, ids, raw = map(np.asarray, (timestamps, frame_ids, raw_data))
    if raw.ndim != 2 or 0 in raw.shape:
        raise ValueError("raw_data must be non-empty 2D: (frames, elements).")
    if raw.dtype.kind not in "iufc" or raw.dtype.hasobject:
        raise ValueError("raw_data must be a numeric integer/float/complex array, not objects.")
    n = raw.shape[0]
    if t.ndim != 1 or len(t) != n or t.dtype != np.dtype("float64"):
        raise ValueError("timestamps must be float64 seconds, 1D, one value per saved frame.")
    if not np.isfinite(t).all() or (t < 0).any() or (np.diff(t) < 0).any():
        raise ValueError("timestamps must be finite, non-negative and non-decreasing.")
    if ids.ndim != 1 or len(ids) != n or ids.dtype.kind not in "iu":
        raise ValueError("frame_ids must be a 1D integer array, one ID per frame.")
    if not np.array_equal(ids, np.arange(n, dtype=np.int64)):
        raise ValueError("frame_ids must be local indices 0..N-1; they are not hardware counters.")
    dt = np.diff(t)
    positive = dt[dt > 0]
    warnings = []
    equal_times = int(np.count_nonzero(dt == 0))
    nonfinite = int(raw.size - np.count_nonzero(np.isfinite(raw)))
    if equal_times:
        warnings.append(f"{equal_times} adjacent timestamp pairs are equal; inspect time resolution/batching.")
    if nonfinite:
        warnings.append(f"{nonfinite} raw elements are NaN/Inf; preserved, not removed.")
    return {
        "frames": n, "elements_per_frame": raw.shape[1], "raw_dtype": raw.dtype.str,
        "timestamp_start_s": float(t[0]), "timestamp_end_s": float(t[-1]),
        "timestamp_span_s": float(t[-1] - t[0]),
        "median_positive_frame_interval_s": float(np.median(positive)) if len(positive) else None,
        "nonfinite_raw_elements": nonfinite, "warnings": warnings,
    }


def load_segment(path, verify_checksum=True):
    path = Path(path)
    if not path.name.endswith("_raw.npz"):
        raise ValueError("Expected a filename ending in _raw.npz.")
    with np.load(path, allow_pickle=False) as z:
        if len(z.files) != 3 or set(z.files) != KEYS:
            raise ValueError("NPZ must contain exactly timestamps, frame_ids and raw_data.")
        arrays = {k: z[k] for k in KEYS}
    stats = check_arrays(**arrays)
    prefix = path.name[:-len("_raw.npz")]
    meta_path = path.with_name(prefix + "_meta.json")
    info_path = path.with_name(prefix + "_info.txt")
    if not meta_path.is_file() or not info_path.is_file():
        raise ValueError("Missing companion _meta.json or _info.txt. Keep the whole segment together.")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta.get("data_source") not in {"real_radar", "simulated_test_only"}:
        raise ValueError("Metadata must identify real_radar or simulated_test_only.")
    if meta.get("timestamp_unit") != "seconds" or not meta.get("timestamp_source") or not meta.get("timestamp_origin"):
        raise ValueError("Missing time unit, source or origin.")
    if meta.get("data_source") == "real_radar":
        if meta["timestamp_source"] not in {"device", "host_receive_measured"}:
            raise ValueError("Real data requires measured device or host-receive timestamps.")
        if not meta.get("data_level") or meta["data_level"] == "unknown":
            raise ValueError("Real data must declare the actual output data level.")
    if meta.get("raw_shape") != list(arrays["raw_data"].shape) or meta.get("raw_dtype") != arrays["raw_data"].dtype.str:
        raise ValueError("Metadata shape/dtype does not match the actual raw array.")
    if meta.get("prefix") != prefix:
        raise ValueError("Metadata prefix does not match the filename.")
    if verify_checksum and meta.get("npz_sha256") != sha256(path):
        raise ValueError("NPZ checksum mismatch: file changed or transfer is incomplete.")
    return arrays, meta, stats


def main():
    p = argparse.ArgumentParser(description="Offline reader: raw NPZ + companion metadata.")
    p.add_argument("file", type=Path)
    args = p.parse_args()
    arrays, meta, stats = load_segment(args.file)
    print("DATA_SOURCE:", meta["data_source"])
    if meta["data_source"] == "simulated_test_only":
        print("*** DEMO ONLY: no radar was connected; not experimental evidence. ***")
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print("scene:", meta["scene"], "node:", meta.get("node_id"), "seat:", meta.get("seat_id"))
    print("time:", meta["timestamp_source"], meta["timestamp_origin"], meta["timestamp_unit"])
    print("raw_data first row, first 8 elements:", arrays["raw_data"][0, :8])
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError) as e:
        print("ERROR:", e, file=sys.stderr)
        raise SystemExit(2)
