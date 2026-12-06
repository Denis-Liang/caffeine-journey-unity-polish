# 续作入口

## 从 0.3.9 恢复

从茶则还在桌面时的京都存档开始，用左键依次点竹茶则、白水注和棕壶。放水注要看靠桌的余指与已着桌的器足，斟第二盏时可从工作手一侧看环指，收肘时可沿深蓝袖褶观察。独立测试存档的位置和原速时间点见[京都复查](Documentation/KyotoContact39.md)。

## 从 0.3.8 恢复

进入京都选择路边邀请，等选项出现，依次用左键点竹茶则、白陶水注、棕壶。按住右键拖到卖茶人右手一侧，能看到握柄前的手腕、茶则越过壶口和落桌后的松指。按 Home 可回到反馈截图的方向。檐下可重走相同流程。[Windows 复测和原速对照](Documentation/KyotoWrist38.md)

## 从 0.3.7 恢复

使用 `codex/performance-0.3.7` 及 `Evidence/Performance37/Release/frozen-build.json` 中的制作提交。反馈茶房时同时记下存档节点、视角和角色正在做的事。在正式包内复现后，可按原录像的时间点回到同一段落。[实机复查入口](Documentation/Performance37.md)

## 从 0.3.6 恢复

进入京都旅人茶摊，选择低凳让客，再继续递茶。按住鼠标右键拖动可直接从侧面观察，Home 回到推荐机位。檐下和路边使用不同摆位，两份自然存档、逐帧结果和原速影片的入口见[京都复查](Documentation/Kyoto36.md)。旧版 0.3.5 仍在独立交付目录。

## 从 0.3.5 恢复

打开 `Delivery/0.3.5/Windows/Caffeine Journey/Caffeine Journey.exe`。从原存档复核时，江南选摊凉、封罐，京都通过路旁或檐下邀请脚夫坐矮凳。[操作与观察位置](Documentation/ContactReview.md)

## 从 0.3.4 恢复

打开 `Delivery/0.3.4/Windows/Caffeine Journey/Caffeine Journey.exe` 可试玩。与 Windows 包对应的 Unity、FBX 和 Blender 源修订号见[发行记录](Evidence/OverlapReview/Release/frozen-build.json)。复测衣料时从原存档检验正侧面，复测行走时让脚踩到桥板与地面交界，杯口检查同时读取真实皮肤、瓷壁和液面。[复测入口](Documentation/OverlapReview.md)

## Windows 0.3.3

运行 `Delivery/0.3.3/Windows/Caffeine Journey/Caffeine Journey.exe`。发行游戏的工程提交是 `8cf245e`。用同一份剧情存档从侧面复查时，可按 [动作试玩](Documentation/MotionReview.md) 查找相应的握持、交接、倾注及撤手时刻。读者使用个人存档，开发复演使用独立目录。

京都扁担交接使用演员可见的皮肤与布衣网格复测。脚夫在场景中有非等比缩放，发行工程已包含相应的蒙皮坐标校正。复现时从课堂路线选择让客人先歇脚，再从前后两个侧面看接担。另选矮凳路线，观察脚夫侧跨让出落担位置。

## Windows 0.3.2

当前游戏从 `Delivery/v0.3.2-final/Windows/Caffeine Journey/Caffeine Journey.exe` 启动。继续开发使用 `codex/click-feedback-0.3.2`。复查半步存档时可先提柄退出，再回到同一存档单击落柄，核对翻数与锅柄姿势。分支、分辨率、手势和前台输入的原始记录位于 `Evidence/ClickReview`。[鼠标操作](Documentation/ClickFeedback-Player.md) · [逐文件校验](Evidence/ClickReview/Final/windows-package.json)

复现特定步骤时，在试玩包的 `鼠标逐步验收.csv` 搜索画面原句，沿该行的选项和目标节点操作。旧新对照记录使用同一份自然炒锅存档。源码、可编辑模型与正式 Windows 游戏可按 [冻结版本](Evidence/ClickReview/Final/frozen-build.json) 核对。

## Windows 0.3.1

最新鼠标操作及发行程序见[试玩指引](Documentation/DragView-Player.md)。恢复制作从 `codex/drag-look-0.3.1` 开始。0.3.0 的成品和验收录像可在原交付目录单独打开。

## 0.3.0 验收与恢复制作

Windows 0.3.0 的正式源码在提交 `1c669b1a13c3a760470b3b785dd6a8426d250d26`。双击 `Delivery/v0.3.0/Windows/Caffeine Journey/Caffeine Journey.exe` 试玩，可在 `Delivery/v0.3.0/Review/index.html` 切换原片。继续开发前，先比对正式包内的 170 份文件，再从这次冻结的模型与场景继续。[正式构建身份](Evidence/CameraPerformance/Release/frozen-build.json)

开发分支为 `codex/camera-performance-0.3.0`，旧版交付分支 `codex/art-rework-0.2.0` 保留。普通窗口操作脚本在 `Tools/CameraReview`；验收时使用自建存档目录，录像与专用显存测试分开。正式看片入口在交付目录的 `Review/index.html`，玩家操作见[试玩指引](Documentation/CameraPerformance-Player.md)。

## 0.2.0 最终验收入口

1. 在 `Delivery/v0.2.0` 启动 `Windows/Caffeine Journey/Caffeine Journey.exe`。京都重访在封面按 **3**。三个验收操作及两种完整路线的入口见[玩家指引](Documentation/ArtRework-Player.md)。
2. 打开同目录下的 `Comparison/index.html`，可以逐站选择入场、动作、侧面或两版原速录像。每站的观察、实际改动及资料出处见[返工记录](Documentation/ArtRework.md)。
3. 恢复开发时使用 `codex/art-rework-0.2.0`，游戏工程冻结在 `bb06d31c67070b6701ec1585373457e6b3451234`。后续提交保存验收材料。核对[冻结版本](Evidence/ArtRework/Release/frozen-build.json)、[已知画面局限](Documentation/ArtRework-KnownIssues.md)及[质量报告](QUALITY_REPORT.md)。

## 0.1.0 的独立验收与恢复

1. 验收现有版本请从 [交付说明](Documentation/Delivery.md) 开始。首选京都重访，随后使用个人或课堂入口。原版和 Unity 重制分别保留独立存档。
2. 恢复制作时，发行游戏的冻结点为 `7a771eee0c0d6a14e50b2c03b84936d05c59101a`，其后的提交补充验收与打包资料。使用 `remake/unity-humanistic`，保留既有 LFS 文件和历史标签。
3. 独立复验可为每次测试新建输出和存档配置，使用 `Tools/Run-PresentedRoute.ps1` 的 Highlights、Performance、Kyoto 模式。以 [逐趟结果](Evidence/Native/Candidate-C/coverage-matrix.json)、[伦敦双语读报复现](Evidence/Performers/London-C) 和 [实际帧时](QUALITY_REPORT.md) 为对照。
4. 后续若指定新的服制模型、授权配音或目标设备，按 [设计稿](Documentation/GameDesign.md) 记录作者验收意见与新范围。

