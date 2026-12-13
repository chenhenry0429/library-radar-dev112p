"""B handover writer/converter. No DEV112P byte protocol is assumed or invented."""
from __future__ import annotations
import argparse
from datetime import datetime, timedelta, timezone
import html
import json
from pathlib import Path
import re
import sys
import zipfile
import numpy as np
from read_data import check_arrays, load_segment, sha256

SCENES = {"empty": "空场背景", "sit": "人体静坐", "walk": "人体走动", "interfere": "干扰场景"}
HOME = Path(__file__).resolve().parent
TZ = timezone(timedelta(hours=8))


def clock_now():
    return datetime.now(TZ).isoformat(timespec="seconds")


def make_prefix(date, scene, index):
    if not re.fullmatch(r"[0-9]{8}", date):
        raise ValueError("Date must be YYYYMMDD.")
    datetime.strptime(date, "%Y%m%d")
    if scene not in SCENES or not isinstance(index, int) or not 1 <= index <= 999999:
        raise ValueError("Use empty/sit/walk/interfere and an index >= 1.")
    return f"{date}_{scene}_{index:02d}"


def _metadata(meta):
    meta = dict(meta)
    if meta.get("data_source") not in {"real_radar", "simulated_test_only"}:
        raise ValueError("Declare data_source explicitly.")
    if meta.get("timestamp_unit") != "seconds" or not meta.get("timestamp_source") or not meta.get("timestamp_origin"):
        raise ValueError("Declare timestamp_unit=seconds, source and origin; do not invent a frame rate.")
    if meta["data_source"] == "real_radar":
        if meta["timestamp_source"] not in {"device", "host_receive_measured"}:
            raise ValueError("Real data needs measured device/host timestamps, not a generated timeline.")
        if not meta.get("data_level") or meta["data_level"] == "unknown":
            raise ValueError("Describe the actual data level (ADC, complex spectrum, etc.).")
    return meta


def _shown(value):
    return "未知／未提供" if value is None else json.dumps(value, ensure_ascii=False)


def write_preview(path, arrays, meta, stats):
    # Preview is deliberately a small view; the full, unchanged arrays remain in NPZ.
    raw, t = arrays["raw_data"], arrays["timestamps"]
    indices = np.unique(np.linspace(0, len(t) - 1, min(len(t), 2000)).astype(int))
    cells = min(4, raw.shape[1])
    preview_raw = np.abs(raw[indices, :cells]) if np.iscomplexobj(raw) else raw[indices, :cells]
    series = [[float(v) if np.isfinite(v) else None for v in preview_raw[:, j]] for j in range(cells)]
    payload = {"x": (t[indices] - t[0]).tolist(), "series": series,
               "note": "复数仅在预览中显示模值" if np.iscomplexobj(raw) else "原始数值预览",
               "stats": stats}
    js = json.dumps(payload, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c").replace("&", "\\u0026")
    banner = "模拟格式测试：没有连接雷达，不能用于算法效果评价" if meta["data_source"] == "simulated_test_only" else "真实雷达输入（来源由采集方声明，格式校验不证明采集真实性）"
    title = html.escape(meta["prefix"])
    body = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>离线数据预览</title>
<style>body{font-family:system-ui,"Microsoft YaHei",sans-serif;margin:32px auto;max-width:1100px;padding:0 16px;color:#18343c;background:#f6fafb}h1{font-size:24px}.banner{padding:14px;background:#fff0c7;border-left:5px solid #ae6a00}.card{background:white;padding:20px;margin:18px 0;border:1px solid #d6e3e5;border-radius:10px}canvas{width:100%;height:330px}pre{white-space:pre-wrap;overflow-wrap:anywhere}select{padding:7px}small{color:#526b72}</style>
<h1>__TITLE__</h1><p class="banner">__BANNER__</p>
<div class="card"><label>查看原始单元 <select id="unit"></select></label><p id="note"></p><canvas id="plot"></canvas><small>横轴为相对首帧的秒数；最多展示2000个抽样点及前4个原始单元。单元编号不代表已知硬件通道。完整数据请读取NPZ。</small></div>
<div class="card"><h2>文件摘要</h2><pre id="stats"></pre></div>
<script>const DATA=__PAYLOAD__;const sel=document.getElementById('unit');DATA.series.forEach((_,i)=>{let o=document.createElement('option');o.value=i;o.textContent=i;sel.appendChild(o)});document.getElementById('note').textContent=DATA.note;document.getElementById('stats').textContent=JSON.stringify(DATA.stats,null,2);
function draw(){const c=document.getElementById('plot');let d=window.devicePixelRatio||1;c.width=c.clientWidth*d;c.height=330*d;let g=c.getContext('2d');g.scale(d,d);let w=c.clientWidth,h=330,p=54;g.clearRect(0,0,w,h);let a=DATA.series[Number(sel.value)],v=a.filter(Number.isFinite),lo=Math.min(...v),hi=Math.max(...v);if(!v.length){g.fillText('没有可预览的有限数值',p,p);return}if(hi===lo){lo-=1;hi+=1}let span=DATA.x[DATA.x.length-1]||1;g.strokeStyle='#b5c9ce';g.strokeRect(p,20,w-p-12,h-p-20);g.fillStyle='#36545d';g.font='12px system-ui';g.fillText(hi.toPrecision(5),4,30);g.fillText(lo.toPrecision(5),4,h-p);g.fillText('0 s',p,h-25);g.fillText(span.toFixed(3)+' s',w-100,h-25);g.strokeStyle='#0d7f89';g.lineWidth=1.4;g.beginPath();let active=false;a.forEach((y,i)=>{if(!Number.isFinite(y)){active=false;return}let x=p+DATA.x[i]/span*(w-p-12),yy=20+(hi-y)/(hi-lo)*(h-p-20);if(!active){g.moveTo(x,yy);active=true}else g.lineTo(x,yy)});g.stroke()}sel.onchange=draw;window.addEventListener('resize',draw);draw();</script></html>'''
    body = body.replace("__TITLE__", title).replace("__BANNER__", html.escape(banner)).replace("__PAYLOAD__", js)
    path.write_text(body, encoding="utf-8")


def save_segment(output_dir, scene, index, raw_data, timestamps, metadata, date=None):
    """Called after a real SDK/parser has produced whole frames. No serial chunks here.

    raw_data is saved losslessly with its dtype and 2D layout unchanged.
    timestamps must already be measured seconds with a declared source/origin.
    frame_ids are local saved-frame indices; loss/drop detection uses source records.
    """
    meta = _metadata(metadata)
    raw = np.asarray(raw_data)
    t = np.asarray(timestamps, dtype=np.float64)
    ids = np.arange(raw.shape[0] if raw.ndim else 0, dtype=np.int64)
    stats = check_arrays(t, ids, raw)
    date = date or datetime.now(TZ).strftime("%Y%m%d")
    prefix = make_prefix(date, scene, index)
    out = Path(output_dir)
    if meta["data_source"] == "simulated_test_only" and not any(p.startswith("DEMO_ONLY") for p in out.parts):
        raise ValueError("Simulated samples must be kept in a DEMO_ONLY directory.")
    out.mkdir(parents=True, exist_ok=True)
    paths = {suffix: out / (prefix + suffix) for suffix in ("_raw.npz", "_info.txt", "_meta.json", "_preview.html")}
    if any(p.exists() for p in paths.values()):
        raise FileExistsError("Segment already exists; use a new scene/index/directory. No files overwritten.")
    with paths["_raw.npz"].open("xb") as f:
        np.savez_compressed(f, timestamps=t, frame_ids=ids, raw_data=raw)
    meta.update({"schema_version": "1.0", "prefix": prefix, "scene": scene,
                 "scene_description": SCENES[scene], "date": date,
                 "raw_shape": list(raw.shape), "raw_dtype": raw.dtype.str,
                 "frame_ids_semantics": "local_saved_frame_index_0_to_N_minus_1_not_device_counter",
                 "file_generated_at": clock_now(), "timezone": "Asia/Shanghai",
                 "npz_sha256": sha256(paths["_raw.npz"]), "statistics": stats})
    paths["_meta.json"].write_text(json.dumps(meta, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    mark = "*** 模拟格式测试数据：未连接雷达，不可作为实测结果 ***" if meta["data_source"] == "simulated_test_only" else "真实雷达数据（由采集方声明来源；尚需独立标注与真实性核对）"
    lines = [mark, f"采集场景: {scene} / {SCENES[scene]}", f"数据文件: {prefix}_raw.npz",
             f"数据来源: {meta['data_source']}", f"数据层级: {_shown(meta.get('data_level'))}",
             f"雷达型号: {_shown(meta.get('radar_model'))}", f"固件版本: {_shown(meta.get('firmware_version'))}",
             f"采集时间: {_shown(meta.get('captured_at'))}", f"采集人/编号: {_shown(meta.get('operator'))}",
             f"文件生成时间: {meta['file_generated_at']}", f"节点/座位: {_shown(meta.get('node_id'))} / {_shown(meta.get('seat_id'))}",
             f"ADC采样率Hz: {_shown(meta.get('adc_sampling_rate_hz'))}", f"滤波等级: {_shown(meta.get('filter_level'))}",
             f"检测距离范围m: {_shown(meta.get('detection_range_m'))}", f"雷达配置: {_shown(meta.get('radar_config'))}",
             f"安装/标定/标签索引: {_shown(meta.get('installation_and_label_reference'))}",
             f"时间戳: float64秒; 来源={meta['timestamp_source']}; 起点={meta['timestamp_origin']}",
             "frame_ids: 从0递增的本文件行号，不是硬件帧号，也不证明未丢帧。",
             f"raw_data: shape={list(raw.shape)}, dtype={raw.dtype.str}; 原值保存，不降精度、不滤波、不删除异常。",
             f"原始单元排列与单位: {_shown(meta.get('element_layout_and_unit'))}",
             f"帧数: {stats['frames']}; 首末时间戳跨度s: {stats['timestamp_span_s']}",
             "主机接收时间不等于设备采样时间；未知配置如实保留，不用假定帧率生成真实时间戳。",
             f"格式/时间检查提示: {_shown(stats['warnings'])}", f"备注: {_shown(meta.get('notes'))}",
             f"SHA256: {meta['npz_sha256']}", "完整字段见同前缀_meta.json。请成套传递NPZ、info与meta。"]
    paths["_info.txt"].write_text("\n".join(lines) + "\n", encoding="utf-8")
    arrays, checked_meta, checked_stats = load_segment(paths["_raw.npz"])
    write_preview(paths["_preview.html"], arrays, checked_meta, checked_stats)
    return paths["_raw.npz"]


def pack_segments(files, output_zip, allow_demo=False):
    files = [Path(f) for f in files]
    if not files:
        raise ValueError("No segments selected.")
    mapping, sources = {}, set()
    for f in files:
        arrays, meta, stats = load_segment(f)
        sources.add(meta["data_source"])
        prefix = meta["prefix"]
        for suffix in ("_raw.npz", "_info.txt", "_meta.json", "_preview.html"):
            p = f.with_name(prefix + suffix)
            if p.name in mapping:
                raise ValueError("Duplicate segment prefix across input directories.")
            if not p.is_file():
                raise ValueError("Missing companion: " + p.name)
            mapping[p.name] = p
    if len(sources) != 1:
        raise ValueError("Do not mix real and simulated data in one delivery.")
    source = next(iter(sources))
    output_zip = Path(output_zip)
    if source == "simulated_test_only" and (not allow_demo or not output_zip.name.startswith("DEMO_ONLY_")):
        raise ValueError("Demo delivery requires --allow-demo and a DEMO_ONLY_ ZIP filename.")
    for name in ("read_data.py", "verify_transfer.py", "README_组员离线读取.txt"):
        mapping[name] = HOME / name
    manifest = {"schema_version": "1.0", "data_source": source, "segment_count": len(files),
                "generated_at": clock_now(), "files": {n: sha256(p) for n, p in mapping.items()}}
    output_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_zip, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for name, p in mapping.items():
            z.write(p, name)
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
    from verify_transfer import verify
    verify(output_zip)
    return output_zip


def make_demo(output_dir, date="20261103"):
    out = Path(output_dir)
    if not any(p.startswith("DEMO_ONLY") for p in out.parts):
        raise ValueError("Use a DEMO_ONLY directory.")
    rng = np.random.default_rng(112)
    n, m, rate = 600, 256, 20.0
    times = np.arange(n, dtype=np.float64) / rate
    samples = []
    for k, scene in enumerate(SCENES):
        x = np.arange(m)[None, :]
        wave = np.sin(x * .07 + times[:, None] * (k + 1)) * (80 + 20 * k)
        raw = np.rint(wave + rng.normal(0, 8 + k, (n, m))).astype(np.int16)
        meta = {"data_source": "simulated_test_only", "timestamp_unit": "seconds",
                "timestamp_source": "synthetic_test_timeline", "timestamp_origin": "segment_start",
                "data_level": "synthetic_numeric_matrix_not_ADC", "radar_model": "DEV112P (NOT CONNECTED)",
                "firmware_version": None, "operator": "FORMAT_TEST", "captured_at": None,
                "node_id": "DEMO_NODE", "seat_id": "DEMO_SEAT", "adc_sampling_rate_hz": None,
                "filter_level": None, "detection_range_m": None, "radar_config": None,
                "element_layout_and_unit": "256 synthetic test elements; no physical channel mapping or unit",
                "demo_nominal_duration_s": 30.0, "demo_frame_rate_hz": rate,
                "notes": "仅验证文件格式、读取、预览与传输。600帧/20Hz为合成时间线，不是实测采样或运行30秒。"}
        samples.append(save_segment(out, scene, 1, raw, times, meta, date=date))
    links = "\n".join(f'<li><a href="{html.escape(p.name.replace("_raw.npz", "_preview.html"))}">{html.escape(p.stem)}</a></li>' for p in samples)
    (out / "预览首页.html").write_text('<!doctype html><meta charset="utf-8"><title>DEMO ONLY</title><h1>模拟格式测试，未连接雷达</h1><p>这些文件不能用于算法准确率评估。无需网络即可查看各段预览。</p><ul>' + links + '</ul>', encoding="utf-8")
    return samples


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    d = sub.add_parser("demo", help="Generate explicitly marked format-test data, not a real capture.")
    d.add_argument("--out", type=Path, default=HOME / "DEMO_ONLY")
    d.add_argument("--date", default="20261103")
    d.add_argument("--pack", action="store_true")
    v = sub.add_parser("validate")
    v.add_argument("files", nargs="+", type=Path)
    b = sub.add_parser("pack")
    b.add_argument("files", nargs="+", type=Path)
    b.add_argument("--out", required=True, type=Path)
    b.add_argument("--allow-demo", action="store_true")
    c = sub.add_parser("import", help="Convert an already decoded NPY/NPZ; not an unknown UART byte stream.")
    c.add_argument("--raw", type=Path, required=True)
    c.add_argument("--raw-key", default="raw_data")
    c.add_argument("--timestamps", type=Path)
    c.add_argument("--time-key", default="timestamps")
    c.add_argument("--meta", type=Path, required=True)
    c.add_argument("--scene", choices=list(SCENES), required=True)
    c.add_argument("--index", type=int, required=True)
    c.add_argument("--date", required=True)
    c.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if args.command == "demo":
        files = make_demo(args.out, args.date)
        for f in files:
            print("SIMULATED_TEST_ONLY:", f)
        if args.pack:
            print("DELIVERY:", pack_segments(files, args.out.parent / f"DEMO_ONLY_{args.date}_离线格式联调.zip", allow_demo=True))
    elif args.command == "validate":
        for f in args.files:
            _, meta, stats = load_segment(f)
            print(json.dumps({"file": f.name, "source": meta["data_source"], **stats}, ensure_ascii=False))
    elif args.command == "pack":
        print(pack_segments(args.files, args.out, args.allow_demo))
    elif args.command == "import":
        def read_array(path, key):
            if path.suffix.lower() == ".npy":
                return np.load(path, allow_pickle=False, mmap_mode="r")
            if path.suffix.lower() == ".npz":
                with np.load(path, allow_pickle=False) as z:
                    return z[key]
            raise ValueError("Input must be decoded .npy/.npz, not an undocumented .bin/.dat stream.")
        raw = read_array(args.raw, args.raw_key)
        if args.timestamps:
            timestamps = read_array(args.timestamps, args.time_key)
        elif args.raw.suffix.lower() == ".npz":
            timestamps = read_array(args.raw, args.time_key)
        else:
            raise ValueError("Provide a measured timestamps array; a nominal sample rate is insufficient.")
        meta = json.loads(args.meta.read_text(encoding="utf-8"))
        if meta.get("data_source") != "real_radar":
            raise ValueError("Import command is for real decoded data; use demo for simulations.")
        meta["input_file_sha256"] = sha256(args.raw)
        meta["input_file_basename"] = args.raw.name
        print(save_segment(args.out, args.scene, args.index, raw, timestamps, meta, args.date))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError) as e:
        print("ERROR:", e, file=sys.stderr)
        raise SystemExit(2)
