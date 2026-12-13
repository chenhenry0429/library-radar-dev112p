"""Launch B and the C frame probe for the next ONELAB recording."""

from datetime import datetime
from pathlib import Path
import signal
from threading import Event, Thread
import time

from dev112p_live import follow_frames, json_line, produce


BASE = Path(__file__).resolve().parent.parent / "DEV112P_BC_short_test"
ONELAB = BASE / "ONELAB"


def next_recording(root, previous, stop, timeout_s=600):
    deadline = None if timeout_s is None else time.monotonic() + timeout_s
    while not stop.is_set() and (deadline is None or time.monotonic() < deadline):
        candidates = [
            data for data in root.glob("*/RadarData_1.dat")
            if data not in previous and data.with_name("FILE_Radar_Config.ini").is_file()
        ]
        if len(candidates) > 1:
            raise ValueError("本轮发现多份新录制。请关闭窗口，重新启动后只开一组。")
        if candidates:
            try:
                with candidates[0].open("rb"):
                    pass
                return candidates[0].parent
            except FileNotFoundError:
                pass
            except PermissionError:
                # ONELAB may still be creating the recording or holding it open.
                pass
        stop.wait(0.1)
    return None


def print_frames(output):
    def backlog(event):
        with (output / "probe_events.ndjson").open("ab") as events:
            events.write(json_line(event))

    try:
        for frame in follow_frames(output, on_backlog=backlog):
            print(f'C 已收帧 frame={frame["frame_id"]} · {frame["integrity_status"]} · '
                  f'有效 chirp={frame["valid_chirp_count"]}', flush=True)
    except (OSError, ValueError) as error:
        print(f"C 接收探针失败：{error}", flush=True)


def watch_stop_request(output, stop):
    while not stop.wait(0.1):
        if (output / "stop.request").is_file():
            stop.set()


def main():
    ONELAB.mkdir(parents=True, exist_ok=True)
    stop = Event()
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    previous = set(ONELAB.glob("*/RadarData_1.dat"))
    print(f"ONELAB 保存位置：{ONELAB}", flush=True)
    print("等待新录制（最多 10 分钟）。现在可以点 ONELAB「开始」。", flush=True)
    try:
        source = next_recording(ONELAB, previous, stop)
        if source is None:
            print("已取消。" if stop.is_set() else "等待超时。请核对 ONELAB 的保存路径。")
            return int(not stop.is_set())

        recording_id = "T01_live_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        output = BASE / "BC" / recording_id
        print(f"已找到源目录：{source}", flush=True)
        print("先在 ONELAB 停止录制，等帧号停稳，再在本窗口按 Ctrl+C。", flush=True)
        receiver = Thread(target=print_frames, args=(output,), daemon=True)
        receiver.start()
        Thread(target=watch_stop_request, args=(output, stop), daemon=True).start()
        summary = produce(source, output, recording_id, stop)
        receiver.join(timeout=5)
    except (ValueError, OSError) as error:
        print(f"短测失败：{error}", flush=True)
        return 1

    counts = summary["counts"]
    print(f'结束原因：{summary["reason"]}。共收到 {summary["frames"]} 帧，'
          f'完整 {counts.get("complete_frames", 0)} 帧，部分 {counts.get("partial_frames", 0)} 帧。')
    print(f"结果目录：{output}", flush=True)
    return int(summary["reason"] != "operator_stop" or summary["frames"] == 0)


if __name__ == "__main__":
    raise SystemExit(main())
