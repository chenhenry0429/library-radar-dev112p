"""Assemble all unique T01 test sessions into a verified handover bundle."""

import json
from dataclasses import dataclass
from pathlib import Path
import zipfile

from export_dev112p_p01 import ROOT, export_recording, sha256


OUTPUTS = ROOT / "outputs"
DESTINATION = OUTPUTS / "DEV112P_handover"
BUNDLE = "DEV112P_T01_test_data"


@dataclass(frozen=True)
class Trial:
    code: str
    group: str
    source: Path
    description: str
    subject: str | None = None
    extra_note: str = ""


def resolve_one(group, pattern):
    match, = (OUTPUTS / group).glob(pattern)
    return match


def trials():
    for subject in ("P01", "P02", "P03", "P04"):
        yield Trial(f"T01_{subject}_R01", "formal",
                    resolve_one("DEV112P_formal", f"T01_{subject}_R01_*"),
                    f"{subject} 正式坐姿流程", subject)
    for code, label in (("neighbor", "邻座活动"), ("aisle", "过道走动")):
        yield Trial(f"T01_{code}_R01", "formal",
                    resolve_one("DEV112P_formal", f"T01_{label}_R01_*"),
                    f"{label}，目标座全程空着")
    for index, subject in enumerate(("P02", "P04"), 1):
        yield Trial(f"T01_{subject}_retest", "retests",
                    resolve_one("DEV112P_retests", f"T01_复测{index:02}_*"),
                    f"{subject} 短复测", subject)
    yield Trial("T01_chair_shift", "retests",
                resolve_one("DEV112P_retests", "T01_空椅移位_R01_*"), "空椅移位对照")
    for code, folder, label, note in (
        ("pilot_01", "2026_11_12_17_13_06", "首次非正式试采", "文件写入跨度约 67 秒。"),
        ("short_01", "2026_11_12_21_46_14", "复测前短录制（有缺帧）",
         "文件写入跨度约 22 秒。帧计数检测到一次跳号。有 4 个不完整帧组和 8 字节未解码内容。"),
        ("short_02", "2026_11_17_10_14_23", "空椅对照前短录制", "文件写入跨度约 10 秒。"),
    ):
        yield Trial(code, "pilot", OUTPUTS / "DEV112P_首次试采" / folder, label, extra_note=note)


def pack():
    work = DESTINATION / BUNDLE
    archive = DESTINATION / f"{BUNDLE}.zip"
    if archive.exists():
        raise FileExistsError(f"Handover archive already exists: {archive}")
    work.mkdir(parents=True, exist_ok=True)
    inputs = set()
    rows = []
    for trial in trials():
        digest = sha256(trial.source / "RadarData_1.dat")
        if digest in inputs:
            raise ValueError(f"Duplicate recording: {trial.source.name}")
        inputs.add(digest)
        capture_note = trial.source / "采集记录.md"
        if capture_note.exists():
            notes = capture_note.read_text(encoding="utf-8-sig")
        else:
            notes = (f"# {trial.description}\n\n{trial.extra_note} "
                     "现场动作、座位状态和参与者未标注，供波形及读取检查。\n")
        relative = Path(trial.group) / trial.code
        payload = work / relative
        if payload.exists():
            meta = json.loads((payload / "meta.json").read_text(encoding="utf-8"))
            if (meta["recording_id"] != trial.code
                    or meta["integrity"]["source_dat_sha256"] != digest
                    or meta["integrity"]["raw_npz_sha256"] != sha256(payload / "raw.npz")
                    or not (payload / "采集记录.md").read_text(encoding="utf-8").startswith(notes.rstrip())):
                raise ValueError(f"Existing data failed resume verification: {payload}")
        else:
            meta = export_recording(trial.source, payload, trial.code, trial.subject, notes,
                                    allow_gaps=trial.code == "short_01")
        packet_count = meta["integrity"]["validated_data_packets"]
        marks = len(meta["annotation"]["stopwatch_events"])
        rows.append(f"| [{trial.code}]({relative.as_posix()}) | {trial.description} | "
                    f"{meta['raw_shape'][0]} | {packet_count:,} | {marks} |")
        print(f"{trial.code}: {packet_count:,} packets", flush=True)

    if len(inputs) != 12:
        raise ValueError("Expected 12 unique recordings")
    readme = """# DEV112P · T01 实测交接包

内含 12 段真实录制。formal 下有 6 组正式测试，retests 下有 2 组短复测和 1 组空椅移位对照，pilot 下有首次试采与两段短录制。试录仅用于读取与波形探索。

每段包含 raw.npz、meta.json 和采集记录.md。使用 NumPy 可直接读包。

~~~python
import numpy as np

with np.load("formal/T01_P01_R01/raw.npz", allow_pickle=False) as z:
    complete = z["valid_chirps"].all(axis=(1, 2, 3))
    samples = z["raw_data"][complete]
    t_s = z["nominal_time_s"][complete]
    iq = samples[..., 0].astype(np.float32) + 1j * samples[..., 1]
~~~

raw_data 的轴顺序为帧组、芯片、接收通道、chirp、距离 FFT 分箱、I/Q。数值为设备 1DFFT 整数计数。分箱用索引表示，米制映射待标定。实际零读数须与 valid_chirps 指示的缺包填充值区分。

nominal_time_s 以秒为单位，按设备配置的帧周期推算。秒表事件相对点击「开始」计时，与雷达时间的对齐误差未测量。P01、P03 没有实测动作时间。计划口令仅供参考。现有 v1 交接工具要求逐帧实测时间，这套包使用独立归档格式。

| 录制 | 内容 | 帧组 | 有效数据包 | 实测秒表事件数 |
| --- | --- | ---: | ---: | ---: |
""" + "\n".join(rows) + "\n"
    (work / "README.md").write_text(readme, encoding="utf-8")
    files = sorted(path for path in work.rglob("*") if path.is_file())
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for path in files:
            z.write(path, arcname=path.relative_to(DESTINATION).as_posix())
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None or any(
                z.read(path.relative_to(DESTINATION).as_posix()) != path.read_bytes() for path in files):
            raise ValueError("Handover ZIP integrity check failed")
    print(f"Verified {len(files)} files in {archive}")
    print(f"ZIP SHA-256: {sha256(archive)}")


if __name__ == "__main__":
    pack()
