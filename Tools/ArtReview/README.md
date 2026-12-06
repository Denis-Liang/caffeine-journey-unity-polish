# Windows 实机美术验收

本套工具在 Windows 11 26200、Python 3.13.7、Unity 6000.3.30f1 和 RTX 4080 Laptop 上实际执行。游戏通过正式 Windows 可执行文件正常启动。下列命令应在重制工作树根目录运行，准备两个新的工作目录作为暂存与正式证据位置。每次拍摄只启动一份活动玩家，和其他实际键鼠测试串行。

## 环境

用 Python 虚拟环境安装 [requirements.txt](requirements.txt) 所列版本。原始运行时使用 `windows-capture` 通过 Windows Graphics Capture 指定单个 Unity HWND，`process_audio.py` 调用 Windows 的 `VAD\Process_Loopback`，只采集这个游戏进程及子进程的原声。MP4 由 imageio-ffmpeg 提供的 FFmpeg 9.0.2 编码。原始 F8 画面使用 Unity 原有 ScreenCapture。

在 PowerShell 中使用已安装依赖的 Python，并指定正式游戏及一个全新的暂存目录。

```powershell
$reviewPython = Join-Path $env:TEMP 'cj-art-review-py/Scripts/python.exe'
$gameFile = (Resolve-Path 'Delivery/v0.1.0/Windows/Caffeine Journey/Caffeine Journey.exe').Path
$runBase = Join-Path $env:TEMP 'cj-release-art-review-example'
$originals = 'Evidence/ArtRework/<version>'
$media = 'Delivery/v0.2.0/Comparison/<version>'
$seeds = 'Evidence/ArtRework/ReferenceSavepoints'
```

## 拍摄和回看

1. **京都连续录像。** `capture_kyoto.py` 等待真实菜单，按 3、行走与右拖转身、备茶、分两碗、先给挑担者、再给第二位客人，到京都档案结束。双语 HUD 沿用中文。第一碗与第二碗出水分别按在物理按键后约 2.33 秒和 3.97 秒追加 F8 原图。各版接碗时刻会随动画改变，复核时应同时查录像和 guests.csv。
2. **完整路线录像。** `station_route.py` 在普通 Windows 玩家运行既有的第一趟游戏输入回放。它观察真实窗口与原声，生成完整 1080p 录像、每帧时序和玩家自己创建的原生存档。`publish_stations.py` 从连续录制中按已记录节点切出每站原速片段。
3. **逐站静帧。** `station_stills.py` 和 `detail_stills.py` 从相同真实存档按默认菜单恢复。镜头稳定后，用实体键或鼠标执行操作，原始 F8 文件旁的 JSON 记录节点和预定等待秒数。逐站静帧的普通选择键按住约 0.13 秒，京都连续流程的默认值为 0.12 秒。茶室的两张补充近景在普通选择键释放后等 1.56 秒发出截图指令，即按下后约 1.69 秒；实际画面以游戏收到 F8 的帧为准。
4. **配对。** `compare_stations.py` 核对节点、动作、语言、等待时间、分辨率以及空间点击所选物件，把两张完整的 1920 × 1080 原图按 1:1 像素并列。标签位于画面下方。清单保存源文件与拼图的 SHA-256，另附两版在默认镜头、相同操作下的取景说明。特别标明江南炒锅、商人回汤与惠山执笔的新版取景变化；此流程未测量相机矩阵。

```powershell
& $reviewPython Tools/ArtReview/capture_kyoto.py $gameFile "$runBase-kyoto" $originals $media
& $reviewPython Tools/ArtReview/station_route.py $gameFile Evidence/Content/player-replay.json "$runBase-route"
& $reviewPython Tools/ArtReview/publish_stations.py "$runBase-route" "$originals/Route" $media
& $reviewPython Tools/ArtReview/station_stills.py $gameFile $seeds "$runBase-stills" $originals
& $reviewPython Tools/ArtReview/detail_stills.py $gameFile $seeds "$runBase-details" $originals
& $reviewPython Tools/ArtReview/review_media.py $media "$runBase-timeline" "$originals/Route/media-decoding.json"
& $reviewPython Tools/ArtReview/compare_stations.py Evidence/ArtRework/0.1.0 Evidence/ArtRework/0.2.0 Evidence/ArtRework/Pairs
```

每次提交验收前都需打开原图与实际导出的影片，检查遮挡、光影及接触关系。逐帧解码检测黑帧、分辨率、帧速和音频，再保存原速时间抽样页以便查找实际时码。源流内静默段保持原声。

## 帧时和显存

运行 `native_performance.py` 时外部窗口录制和视频编码均关闭。`Kyoto-Physical` 从真实菜单走到京都档案，`Route` 覆盖首趟个人全线。游戏的 LateUpdate 间隔、FrameTimingManager 的 GPU 时间、首次建立帧追踪时刻、换站前四帧和 WDDM 的逐 PID dedicated/shared/committed 字节各自写入报告。此帧时表示 Unity 主循环的挂钟间隔。完整七路线可继续使用既有 `Tools/verify-played-routes.py` 以及版本交付流程。

```powershell
& $reviewPython Tools/ArtReview/native_performance.py $gameFile Evidence/Content/player-replay.json "$runBase-perf-kyoto" "$originals/Performance/Kyoto" Kyoto-Physical
& $reviewPython Tools/ArtReview/native_performance.py $gameFile Evidence/Content/player-replay.json "$runBase-perf-route" "$originals/Performance/Historical" Route
```

0.1.0 正式画面和源模型追溯见 [旧版诊断](../../Evidence/ArtRework/0.1.0/视觉诊断.md)。
