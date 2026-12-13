# T01 预录 Demo 与答辩分工

12 月 13 日。老师已说明可以用预录视频代替现场演示，选择视频不会扣分。80 秒是组内剪辑建议。视频包含两段真实雷达数据的页面回放、一次误判、一次真实坐姿运算复核和一段模拟提醒。画面有中文字幕，留给同学现场讲解或另录人声。未拍摄真人现场画面。

## 拍摄与播放

1. 先打开 T01_Demo_80s.mp4 确认能全屏播放。若时间有限，直接播放配现场口述即可，不需要启动 ONELAB 或连接雷达。
2. 想加实物镜头，可在片头用手机横拍 5 秒。先拍桌面、椅子和雷达的相对位置，再靠近拍板子与 USB 转串口。只拍设备和本人同意出镜的组员，避开其他读者、桌面账号和设备编号。标注“设备摆位示意”。片头另计时长，后文时间均从原视频起算。
3. 配音时把 MP4 放到剪辑软件的第一条视频轨，从 0 秒开始分段录音。选中文或英文一版即可。建议先试录前 12 秒，确认人声清晰且无回声，再录其余段落。导出为横屏 MP4，H.264，保持原始比例和 25 fps。口播若超时，可在结果定格处延长画面，不改变倒计时倍率。
4. 如果需要从头录屏，双击 T01_Demo自动彩排.html，全屏，开始录制应用窗口后点击开始。空格可暂停或继续，左右键前后跳 5 秒，R 重播。自动彩排按原始数据选取片段，重新排版，时间轴有跳转和定格。没有重新推断占用。剪掉首尾操作，保留来源和倍速。
5. 备用互动页 T01_坐姿复核与模拟提醒.html 使用 PR #19 原页面逻辑及 12 组本地复跑快照。先看 T01-P01，再选“演示 · 模拟数据”，点“跳到提醒”。此页面不连接串口。新页面 20 秒开始前倾、30 秒首次提醒、41 秒出现坐正。旧版离线演示第 33 秒是提醒画面的定位点。
6. 在答辩电脑断网试播，并保留一份本地备份。视频播完再切回 PPT。若跳转失败，用 PPT 第 4 至 6 页的截图讲解。不要让本机端口或现场网络成为播放条件。

## 中文口播

| 视频时间 | 画面和台词 |
| --- | --- |
| 00–06 秒 | 我们用毫米波雷达监测图书馆座位。先看 T01 的真实数据回放。 |
| 06–12 秒 | 读者坐下，系统确认有人，座位变成使用中。 |
| 12–26 秒 | 读者暂时离开，座位会保留一分钟。这里用五倍速回放。请看右下角的剩余时间，倒计时期间，其他人还不能使用这个座位。 |
| 26–31 秒 | 倒计时结束，座位释放，可用数恢复为一。 |
| 31–38 秒 | 第二段实测中，读者在倒计时内坐回，系统取消释放。 |
| 38–44 秒 | 这一次，从坐稳到页面恢复使用，现场秒表记录为一点九三秒。 |
| 44–50 秒 | 后面有一次误判。没人坐回，页面却恢复了占用，原因还在排查。 |
| 50–55 秒 | P01 里有五百六十四帧完成计算，方向仍未验证。 |
| 55–61 秒 | 在两个距离下，前倾、坐直和后靠的信号仍有重叠。 |
| 61–67 秒 | 现在切换到模拟数据，演示坐姿提示。请看右边的计时。 |
| 67–74 秒 | 模拟前倾持续十秒，页面提示读者调整坐姿。 |
| 74–80 秒 | 模拟坐直后，提醒解除。真实坐姿分类还需要独立验证。 |

## English narration

| Video time | Voice-over |
| --- | --- |
| 00–06 s | We use millimeter-wave radar to monitor library seats. Here’s a recording from seat T01. |
| 06–12 s | When a reader sits down, the system marks the seat as occupied. |
| 12–26 s | If the reader steps away, we hold the seat for one minute. This replay runs at five times normal speed. The countdown shows how much time the reader has left to return. |
| 26–31 s | Time runs out, and the seat becomes available again. |
| 31–38 s | In the second recording, the reader returns in time. The system cancels the countdown. |
| 38–44 s | In this case, the display updated 1.93 seconds after the reader sat back down. |
| 44–50 s | Later, we see a false alarm. The seat looks occupied even though nobody returned. |
| 50–55 s | M2 processed 564 frames. That count tells us nothing about accuracy. |
| 55–61 s | At both distances, the signals for leaning forward, sitting upright and leaning back still overlap. |
| 61–67 s | We now switch to simulated data to demonstrate the posture reminder. |
| 67–74 s | After ten seconds of leaning forward, the reader gets a prompt to adjust their posture. |
| 74–80 s | Sitting upright clears the simulated reminder. Real posture recognition still needs independent validation. |

## 交接和验收

| 负责人 | 交付动作 | 验收条件 |
| --- | --- | --- |
| A | 在答辩电脑本地试播 MP4，准备离线网页备用 | 约第 26 秒已释放，第 40 秒恢复使用，第 71 秒模拟提醒，结尾坐正 |
| B | 准备录屏、可选实物片头和配音，保留原片 | 原片与成片分开保存。实测回放、模拟、加速和定格标记清楚 |
| C | 复核坐姿计算与方向分类的区别 | P01 共 840 帧，125 帧等待、151 帧采样、564 帧完成计算。不得将完成数换算成准确率 |
| D | 核对秒表、回放定位和误判表述 | 1.93 秒为单次秒表差。第二段后半约 243 秒无真人坐回，未确定触发原因 |

已在本地完成无声视频导出与全片解码。小组配音或现场讲解选择、最终电脑试播、课程提交与回执待确认。未将该视频作为新增雷达采集入库。

## 复核来源

- [数据索引](https://github.com/chenhenry0429/library-radar-dev112p/blob/ea27613ff73e870ad8d99ca33dc119fbe131f5bd/datasets/DEV112P_T01_test_data/index.json) 共 42 段归档，包含试录。另有本机 17:35:15 未标注录制，329 帧组，名义跨度 63.47 秒，暂不作为展示证据。
- [实测 1 和实测 2](../../../对接事宜/2026-12-12_T01单座占用原型结项说明.md) 使用 12 月 1 日 T01 占用候选 6b9e1fb 的现存回放。实测 1 收到 915 帧，107.8 秒进入等待、168.0 秒释放。实测 2 收到 1,371 帧，136.4 秒等待、162.3 秒恢复使用，后段 243.0 秒出现误恢复。帧时间供定位，现场秒表 167.23 减 165.30 得 1.93 秒。PPT 第 5 页展示的是另一轮误判。
- [坐姿交接记录](../../../对接事宜/2026-12-13_B-C_T01坐姿补测交接.md) 与 [C 的能力说明](https://github.com/chenhenry0429/library-radar-dev112p/blob/e9742c2/C_cy071210_识别算法/docs/姿态能力边界与开启条件.md)。17:01 轮最初的探索分析将 6 段坐直中的 5 段误判为后靠。逐轮重选参考后仍不可稳定分开。不同分析窗口的结果不合并为准确率。
- [PR #19](https://github.com/chenhenry0429/library-radar-dev112p/pull/19) 使用 cbbe1de 的独立副本，本地 7 项接口测试通过、12 组历史录制复核完成。新增 M2 逐帧诊断，实测方向仍未开放。未将该分支合入主线。
- 本机视频 SHA-256 为 `3172b52c4d1b180c4841b8421f5e37d89b38b1c653d793a84761482b5e10dcc5`。[答辩材料和校验清单](../README.md) 已单独整理，演示包在汇报电脑另存。

