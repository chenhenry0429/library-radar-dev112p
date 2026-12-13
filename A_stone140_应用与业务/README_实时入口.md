# A 端实时入口 v0.5.0

## 两个页面同步回放

从默认控制台进入「使用者」或「坐姿提示」，两个标签共用回放来源、当前帧、播放速度和暂停状态。默认停在 P01 首次开始累计提示时间的位置。点击「跳到提醒」定位首次提醒，拖动时间轴可查看座位和姿态变化。模拟数据独立标识。现场检测启动后，使用者页优先显示设备数据。回放开关与实时提醒开关相互独立。

## 坐姿接口与开放条件

本地控制台启动时开启实测提醒试用，方向仍可能误判。在「坐姿提示」中可关闭或重新开启，设置仅在本次运行期间生效。试用模式不会把正式验收改为通过。真实采集需使用配套更新后的 B/C 程序。页面选项「实测录制 · P01 试用」独立运行原始数据回放，不是现场检测。

- 本机页面通过 `POST /api/posture/on` 和 `POST /api/posture/off` 控制试用。`trial_enabled` 表示开关，接收实测帧时模式为 `trial`。配套采集端通过 `X-Radar-M2-Result` 发送试验方向、置信度、标定状态和参考窗起止时间。仅处理通过 M2 质量检查且参考有效的结果。原有九字段保留。
- `GET /api/posture/trial` 使用 P01 的原始距离剖面重跑同一套逐帧检测和提醒流程。

实时采集与录制复核共用 C 的 `SeatDetector`。连续有效入座后，M2 收集稳定段、参考窗和完整对比窗，再逐帧计算。离座、无效帧或时间间隔超过 1.5 个标称周期时重新采集。开启试用时，符合条件的 M2 方向结果参与提醒。关闭试用后仅保留诊断状态。采集端通过可选 HTTP 头 `X-Radar-M2` 同步运行状态，开发者监测读取 `/api/state` 的 `m2_status`。复核页的 `m2_counts` 是原始录制逐帧重算的统计，不代表分类准确率。

- `GET /api/state` 使用 `posture_mode` 表示 `disabled`（未开放）、`demo`（模拟数据）、`trial`（试用）或 `measured`（正式实测姿态）。原始证据在 `evidence`，稳定状态在 `state.posture_state`。仅合成回放可以进入演示模式。
- 当前 `POST /api/frame` 保持九字段。空座传 `posture=not_applicable`，有人或占用不明传 `unknown`，同时传 `posture_confidence=null` 和 `calibration_status=uncalibrated`。不合规帧返回 400，不推进帧号。声明 `capabilities.posture=true` 不能解锁实测。
- 将来开放后，有人时允许 `upright|forward|backward|unknown`，空座仍用 `not_applicable`。识别方向须有有效标定与 [0,1] 的置信度，未知或不适用时置信度为空。旧版文件和状态机内部的 `reference` 在在线边界映射为 `upright`。
- `posture_policy.py` 默认无通过记录。开放需同一特征经留一轮或独立轮次检验，最小类间差 ≥ 2 × 重复极差，并通过独立参与者复验、明确拒识规则、固定参考和同步流程。仅更换参与者不满足要求。
- `GET /api/posture` 列出条件和复核包。`/api/posture/<录制名>` 只提供复核统计与未开放原因，禁止用于实时姿态。P01 用 C 的 M1 v1.2 与 M2 v0.1 重算，其余读取交付包。需要仓库 requirements.txt 指定的 NumPy 环境。
- `/api/posture/demo` 是独立的模拟数据。选择「演示 · 模拟数据」并点击「跳到提醒」查看提示。不会向实时会话发送帧。

在 A 目录运行 `python -m unittest test_posture_review` 验证。

## 启动本机演示

双击 `启动座位监测.cmd`，打开窗口中显示的 `http://127.0.0.1:8766/`。首页默认进入「使用者」，显示座位状态、暂时离座倒计时和坐姿提醒。用顶部的「开发者监测」查看详细信号、异常和事件，用「离线回放」导入既有运行结果或打开验收场景。切换标签会保留回放状态。「使用者」和「坐姿提示」默认载入 P01 实测录制并暂停，点击播放后默认使用 5 倍速。

先在仓库根目录执行 `python -m pip install -r requirements.txt`，使用仓库约定的 Python 3.12 和共享接口依赖。以下命令可从 A 目录按原始记录间隔演示。

```powershell
python live_monitor.py
```

「开发者监测」默认使用仓库 `DEMO_ONLY/release_demo` 下的合成录制。也可用 `--replay 路径_result.csv` 指定既有 C 结果，默认查找同目录、同前缀的 `_meta.json` 和 `_algorithm.json`。P01 v0.2 基线的名义时间可用于回放，页面标注时间来源。`--speed 5` 只压缩回放等待时间，状态机仍按数据时间计时。需要核对 NPZ 时使用原有离线校验入口。

## 使用者页面一键启动现场检测

在接雷达的电脑上，将 `radar_device.local.json` 放在 `live_monitor.py` 旁边。配置路径以该文件所在目录为基准，也可用绝对路径。示例文件名需换成现场交付件。

```json
{
  "command": ["./设备程序/detect_live.py"],
  "meta": "./设备程序/现场会话_meta.json",
  "algorithm": "./设备程序/现场会话_algorithm_online.json"
}
```

`command` 第一项为本机可信的 Python 脚本或 EXE，其余元素是独立参数。程序在前台运行，从环境变量读取 `RADAR_A_FRAME_URL`、`RADAR_A_FRAME_TOKEN`、`RADAR_A_META` 和 `RADAR_A_ALGORITHM`。每轮使用新令牌和新会话，从第 0 帧开始。日志可在监测服务的启动窗口查看。

打开使用者页面并点击「开始检测」。A 接收首帧后显示「正在检测」，首帧超时则停止并提示。点「停止检测」结束本轮。默认入口仍可回放合成录制，页面标明数据来源。显式 `--live` 或 `--replay` 沿用各自的启动方式。

DEV112P 的本机配置由 [B 的采集入口](../B_chenhenry0429_雷达与采集/README.md#dev112p-实时联调) 生成。启用 `managed_acquisition` 后，A 通过 `RADAR_A_RECORDING_ID` 下发本轮编号，并使用 `RADAR_A_STOP_FILE` 通知桥接程序保存和退出。`RADAR_A_META` 与 `RADAR_A_ALGORITHM` 指向已校验的配置模板，桥接程序会保存本轮实际描述。在 Windows 采集电脑提供 `--onelab-control` 配置后，A 页面自动调用 ONELAB 录制与停止。用 `first_frame_timeout_s` 设置等待首帧的时间。

DEV112P 配置通过 `allow_nominal_live_time` 显式选择设备帧计数推算的名义时间。A 开发者页会标注「名义时间」，按声明的帧周期校验每帧时间。B 同时在帧日志保留文件读取观测时间，供排查缓冲和断流。

现场程序的交付、时间约定和验收步骤见[真机对接与验收清单](../对接事宜/2026-11-24_A_B_C一键检测真机联调.md)。


### Windows 采集电脑配置 DEV112P

在连接雷达的 Windows 电脑上操作。先打开 ONELAB，连接 DEV112P，选择 1DFFT 和本机录制目录。用一段短录制确认目录里生成了 `RadarData_1.dat` 和 `FILE_Radar_Config.ini`。将已验证的 INI 用作参考，保持现场 ONELAB 录制配置一致。

从**仓库根目录**执行。先确认 `python --version` 显示 3.12。以下用 `D:\RadarLocal` 举例，按本机位置填写。录制目录要与 ONELAB 保存目录一致，实时结果目录用于保存本轮的 B/C 产物。

```powershell
python --version
python -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
& $python -m pip install pywinauto==0.6.9

$bRoot = ".\B_chenhenry0429_雷达与采集\dev112p_live"
$cRoot = ".\C_cy071210_识别算法\seat-detection"
$aRoot = ".\A_stone140_应用与业务"
$deviceRoot = "D:\RadarLocal"
$onelab = Join-Path $deviceRoot "onelab_control.local.json"
$referenceIni = Join-Path $deviceRoot "recordings\替换为已验证录制目录\FILE_Radar_Config.ini"
```

在本机保存 `onelab_control.local.json`。用实际的 ONELAB EXE 路径和采集窗口标题替换示例。窗口保持打开时，下面的 `inspect` 命令会列出按钮名称和 `automation_id`。将开始、停止按钮的准确标识填入配置，也可以用 `name` 选择。若同一标识匹配多个控件，可以同时填写两项。

```json
{
  "executable": "C:/应用目录/ONELAB.exe",
  "window_title": "替换为实际的采集窗口标题",
  "start": {"automation_id": "替换为录制开始按钮 ID"},
  "stop": {"automation_id": "替换为录制停止按钮 ID"}
}
```

```powershell
& $python -X utf8 (Join-Path $bRoot "onelab_control.py") inspect $onelab

& $python -X utf8 (Join-Path $bRoot "a_device_bridge.py") `
  --recordings (Join-Path $deviceRoot "recordings") `
  --output (Join-Path $deviceRoot "results") `
  --c-root $cRoot `
  --config (Join-Path $cRoot "config\M1_dev112p_v1.2.1.json") `
  --device-config (Join-Path $aRoot "radar_device.local.json") `
  --reference-ini $referenceIni `
  --onelab-control $onelab

& $python -X utf8 (Join-Path $aRoot "live_monitor.py") --port 8766
```

桥接程序生成 A 目录中的 `radar_device.local.json` 和 `dev112p_device/` 下的会话模板。已有配置时，先备份原 JSON，再用上述命令重新生成。本机配置、模板和采集结果仅保存在采集电脑。

1. 打开 [本机首页](http://127.0.0.1:8766/)，在「使用者」页点「开始检测」。首次部署保持 ONELAB 已连接设备，开始录制按钮处于可用状态。省略 `--onelab-control` 时，点开始检测后需到 ONELAB 手工开录。
2. 页面收到首个合法结果后显示「正在检测」。在「开发者监测」检查数据来源为实测、帧号从 0 连续更新，并观察空座、入座、离座与释放。默认等首帧 60 秒。超时先检查控制台、按钮匹配、保存路径和参考 INI。
3. 点「停止检测」，确认 ONELAB 已停录并保存文件。在结果目录检查 `A_delivery.json` 中的 B 保存帧数和 A 接收帧数，再重新开始一轮，检查是否从帧 0 接收。

当前 C 在线配置提供占用判断，坐姿提醒可用合成演示核对。真机占用、实际断流和停止后的资源释放需要在采集电脑现场确认。DEV112P 的帧时间按设备计数推算，页面标注「名义时间」。

## C 接入约定

在采集电脑上同时运行 C 和 A。A 启动时读取一次采集与算法说明，使用仓库共享的九列校验和状态机。默认参数取自 A 目录的 `offline_config.json`。在线输入使用共享 v1 的时间约定 `seconds / recording_start`，算法能力使用 `{"presence": true, "posture": false}` 形式，具体字段见仓库根目录 `contract.py`。

```powershell
python live_monitor.py --live --meta 路径_meta.json --algorithm 路径_algorithm.json
```

C 计算出一帧结果后，向 `POST http://127.0.0.1:8766/api/frame` 发送一条 JSON。请求头为 `Content-Type: application/json` 和 `Authorization: Bearer <令牌>`。令牌在 A 启动时显示，也可由启动环境预先设置 `RADAR_A_FRAME_TOKEN`。发送方等待成功响应后再发下一帧。

```json
{
  "frame_id": 0,
  "timestamp": 0.0,
  "presence": 0,
  "presence_confidence": 0.9,
  "target_count": 0,
  "posture": "not_applicable",
  "posture_confidence": null,
  "calibration_status": "uncalibrated",
  "quality": "ok"
}
```

使用原离线 CSV 的九个字段。帧号从 0 连续递增，时间是严格递增的采集相对秒。处理不了的帧保留原帧号与时间并给出未知。接口返回 `accepted_frame_id`。收到 400 时根据错误修正当前帧。若不确定请求是否成功，可先查询 `GET /api/state` 的 `state.frame_id`。使用「开始检测」时，A 为每次录制建立新会话。手工使用 `--live` 时，新录制或采集重启导致帧号归零后，需要重新启动 A 与 C 的本次会话。

页面每约 400 毫秒从 `GET /api/state` 取得最新状态。超过配置中的数据缺口阈值未收到新帧时，页面显示待确认并冻结计时。恢复时重新确认占用。回放结束保留最后记录。页面显示近期事件，当前版本的会话和事件保存在进程内。实时标定记录在本版随算法说明载入，现场动态标定协议留待 C 联调。

## 实时反馈

实时标签显示当前异常与姿态提醒、座位可用与待确认统计、个人标定、姿态累计、释放倒计时和占用会话。收帧时效和当前 C 端占用、姿态、置信分数与质量同步更新。断流期间会冻结计时并保留最后确认状态，恢复接收后按有效证据重新确认。

事件可按异常与恢复、姿态提醒和占用变化筛选。页面保留最近 100 条事件。断流记录以最后收到的帧时间为参照。展开「运行来源与参数」可查询参数版本、生效配置和算法已知问题。当前事件缓存在进程内，现场验收仍需连接 B 和 C 的实时程序。

### C 的 JSONL 现场入口

`tools/radar_field.py` 可由输出 JSONL DevFrame 的 B 采集程序驱动。CI 通过合成 DevFrame 对 A 的实际 HTTP 收帧和状态接口执行联调。当前 DEV112P 的网页一键部署仍使用 ONELAB 采集桥接，桥接与 JSONL 入口共用 C 的 `SeatDetector` 和逐帧回执逻辑。配置和启动见 [C 现场入口交付说明](../对接事宜/2026-11-24_C现场入口交付说明.md)。
