# The Journey of Caffeine / 咖啡因之旅

Unity 0.3.9 调整京都茶摊的水注落桌、双盏分茶和收肘动作。复查可以从原路边存档开始，也可以在檐下摊位重走。[操作和动作位置](Documentation/KyotoContact39.md)

Unity 0.3.8 修订京都卖茶人用竹茶则投叶、提水注和握横柄分茶的手部表演。[试玩与三视角对照](Documentation/KyotoWrist38.md)

Unity 0.3.7 重做了七站人物的口型、目光和空手动作。茶商介绍两杯茶的三个机位可以与 0.3.6 同步观看。[游戏与原速实录](Documentation/Delivery.md) · [人物表演说明](Documentation/Performance37.md)

Unity 0.3.6 更新了京都低凳段落中诗客的手指、脚夫的握杆姿势和还碗时的袖口。[游戏与三视角原速对照](Documentation/Delivery.md) · [京都动作复测](Documentation/Kyoto36.md)

**Assignment 2 · Question 32 · Chemistry × Humanistic Dimension**

Unity 3D 重制位于本分支的 [UnityRemake](UnityRemake)。[Windows 版本与实机演示](Documentation/Delivery.md) · [启动和操作](Documentation/UnityRemake.md) · [设计稿与京都样板](Documentation/GameDesign.md) · [验收记录](QUALITY_REPORT.md)。

As tea and coffee preparation, including hot-water extraction, spread and was adapted across civilizations, caffeine’s stimulating effects and shared drinking helped shape East Asian tea rituals and aesthetics, public reading and discussion in European coffeehouses, and contemporary urban coffee consumption and social habits.

随着茶与咖啡的制备和萃取技艺在不同文明间传播并被改造，咖啡因的提神作用与共饮实践，帮助塑造了东亚茶文化中的待客礼仪与审美实践、欧洲咖啡馆的公共阅读与思想交流，以及当代城市的咖啡消费与社交习惯。

## Windows 0.3.3 · 开始试玩

解压 `Caffeine-Journey-0.3.3-Windows-x64.zip`，打开其中的 `Caffeine Journey/Caffeine Journey.exe`。在开发工作树中可直接从 `Delivery/0.3.3/Windows/Caffeine Journey` 启动。按住鼠标右键拖动观察，松开后用左键操作。在封面按 3 可直接进入京都重访。[本版人物动作与验收](Documentation/MotionReview.md)

## Original HTML release / 历史 HTML 版本

Signed into the private repository, download **Caffeine-Journey-Humanistic-Studio-v3.html** from the release assets. Open the saved file in desktop Chrome or Edge with Ctrl+O (⌘O on macOS). The game, models and illustrations work offline. The optional historical source links open online. The Milan barista waits beside the machine. Select the brew group to bring her to the front, then load the basket, lock the handle and pull the shot. The release includes the offline game, an uninterrupted Milan recording, the six-chapter audit and the 30-second English Kyoto film. [Download Studio v3.3](https://github.com/Denis-Liang/caffeine-journey/releases/tag/humanistic-studio-v3.3) · [Milan gameplay and checks](release/Milan-front/README.md)

登录有权限的 GitHub 账号，在以上发行页的 Assets 下载单独的 HTML，再用桌面浏览器打开本地文件。开场可选个人、课堂或京都重访。三个位置各自自动存档；续玩请沿用同一浏览器、用户配置和文件路径。右上角可随时切换语言。采茶后提篮过桥，在炉边卸篮，用鼠标、触摸或方向键实际翻锅两次。端着茶罐走到交接长凳，再到茶馆；文人茶会要亲自端杯走到书案。[操作与全线人物验收](release/StudioV3.2/Compare.md)

## Route and controls / 路线与操作

| Where / 场景 | What you do / 玩家操作 |
| --- | --- |
| Molecule → Jiangnan → Huishan → Kyoto / 分子、江南、惠山、京都 | Inspect a carbonyl O or ring N. Pick and pan-fire a shoot, brew and compare short/long contact with water, compose a sketch, divide sencha and seat two guests. 观察羰基氧或环氮，采、炒、泡，用相同条件比较两段浸泡时间。决定让谁入画、让谁先坐下接茶，再读诗笺或赏器。 |
| Ottoman world → London / 奥斯曼世界至伦敦 | Grind, brew and pour. Read alone or share an issue at Button’s in 1713. Post your reply into the lion’s mouth and keep its receipt. 磨粉、煮制、倒杯，在巴顿咖啡馆独读或共读。让自己的回应进入狮头投稿箱，保留待选存根。 |
| Milan → Seattle / 米兰至西雅图 | Dose and lock the portafilter. Start and stop a shot. Split it and dilute one sample. Read an early menu, then serve a friend, a solo reader or a commuter with the matching vessel. 装粉、锁紧手柄、放杯、启动和停止萃取。均分后给一杯加水，对读早期菜单，给会友、独读、通勤的客人配杯交接。 |
| Comparison bench → cabinet / 分子台与展柜 | Compare the same molecule and try the adenosine-receptor diagram. Put one of your three cases first and write a caption beside its historical sources. 对照两杯饮品里的相同分子，试验腺苷受体示意。旋转、重排三个案例展区，为自己的选择题记。 |

Click or tap the object, or use its text action. During a handoff, pick up the item before selecting its destination. Use WASD or the arrows to walk, drag to look, or tap the floor. Tab and Enter operate the text controls. Open a case record for its sources and the distinction between evidence and reconstruction. Choose **Return to story** to resume.

可以点实物或同名文字操作。交接时先拿起物件，再点去处。行走时用方向键／WASD、拖动环顾或点地面。档案中可核对史料与游戏重构，点「回到故事」继续。京都重访完成投叶、候汤后会留下可重复使用的已备茶检查点。

## Build / 构建

Run `python3 scripts/build.py` at the repository root. Open `classroom/Caffeine-Journey-Humanistic-Studio-v3.html`. The development entry is `game/index.html`; building only reads bundled files. Studio v3.2 reads and continues the three Humanistic v2 save slots. Browser storage for a local file depends on its path and browser profile. The slot names are `humanistic-v2-personal`, `humanistic-v2-classroom` and `humanistic-v2-kyoto`.

京都分茶、伦敦倾壶与米兰锁柄可用同机位实拍逐项核对。人物和器物保留可编辑 Blender 源。材料、模型和实测详见[实时材质](docs/studio-v3/Materials.md)、[操作指引](release/StudioV3/Guide.md)、[史料核验](docs/V2-Source-Notes.md)及[制作记录](IMPLEMENTATION_STATUS.md)。

### Reproduce the checks / 重做验收

Python 3, Playwright with Chromium and Pillow run the UI tests. Blender 4.3.2 is needed only for re-exporting edited models. Node runs mesh and contact comparisons. The game itself opens without installing these tools.

```sh
node scripts/check_v2_buffers.cjs
node scripts/check_v2_indexed.cjs
node scripts/check_cast_v2.cjs
node scripts/check_v2_london_contacts.cjs
node scripts/check_v2_city.cjs
python3 scripts/check_v2_journey.py --help
```

本次的[逐章复查记录](release/Full-audit/README.md)可直接在仓库浏览，包含场内实际操作、人物正侧面、动作接触、移动、触屏和读档的结果。
