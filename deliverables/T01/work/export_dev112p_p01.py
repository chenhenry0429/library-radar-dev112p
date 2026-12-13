"""Package measured DEV112P recordings for offline handover."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import zipfile

import numpy as np

from check_dev112p_capture import inspect_capture, read_integer


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "outputs" / "DEV112P_formal" / "T01_P01_R01_2026_11_12_19_41_47"
DESTINATION = ROOT / "outputs" / "DEV112P_handover"
RECORDING = "20261112_T01_P01_R01"


def decode(source, chips, chirps, bins, *, allow_gaps=False):
    """Decode all valid 1DFFT packets, including both partial frame groups."""
    packet_shape = (chips, 2, chirps)
    samples = struct.Struct(f">{bins * 2}h")
    frames, masks, counters = [], [], []
    data = source.read_bytes()
    offset = 0
    channel_counts, aux_counts = Counter(), Counter()
    while offset < len(data):
        if allow_gaps:
            offset = data.find(b"ICLH", offset)
            if offset < 0 or offset + 12 > len(data):
                break
        if data[offset:offset + 4] != b"ICLH" or offset + 12 > len(data):
            raise ValueError(f"Invalid ONELAB header at {offset}")
        size, kind = struct.unpack_from("<HB", data, offset + 4)
        start = offset + 8
        end = start + size
        if data[end:end + 4] != b"ICLT":
            if allow_gaps:
                offset += 4
                continue
            raise ValueError(f"Invalid ONELAB tail at {end}")
        offset = end + 4
        if kind != 0:
            aux_counts[kind] += 1
            continue
        if size != samples.size + 8 or data[start] != 0xAA or data[end - 1] != 0x55:
            raise ValueError(f"Invalid FFT packet at {start}")
        tag, high, low = data[start + 1:start + 4]
        if ((tag >> 4) & 7) != 3 or ((high & 7) << 8) + low != bins + 1:
            raise ValueError(f"Invalid FFT packet type or length at {start}")
        chip, counter = data[end - 2] & 3, data[end - 2] >> 4
        rx = tag >> 7
        chirp = (((high >> 3) & 1) << 8) | ((tag & 15) << 4) | (high >> 4)
        if chip >= chips or chirp >= chirps:
            raise ValueError(f"Unexpected chip or chirp at {start}")
        if not counters or counter != counters[-1]:
            if not allow_gaps and counters and (counter - counters[-1]) % 16 != 1:
                raise ValueError(f"Unexpected frame counter at {start}")
            counters.append(counter)
            frames.append(np.zeros((*packet_shape, bins, 2), dtype=np.int16))
            masks.append(np.zeros(packet_shape, dtype=np.bool_))
        key = chip, rx, chirp
        if masks[-1][key]:
            raise ValueError(f"Duplicate chirp at {start}")
        iq = samples.unpack_from(data, start + 4)
        if (sum(iq) & 0xFFFF) != int.from_bytes(data[end - 4:end - 2], "big"):
            raise ValueError(f"FFT packet checksum mismatch at {start}")
        frames[-1][key] = np.array(iq, dtype=np.int16).reshape(bins, 2)
        masks[-1][key] = True
        channel_counts[f"chip{chip}/rx{rx}"] += 1
    return np.stack(frames), np.stack(masks), np.array(counters, dtype=np.uint8), channel_counts, aux_counts


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def export_recording(source_folder, payload, recording, subject, notes, *, allow_gaps=False):
    config_path = source_folder / "FILE_Radar_Config.ini"
    source = source_folder / "RadarData_1.dat"
    config = config_path.read_bytes()
    bins = read_integer(config, b"1DFFTOutputCols")
    first_bin = read_integer(config, b"1DFFTOutputStartCol")
    chirps = read_integer(config, b"ChirpsPerFrame")
    chips = read_integer(config, b"ChipCount")
    period = read_integer(config, b"FrameTimeUS") / 1_000_000
    summary = inspect_capture(config_path, source)
    gaps = summary["counter_skips_within_modulo16"]
    outside = summary["bytes_outside_wrappers"]
    if (summary["invalid_data_packets"] or summary["duplicate_positions"]
            or (not allow_gaps and (gaps or outside))):
        raise ValueError(f"Capture failed integrity check: {source_folder}")
    data, valid, counters, counts, aux_counts = decode(source, chips, chirps, bins, allow_gaps=allow_gaps)
    valid_per_frame = valid.sum(axis=(1, 2, 3))
    complete = valid_per_frame == chips * 2 * chirps
    if (len(data) != summary["frame_groups"]
            or int(valid.sum()) != summary["validated_packets"]
            or int(complete.sum()) != summary["groups_with_expected_packet_positions"]
            or counts != summary["packets_by_channel"]
            or aux_counts != summary["non_data_wrappers"]):
        raise ValueError("Exported packet counts disagree with capture validator")
    indices = np.arange(len(data), dtype=np.int64)
    ticks = np.r_[0, np.cumsum(np.diff(counters.astype(np.int64)) % 16)]
    if int(ticks[-1] - indices[-1]) != gaps:
        raise ValueError("Device counter gap count disagrees with capture validator")
    arrays = {
        "raw_data": data,
        "valid_chirps": valid,
        "frame_ids": indices,
        "device_frame_ids": counters,
        "nominal_time_s": ticks.astype(np.float64) * period,
    }
    payload.mkdir(parents=True, exist_ok=False)
    raw_path = payload / "raw.npz"
    np.savez_compressed(raw_path, **arrays)
    with np.load(raw_path, allow_pickle=False) as saved:
        if set(saved.files) != arrays.keys() or any(
                a.dtype != saved[name].dtype or not np.array_equal(a, saved[name])
                for name, a in arrays.items()):
            raise ValueError("NPZ round-trip mismatch")
    stopwatch = [
        {"time_s": float(value), "event": name}
        for value, name in re.findall(r"(?m)^\| (\d+(?:\.\d+)?) \| (.+?) \|[ \t]*$", notes)
    ]
    meta = {
        "format": "dev112p_decoded_1dfft_archive",
        "archive_version": 1,
        "recording_id": recording,
        "seat_id": "T01",
        "subject_id": subject,
        "source_kind": "measured",
        "device_model": "DEV112P",
        "data_level": "1dfft",
        "raw_shape": list(data.shape),
        "raw_dtype": str(data.dtype),
        "axis_order": ["frame", "chip", "rx", "chirp", "range_fft_bin", "iq_component"],
        "value_unit": "device_fft_counts",
        "iq_representation": ["real", "imaginary"],
        "axis_coordinates": {
            "chip": list(range(chips)), "rx": [0, 1], "chirp": list(range(chirps)),
            "range_fft_bin": list(range(first_bin, first_bin + bins)),
            "iq_component": ["I", "Q"],
        },
        "radar_config": {
            "nominal_frame_period_s": period,
            "nominal_frame_rate_hz": 1 / period,
            "tx_polling": read_integer(config, b"TxPolling"),
            "range_bin_distance_m": None,
            "chirp_to_physical_tx_mapping": None,
        },
        "timing": {
            "measured_frame_timestamps": None,
            "nominal_axis": "nominal_time_s",
            "unit": "s",
            "origin": "first captured frame group, which may be partial",
            "method": "unwrapped device frame counter, relative to the first group, times the nominal period",
            "stopwatch_alignment": None,
        },
        "arrays": {
            "raw_data": {"dtype": str(data.dtype), "shape": list(data.shape)},
            "valid_chirps": {"dtype": "bool", "shape": list(valid.shape),
                            "false_means": "missing packet; both I/Q values are zero-filled"},
            "frame_ids": {"dtype": "int64", "shape": [len(data)], "unit": "index"},
            "device_frame_ids": {"dtype": "uint8", "shape": [len(data)], "unit": "counter modulo 16"},
            "nominal_time_s": {"dtype": "float64", "shape": [len(data)], "unit": "s"},
        },
        "integrity": {
            "validated_data_packets": int(valid.sum()),
            "complete_frames": int(complete.sum()),
            "partial_frame_ids": indices[~complete].tolist(),
            "valid_packets_in_partial_frames": valid_per_frame[~complete].tolist(),
            "excluded_non_fft_wrappers": sum(aux_counts.values()),
            "unparsed_source_bytes": outside,
            "detected_counter_gap_frames_modulo_16": gaps,
            "source_dat_sha256": sha256(source),
            "source_config_sha256": sha256(config_path),
            "raw_npz_sha256": sha256(raw_path),
        },
        "annotation": {
            "actual_action_timestamps_available": bool(stopwatch),
            "stopwatch_events": stopwatch,
            "stopwatch_origin": "operator clicked Start" if stopwatch else None,
            "plan_is_ground_truth": False,
        },
    }
    (payload / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    documentation = f"""

## 数据包说明

raw.npz 中的 raw_data 是设备输出的距离 FFT（1DFFT）数据，形状为 {tuple(data.shape)}，数据类型为 int16。轴编号从 0 开始。

| 轴 | 含义 | 单位 |
| --- | --- | --- |
| frame | 按数据流顺序记录的 {len(data)} 个帧组 | 帧组序号 |
| chip | 两颗雷达芯片 | 芯片索引 0、1 |
| rx | 每颗芯片的两个接收通道 | 接收通道索引 0、1 |
| chirp | 每帧、每通道的 {chirps} 个线性调频脉冲 | chirp 索引 |
| range_fft_bin | 设备输出的 {bins} 个距离 FFT 分箱 | 分箱索引，米制距离映射待标定 |
| iq_component | 0 为实部 I，1 为虚部 Q | 设备 FFT 计数值，无物理量单位 |

设备配置开启发射轮询。归档保留原 chirp 序号，物理发射天线映射待核实。I/Q 是设备输出的定点 FFT 数值。

valid_chirps 标记每个帧组、芯片、接收通道、chirp 是否收到完整数据包。缺包处填 0，以布尔掩码区分缺包和真实零值。{len(data)} 个帧组中有 {int(complete.sum())} 个完整帧组，全部 {int(valid.sum()):,} 个校验通过的 FFT 数据包均已保留。

frame_ids 为从 0 开始的帧组序号。device_frame_ids 保留设备循环计数（模 16）。nominal_time_s 按配置帧周期 {period:.4f} 秒从首个帧组推算，单位为秒。现有 v1 交接接口要求逐帧实测时间，本归档使用独立格式，供离线回放。

~~~python
import numpy as np

with np.load("raw.npz", allow_pickle=False) as z:
    complete = z["valid_chirps"].all(axis=(1, 2, 3))
    iq = z["raw_data"][complete]
    nominal_seconds = z["nominal_time_s"][complete]
    complex_fft = iq[..., 0].astype(np.float32) + 1j * iq[..., 1]
~~~

原采集记录所指的 RadarData_1.dat 与 FILE_Radar_Config.ini 为采集端留存的源文件。meta.json 提供源文件校验值和归档数据的字段定义。
"""
    (payload / "采集记录.md").write_text(notes.rstrip() + documentation, encoding="utf-8")
    return meta


def main():
    payload = DESTINATION / RECORDING
    archive = DESTINATION / f"{RECORDING}.zip"
    if payload.exists() or archive.exists():
        raise FileExistsError(f"Export already exists for {RECORDING}")
    notes = (SOURCE / "采集记录.md").read_text(encoding="utf-8-sig")
    meta = export_recording(SOURCE, payload, RECORDING, "P01", notes)
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for path in sorted(payload.iterdir()):
            z.write(path, arcname=path.relative_to(DESTINATION))
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None or any(z.read(path.relative_to(DESTINATION).as_posix()) != path.read_bytes()
                                          for path in payload.iterdir()):
            raise ValueError("ZIP integrity check failed")
    print(f"{archive}\nshape={meta['raw_shape']} packets={meta['integrity']['validated_data_packets']}")
    print(f"sha256={sha256(archive)}")


if __name__ == "__main__":
    main()
