"""Check the T01 public package using only Python's standard library."""
import hashlib
from pathlib import Path
from zipfile import ZipFile

root = Path(__file__).resolve().parent
outputs = root / "outputs"


def verify():
    lines = (root / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    for line in lines:
        expected, path = line.split("  ", 1)
        file = (root / path).resolve()
        if not file.is_relative_to(root) or hashlib.sha256(file.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Checksum mismatch: {path}")
    with ZipFile(outputs / "T01_Demo答辩包_含视频和台词.zip") as package:
        bad = package.testzip()
        if bad:
            raise ValueError(bad)
        for name in package.namelist():
            source = outputs / name.replace("原版占用回放/", "T01_无雷达彩排/")
            if not source.resolve().is_relative_to(outputs) or source.read_bytes() != package.read(name):
                raise ValueError(f"Package mismatch: {name}")
    print(f"OK: {len(lines)} files and {len(package.namelist())} packed entries")


if __name__ == "__main__":
    verify()
