"""C 的批处理结果仅用于复核，不作为实时帧或个人标定。"""
import csv
from functools import lru_cache
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Lock

from contract import RESULT_COLUMNS, CALIBRATIONS, POSTURES, read_json

C_ROOT = Path(__file__).resolve().parents[1] / "C_cy071210_识别算法"
ENGINE = C_ROOT / "seat-detection"
RECORDINGS = {path.parents[1].name: path for path in sorted(
    (C_ROOT / "outputs/posture-v01").glob("*/handoff/*_result.csv"))}
RUN_LOCK = Lock()


def read_review(path):
    algorithm = read_json(path.with_name(path.name.replace("_result.csv", "_algorithm.json")))
    if algorithm["capabilities"].get("posture") is not True:
        raise ValueError("录制未启用 M2")
    frames = []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != RESULT_COLUMNS:
            raise ValueError("M2 表头不匹配")
        for row in reader:
            t = float(row["timestamp"])
            pose, cal = row["posture"], row["calibration_status"]
            if (int(row["frame_id"]) != len(frames) or not math.isfinite(t) or t < 0
                    or (frames and t <= frames[-1]["time"]) or pose not in POSTURES
                    or cal not in CALIBRATIONS or (pose in {"reference", "forward", "backward"}
                    and (cal != "valid" or row["presence"] != "1" or row["quality"] != "ok"))):
                raise ValueError("M2 帧无效")
            frames.append(dict(time=t, pose=pose, calibration=cal))
    if not frames:
        raise ValueError("M2 录制为空")
    return dict(version=algorithm["algorithm_version"], frames=frames)


@lru_cache(maxsize=1)
def run_p01():
    rid = RECORDINGS["t01-p01"].name.removesuffix("_result.csv")
    with TemporaryDirectory() as directory:
        subprocess.run([
            sys.executable, str(ENGINE / "detect.py"), "--algorithm", "M1",
            "--recording", str(ENGINE / "examples/real" / (rid + "_raw.npz")),
            "--config", str(ENGINE / "config/M1_dev112p_v0.2.json"),
            "--posture-config", str(ENGINE / "config/M2_posture_v0.1.json"),
            "--out", directory, "--strict",
        ], check=True, timeout=45, stdout=subprocess.DEVNULL)
        return read_review(Path(directory) / (rid + "_result.csv"))


def review(name):
    if name == "t01-p01":
        with RUN_LOCK:
            return run_p01()
    return read_review(RECORDINGS[name])


@lru_cache(maxsize=12)
def stream_counts(name):
    rid = RECORDINGS[name].name.removesuffix("_result.csv")
    with TemporaryDirectory() as directory:
        subprocess.run([
            sys.executable, str(ENGINE / "tools/live_seat.py"),
            "--replay", str(ENGINE / "examples/real" / (rid + "_raw.npz")),
            "--config", str(ENGINE / "config/M1_dev112p_v0.2.json"),
            "--region-params", str(ENGINE / "config/region_params_v0.1.json"),
            "--out", directory,
        ], check=True, timeout=45, stdout=subprocess.DEVNULL)
        return read_json(Path(directory) / (rid + "_session.json"))["m2_counts"]


def summary(name):
    result = review(name)
    with RUN_LOCK:
        counts = stream_counts(name)
    frames = result["frames"]
    if sum(counts.values()) != len(frames):
        raise ValueError("逐帧计算与复核包长度不同")
    valid = sum(frame["calibration"] == "valid" for frame in frames)
    return dict(posture_mode="disabled", source_kind="review", version=result["version"],
                frame_count=len(frames), valid_calibration_frames=valid, m2_counts=counts,
                reason=("通过旧版标定检查，但三类坐姿仍有重叠，不能据此判断实时方向。"
                        if valid else "本录制没有通过 M2 标定检查的帧，无法判断方向。"))
