# Unity 重制资产台账

## 0.3.9 · 京都袖肘和壶柄接触

制作源 `KyotoPour.blend` 中有 927 个右袖顶点调整了上臂和前臂之间的蒙皮权重。覆盖内肘的布面随前臂转回，原有裸腕和袖口可继续编辑。Unity 茶主预制体另外记录了 1,373 个环指采样点和 1,659 个中指采样点。横柄的碰触数据来自游戏中可见的陶柄模型。[导出核对](Evidence/Kyoto39/Sleeve/export-contract.json) · [动作位置](Documentation/KyotoContact39.md)

## 0.3.8 · 京都卖茶人的手与茶器

竹茶则、白陶水注和陶壶的取放动作使用游戏中各自的柄、壶口和桌面定位。卖茶人的可编辑分茶表演保存在 `Production/TeaService/KyotoPour.blend`，Unity 使用 `Assets/Art/Kyoto/TeaService/KyotoPour.fbx`。在右袖内补回 3,287 个前臂皮肤面，逐帧核对了 49 根骨骼和 6 个壶盏目标。这套演出在路边和檐下都可复现。[制作与复测](Documentation/KyotoWrist38.md) · [Blender 导出对照](Evidence/Wrist38/Source/cuff-export.json)

## 0.3.7 · 脸部模型与表演

`Production/Characters/FacialPerformances.blend` 保存 14 张可独立编辑的角色脸，每张有六个脸部形态。Unity 重新绑定到原人物的头颈与眼骨，在场景里使用原服装与骨架。共用脸型的江南脚夫另有表演身份。眉毛、口腔、内收上齿、舌面及带虹膜的眼球使用随工程交付的材质。[Blender 源文件复开记录](Verification/Art/Portable-Blender-source-audit.json) · [面部导入检查](Evidence/Performance37/Faces/fbx-morphs.json)

## 0.3.6 · 京都低凳

手指和袴褶、拇指和竹杆、工作服袖口和三块杉木桌板都使用实际游戏网格测量。京都预制体增加脚夫衣肩和工作袖的蒙皮采样。握杆方向、指骨开合和肘腕轨迹保存在 Unity 动作源码，能与已有 Blender 人物、服装及竹杆原件一同编辑。[动作和测量说明](Documentation/Kyoto36.md)

## 0.3.5 · 服装、鞋底与内装

六名演员重做了开放草鞋的边缘和承托面。旅行者背部斜带及西雅图收纳架重新拟合。京都诗客、茶商和惠山画友的制作源与游戏 FBX 均已恢复双侧足踝上方的皮肤；诗客袴的左右布褶分别随同侧腿移动。35 份可编辑 Blender 文件已移到独立目录逐一打开，899 项内嵌图像成功解码。[实机照片与资产核验](Evidence/ContactReview/Appearance/index.html) · [制作源单项指纹](Verification/Art/Portable-Blender-source-audit.json)

## 0.3.4 人物服装

14 个 Unity 人物 FBX 对应 15 个可编辑人物制作源，京都茶主分别保存中性源和带倒茶动作的源。茶商和脚夫的领边、袖口、围裙和腰带按身体姿态重新拟合。江南脚夫、炒茶师和采茶人的裤口随踝部弯曲，裤口下缘保留草鞋上方可见的裸踝。采茶人阿禾使用按双脚分别拟合的编织鞋底、包边和鞋绳，Blender 源和 Unity FBX 均已更新。伦敦马裤在坐姿下连续至袜口，旅行者的肩带和下摆与衣身共同蒙皮。35 个完整 Blender 制作源在隔离目录重新打开，保存的 899 项内嵌图像全部可解码。[人物目录与实测图](Evidence/OverlapReview/Costumes/README.md) · [独立打开结果](Verification/Art/Portable-Blender-source-audit.json)

## 0.3.3 手部与器物

京都主人的分茶动画在 Blender 中重新打键。两版 FBX 重新导入后均有 92 个对象、80 个网格、49 根骨骼，各网格顶点数一致。比较全部 145 帧，壶、壶嘴、壶柄、壶盖握点和两只茶杯的位置相同。茶室预制体另外保存从茶商皮肤和手指权重抽取的表面点，在双手随盏倾斜时为陶壁留出空间。[FBX 核验](Evidence/MotionReview/Blender/kyoto-fbx-parity.json) · [陶柄接触实测](Evidence/MotionReview/Blender/kyoto-shipped-surface.json)

惠山使用画者末节指垫与实际笔杆位置来安排执笔手，纸张、两张画作和笔的复位点共用同一张桌。西雅图的杯托、杯耳和台面随实际器物判定交接，另从可见皮肤和袖口烘取顶点检查手腕是否穿入柜台。

## 0.3.2 可点击器物

江南茶园、茶馆、文人茶会、伦敦、米兰、西雅图的六个预制体分别保存 72、25、2、22、26、56 个可点网格，共 203 个。制作工具从导入网格保存顶点及三角面，发行程序按相机和器物当下的位置判定拾取。独立的短时、长时浸泡观察使用同一只釉面小盏的两份实例和相等的液面高度。物签按实际牌面接收点击。离开比较台后回到原茶席布置。[制作工具](UnityRemake/Assets/Scripts/Journey/HistoricalTouch.cs) · [拾取几何](UnityRemake/Assets/Scripts/Journey/HistoricalPickSurface.cs) · [茶样比较台](UnityRemake/Assets/Scripts/Journey/TeaTimingTable.cs)

0.3.1 沿用 0.3.0 的 Blender 源与导入模型。构建时 Unity 重新编号了五个预制体和入口场景中的本地对象。按序列化字段、组件及本地对象引用比对，六个资源的 362 个对象一致。[逐资产核对](Evidence/CameraPerformance/0.3.1/scene-comparison.json)

## 0.3.0 自由观察与人物表演

35 份可编辑 Blender 源共含 1,033 条已解码的内嵌图像记录。最后修改的京都环境单独在临时目录重新打开，核对了 54 个网格、31 张打包图像和最终运行 FBX。游戏内 14 个人物的用于颜色贴图的三角形逐一通过 UV0 面积检查，各角色导入骨架均为 49 骨。[可移机检查](Verification/Art/Portable-Blender-source-audit.json) · [逐人回导记录](Evidence/CameraPerformance/Blender/Cast-FBX-UV0-soles-portability.json)

14 个在游戏内出现的角色更新了侧后面、衣领和眼神控制。主要角色可在 Blender 中编辑衣袖权重、眼球骨骼、肩胯动作与手部接触。京都的源文件含两段独立出水和挑担者落脚，米兰的源动画含托柄、锁止及退手。伦敦共读的两页纸和两个读者的手部目标由同一张折页驱动。[人物源](Production/Characters) · [京都分茶源](Production/TeaService) · [人物返修记录](Evidence/CameraPerformance/Blender/Performance-Notes.md)

十一处现场沿用原有步行区。可编辑的东亚场景、城市室内与展台分别补充了侧后方支撑、门窗、山坡、机体外壳和展柜背件。真人资料用于动作观察，游戏内附有原角色底模、字体、物件纹理的署名。[动作与参考出处](Evidence/CameraPerformance/Blender/Station-direction.md) · [侧后构造](Evidence/CameraPerformance/Blender/Rear-construction/) · [底模与许可](Production/Characters/Foundations/SOURCE-CREDITS.md)

## 0.2.0 可编辑交付

| 资产 | 可编辑源与运行时对应 | 授权与检查 |
| --- | --- | --- |
| 14 名角色、服装、手与动画 | `Production/Characters`、`Production/TeaService` 对应 Unity 的 Kyoto、Characters、Stations 目录 | [角色底模与来源](Production/Characters/Foundations/SOURCE-CREDITS.md) · [14 个实际 FBX 回导与人物实机](Evidence/ArtRework/Blender/Character-Art-QA.md) |
| 京都茶摊、器具、路面与植被 | `Production/Kyoto`、`Production/TeaService`，京都分茶动画与来客使用独立 FBX | [器物尺度与年代](Production/Kyoto/Roadside-reference.md) |
| 江南茶园、茶室及惠山 | `Production/EastRooms`，完整可编辑场景归入 `Production/HistoricalRooms` | [美术依据及导出流程](Production/EastRooms/Art-reference.md) |
| 伦敦、米兰与西雅图 | `Production/Interiors`、三份城市场景 Blender 源、城市场内 HDR 反射图 | [六组 CC0 实物材质的作者和原始散列](Production/Interiors/SURFACE_SOURCES.json) · [实际 FBX 的 UV0 检验](Evidence/ArtRework/Interiors/Runtime-FBX-UV0.json) |
| 分子、受体、比较台与展柜 | `Production/Science/CollectionFurniture.blend` 及现有可操作展品，对应 `Assets/Resources/Science` | [研究与陈设说明](Documentation/ArtRework.md) |

35 份 Blender 源已在不同临时根目录重新打开，并成功解码 1,025 条嵌入图像记录，同一纹理在不同源文件中可能重复。制作项目没有运行时依赖的外链模型文件。[独立复开记录](Verification/Art/Portable-Blender-source-audit.json)

## 0.1.0 资产记录

| 资产 | 作者、来源及授权 | 可编辑源与输出 | 运行验证 |
| --- | --- | --- | --- |
| 京都街边空间 | 本次原创，依据原版的虚构江户时期京都卖茶情境布景 | Production/Kyoto/model_roadside.py、KyotoRoadside.blend；UnityRemake/Assets/Art/Kyoto/Setting | 见 QUALITY_REPORT |
| 京都路面、木纹、灰泥、筒瓦、蓝染布和障子纸表面 | 本次原创，按固定随机种子制作纹理与法线 | Production/Kyoto/paint_surfaces.py；UnityRemake/Assets/Art/Kyoto/Setting | 随场景导入核查 |
| 京都路边环境声 | 本次原创合成风、叶声和远处鸟鸣 | 同一制作脚本及 UnityRemake/Assets/Audio/Kyoto/MapleVerge.wav | 随京都 Windows 连续实录记录游戏总线。响度与动态见 Evidence/Acceptance/C/kyoto-film.json |
| 京都人物、服饰、茶器和动作 | 人物底模、原创服装、器具及手部动画的来源列于下表 | Production 下的可编辑源及 UnityRemake/Assets/Art/Kyoto/TeaService | 发行游戏中已复核分茶、递碗和承担动作。见 Evidence/Kyoto 和 Verification/Art |


### 资产补录

| 项目 | 来源和制作形式 | 可编辑文件 / 证据 |
| --- | --- | --- |
| 京都店主、诗客、挑担者和观察者、江南采茶人与制茶师、茶商、画友、伦敦读者与店员、米兰及西雅图角色 | Blender Studio Human Base Meshes 的 CC0 男女底模；角色服饰、头饰、皮肤标记、手部和动作重新制作。部分中性角色共用基础权重 | Production/Characters/SOURCE-CREDITS.md、Production/Characters/Stations、Production/TeaService、Verification/Art |
| 京都茶具、分茶、提壶与茶席；旅担、竹篮、座凳、手记 | 原创新作，几何与动画源独立保存 | Production/TeaService、Production/TeaPreparation、Production/Kyoto/TravelAndManuscript.blend |
| 江南茶园与茶作坊、茶室、惠山书案、伦敦咖啡馆、米兰吧台与西雅图咖啡店 | 六份独立 Blender 源，保留活动部件、材料、操作锚点、笔尖、壶嘴和咖啡机冲煮头 | Production/HistoricalRooms、UnityRemake/Assets/Art/Stations、Evidence/Stations |
| 分子观测台、等分与稀释器材、实物展品 | 十件器物在 Blender 中按米建模，惠山画稿和档案插图按冻结版提取 | [器具与展柜](Production/Science/ArchiveAndScience.blend) · [独立 FBX 回读记录](Evidence/Science/FBX-import.json) · [来源与复现](Production/Science/README.md) |
| 茶梢特写与近景陈设 | 本次制作嫩叶、顶芽、叶脉茸毛与固定标本的小座。米兰磨石台、釉面砖和档案柜台为独立模型，四张表面贴图由项目脚本绘制并打包 | [茶梢](Production/Science/TeaBud.blend) · [陈设](Production/Science/StudySettings.blend) · [贴图制作](Tools/paint-study-surfaces.py) |
| 声音 | 原创合成，包括陶瓷、水、纸、手磨、泵、松散叶、脚步与场景环境，无第三方采样 | Production/Audio/make_foley.py、Production/Kyoto/paint_surfaces.py |
| 天空环境、泥面、灰泥、红砖 | Poly Haven，CC0。天空由 Greg Zaal 与 Jarod Guest 制作，三种表面分别来自 eye-candy.xyz、Charlotte Baglioni、Rob Tuytel。用于虚构复原场景的光照与表面 | Production/Environment/SOURCES.json 含官方原始页面、作者、许可、下载 SHA-256 及尺寸；UnityRemake/Assets/Art/Environment/Scans |
| 双语字体 | Noto Serif SC 的项目子集 Journey Archive Serif，按 OFL 分发；添加下标数字和带点大写 I 的字形 | UnityRemake/Assets/Resources/Typography/OFL.txt、Tools/complete-typeface.py、Evidence/Content/font-coverage.json |

CC0 材料的官方说明见 [Poly Haven 许可](https://polyhaven.com/license)。手绘构图与原版资料图的基线定位见 Documentation/ContentLock/source-index.json。

### 发行版本补充

伦敦报纸的英文／中文左页、右页与封面共六幅，来自 0bba0de 中 Modeling/London materials 的原件。转码为 PNG 时保留原像素；折叠、展开和递纸的三维动作在 Unity 中制作。对应成品为 UnityRemake/Assets/Art/Stations/Print。伦敦杵臼、粉匙、炭炉、量匙和西雅图杯碟另有 Production/BarImplements、Production/SeattleService 的可编辑文件。布料、眼睛与旅行挎带的重导出记录及十四份源文件的图像依赖审计见 Verification/Art。
