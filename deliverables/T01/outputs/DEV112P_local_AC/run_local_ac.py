"""Launch the checked-out A demo or the C recorded-data example."""

from datetime import datetime
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import ProxyHandler, build_opener


def launch_a(python, folder, options):
    open_browser = "--no-browser" not in options
    options = [option for option in options if option != "--no-browser"]
    command = [*python, "live_monitor.py", "--speed", "5", "--port", "0", *options]
    if "--help" in options or "-h" in options:
        return subprocess.call(command, cwd=folder)

    child = subprocess.Popen(command, cwd=folder, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, encoding="utf-8", text=True)
    try:
        for line in child.stdout:
            print(line.rstrip(), flush=True)
            match = re.fullmatch(r"打开 (http://127\.0\.0\.1:\d+/)", line.strip())
            if match is None:
                continue
            url = match[1]
            opener = build_opener(ProxyHandler({}))
            with opener.open(url, timeout=5) as response:
                if response.status != 200 or response.headers.get_content_type() != "text/html":
                    raise RuntimeError(f"意外的首页响应：{url}")
            print(f"已确认首页可访问：{url}", flush=True)
            print("请保留此窗口。也可把上面的地址复制到 Edge 或 Chrome。", flush=True)
            if open_browser:
                try:
                    os.startfile(url)
                except OSError as error:
                    print(f"无法自动打开浏览器：{error}", flush=True)
        return child.wait()
    except (OSError, RuntimeError) as error:
        print(f"A 页面启动检查失败：{error}", flush=True)
        return 1
    except KeyboardInterrupt:
        return 0
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(timeout=5)


def main():
    here = Path(__file__).resolve().parent
    repository = here.parent.parent / "library-radar-dev112p"
    if not repository.is_dir():
        raise SystemExit(f"Repository folder is missing: {repository}")
    mode = sys.argv[1]
    python = [sys.executable, "-X", "utf8", "-B"]
    if mode == "a":
        folder = repository / "A_stone140_应用与业务"
        return launch_a(python, folder, sys.argv[2:])
    device_pages = {
        "a040": ("library-radar-a040-integration", "8766"),
        "a050": ("library-radar-a050-live", "8766"),
        "fast-release": ("library-radar-v121-413c58c", "8767"),
    }
    if mode in device_pages:
        checkout, port = device_pages[mode]
        folder = here.parent.parent / "work" / checkout / "A_stone140_应用与业务"
        return launch_a(python, folder, ["--port", port, *sys.argv[2:]])
    if mode == "c":
        folder = repository / "C_cy071210_识别算法" / "seat-detection"
        output = here / "C_replays" / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        print(f"C result folder: {output}", flush=True)
        return subprocess.call([
            *python, "tools/live_seat.py",
            "--replay", "examples/real/20261112_pilot_01_c1r0_1dfft_raw.npz",
            "--config", "config/M1_dev112p_v0.2.json", "--out", str(output),
        ], cwd=folder)
    raise SystemExit("Choose a, a040, a050, fast-release or c")


if __name__ == "__main__":
    raise SystemExit(main())
