# 咖啡因之旅 · Unity 人文重制

本目录中的 Unity 工程从 `humanistic-studio-v3.3` 另建。内容入口有个人、课堂及京都重访，剧情、论点和出处冻结于 `CONTENT_LOCK.md`。Unity 代码独立实现任务流、人物、动画、空间交互、存档、历史档案和展柜。

## 本机打开

从本地 Windows 包运行 `Caffeine Journey.exe`，分发时复制同目录的数据文件、DLL 和 Mono 运行库。所有剧情、档案内容、材料、字体和声音均在本地。档案中的原始来源链接按玩家选择打开。

使用 Unity Hub 将 `UnityRemake` 作为工程目录。编辑器版本 `6000.3.30f1`，桌面 URP。首个场景为 `Assets/Scenes/Journey.unity`。美术源在 `Production` 中，能用 Blender 5.2.5 LTS 单独打开。原作的历史制作记录仍留在仓库。

## 操作

### 工程目录

| 位置 | 内容 |
| --- | --- |
| UnityRemake/Assets/Scenes | Unity 启动场景 Journey.unity |
| UnityRemake/Assets/Scripts/Journey、Validation | 第三人称移动、任务状态、器物、相机、存档及发行版的可选验收入口 |
| UnityRemake/Assets/Art、Materials、Prefabs | Blender 导出模型、角色、可复用材质与场景对象 |
| UnityRemake/Assets/Audio、Resources/Sound | 实际游戏播放的环境声与操作声 |
| UnityRemake/Assets/UI、Resources/JourneyUI.uss | UI Toolkit 面板、版式与交互样式 |
| UnityRemake/Assets/Resources/JourneyGraph.json、Typography | 中英文对应的论点、台词、档案、来源、显示字体与许可；语言同属一个节点，可在现场切换 |
| UnityRemake/Assets/Resources/World、Settings | 各站的场景预制件、URP 和分级设置 |
| Production、Tools、Evidence | 可编辑美术、重复构建工具，以及源对照、实机动作和性能证据 |

### 键鼠

| 操作 | 键鼠 |
| --- | --- |
| 个人、课堂、京都重访 | 主菜单用鼠标或数字 1、2、3 |
| 走到茶园、石径或书案，调整观察方向 | WASD；按住鼠标右键拖动环顾。走路时参考场景中的目的地 |
| 检查、拿取、放下、作出选择 | 点击故事对应的器物或屏幕选项。键盘用 Tab 选择，E 或 Enter 确认 |
| 实验操作 | 左右方向键旋转或调节；炒锅用上下方向键提起与落下。支持直接操作的器物可点选或拖动 |
| 阅读档案与返回 | J 打开档案架，Esc 返回当前剧情；档案页内用按钮翻页 |
| 语言、声音与暂停 | L 切换中文与英文，M 切换声音，Esc 暂停 |
| 京都重访 | 独立入口保存已备茶检查点；暂停菜单提供回到备茶进度的选项 |

游戏使用三份独立的本地存档。课堂路线从分子开始并增加引导问题。京都的首位来客、腾手方式及第二碗分别留在本模式的记录中。浏览器旧档导入属于单列迁移项。

## 重建

在已安装 Git LFS 的机器上取得此分支及其 LFS 对象。Unity 的输入、URP 和 Pipeline 包版本见 `UnityRemake/Packages/packages-lock.json`。首开需解析 Unity 官方包；玩家运行构建后可离线使用。

已在本机验证的 C# 构建入口是 `CaffeineJourney.Production.JourneyProduction.BuildWindows`。关闭此工程已打开的 Editor 后，以下命令可单独构建；已连接 Editor 可用官方 Unity CLI 的 Pipeline 执行同一入口。

```powershell
$project = (Resolve-Path 'UnityRemake').Path
$editor = 'C:/Program Files/Unity/Hub/Editor/6000.3.30f1/Editor/Unity.exe'
& $editor -batchmode -nographics -quit -projectPath $project -buildTarget Win64 -executeMethod CaffeineJourney.Production.JourneyProduction.BuildWindows -logFile "$project/build.log" | Out-Null
```

构建后的程序在 `UnityRemake/Builds/Windows`。本次使用的独立复建脚本是 [Check-CleanUnityBuild.ps1](../Tools/Check-CleanUnityBuild.ps1)，可在带 Git 历史的工作副本上重复空 Library 验证。[本次构建输出](../Evidence/Acceptance/C/clean-checkout-build.txt)

保留的原始 FBX、材质和输入内容可以直接构建。若要重新导出美术，使用角色的 SOURCE-CREDITS、各制作脚本的命令说明和 Production/Science/README.md。京都街景用 Production/Kyoto/model_roadside.py；六章站景用 Production/HistoricalRooms/model_stations.py。命令行 `-- garden` 等单个房间标识可以只重新导出该站。科学道具、茶具与人物动作各自保留独立的可编辑源。

## 验收证据

[内容对照](../CONTENT_PARITY.md)、[资产与许可](../ASSET_MANIFEST.md)、[质量报告](../QUALITY_REPORT.md)、[阶段和提交](../IMPLEMENTATION_STATUS.md) 共同记录交付范围。Windows 实际发布时间、可玩目录、素材与录像以对应构建清单为准。

