"""Verify offline file-transfer hashes using the Python standard library only."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile


def _safe_name(name):
    p = PurePosixPath(name)
    if not name or p.is_absolute() or ".." in p.parts or "\\" in name or ":" in name:
        raise ValueError("Unsafe manifest/archive path.")
    return name


def verify(target):
    target = Path(target)
    if target.is_file():
        with zipfile.ZipFile(target) as z:
            names = z.namelist()
            if len(names) != len(set(names)):
                raise ValueError("Duplicate ZIP entries.")
            for n in names:
                _safe_name(n)
            if "manifest.json" not in names:
                raise ValueError("Missing manifest.json at archive root.")
            manifest = json.loads(z.read("manifest.json").decode("utf-8"))
            entries = manifest.get("files", {})
            if not entries or set(names) != set(entries) | {"manifest.json"}:
                raise ValueError("Archive contains missing or unexpected files.")
            for n, expected in entries.items():
                _safe_name(n)
                h = hashlib.sha256()
                with z.open(n) as f:
                    for block in iter(lambda: f.read(1024 * 1024), b""):
                        h.update(block)
                if h.hexdigest() != expected:
                    raise ValueError("Checksum mismatch: " + n)
    else:
        manifest = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
        entries = manifest.get("files", {})
        if not entries:
            raise ValueError("Empty manifest.")
        root = target.resolve()
        for n, expected in entries.items():
            _safe_name(n)
            path = (root / n).resolve()
            if not path.is_relative_to(root):
                raise ValueError("File resolves outside delivery folder.")
            h = hashlib.sha256()
            with path.open("rb") as f:
                for block in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(block)
            if h.hexdigest() != expected:
                raise ValueError("Checksum mismatch: " + n)
    print("TRANSFER_OK:", len(entries), "files")
    print("DATA_SOURCE:", manifest.get("data_source", "unknown"))
    if manifest.get("data_source") == "simulated_test_only":
        print("*** DEMO ONLY: simulated format-test data, not real radar data. ***")
    return manifest


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("target", nargs="?", default=".")
    try:
        verify(p.parse_args().target)
    except (ValueError, OSError, KeyError, zipfile.BadZipFile) as e:
        print("TRANSFER_FAILED:", e, file=sys.stderr)
        raise SystemExit(2)
