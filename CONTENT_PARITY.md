# 内容迁移对照

## 0.3.9

从京都原有的邀请、投叶、注水和分茶节点复测，使用檐下与路边两条旧存档。包内的叙事资源与原始提交 `0bba0de` 逐字节比对。[路线记录](Evidence/Kyoto39/route.json) · [内容校验](Evidence/Kyoto39/embedded-content.json)

## 0.3.8

京都檐下、路边两次造访沿用原来的投叶、注水、分盏、托盘和来客选择。从煎茶之邀到展柜的 23 个节点转移有逐次记录。[实机剧情复查](Evidence/Wrist38/route.json)

## 0.3.7

表情节奏从原中英文对白生成，采茶示范与入篮分别对应原有的两个玩家操作。游戏包内的 `JourneyGraph.json` 与基线逐字节比对。全流程按真实输入记录对照每个选择和下一节点。[内容对照](Evidence/Performance37/Release/embedded-content.json) · [游玩路线](Evidence/Performance37/Release/route-matrix.json)

## 0.3.6

从 Windows 游戏资源里提取到与原始基线校验过的同一份 346,648 字节双语剧情，覆盖 101 个节点和 7 份档案。两份京都自然存档沿原有低凳选择到达第二位客人接盏后的节点。[包内内容校验](Evidence/Kyoto36/Release/embedded-content.json) · [低凳分支实际运行](Evidence/Kyoto36/Knee/After/report.json)

七条路线共执行 611 步，覆盖 143 种动作，逐步抵达的剧情节点与原计划一致。[七条路线核对](Evidence/Kyoto36/Release/route-matrix.json)

## 0.3.5

七条原路线在 0.3.5 Windows 中完成了 611 次输入，143 种可达选择逐步匹配。发行包中实际加载的 346,648 字节双语剧情与锁定资源逐字节一致，包含 101 个节点和 7 份档案，原始提交为 `0bba0de`。[路线实测](Evidence/ContactReview/Release/route-matrix.json) · [包内核验](Evidence/ContactReview/Release/embedded-content.json)

## 0.3.4

此次改动涉及人物造型、站位、表演、相机推荐构图和场景几何。封罐段按原台词让脚夫出镜。Windows 资源中的 `JourneyGraph.json` 逐字节核对原锁定版本，原始提交为 `0bba0de`。[交付包内的剧情核验](Evidence/OverlapReview/Release/embedded-content.json)

## 0.3.3 人物动作

正式包已按原版七趟路线重放并比对全部 611 次输入。剧情步骤、选择和目标节点逐项吻合。[全路线逐步核验](Evidence/MotionReview/Published/route-matrix.json)

发行包内实际加载的双语剧情图仍为 346,648 字节，覆盖 101 个节点和 7 份历史档案。复查包括原文中的选择、化学互动、历史路线与结尾论点。[发行包内文本校验](Evidence/MotionReview/Published/embedded-content.json)

## 0.3.2 操作反馈

从 Windows 游戏的 `resources.assets` 取出的双语剧情图与核定基线逐字节一致，共 346,648 字节、101 个节点、7 份档案。炒茶主选项使用原文，两翻后和留焦叶的选择分别通向各自原有结果。茶馆的比较沿用同批、茶量、水量和水温固定，只改变浸泡时间的条件。新增操作提示采用独立的中英文字串。[包内剧情及论点校验](Evidence/ClickReview/Final/embedded-content.json)

正式 0.3.2 的七趟原生回放走过全部 101 个节点。611 次剧情输入与冻结原版逐行一致，其中有 7 次双语切换、28 次存读档、3 类持物恢复。[正式路线比对](Evidence/ClickReview/Final/route-matrix.json) · [运行记录](Evidence/ClickReview/Final/route-result.json)

## 0.3.1 控制修订

在正式 Windows 包内找到原版核定的全套双语剧情图，346,648 字节与 0.3.0 相同。101 个节点、7 份档案及中英文论点随游戏分发。[包内资源比对](Evidence/CameraPerformance/0.3.1/embedded-content.json)

## 0.3.0 原文与存档

从正式 ZIP 解压出的玩家程序完成三种模式七趟，611 个剧情输入逐行与冻结原版对应。101 个节点、143 种自然可达操作、七份档案的全部 32 页与个人 / 课堂 / 京都三种存档均进入原生运行验证。实际完成 7 次语言切换、28 次存档往返与 3 类持物恢复。[发行版核验](Evidence/CameraPerformance/Release/NativeRoutes/verified-routes.json) · [逐帧输入结果](Evidence/CameraPerformance/Release/NativeRoutes/input-trace.tsv)

发行资源中的双语剧情图与原版核定的 346,648 字节完全一致，SHA-256 为 `e979dbe97ea90fa5b6483b03453941de2854cdf8e27ec17297cac4a2a52b0a06`。[正式播放器资源检查](Evidence/CameraPerformance/Release/embedded-content.json)

本次修改涉及观察方式、骨架和道具表演、室内外结构、输入提示与存档中的镜头书签。原人文版的双语论点、节点、条件、档案与结尾展品沿用冻结剧情图。0.2.0 的发行 ZIP 和原剧情文件均已取得 SHA-256；从旧包真实游玩的存档进入新版，对照时两版使用同一份起始存档。[内容锁与旧包散列](Evidence/CameraPerformance/Release/locked-content-and-original.json) · [历史基线](CONTENT_LOCK.md)

## 0.2.0 美术版与原文

原版内容来自 `humanistic-studio-v3.3` 的 `0bba0de`。由该提交的原函数重新导出的剧情图与 Windows 0.2.0 内嵌的 346,648 字节完全一致。对照覆盖 101 个节点、146 项原操作的 151 个条件变体、三种模式、七篇档案及 32 个分页。584 组状态共执行 585,775 次断言。源码对比另核对了影响存档、双语、档案、剧情与结尾的原生实现，三种存档也各自做过备份恢复。[原函数等价性](Evidence/ArtRework/Content/equivalence.json) · [两版原生源码](Evidence/ArtRework/Content/unchanged-sources.json) · [包内剧情](Evidence/ArtRework/Release/embedded-content.json) · [存档恢复](Evidence/ArtRework/Content/save-recovery-editor.json)

最后从美术版 Windows ZIP 解压启动，用个人、课堂与京都重访三种模式走完七趟。611 次实际输入及其起点、选择和到达事件逐行吻合，包含 101 个节点、143 种自然可达操作和档案全部 32 个分页。完成 28 次存档往返及 7 次语言切换。[逐行输入](Evidence/ArtRework/Release/NativeRoutes/input-trace.tsv) · [七趟路线矩阵](Evidence/ArtRework/Release/NativeRoutes/verified-routes.json)

固定内容版本为[人文版 v3.3](CONTENT_LOCK.md)。下表中的“数据已核对”表示已从原源代码及其回调导出，并执行等价性比对。Unity 的动作、存档、接触和完整路线在[质量报告](QUALITY_REPORT.md)记录。

## v0.1.0 Windows 发行包

候选 C 的普通 Windows 播放器在 1920×1080 可见窗口中以 Direct3D 11、RTX 4080 Laptop GPU 完成七次旅程。逐行核对 611 个剧情操作后，路线、选择和抵达事件全部匹配冻结基线。个人与课堂模式覆盖西雅图三种来意与两种点单，京都独立模式完成已备茶重访和单独展出茶碗。合计覆盖 101 个事件、143 种可触发的事件与操作组合、七篇档案和 32 个分页。[逐趟矩阵](Evidence/Native/Candidate-C/coverage-matrix.json) · [原始输入](Evidence/Native/Candidate-C/input-trace.tsv)

该进程运行 742.57 秒并返回退出码 0，完成 13 次空间鼠标操作、28 次存档往返、3 类持物状态重读档、一次倒壶中途暂停恢复和 7 次双语切换。两种伦敦阅读镜头另取中英文带界面的四张实机截图；专用页幅测量中，两页可见面积在独读时分别为 95.5% 与 95.7%，共读时分别为 98.3% 与 98.5%。[运行摘要](Evidence/Native/Candidate-C/evidence-summary.json) · [镜头测量](Evidence/Performers/London-C/page-visibility.csv) · [中文独读画面](Evidence/Performers/London-C/London-londonReadAlone-zh-HUD.png) · [英文共读画面](Evidence/Performers/London-C/London-londonReadShared-en-HUD.png)

真实运行日志记录一次活动 RenderTexture 的释放提示，发生在首趟录制结束后。全程存档共享冲突 0 次。完整日志与精确行号均保留。[进程退出记录](Evidence/Native/Candidate-C/session.json) · [运行日志](Evidence/Native/Candidate-C/Player.log.txt) · [逐项日志核查](Evidence/Native/Candidate-C/log-review.json)

v0.1.0 Windows ZIP 中的 170 个文件与运行的冻结目录在开场、退出后两次逐文件校验均一致。ZIP 的 SHA-256 为 `56e0ef1654595e1a4b0f273bb4db42f4bd03b8b2cbd29399579b3d82c5e1659b`。其中资源容器中的 346,648 字节叙事数据与通过 M0 核对的 JSON 完全相同。[启动时校验](Evidence/Native/Candidate-C/verified-windows-zip-at-launch.json) · [退出后校验](Evidence/Native/Candidate-C/verified-windows-zip.json) · [内嵌数据证据](Evidence/Native/Candidate-C/embedded-content.json)

## 候选 B 的回归记录

候选 B 在可见的 1920×1080 Windows 窗口中运行，Unity 6000.3.30f1 通过 Direct3D 11 使用 NVIDIA GeForce RTX 4080 Laptop GPU。七次个人、课堂及京都重访共有 611 个实际输入，逐行对照冻结故事图后，起点、选择、抵达事件和顺序全部一致。程序耗时 767.04 秒，退出码 0。首趟录像结束后出现一次活动 RenderTexture 释放提示。日志另有三次存档文件被其他进程占用的提示，同时该路线的 28 次实际存档往返均通过。原始日志和逐条计数均已归档。[窗口与设备](Evidence/Native/Candidate-B/launch.json) · [逐趟覆盖矩阵](Evidence/Native/Candidate-B/coverage-matrix.json) · [进程与日志](Evidence/Native/Candidate-B/log-review.json)

覆盖全部 101 个事件、143 种正常旅程可选择的事件与操作组合，以及七篇档案的 32 个分页。六条跨城市路线覆盖西雅图三种来意与两种饮品，另一次京都重访覆盖已备茶检查点、再次摆摊与单独展出茶碗。回放执行了 13 次空间鼠标操作、28 次存档往返、3 类在手物件重读档、一次壶中途暂停恢复和 7 次双语切换。展柜还检验已取得实物、空展位、三案例并读、排序、题记保存和清空草稿恢复。[611 行输入](Evidence/Native/Candidate-B/input-trace.tsv) · [验收结果](Evidence/Native/Candidate-B/evidence-summary.json)

该版冻结 ZIP 内 170 个文件各自的 SHA-256 与实际游玩的冻结目录一致。ZIP 的 SHA-256 为 `715e011a68848acb0d83bb5b0504ce7ffb2afbb7ac2b1bd0b19008a9d4b0659c`。[逐文件比对](Evidence/Native/Candidate-B/verified-windows-zip.json) · [冻结文件清单](Evidence/Native/Candidate-B/player-files.sha256)

## 各章节迁移对照

| 章节 | 原版交互与结果 | 数据核对 | 最终构建的验收内容 |
| --- | --- | --- | --- |
| 分子与江南 | 羰基氧、环氮；退到芽尖；采摘、补线提篮、过桥、两次翻锅、炒焦小撮后挑出焦边叶、运罐、烹茶及两次取样 | 已核对 `roastScorch/removePinch`、短长观察双条件和后续记录 | 3D 原子可辨识、手接触、走到落点、涌出的物质限定 |
| 惠山 | 端杯到书案，取纸、铺纸，山泉与友人两种画法，重画或留稿 | 已核对两种 `salonSketch` 对后续京都及展柜的台词影响 | 运杯、纸与案面接触、两种实际画稿 |
| 京都 | 檐下或路边、备茶、两碗、客人先后、担或凳、换座、茶书、诗笺或碗底 | 已核对两处摊位与客序分离；京都独立重访出口与已备茶检查点 | 两段茶流与中间断流、稳盖握壶、放稳后松手、递接/扶担/垫凳、重访读档 |
| 伦敦 | 士麦那来源卡至 1713 年巴顿，磨豆、入壶、注水、移炉、倒杯；独读或共读、回应/自写、空稿修正、持稿投狮头 | 已核对文字输入的空白判定、读者待选稿存根与结尾回顾 | 器具操作、稿纸实际持有、投入口、两种语言输入及安全恢复 |
| 米兰及西雅图 | 到机前、装粉锁柄、启停泵、等分浓缩和单杯加水、答错重试、1986 菜单、三种来意与两种点单、回访纠错、对应交接 | 已核对去向条件和 `coffeeObject` 值及全部 3×2 组合 | 六种试玩组合、机器、手柄与液面、回访及相应空间 |
| 分子台 | 重合才通过，不重合可重试；腺苷与咖啡因两种占位均要观察 | 已核对 0°/360° 对齐及两次观察守卫 | 两张真正可转的模型、占位共同位置、可见的信号差异 |
| 展柜 | 取得的画稿/碗、待选稿存根、堂饮杯碟或杯套；旋转、选首位、重排、分物件题记和完成参观 | 已核对三个案例及条件化名称、实践、科学解释、历史依据和重构限定 | 每种选择实际出现的物件、无物件空位、转动、题记保存及重开 |

## 入口与档案

- `personal`、`classroom` 从 `molecule` 开始，两种模式各自存档。课堂保留每个停靠点的引导问题。
- `kyoto` 从 `kyotoArrival` 开始，实际抵达 `kyotoReady` 后保存已备茶检查点。在此模式下 `keepBowl` 进入 `kyotoRevisitEnd`。该处可摆摊重来、去展柜或返回入口。
- 七篇档案 ID 按源版为 `brew/salon/kyoto/londonCoffee/seattle/chemistry/cabinet`，共 32 个可阅读分页、18 条来源、10 条自动触发边。展柜档案另由 `finishVisit` 打开。相同地点允许手动重读原档并返回原剧情。
- 所有 101 个事件在忽略路径间状态相容性的静态图中可达。逐守卫的离线对照另用 584 组真实类型标记逐项运行，覆盖 146 个操作、151 个目标变体、333 个台词/发言者/器物文字变体。它没有计算每种游戏中可达历史的穷举数量。
- 浏览器旧存档与 Unity 的存档文件格式不同。跨版本旧存档导入尚未验证。

## 原因可追溯的三个禁用操作

首轮独立 Windows Development Player 以七次实际旅程覆盖 101 个事件、143 种能从正常剧情触发的「事件＋操作」组合。另三个声明来自受体台共享的操作表。`signalArrival/cabinet` 要求已观察两种配体，而该初始页由首次抵达分子台的状态进入。`signalAdenosine/testAdenosine` 和 `signalCaffeine/testCaffeine` 的条件会隐藏已占据位点的同一配体。前述 146 项源码对照包含这些守卫。首轮播放器仍存在单列的京都动画警告，后续画质和动作验收详见质量报告。[Windows 输入记录](Evidence/Native/Review01/input-trace.tsv) · [运行摘要](Evidence/Native/Review01/evidence-summary.json)

完整 ID 和原文见[事件映射](Documentation/ContentLock/EVENT_MAP.md)、[原版档案字段](Documentation/ContentLock/books-source.json)和[逐条件比较证据](Evidence/Content/graph-equivalence.json)。

## 带场景交互的 Windows 复测

独立的米兰存档回放已用鼠标在真实场景拖动壶到甲杯、再到乙杯。回放先选“咖啡因变少”触发重试，再选“等量”返回菜单。化学台存档回放完成了两次配体拖放、模型比对、进入展柜。两段存档都来自同一旅程中的真实游戏输入。[米兰记录](Evidence/Native/Milan-Recovery/native-result.json) · [化学台记录](Evidence/Native/Chemistry-Recovery/native-result.json)

Review03 对整条路线的回放在西雅图之后发现上一间房间被销毁，导致分子台首次重试时出现运行时异常。该构建记录了 114 步，不能用作完整旅程的通过证据。Unity Editor 另行验证了三个独立存档的读写恢复，损坏个人主存档后成功恢复到辨认羰基氧，主备都损坏时才返回分子初始页。[失败点及构建摘要](Evidence/Native/Review03/evidence-summary.json) · [存档损坏试验](Evidence/Content/Unity-save-recovery.json)

Review04 的常规 Windows 程序通过西雅图后的化学台重试，前五次完整访问均抵达展柜。第六次在伦敦共读结束后，测试回放早于下一帧输入框绘制就查询自写回信。至此实际记录 557 步、100 个事件、141 种事件与操作组合、32 个档案分页、22 次存档往返。该轮还有三类在手物件重读档检查和一次倒壶中途暂停恢复。回放程序现等待 UI Toolkit 挂载并启用输入框，再填写内容。[逐趟矩阵](Evidence/Native/Review04/coverage-matrix.json) · [播放器日志核查](Evidence/Native/Review04/log-review.json)

候选 A 的 1920×1080 实际窗口在同一输入处退出，进程退出码 13，耗时 650.55 秒。该次完整进程留在迭代记录。用归档的课堂存档可直接重做此前第 558 步，验证朗读动画结束后能写入中英混合回应。[候选 A 退出记录](Evidence/Native/Candidate-A/session.json) · [可复验输入与真实存档](Tools/QA/Inputs/LondonShared/README.md)

候选 B 的 Windows 资源容器内可定位完整的叙事 TextAsset。对其中的 346,648 字节逐字节比较，结果与 M0 核对后的 JSON 相同。以相同课堂存档执行朗读、输入自写回信和投稿三个操作，修正后的 B 已通过。[资源容器与字节偏移](Evidence/Native/Candidate-B/embedded-content.json) · [同一存档的修正前记录](Evidence/Native/London-Input-Regression/before-trace.tsv) · [修正后记录](Evidence/Native/London-Input-Regression/after-trace.tsv)

