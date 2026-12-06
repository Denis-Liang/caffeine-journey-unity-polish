# 科学器具与展柜

[ArchiveAndScience.blend](ArchiveAndScience.blend) 在 Blender 5.2.5 LTS 中制作。收藏集名称对应导出的 FBX 名称。每组在自己的米制原点上建模，便于装配和定位握持点。打开文件时显示展柜底座，其他收藏集可在大纲视图中单独打开。保留了车削截面、卷边、倒角、独立刻线和绘画面。

| 器物 | 编辑与使用 |
| --- | --- |
| SpecimenFrame | 胡桃木与铜框、指示刻线和搪瓷格网，供分子观测、叠合与信号教学使用 |
| ComparisonTray、Graduate、PouringJug | 托盘的三个定位圈、带内外壁与刻度的玻璃杯、含开口壶嘴与把手的不锈钢壶。Unity 让两杯先等分一份浓缩，再只向乙杯加入等体积的水 |
| CabinetPlinth | 木底、铜饰条和三个转台，器物依据实际存档陈列 |
| SenchaBowl、SketchRoll | 京都煎茶碗、惠山画稿装裱。两套原作画稿纹理从冻结版 HumanSalon.art 绘制结果转换并打包入 .blend；选择 InkPrint 或 FriendsProof 材质即可查看 |
| LondonPapers | 折页及投稿存根，承载玩家在伦敦的独读、共读和回应选择 |
| SeattleCup、SeattleSleeve | 堂饮瓷杯杯碟与通勤后留下的纸杯套，按原作取得条件显示 |
| TeaBud | [嫩梢的独立 Blender 源文件](TeaBud.blend)保留两片嫩叶、一枚折叠顶芽、叶齿、侧脉和细茸毛，在分子图消退时拉远至可旋转的芽体。叶序和形状接续茶园的实景采摘模型 |
| MilanCounter、ArchiveStudy | [近景陈设源文件](StudySettings.blend)保留磨石台面、倒角釉面砖、壁布、柜板、铜嵌条。四张可平铺的 512 像素手工程序纹理随源文件打包，Unity 用米制 UV 铺设 |

## 复现

1. 在仓库根目录运行 `python Tools/export-archive-art.py`，得到历史档案插图和两套画稿。需要 Pillow，原始插图从冻结提交读取。
2. 使用 Blender 5.2.5 运行 `blender --background --factory-startup --python-exit-code 7 --python Tools/model-science.py`。可编辑源写入本目录，运行资产写入 `UnityRemake/Assets/Resources/Science`。
3. 运行 `blender --background --factory-startup --python-exit-code 7 --python Tools/model-tea-bud.py` 生成独立嫩梢。再运行 `python Tools/paint-study-surfaces.py` 与 `blender --background --factory-startup --python-exit-code 7 --python Tools/model-study-setting.py`，生成陈设与纹理。纹理脚本使用 Pillow 和 NumPy。
4. 运行 `blender --background --factory-startup --python-exit-code 7 --python Tools/render-science.py`。程序逐一重新导入科学器物、嫩芽和近景陈设，检查网格与米制尺寸，并用独立摄影机生成 Blender 试渲。
5. Unity 6.3 的 FBX 导入会在源根对象上写入 100 的比例与约 270° 的 X 轴旋转。Unity 中供液面、握点和碰撞读取的位置使用独立米制父节点。项目的 [Unity 导入测量](../../Evidence/Science/Unity-import.jsonl) 与 [Blender 回读记录](../../Evidence/Science/FBX-import.json) 分别记录两个应用的实际值。

液面上的颜色来自原作的示意语境。米兰操作通过等分、增加乙杯体积和比较两杯的液位讲授总量与浓度，未为虚构咖啡分配毫克数。分子台的配体代表占位与信号，形状用于课堂示意。

