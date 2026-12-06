"use strict";

/* Dialogue and stage directions for the two modern stops. The receipt and all
   conversations are reconstructions. The evidence shelf carries the sources. */
const CareScenes = (() => {
  const scenes = {};
  function beat(id, room, shot, speaker, line, prop, actions, widget) {
    scenes[id] = { room, shot, speaker, line, prop, actions };
    if (widget) scenes[id].widget = widget;
  }
  function action(id, label, to, options = {}) {
    return { id, label, to, ...options };
  }
  function give(key, label) {
    return { type: "handoff", key, label };
  }
  const counter = () => action("counter", "Back to the café counter|回到咖啡柜台", "coffeeFork");
  const nextToLight = () =>
    action("light", "Carry my coffee object to the light table|带上咖啡物件，走到灯台", "chemArrival", {
      when: (m) => Boolean(m.officeDone || m.originDone || m.coffee),
    });
  const returnToWindow = () => action("window", "Lay the files out again|把材料重新摊开", "pharmacyWindow");

  beat(
    "cafeArrival",
    "cafe",
    "coffeeCherry",
    "At the rim of the cup|杯口",
    "Steam rolls over the rim. Up close there is the familiar caffeine structure. Beyond it I see the pale seed inside a red coffee cherry.|蒸汽绕过杯沿。凑近看，是眼熟的咖啡因结构。镜头退远，一颗红色咖啡果露出浅色种子。",
    "Tea leaf · coffee seed · two plants that make caffeine|茶叶 · 咖啡种子 · 两种植物都能产生咖啡因",
    [action("door", "Follow the sound of the café door|循着店门铃声走进去", "cafeDoor")],
  );

  beat(
    "cafeDoor",
    "cafe",
    "wide",
    "Commuter|赶车的客人",
    "“Coming through! If I miss this bus, the next one’s in twenty minutes.” A cup lid skitters across my tray as I turn sideways.|“借过！错过这班车，要再等二十分钟。”我侧身让路，一只杯盖在托盘上转了几圈。",
    "Doorbell · a burst of steam · a chair in the passage|门铃 · 一阵蒸汽声 · 过道里摆着一把椅子",
    [
      action("holdDoor", "Hold the door while the commuter passes|替赶车的人扶住门", "cafeSeating", {
        set: { commuterPassed: true },
      }),
      action("pullIntoAisle", "Pull the chair toward the door|把椅子朝门口挪一挪", "cafeBlocked", {
        set: { cafeSeat: "aisle" },
      }),
      action("readBoard", "Read the chalkboard by the door|看一眼门口的小黑板", "coffeeTimeline"),
    ],
  );

  beat(
    "coffeeTimeline",
    "cafe",
    "wide",
    "The chalkboard|店里的小黑板",
    "People drank coffee in Yemen by the fifteenth century. In sixteenth-century Ottoman cities, coffeehouses became places to meet. European cities took up the custom at different times.|十五世纪，也门已有饮用咖啡的传统。十六世纪，奥斯曼城市的咖啡馆成了人们聚会的地方。欧洲各城则在不同年代兴起了喝咖啡的风气。",
    "A short history beside the morning menu|早餐菜单旁的咖啡简史",
    [action("stepBack", "Step back from the doorway|从门口退开一步", "cafeSeating")],
  );

  beat(
    "cafeBlocked",
    "cafe",
    "wide",
    "Shift manager|值班经理",
    "“Hold it there. Look at the wheel.” A stroller has stopped against the chair leg. The regular by the window draws her knees in to make room.|“先停一下，你看看车轮。”婴儿车的轮子抵住了椅腿。窗边的熟客收了收膝盖，想让出一点地方。",
    "A chair across the passage · one wheel caught|椅子横在过道 · 车轮被挡住了",
    [
      action("drawBack", "Draw the chair back to the table|把椅子拉回桌边", "cafeSeating", {
        set: { cafeSeat: "clear", commuterPassed: true },
      }),
    ],
  );

  beat(
    "cafeSeating",
    "cafe",
    "wide",
    "Barista|店员",
    (m) =>
      m.invited
        ? "“You spotted that spare chair. Could you keep a seat for my regular and still leave room for the rush?” The bag on it reminds me of the tea stall.|“你也看见那把椅子了？帮我给熟客留个座，过道也得能走人。”椅子上搁着包，我想起了京都的茶摊。"
        : "“I’d like to keep a seat for my regular.” The manager points to the passage. “And I need enough room to get a tray through.”|“我想给常客留个座。”经理指了指过道：“我得能端着托盘从这儿走过去。”",
    "A bag on the chair · room at the wall and around the shared table|椅子上有只包 · 墙边和共桌旁都有空位",
    [
      action("wall", "Turn the empty chair toward the wall table|把空椅子转向靠墙的小桌", "cafeReady", {
        set: { cafeSeat: "wall" },
      }),
      action("share", "Tuck the chair into the shared table|把椅子沿共桌往里收", "cafeReady", {
        set: { cafeSeat: "shared" },
      }),
      action("history", "Read the chalkboard|读小黑板上的咖啡简史", "coffeeTimeline"),
    ],
    give("cafeChair", "Spare chair|空椅子"),
  );

  beat(
    "cafeReady",
    "cafe",
    "office",
    "Regular|熟客",
    (m) =>
      m.cafeSeat === "wall"
        ? "“I can set my bag down here. Thanks.” I sit for a moment. The paint on one chair leg is worn down to bare wood.|“包可以搁墙边了，谢谢。”我坐了片刻，才看清一条椅腿的漆都磨掉了，露出木头。"
        : "“Sit here with me.” I turn my cup away from the passing tray. Under the table the paint is worn right off the chair legs.|“来，坐这边。”我把杯子往里挪，托盘正好从背后经过。桌下的椅腿已经磨得露出了木头。",
    (m) =>
      m.cafeSeat === "wall"
        ? "One seat by the wall · passage open|墙边留着一个座 · 过道已让开"
        : "One extra place at the shared table · passage open|共桌多出一个座 · 过道已让开",
    [
      action("takeCoffee", "Take the cup the barista sets down|接过店员放下的咖啡", "coffeeFork"),
      action("chairNote", "Look under the chair|看看椅子底下", "cafeChairNote"),
    ],
  );

  beat(
    "cafeChairNote",
    "cafe",
    "office",
    "On the underside of the chair|椅子底下的说明",
    "In 1983 Howard Schultz watched people drink espresso standing at bars in Milan. In Seattle, customers at Il Giornale wanted to linger, so the shop added chairs. It bought Starbucks assets in 1987.|1983 年，霍华德·舒尔茨在米兰看人们站在吧台边喝浓缩咖啡。到了西雅图，Il Giornale 的顾客想多坐一会儿，店里便添了椅子。1987 年，它收购了星巴克的资产。",
    "An archive account and an independent study · today’s shop is fictional|企业档案与独立研究 · 眼前的门店为虚构场景",
    [counter()],
  );

  beat(
    "coffeeFork",
    "cafe",
    "wide",
    "Barista|店员",
    (m) =>
      m.originDone
        ? "“There’s the bag you printed. And that cup on the counter? Your colleague is just leaving.”|“你印好的豆袋已经上架了。柜台上这杯是你的，同事正要走呢。”"
        : m.officeDone
          ? "“Back already? Here’s the bag we opened this morning. What name can you read from there?”|“回来啦？这是早上刚拆的那袋豆子。你站在那儿，念得出袋上的名字吗？”"
          : "“Here’s yours.” A colleague picks up his paper cup. Beside mine, the bag faces the aisle with the roaster’s name showing.|“这是你的。”同事拿起了他的纸杯。我的杯子旁边摆着豆袋，朝过道的那一面只印着烘焙商的名字。",
    "Paper cup · coffee bag on the shelf|柜台上的纸杯 · 架上的豆袋",
    [
      action("office", "Carry the cup to the office|端着杯子去办公室", "officeArrival"),
      action("origin", "Pick up the bag from the shelf|拿起货架上的豆袋", "originArrival"),
      action("chairHistory", "Look under the café chair|看一看咖啡店的椅子底下", "cafeChairNote"),
      nextToLight(),
    ],
  );

  beat(
    "officeArrival",
    "office",
    "wide",
    "New colleague|新同事",
    "“I’ll take mine back to my desk.” He brushes his thumb over the seam of his cup sleeve. His chair is buried under a work bag; he has already taken two steps toward the hall.|“我拿回工位喝就行。”他用拇指摩挲着杯套的接缝。椅子上堆着一个工作包，他已经朝走廊走出了两步。",
    "A bag on the spare chair · two cups heading out|空椅上搁着工作包 · 两杯咖啡正要被带走",
    [
      action("walk", "Catch up with him in the hall|端起杯子追上他", "officeSleeves", {
        set: { officeChoice: "walk" },
      }),
      action("chair", "Lift the bag off the chair|把包从椅子上拿开", "officeChair", { set: { officeChoice: "chair" } }),
      counter(),
    ],
  );

  beat(
    "officeSleeves",
    "office",
    "office",
    "New colleague|新同事",
    "“Here, look.” He holds the door with his heel. Beside the printer sits a stack of cup sleeves. “Mara leaves those there for the night shift. They come in after the café shuts.”|“你看这里。”他用脚后跟抵着门。打印机旁边放着一摞杯套。“玛拉给夜班同事留的。他们上班时，咖啡店已经关门啦。”",
    "Two people walking side by side · a stack of sleeves|两个人并肩经过工位 · 一摞留给夜班的杯套",
    [
      action("sleeve", "Set a spare sleeve on the stack|把手里的备用杯套放在那一摞上", "officeDone", {
        set: { officeDone: true, coffee: "office" },
        add: "nightSleeve",
      }),
    ],
  );

  beat(
    "officeChair",
    "office",
    "office",
    "New colleague|新同事",
    "“Oh. There’s room for two?” He turns back, eases the sleeve off his cup and smooths its crease with his palm. Another colleague pauses at the door.|“咦，这里能坐两个人？”他转过身，把杯套取下来，用掌心抹平折痕。另一位同事在门口停住了脚步。",
    "Bag on a hook · two cups on the table|工作包挂起来了 · 桌上放着两只杯子",
    [action("turnChair", "Turn your chair toward the doorway too|把自己的椅子也朝门口转一转", "officeLunch")],
  );

  beat(
    "officeLunch",
    "office",
    "office",
    "New colleague|新同事",
    "Before I can speak, he pulls the third chair out himself. “We’re about to get lunch. Want to come with us?” The person in the doorway sets her mug down.|我还没来得及开口，他已经自己拉出了第三把椅子。“我们正要去吃午饭，你也一起来吗？”门口的人把杯子放了下来。",
    "Three chairs facing one another|三把椅子彼此相向",
    [
      action("keepCup", "Fold the empty cup and keep it|把空纸杯轻轻捏扁，收起来", "officeDone", {
        set: { officeDone: true, coffee: "office" },
        add: "lunchChair",
      }),
    ],
  );

  beat(
    "officeDone",
    "office",
    "office",
    "My coffee break|我的咖啡时间",
    (m) =>
      m.officeChoice === "walk"
        ? "Our cups reach the desk together. At the next shift change there will be one more sleeve waiting beside the printer.|我们一同走到了工位。等下一班同事来了，打印机旁边会多出一只杯套。"
        : "The new colleague leaves his chair turned toward the door. This time the invitation came from him.|新同事离开时，椅子还朝着门。这一次，开口邀请别人的是他。",
    "Coffee object · creased paper cup|咖啡物件 · 有折痕的纸杯",
    [nextToLight(), counter()],
  );

  const aligned = (m) => Number.isFinite(Number(m.alignment)) && Number(m.alignment) % 360 === 0;
  beat(
    "chemArrival",
    "chemistry",
    "chem",
    "At the light table|透明灯台",
    (m) => m.touchedAtom === "N"
      ? "I remember the four nitrogens in the leaf model. I turn the coffee structure until the ring nitrogens line up, then check every bond against the tea sample.|我记得芽尖模型里的四个环氮。我转动咖啡样的结构，先让四个氮和茶样对应，再看每一根键能不能重合。"
      : m.touchedAtom === "O"
        ? "I remember the two C=O groups in the leaf model. I turn the coffee structure until both carbonyls line up, then check every bond against the tea sample.|我记得芽尖模型里的两个羰基。我转动咖啡样的结构，先让两处 C=O 和茶样对应，再看每一根键能不能重合。"
        : "One sheet says theine, the other caffeine. Their formulas look alike. I turn the coffee drawing until the two oxygen atoms, then each bond, meet their shadows.|一张写着茶素 theine，一张写着咖啡因 caffeine。分子式看起来一样。我转动咖啡样的结构，先对准两个氧原子，再看每一根键能不能重合。",
    "C₈H₁₀N₄O₂ · modern structural drawings|C₈H₁₀N₄O₂ · 当代结构式对照",
    [
      action("compare", "Compare the atoms and bonds|对照原子和化学键", (m) =>
        aligned(m) ? "chemIdentical" : "chemOffset",
      ),
    ],
    { type: "rotate", key: "alignment", step: 45, initial: 90 },
  );

  beat(
    "chemOffset",
    "chemistry",
    "chem",
    "At the light table|透明灯台",
    "There are still two shadows at the oxygen atoms. Sharing a formula leaves that question open. I can turn the upper sheet again.|氧原子旁还有两道影子。只看相同的分子式，问题还没解决。我可以再转一转上面那张。",
    "The lower sheet stays still|下面那张保持不动",
    [action("rotateAgain", "Take the upper sheet by its edge|捏住上面那张的边缘再转", "chemArrival")],
  );

  beat(
    "chemIdentical",
    "chemistry",
    "chem",
    "On the light table|灯台上",
    "Every atom and bond coincides. An 1883 chemistry textbook dates the recognition of theine and caffeine as the same substance to 1838. These drawings are our way of comparing them today.|每一个原子和每一根键都重合了。一本 1883 年的化学教材记载，1838 年人们已认出茶素就是咖啡因。灯台上的结构式是我们今天使用的比较工具。",
    "Theine from tea · caffeine from coffee · one molecule|茶里的茶素 · 咖啡里的咖啡因 · 同一种分子",
    [action("vial", "Draw the lamp back from the label|把灯往后移，看看瓶签", "chemVial", { add: "matchedStructure" })],
  );

  beat(
    "chemVial",
    "family",
    "vial",
    "Hospital pharmacy|医院药房",
    "The edge of a sealed vial comes into view. It reads caffeine citrate. The formula on the light table described the caffeine molecule. The ward uses this citrate formulation.|一个密封药瓶慢慢露出轮廓。瓶签写着“枸橼酸咖啡因”。灯台上的分子式对应咖啡因分子，病房使用的是这里标出的枸橼酸咖啡因制剂。",
    "Caffeine citrate · sealed hospital formulation|枸橼酸咖啡因 · 医院密封制剂",
    [action("bedside", "Follow the quiet sound of a chair|循着轻轻挪椅子的声音走过去", "familyArrival")],
  );

  beat(
    "familyArrival",
    "family",
    "wide",
    "Parent|家长",
    "“I know that word from my coffee cup. What is it doing here?” She unfolds a slip of paper and rests her hand on the chair beside her. A nurse approaches and waits.|“这个词我在咖啡杯上见过。为什么会在这里？”她打开一张折过的纸，手搭在身边的椅背上。护士走近，在旁边等她说完。",
    "Chair feet on the floor · a folded question · one soft monitor tone|椅脚轻轻碰地 · 折过的问题单 · 一声很轻的仪器提示",
    [
      action("sit", "Pull the chair to her side and listen|把椅子拉到她身边，先听她说", "familyListen", {
        set: { familyApproach: "sit" },
      }),
      action("turnVial", "Turn the sealed vial so she can see the label|把密封药瓶的标签转向她", "familyLabel", {
        set: { familyApproach: "label" },
      }),
    ],
  );

  beat(
    "familyListen",
    "family",
    "family",
    "Parent|家长",
    "“What I wrote was, ‘Why does my baby pause between breaths?’ Would you ask the nurse to stay? I’d like to hear the answer before I read anything.” She keeps her place with one finger.|“我写的是：宝宝呼吸时为什么会停一会儿？你能请护士留下吗？我想先听她说，再看材料。”她用一根手指压住纸上的那一行。",
    "Two chairs on the same side · her question in her own hand|两把椅子并在同一侧 · 她亲笔写下的问题",
    [
      action("nurse", "Make room for the nurse to answer|给护士让出解释的位置", "familyNurse", {
        set: { parentPreference: "listen" },
      }),
      action("write", "Copy her question exactly as she asked it|按她自己的话记下问题", "familyQuestion", {
        set: { parentPreference: "listen", questionCopied: true },
      }),
    ],
  );

  beat(
    "familyLabel",
    "family",
    "family",
    "Parent|家长",
    "She turns the label to the light. “Caffeine citrate. Could the pharmacist read that with me? I’d like to know what it means before I keep the leaflet.” The pharmacist pulls a chair into her line of sight.|她把瓶签转到亮处。“枸橼酸咖啡因。能请药师陪我读吗？我想先弄清楚，再决定要不要留下这张材料。”药师把椅子挪到她看得见的地方。",
    "The bottle stays sealed · the parent holds the leaflet by one corner|药瓶保持密封 · 家长捏着说明页的一角",
    [
      action("together", "Lay the recommendation where both can read it|把指南放在两人都能读到的地方", "familyCards", {
        set: { parentPreference: "read" },
      }),
      action("giveTime", "Give her a moment with the bottle label|留一点时间，让她自己读瓶签", "familyPause", {
        set: { parentPreference: "later" },
      }),
    ],
  );

  beat(
    "familyQuestion",
    "family",
    "family",
    "Parent|家长",
    "“Yes, that’s my question. Leave a line underneath for what she says.” The nurse sits down when the parent looks up.|“对，我想问的就是这个。下面空一行，写她的回答。”家长抬起头，护士这才坐下来。",
    "Her question · room for an answer|她自己的问题 · 下面留着一行空白",
    [action("askNurse", "Give the nurse the question|把问题递给护士", "familyNurse")],
  );

  beat(
    "familyPause",
    "family",
    "family",
    "Parent|家长",
    "She reads the last word again and sets the leaflet down. “Can we talk first? You can leave that page here for later.” The pharmacist nods and turns the paper face down.|她又读了一遍最后几个字，把说明页放下。“我们能先说一说吗？材料留在这里，我晚些看。”药师点点头，把那张纸反扣在桌上。",
    "The leaflet lies face down|说明页反扣在桌上",
    [action("listenFirst", "Stay while the nurse explains|留下来，听护士解释", "familyNurse")],
  );

  beat(
    "familyNurse",
    "family",
    "family",
    "Nurse|护士",
    "“Babies born too soon sometimes have pauses in breathing. That’s what the team is treating with caffeine citrate. We can go through the evidence together when you want.” She waits for the parent to finish writing.|“早产宝宝呼吸时有时会出现暂停。医护团队用枸橼酸咖啡因治疗的就是这种情况。如果您想看，我们可以一起读依据。”护士等家长把这句话写完。",
    "The nurse answers the family’s question|护士回答了家长的问题",
    [action("evidence", "Ask the pharmacist about the evidence|请药师说明这条建议的依据", "familyCards")],
  );

  beat(
    "familyCards",
    "family",
    "family",
    "Pharmacist|药师",
    "“Here’s an ordinary coffee cup, a sealed medicine label and WHO recommendation B.4. The guideline recommends caffeine to treat pauses in breathing in preterm infants.” She leaves the dose and the care plan to the clinical team.|“这是普通咖啡杯，这是密封制剂的标签，这一页是世卫组织 B.4 建议。建议所说的是用咖啡因治疗早产儿呼吸暂停。”剂量和照护计划由临床团队负责。",
    "Left: drink · Centre: sealed vial · Right: CAP study and WHO guideline|左：日常饮品 · 中：密封药瓶 · 右：CAP 试验与 WHO 指南",
    [
      action("population", "Ask who was in the trial|问问试验研究的是哪些人", "familyTrial"),
      action(
        "scope",
        "Note the use for breathing pauses in premature infants|写下用途：治疗早产儿呼吸暂停",
        "familyNext",
        { add: "whoB4", set: { clinicalDone: true } },
      ),
      action(
        "everyone",
        "Suggest the trial supports coffee for everyone|推想：试验说明人人喝咖啡都有益",
        "familyOverreach",
      ),
    ],
  );

  beat(
    "familyTrial",
    "family",
    "family",
    "Pharmacist|药师",
    "“The CAP trial enrolled 2,006 infants with very low birth weights. The teams compared caffeine treatment with placebo. Look at who actually took part.” She rests her finger beside the study population.|“CAP 试验纳入了 2,006 名极低出生体重儿，比较了咖啡因治疗和安慰剂。我们看一眼真正参加试验的是谁。”她用手指压住受试人群那一栏。",
    "CAP trial · infants weighing 500–1,250 g at birth · 2006|CAP 试验 · 出生体重 500–1,250 克的婴儿 · 2006 年",
    [
      action("precise", "Write down the population and the indication|把受试人群和适应证一起写下", "familyNext", {
        add: "capPopulation",
        set: { clinicalDone: true },
      }),
    ],
  );

  beat(
    "familyOverreach",
    "family",
    "family",
    "Pharmacist|药师",
    "“Could you point to the everyday coffee drinkers in this trial?” She slides the paper closer. “The participants were very-low-birth-weight infants. Which question could we answer for this family?”|“你能指给我看，这项试验里的日常咖啡饮用者在哪儿吗？”她把论文往这边推了推。“受试者是极低出生体重儿。哪一个问题才是我们能回答这家人的？”",
    "An everyday drink · a trial in very-low-birth-weight infants|日常饮品 · 极低出生体重儿临床试验",
    [
      action(
        "reviseClinical",
        "Revise my note to the specific neonatal use|把手记改为这项具体的新生儿临床用途",
        "familyNext",
        { add: "capPopulation", set: { clinicalDone: true, clinicalRevised: true } },
      ),
    ],
  );

  beat(
    "familyNext",
    "family",
    "family",
    "Parent|家长",
    "“So the ward knows what helps. Can it get the medicine when it needs it?” She draws a second line beneath her first question. The pharmacist invites us to the receiving window.|“病房知道什么能帮上忙，可需要的时候就一定拿得到吗？”她在第一个问题下面又画了一行。药师请我们一起去接收窗看看。",
    "Her second question · can the ward obtain it?|她的第二个问题 · 病房能拿到药吗？",
    [action("receiving", "Bring her question to the receiving window|带着她的问题走到接收窗", "pharmacyArrival")],
  );

  beat(
    "pharmacyArrival",
    "pharmacy",
    "wide",
    "Receiving nurse|接收护士",
    "“The trolley’s at the door. Is this our delivery? The parent has asked what happens at other hospitals, too.” Three papers lie under separate clips.|“推车到门口了，是我们这次订的货吗？家长还想知道别的医院是什么情况。”三份材料各自夹在一只夹子下面。",
    "One local delivery record · one five-country survey · one expert consensus|一张本院到货记录 · 一份五国调查 · 一份专家共识",
    [
      action("holdDoor", "Hold the receiving door for the trolley|扶住接收间的门，让推车进来", "pharmacyWindow", {
        set: { cartAtWindow: true },
      }),
    ],
  );

  beat(
    "pharmacyWindow",
    "pharmacy",
    "pharmacy",
    "Duty pharmacist|值班药师",
    (m) =>
      m.receiptToNurse && m.medCard
        ? "“She’s checked this delivery. The family has the other file. Read its limits with them before we close the folder.”|“护士已核过这批货，家长手里也有了另一份材料。把能说明到哪一步读清楚，再合上文件夹。”"
        : m.receiptToNurse
          ? "“Our nurse has the receipt. Which file will you sit down and read with the family?”|“本院这张单已经交给护士了。你想坐下来，和家长一起读哪份材料？”"
          : m.medCard
            ? "“The family has a wider view now. Our nurse still needs to identify the sealed delivery in front of her.”|“家长已经看到其他医院的情况了。护士还得核对眼前这批密封药品。”"
            : "“Choose a paper and take it to the person whose question it can answer. I’ll hold the folder open.”|“选一张材料，看看它能回答谁的问题，就把它递给那个人。我来托住文件夹。”",
    (m) =>
      m.receiptToNurse
        ? "Receiving book open at an initialled entry|接收簿翻在护士已签认的那一行"
        : "An unsigned line in the ward’s receiving book|本院接收簿上留着一行待签",
    [
      action("receipt", "Lift the ward’s delivery record|拿起本院到货记录", "pharmReceipt"),
      action("survey", "Lift the five-country survey|拿起五国供应调查", "pharmSurvey"),
      action(
        "consensus",
        "Lift the Ethiopian implementation consensus|拿起关于埃塞俄比亚本地实施的专家共识",
        "pharmConsensus",
      ),
      action("limits", "Sit down beside the family’s file|坐到家长身边，一起读材料", "pharmLimits", {
        when: (m) => Boolean(m.receiptToNurse && m.medCard),
      }),
    ],
  );

  beat(
    "pharmReceipt",
    "pharmacy",
    "pharmacy",
    "Receiving record|接收记录",
    "Unit: neonatal pharmacy. Item: sealed caffeine citrate. The line for today’s delivery is here. A nurse must compare it with the package and sign.|科室：新生儿药房。品名：密封的枸橼酸咖啡因制剂。这里有今天的到货条目，护士还要对照包装签收。",
    "Teaching reconstruction · this hospital’s delivery today|教学重构 · 本院今天的到货记录",
    [
      action("nurse", "Place the local record in the nurse’s hands|把本院记录交到护士手里", "pharmSigned", {
        set: { receiptToNurse: true },
        add: "localReceipt",
      }),
      action("family", "Offer it as a picture of other hospitals|拿给家长，试着说明其他医院的情况", "pharmOneWard"),
      returnToWindow(),
    ],
    give("localRecord", "This ward’s delivery record|本院到货记录"),
  );

  beat(
    "pharmOneWard",
    "pharmacy",
    "pharmacy",
    "Parent|家长",
    "“I can see it arrived here. Where would I look on this slip to find the other wards?” The bottom of the page carries just one hospital’s address.|“我看明白这里到了货。可别的病房，我该看这张单的哪儿？”单子最下方只印着一家医院的地址。",
    "One address on the receipt|到货单上只有一个地址",
    [
      action(
        "redirect",
        "Turn the local record toward the receiving nurse|把本院记录转向负责签收的护士",
        "pharmSigned",
        { set: { receiptToNurse: true }, add: "localReceipt" },
      ),
      returnToWindow(),
    ],
  );

  beat(
    "pharmSigned",
    "pharmacy",
    "pharmacy",
    "Receiving nurse|接收护士",
    "She compares the line with the sealed box. “That is our consignment.” She initials the book and rolls the trolley inside. The receipt stays on her desk.|她一项项对照单据和密封包装。“是我们订的这一批。”她在接收簿上签上名字，把推车推进去。到货记录留在了她的桌上。",
    "This delivery verified by the receiving nurse|这批到货已由接收护士核验",
    [returnToWindow()],
  );

  beat(
    "pharmSurvey",
    "pharmacy",
    "pharmacy",
    "Five-country survey|五国供应调查",
    "From July to December 2022, researchers surveyed 45 selected facilities in Ethiopia, Kenya, Nigeria, South Africa and India. Prices, availability and policies differed across the study settings.|2022 年 7 至 12 月，研究者调查了埃塞俄比亚、肯尼亚、尼日利亚、南非和印度选取的 45 家机构。样本所见的价格、供应和政策各有不同。",
    "45 selected facilities · five countries · July–December 2022|五国选取的 45 家机构 · 2022 年 7—12 月",
    [
      action("family", "Give the family the survey and its dates|把调查连同资料日期一起递给家长", "pharmFamilyFile", {
        set: { medCard: "survey" },
        add: "surveyScope",
      }),
      action(
        "nurse",
        "Give the survey to the nurse for today’s delivery|把调查递给护士，核对今天的到货",
        "pharmNoReceipt",
      ),
      returnToWindow(),
    ],
    give("surveyFile", "Survey with sampling dates|标有调查期的供应调查"),
  );

  beat(
    "pharmConsensus",
    "pharmacy",
    "pharmacy",
    "Implementation file|本地实施材料",
    "An international group of experts, including Ethiopian clinicians, considered how hospitals in Ethiopia could introduce and use caffeine. Their consensus offers guidance for local teams.|埃塞俄比亚临床人员参与了这个国际专家组。他们一起讨论，埃塞俄比亚的医院怎样引入和使用咖啡因。共识为当地团队提供了实施建议。",
    "Expert consensus · Ethiopian hospitals · online 2025 / issue 2026|专家共识 · 埃塞俄比亚医院 · 2025 年在线发表，2026 年刊出",
    [
      action(
        "family",
        "Share the local planning recommendations with the family|把关于本地实施的建议拿给家长",
        "pharmFamilyFile",
        { set: { medCard: "consensus" }, add: "localConsensus" },
      ),
      action("nurse", "Offer the consensus for today’s stock check|拿共识给护士核对今天的到货", "pharmNoReceipt"),
      returnToWindow(),
    ],
    give("localPlan", "Expert consensus for local implementation|针对本地实施的专家共识"),
  );

  beat(
    "pharmNoReceipt",
    "pharmacy",
    "pharmacy",
    "Receiving nurse|接收护士",
    "“I’ll keep that open for the family. For this delivery, where’s the slip with our unit and the item on it?” She puts her pen down and waits beside the trolley.|“这份材料先翻开放着，留给家长。要核对眼前这批货，写着我们科室和品名的那张单在哪儿？”她放下笔，在推车旁等着。",
    "The nurse’s pen rests on the receiving book|护士把笔搁在接收簿上",
    [action("find", "Pick up this ward’s record|拿起本院的到货记录", "pharmReceipt"), returnToWindow()],
  );

  beat(
    "pharmFamilyFile",
    "pharmacy",
    "pharmacy",
    "Parent|家长",
    (m) =>
      m.medCard === "survey"
        ? "“So they asked those hospitals during those six months. I’d like to keep the dates with the figures.” She draws a small box around the study period.|“原来是在这半年里，问了这些医院。我想把日期和数字记在一起。”她在调查时期外画了一个小框。"
        : "“People here helped work out how to use it. Does the file say how long the supply lasted?” She runs a finger down the recommendations.|“当地也有人一起商量怎么落实。材料里有没有说，后来能连续供上多久？”她的手指沿着建议一条条往下读。",
    (m) =>
      m.medCard === "survey"
        ? "The family holds the dated survey|家长拿着标明日期的调查"
        : "The family holds the implementation file|家长拿着本地实施共识",
    [
      returnToWindow(),
      action("readLimits", "Read the scope with her|和她一起读资料的适用范围", "pharmLimits", {
        when: (m) => Boolean(m.receiptToNurse),
      }),
    ],
  );

  beat(
    "pharmLimits",
    "pharmacy",
    "pharmacy",
    "Parent|家长",
    "“If I take this page away, what can I safely tell somebody tomorrow?” She slides her pencil across the margin, giving me room to write.|“如果我把这页带回去，明天跟别人讲的时候，哪些是我有把握说的？”她把铅笔往旁边挪，给我留出写字的位置。",
    (m) =>
      m.medCard === "survey"
        ? "Survey margin · period and sites|调查页边 · 调查期和样本机构"
        : "Consensus margin · local recommendations|共识页边 · 本地实施建议",
    [
      action(
        "scoped",
        (m) =>
          m.medCard === "survey"
            ? "Keep the 2022 dates and the 45 sampled facilities|写明 2022 年的调查期和 45 家样本机构"
            : "Record the local plan and the need for follow-up|写下本地实施建议，并注明还需随访",
        "wardGoodbye",
        { set: { medicalDone: true }, add: "formulationLabel" },
      ),
      action(
        "national",
        "Write that every Ethiopian ward now has lasting access|写成：全国病房现在都能长期获得药物",
        "pharmOverreach",
      ),
      returnToWindow(),
    ],
  );

  beat(
    "pharmOverreach",
    "pharmacy",
    "pharmacy",
    "Pharmacist|药师",
    (m) =>
      m.medCard === "survey"
        ? "“Look at the dates and the sites. Forty-five selected facilities in five countries, over six months. Where on that page could we see every Ethiopian ward over time?”|“看一下日期和机构。五个国家，选取的 45 家机构，六个月。哪一栏能让我们看见埃塞俄比亚每一家病房多年来的情况？”"
        : "“This records what an expert group recommended. To tell us which wards had stock month after month, what records would we need to collect next?”|“这份材料记录的是专家组的建议。要知道哪些病房每个月都有药，接下来还得收集什么记录呢？”",
    "Open question · sustained national access|待查的问题 · 全国能否长期获得",
    [
      action(
        "followUp",
        "Replace that sentence with “sustained access needs follow-up”|把那句话改成“能否长期获得仍需随访”",
        "wardGoodbye",
        { set: { scopeRevised: true, medicalDone: true }, add: "formulationLabel" },
      ),
    ],
  );

  beat(
    "wardGoodbye",
    "family",
    "family",
    "Parent|家长",
    (m) =>
      m.parentPreference === "later"
        ? "“Leave the papers here with me. Thank you for giving me that quiet minute.” She folds her questions back together. The nurse stays beside her.|“材料先留给我吧。谢谢你刚才肯陪我安静地坐一会儿。”她把问题单重新折好。护士还坐在她身边。"
        : "“My first question was what this medicine is for. My second was whether a ward can actually get it.” She folds the two lines together and looks back toward the cot.|“我先问的是这药治什么，后来问的是病房能不能真的拿得到。”她把写着两行问题的纸折起来，转过身望向小床。",
    "A copy of the vial label · a record with its limits|一张制剂瓶签的副本 · 一条写清范围的证据",
    [
      action(
        "leave",
        "Leave the chair beside her and carry the label away|把椅子留在她身边，带上瓶签离开",
        "cabinetArrival",
      ),
    ],
  );

  return scenes;
})();
