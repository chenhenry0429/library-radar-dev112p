# 图书馆座位占用与坐姿提醒 · DEV112P

用毫米波雷达判断图书馆自习座位是否有人、何时离座。项目先在有高隔板的自习桌上验证单个座位，后续再验证相邻座位，并探索坐姿变化提醒。

**截至 2026 年 12 月 13 日，T01 单座占用原型已跑通真机采集、逐帧识别和页面显示。** 数据分支已归档 **42 段雷达录制**，含正式实验、复测、试录和干扰对照。已有真机案例覆盖入座、离座倒计时、释放以及真人回座。空座误恢复仍待排查，坐姿提醒已可用模拟数据展示页面流程。

[**下载答辩包**](deliverables/T01/outputs/T01_Demo答辩包_含视频和台词.zip) · [80 秒视频](deliverables/T01/outputs/T01_Demo_80s.mp4) · [答辩 PPT](deliverables/T01/outputs/T01单座监测_12月14日答辩版.pptx) · [版本控制与个人贡献](B_chenhenry0429_雷达与采集/版本控制与成果.md) · [公开成果目录](deliverables/T01/README.md)

[结项说明与实测证据](对接事宜/2026-12-12_T01单座占用原型结项说明.md) · [答辩操作与提词](对接事宜/2026-12-09_T01单座原型交付收口.md#a-的上台操作顺序) · [数据索引](https://github.com/chenhenry0429/library-radar-dev112p/blob/data/dev112p-t01-recordings/datasets/DEV112P_T01_test_data/README.md) · [成员与贡献](TEAM.md)

## 系统怎么工作

~~~mermaid
flowchart LR
    B["B · 雷达采集<br/>记录原始回波"] --> C["C · 识别算法<br/>输出占用证据"]
    C --> A["A · 座位状态<br/>生成回放与事件"]
    C --> E["计算误报、漏报和延迟"]
    D["D · 独立标注<br/>记录现场座位状态"] --> E
~~~

## 真实数据验证到哪一步

| 验证内容 | 已有结果 | 证据 |
| --- | --- | --- |
| **采集与解码** | ONELAB 采集 DEV112P 的 1DFFT 数据。归档包含原始 I/Q 数据、有效 chirp 掩码、元数据和各组采集记录。 | [42 段录制及数据字典](https://github.com/chenhenry0429/library-radar-dev112p/blob/data/dev112p-t01-recordings/datasets/DEV112P_T01_test_data/README.md) |
| **单座占用与离座** | 候选 `6b9e1fb` 已验证持续空座后倒计时释放、真人回座取消倒计时，以及空座误恢复的失败案例。三条现场录制的离线状态复跑与日志一致。 | [实测结果与逐组证据](对接事宜/2026-12-12_T01单座占用原型结项说明.md#可放进报告的验收结论) |
| **坐姿** | P02、P04 及 12 月 13 日补测包含前倾、坐正、后靠。同步复核后，三类特征仍有重叠。M2 保持「未知」，提醒界面用模拟数据演示。 | [坐姿算法诊断](C_cy071210_识别算法/outputs/posture-v01/posture_v01_diagnostics.md) · [补测与复核结论](对接事宜/2026-12-13_B-C_T01坐姿补测交接.md#组内复核结论与答辩口径) |

P01 的 840 帧基线与首轮分析保留为早期开发证据。 [P01 A 端复验](对接事宜/2026-11-17_C占用基线v0.2_A端复验.md) · [首轮算法报告](C_cy071210_识别算法/outputs/t01-p01/verification_report.md)

## 怎么看页面演示

1. [下载仓库 ZIP](https://github.com/chenhenry0429/library-radar-dev112p/archive/refs/heads/main.zip) 并完整解压。
2. 双击 `A_stone140_应用与业务/offline_viewer/index.html`。
3. 点击 **载入模拟演示**，查看座位状态和事件随时间变化。页面内置示例为合成数据。

[应用使用说明](A_stone140_应用与业务/README.md) · [操作手册 PDF](docs/operation-manual.pdf)

<details>
<summary>运行命令行演示</summary>

使用 Python 3.12，在仓库根目录运行：

~~~powershell
python -m pip install -r requirements.txt
python selftest.py
python radar_offline.py demo --output DEMO_ONLY/my_first_demo
~~~

输出为同一次运行的 `timeline.csv`、`events.csv` 和 `run.json`，可一起导入回放页面。Windows 也可运行 `run_demo.cmd`。

</details>

## 后续验证

1. **单座稳定性**。用带动作标注的样本检查空座误恢复、离座释放延迟和静坐漏检。
2. **坐姿与多座**。按坐正、前倾、后靠的实际标注判断信号能否区分，再验证实时提醒和相邻座位串扰。

[分工与待办](WORK_STATUS.md) · [成员与贡献](TEAM.md) · [过程证据（版本控制/分工/AI 使用）](docs/过程证据_版本控制与AI使用.md) · [项目架构](docs/architecture.md) · [共享字段](shared/README.md) · [协作说明](CONTRIBUTING.md)
