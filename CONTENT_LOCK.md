# 人文版内容冻结

原版标签为 `humanistic-studio-v3.3`。GitHub 的附注标签对象 `2f8c833d467946296cc1e1a88b42c9a2f53461dc` 指向提交 `0bba0debc3d4352c900c4167f5fe688e9da93df7`。当前版本号也写在 `game/index.html` 的 application-version 中。

## 论点

> As tea and coffee preparation, including hot-water extraction, spread and was adapted across civilizations, caffeine’s stimulating effects and shared drinking helped shape East Asian tea rituals and aesthetics, public reading and discussion in European coffeehouses, and contemporary urban coffee consumption and social habits.

> 随着茶与咖啡的制备和萃取技艺在不同文明间传播并被改造，咖啡因的提神作用与共饮实践，帮助塑造了东亚茶文化中的待客礼仪与审美实践、欧洲咖啡馆的公共阅读与思想交流，以及当代城市的咖啡消费与社交习惯。

两个段落取自 `game/v2-journey.js`，与两份获准的重制文件逐字相同。京都旁注提到的 1804 年刊本属于卖茶翁身后的接受史。士麦那是伦敦的来源卡，维也纳是伦敦档案的地区比较。1986 年菜单与当代西雅图的客人选择各有自己的年代。

在独立的 Edge 配置中还实际打开了 GitHub release 资产 826213402。原始 HTML 的 20,883,162 字节与 SHA-256 `47c49c75f7079cc2f2304e704b4ba5f8176cfe2ba34fb1f94b37dacf14cf5000` 均与发布记录一致。原作封面的两个语言版本、三入口，以及从主旅程选羰基氧、再选环氮时的中文台词与导出的数据逐字吻合。[原版浏览器核验](Evidence/Content/original-browser.json)

## 哪些内容属于这次迁移

| 类别 | 依据 | 处理 |
| --- | --- | --- |
| 人文版中启用的内容 | 入口的实际脚本顺序，`narrative.js` 合并的六张 scenes 表，`v2-journey.js`，`human-records.js` 和 `dossier-reader.js` | 从被冻结的 Git blob 导出文字、条件、题记、案例来源与操作结果 |
| 后续批准的制作要求 | [重制任务书](Documentation/ApprovedBriefs/Caffeine_Journey_Codex_Remake_Brief.md)与[重制计划](Documentation/ApprovedBriefs/Caffeine_Journey_Unity_Remake_Plan.md) | 独立 Unity 和 Blender 制作、人物接触、Windows 离线体验、可恢复存档、性能与录像有各自验收。旧浏览器存档导入单列 |
| 原库并存的其他线和历史稿 | `main`、`release/studio-playable-v4`、`game/journey-casework.js`、`narrative-boston.js`、`narrative-care.js`、`narrative-trade.js` 等 | 保留源资料。入口引用了 journey-casework 的样式，未加载该 JS 的旧路线。波士顿等不在本版 101 个场景中 |
| 旧版视觉和 QA 记录 | 原提交的 `Modeling`、`release/Full-audit`、`release/StudioV3` 和发布媒体 | 用于动作、构图和历史语境对照，旧版截图、帧率和录像只证明旧作 |
| 上次本地「山口留盏」原型 | 独立本地 Unity 原型，处在另一仓库 | 原型茶亭的地点、角色及留盏结局不属于此次冻结的历史路线 |

## 如何核查

- [机器可读事件图及原文](UnityRemake/Assets/Resources/JourneyGraph.json) 包含 101 个事件、146 个事件内操作、151 个条件目标、8 个地图停靠点、三种入口、动态台词和展柜。个别操作 ID 在不同事件复用，主键为事件与操作 ID 的组合。
- [逐事件对照表](Documentation/ContentLock/EVENT_MAP.md)列出每个操作的目的地。[原版档案数据](Documentation/ContentLock/books-source.json)完整保存作者的英文和中文段落、史实与重构、问题、时间线和来源。
- [入口核对和源文件指纹](Documentation/ContentLock/source-index.json)保留脚本加载次序、场景命名空间、源文件摘要、互动面板、存档和档案等额外行为。成对文本按原版先英文后中文读取。
- 在仓库根目录运行 `node Tools/export-content.cjs`。工具从确切提交取得源内容并核对 Git blob。运行时只读导出的 JSON，无需 JavaScript 引擎。比较工具用冻结源码核对所有操作条件、目的地、标记、证据、台词以及展柜名称和回顾，结果在[等价性记录](Evidence/Content/graph-equivalence.json)。

