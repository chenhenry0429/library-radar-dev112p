# T01 单座原型版本与提交索引

2026 年 12 月 13 日，核对主线 [`39b2191`](https://github.com/chenhenry0429/library-radar-dev112p/commit/39b2191777518aaff8fb4986776e4488806cc7eb)、数据分支 [`ea27613`](https://github.com/chenhenry0429/library-radar-dev112p/commit/ea27613ff73e870ad8d99ca33dc119fbe131f5bd) 和 PR #1 至 #20。18 项已合并，#9 和 #19 在核对时仍开放。下表按 PR 发起人分组。每行都可打开原始提交、合并差异及讨论，实际署名以 Git 记录为准。

## 答辩复现清单

| 用途 | 固定提交 | 复查方法 |
| --- | --- | --- |
| 集成代码与演示说明 | [`ab0c3b5`](https://github.com/chenhenry0429/library-radar-dev112p/commit/ab0c3b51bdca16eab31b029507edb52480c8aa7b) | [预录分工](https://github.com/chenhenry0429/library-radar-dev112p/blob/ab0c3b51bdca16eab31b029507edb52480c8aa7b/对接事宜/2026-12-13_T01预录Demo与答辩分工.md) |
| 占用候选 M1 v1.2.1 | [`6b9e1fb`](https://github.com/chenhenry0429/library-radar-dev112p/commit/6b9e1fb675b333904600147919821c29d0cbfa46) | 参数 `41f8a9e6+online-v0.1`，按 [PR #18](https://github.com/chenhenry0429/library-radar-dev112p/pull/18) 用同一录制对照状态时间线 |
| B 的数据与 D 的现场标注 | [`ea27613`](https://github.com/chenhenry0429/library-radar-dev112p/commit/ea27613ff73e870ad8d99ca33dc119fbe131f5bd) | [42 段录制索引](https://github.com/chenhenry0429/library-radar-dev112p/blob/ea27613ff73e870ad8d99ca33dc119fbe131f5bd/datasets/DEV112P_T01_test_data/index.json)，含试录、复测和干扰对照 |
| M2 答辩诊断 | [`cbbe1de`](https://github.com/chenhenry0429/library-radar-dev112p/commit/cbbe1de5f1c2d64f298263756c829f0b53c851b8) | 实测方向保留未知，用明确标记的模拟数据演示提醒 |
| M2 后续试用 | [`7e10f0f`](https://github.com/chenhenry0429/library-radar-dev112p/commit/7e10f0f22fed12b0fbb06ac51d8a4ebaa3f9de9d) | #19 在前一提交基础上开放试用。P01 回放验证了触发与页面同步，真实方向分类和现场提醒仍待验收 |

复核现场时，先查录制编号、版本与参数，再对照 A 的事件帧、C 的逐帧输出和 D 的现场秒表。12 月 1 日录制后缀 `101104` 第 868 帧释放，`110245` 第 839 帧恢复占用，`095645` 第 840 帧误取消倒计时。[现场记录和结论](https://github.com/chenhenry0429/library-radar-dev112p/blob/39b2191777518aaff8fb4986776e4488806cc7eb/对接事宜/2026-12-12_T01单座占用原型结项说明.md)

## 按成员查看版本

日期为上海时间，已合并项取合并日期，开放项取分支末次提交日期。分支提交列是本次核对时该 PR 的头提交。点击 PR 编号可查完整提交序列。

### A 应用与 D 标注评价（stone140）

[主线作者记录](https://github.com/chenhenry0429/library-radar-dev112p/commits/main/?author=stone140)

| 日期 | PR | 版本与变更 | 分支提交 | 主线合并 |
| --- | --- | --- | --- | --- |
| 11-05 | [#1](https://github.com/chenhenry0429/library-radar-dev112p/pull/1) | 搭建离线前端，展示座位状态 | [`f78133f`](https://github.com/chenhenry0429/library-radar-dev112p/commit/f78133fd8e33616110529334ac6138850a04c397) | [`3a48bb1`](https://github.com/chenhenry0429/library-radar-dev112p/commit/3a48bb155ed6960c899d4b1511d2ed4dfcb0e6cb) |
| 11-18 | [#4](https://github.com/chenhenry0429/library-radar-dev112p/pull/4) | D v0.1.0 独立标注、划分及评价工具 | [`f5e1a61`](https://github.com/chenhenry0429/library-radar-dev112p/commit/f5e1a6177b255a504db7de838e0333a667bbab40) | [`ce2c212`](https://github.com/chenhenry0429/library-radar-dev112p/commit/ce2c21263bde36b6523950a882bf396c9c87b5be) |
| 11-19 | [#5](https://github.com/chenhenry0429/library-radar-dev112p/pull/5) | A v0.1.0 接收实时帧 | [`714c354`](https://github.com/chenhenry0429/library-radar-dev112p/commit/714c354d0e740e10e72a7cf943431979c56173d9) | [`2b014a5`](https://github.com/chenhenry0429/library-radar-dev112p/commit/2b014a55e5b6f5708e030610085fcfacd9024647) |
| 11-19 | [#6](https://github.com/chenhenry0429/library-radar-dev112p/pull/6) | A v0.1.1 统一监测和离线回放 | [`22e76ce`](https://github.com/chenhenry0429/library-radar-dev112p/commit/22e76ced11c214ce1ec8bc4e57ad1e5a8444a14c) | [`23e3a0d`](https://github.com/chenhenry0429/library-radar-dev112p/commit/23e3a0d72d44eb8e6a6fba3da4b8b85756ca046c) |
| 11-19 | [#7](https://github.com/chenhenry0429/library-radar-dev112p/pull/7) | A v0.2.0 补充异常、计时和事件反馈 | [`49c4727`](https://github.com/chenhenry0429/library-radar-dev112p/commit/49c4727fe56935ed4b5ed9d596d7ec554c2d40b4) | [`7a914ef`](https://github.com/chenhenry0429/library-radar-dev112p/commit/7a914eff5335721e82bade96744d7ecf47bfb95d) |
| 11-19 | [#8](https://github.com/chenhenry0429/library-radar-dev112p/pull/8) | A v0.3.0 增加使用者视图 | [`4e2b888`](https://github.com/chenhenry0429/library-radar-dev112p/commit/4e2b8885086d363cea319038de73361c31df31fc) | [`4fcbddf`](https://github.com/chenhenry0429/library-radar-dev112p/commit/4fcbddf3839b3bb77a2721fb1647b6bb5bccafb3) |
| 11-24 | [#10](https://github.com/chenhenry0429/library-radar-dev112p/pull/10) | A v0.4.0 增加启停控制及联调清单 | [`eb4a7e6`](https://github.com/chenhenry0429/library-radar-dev112p/commit/eb4a7e61273654800a4c431ac4696ce2bcb896b2) | [`cb400e6`](https://github.com/chenhenry0429/library-radar-dev112p/commit/cb400e6981c10cd34623a1391f2669497d7a8cf4) |
| 11-24 | [#12](https://github.com/chenhenry0429/library-radar-dev112p/pull/12) | A v0.5.0 从使用者页面启动 ONELAB 采集 | [`2dc7bd5`](https://github.com/chenhenry0429/library-radar-dev112p/commit/2dc7bd518a149af7bb4990fc61563b8994311d70) | [`1bea3e5`](https://github.com/chenhenry0429/library-radar-dev112p/commit/1bea3e5fb95746eac686b4ae353e01cb9fbd8c61) |
| 11-24 | [#13](https://github.com/chenhenry0429/library-radar-dev112p/pull/13) | 集成 C 的现场入口，核对 A 的逐帧回执 | [`3422292`](https://github.com/chenhenry0429/library-radar-dev112p/commit/3422292c75da62c99907a28dd9afe84fea5554a4) | [`d58edc8`](https://github.com/chenhenry0429/library-radar-dev112p/commit/d58edc80d1a955944e0368c7f3a69f2e3adb1948) |
| 11-26 | [#14](https://github.com/chenhenry0429/library-radar-dev112p/pull/14) | 确定第二轮 A/D 复验分工 | [`7c5fbda`](https://github.com/chenhenry0429/library-radar-dev112p/commit/7c5fbda0f7d891ab260c1187f9e9ec4b6e09ff1b) | [`60fa1f7`](https://github.com/chenhenry0429/library-radar-dev112p/commit/60fa1f7493c77f5a38b1f3c01b5fe397ed99c9f1) |
| 11-26 | [#15](https://github.com/chenhenry0429/library-radar-dev112p/pull/15) | D 保存第二轮现场计时记录 | [`1e91cc9`](https://github.com/chenhenry0429/library-radar-dev112p/commit/1e91cc9c50cc6925ba42f412b57751989a30f1ca) | [`11389ad`](https://github.com/chenhenry0429/library-radar-dev112p/commit/11389ad445fccfac4a5f7b3cc1fa81be5ee88d7d) |
| 11-28 | [#16](https://github.com/chenhenry0429/library-radar-dev112p/pull/16) | 统一控制台，补齐真机配置说明 | [`825fa81`](https://github.com/chenhenry0429/library-radar-dev112p/commit/825fa81dd5969cdb9e0aae223dc90c126c625c1a) | [`f20b45e`](https://github.com/chenhenry0429/library-radar-dev112p/commit/f20b45e5c78ba137547da680bb1dae9f5c0e22c3) |
| 11-28 | [#17](https://github.com/chenhenry0429/library-radar-dev112p/pull/17) | A 回放实测并向 C 反馈异常帧 | [`bd4dc8a`](https://github.com/chenhenry0429/library-radar-dev112p/commit/bd4dc8aefee2ed9b53e13783b0e6078d28051a1a) | [`da3d541`](https://github.com/chenhenry0429/library-radar-dev112p/commit/da3d54116054196e3b7c63bc76287d882882025d) |
| 11-28 | [#18](https://github.com/chenhenry0429/library-radar-dev112p/pull/18) | A 用固定参数对照同一段录制 | [`757d96f`](https://github.com/chenhenry0429/library-radar-dev112p/commit/757d96f7ae0818095566ff36e015ff714401c725) | [`fc33ad6`](https://github.com/chenhenry0429/library-radar-dev112p/commit/fc33ad645d3640cf4b8ff15a864d3a6a865bcfc6) |
| 12-13 | [#19](https://github.com/chenhenry0429/library-radar-dev112p/pull/19) | 接入 M2 逐帧诊断、试用提醒和跨页同步回放 | [`7e10f0f`](https://github.com/chenhenry0429/library-radar-dev112p/commit/7e10f0f22fed12b0fbb06ac51d8a4ebaa3f9de9d) | 开放中 |

### B 设备与采集（chenhenry0429）

[主线作者记录](https://github.com/chenhenry0429/library-radar-dev112p/commits/main/?author=chenhenry0429)

| 日期 | PR | 版本与变更 | 分支提交 | 主线合并 |
| --- | --- | --- | --- | --- |
| 11-17 | [#3](https://github.com/chenhenry0429/library-radar-dev112p/pull/3) | 整理面向导师的项目首页 | [`0845770`](https://github.com/chenhenry0429/library-radar-dev112p/commit/0845770137bc2fc60244fd4eb694c262e0189a50) | [`c650226`](https://github.com/chenhenry0429/library-radar-dev112p/commit/c650226b5eb8f139531ee8d0f8ea069838d75025) |
| 11-24 | [#11](https://github.com/chenhenry0429/library-radar-dev112p/pull/11) | 接通 DEV112P 采集桥接程序 | [`a6aac89`](https://github.com/chenhenry0429/library-radar-dev112p/commit/a6aac894982310e9afc7f0b27807ccf68162a35d) | [`3717233`](https://github.com/chenhenry0429/library-radar-dev112p/commit/37172333ae9009d7540dbf1644b1d8b99e5dcb27) |

### C 识别算法（cy071210）

[主线作者记录](https://github.com/chenhenry0429/library-radar-dev112p/commits/main/?author=cy071210)

| 日期 | PR | 版本与变更 | 分支提交 | 主线合并 |
| --- | --- | --- | --- | --- |
| 11-05 | [#2](https://github.com/chenhenry0429/library-radar-dev112p/pull/2) | 提交算法设计与 M1 合成生命周期示例 | [`3610441`](https://github.com/chenhenry0429/library-radar-dev112p/commit/36104410839e7cab5475ad618dcce78d60eefe4a) | [`4dedd4d`](https://github.com/chenhenry0429/library-radar-dev112p/commit/4dedd4d2d42febcc35de8866a388abf417cc8ec8) |
| 12-13 | [#9](https://github.com/chenhenry0429/library-radar-dev112p/pull/9) | M1 v1.2.1 改进判空和入座判断，保留诊断记录 | [`6ba63bc`](https://github.com/chenhenry0429/library-radar-dev112p/commit/6ba63bceb30f4ad891fb25e828430d7b688879ab) | 开放中 |
| 12-13 | [#20](https://github.com/chenhenry0429/library-radar-dev112p/pull/20) | 汇总过程证据、成员分工、AI 使用及答辩快照 | [`9a272ad`](https://github.com/chenhenry0429/library-radar-dev112p/commit/9a272ad517dbcf97d7cfc7ce67165aa17f4a86c1) | [`39b2191`](https://github.com/chenhenry0429/library-radar-dev112p/commit/39b2191777518aaff8fb4986776e4488806cc7eb) |

## B 的数据归档与 C 的算法修订

| 日期 | B 的数据提交 | 现场记录 |
| --- | --- | --- |
| 12-01 | [`c7e4291`](https://github.com/chenhenry0429/library-radar-dev112p/commit/c7e429186706f13fb522ed1ef37b612a6c497f09) | 核对空座误恢复和持续无人对照 |
| 12-01 | [`16ad5bb`](https://github.com/chenhenry0429/library-radar-dev112p/commit/16ad5bb6857b69a4d969cb315784eae13aee3ce3) | 归档真人正面回座和移椅录制 |
| 12-03 | [`4bb5f00`](https://github.com/chenhenry0429/library-radar-dev112p/commit/4bb5f005661679e85f9f4f753eda5becabb2051a) | 补记书本对照的倒计时读数 |
| 12-13 | [`4317435`](https://github.com/chenhenry0429/library-radar-dev112p/commit/431743516e41e01671a16afc720338666636fba2) | 单人三轮坐姿保持与动作标注 |
| 12-13 | [`ac11f08`](https://github.com/chenhenry0429/library-radar-dev112p/commit/ac11f08d0ceabd2ecda7dbc88d6a2c1f6708f6f5) | 记录纯椅前移 15 cm，现场未打开页面 |
| 12-13 | [`ea27613`](https://github.com/chenhenry0429/library-radar-dev112p/commit/ea27613ff73e870ad8d99ca33dc119fbe131f5bd) | 40 cm 坐姿同步复测与留轮分析 |

| 日期 | C 的算法提交 | 变更与复验对象 |
| --- | --- | --- |
| 11-21 | [`9450e0b`](https://github.com/chenhenry0429/library-radar-dev112p/commit/9450e0b36dd0c9fa3c2ebf127f3372629853b65e) | 从 v1.2 基线改进入场标定、奇偶采样分离和离座判空 |
| 11-21 | [`ab409fd`](https://github.com/chenhenry0429/library-radar-dev112p/commit/ab409fdcdae21b8c93aef4794bb0daa92aa144c8) | 针对 484 帧录制开场误报调整规则 |
| 11-24 | [`f910578`](https://github.com/chenhenry0429/library-radar-dev112p/commit/f910578d43244e9f28397b0ce9feafe91997a904) | 接入 B 的实时帧流 |
| 11-26 | [`a2ea0aa`](https://github.com/chenhenry0429/library-radar-dev112p/commit/a2ea0aace131256d97c8bcf513d70a0b9cbb5a2c) | 849 帧样本的走远判空延迟由 22.2 秒降至 12.1 秒 |
| 11-26 | [`6e06fd3`](https://github.com/chenhenry0429/library-radar-dev112p/commit/6e06fd348e3333d63d6e3c8e550d96f833970a18) | 修正置信度含义，使其对应最终判定 |
| 11-28 | [`f3498e1`](https://github.com/chenhenry0429/library-radar-dev112p/commit/f3498e11a18945f9f7dd73e1f52051a7ebd33a26) | 用背景特征再次核验入座，处理提前占用 |
| 11-29 | [`6b9e1fb`](https://github.com/chenhenry0429/library-radar-dev112p/commit/6b9e1fb675b333904600147919821c29d0cbfa46) | 补齐第二轮复验包与算法描述，固定实测候选 |

## 证据与更新方式

- [主线历史](https://github.com/chenhenry0429/library-radar-dev112p/commits/main/) · [采集历史](https://github.com/chenhenry0429/library-radar-dev112p/commits/data/dev112p-t01-recordings/) · [算法分支](https://github.com/chenhenry0429/library-radar-dev112p/pull/9/commits) · [M2 试用](https://github.com/chenhenry0429/library-radar-dev112p/pull/19/commits) · [自动测试](https://github.com/chenhenry0429/library-radar-dev112p/actions)
- [过程与 AI 使用](过程证据_版本控制与AI使用.md) · [组员分工](../TEAM.md) · [交接记录](../对接事宜/README.md)
- 以后更换演示版本时，在新记录中附提交 SHA、参数版本、录制编号、复验结果与 PR 状态。保留既有快照，方便按当时条件重放。
