# DEV112P · B 到 C 逐帧接口 v0.1

B 增量读取 ONELAB 正在写入的 `RadarData_1.dat`。完整帧一组齐就输出。缺包帧在下一组出现或等待超时后带掩码输出。C 从本机目录逐条接收，B 和 C 可以在录制仍进行时运行。

## 一次现场短测

1. 在 ONELAB 选择已经用过的 DEV112P 配置和 1DFFT 保存，点击「检测设备 → 开始」。记下这次自动生成的**录制子目录**，其中应有 `FILE_Radar_Config.ini` 和 `RadarData_1.dat`。
2. 在本文件夹打开第一个 PowerShell。把下面第一段的录制子目录替换成实际位置，运行 B。输出目录由程序新建，每段录制用一个新目录和录制编号。
3. 在本文件夹打开第二个 PowerShell，运行 C 接收探针。录制进行中，检查探针的 `frame=0,1,2,…` 是否持续增加。可以做约 80 秒的单座短测，20 秒空座、30 秒静坐，然后离开并保持空座。实际坐稳和走远的时间填入现场秒表记录。
4. 先停止 ONELAB，等输出帧号不再增长，再到 B 的窗口按 Ctrl+C。B 会读完按下 Ctrl+C 时已写入的数据，收尾并写检查汇总，C 探针随后退出。

B 窗口

```powershell
python .\dev112p_live.py produce 'C:\你的录制根目录\本次录制子目录' '.\T01_live_01' --recording-id T01_live_01
```

C 窗口

```powershell
python .\dev112p_live.py probe '.\T01_live_01'
```

两条命令需要 Python 3.12。探针本身只用标准库。已有录制可在独立输出目录加 `--replay` 跑通文件解码，程序读到文件尾会自动结束；旧文件回放的主机观察时间反映此次读取。

这个版本的实时性取决于 ONELAB 是否在录制中持续刷新文件。如果录制中 `RadarData_1.dat` 一直没有增长，先保留现场记录。需要向厂商确认实时输出接口，或让厂商支持持续写盘；当前逐帧桥接以文件可读为前提。

## C 的 Python 接口

共享目录内的 `session.json` 声明版本、录制编号、数组形状、轴顺序、配置摘要和时间来源。可以直接从 C 的 Python 程序逐帧接收。 `decode_arrays` 使用 NumPy。

```python
import json
from pathlib import Path

from dev112p_live import decode_arrays, follow_frames

run = Path(r".\T01_live_01")
session = None
for frame in follow_frames(run):
    if session is None:
        session = json.loads((run / "session.json").read_text(encoding="utf-8"))
    iq, valid_chirps = decode_arrays(frame, session)
    print(frame["frame_id"], frame["timestamp"], frame["integrity_status"],
          iq.shape, valid_chirps.shape, flush=True)
    # 在此调用 C 的单帧推理，保留原 frame_id、timestamp 和掩码。
```

| 字段 | 约定 |
| --- | --- |
| `schema_version`、`recording_id` | `dev112p-bc-frame/0.1` 与本次录制编号。重启用新编号 |
| `frame_id`、`device_frame_id` | B 的输出序号从 0 连续递增。设备计数为模 16，15→0 正常回绕 |
| `timestamp`、`timestamp_source` | 本次录制相对秒。当前按设备计数和配置帧周期推算，来源为 `nominal_device_counter` |
| `host_observed_s`、`host_observed_utc` | B 读到首个有效包所在文件块的单调相对秒和 UTC。ONELAB 可能分批写入 |
| `raw_data`、`valid_chirps` | I/Q 为小端 int16，掩码为 0/1 字节，均按 C 顺序用 Base64 传输。实测配置对应 `(2,2,64,8,2)` 和 `(2,2,64)`。掩码为 false 的位置用 0 填充 |
| `integrity_status`、`integrity_reasons`、`valid_chirp_count` | 完整或部分帧、原因和有效 chirp 数 |

确认 C 能读出缺包位置后，再接 C 的识别。C 无法处理的部分帧按 C→A 现有约定保留帧号和时间，并输出 `quality=invalid_frame`、`presence=-1`。完全没有收到的帧只在 `events.ndjson` 中记计数缺口，模 16 计数只能给出观察到的最小缺口。A 的实接入由 C 继续对接，本次接口覆盖 B→C。本版的主机观察时间不能用于精确计算动作到页面的延迟。

## 日志和积压

每组在 `frames.ndjson` 中占一行，写完立即刷新。C 每次读一行，可通过 `on_backlog` 接收消费积压和恢复事件；探针将这些事件写入 `probe_events.ndjson`。B 以固定大小的文件块读取，已落盘帧可在 C 落后时继续读取。收尾时目录包括原始字节副本 `source.dat`、配置、帧流、异常和 `summary.json`。

`events.ndjson` 记录文件积压、坏包、重复包、帧计数缺口、组帧超时、文件停更或恢复、录制文件被替换或截断。停更时可以去 ONELAB 查看串口状态。端口断开原因和硬件接收时刻目前由厂商软件掌握。停更后的数据如果仍属于同一文件和会话，可继续接收。截断或替换会结束会话，新录制重新启动 B 和 C。现场不要让另一个程序同时占用 ONELAB 的 COM 口。

## 已验证

把 P04 短复测的真实 DAT 分块写入临时文件，C 在数据尚未写完、B 尚未收尾时读到了第一帧。最终 **504 帧**的 I/Q、掩码、帧号及名义时间与已归档 NPZ 完全一致，其中 502 完整、2 部分，源文件副本字节相同。故障注入覆盖坏校验、重复包、缺整帧、15→0 回绕、消费积压、组帧超时、文件停更恢复和截断后新会话。

`verify_live.py` 可以用 Python 3.12 和 NumPy 在本地复现，参数是干净的 ONELAB 录制目录及对应的归档 `raw.npz`。当前仍需在运行中的 ONELAB 上实测文件刷新频率和 C 收帧。
