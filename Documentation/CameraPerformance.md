# 0.3.0 · 观察、操作与人物表演

## 可以怎样看

进入个人、课堂或京都重访后，移动鼠标就能左右环视和俯仰。在可行走的场景使用 WASD，前进方向随镜头变化。静止时也能一直转到身后。分茶、递碗、共读和锁柄播放期间仍可看向侧面。

按 **V** 放出指针，点击选项、拿取和拖动物件。再次按 **V** 恢复观察。观察时用滚轮拉近或拉远。在指针模式下可短暂按住右键察看，放开后继续操作。**Home** 平顺回到当下动作的推荐机位和距离。**Esc** 暂停或从档案返回，**J** 打开档案架。窗口失去焦点时释放指针，重新切入时忽略切窗点击和初始鼠标位移。

纯键盘可用 **Shift + 方向键** 观察、**Home** 回正。在观察模式下用 **Tab** 选下一项、**E** 确认，或直接用数字键选择。**V** 进入指针模式后，可用 **Tab / Enter** 导航界面控件。档案分页可按左右键。已建立的所有 0.2.0 存档都能打开，旧存档从推荐角度进入。新版另保存当前节点的观察角度。

## 为什么 0.2.0 转不过去

分别从已交付的 0.2.0 Windows 程序进入个人开场和京都重访。常规移动鼠标时中心物体保持原方位，按住右键拖动才转动。旧版 `JourneyWorld.LateUpdate` 只在没有动作或界面占用的帧读取右键拖动，水平限制在 ±55°，垂直输入只挪动机位高度。换剧情节点会清除偏移。历史动作另在同一帧写入自己的取景，覆盖此前计算出的结果。[两个旧版入口的原始记录](../Evidence/CameraPerformance/0.2.0/TwoEntries/)

## 工程入口

在 Unity 6000.3.30f1 打开 `UnityRemake`。入口场景为 `Assets/Scenes/Journey.unity`，运行时的观察与碰撞在 `Assets/Scripts/Journey/JourneyView.cs`。Unity 菜单 **Caffeine Journey / Production / Build Windows** 从编辑源创建场景和 Windows 包。Blender 人物、骨架与原生动作在 `Production/Characters` 和 `Production/TeaService`。当源文件相对定位和 Unity 方法需要复查，可参考项目工具 `Tools/Build-ArtPlayer.ps1` 及 Unity CLI 的 `references/common-workflows.md`、Pipeline 的 `commands/build-and-compilation.md`。

屏幕提示的“鼠”字补自与既有字体相同的 Noto Serif SC Regular，沿用随工程分发的 SIL OFL 许可。其余字形来自原工程字体。[字体许可](../UnityRemake/Assets/Resources/Typography/OFL.txt)

## 复现本次验收

`Tools/CameraReview/Run-ReleaseReview.ps1` 的 Performance 阶段单独采帧时和显存，Visual 阶段使用 Windows 前台键鼠与指定进程的窗口及声音。`Tools/Run-NativeReplay.ps1` 从正式游戏运行七趟路线；传入独立的 RunDirectory 可保留既有存档。`Tools/CameraReview/assemble_playtest.py` 在 Windows 使用 Pillow、imageio-ffmpeg 和 Python-Markdown 3.x 生成离线对照册。封面到档案、各站原片与同步对照均以采集时的真实时长播放。

选用从包内解压的数据时，可先比较 [170 个文件的清单](../Evidence/CameraPerformance/Release/player-files.sha256)与[构建和源提交](../Evidence/CameraPerformance/Release/frozen-build.json)。

