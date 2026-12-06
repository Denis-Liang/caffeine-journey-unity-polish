# 普通 Windows 玩家取证

在工程根目录执行。工具只向已验证 PID 的普通 Unity 窗口发出 Windows 键盘、相对鼠标、滚轮和点击事件。Unity 的 `view.csv`、动作接触 TSV、截图键和状态 JSON 用于读取结果。所有机位变化均经正常的玩家输入绑定。录像以 Windows Graphics Capture 绑定游戏 HWND，以应用进程音频回环录制该游戏声音，封面、原生界面和页签均入画。

## 执行

先解压准备交付的 ZIP，指定其中的实际 EXE。保留同一份解压目录直至完成核验。电脑设置、默认画质、D3D11 和 1920 × 1080 与旧版基线保持一致。使用装有 pywin32、numpy、OpenCV、Pillow、imageio-ffmpeg 及 `Tools/ArtReview/window_record.py` 所需捕获依赖的 Windows Python 环境。原游戏进程及个人正式存档可以保持原状。每个试验读写独立的 `-journey-qa-profile`。

```powershell
$player = (Resolve-Path 'Delivery/v0.3.0/Windows/Caffeine Journey/Caffeine Journey.exe').Path
$raw = Join-Path $env:TEMP ('cj-check-' + (Get-Date -Format yyyyMMdd-HHmmss))
$evidence = 'Evidence/CameraPerformance/0.3.0'
& Tools/CameraReview/Run-ReleaseReview.ps1 -Player $player -Session "$raw/Performance" -Output $evidence -Phase Performance
& Tools/CameraReview/Run-ReleaseReview.ps1 -Player $player -Session "$raw/Visual" -Output $evidence -Phase Visual
```

每次新执行应使用空白输出目录。性能阶段不启用影像捕获、视角逐帧跟踪或动作骨骼跟踪。普通系统键盘走完京都；长线基准重用相同原有原生回放、分支序列与历史统计工具。另记录启动前已存在的用户游戏进程及系统可读取的 WDDM GPU 引擎负载。视觉阶段改为全程使用真正的 Windows 前台输入，并在每条材料旁记录程序绝对路径、进程号、隔离存档和时间。多个历史存档来自之前常规路线到达的原生进度。纯键盘通关从空白存档开始，关闭窗口前验证展柜中逐次选择的物件。

## 文件

- `controls.py` 记录原地一周、边走边看、指针切换、档案、暂停、系统焦点归还、键盘转头和正在分茶时的鼠标观察。
- `recover_view.py` 从上述真实存档重新进入京都，经正常菜单回备茶、另存到封面并再次载入。会核对节点、朝向及指针状态。
- `performances.py` 记录三段完整推荐和侧面原速动作。京都侧面可在分茶和两次接碗之间通过鼠标移动到合适的侧向。伦敦共享印张和米兰锁柄各使用独立的真实历史存档。
- `station_views.py` 在 11 个地点使用鼠标靠近、侧看、回头、抬头低头并回正。可行走的江南、茶室和惠山另有实际 WASD 位移。工具保留原始 1080p、完整 UI 和当时玩家位置。
- `room_transitions.py` 连续记录同一次茶室正向及回汤操作，以及从西雅图就座到历史档案打开的连续输出帧。
- `keyboard_route.py` 只发系统键盘事件，覆盖个人路线、选择、端递、双语、历史档案和展柜。 `action_input.py` 在伦敦及米兰动作已开始时转动实体鼠标。 `kyoto_full.py` 从封面录至整章档案。
- `survey_motions.py` 将电影中的按键与原片时间对应，导出接触阶段照片，并核对视频帧数与双声道音频。`audit_release_media.py` 解码发行证据全部影片，核对各次启动都来自同一个解压程序。

