# Unity 重制验收

## 0.3.8 · 京都投叶时的右腕

用同一份路边存档比较旧游戏和新版，另在檐下重演。取肘、腕、中指指根三个点测量，投叶整段的最大折角从 68.9° 降到 16.1°。在每处摊位，茶则离桌的 121 个可测帧里，拇指和食指都贴住竹柄，两指中较远者的最大间隙为 0.088 毫米。准备动作中的茶则、白水注、右手和邻近陶器共核查 1,060 帧。[两份存档的实测](Evidence/Wrist38/Hands/README.md)

普通 Windows 游戏从取叶连续录到倒完两盏。工作侧面、截图方向、低角度各有 0.3.7 对照，另录反肩和 0.3.5 同侧面。在分茶收手约 5.3 秒的位置，侧面能看到前臂从袖口一直连到手背。放下水注时余指在桌沿仍有最多 2.13 毫米的局部交叠，分茶时环指与陶壶横柄的轮廓仍有最多 5.51 毫米的局部交叠。[实际窗口与手部表面](Evidence/Wrist38/Skin/README.md) · [复测位置](Documentation/KyotoWrist38.md)

离线审片包的 201 个文件已逐件校验。36 个动作书签在浏览器中均跳到对应帧。两种京都摊位的 23 步推进与基线一致，包含两次从分茶前的存档恢复。诗客扶膝、脚夫放担、归还茶碗的复测也在同一发行包完成。[普通窗口记录](Evidence/Wrist38/Ordinary/ORDINARY_REVIEW.md) · [路线](Evidence/Wrist38/route.json) · [来客与茶碗](Evidence/Wrist38/guests.json)

本机 RTX 4080 Laptop GPU 以 1920×1080 运行这三个动作。在其余验收进程结束后复测 1,047 帧，帧间隔中位数 16.68 毫秒，95 分位数 17.37 毫秒，最慢 45.28 毫秒。较早与后台验收重叠的测量有 5 帧超过 50 毫秒，最长 232.41 毫秒。驱动未返回独立 GPU 用时。[独立复测](Evidence/Wrist38/performance.json) · [后台验收期间的帧时](Evidence/Wrist38/PerformanceDuringReview/performance.json)

## 0.3.7 · 七站人物表演

茶商原反馈视角在普通 Windows 游戏中复现，另取默认和另一侧两个镜位。正片持续记录演出前、演出中及等待下一次选择的动作和现场原声。京都的膝部、竹担、袖口及双盏由檐下和路边两份存档复核。实机观察与逐帧几何测量分别归档。[七站审片](Evidence/Performance37/Release/media-check.json) · [京都接触](Evidence/Performance37/Release/kyoto-contacts.json) · [运行帧时](Evidence/Performance37/Release/performance.json)

Windows 正式包经过七条路线的 611 次操作，涵盖 143 种节点与选项组合。七站 13 组原速对照以 0.3.6 为基线，京都全段的三组以 0.3.5 为基线。32 条原片、16 条并排片均已解码，离线验收包中的 243 个成员逐件核验，121 个页面链接均可打开。[输入记录](Evidence/Performance37/Release/route-matrix.json) · [实机观察及遮挡位置](Evidence/Performance37/Release/ORDINARY_REVIEW.md)

在本机 RTX 4080 Laptop GPU 上以 1920×1080、目标 60 帧运行回汤、京都低凳和西雅图送杯三个动作，共测 1,092 帧。帧间隔中位数 16.68 毫秒，95 分位数为 18.33 毫秒。西雅图有一帧达到 55.12 毫秒。统计取自动作进行中的游戏帧间隔，本次驱动未返回可用的独立 GPU 帧时。[原始测量](Evidence/Performance37/Release/performance.json)

## 0.3.6 · 京都三处接触

诗客静坐时双手距袴面 1.420–1.593 毫米。脚夫闭握时两侧指腹离竹最多 0.811 毫米，从承重至撤手均无手指入竹。两份自然存档的 2,878 个动作帧均未检出工作袖与桌板交切。另用公开游戏在路边再次运行，包含接第一盏与还盏的 1,394 帧也通过。范围覆盖三名演员在此段落的动作，以及两只茶碗的接触。[完整报告](Documentation/Kyoto36.md) · [原速影片验证](Evidence/Kyoto36/Release/media-check.json)

在 RTX 4080 Laptop GPU 上用 1920×1080 运行发布程序，京都低凳的 595 个动作帧中，帧间隔中位数 16.68 毫秒，P95 为 19.27 毫秒，最慢一帧 47.54 毫秒。录制和模型采样均未加在该进程上，同机另有路线回归进程在运行。此测量为游戏帧间隔；显卡独立计时在本次记录中无数值。[原始帧时与设备](Evidence/Kyoto36/Release/performance.json)

## 0.3.5 江南石座、京都两碗与足踝

江南从同一摊凉存档进入试温。旧版右裤脚最深进石座 8.773 毫米；新版 177 帧试温期间及随后 407 帧持罐行走期间，脚夫裤脚与石座零交切。试温最近的裤脚采样点离晾棚 23.998 毫米，左腕距罐壁 1.08 毫米。[修复前后截面](Evidence/ContactReview/Garden/0.3.5/Stone-section.png) · [真实窗口逐帧测量](Evidence/ContactReview/Garden/0.3.5/garden-surfaces.json)

京都檐下和路边共复演 2,897 帧。茶主、脚夫、诗客的皮肤、袖身和袴裙合计 78,219 次跨人物表面对照，严格三角交切为零。两碗举起时均有手承接，转凳时指腹距木面 0.34–0.83 毫米。诗客搭膝仍有约 5.7 毫米的局部衣褶交叠，放担时拇指与竹材、还碗时袖边与桌角也有局部交叠。杯口有一帧轻微接触交切。正、侧、低角原片及报告列出可见范围和遮挡。[整段演出与实测边界](Evidence/ContactReview/Kyoto/Published/README.md)

重开 14 位演员的制作源筛查足踝。修复京都诗客、茶商和惠山画友露出地面的脚踝断口，六位穿开放草鞋的男性共 42,100 个足底网格样格全部落在鞋底内。旅行者背带透缝及西雅图吧员转身时的柜边、裤料也已在 Windows 窗口复拍。[三位演员足踝对照](Evidence/ContactReview/Appearance/ankles.md) · [外观照片册](Evidence/ContactReview/Appearance/index.html)

七条路线共完成 611 步，包括 28 次存读档。实测 161,002 条腕姿态，单次连续动作中手腕相对前臂的最大轴转行程为 44.02°。两版共有 390 组按节点、动作、演员和左右手对齐的样本。[逐步路线与分支](Evidence/ContactReview/Release/route-matrix.json) · [左右手实测](Evidence/ContactReview/Release/Arms/Review.md) · [双语内容与档案](Evidence/ContactReview/Release/embedded-content.json)

正式验收包有 13 条并排片与 26 条 1080p 原片。左右两边逐帧与原片核对，分别匹配 4,835 帧和 5,767 帧。京都两客新版侧片长 30.97 秒。本机 RTX 4080 Laptop GPU 在 1920×1080、D3D11、关闭录像的低凳招待段取得 599 个帧间隔，中位 16.66 毫秒，P95 为 19.17 毫秒，最慢 28.94 毫秒；单独 GPU 计时器未返回读数。[实机看片记录](Evidence/ContactReview/Release/ORDINARY_REVIEW.md) · [影像校验](Evidence/ContactReview/Release/media-check.json) · [该动作帧时](Evidence/ContactReview/Release/kyoto-performance.json)

## 0.3.4 服装、人体与场景

从 0.3.4 Windows ZIP 解压后复演七条路线，共 611 步、101 个节点和 143 种选择操作。窗口录像和存档对照覆盖两处原截图、七站动作、京都连续游玩以及实际右键拖动、松开和回正。原有的中英文剧情、分支和七份档案通过包内资源核验。[路线实测](Evidence/OverlapReview/Release/route-matrix.json) · [剧情核验](Evidence/OverlapReview/Release/embedded-content.json)

在最终骨骼上读取 152,416 条左右腕姿态，连续一次动作的最大前臂相对轴转为 44.04°，0.3.2 的实测峰值为 703.30°。两次测试有 384 组相同节点、动作、演员和左右手。江南六组因原剧情说话人重新出镜而单列。[逐手逐动作](Evidence/OverlapReview/Release/Arms/Review.md)

截图中的封罐和回汤均从同一原存档重演。另从侧后方检查坐凳、执杯、搬运、衣领和裤脚。江南封罐时，左腕距陶壁约 1.1 毫米，双手和前臂均无顶点穿入罐内。右裤脚在晾棚石柱座的一角仍压入约 8.8 毫米。六名穿开放草鞋的男性仍有约 1.2% 的承重脚底投影伸出大趾一侧鞋缘。[两处反馈与取样方法](Documentation/OverlapReview.md) · [实际站位、器物与鞋底](Evidence/PlacementReview/Published/README.md)

1080p 原速对照片长 26.13 秒，京都从封面到开启档案的连续实录长 67.83 秒。真实窗口录到了按住右键转头、松开后保持方向，以及锅柄上的三个有效拖动位置。七趟路线另保留了 22,720 帧，按操作可以定位对应画面。[录制与解码结果](Evidence/OverlapReview/Release/ORDINARY_REVIEW.md) · [离线验收包校验](Evidence/OverlapReview/Release/playtest-package.json)

在 RTX 4080 Laptop GPU、D3D11、1920×1080 下，从交付包分别复演茶室回汤、京都分茶和伦敦研磨，关闭录像。816 帧的墙钟间隔中位数为 16.67 毫秒，P95 为 17.54 毫秒，最慢 36.22 毫秒。十处换站另采 569 帧，P95 为 29.25 毫秒，最慢 217.99 毫秒，其中 13 帧超过 50 毫秒。独立 GPU 帧时计数器无有效读数。[三段动作测量](Evidence/OverlapReview/Release/performance.json) · [十处换站](Evidence/OverlapReview/Release/station-performance.json)

## 0.3.3 人物、手部与接触

以“同一剧情节点、同一动作、同一人物、同一侧手”分组，全路线共有 390 组可匹配的腕部记录。旧动作另行加只读测量后取得 134,318 条，新版交付包取得 147,674 条。茶室回汤左腕相对前臂的连续轴向转动跨度从 703.30° 降至 27.21°，右腕从 583.85° 降至 15.26°。本次全路线新样本中最大的连续轴向跨度为 44.05°。[逐手逐动作对照](Evidence/MotionReview/Published/Arms/matched-arms.csv) · [采样阈值与说明](Evidence/MotionReview/Published/Arms/summary.json)

正式包的七趟路线完成 611 次输入，走过 101 个剧情节点和 143 种可达操作，包含 28 次存读档、7 次双语检查和 3 次持物恢复。[逐步路线比对](Evidence/MotionReview/Published/route-matrix.json)

在本机 RTX 4080 Laptop GPU、1920×1080、D3D11 下，另从正式包无录像复演了茶室回汤、京都分茶、伦敦研磨。三个表演的Unity 相邻 LateUpdate 的墙钟间隔中位数为 16.67–16.69 毫秒，95 百分位为 16.97–18.55 毫秒。这组数据覆盖三段互动的取放、执行和撤手，GPU 独立计时列未返回有效读数。[运行参数与逐项结果](Evidence/MotionReview/Published/Performance/1080p.json)

从发行包分别重进十处换站点，每处记录切换前约 0.25 秒和切换后约 0.75 秒。535 个样本合计的 P95 为 43.36 毫秒，最慢一帧 249.14 毫秒，超过 50 毫秒的共有 20 帧。[各站帧时与实测范围](Evidence/MotionReview/Published/Performance/station-crossings.json)

在 0.3.2 的实际 Windows 画面上复现了翻腕、指节穿回汤盏和伦敦研磨时空握的问题。0.3.3 已从交付 ZIP 解出并逐文件校验。茶室回汤的 33 次独立蒙皮采样均未发现深入盏内超过 2 毫米的顶点。伦敦磨豆的 11 个时刻各检查 33,568 个身体顶点，木杵最深交叠约 0.04 毫米，邻近铜壶与皮肤最近约 7.0 毫米。[发行包复演](Evidence/MotionReview/Published/PropContacts/release-summary.json) · [伦敦蒙皮测量](Evidence/MotionReview/Blender/London-F-imported-skin.tsv)

京都分茶师右手相对前臂的最大弯折从 131.3° 降到 58.0°。Blender 原动画 145 帧与新版逐帧对齐，在 11 个接触检查帧上，壶柄内最深皮肤顶点从约 10.8 毫米降到约 1.5 毫米。[原始动作](Evidence/MotionReview/Blender/kyoto-before.csv) · [交付动作](Evidence/MotionReview/Blender/kyoto-shipped.csv) · [握柄接触](Evidence/MotionReview/Blender/kyoto-shipped-surface.json)

正式 Windows 程序通过 13 组历史器物输入，25 次左键点选或拖动推动了 43 个剧情步骤。窗口实测中，按住右键拖动能转头，松手后移动指针能保持视角；锅柄完成一提一落后计数为 1，再翻一次到达 `roastLift`。[器物输入结果](Evidence/MotionReview/Published/Utensils/physical-pointer-results.json) · [窗口实录与状态](Evidence/MotionReview/PublishedMedia/PanCamera/result.json)

京都课堂路边路线原先有连续六帧右手进入躯干，最深约 72 毫米。交付包中同段最小净距为 45.5 毫米。诗客先饮时，另一段交担仍有约 0.25 秒的手指与竹杠局部交叠，峰值约 18.9 毫米，两个侧面均留有原帧。[京都实机与局限](Evidence/MotionReview/Published/Kyoto/Review.md)

西雅图另在交付包里对顾客双臂、手和袖口做了 29 次蒙皮采样。在水平投影落入柜台的样本中，最低点仍高出台面约 63 毫米。惠山两种画卷从拾笔到放回共检查 485 帧，笔尖最低高于纸面 0.6 毫米。茶商取壶的三个观察角共记录 478 个左指节姿态，距躯干核心最小 7.6 毫米。在约 0.56 秒和 2.70 秒，壶与袖边会挡住部分扶壶手指。[器物与蒙皮测量](Evidence/MotionReview/Published/PropContacts/release-summary.json)

在同档原速录像中，右键拖动、松开、打开档案、回封面读档及 Home 回正均通过。七站十个动作的剪辑长 35.03 秒，十八段独立新旧原片逐帧解码并核对游戏声音。京都重访另有 66.33 秒连续原片。伦敦共读时，纸页在一个侧角会遮住部分指节。[原片与窗口日志](Evidence/MotionReview/PublishedMedia/DESKTOP_REVIEW.md)

## 0.3.2 左键点击与拖动

从最终解压包发出的 Windows 系统鼠标输入，在个人、课堂及京都重访三个入口共触发 179 次剧情提交。21 个成功进程合计点过全部 143 种可达剧情操作。双语逐步表把屏幕选项原文、提交帧及实际到达的剧情一一对应。个人路线从封面至展柜连续 98 步，京都重访连续 23 步。[输入及运行身份](Evidence/ClickReview/Final/MouseCampaign/verified-release.json) · [逐项去重](Evidence/ClickReview/Final/MouseCampaign/mouse-matrix.json)

使用同一自然存档，分别在 0.3.1 和正式 0.3.2 的 Windows 窗口连续点击四次原炒锅主选项。旧版始终为 0/2，新版完成两翻并抵达 `roastLift`。另一条路线成功点实物拣出锅中焦叶，按住木柄拖出第一翻，用上、下按钮完成第二翻。独立中间构建在 1280×720 和 1920×1080 复测了双语暂停、帮助、文本输入焦点与已提锅的断点续玩。[直接点选](Evidence/ClickReview/Final/RoastWorkshop/Primary/result.json) · [拣叶与拖锅](Evidence/ClickReview/Final/RoastWorkshop/Correction/result.json) · [控件记录](Evidence/ClickReview/B/Controls/control-acceptance.json)

正式包的 13 组历史器物测试包含 25 次投在真实器物上的鼠标点击、拖动或研磨。科学台在两种分辨率合计测试 34 次空间输入。点错量杯、复点已占位的筹码会收到具体提示，两杯茶样都可重复观察和记录。器物专项使用 Windows 程序的 Unity Input System，窗口原速对照使用系统鼠标输入。[逐件验收](Evidence/ClickReview/Final/Utensils/验收说明.md) · [科学台与物签](Evidence/ClickReview/Final/Science/Review.md)

## 0.3.1 右键拖动

正式 Windows 包通过 7 趟全路线渲染回归。611 次移步、选择与操作的结果逐条匹配冻结基线，涵盖 101 个节点、143 种可达动作、7 次双语切换和 28 次存读档。首轮测试发现结尾展柜的键盘确认被剧情快捷键拦截。现已让展柜接收按钮导航，并复验展品并排比较、旋转、重排和编辑题记。[输入结果](Evidence/CameraPerformance/0.3.1/route-matrix.json) · [运行环境和进程](Evidence/CameraPerformance/0.3.1/route-session.json)

从发行 ZIP 解出的 Windows 程序录制 40.40 秒连续实机。单按右键保持视线，按住拖动时左右、俯仰都有响应，松开停在所选视角并把指针放回起拖点。用左键拖分子、点选、开关档案及切出后返回均通过。相机没有因自由移动指针而转动。[前台实测](Evidence/CameraPerformance/0.3.1/Controls/checks.json) · [录制文件](Evidence/CameraPerformance/0.3.1/Controls/media.json)

## 0.3.0 摄影与表演检查

在最终 ZIP 的普通窗口，鼠标连续原地转过 375.6°。从空存档实际按键走完 98 步到达展柜并选取全部三类展品。正式包的七趟渲染路线合计 611 次操作、101 个节点、143 种可达动作、32 个档案分页及 28 次存档往返，退出码为 0。独立空 Library 从冻结工程重新构建成功，1,094 个编译方法体全部相符。[功能与性能报告](Documentation/CameraPerformance-Functional.md) · [路线矩阵](Evidence/CameraPerformance/Release/NativeRoutes/verified-routes.json) · [独立重建](Evidence/CameraPerformance/Release/CleanImport/clean-checkout.json)

RTX 4080 Laptop、1920 × 1080 默认画质下，京都重访平均 59.66 fps，完整首趟平均 59.33 fps。换站首四帧的最长单帧为京都进入伦敦的 131.29 ms。旧版用户窗口保持最小化，独立记录了其同期的 GPU 活动。[逐站原始计数](Evidence/CameraPerformance/0.3.0/Performance/Historical/chapter-timing.json)

从 0.2.0 窗口复现普通鼠标不转、右键有限转动的现象。新版先用前台鼠标和键盘实测原地环视、同时走动转身、指针选项与失焦恢复，再检查京都分茶、伦敦共读、米兰锁柄。三段先按同一存档、同一操作在推荐机位拍摄，另用玩家自己可到达的机位观察。演出与场景的具体返修点、实机缺口及原生测量见[美术复核](Documentation/PerformanceArtReview.md)和[动作接触记录](Evidence/CameraPerformance/Blender/Performance-Notes.md)。

## 0.2.0 全线美术版

**交付包游玩。** 从 Windows ZIP 实际解压出的游戏以 D3D11 完成七趟原速分支回放。611 次操作逐行匹配，走到 101 个节点，执行 143 种可达操作，检验 32 个档案分页、7 次语言切换、28 次存档往返、13 次空间鼠标输入、3 类持物恢复和 1 次分茶中途暂停恢复。进程退出码为 0，日志未出现异常或存档共享冲突。测试结束后再次核对游戏目录的 170 个文件，散列与拍摄包一致。[逐趟操作核对](Evidence/ArtRework/Release/NativeRoutes/verified-routes.json) · [进程和结果](Evidence/ArtRework/Release/NativeRoutes/evidence-summary.json) · [日志核对](Evidence/ArtRework/Release/NativeRoutes/log-review.json)

**画面与动作。** 在两版默认 1080p Windows 游戏中各取 46 张原图，组成 39 组相同行程和动作的前后对照。11 处各有一段新、旧实机，逐帧解码新版共 4,873 帧。京都新版从菜单到打开档案连续 62.97 秒。两碗分别有出流与收流，挑担者与诗人分别进入持稳状态。江南炒锅、茶室回汤与惠山执笔调整了取景，对照册已作标记。[原图索引](Evidence/ArtRework/Pairs/manifest.json) · [录像解码](Evidence/ArtRework/0.2.0/Route/media-decoding.json) · [已知表现局限](Documentation/ArtRework-KnownIssues.md)

**帧时。** RTX 4080 Laptop 上关闭录像，以默认画质运行 1920 × 1080。京都重访平均 59.71 fps，P99 为 19.25 ms。完整首趟平均 58.32 fps，P99 为 41.13 ms，专用显存峰值 1,024.7 MiB。换站首四帧最长 124.09 ms，出现在伦敦进入米兰时。0.1.0 同路线平均 59.42 fps，P99 为 28.14 ms，专用显存峰值 640.0 MiB。[两版逐站测量](Documentation/ArtRework-Performance.md)

**源码复建。** 在独立工作树以空 Library 和本机 Unity 包缓存，用 332.36 秒构建 Windows 游戏，构建错误与 C# 编译警告均为零。与发行包逐方法核对的 1,027 个符号 IL、局部变量及异常处理全部相同。两个 DLL 的文件散列不同。35 份可编辑 Blender 源在不同临时路径打开并解码了 1,025 条内嵌图像记录。[构建进程](Evidence/ArtRework/Release/CleanImport/clean-checkout.json) · [程序方法比对](Evidence/ArtRework/Release/CleanImport/clean-managed-code.json) · [可编辑模型复开](Verification/Art/Portable-Blender-source-audit.json)

## 0.1.0 原发行记录

最终 Windows 修订版使用 `7a771eee`。京都分茶可观察同一把壶从第一盏收流、移向第二盏后重新出水。伦敦两条读报分支已另用真实存档停留复拍。在 1920×1080 中英文画面中，双页占画面宽度的 54.2%，人物手指扶着页边。逐页对照静置画面，能看到纸面面积的 95.5% 至 98.5%。[四张带界面的原始截图](Evidence/Performers/London-C) · [分茶及各章实机图](Evidence/Acceptance/C/Windows-scenes.jpg)

从该提交重新检出到空目录，以空 Library 和本机官方包缓存运行 Unity，231 秒后成功生成 Windows 程序，构建错误和 C# 编译告警均为零。复建版本与发行版本的 974 个游戏方法体、局部变量和异常处理段逐一相同。Windows ZIP 内 170 个文件的 SHA-256 全部匹配实际测试的目录。[构建记录](Evidence/Acceptance/C/clean-checkout.json) · [编译方法对照](Evidence/Acceptance/C/clean-managed-code.json) · [Windows ZIP 核验](Evidence/Acceptance/C/windows-package.json)

### 最终 Windows 验收

实机按原速输入走完 7 趟，611 个输入步骤与内容基线逐行吻合，实际到达 101 个叙事节点、143 种自然可达的节点与操作组合。个人及课堂路线包括西雅图三种来意和两种饮品的六种组合，第七趟为京都重访。七篇档案的 32 个分页、展柜重排、自写题记、28 次存档往返、七次中英切换、三种在手物件恢复和一次倒壶中途暂停均完成。Windows 进程运行 742.57 秒后以退出码 0 结束。[逐趟矩阵](Evidence/Native/Candidate-C/coverage-matrix.json) · [实际输入与结果](Evidence/Native/Candidate-C/evidence-summary.json)

| 1080p，PC 画质，D3D11 | 帧数 | 平均 fps | p95 帧时 | p99 帧时 | CPU 中位 | GPU 中位 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 京都重访，单独从解压后的 ZIP 启动，关闭录像 | 2735 | 59.56 | 17.16 ms | 19.97 ms | 16.67 ms | 3.97 ms |
| 整线的末段，含通勤拿铁与京都重访，关闭录像 | 9556 | 59.63 | 17.17 ms | 28.16 ms | 16.67 ms | 4.05 ms |

目标机为 i9-13900HX、32 GB、RTX 4080 Laptop 12 GB，驱动 551.23。独立京都启动至首场景开始采样为 3.53 秒，进程工作集采样最高 421 MiB。该次测量保留桌面原有应用。全路线末段中，各站切换后的前四帧 p95 为 39.11 ms，最长 51.52 ms。帧时来自游戏 LateUpdate 的实际间隔，CPU 和 GPU 数据来自 FrameTimingManager。[京都采样](Evidence/Acceptance/C/Performance/Kyoto/frame-summary.json) · [换站与稳定段](Evidence/Acceptance/C/Performance/HistoricalRoute/chapter-timing.json) · [设备和后台进程](Evidence/Acceptance/C/benchmark-environment.json)

首趟验收录像收尾时，日志出现一次活动渲染纹理释放提示。该录制器只由专门的验收参数启用。保留了原始日志、所有运行信息和解码结果。全线成片为 48.63 秒，京都从发行 ZIP 解压启动后连续实录 47.00 秒。两段影片都含 Windows 游戏声音与实际画面，录像的采样率单独登记。[日志核对](Evidence/Native/Candidate-C/log-review.json) · [全线视频核验](Evidence/Acceptance/C/journey-film.json) · [京都视频核验](Evidence/Acceptance/C/kyoto-film.json)

人物、衣袖、园林与街屋采用风格化历史复原，衣褶与远景树冠的造型较简化。键鼠以原生输入回放和实机画面验收。本次性能数据仅覆盖上述 Windows 设备。手柄、触屏及其他硬件仍待专门测量。

源码包有 1,390 个文件，547,447,629 字节。核验逐字节比对了全部 886 个 Unity 工程文件和 34 份可编辑 Blender 源，并检查 450 个唯一资产 GUID 与 16 个基线关键文件的哈希。美术复核另行解包读取所有模型，与异地打开且成功解码 189 张内嵌图像的源文件逐一匹配。[完整源码包核验](Evidence/Acceptance/C/source-package.json) · [Blender 独立成员清单](Verification/Art/Final-source-zip-members.json)

## 先前版本与修订过程

以下记录保留了各次实测的画面和参数，便于对照曾经发现的问题与修订。

**候选 B。** 普通 64 位 Player 在 1920×1080 D3D11 窗口完成 7 次旅程、611 个步骤和 101 个节点。143 对自然可达的节点／操作、6 种西雅图组合、7 篇档案的 32 个分页均实际到达。28 次存档往返、3 类在手物件恢复、1 次倒茶中途暂停和 7 次语言切换均通过。767.04 秒整线运行以退出码 0 结束。B 和最终修订版都曾在首趟收起验收录像时输出一次渲染纹理释放提示。B 的第一版日志扫描只识别常见报错标题，遗漏了这行引擎提示。[逐趟回归](Evidence/Native/Candidate-B/coverage-matrix.json) · [保留的 B 日志检查](Evidence/Native/Candidate-B/log-review.json)

### 候选 B 的性能

目标机器为 Windows 11、i9-13900HX、RTX 4080 Laptop GPU 12 GB、32 GB 内存；驱动 551.23。PC 画质、1920×1080、原生渲染比例 1.0、SMAA High、ACES、默认 60 fps 上限。统计来自实际 Unity Player 的墙钟帧间隔，CPU／GPU 采样来自 FrameTimingManager。

| 无录像测量范围 | 帧数 | 平均 fps | p95 帧时 | p99 帧时 | GPU 中位 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 从解压的 Windows 包运行京都重访，单独占用验证用 GPU 窗口 | 2,724 | 59.20 | 17.20 ms | 24.55 ms | 4.30 ms |
| 整线回归后段，通勤拿铁完整历史路线及京都重访 | 9,472 | 58.28 | 17.37 ms | 45.44 ms | 4.32 ms |

独立京都测量的程序启动至首场景创建采样文件为 3.50 秒。跨站样本单列了每次换站的前四帧，其 p95 为 80.53 ms，最慢一帧为 95.98 ms。扣除这些帧后，完整路线样本平均 58.52 fps，p99 43.20 ms。首次加载、档案切换和重建场景会造成短帧时波动，建议验收时实际体验一次换站。性能改动包括合并兼容的蒙皮材质、烘焙重复服饰细节和合批静态建筑；Blender 源保留分件。[京都原始帧和统计](Evidence/Acceptance/Performance/Kyoto/frame-summary.json) · [换站与分场景统计](Evidence/Acceptance/Performance/HistoricalRoute/chapter-timing.json) · [蒙皮合批核对](Verification/Art/FBX-render-batching.json)

### 交付与复建

正式 Windows ZIP 的 170 个成员逐项匹配验收程序。独立 Git checkout 起初只有 Assets、Packages 和 ProjectSettings，使用相同官方 Unity 编辑器从空 Library 完成 Windows 构建，0 个构建错误。保留一条 CS0108 编译器告警，指向内部报纸字段与 MonoBehaviour.print 同名。两次构建的 972 个游戏方法体、局部变量和异常处理段逐一比对相同。[交付说明](Documentation/Delivery.md) · [构建输出](Evidence/Acceptance/clean-checkout-build.txt) · [编译方法比对](Evidence/Acceptance/clean-managed-code.json)

### 迭代记录

| 范围 | 当时的实际情况 | 对照材料 |
| --- | --- | --- |
| 基线与隔离 | 私有仓库标签指向 0bba0de；584 组条件模型及 585,775 个源逻辑比较已执行 | [内容核验](CONTENT_PARITY.md) |
| 环境 | Unity 6000.3.30f1 / D3D11 和 Blender 5.2.5 / Cycles CUDA 分别在 RTX 4080 Laptop 上实跑 | [工具位置和版本](Documentation/Environment.md) |
| 京都 | Unity 实测壶嘴最大位移 0.344 m，两次向不同茶碗出水，间隔约 0.80 s。Review04 独立播放器测到担篮受托后，底部 0.359 m、凳面 0.358 m，俯视间距为零 | [分茶采样](Evidence/Kyoto/Editor-Contact.json)；客人交接按最终版复核 |
| 全线操作 | Review01 开发版曾实际通过 101 个节点、七次旅程。后续实体拖放在米兰和化学台暴露新问题，均已定点复现并修复 | [原生回归证据](Evidence/Native)；验收以最终普通版为准 |
| 1080p | Review04，京都重访默认 60 帧设置，采集前置等待 2 s，2,618 帧，平均 59.39 fps，p95 17.057 ms，p99 23.114 ms，GPU 中位 2.430 ms。同机另有分支回归进程 | [Review04 采样结果](Evidence/Windows/Review04Performance/frame-summary.json) |
| 交付 | 已从普通 Windows 程序的图形缓冲与游戏声音录得京都全段，完成方向、声音与手势检查 | 最终整线回归、干净工程重建和同版视频另记 |


#### Review01 原生播放器

使用实际鼠标输入进入京都并设摊，设备和画幅见 Evidence/Windows/Review01-Interactive/transitions.jsonl。审阅包的逐文件校验见 Evidence/Windows/Review01/build-files.json。初次 Editor 截图发现街景倒置，现已修复并加入正向和高度断言。首个 Windows 包的动作剪辑存在 Animator 绑定问题，该包仅作阶段对照。下轮需在更新构建校验壶嘴位移、两手连续接触、客人交接、人物服装与京都分支。Blender 的毫米级分析属于 DCC 源验证。

## 候选 B 的画面与资产

冻结游戏源码为 313ae83aee64cbf1b25d1d81c0e162589d3b1cbf。Windows 包内 170 个文件与验收所用目录逐项 SHA-256 相同。直接从 ZIP 解压的程序恢复独立京都路线并抵达 kyotoRevisitEnd。整线剪辑为 45.47 秒，京都连续实录为 47.13 秒。均取自目标 Windows 程序的实际画面和音频总线。逐段时间、画面来源、解码与音频检查见 [验收目录](Evidence/Acceptance)。

| 项目 | 实际检查 |
| --- | --- |
| 京都两只手、碗和担子 | 六种站定画面涵盖先请诗客、用手扶担、用凳垫担的首席和次席。18 个手／碗关键投影均在画内且避开故事面板。四个持担姿势的肩锚重合，另两个篮底与承重凳面约有 1.67 mm 几何重叠。[六个落点](Evidence/Kyoto/Candidate-B/load-support.csv) |
| 角色近景 | 正常速度 Windows 分茶的第 58 帧附近可以看见右手握柄及左手稳盖；实际连续帧能检查眼睑和背带。[同版屏幕取帧](Verification/Art/Windows-B/README.md) |
| 伦敦、米兰与西雅图 | 正常游玩中的折页、倾壶、投递、锁把、泵和递杯分别有真实动作。单次 Editor 投递显示纸跨过投口平面，锁把转角 44.77°；最后普通 Player 的正常速度画面单列。[动作采样](Evidence/Performers/Editor-contact-summary.csv) |
| 资产可移机 | 34 份 .blend 被复制到独立空目录，在 Blender 5.2.5 逐一打开。189 张文件图像全部从内嵌数据解码，无必需的外部库。五份动作源保留追加数据时的来源路径，文件内已有数据。[移机审计](Verification/Art/Portable-Blender-source-audit.json) |

人物、服装与历史空间采用统一的风格化复原。实机判断包括动线、手和器物的可见关系。近景皮肤、衣褶、远景轮廓仍保留手制造型。触屏、手柄、非 Windows 平台与其他性能配置尚无本次实机结果。
