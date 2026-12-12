# 第二轮录制 · A 可直接复验包（`DEV112P_7121d13f...`）

本目录给 A 用**同一套 A 配置**直接复验，不需要再做 JSON 格式转换。

## 文件

| 文件 | 说明 |
|---|---|
| `DEV112P_7121d13fc4134c02bd4f8d3bc8095e5e_meta.json` | 采集/会话描述（`recording_id` 与录制一致） |
| `baseline_9c34389_result.csv` | 基线 `9c34389` 的逐帧九字段结果（920 帧，前 907 行与现场一致） |
| `baseline_9c34389_algorithm_online.json` | 与基线结果匹配的算法描述（`contract.validate_algorithm` 已通过） |
| `candidate_result.csv` | **最终候选**的逐帧九字段结果（920 帧） |
| `candidate_algorithm_online.json` | **最终候选**的算法描述（`recording_id=DEV112P_7121d13f...`，已通过 A 契约校验） |
| `A_field_config.json` | 本轮现场 A 的快照配置（`presence_confidence_min=0.60`、`absence_confirm_s=3` 等） |
| `compare/` | A 的 `compare_replay.py` 输出（`baseline/candidate_timeline.csv`、`*_events.csv`、`comparison.json`） |

## 一键复验（A 侧，无需转换）

在仓库根目录：

```powershell
python -X utf8 "A_stone140_应用与业务/tools/compare_replay.py" ^
  --meta "C_cy071210_识别算法/outputs/v1.2.1/round2-1126/verify/DEV112P_7121d13fc4134c02bd4f8d3bc8095e5e_meta.json" ^
  --baseline "C_cy071210_识别算法/outputs/v1.2.1/round2-1126/verify/baseline_9c34389_result.csv" ^
  --baseline-algorithm "C_cy071210_识别算法/outputs/v1.2.1/round2-1126/verify/baseline_9c34389_algorithm_online.json" ^
  --candidate "C_cy071210_识别算法/outputs/v1.2.1/round2-1126/verify/candidate_result.csv" ^
  --candidate-algorithm "C_cy071210_识别算法/outputs/v1.2.1/round2-1126/verify/candidate_algorithm_online.json" ^
  --config "C_cy071210_识别算法/outputs/v1.2.1/round2-1126/verify/A_field_config.json" ^
  --output <新建目录>
```

本目录 `compare/` 就是用上面命令跑出来的结果：

```
DEV112P_7121d13fc4134c02bd4f8d3bc8095e5e · 对照 920 帧
确认空座（帧号）  基线 120  →  候选 120
确认占用（帧号）  基线 134  →  候选 180
启动倒计时（帧号）  基线 未发生  →  候选 850
取消倒计时（帧号）  基线 未发生  →  候选 876
释放座位（帧号）  基线 未发生  →  候选 未发生
```

## C 侧复跑（生成 candidate_result.csv）

```powershell
cd C_cy071210_识别算法/seat-detection
python -X utf8 detect.py \
  --recording examples/live_v121/T01_20261126_202237_c1r0_1dfft_parity_raw.npz \
  --config config/M1_dev112p_v1.2.1.json --emit-scores --out <out>
```

## 版本与参数

- 最终候选：分支 `feat/c-v1.2.1` 头 **`27a62d3`**（算法提交 `f3498e1`，含 `6e06fd3` 的 conf 修正；PR #9）
- 配置：`config/M1_dev112p_v1.2.1.json`，关键参数
  `entry_verify_frames=8`、`entry_verify_f1_min=0.20`、
  `confidence.floor=0.60`、`confidence.span=0.39`、
  `fast_release_*`（849 帧判空快通道）
- 算法描述 `parameter_version`：候选 `338c5fdb+online-v0.1`，基线 `112b7638+online-v0.1`
- 两份算法描述均已用 `contract.validate_algorithm(alg, meta)` 校验通过
