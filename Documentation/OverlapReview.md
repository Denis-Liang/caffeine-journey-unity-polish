# 0.3.4 人物服装与场景接触复查

Windows 发行工程为 `ff23c14`，使用 Unity 6000.3.30f1、URP 17.3.0 与 Blender 5.2.5。Windows ZIP 的 SHA-256 为 `63feba6c00122c9a6c157bfab4f309ee3896734b92e7235510f1a107e1a3f016`，逐项核验了 170 个玩家文件。实机录制与路线测试从同一 ZIP 解压启动。[Windows 包收据](../Evidence/OverlapReview/Release/windows-package.json)

| 试玩位置 | 可以亲自复看的变化 |
| --- | --- |
| 江南炒茶、封罐 | 拖动木柄提锅、落锅。到封罐对白时，对着脚夫弯曲的肘部看袖子，再转到侧面看罐、手和炉口。 |
| 茶室回汤 | 看领口接到斜襟的地方、腰带和桌后沿。倒汤时观察袖子与壶的间隙，归盖时看铜盖落在木垫上的位置。 |
| 京都接客 | 选择低凳，让脚夫坐下。看持担者让开的路线、衣摆与凳板，以及右手从碗壁外侧收指的位置。 |
| 惠山画春景 | 旅人到达时可以绕到侧面看两脚下的石铺。随后从画友侧面看执笔、压纸和收笔。 |
| 伦敦读报、投书 | 看两位读者的马裤、鞋底与木板。投书前按住右键转到能正面看见蓝衣读者的角度，再看空手沿身体外侧放下。 |
| 米兰与西雅图 | 在米兰看取杯时的鞋底与柜沿。在西雅图选工作桌时侧看挎包下方的衣摆，再试选外带，看等车人两脚落在门槛内侧的木板上。 |
| 搬运 | 篮、罐或茶具在手时，从背后看旅行者肩带经肩胛连回衣身。送茶篮和凉罐时，观察行走路线经过桥头、木板与对岸的顺序。 |

## 重现两张截图

第一处发生在江南制茶的封罐对白 `jarLeaves`。脚夫说“我用手腕贴了贴，罐子凉了”，旧版仍把炒茶师摆在炒锅后。在 0.3.3 的骨骼姿态和渲染网格上，围裙实际穿过了铁锅和炉体。新版让脚夫站在凉罐侧面。按右键拖到人物侧面，可以同时观察衣摆、架腿和贴到罐壁的手腕。[江南同存档前后画面](../Evidence/OverlapReview/Release/Screens/jarLeaves.jpg)

第二处是茶室的回汤 `returnTea`。检查茶商静立时的领口、腰带和桌后沿，再选择回注，依次看俯身、抬盏、倾倒和收手。旧版角色的中心越过桌后沿 10.4 厘米。旧版现场还测到了衣领与壶身相交。视角由右键按住拖动，松开即停，Home 可回到推荐机位。[茶室同存档前后画面](../Evidence/OverlapReview/Release/Screens/returnTea.jpg) · [两处逐网格比较](../Evidence/OverlapReview/Release/reported-pairs.json)

## 检查方法

### 交付版的几处近景

- 在江南，脚夫和采茶人的裤管曾在弯膝时露出两块三角形皮肤。重新裁好裤口并跟随踝部蒙皮后，用 5 个自然存档检查了 92 个单侧裤脚姿态，从裤口至其上方 16 厘米，衣面与皮肤交切为零。草鞋和露出的脚踝保留。[同档同角度裤脚近照](../Evidence/OverlapReview/Release/Screens/jiangnan-cuffs.jpg)
- 阿禾蹲在桌旁采茶时，原鞋底偏在脚趾外侧。现在左右鞋底各按她自己的足形编制，鞋绳沿各自的脚背落下。从桌旁向下看可以复核前掌、鞋尖和鞋绳的位置。在相同姿势下，旧鞋约 66.8% 的承重脚底投影落在鞋底轮廓外，新鞋为 0%。对其余六名穿开放草鞋的男性另行量了十二只鞋，前掌内侧约 1.16%–1.26% 的足底面积伸出鞋缘，最远约 7.3 毫米。[同档同角度草鞋近照](../Evidence/OverlapReview/Release/Screens/AHe-sandal-comparison.jpg) · [送茶篮时的双脚全景](../Evidence/OverlapReview/Release/Screens/AHe-basket-context.jpg)
- 封罐时，让脚夫放松左手，用腕侧贴罐。重新测了两只手的五指、手掌和远端前臂，分别检查陶壁、罐口和内部。最近的腕部皮肤距离陶面约 1.1 毫米。此处人物陶壁、炉口和罐架均通过指定姿态的检查。镜头移到脚边时仍有一处右裤脚压入晾棚石柱座棱角，涉及 13 个衣物顶点，最深约 8.8 毫米。[逐手指和陶壁测量](../Evidence/PlacementReview/Published/Porter-and-jar.json)
- 在西雅图拿杯后走向工作桌，能从侧面看到旅行者的挎包和棕色衣摆。旧裤管随大腿抬起时会刺穿衣摆，重新调整了裤腰形状和衣摆权重。[同一动作的腰侧实拍](../Evidence/OverlapReview/Geometry/Published/Appearance/Seattle-coat-hip.png)

### 取样与判读

在交付版的七趟路线中，保存了 3,250 个实际运行姿态。选择其中 496 个姿态作三角面检查，覆盖 101 个剧情节点和 16 个人物场景实例，实际出现的渲染部件均能匹配到导入网格。另对 14 个骨架的 882 个实际画面检查鞋底与可见路面。江南下桥时有两帧双脚同时离地约 8 厘米，前后取样中各有一只脚重新承重。两张截图中指定的五项检查均在新版抽样中得到零相交。[采样和正式包校验](../Evidence/OverlapReview/Geometry/Published/After/proof.json) · [指定部件前后结果](../Evidence/OverlapReview/Release/reported-pairs.json) · [全线路面结果](../Evidence/PlacementReview/Published/All-stations.json)

Windows 客户端用独立存档走原有剧情。渲染前的跟踪脚本读取激活角色的骨骼、表情权重、刚体器物变换，以及进入人物附近的场景网格。普通游玩无需启用跟踪。Unity 编辑器导出 FBX 导入后的三角面、蒙皮权重和绑定矩阵。Blender 在相同世界坐标重建皮肤、衣物和器物，对三角面做相交检测。茶液、茶柱及折页采用运行时形状。

按剧情节点、动作和同场演员组合选择姿态。动作抽查起、中、末段，较长的静立对白抽查开始和末尾。先检验包围盒，再排除相邻共享顶点的面与仅相切的面。两个三角面均穿过对方平面超过 0.3 毫米时记为一组相交。表中的毫米值是三角面穿过对方平面的局部量，不能作为整件衣服或器物的穿透深度。

衣物缝份、贴身叠穿、鞋底接地和手握器物也可能产生相交记录。应结合原速画面、渲染可见性和接触位置判断。这个算法会漏掉整体包在另一物体内部而没有相交边界的网格，两次抽样之间的瞬间也要靠录像复看。

逐站表列出开启渲染的人物。眼球、眼睑、睫毛和牙齿等贴合部件的角色内相交由实机近景复看；少于 30 个三角面的单件跳过自身折叠检测。两个人物之间，以及人物与道具、家具和周边环境之间，仍按实际表面进行配对。分子和展柜画面也在路线记录内。[各站抽查](../Evidence/OverlapReview/Geometry/Published/After/Stations.md)

旧包没有输出逐帧折页、几处动态液面和一处京都静态批处理部件的可重建几何。这些旧版部件已逐项列在表尾，同存档实机录像仍保留它们的实际画面。[旧包抽查范围](../Evidence/OverlapReview/Geometry/Published/Before/Stations.md)

木地板的复核使用可见靴底和实际木板表面。伦敦的鞋底支撑面经脚跟、前掌、左右侧与中央五个位置求得。Unity Play Mode 中还用角色控制器从侧面走向九件真实场景构件，记录首次侧向接触。[构件与实测方向](../Evidence/OverlapReview/Physics/walk-fixtures-retest.tsv) · [Unity 6.3 Mesh Collider 组件](https://docs.unity3d.com/6000.3/Documentation/Manual/class-MeshCollider.html) · [Collider.excludeLayers](https://docs.unity3d.com/6000.3/Documentation/ScriptReference/Collider-excludeLayers.html)

## 仍能看见的局部接触

在京都低凳接盏时，卖茶人与脚夫的左袖短暂相交，取样中的最大局部量约为 3 毫米。把镜头降到西雅图咖啡师的后侧，可看到衣摆附近一小段深色交界。茶商弯肘时的肘胸衣褶、惠山握笔时的拇指根和袖边也在逐项表中标出。图表列有节点、镜头方向和对应的实际游戏画面。[九类接触及实机近照](../Evidence/OverlapReview/Geometry/Published/Appearance/网格余项.md)

## 鼠标与持物

正常游戏窗口分别从三个位置按住锅柄提锅、放下；屏幕上的提／放按钮也能完成两翻并进入下一步。另用正常存档走完送篮、送罐、端茶。右键按住拖动转头，放开后移动鼠标能维持镜头方向。[三个锅柄落点](../Evidence/OverlapReview/Release/Mouse/physical-handle.json) · [按钮操作](../Evidence/OverlapReview/Release/Mouse/four-buttons.json) · [转头、松开和回正](../Evidence/OverlapReview/Release/Mouse/right-drag-and-release.json)

## 复测入口

- `Tools/OverlapReview/inspect_reports.py` 读取封罐和回汤的真实存档，在 Windows 游戏内执行原有选择。
- `Tools/Run-NativeReplay.ps1 -MeasureOverlap` 走七条测试路线，在独立目录保存时序、姿态和输入结果。
- `CaffeineJourney.Production.OverlapMeshCatalog.Export` 在打开该版本的 Unity 编辑器中导出渲染网格目录。
- `Tools/OverlapReview/run_geometry.py` 接受 Blender 程序、网格目录、姿态文件和输出目录，可重新计算逐人物、逐节点的检测表。
