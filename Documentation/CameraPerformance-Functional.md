# 0.3.0 功能与性能验收

从 Windows ZIP 解压后，对目录中的每个文件逐一算 SHA-256。实机录像、普通键盘游玩和七趟路线回归均启动这一份解压游戏。所有测试使用独立存档目录。包内共 170 个文件，Windows ZIP 的 SHA-256 为 `400d0a9aae82fbd532dca92b1dab71ab669fdc764da966959f983401baacd2da`。

## 玩家输入

普通窗口实测原地连续转过 375.6°，停手后镜头保持方向。WASD 与转头同时工作，京都分茶期间仍能运镜。V 放出指针，Home 回到推荐机位，Shift 加方向键可独立观察。翻阅档案、暂停、Alt+Tab 离开窗口和点击取回焦点后，当前节点与选择均可继续。

纯键盘从空白个人存档沿 Read/espresso 分支到结尾，逐步核验 98 次剧情操作。展柜选择记录为 `print → city → tea → city`。备茶重试恢复至 -24.000°，保存并重进后恢复至 -36.000°，指针模式为 True。十一处另以普通窗口实际转到侧面、身后、上下方，再按 Home 回正。

## 剧情、化学互动与存档

从原正式包内容基线 `0bba0de` 核定的双语剧情，已在新包内逐字节核对（346,648 字节）。渲染开启的七趟回归覆盖个人、课堂和京都重访；实际 611 个剧情输入与原路线的节点、操作和抵达事件逐行吻合。

| 项目 | 正式包实测 |
| --- | ---: |
| 走通路线 | 7 |
| 不同节点 / 可达操作 | 101 / 143 |
| 档案分页 | 32 |
| 存档往返 / 持物恢复 | 28 / 3 |
| 双语切换 | 7 |
| 空间指针操作 / 分茶中途暂停恢复 | 13 / 1 |
| 进程退出码 | 0 |

日志已逐项分类，存档文件共享冲突 0 次。原生自动路线使用 Unity 输入系统的键鼠设备和 UI Toolkit 事件。另有 26 段以 Windows 真实窗口录制的独立操作录像，鼠标转头由前台系统输入完成。[实际输入矩阵](../Evidence/CameraPerformance/Release/NativeRoutes/verified-routes.json) · [窗口录像与进程](../Evidence/CameraPerformance/Release/release-recordings.json)

## 帧率与换站

同机 NVIDIA GeForce RTX 4080 Laptop GPU，Direct3D 11，1920 × 1080，沿用默认画质与 60 fps 上限。帧时取 Unity LateUpdate 墙钟间隔，排除开场最初两秒。无视频编码，专用显存由 WDDM 按游戏进程采集。旧版数据来自 0.2.0 的同路线记录。

| 路线 | 版本 | 平均 fps | P95 ms | P99 ms | 最长帧 ms | 专用显存峰值 MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 京都重访 | 0.2.0 | 59.71 | 17.09 | 19.25 | 68.24 | 483.6 |
| 京都重访 | 0.3.0 | 59.66 | 16.98 | 18.41 | 101.29 | 500.3 |
| 完整首趟 | 0.2.0 | 58.32 | 17.36 | 41.13 | 141.03 | 1024.7 |
| 完整首趟 | 0.3.0 | 59.33 | 17.21 | 29.65 | 131.29 | 1144.9 |

两趟测试期间没有并行运行本项目的录制、构建或其它回归。用户先前打开的 0.2.0 窗口保持最小化；它在两个采样窗口的 GPU 3D 引擎平均活动分别为 13.3% 和 14.4%。两版之间的帧时差会受此负载影响。[后台进程原始计数](../Evidence/CameraPerformance/0.3.0/Performance/Historical/concurrent-user-game.json)

新版换站首四帧中，最长一帧为 131.29 ms，出现在 `kyoto` 到 `londonCoffee`。[完整逐站帧时](../Evidence/CameraPerformance/0.3.0/Performance/Historical/chapter-timing.json) · [京都原始计数](../Evidence/CameraPerformance/0.3.0/Performance/Kyoto/session.json)
