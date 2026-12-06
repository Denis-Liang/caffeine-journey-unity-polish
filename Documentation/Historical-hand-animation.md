# 历史人物的手部动作

## 源动画和游戏中的最终姿势

江南阿荷拣叶、制茶师挑焦、伦敦店主倾壶、伦敦读者投纸和米兰咖啡师锁柄有可编辑的 Blender 动作。分镜与器物位置保存在 `Production/Characters/Stations/*.blend`，建模和关键帧脚本在同目录的 `Scripts`。实际导入游戏的五个 FBX 位于 `UnityRemake/Assets/Art/Stations/Performers`。原生曲线定义躯干重心、目线、脚步、器物位置和动作时间。

游戏在 `HistoricalPerformer.Drive` 采样每个原生动作，然后在 `HistoricalToolArms` 按角色皮肤的绑定姿态调整手臂。阿荷、制茶师和读者保留采样时的拇指与食指夹持位置及指骨弯曲。店主的拇侧握木柄，另一手扶壶钮。米兰在第 84 帧入座、119 帧锁止。左掌按台的世界位置和旋转沿用原作，左前臂分担旋转。右手从握住到脱离沿世界空间的指根目标、手掌朝向和手指方向过渡。直接打开 FBX 默认预览时看到的是基础动作。

伦敦研磨、取用器物和按泵是 `BarService` 的程序动作。铜臼双耳、木杵、量勺和热水壶各有可编辑源，位于 `Production/BarImplements`。木杵中心在 `PestleGrip`，外径随高度变化。店主在进入研磨节点时站在臼后。扶臼的手由近侧附耳上方落下，握杵手的手指按骨长绕过圆柱表面。西雅图出杯和交接在 `HistoricalGathering.Seattle`，服务者从靠自己的一侧托碟，客人接杯耳和碟的另一边。江南炉前的手、木柄和散叶由 `HistoricalRoastPan` 的同一锅位驱动。

## 在编辑器和 Windows 游戏中重放

在仓库根目录打开 PowerShell。启动 Unity 官方编辑器后，下列命令从当前工程加载已烘焙的历史场景，在临时预览场景返回五个原生动作关键帧的双腕角度和器物距离。采样使用游戏的 `HistoricalPerformer.Drive`。预览场景在命令返回时关闭。

```powershell
$preview = Get-Content -Raw Tools/MotionReview/preview_working_arms.csx
unity command script eval $preview --project-path UnityRemake
```

若要看玩家实际时间步下的解剖约束和手在两帧之间的轨迹，用已解压的 Windows 游戏运行 `Tools/MotionReview/prop_contacts.py`。它逐案复制玩家正常留下的存档，打开独立的后台 D3D11 游戏进程，执行真实故事动作，每案存储输入轨迹、原始逐帧数据和文件散列。

```powershell
python Tools/MotionReview/prop_contacts.py 'C:/path/to/Caffeine Journey.exe' 'C:/Temp/caffeine-motion-review' mortar espresso tea
```

工具的测量对象各不相同。解剖监测器量指根、手腕和前臂的最终相对旋转。伦敦报告另量拇指末节与中指末节中心到木杵轴线的距离、内角，以及扶臼手对铜壶外包半径的间隙。它们都不等同于逐顶点的皮肤或衣服碰撞测试。验收还须核对正常速度的玩家侧面录像，尤其是伸手、撤手与交换支撑的瞬间。

伦敦研磨还提供独立的蒙皮检查。运行下列命令后，编辑器会在 11 个动作时点烘取人物身体网格，用 Blender 源里的木杵及铜壶车削剖面逐点计算间隙。负值表示顶点进入物体。该检查覆盖受测时点、人物裸露皮肤和器物主体。指骨报告与正常速度录像另行保存。

```powershell
$skinProbe = Get-Content -Raw Tools/MotionReview/inspect_grind_skin.csx
unity command script eval $skinProbe --project-path UnityRemake
```

在 Blender 中独立读取原始 FBX 的命令如下。此步骤不会保存或修改模型。

```powershell
& $blenderPath -b -t 2 -P Tools/MotionReview/read_authored_wrists.py -- C:/Temp/caffeine-fbx-wrists.json
```

