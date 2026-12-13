from pathlib import Path

repo = (Path(__file__).resolve().parent.parent / 'outputs' / 'github-release' / 'library-radar-dev112p').resolve()
files = {}
files['README.md'] = r'''# 图书馆座位占用与坐姿提醒 · DEV112P

面向面对面六人桌、高隔板自习位的小组项目，逐步验证多座位占用管理和个人参考下的姿态变化提示。

**当前阶段：传感器待到货；已有单座离线工具、回放页面和合成数据原型。** 仓库中的演示数据为 `synthetic`，不能作为真实雷达识别效果。

## 谁负责什么，已经做了什么

点击带名字的目录，直接查看该成员的成果、运行入口和下一步任务。

| 负责人 | 工作目录 | 已进入 main 的成果 | 下一步 |
|---|---|---|---|
| [stone140](https://github.com/stone140) · A | [A_stone140_应用与业务](A_stone140_应用与业务/README.md) | 离线回放网页、内置演示和使用说明；可使用已有公共状态处理工具 | 前后端联调和边界场景核对 |
| [chenhenry0429](https://github.com/chenhenry0429) · B | [B_chenhenry0429_雷达与采集](B_chenhenry0429_雷达与采集/README.md) | 已解码数组归档、文件校验、离线打包和读取工具 | 设备到货验收、真实协议与采集接入 |
| [cy071210](https://github.com/cy071210) · C | [C_cy071210_识别算法](C_cy071210_识别算法/README.md) | 数据需求、处理流程/信号链文档、M1 合成输入演示脚本及样例 | 真实载荷适配和独立数据验证 |
| [stone140](https://github.com/stone140) · D | [D_stone140_标注与评价](D_stone140_标注与评价/README.md) | 已约定独立标签格式和评价任务；评价程序尚未提交 | 标注细则、标签校验和评价脚本 |

[查看成果与待办看板](WORK_STATUS.md) · [查看成员与加入方式](TEAM.md) · [查看实际提交贡献](https://github.com/chenhenry0429/library-radar-dev112p/graphs/contributors)

## 目录导航

```text
A_stone140_应用与业务/
  README.md                       A 的成果与任务
  offline_viewer/                  回放网页、内置数据、使用说明
B_chenhenry0429_雷达与采集/
  README.md                       B 的工具索引、到货前后任务
C_cy071210_识别算法/
  README.md                       C 的成果、运行与验证边界
  generate_demo.py                M1 合成数据演示脚本
  docs/                           数据需求、B0/M1、信号链说明
D_stone140_标注与评价/
  README.md                       独立标注和评价任务
shared/                           共享接口入口，字段定义见 contract.py
docs/                             操作手册、验证与架构文档
DEMO_ONLY/                        公共模拟数据，按采集编号存放
modules/                          旧路径兼容入口
radar_offline.py                  全组统一命令入口
offline_state_machine.py          公共 A 状态处理基线
contract.py                      公共字段与严格校验
selftest.py                      公共回归测试
```

负责人目录表示模块职责；文件的实际作者和变更历史仍以 Git 提交为准。根目录 Python/Windows 启动入口继续可用，不为每个成员复制一套公共工具。旧路径对应关系见 [目录迁移说明](docs/directory-guide.md)。

## 先运行一次

建议 Python 3.12，锁定 NumPy 2.3.5（需 Python 3.11+）。在仓库根目录运行：

```powershell
python -m pip install -r requirements.txt
python selftest.py
python radar_offline.py demo --output DEMO_ONLY/my_first_demo
```

Windows 可在准备好环境后双击 `run_demo.cmd`。本次运行输出位于演示目录内的 `output/<recording_id>/demo_run_01/`，包含 `timeline.csv`、`events.csv` 和 `run.json`；同名输出不会覆盖。

查看回放：下载并完整解压仓库，双击 [A 的 offline_viewer/index.html](A_stone140_应用与业务/offline_viewer/index.html)，点击“载入模拟演示”，或选择同一次 A 运行的三个输出文件。GitHub 文件预览页显示源代码，需下载后打开网页。

## 组间怎么交接

```text
B 已解码采集 -> raw.npz + meta.json
                         |
                         v
C 因果算法  -> result.csv + algorithm.json
                         |
                         v
A 离线业务  -> timeline.csv + events.csv + run.json

D 独立标注  -> labels.csv -> 评价（不作为 C 推理或 A 状态处理输入）
```

共享字段由 [contract.py](contract.py) 和 [shared](shared/README.md) 统一维护。v1 每目录只处理一个座位、一段连续采集；真实多座并发和硬件识别仍需验证。

## 操作说明与协作

- [7 页操作手册 PDF](docs/operation-manual.pdf)
- [详细工具说明](README_先读我.md) · [离线接收说明](README_组员离线读取.txt)
- [架构与阶段规划](docs/architecture.md) · [原有验证记录](docs/validation-report.md)
- [如何加入、建分支与提交 PR](CONTRIBUTING.md)

小组成员接受协作者邀请后可创建分支；其他参与者可 Fork 后提交 Pull Request。成员分工与 GitHub Contributors 统计分开，署名和权限说明见 [TEAM.md](TEAM.md)。

真实采集、人员标注、设备序列号、订单、授权文件和厂商工具不随源代码发布。模拟示例保留来源标记。团队尚未选定开源许可证，暂不自动添加 LICENSE。
'''

files['A_stone140_应用与业务/README.md'] = r'''# A · stone140 · 应用与业务

负责人：[@stone140](https://github.com/stone140) · [全组成果看板](../WORK_STATUS.md)

## 已提交的成果

- [x] [离线回放页面](offline_viewer/index.html)：查看已有的占用、姿态、标定、提醒和事件。
- [x] [内置演示数据](offline_viewer/demo-data.js)：用于页面联调。
- [x] [页面使用说明](offline_viewer/使用说明.txt)：文件选择、播放和校验范围。

以上页面成果来自 stone140 已合入的 [f78133f](https://github.com/chenhenry0429/library-radar-dev112p/commit/f78133fd8e33616110529334ac6138850a04c397)。本次移动保持页面和演示数据内容不变。

公共状态处理基线继续位于 [offline_state_machine.py](../offline_state_machine.py)，由根目录 [radar_offline.py](../radar_offline.py) 的 `run-a` 调用。它处理占用会话、离座等待、释放、姿态累计、冷却和复核，不是本次前端提交新增的分类器。

## 怎么打开

下载并完整解压仓库，双击 `offline_viewer/index.html`。`index.html` 与 `demo-data.js` 要放在同一目录。页面可载入内置演示，或导入同一次 A 运行的三个输出文件。

从仓库根目录生成 A 输出的例子：

```powershell
python radar_offline.py run-a DEMO_ONLY/release_demo/20261103_PDEMO_S01_lifecycle_01 --config DEMO_ONLY/release_demo/demo_config.json --output output --run-id viewer_check_01
```

随后在网页同时选择该次输出的 `timeline.csv`、`events.csv`、`run.json`。不要直接将 C 的 `_result.csv` 当成 A 的时间线。

## 输入与输出

输入：C 的 result/meta/algorithm 和 A 的配置；原始 NPZ 仅用于对应校验。

输出：`output/<recording_id>/<run_id>/` 下的 timeline/events/run。页面回放已有输出，不重新推理、不播放声音、不上传本地文件。

## 下一步

- [ ] 用 B/C 的实际交付文件检查整条离线链路。
- [ ] 核对未知、待确认、人工复核、标定失效、EOF 和不同回放速度。
- [ ] 在真实多座接口确定后，再做多座位展示；目前页面按单座运行结果读取。

与 D 的协作：虽然由同一人负责，D 的评价标签仍不能进入 A 的业务运行逻辑。
'''

files['B_chenhenry0429_雷达与采集/README.md'] = r'''# B · chenhenry0429 · 雷达与采集

负责人：[@chenhenry0429](https://github.com/chenhenry0429) · [全组成果看板](../WORK_STATUS.md)

## 已有成果与文件位置

| 成果 | 唯一运行文件 |
|---|---|
| 已解码数组导入、阶段校验、离线打包 | [radar_offline.py](../radar_offline.py)：import-decoded / validate / pack |
| 原始文件字段、维度、时间和逐帧校验 | [contract.py](../contract.py)，与 A/C/D 共享 |
| 组员离线读取 | [read_data.py](../read_data.py) |
| ZIP / 文件夹完整性检查 | [verify_transfer.py](../verify_transfer.py) |
| 配置模板 | [meta_template.json](../meta_template.json) |
| 操作手册与接收说明 | [PDF](../docs/operation-manual.pdf)、[组员接收说明](../README_组员离线读取.txt) |

这些工具属于仓库初始公共基线，保留在根目录以兼容既有命令和离线交付包。本目录负责把 B 的工作、位置和验收集中展示，不另复制一套程序。

## 下一步：设备到货前

- [ ] 收齐适配板卡/固件的手册、数据协议、工具与授权说明、真实样例。
- [ ] 核实供电、电平、引脚、连接配件和数据输出层级。
- [ ] 准备桌组/座位编号、尺寸、安装点与采集场景记录。
- [ ] 让另一名组员在自己的电脑校验并读取模拟交付 ZIP。

## 下一步：设备到货后

- [ ] 完成连接和真实接收；当前尚无 DEV112P 串口抓帧/协议解析实现。
- [ ] 明确真实载荷的维度、dtype、单位、IQ、通道及时间来源。
- [ ] 顺序采集空场、静坐、走动、邻座/过道干扰。
- [ ] 校验 `--stage b` 通过，再交给 C；不把未知透传字节当 ADC，不补造采样时间。

输入：按真实协议解码的 numeric 数组、逐帧时间和完整 meta。输出：同目录下 `<recording_id>_raw.npz` 与 `_meta.json`，以及离线交付 ZIP。
'''

files['C_cy071210_识别算法/README.md'] = r'''# C · cy071210 · 识别算法

负责人：[@cy071210](https://github.com/cy071210) · [全组成果看板](../WORK_STATUS.md)

## 已提交的成果

| 成果 | 文件 |
|---|---|
| B0 / M1 处理方案 | [B0_M1流程草图_v0.3.md](docs/B0_M1流程草图_v0.3.md) |
| 官方处理链与数据通路梳理 | [官方信号处理链梳理_v0.2.md](docs/官方信号处理链梳理_v0.2.md) |
| 给 B 的数据层级需求 | [数据层级需求清单_v0.3.md](docs/数据层级需求清单_v0.3.md) |
| M1 合成输入演示脚本 | [generate_demo.py](generate_demo.py) |
| C→A 演示交付文件 | [20261103_P01_S01_lifecycle_01](../DEMO_ONLY/release_demo/20261103_P01_S01_lifecycle_01/) |

这些成果已通过原有 [PR #2](https://github.com/chenhenry0429/library-radar-dev112p/pull/2) 及后续上传进入 main。迁移保留原提交历史；模拟数据仍统一放在公共 DEMO_ONLY，不在多个成员目录重复归档。

## 演示脚本怎么运行

在**仓库根目录**执行：

```powershell
python C_cy071210_识别算法/generate_demo.py
```

脚本按当前工作目录将文件写到 `outputs/offline_demo/`。输出目录已被 Git 忽略。该脚本生成合成距离谱并进行 M1 原型处理；它的计算输出不是设备实测数据，姿态与标定仍含演示剧本，不代表完整真实分类器。

公共 `radar_offline.py demo` 是另一套接口/业务夹具，不应与本脚本的算法验证混为一谈。C 的新增示例也尚未被默认 CI 当作完整 v1 交付验收，需单独核对格式和标定记录。

## 输入与输出

输入：B 的 raw.npz 与 meta.json，数据级别、轴、单位等须明确；不预设是二维、ADC、点云或距离谱。

输出：result.csv 与 algorithm.json，严格 N 帧对应 N 行，保持帧号和原始时间，预热、无效和拒识也留行。C 提供证据，A 负责业务计时和提醒。

## 下一步

- [ ] 用适配资料和到货实测核对数据通路、字节格式与实际载荷。
- [ ] 将原型整理为可对 B 交付目录运行的因果算法入口。
- [ ] 明确标定记录、质量/未知输出和共享 v1 校验。
- [ ] 先验证真实静坐存在证据，再验证个人参考下的粗姿态。
- [ ] 与 D 约定独立评价，分别报告合成与实测结果。

`feat/c-algorithm-outputs` 若还有独立提交，先与最新 main 比较，再决定迁移/合并；本次目录整理没有额外合并该分支。
'''

files['D_stone140_标注与评价/README.md'] = r'''# D · stone140 · 独立标注与评价

负责人：[@stone140](https://github.com/stone140) · [全组成果看板](../WORK_STATUS.md)

## 当前已有

- [x] 约定独立 labels 文件、区间语义和人员划分原则，见本页及 [共享接口](../shared/README.md)。
- [ ] 标注工具、标签校验器和评价程序尚未提交到 main。
- [ ] 尚无真实实验样本或识别指标；公共 selftest 只验证软件边界。

## 下一步与交付

1. **标注细则**：明确空场、静坐、过渡、经过、挪椅、离座返回及参考/前倾/后靠的定义。
2. **标签文件**：制作模板并校验时间区间，保证与采集相对秒一致。
3. **人员划分**：独立维护匿名人员编号和 split.json，同一人不跨训练/验证/测试。
4. **评价程序**：对齐有效区间，再评估漏检、误报、未知/拒识和事件时间误差。
5. **结果报告**：分别报告 synthetic / measured，写清样本数量、人员划分和参数。

labels.csv 建议表头：

```text
start_timestamp,end_timestamp,seat_id,presence_label,posture_label,event_label,annotator
```

区间左闭右开 `[start,end)`；算法结果不能作为真值，测试标签不能传入 C 推理、C 参考段选择或 A 的运行状态处理。A 和 D 虽由同一成员负责，也保持这一边界。

真实标注与个人信息保存到获准的数据存储，不提交公开仓库。本目录后续存放标注规范和评价代码。
'''

files['WORK_STATUS.md'] = r'''# 谁做了什么 · 成果与待办看板

本页整理日期：2026-11-05。只把已经进入 main 的文件列为已提交成果，后续新增工作请同步更新本页和成员目录。

| 成员 / 模块 | 已有成果 | 证据 / 入口 | 仍未完成 |
|---|---|---|---|
| stone140 / A | 离线回放页面、内置演示、页面说明 | [A 工作区](A_stone140_应用与业务/README.md)、[原提交 f78133f](https://github.com/chenhenry0429/library-radar-dev112p/commit/f78133fd8e33616110529334ac6138850a04c397) | 实测联调、多座展示 |
| chenhenry0429 / B、维护 | 原始数组归档、严格校验、离线交付；仓库、手册和自动测试 | [B 工作区](B_chenhenry0429_雷达与采集/README.md)、[初始公共基线 cfec766](https://github.com/chenhenry0429/library-radar-dev112p/commit/cfec766892e6087c0ffad4ac9aae8d632514aa6c) | 到货连接、透传解码、真实采集 |
| cy071210 / C | 数据需求与流程/信号链文档；M1 合成输入原型和演示包 | [C 工作区](C_cy071210_识别算法/README.md)、[PR #2](https://github.com/chenhenry0429/library-radar-dev112p/pull/2)、[后续提交 8e723d7](https://github.com/chenhenry0429/library-radar-dev112p/commit/8e723d77045a17f110fcbf49b6e8d1e6f12b78a9) | 真实载荷适配、正式算法入口与实测评价 |
| stone140 / D | 已约定独立标签字段和评价边界 | [D 工作区](D_stone140_标注与评价/README.md) | 标注工具、标签校验与评价程序 |
| 全组 / shared | 文件契约、公共状态处理、回归测试和模拟业务流程 | [shared](shared/README.md)、[selftest.py](selftest.py)、[offline_state_machine.py](offline_state_machine.py) | 结合真实数据调整；跨座位协议升级 |

## 当前优先顺序

1. B 在到货前核实资料、连接链路和首次实验记录。
2. A 用公共输出核对回放；D 制作独立标注/评价工具。
3. C 先把真实输入适配与严格接口校验接上，再评价存在/姿态原型。
4. 真实单座闭环后，验证相邻两座，再扩展到六人桌和多桌。

## 如何维护看板

- 新成果写上实际文件、PR 或提交链接；开发分支中的未合入内容单独标注。
- 目录负责人表示职责，不改变已有 Git 作者署名。代码移动保留历史；查看文件时可使用 History 或 `git log --follow -- <文件路径>`。
- 不把文档规划、合成原型、设备实测和实际产品覆盖混写成同一个“完成”状态。
'''

for name, content in files.items():
    path = (repo / name).resolve()
    assert path.is_relative_to(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8', newline='\n')
print(f'Updated {len(files)} team overview documents')
