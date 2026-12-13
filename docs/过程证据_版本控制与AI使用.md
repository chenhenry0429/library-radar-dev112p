# 过程证据：版本控制、分工与 AI 使用（Demo Day 用）

2026-12-13 · C（cy071210）整理，A/D（stone140）补充答辩版本 · 对应评分项 “Process Evidence, Contributions & AI Usage (10%)”

本页记录需求、Git 历史、反馈、迭代、测试、分工和 AI 使用。答辩使用的代码、数据和配置见下方提交记录。

[按成员查阅 PR #1 至 #20、数据批次与算法提交](T01-VERSIONS.md)

## 1. 版本控制策略

| 分支 | 内容 | 说明 |
|---|---|---|
| `main` | 应用（A）、采集文档（B）、算法（C）、标注与评价（D）、对接记录 | 已集成的代码和项目文档；现场结论通过对接记录追溯 |
| `data/dev112p-t01-recordings` | 原始 1DFFT 录制（`raw.npz` + `meta.json` + 采集记录 + 标注） | 数据与代码分离，按录制编号归档 |
| `feat/c-v1.2.1` | C 的 v1.2.1 算法、在线入口、现场复跑与诊断 | 在 [PR #9](https://github.com/chenhenry0429/library-radar-dev112p/pull/9) 记录评审和迭代，保留 v1.2 基线用于对照 |

- 关键版本：`v1.2`（冻结缺陷基线）→ `v1.2.1`（`9450e0b`）→ 484 修复（`ab409fd`）→ 现场入口（`f910578`）
  → 849 快释放（`a2ea0aa`）→ conf 修正（`6e06fd3`）→ 入场核验（`f3498e1`）→ 候选（`6b9e1fb`）。
- 复现：每个版本都绑定 `config/M1_dev112p_v1.2.1.json` 与算法描述 `_algorithm_online.json`
  （含 `parameter_version`），A 端可用同一配置回放。

### 答辩使用的固定版本

| 项目 | 固定版本 | 核验记录 |
|---|---|---|
| 集成主线与答辩说明 | [`ab0c3b5`](https://github.com/chenhenry0429/library-radar-dev112p/tree/ab0c3b51bdca16eab31b029507edb52480c8aa7b) | [预录 Demo 与答辩分工](../对接事宜/2026-12-13_T01预录Demo与答辩分工.md) · [Windows / Linux CI](https://github.com/chenhenry0429/library-radar-dev112p/actions/runs/49103008251) |
| T01 实测占用回放 | [算法候选 `6b9e1fb`](https://github.com/chenhenry0429/library-radar-dev112p/commit/6b9e1fb675b333904600147919821c29d0cbfa46)，参数 `41f8a9e6+online-v0.1` | [结项说明与现场证据](../对接事宜/2026-12-12_T01单座占用原型结项说明.md) · [A 端同录制复验工具 PR #18](https://github.com/chenhenry0429/library-radar-dev112p/pull/18) |
| B 采集与 D 现场标注 | [录制索引 `ea27613`](https://github.com/chenhenry0429/library-radar-dev112p/blob/ea27613ff73e870ad8d99ca33dc119fbe131f5bd/datasets/DEV112P_T01_test_data/index.json) | 42 段归档，按录制编号核对原始帧、元数据与现场动作标注。 |
| M2 逐帧诊断与模拟提醒 | [`cbbe1de`](https://github.com/chenhenry0429/library-radar-dev112p/commit/cbbe1de5f1c2d64f298263756c829f0b53c851b8) | [独立演示分支 PR #19](https://github.com/chenhenry0429/library-radar-dev112p/pull/19) · [Windows / Linux CI](https://github.com/chenhenry0429/library-radar-dev112p/actions/runs/49096803984)。实测方向保持 `unknown`，提醒用模拟数据演示。 |

引用或复跑这次答辩时，应记录代码提交、录制编号和参数版本。答辩视频中的实测回放使用占用候选，坐姿复核和模拟提醒使用单独的 M2 演示版本。

12 月 13 日后续试用提交 [`7e10f0f`](https://github.com/chenhenry0429/library-radar-dev112p/commit/7e10f0f22fed12b0fbb06ac51d8a4ebaa3f9de9d) 在 PR #19 增加跨页同步与提醒试用。上表保留答辩固定快照。试用回放能触发提醒，真实方向分类仍需独立验证。

## 2. Git 历史（可访问记录）

- 12 月 13 日首次整理时，`main` 有 **124 次提交**，作者分布为 `chenhenry0429` 74、`stone140` 37、`cy071210` 13。后续提交见 [主分支历史](https://github.com/chenhenry0429/library-radar-dev112p/commits/main/)。
- C 分支：**25 次非合并提交**；**PR #9**：40 commits、204 files、+54,496 / −21、**21 条评论**（评审与反馈记录）。
- 数据分支的提交按采集与归档批次记录，原始录制通过索引定位。
- 查看命令：`git log --oneline --graph`、`git log --author=cy071210`、GitHub → Pull requests → #9。

## 3. 需求与反馈时间线（每条都有文档或评论）

| 日期 | 来源 | 要求/反馈 | C 的响应 |
|---|---|---|---|
| 11-19 | `对接事宜/2026-11-19_B-C帧级接口提案.md` | 帧级接口、零掩码丢帧、时间基 | 在线入口 v0.1 + 契约测试 |
| 11-19 | `2026-11-19_A-C_capabilities语义与在线异常处理.md` | capabilities 语义、四类异常规则 | 补齐 POST 重试/对齐/会话重建 |
| 11-21 | 组员任务（PR #9） | 奇偶 chirp、开场空座 10 s、离座判空修复 | `9450e0b` v1.2.1；开场误报 341→11 帧、全空组 532→0 |
| 11-24 | `2026-11-24_A_B_C一键检测真机联调.md` | 现场入口 + 算法说明 | `f910578` `radar_field.py` + `--emit-algorithm` |
| 11-26 | `2026-11-26_B-C_T01第二轮实测复测交接.md` | 123 帧提前占用、834–857 帧判空/复入 | `6e06fd3`（conf 语义）+ `f3498e1`（入场核验） |
| 12-01 | `2026-12-01_B-C_T01真机复验交接.md` | 空座误取消、回座、椅子对照 | 逐帧复盘 + `2026-12-01_*` 报告 |
| 12-03 | `2026-12-03_B-C_T01椅子与桌面物品对照.md` | 物体移动是否触发占用 | 书本/椅子单变量对照，确认会误报 |
| 12-13 | `2026-12-13_B-C_T01坐姿补测交接.md` 等 | 坐姿三分类、40 cm 对照、同步 | 5 份姿态报告 + LOCO + 边界文档（结论：不可分，维持 unknown） |

评审记录：PR #9 的 21 条评论即“反馈—修正—回归”的完整对话，含逐帧 CSV 与 A 时间线。

## 4. 迭代记录（前后对照）

| 指标 | v1.2（冻结） | v1.2.1 / 候选 | 证据 |
|---|---:|---:|---|
| 开场误报（9 组） | 341/341 (100%) | **11/341 (3%)**，484 后为 3/101 | `v1.2.1_comparison.md` |
| 邻座/过道全空 | 532/532 (100%) | **0/532 (0%)** | 同上 |
| 走远判空 | 0/8 | 4/8（9.0–10.1 s），849 帧 12.1 s | 同上 + `2026-11-24_field_two_groups.md` |
| 静坐保持 | 100% | 99%（P02 100%、P04 95%） | 同上 |
| 484 帧开场误判 | 11.61 s 误报 | 入场 27.48 s、判空 67.53 s | `live-484/` |
| 在线/离线一致性 | — | result+scores **逐字节一致** | `live_seat.py --expect` |
| 现场入口 | — | 504 帧真实立方与离线 presence/timestamp 一致 | `2026-11-24_C现场入口交付说明.md` |

后续现场问题（849 快释放、123 帧提前占用、848 conf、857 复入、书本/椅子误报、坐姿不可分）
均按“复现 → 定位 → 修正/边界 → 回归”的流程记录在 `outputs/` 与 PR #9，未改的项明确写为已知限制。

## 5. 测试与验证日志

- **CI**：`Offline interface tests` 在 Ubuntu 和 Windows 检查共享接口、C 端算法和现场入口。答辩主线和 M2 演示所用提交的 CI 均通过，运行链接见上表。
- **C 自测**：v1.2.1 合成生命周期、奇偶投影、现场入口 430 帧 E2E（stub A）、零掩码帧、
  `recording_id` 不一致、B 子进程清理；真实归档 504 帧 E2E。
- **在线回归**：12 组 T01 逐帧回放 vs 离线 **逐字节一致**；真实 A 服务（`live_monitor.py --live`）20/20。
- **现场复跑**：484/849/1031/12-01/12-03/12-13 各录制均有逐帧 CSV + A 时间线（PR #9 评论索引）。
- 复跑命令见各报告首页；数据在 data 分支，按录制编号即可重放。

## 6. 分工

| 成员 | 职责 | 可访问证据 |
|---|---|---|
| **A（应用 · stone140）** | 本地监测入口、状态机（2 s 确认 / 3 s 判空 / 60 s 倒计时）、页面与验收 | `A_stone140_应用与业务/`、`对接事宜/2026-11-24_A_B_C一键检测真机联调.md` |
| **B（采集 · chenhenry0429）** | DEV112P 采集、解码、原始数据归档、真机联调 | 数据分支、`datasets/.../README.md`、各 `采集记录.md` |
| **C（算法 · cy071210）** | M1 占用、M2 姿态（门控/拒识）、在线入口、离线评估与现场诊断 | `C_cy071210_识别算法/`、PR #9、`outputs/` |
| **D（标注与评价 · stone140）** | 标注规范、标签包、占用/延迟评价 | `D_stone140_标注与评价/` |

## 7. AI 工具使用说明

- **工具**：DeepSeek Harness 编码代理（本会话），用于实现、分析脚本、报告草稿与回归命令；
  运行环境为本机工作区，代码与数据都在 Git 仓库内留痕。
- **流程**：需求来自 `对接事宜/` 与 PR 评论 → AI 起草实现/分析 → 本地跑自测与真实录制回放 →
  人工（C）复核数字与结论 → 提交（commit message 写明前后对照）→ CI 验证 → PR 评审。
- **AI 的边界**：
  - 不生成、不修改原始雷达数据；所有数字来自 data 分支的录制与可复跑脚本；
  - 阈值与“是否冻结”由人决定，AI 只给证据与建议（如姿态结论为“不可分、维持 unknown”）；
  - 失败与限制如实记录（857 复入、书本/椅子误报、坐姿不可分均写在报告与已知问题里）；
  - 代码改动必须通过自测 + CI + 至少一次真实录制回放，才进入 PR。
- **本页补充**：A/D 使用 Codex 辅助查找 GitHub 提交、核对录制索引和 CI 状态，并整理答辩版本表。表中的实测结论沿用已归档的现场记录。

## 8. 答辩现场可打开的证据

1. [联调与反馈时间线](../对接事宜/README.md)；
2. [PR #9 的算法迭代与评审记录](https://github.com/chenhenry0429/library-radar-dev112p/pull/9)；
3. [v1.2 与 v1.2.1 对照表](https://github.com/chenhenry0429/library-radar-dev112p/blob/6b9e1fb675b333904600147919821c29d0cbfa46/C_cy071210_%E8%AF%86%E5%88%AB%E7%AE%97%E6%B3%95/outputs/v1.2.1/v1.2.1_comparison.md)；
4. [姿态能力边界与开启条件](https://github.com/chenhenry0429/library-radar-dev112p/blob/e9742c2/C_cy071210_%E8%AF%86%E5%88%AB%E7%AE%97%E6%B3%95/docs/%E5%A7%BF%E6%80%81%E8%83%BD%E5%8A%9B%E8%BE%B9%E7%95%8C%E4%B8%8E%E5%BC%80%E5%90%AF%E6%9D%A1%E4%BB%B6.md)；
5. [GitHub Actions 运行历史](https://github.com/chenhenry0429/library-radar-dev112p/actions)；
6. [数据分支的采集记录与现场标注](https://github.com/chenhenry0429/library-radar-dev112p/tree/data/dev112p-t01-recordings/datasets/DEV112P_T01_test_data)。
