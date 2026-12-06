# 面部表演与复查

茶商提醒给书案留茶时，先看客人，再看桌上的第二只杯。说完这句话，嘴角放松，转到对照两杯的手记时安静观察。京都卖茶人的唇角和内眉、诗人略偏向一侧的神情、伦敦掌柜的平直口形，以及西雅图店员和等杯同伴的神情都单独调整过。头颈和视线的大方向仍来自这些角色自己的工作与会面动作。

游戏采用原有中英文字幕。开口、圆唇、展唇和合唇跟随所选语言的原句、音节与停顿，整句结束会回到休息姿势。游戏没有对白录音。说话的人由当前节点的实际发言人和玩家已做的选择决定。听者在对方停句时才逐渐松眉或改变眼神。蓝衣脚夫和炒茶师共用一套江南工作者模型，各有自己的说话速度、神情及发言时机。茶馆门边的客人从画外说话，此处茶商侧耳听。

**可编辑面部**

打开 `Production/Characters/FacialPerformances.blend`。初始显示茶商，在 Outliner 单独显示其他角色的 `expression study` 即可切换。每张脸包括六个可调形态、独立上下唇边、口内齿弧与舌面，以及各自跟随眼骨的一对连续眼球。眼白、虹膜与瞳孔在同一表面上相邻，原角色文件保留可闭合的上下眼睑。角色原有脸部贴图、服装、骨骼和动作仍由对应的可编辑人物文件提供。[面部源](../Production/Characters/FacialPerformances.blend) · [制作与再导出脚本](../Production/Characters/Foundations/facial_performance.py)

如已在表情库中修改控制点，从仓库根目录执行以下命令会将表情重新计算到原有的角色骨架上。使用 Blender 5.2.5 LTS。

```powershell
blender -b --python-exit-code 1 --python Production/Characters/Foundations/facial_performance.py -- --from-library
```

URP 材质保留人物所处位置的灯光、阴影与脸部纹理，对面部使用较弱的环境遮蔽。Unity 导入器从同一份三角网格分别计算中性脸和每个表情的法线、切线，避免原 FBX 的错误法线在鼻翼、唇角和眼睑刻出黑边。茶商的欢迎神情主要落在颊面。低头介绍茶杯时，下颌的活动会带动两侧唇角，圆唇发音时也能收回来。[同一姿态的法线诊断](../Evidence/Performance37/Faces/normals-study.jpg) · [材质](../UnityRemake/Assets/Art/Characters/Facial/PortraitSurface.shader) · [面部导入器](../UnityRemake/Assets/Editor/FacialModelImporter.cs) · [演员运行脚本](../UnityRemake/Assets/Scripts/Journey/FacialPerformance.cs)

**怎样核对**

- 茶商原机位对照图取自普通 Windows 玩家的原速录像，在相同台词开头对齐。图中标注了相对实际台词出现的时间，眼神和嘴角可一起看。另附 Blender 的中性、介绍和俯视角三张图，便于在平缓的工作室灯光下查看唇面。[茶商原机位](../Evidence/Performance37/Faces/teahouse-speech.jpg) · [Blender 三个角度](../Evidence/Performance37/Faces/merchant-studio.jpg)
- 从 14 个自然存档分别打开中文版和英文版，各停留七秒，核对每个实际角色的口形、眼睑及眉颊读数。这组测试覆盖 14 张脸与蓝衣脚夫的独立表演身份。它记录了静止观看、说话和倾听，另外一组按实际剧情选择做动作，测专注时的脸。[双语角色](../Evidence/Performance37/Faces/facial-roles.json) · [工作时的脸](../Evidence/Performance37/Faces/facial-actions.json)
- 28 次正式复演共记录 5,037 条角色采样，两个语言版本的发言人均与原存档相符，旁听者的下颌始终闭合。另有 8 项工作动作、525 条动作中采样，各人物进入专注状态后均能合口。采茶的普通窗口另记录到阿禾眼睑闭合权重 97.3%。京都脚夫朝向同伴时通常只见侧后轮廓，米兰师傅朝机器低头，西雅图顾客在远处。这些自然机位展示了角色所处的实际距离与遮挡。[正式验收](../Evidence/Performance37/Faces/checks.json) · [15 个身份的玩家实帧](../Evidence/Performance37/Faces/cast-camera.jpg) · [原帧与影片指纹](../Evidence/Performance37/Faces/cast-camera.json)
- Blender 逐一重新导入 14 个出场的脸部 FBX，量出肌肤形态位移和所用骨骼。另用每间距 0.4 毫米的正面射线检查眼睑闭合时的可见眼球面积。眼角仍可能留下细小可见区域，低头、遮挡或侧身时，普通机位只看得到部分面部。[84 个形态](../Evidence/Performance37/Faces/fbx-morphs.json) · [28 只眼的复查](../Evidence/Performance37/Faces/eyelid-apertures.json)
- 再从可编辑表情库独立重导这 14 个 FBX，逐点比对中性脸和六种形态。材质顺序和网格拓扑一致，全体角色的坐标最大差为 0 毫米。移至临时目录重新打开 36 个 Blender 源文件后，899 个嵌入图像均可解码。[表情库重导比对](../Evidence/Performance37/Faces/editable-reexport.json) · [源文件复开记录](../Verification/Art/Portable-Blender-source-audit.json)
