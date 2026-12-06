# 0.3.0 人物表演与场景美术复核

京都、伦敦和米兰各用同一份游戏存档做三次比较。第一次保留 0.2.0，第二次仅更换摄像机，第三次同时采用本轮动作与摄像机。0.3.0 正式录像由交付 ZIP 解压出的 Windows 程序录制，保留原速、1920 × 1080 分辨率和可见界面。三处的起始槽 SHA-256 均与 0.2.0 对应场景相同。三段表演共有六段正式影片，分别在推荐取景和玩家可转到的侧面录制。[0.2.0 原片](../Evidence/CameraPerformance/0.2.0/Performances) · [仅升级摄像机的旧动作](../Evidence/CameraPerformance/CameraOnly/Side) · [新版推荐视角](../Evidence/CameraPerformance/0.3.0/Recommended) · [新版可达侧视角](../Evidence/CameraPerformance/0.3.0/Side) · [动作开始后再用鼠标转向的两段实拍](../Evidence/CameraPerformance/0.3.0/ActionInput) · [正式包文件校验](../Evidence/CameraPerformance/Release/player-identity.json)

## 京都分茶与交碗

摊主先看放碗的位置，托住壶柄、扶盖、起壶。第一股茶收住后壶嘴才移向第二碗。低凳路线的挑担者放下负重，伸手接碗，扶碗人与接碗人的手有一段同时接触碗的时间。侧拍能顺着壶嘴找到桌上的两碗，也能分辨凳、担篮、携具和烧水炉各在什么位置。由可编辑角色动作读取的第 49 帧，手部皮肤距壶柄约 0.42 mm、距盖约 0.26 mm。游戏中的分茶与来客交接另有连续窗口原片，可查动作的先后、人物外形及袖口遮挡。[Blender 表面测量](../Evidence/CameraPerformance/Blender/kyoto-pour-contact.json) · [京都正式包推荐视角](../Evidence/CameraPerformance/0.3.0/Recommended/Kyoto/ordinary-1080p30.mp4) · [京都正式包侧面](../Evidence/CameraPerformance/0.3.0/Side/Kyoto/ordinary-1080p30.mp4)

## 伦敦共读

持报者先转向邻座，取报后沿中央折痕展开。另一人先看向纸、换重心，然后靠近桌边，伸手接住页缘；持报者空出的一手压住桌面。独读时邻座侧身让出位置。纸页弯曲随两端抓点变化。玩家较快连续选择时，早期版本发生过纸页先行、手还在桌边的问题。本轮让展纸承接已经完成的拾取，从折报外露的书脊开始跟手。

正式包在推荐机位录得 175 次共读逐帧采样。初始 0.52 秒内，发起者右中指根与握点最大相距 0.399 mm，全段最大为 0.413 mm。2.49 秒以后的稳握阶段，邻座左中指根到另一侧页边最大为 0.348 mm。独立侧拍的 176 次采样中，相应三项为 0.436、0.520 和 0.336 mm。约 36° 水平侧角、稍微俯看时，两颗头、双手和展开的纸页同时清楚。在纸边的平视方向，纸面仍会因透视变窄。[正式推荐机位逐帧测距](../Evidence/CameraPerformance/0.3.0/Recommended/London/motion-shareSheet.tsv) · [伦敦正式包推荐视角](../Evidence/CameraPerformance/0.3.0/Recommended/London/ordinary-1080p30.mp4) · [伦敦正式包侧面](../Evidence/CameraPerformance/0.3.0/Side/London/ordinary-1080p30.mp4)

## 米兰锁柄

咖啡师先把篮沿对准机头，抬腕、上托并旋入卡扣。肘肩与腕部共同换向，接近止点时旋转减慢。锁住后滤柄由机头承重，手指松开、手腕后撤。以 24 fps 读取 Blender 动作，第 84 帧篮沿进入卡座，第 119 帧到达 +22.35°。正式包推荐机位与侧拍分别记录 360 次采样。从坐入至结束，篮沿中心距卡座的最大偏差分别为 0.463 mm 与 0.384 mm。两段录像对应的锁止后位置、角度漂移均为零。侧后方能看到肩、肘和卡口在同一次动作中怎样靠近；接近机头的另一侧观察时，金属结构会挡住部分手指。[Blender 与 FBX 关节读回](../Evidence/CameraPerformance/Blender/Station-motion-readback.json) · [正式包锁柄测距](../Evidence/CameraPerformance/0.3.0/Recommended/Milan/motion-lockPortafilter.tsv) · [米兰推荐视角](../Evidence/CameraPerformance/0.3.0/Recommended/Milan/ordinary-1080p30.mp4) · [米兰正式侧面](../Evidence/CameraPerformance/0.3.0/Side/Milan/ordinary-1080p30.mp4)

## 八站侧面与身后

正式包全部十一站重新走到推荐角度、近侧、回头、抬头、低头和回正，共留存 66 幅普通窗口原图及十一段连续环视片。各站目录含键鼠输入、真实摄像机数据和读档位置。[十一站普通窗口总览](../Evidence/CameraPerformance/0.3.0/Stations/ordinary-11-places.jpg) · [各站原速视频与全尺寸原图](../Evidence/CameraPerformance/0.3.0/Stations)

| 地点 | 观察与修改 | 现场证据 |
| --- | --- | --- |
| 分子 | 新标字随原子转动。正式包正面与侧面看到了原子上的 O/N；玩家留在操作台前回头时，眼前是研究室木门及门框。低头见地板，回正后仍可选两类原子。 | [正面与侧后六图](../Evidence/CameraPerformance/0.3.0/Stations/Molecule) |
| 江南茶园 | 侧角能顺溪流找到焙棚。早期的直沟和路尽头改为自然转弯，正式包在约 54° 侧向时可见沟渠沿石岸和树根远去。约 170° 回头时地面由茶垄连续升为林坡，树冠间能看见天空。 | [溪沟侧视](../Evidence/CameraPerformance/0.3.0/Stations/Garden/02-close-side.png) · [身后林坡](../Evidence/CameraPerformance/0.3.0/Stations/Garden/03-look-behind.png) |
| 茶室 | 推荐角度见茶案、商人与陶器，侧转至开口外时能沿竹木和起伏的地面找到远处林带，墙脚连续贴地。商人手握壶、盂来回注汤。壶注盂一段在衣襟前仍有可辨的亮边。回汤初版被前臂与盂壁遮住，48 个现场机位证明单换镜头仍难读。将盂的出水唇转向案前，两手分托外壁与足部后，交付包解压后另录了 362 帧，第 237 和 245 帧都能顺着 12.5 cm 茶柱从盂唇看到铜壶内的叶片。 | [廊外与回头六图](../Evidence/CameraPerformance/0.3.0/Stations/TeaRoom) · [同档 1080p 普通程序](../Evidence/CameraPerformance/0.3.0/Stations/TeaRoom/tea-service-1080p30.mp4) · [正式原帧 245](../Evidence/CameraPerformance/0.3.0/Stations/TeaRoom/TransitionFrames/0245.jpg) · [勘景与蒙皮复核](../Evidence/CameraPerformance/Blender/Tea-return-study/Readback.md) |
| 惠山 | 压稿和持笔分给两手，笔经过纸面时墨线逐渐出现。回头可辨院墙、木棂与石径。第一轮侧门远处地面过于平整，正式包从同一角度可看见路肩、灌木和侧院开口后面的实坡。细笔尖在游戏全幅中仍不醒目。 | [正式包六角原图](../Evidence/CameraPerformance/0.3.0/Stations/Huishan) · [可编辑环境检查图](../Evidence/CameraPerformance/Blender/Rear-construction/Eight-side-views.jpg) |
| 西雅图 | 从吧台旁边能看见店员、柜台、入口与对面桌位。店员托杯让客人接稳；角色绕桌时面朝行进方向转身。另用正常速度检视从会面桌进入档案的逐帧录像，第 35 帧仍是咖啡店，第 36 帧已是档案研究室。切换中没有从楼板或门外掠过的画面。 | [柜台六个角度](../Evidence/CameraPerformance/0.3.0/Stations/Seattle) · [转场连续帧](../Evidence/CameraPerformance/0.3.0/Stations/Seattle/toLight-native-sequence.jpg) |
| 结构比较 | 偏侧能分辨两组不同颜色的杆件，外罩有厚度。首次实拍从展板背后看到颠倒的字母，随后让字体按深度和正反面绘制，并让玩家站在桌前转身。正式结构台的独立实拍中，前侧 O/N 仍可读，回头后见木门，未见字母。 | [正式结构台原图与环视](../Evidence/CameraPerformance/0.3.0/Stations/Chemistry) |
| 受体 | 侧面可见可操作筹码、中央位点与板侧端面。早期 A/C 字母能透过板背；正式受体台独立复拍时，A/C 在推荐角与侧面都清楚，转身后字母随展板退出视野，回正再次可读。 | [正式受体台六角与环视](../Evidence/CameraPerformance/0.3.0/Stations/Receptor) |
| 结尾展柜 | 三件已取得的展品放在各自台座，斜展面下的桌柜与腿保持竖直。正式包的偏侧可见桌边、包角与柜面，操作人原地转身后看见门；俯仰时可辨门框和落地门脚，回正三件展品位置一致。 | [展柜六角原图](../Evidence/CameraPerformance/0.3.0/Stations/Cabinet) |

制作侧另外用 Blender 打开八套可编辑环境，从背面与侧面拍摄。除室内和展台修补外，城市入口缺失的 3.08 米墙段已补齐，原立于门洞中央的柱移至门框。京都果园中的连续石列改为土岸和零星露石。京都摊外原本只有一道横直的沙地交界。按普通程序原先 170.4° 的回头角复拍，新土路已从摊旁经过竹栏，顺着林坡转入山谷；前景不再有横贯画面的边界。近看若干树冠仍可辨出叶片簇。京都、伦敦、米兰各自的反向全幅图保留了这些景深差异及室内接缝。[京都原来的沙地断边](../Evidence/CameraPerformance/Stage06/KyotoBeforeRoad/03-look-behind.png) · [正式包京都新路的同角实拍](../Evidence/CameraPerformance/0.3.0/Stations/Kyoto/03-look-behind.png) · [伦敦桌后与壁炉](../Evidence/CameraPerformance/0.3.0/Stations/London/03-look-behind.png) · [米兰机壳背面](../Evidence/CameraPerformance/0.3.0/Stations/Milan/03-look-behind.png)

文中的指根距离和卡口测量用于核实跟随轨迹；衣袖、整只手和壶身是否遮挡，均以窗口视频为准。[八套可编辑场景侧后观察](../Evidence/CameraPerformance/Blender/Rear-construction/Eight-side-views.jpg)

## 演员与仍待提高之处

江南的阿禾先看准芽尖，再用拇、食指捏下嫩芽；拣焦叶的师傅盯住锅内局部，另一只手留在锅旁。两段可编辑动作均按 24 fps 取样 109 帧。伦敦掌柜斟咖啡先辨杯位，身躯朝工作手移重，投书的读者先看投口；京都来客按照凳、担和碗的实际位置分别调整脚和手。西雅图吧台的交接采用双方真实抓点，会面路线最后使两位客人落坐在同一张桌旁。观察者走到桌边后由玩家决定转身方向。[江南采芽](../Evidence/CameraPerformance/Blender/AHePick-timing.json) · [拣焦叶](../Evidence/CameraPerformance/Blender/TeaMakerRoast-timing.json) · [伦敦掌柜](../Evidence/CameraPerformance/Blender/LondonKeeperPour-timing.json) · [京都负重与脚点](../Evidence/CameraPerformance/Blender/Porter-foot-contact.json)

三段主要表演中，京都接碗对观察方向最敏感。从挑担者的斗笠正后方观看时，帽沿会遮住两手短暂同持的瞬间；移到斜侧面可看清承重先后。其余站中最弱的是惠山作画。常规游玩能看清手压稿与笔杆移动，墨迹会接着出现；横向观察时，笔尖与指腹在全幅中的尺寸都很小，容易重叠。茶室手掌已清楚位于盂外，近拍时指尖张开的间距仍略显均匀，盂内少量余汤的轮廓也有棱角。
