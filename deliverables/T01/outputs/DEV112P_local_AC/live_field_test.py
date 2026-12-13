"""Use the existing B, C and A programs in one local T01 integration run."""

from concurrent.futures import ThreadPoolExecutor
import argparse
import csv
from datetime import datetime
import json
from pathlib import Path
from secrets import token_urlsafe
import signal
import subprocess
import sys
from threading import Event, Thread
import time
from urllib.request import ProxyHandler, build_opener
import webbrowser


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
REPO = ROOT / "library-radar-dev112p"
A_DIR = REPO / "A_stone140_应用与业务"
C_DIR = REPO / "C_cy071210_识别算法" / "seat-detection"
sys.path[:0] = [str(HERE.parent / "DEV112P_BC_live"), str(A_DIR)]

from bc_to_c import devframes, prepare, read_session
from dev112p_live import follow_frames, produce, write_json
from short_test import BASE, ONELAB, next_recording, watch_stop_request
import live_monitor as app


class SessionDashboard:
    """Serve A's waiting state until the current recording has a monitor."""

    def __init__(self, config):
        self.config = config
        self.monitor = None

    def snapshot(self):
        monitor = self.monitor
        if monitor is not None:
            return monitor.snapshot()
        return {
            "phase": "waiting", "available": False, "seat_id": "T01",
            "state": None, "config": self.config, "events": [],
        }

    def push(self, payload):
        monitor = self.monitor
        if monitor is None:
            raise ValueError("等待本轮 ONELAB 录制和 B 端会话配置")
        return monitor.push(payload)


def open_onelab():
    executable = "ICL_mmWaveSensorDevTool.exe"
    candidates = sorted((Path.home() / "Downloads").glob(f"ONELAB*/**/{executable}"))
    if len(candidates) != 1:
        print("请手动打开 ONELAB。下载目录内未找到唯一的 ONELAB 程序。", flush=True)
        return
    processes = subprocess.run(
        ["tasklist", "/FI", f"IMAGENAME eq {executable}", "/FO", "CSV", "/NH"],
        capture_output=True, check=True,
    )
    if executable.lower().encode("ascii") not in processes.stdout.lower():
        path = candidates[0]
        subprocess.Popen([str(path)], cwd=path.parent)


def read_state(opener, url):
    with opener.open(url + "api/state", timeout=3) as response:
        return json.load(response)


def run_a(b_output, a_output, stopped, args, dashboard, address, token):
    session = read_session(b_output)
    detector, meta, algorithm_path = prepare(
        session, "T01", {"region_bins": [1, 3], "main_bin": 2}, a_output, args.c_root,
        config_path=args.config,
    )
    from algos.online_detector import RESULT_COLUMNS
    from tools.live_seat import post_row

    rid = meta["recording_id"]
    a_meta, algorithm, _ = app.load_metadata(
        a_output / f"{rid}_meta.json", algorithm_path, replay=False
    )
    period = meta["radar_config"]["nominal_frame_period_s"]
    config = dashboard.config
    dashboard.monitor = app.LiveMonitor(a_meta, algorithm, config, nominal_period=period)
    opener = build_opener(ProxyHandler({}))
    write_json(a_output / "ui_ready.json", {
        "url": address, "recording_id": rid, "replay": session["replay"],
        "algorithm_version": algorithm["algorithm_version"],
    })
    print(f"A 已关联本轮录制：{address}", flush=True)
    last_frame_id, accepted, gaps, unknown = -1, 0, 0, 0
    with (a_output / f"{rid}_result.csv").open("x", encoding="utf-8", newline="") as sink:
        writer = csv.DictWriter(sink, fieldnames=RESULT_COLUMNS)
        writer.writeheader()
        for frame in devframes(follow_frames(b_output), session, period):
            row = detector.feed_dev112p(frame.raw_frame, frame.valid_chirps,
                                        frame.timestamp, frame_id=frame.frame_id)
            last_frame_id = post_row(opener, address + "api/frame", token, row,
                                     retry_max=2, retry_base=0.25)
            accepted += 1
            gaps += frame.observed_frame_id is None
            unknown += row["presence"] == -1
            writer.writerow(row)
            sink.flush()
            if accepted == 1 or accepted % 50 == 0:
                print(f"B→C→A 已确认 frame={last_frame_id}", flush=True)

    active = read_state(opener, address)
    paused = active
    deadline = time.monotonic() + config["data_gap_s"] + 2
    while paused.get("phase") != "interrupted" and time.monotonic() < deadline:
        time.sleep(0.15)
        paused = read_state(opener, address)
    details = {"recording_id": rid, "replay": session["replay"],
               "algorithm_version": algorithm["algorithm_version"], "A_accepted": accepted,
               "C_unknown": unknown, "inferred_gap_placeholders": gaps,
               "last_frame_id": last_frame_id, "A_reported_frame_id":
               (active.get("state") or {}).get("frame_id"),
               "A_phase_after_stopping": paused.get("phase"),
               "A_available_after_stopping": paused.get("available")}
    write_json(a_output / "http_联调汇总.json", details)
    write_json(a_output / "A_final_state.json", paused)
    print(json.dumps(details, ensure_ascii=False), flush=True)
    stopped.wait(args.hold_seconds)
    return details


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay-source", type=Path, help="use a finished ONELAB folder for a local check")
    parser.add_argument("--output-root", type=Path, default=BASE)
    parser.add_argument("--hold-seconds", type=float, default=300)
    parser.add_argument("--c-root", type=Path, default=C_DIR, help="C seat-detection directory")
    parser.add_argument("--config", type=Path, help="explicit C config file (default: M1 v1.2)")
    parser.add_argument("--port", type=int, default=0, help="local A port; 0 selects a free port")
    parser.add_argument("--open-browser", action="store_true", help="open the A page for live recording")
    parser.add_argument("--open-onelab", action="store_true", help="open the installed ONELAB for live recording")
    args = parser.parse_args()
    if not (args.c_root / "algos" / "online_detector.py").is_file():
        parser.error("--c-root must contain algos/online_detector.py")
    if args.config is not None and not args.config.is_file():
        parser.error("--config must be an existing config file")
    if not 0 <= args.port <= 65535:
        parser.error("--port must be in the range 0–65535")
    stopped, capture_stop = Event(), Event()

    def interrupt(*_):
        capture_stop.set()
        stopped.set()

    signal.signal(signal.SIGINT, interrupt)
    config = app.validate_config(app.read_json(A_DIR / "offline_config.json"))
    dashboard = SessionDashboard(config)
    token = token_urlsafe(24)
    try:
        server = app.ThreadingHTTPServer(("127.0.0.1", args.port), app.handler_for(dashboard, token))
    except OSError as error:
        parser.exit(1, f"无法启动 A 页面（本机端口 {args.port}）：{error}\n")
    with server:
        address = f"http://127.0.0.1:{server.server_port}/"
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            return capture(args, stopped, capture_stop, dashboard, address, token)
        finally:
            server.shutdown()
            worker.join(timeout=3)


def capture(args, stopped, capture_stop, dashboard, address, token):
    source = args.replay_source
    opener = build_opener(ProxyHandler({}))
    with opener.open(address, timeout=5) as response:
        if response.status != 200:
            raise RuntimeError(f"A cannot serve its page: {response.status}")
    waiting = read_state(opener, address)
    if waiting["phase"] != "waiting" or waiting["available"]:
        raise RuntimeError("A 页面未进入等待状态")
    print(f"A 页面：{address}", flush=True)
    if source is None:
        ONELAB.mkdir(parents=True, exist_ok=True)
        previous = set(ONELAB.glob("*/RadarData_1.dat"))
        print(f"请将 ONELAB 保存到：{ONELAB}", flush=True)
        if args.open_onelab:
            try:
                open_onelab()
            except (OSError, subprocess.CalledProcessError) as error:
                print(f"请手动打开 ONELAB：{error}", flush=True)
        if args.open_browser:
            try:
                webbrowser.open(address)
            except webbrowser.Error as error:
                print(f"请在浏览器中打开上述 A 页面地址：{error}", flush=True)
        print("等待新录制，接收端已就绪。请只点一次「开始」。", flush=True)
        source = next_recording(ONELAB, previous, stopped, timeout_s=None)
        if source is None:
            print("已取消等待新录制。", flush=True)
            return 0

    replay = args.replay_source is not None
    label = "T01_http_replay_" if replay else "T01_http_live_"
    rid = label + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    b_output = args.output_root / "BC" / rid
    a_output = args.output_root / "BCA" / rid
    print(f"源录制：{source}\n会话编号：{rid}", flush=True)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(produce, source, b_output, rid, capture_stop, replay=replay)
        Thread(target=watch_stop_request, args=(b_output, capture_stop), daemon=True).start()
        try:
            details = run_a(b_output, a_output, stopped, args, dashboard, address, token)
        finally:
            capture_stop.set()
        summary = future.result()
    print(f"B 保存 {summary['frames']} 帧。联调结果：{a_output}", flush=True)
    if (not details["A_accepted"] or details["A_reported_frame_id"] != details["last_frame_id"]
            or details["A_phase_after_stopping"] != "interrupted"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
