# 京都路旁的移动茶摊

三得利美术馆将卖茶翁在京都内外携具设摊、向行人奉煎茶的活动记在十八世纪中叶。游戏将运输、备水、加热和候客安排在同一桌边。展览中木米的渐变釉炉制作于 1824 年。游戏里的无铭文素烧炉、铁水壶、木桶和携具架属于依据工作需要作的叙事复原。[三得利美术馆展览第二节](https://www.suntory.com/sma/exhibition/2023_1/display.html?ke=hd)

## 工作面与走位

- 运输架宽约 0.6 米、高约 0.92 米。它有两根落地托木、三层竹木板、背撑及可见的织带。卷席可挂上层，布巾在中层，收纳格开向桌边。
- 炉架的底板为隔热石板，底下有托木。炉口剖出通风孔，炉腹中可见炭，三个支爪支承铁壶。壶上有提梁、耳、盖钮和中空的短壶嘴。操作动画另有用于分茶的侧把壶。
- 开口木桶内有水线，竹勺横在桶沿。另一只带盖小木桶用于携运。炉架、木桶、运架和燃料筐共有五组独立可编辑网格。Unity 中的可移动组跟随两种选址对应的真实茶桌位置。
- 路面展开为唯一的土路、苔地与车行肩缘图。近处有石头与排水浅沟、根盘和树下植物。远处的木门连着路肩步石，村屋侧面有封山墙、竹木格窗和挑椽，山谷延续到背景。
- 供人物通行的桌前空间保持平整。靠路肩的松土稍拱高。树冠由真实分枝与有透光孔隙的叶簇构成。叶簇十六格图集由本项目绘制，路面颗粒采自项目已有的 CC0 RoadEarth 扫描。[已有扫描来源清单](../Environment/SOURCES.json)

## 编辑与核查

`model_roadside.py` 调用 `roadside_landscape.py` 创建模型。`paint_roadside_local.py` 生成叶纹、树皮、木工材料与地表图。`review_environment.py` 在 Blender 5.2.5 LTS 的真实透视相机上检查正面、侧面、工作侧和谷道。最终 FBX 重新导入 Blender 后有 50 个网格、337,115 个三角形。Blender 中的净水、随行炉和竹架使用真实米制单位。[导回量测](../../Evidence/ArtRework/Kyoto/Blender/Blender-FBX.json) · [工作侧](../../Evidence/ArtRework/Kyoto/Blender/Working-side.jpg) · [房屋侧面](../../Evidence/ArtRework/Kyoto/Blender/Valley-side.jpg)

Unity 的 `KyotoSettingFactory.Bake` 从 FBX 的 DatumCentre、DatumFar 和 DatumWest 校准米制标尺和朝向，并生成 URP 材质。入口锚点 PlayerSpawn 位于 Unity 世界坐标 (-0.63, 0.03, -2.24)。侧向接近位置位于默认机位以西，路肩果林、排水浅沟及储柴棚分列近中远，枝叶在行人头部以上让出视线。[侧向复拍](../../Evidence/ArtRework/Kyoto/Blender/Approach-side.jpg)

上述 Blender 原图采用中性光，保留环境原貌。带角色、界面与正式光照的成片由 Windows 游戏录制。
