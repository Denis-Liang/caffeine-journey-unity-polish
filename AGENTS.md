# Caffeine Journey · Unity 重制

## Unity Polish（米兰咖啡吧）

本目录是独立的新版仓库（Denis-Liang/caffeine-journey-unity-polish），从 UnityRemake 的 0.3.9 工作树复制而来。米兰咖啡师的实际驱动路径（Blender 拍摄、HistoricalToolArms 运行时手臂求解、BarService）以及本轮的镜头、视线、承重和声音修改，见 [MilanPolish](Documentation/MilanPolish.md)。milan.prefab 在每次构建时由 HistoricalStageFactory 重新生成，修改要写进代码或工厂。

## 0.3.9

工作分支为 `codex/kyoto-contact-0.3.9`。复核京都分茶时，请使用从 ZIP 解出的 Windows 玩家和存档中的实际摊位。路边与檐下相机的世界坐标不同。环指接触用可见陶柄三角面测量，并核对壶底离桌期间的每一帧。重烘京都茶摊预制体后，检查其是否包含实际蒙皮的中指和环指采样点。[制作与复查](Documentation/KyotoContact39.md)

## 0.3.8

京都投叶反馈从路边存档的 `kyotoPrepare` 开始。截图出现于稍后的 `kyotoReady`。两个节点之间包含投叶、撤手、注水、合盖和等待。复核请保留整段原速录像，分别测腕部形状、拇指与其余手指到器物表面的距离，以及器物之间的交切。录制方法和存档见[专项记录](Documentation/KyotoWrist38.md)。

## 0.3.7

七站人物表演在 `codex/performance-0.3.7`。从茶房喝茶后的原存档复现玩家镜头，检查说话、听者和等玩家选择三个时段。对话后的空手姿势要和实际器物归属一致。更改面部变形后，用 Blender 重新导入每一份 FBX，再在游戏原灯光下检查闭嘴、张嘴与低头。[制作和复测记录](Documentation/Performance37.md)

## 0.3.6

京都人物接触返修在 `codex/kyoto-contact-0.3.6`。檐下和路边各有一份能直接复现低凳选择的自然存档。用游戏导出的逐帧蒙皮姿态检查接触，分别保留落手、静坐、起手、握杆、松手和收袖的记录。正面、侧面及低角度的完整原速影片与反肩握杆近景使用玩家可达视角。[复测入口](Documentation/Kyoto36.md)

## 0.3.5

本轮分支 `codex/contact-clearance-0.3.5`。统一从正式 ZIP 解出的游戏录三种玩家机位，原片保留动作开始前和结束后的时间。使用可移动的个人测试存档。京都低凳须同时检验檐下与路边分支。[实机复查](Documentation/ContactReview.md)

0.3.4 人物服装与场景接触复查位于 `codex/model-overlap-0.3.4`。复现报告时从封罐和回汤的独立自然存档开始。新旧包使用相同玩家输入方向，场景站位修改如影响推荐视点，还要在普通界面确认说话人的脸和双手可见。检查制作源、Unity 蒙皮及 Windows 实机三处的差异，核对流程见[穿模复查](Documentation/OverlapReview.md)。

0.3.3 使用 `codex/anatomical-motion-0.3.3`。人物动作须同时复核常速侧面实录、最终皮肤形状以及手腕相对前臂的连续转动。京都分茶从可编辑 Blender 源导出，茶室回汤的手部表面采样随预制体生成。人物的指骨位置和真正可见的皮肤分别测量。[动作复查入口](Documentation/MotionReview.md)

0.3.2 的开发分支为 `codex/click-feedback-0.3.2`，玩家操作见[鼠标指引](Documentation/ClickFeedback-Player.md)。复现鼠标问题时请使用独立的 `-journey-qa-profile`。先在 Windows 游戏中点受影响的按钮和实物，再核对人物动作、存档中的进度及下一节点。玩家的三个存档槽留给本人使用。

0.3.1 的工作分支是 `codex/drag-look-0.3.1`。玩家在普通窗口按住鼠标右键拖动才转头，左键操作器物。此版本的校验和与实录存于 `Evidence/CameraPerformance/0.3.1`，旧版自由观察录像以 0.3.0 标识。

0.3.0 在现有工作树的 `codex/camera-performance-0.3.0` 分支制作。0.2.0 的分支 `codex/art-rework-0.2.0` 和交付提交 `b4b86b9` 保留。0.1.0 的交付记录为 `902f5c8`。正式原速录像必须使用从拟交付 ZIP 解压、文件逐一核验的 Windows 游戏，分别保留旧推荐机位与新版可达侧面。相机读数只用作观测，转动输入由真实鼠标或游戏键盘处理。

0.1.0 保留在 `remake/unity-humanistic`。原点为 `humanistic-studio-v3.3^{commit}`，完整 SHA 为 `0bba0debc3d4352c900c4167f5fe688e9da93df7`。保留原版文件和人文论点原文。启动或恢复工作前先读 IMPLEMENTATION_STATUS、CONTENT_PARITY、ASSET_MANIFEST、QUALITY_REPORT 和 NEXT_ACTIONS，然后核对 worktree、构建和真实证据。

原游戏入口 `game/index.html` 决定哪些旧模块是对照基线。已批准的后续计划与可运行的原版行为分别登记。来源或论点出现实质冲突时保留原件并向用户说明。历史复原、原创叙事和化学示意须可区分。

`UnityRemake/` 为 Unity 工程，`Production/` 保存可编辑 Blender 源与制作工具，`Evidence/` 存真实测试结果，`Documentation/` 存参考。人物、动作和场景模型按文件分工，一个源文件由一个制作者写入。一个工程仅运行一个 Editor。提交 Unity 的 .meta 与锁定包版本，工作目录和临时构建见 .gitignore。Git LFS 仅作用于新制作目录的指定二进制文件。

逐阶段记录实际核过的版本、接触点、语言、分支、构建、画面和帧时。只有同一冻结构建的运行证据可以用于正式交付。允许先建立和检验下游工具，但阶段结论以验收门槛为准。账号、付费和重大内容决策按用户授权边界处理。

