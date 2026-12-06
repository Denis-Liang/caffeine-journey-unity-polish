"use strict";

// Scene IDs and marks are language independent. These shared beats also serve
// chapter entrances and revisits; choosing another seat changes the table.
const TeaScenes = (() => {
  const picker = "A-He · tea picker|采茶人 · 阿禾";
  const maker = "Tea maker|制茶师傅";
  const merchant = "Tea merchant|茶商";
  const porter = "Porter|脚夫";
  const guest = "Guest by the door|门边的客人";
  const seller = "Roadside tea seller · game reconstruction|路边卖茶人 · 游戏重构";
  const poet = "Poet|诗客";
  const traveller = "Carrier|挑担人";
  const notebook = "My field notes|我的手记";

  function beat(room, shot, speaker, line, prop, actions, widget) {
    return { room, shot, speaker, line, prop, actions, ...(widget ? { widget } : {}) };
  }
  function action(id, label, to, set, add, when) {
    return { id, label, to, ...(set ? { set } : {}), ...(add ? { add } : {}), ...(when ? { when } : {}) };
  }

  const oxygen = action("touchO", "Inspect the carbonyl oxygens|观察羰基氧原子", "carbonylStudy", { touchedAtom: "O" }, "carbonylObserved");
  const nitrogen = action("touchN", "Inspect the ring nitrogens|观察环上的氮原子", "nitrogenStudy", { touchedAtom: "N" }, "ringNitrogenObserved");
  const revealBud = action("revealBud", "Pull back to the tea bud|从分子退到茶芽", "leafReveal");
  const turnMolecule = { type: "rotate", key: "moleculeAngle" };

  const scenes = {
    molecule: beat(
      "garden",
      "molecule",
      notebook,
      "I hear a wicker basket brush the leaves. Before I pull back to the tea bud, I can turn the caffeine model and inspect its oxygens or nitrogens.|我听见竹篓擦过叶子。退到茶芽之前，我可以转动咖啡因模型，先看氧原子或氮原子。",
      "Caffeine · C₈H₁₀N₄O₂|咖啡因 · C₈H₁₀N₄O₂",
      [oxygen, nitrogen],
      turnMolecule,
    ),
    carbonylStudy: beat(
      "garden", "molecule", notebook,
      "Two red oxygen atoms sit outside the rings. Each joins a carbon by a double bond. I trace the two parallel lines of each C=O with my finger.|两个红色氧原子都在环外。沿着每个氧旁边的两条平行线往里看，都连到一个碳原子。这就是羰基 C=O。",
      "Two carbonyl groups · C=O|两个羰基 · C=O",
      [revealBud, nitrogen], turnMolecule,
    ),
    nitrogenStudy: beat(
      "garden", "molecule", notebook,
      "I trace the edges of the two joined rings. Four blue nitrogen atoms lie on that path, and three of them also carry a methyl group (CH₃).|沿着两个相连的环走一圈，能在环上找到四个蓝色氮原子。其中三个氮还各连着一个伸向环外的甲基（CH₃）。",
      "Four ring nitrogens · three N–CH₃ groups|四个环氮 · 三个 N–CH₃",
      [revealBud, oxygen], turnMolecule,
    ),

    leafReveal: beat(
      "garden",
      "leaf",
      "Lu Yu · The Classic of Tea, Tang dynasty|陆羽 · 唐代《茶经》",
      "“Tea is a fine tree of the south.”|“茶者，南方之嘉木也。”",
      "A point of light inside the bud · Lu Yu, eighth century|芽尖里的一点光 · 陆羽，八世纪",
      [
        action("followBasket", "Follow the sound of wicker|循着竹篓声抬眼", "gardenArrival", { leafFace: "tip" }, "lu"),
        action("revisitMolecule", "Look inside the bud again|回看芽尖里的分子", "molecule"),
      ],
      { type: "rotate", key: "leafAngle" },
    ),

    gardenArrival: beat(
      "garden",
      "wide",
      picker,
      "Mind my basket strap. I mended it yesterday. Come here; this bush has enough for both of us.|留神篮带，昨天刚补的。过来，这棵树够咱俩采一小把。",
      "Jiangnan · late Ming · a red thread on the basket|江南，明末 · 篮带上缝着一截红线",
      [
        action("watchThumb", "Watch her thumb at the stem|看看她拇指按在哪里", "leafGesture", { sawGesture: true }),
        action("turnShoot", "Take the folded tip in hand|托起还折着的芽尖", "leafInspect", { leafFace: "tip" }),
        action("offerMature", "Offer the wide, half-open leaf|递给她较宽的半开叶", "leafCompare", {
          comparedLeaves: true,
          leafFace: "old",
        }),
      ],
    ),

    leafGesture: beat(
      "garden",
      "leaf",
      picker,
      "See where my thumb stops? Leave the little shoot underneath alone. We will come back to this bush.|看我的拇指停在哪儿了？底下的小梢给它留着，下回咱们还来。",
      "Her other hand tightens the repaired strap.|她另一只手又把补过的篮带绕紧了一圈。",
      [action("takeShoot", "Hold the pale tip by its edge|捏住浅色嫩尖的叶缘", "leafInspect", { leafFace: "tip" })],
      { type: "rotate", key: "leafAngle" },
    ),

    leafCompare: beat(
      "garden",
      "leaf",
      picker,
      "Feel that stiff rib under your finger? Now try this folded one against it. See how it gives?|指腹底下这道硬筋摸到了吗？把这枚折着的嫩尖挨上来试试，是不是一托就弯？",
      "Two blades, undersides up · broad and folded|两片叶子背面朝上 · 一宽一卷",
      [
        action("compareTip", "Turn the younger blade over|把嫩叶翻过来对照", "leafInspect", {
          leafFace: "tip",
          comparedLeaves: true,
        }),
      ],
      { type: "rotate", key: "leafAngle" },
    ),

    leafInspect: beat(
      "garden",
      "leaf",
      picker,
      (m) =>
        m.comparedLeaves
          ? "That one, yes. I’ll let go. Keep your other fingers off the growing shoot.|对，这一枚。我松手了，你另一只手别压着下面的新梢。"
          : "Turn it towards the light. Feel the folded midrib? Pinch just above the next shoot.|转过来迎着光看。摸到折起的中脉了吗？在下一枚新梢的上面掐。",
      "Pale bud · serrated edge · folded midrib|浅色芽尖 · 锯齿叶缘 · 折起的中脉",
      [
        action("pinchTip", "Pinch the stem below the pale tip|在嫩尖下方捏住细茎，轻轻折起", "shootInHand"),
        action(
          "setSideBySide",
          "Rest a broad leaf beside it|在旁边摆上一枚阔叶",
          "leafCompare",
          { comparedLeaves: true, leafFace: "old" },
          null,
          (m) => !m.comparedLeaves,
        ),
      ],
      { type: "rotate", key: "leafAngle" },
    ),

    shootInHand: beat(
      "garden", "leaf", picker,
      "That small bud stays on the bush. I’ll steady the basket. Can you lay your shoot inside? |下面的小芽留在枝上。我扶好篮子，你把手里这一梢轻轻放进去。",
      "Drag the shoot into the basket, or tap the basket to let go.|把手里的嫩梢拖到篮口，或轻点篮口松手。",
      [action("placeBud", "Lay the shoot inside the basket|张开手，把嫩梢放进篮中", "harvest", {tenderTip:true,basketThread:true})],
    ),

    harvest: beat(
      "garden",
      "leaf",
      picker,
      "There it is beside my red stitch. Take the handle. We’ll carry these young shoots across the bridge before they wilt.|看，就在我补的红线旁。接过篮柄吧，趁嫩梢还鲜，我们送过桥去。",
      "The shoot rests against the red stitch. Take the handle to carry this batch to the workshop.|嫩梢落在红线旁。接住篮柄，就能把这一篮送去作坊。",
      [
        action("carryBasket", "Take the loaded basket by its handle|提起装着嫩梢的茶篮", "basketWalk", {
          basketThread: true,
        }),
        action(
          "extraPicking",
          "Pick beside her for a little longer|留下来，再和她并排采一会儿",
          "gatherExtra",
          { extraPick: true },
          null,
          (m) => !m.extraPick,
        ),
      ],
    ),

    gatherExtra: beat(
      "garden",
      "leaf",
      picker,
      "You found the fold on your own that time. Put it with the others. The maker has already lit the fire.|这回你自己就找着叶上的折痕了。放一块儿吧，作坊里已经生火了。",
      "One basket · red mending thread|同一只篮子 · 红色补线",
      [action("crossBridge", "Lift the basket by its handle|握住篮柄，提起茶篮", "basketWalk", { basketThread: true })],
      { type: "rotate", key: "leafAngle" },
    ),

    basketWalk: beat(
      "garden", "wide", picker,
      "Take the bridge between the rails. The maker has left a low rack beside the hot pan for your basket.|从栏杆之间过桥。制茶师傅在热锅旁留了个矮架，正好搁你的茶篮。",
      "Carry the fresh leaves over the bridge to the pan-side rack.|提着鲜叶过桥，送到炒锅旁的矮架。",
      [action("deliverBasket", "Set the basket on the rack|把茶篮放到锅边矮架", "workshop", {deliveredFreshLeaves:true})],
    ),

    workshop: beat(
      "garden",
      "roast",
      maker,
      "Let me finish this pan. Yours is heating beside it. One handful at a time; I want room to turn the leaves.|等我翻完这一锅。旁边那口给你热着，一次只下一小把，要留得出翻叶的地方。",
      "The riverside workshop · pan, drying basket, empty jar|临水作坊 · 热锅、焙笼、空罐",
      [
        action(
          "chargePan",
          "Scatter one handful across the pan|抓一小把，撒进锅里",
          "roastTurn",
          { roastStage: "fresh", heat: 45, panTurns: 0 },
          "xuQuote",
        ),
      ],
    ),

    roastTurn: beat(
      "garden",
      "roast",
      maker,
      "Hear the damp hiss? The upright leaves are beginning to sag. Take the handle while there’s still steam.|听这股闷湿声。你看，原先挺着的叶子软下来了。趁还有汽，握住柄。",
      "旋摘旋炒 · “Picked and pan-fired straight away.” · Cha shu, AICtea transcription|“旋摘旋炒” · 许次纾《茶疏·炒茶》，AICtea 录本",
      [
        action("turnPan", "Lift the handle and roll the leaves|抬锅柄，把叶子迅速翻过去", "roastLift", {
          roastStage: "soft",
          heat: 62,
          toss: 0,
        }),
        action("lingerPan", "Leave a pinch against the hot rim|把一小撮多留在锅边一拍", "roastScorch", {
          roastStage: "brown",
          heat: 86,
          panTurns: 0,
          toss: 0,
          scorched: true,
        }),
      ],
    ),

    roastScorch: beat(
      "garden",
      "roast",
      maker,
      "Look at the edge on this one. Hold it beside the green one. I’ll take this little pinch out; you can still lift the rest.|你瞧这一片边上。搁在青叶旁边比较一下。这一撮我来挑，你把余下的起出来。",
      "One browned edge among the soft green leaves|软下来的青叶间，有一片叶缘焦黄",
      [
        action("removePinch", "Pick out the browned pinch and turn the rest|夹走焦边的那撮，翻动余叶", "roastLift", {
          roastStage: "soft",
          heat: 56,
          toss: 0,
        }),
      ],
    ),

    roastLift: beat(
      "garden",
      "roast",
      maker,
      "Smell it before you lift it. The sharp green smell is giving way. Get the lined basket under my hand.|你先闻，再决定起不起锅。青气退下去了。把垫好纸的焙笼递到我手底下。",
      "Processing · pan heat has softened the leaves. They are still outside the brewing water.|加工 · 锅中的热使叶片变软，这时还没有把叶子放进泡茶水里。",
      [
        action(
          "transferLeaves",
          "Scoop the leaves into the drying basket|把叶子铲入焙笼",
          "dryLeaves",
          { roastStage: "basket", heat: 28, toss: 0 },
          "xu",
        ),
      ],
    ),

    dryLeaves: beat(
      "garden",
      "roast",
      maker,
      "Spread them thin. Turn the dry leaf on your palm before you close the jar. If you can still feel warmth, leave the lid off.|摊薄些。干了，放掌心翻一下再封罐。摸着还有热气，就让罐口敞着。",
      "“候冷，入罐收藏。” · Cha shu, “Pan-firing”|“候冷，入罐收藏。” · 《茶疏·炒茶》",
      [action("coolLeaves", "Spread the batch to cool|把茶摊开候冷", "jarLeaves", { roastStage: "cool", heat: 0 })],
    ),

    jarLeaves: beat(
      "garden",
      "roast",
      porter,
      "The jar feels cool against my wrist. I’ve three deliveries before noon. Will you walk as far as the teahouse with me?|我用手腕贴了贴，罐子凉了。晌午前得送三家。到茶楼这段路，你跟我一道走？",
      "Dry tea is divided among the carriers. The red thread stays with this batch.|干茶分给几副担子。这一份还能认出篮带上的红线。",
      [
        action("sealJar", "Close the jar and take it in both hands|封好罐口，用双手端起茶罐", "jarWalk", {
          roastStage: "jar",
          roasted: true,
        }),
      ],
    ),

    jarWalk: beat(
      "garden", "wide", porter,
      "Bring the sealed jar down to the bench by the road. We can take it on to the teahouse from there.|把封好的茶罐送到路边长凳。搁稳了，就能一起把这批茶送去茶楼。",
      "Carry the cooled, sealed tea to the roadside loading bench.|双手端着已经冷却封好的茶罐，走到路边长凳。",
      [action("deliverJar", "Lower the jar onto the roadside bench|把茶罐稳稳放在路边长凳上", "teaDoor", {deliveredTeaJar:true})],
    ),

    teaDoor: beat(
      "teaRoom",
      "wide",
      guest,
      "May I sit there? My feet are wet. I can see the stool, but I can’t get past that chest.|那儿能坐吗？鞋都湿了。我看得见凳子，可茶箱拦着，走不过去。",
      "The porter has one foot turned to the street. The merchant steadies a kettle with his ledger hand.|脚夫一只脚已经朝向门口。商人腾出压账本的手去稳水壶。",
      [
        action("clearStool", "Move the chest and make room|先挪茶箱，给门边的人让座", "seatFirst", {
          firstSeat: "porter",
          stoolClear: true,
        }),
        action("steadyKettle", "Catch the kettle before it tips|先扶住歪过去的水壶", "potFirst", {
          firstSeat: "pot",
          kettleSteady: true,
        }),
      ],
    ),

    seatFirst: beat(
      "teaRoom",
      "teaRoom",
      porter,
      "You’ve cleared the stool. Here, I can put my pole down long enough to pass that basket. Red thread, wasn’t it?|凳子让出来了。来，我搁一下担子，把你的茶篮递过去。是有红线的这个吧？",
      "The wet shoes slide under the stool. The red-stitched basket reaches the inner table.|湿鞋收进凳子底下。缝着红线的茶篮递到了里桌。",
      [
        action("passBasket", "Receive the red-stitched basket at the tea table|到里桌接过红线茶篮", "merchantWater", {
          basketPassedBy: "porter",
        }),
      ],
    ),

    potFirst: beat(
      "teaRoom",
      "teaRoom",
      guest,
      "You’ve got the kettle. The merchant’s moving that stool himself. Take this lid; I can reach it from here.|壶扶稳了。掌柜的自己去搬凳子了。盖子给你，我坐在这儿正好够得着。",
      "The guest pushes the lid within reach. The red stitch catches on the basket handle.|新坐下的客人把壶盖推到手边。篮柄上绕着那道红线。",
      [
        action("catchLid", "Catch the lid that slides across the table|接住客人推过来的壶盖", "merchantWater", {
          lidPassedBy: "guest",
          stoolClear: true,
        }),
      ],
    ),

    merchantWater: beat(
      "teaRoom",
      "teaBrewV2",
      merchant,
      "Sit here. Hold the lid for me. I’ll put the water in first. There are the leaves you brought, by your elbow.|坐这儿，替我扶一下盖。我先注水。你带来的茶就在你胳膊肘边。",
      "The kettle and lid are within reach of both guests.|壶和盖都在两位客人伸手可及之处。",
      [
        action("waterFirst", "Steady the pot while he adds water|稳住茶壶，让他先注水", "addLeaves", {
          level: 0,
          pour: 0,
          brewPhase: "water",
        }),
      ],
    ),

    addLeaves: beat(
      "teaRoom",
      "teaBrewV2",
      merchant,
      "In they go. Put the lid over them, lightly. Breathe with me. When we tip the pot we’ll want that other vessel here.|投茶吧。盖子轻轻搁上来。来，跟我一起候息。待会儿倾壶，得把旁边那只盂移过来。",
      "Water first · loose leaves · lid|先注水 · 投散茶 · 覆盖",
      [
        action("coverLeaves", "Drop in the leaves and cover|投叶，覆上壶盖", "firstBreath1", {
          level: 1,
          brewPhase: "covered",
          breaths: 0,
        }),
      ],
    ),

    decantTea: beat(
      "teaRoom",
      "teaBrewV2",
      merchant,
      "Bring the empty vessel under the spout. That’s it. Keep it there until the pot empties.|把空盂接在壶嘴下面。对，稳住，一直倒尽。",
      "Third breath · the second vessel is waiting|三呼吸时 · 接汤的瓷盂已就位",
      [
        action("decant", "Tilt the pot into the second vessel|倾壶，分汤入盂", "returnTea", {
          level: 3,
          pour: 1,
          brewPhase: "decanted",
        }),
      ],
    ),

    returnTea: beat(
      "teaRoom",
      "teaBrewV2",
      merchant,
      "The leaves stayed in the pot. Once the liquor is in the other bowl, pour it back over them and wait three more breaths.|叶子还在壶里。等茶汤进了盂，再从盂口倒回叶片上，随后还要候三息。",
      "First the liquor goes into the receiving bowl. Then it goes back over the leaves.|茶汤先入盂，再回注到壶中茶叶上。",
      [
        action("returnLiquor", "Pour the liquor back and rest the lid|回注，轻轻搁回壶盖", "secondBreath1", {
          level: 3,
          pour: 0,
          brewPhase: "returned",
          breaths: 0,
        }),
      ],
    ),

    offerCup: beat(
      "teaRoom",
      "teaBrewV2",
      merchant,
      "Put your fingers under the bowl. Here’s the first cup for you. There’s plenty of time for the ledger.|手托在碗底。这第一杯，给你的。账簿一会儿再说。",
      "The white cup receives the tea. Support its foot to taste it.|白瓷杯接住茶汤。托稳圈足，就能品饮。",
      [
        action("sipTea", "Take the cup and drink|接过杯，喝第一口", "afterSip", {
          tastedTea: true,
          level: 4,
          pour: 0,
          brewPhase: "served",
        }),
        action(
          "liftLid",
          "Lift the lid and look at the open leaves|先揭盖，看壶里展开的叶片",
          "openLeaves",
          { liftedLid: true },
          null,
          (m) => !m.liftedLid,
        ),
      ],
    ),

    openLeaves: beat(
      "teaRoom",
      "teaBrewV2",
      merchant,
      "They’ve opened enough to lie flat now. Set the lid beside the pot; your cup is here.|这会儿叶片舒展开，能摊平了。盖子搁壶边，你这杯还在这儿。",
      "The leaf that was folded in the garden is open in hot water.|园里那枚折着的叶片在热水中舒展了。",
      [
        action("takeOpenCup", "Set down the lid and drink|搁下壶盖，接杯喝茶", "afterSip", {
          tastedTea: true,
          level: 4,
          pour: 0,
          brewPhase: "served",
        }),
      ],
    ),

    afterSip: beat(
      "teaRoom",
      "teaRoom",
      merchant,
      "Leave a second cup for the people at the writing table. First, look at what the water has taken from the leaf.|书案那头也要留一盏。先看看热水从茶叶里带走了什么。",
      "Two cups from the same leaves|同一批叶子泡出的两杯茶",
      [
        action(
          "inspectInfusion",
          "Compare the cups in the modern observation lens|用当代观察镜并排看看两杯茶",
          "cupLens",
          { examinedExtraction: true },
          "infusion",
          undefined,
        ),
      ],
    ),

    cupLens: beat("teaRoom","teaCompareV2",notebook,
      "At the modern comparison bench, I divide the same leaf sample into equal portions. Both vessels receive the same amount of water at the same temperature. I can stop one infusion earlier and the other later.|在现代比较台上，我把同一批叶样等分。两杯水量、温度相同。我让一份早些结束浸泡，另一份晚些。",
      "Change one condition · leaf–water contact time|只改变一个条件 · 叶片与水的接触时间",[
        action("compareShort","Sample the shorter steep|观察短时浸泡样品","cupLens",{teaCompareTime:"short",teaSeenShort:true}),
        action("compareLong","Sample the longer steep|观察长时浸泡样品","cupLens",{teaCompareTime:"long",teaSeenLong:true}),
        action("recordTeaCompare","Record the two observations|记录两种接触时间的观察","cupCompared",{teaComparisonRecorded:true},"extractionComparison",m=>m.teaSeenShort&&m.teaSeenLong)
      ],{type:"brewCompare"}),
    cupCompared: beat("teaRoom","teaCompareV2",notebook,
      "With the leaf batch, leaf mass, water volume and temperature fixed, more of the soluble material can enter the water during a longer steep. Caffeine and other soluble compounds each have their own extraction curve. The ledger now holds both observations.|固定茶批、茶量、水量和水温后，接触时间较长时，可有更多可溶成分进入水中。咖啡因和其他可溶成分各有浸出过程。两次观察都收进了手记。",
      "Modern qualitative teaching model · both samples recorded|现代定性教学示意 · 两份记录已留存",[
        action("lowerLens","Carry tea to the gathering|送茶到文人茶会","salonArrival",{tastedTea:true},"taste"),
        action("repeatTeaCompare","Revisit the two samples|再看看两份样品","cupLens")
      ],{type:"brewCompare"}),

    kyotoArrival: beat(
      "kyoto",
      "wide",
      seller,
      (m)=>m.salonKept ? "At the writing table you chose who belonged in the picture. Out here our choice is where to set the pole. Who will see us under the eaves? Who will find us beside the road?|在书案边，你选过让谁入画。到了路边，这次由你选茶担放哪儿。檐下谁会留意？路旁又会有谁停步？" : "Can you take this end? We can brew under the eaves or beside the road. Who will see the stall first?|来扶住茶担这头。我们可以停在檐下，也可把茶席摆在路旁。谁会最先看见？",
      "Edo-period Kyoto · a reconstructed roadside gathering|江户时期京都 · 重构的路边茶席",
      [
        action("underEaves", "Lower the tea pole under the eaves|把茶担放在檐下", "kyotoPrepare", {
          stall: "eaves", firstApproach: "poet",
          senchaLeaves:false,senchaSteeped:false,senchaServings:0,senchaOnStands:false,invited:"",nextInvited:false,
        }),
        action("besideRoad", "Set the tea pole beside the road|把茶担搁在路边", "kyotoPrepare", {
          stall: "road", firstApproach: "porter",
          senchaLeaves:false,senchaSteeped:false,senchaServings:0,senchaOnStands:false,invited:"",nextInvited:false,
        }),
      ],
    ),

    kyotoPrepare: beat("kyoto","senchaV2",seller,
      "While the guests make room, take a little loose leaf from the bamboo scoop. The water is ready beside our small pot.|客人们正腾地方。用竹茶则送一撮散叶入小壶，水已经备在旁边。",
      "Kyoto · an imagined working set for leaf sencha|京都 · 游戏重构的散叶煎茶器具",[
        action("addSenchaLeaf","Tip loose leaves into the pot|把竹则里的散叶送入壶中","kyotoSteep",{senchaLeaves:true})]),
    kyotoSteep: beat("kyoto","senchaV2",seller,
      "There are the leaves at the bottom. Add the hot water, lower the little lid and give the leaves a moment to open.|茶叶已经在壶底。注入热水，把小盖子落回壶口，让叶片舒展开。",
      "Hot water will surround the loose leaves|让热水与散叶接触",[
        action("steepSencha","Add the hot water and steep|注入热水，覆壶候汤","kyotoReady",{senchaSteeped:true})]),
    kyotoReady: beat("kyoto","senchaV2",seller,
      "Both bowls are empty. Take the side handle, steady the lid, then tip one stream into each bowl. There will be tea ready for two guests.|两只盏都是空的。握住横把，扶住壶盖，先斟一盏，再移向另一盏，让两位客人都有茶喝。",
      "Leaf sencha · ready to divide between two bowls|散叶煎茶 · 准备分入两盏",[
        action("divideSencha","Divide the infusion between the bowls|倾壶，把茶汤分入两盏","kyotoPoured",{senchaServings:2},"senchaDivision")]),
    kyotoPoured: beat("kyoto","senchaV2",notebook,
      "Tea from one infusion now rests in two bowls. The leaves stay in the pot. I can take the little board to the guests without asking either of them to give up a hand yet.|同一壶茶汤分成了两盏，叶片留在壶中。我先把奉茶的小托送过去，两位客人暂时还不必腾手。",
      "Extraction · water carried caffeine and other soluble substances out of the leaf|萃取 · 水从叶片带出了咖啡因等可溶成分",[
        action("bringSenchaTray","Bring the filled bowls to the guests|把两盏茶送到来客手边","kyotoGuests",{senchaOnStands:true})]),

    kyotoGuests: beat(
      "kyoto",
      "senchaV2",
      (m) => (m.stall === "eaves" ? poet : traveller),
      (m) =>
        m.stall === "eaves"
          ? "Will that paper dry here? I’ll hold the corner till you’ve put the kettle down. Someone else is coming in from the rain.|纸在这儿晾得干吗？你放壶吧，我先压住纸角。又有人从雨里过来了。"
          : "Saw the steam from the bend. If I set this down, I can stay for one bowl. Is there somewhere my load won’t slip?|路拐弯那头就看见热气了。有人替我扶一把，我就能坐下来喝这一碗。搁哪儿担子才不会滑？",
      (m) =>
        m.stall === "eaves"
          ? "Poet at the sheltered end · wet paper pinned by one finger|诗客先到檐下 · 一根指头按着湿纸"
          : "Carrier at the road end · both hands steadying the load|挑担人先停在路边 · 双手还托着担子",
      [
        action(
          "braceLoad",
          "Steady the carrier’s pole and offer the first bowl|替挑担人扶担，将头一盏递给他",
          "kyotoFirst",
          { invited: "porter", support: "hands", spoutTo: "porter" },
        ),
        action(
          "lowStool",
          "Slide a low stool under the load and serve him|把矮凳垫到担子底下，给他奉茶",
          "kyotoFirst",
          { invited: "porter", support: "stool", spoutTo: "porter" },
        ),
        action("poetBowl", "Offer the first bowl to the poet|先奉一盏给诗客", "kyotoFirst", {
          invited: "poet",
          support: "stone",
          spoutTo: "poet",
        }),
      ],
    ),

    kyotoFirst: beat(
      "kyoto",
      "kyoto",
      (m) => (m.invited === "poet" ? poet : traveller),
      (m) =>
        m.invited === "poet"
          ? "The stone will hold my page. When I set my bowl down, pass me the pole. You can take this seat.|石头能替我按住诗笺。等我把碗放下，你就把担子给我，换你坐这儿。"
          : m.support === "stool"
            ? "The stand can take the load. When I put my bowl down, I’ll turn the stool for our friend with the paper.|这张矮凳托得住担子。等我把碗放下，就转转座凳，让拿着诗笺的朋友也坐坐。"
            : "Thank you for steadying the pole. When I set this bowl down, I’ll turn the stool toward the dry end for our friend.|多谢替我扶担。等我把碗放回去，就把凳子朝干处转一转，让拿着诗笺的朋友坐。",
      (m) =>
        m.invited === "poet"
          ? "A stone holds the wet page. The poet offers to steady the pole next.|石子压住湿纸，诗客答应接过担子。"
          : "The carrier has a seat. He offers to turn the stool for the next guest.|挑担人已经入座，答应把凳子转给下一位。",
      [
        action(
          "passNext",
          "Pass the second bowl into the freed hands|把第二碗递到腾出来的手里",
          "kyotoSecond",
          { nextInvited: true },
          "baisao",
        ),
      ],
    ),

    kyotoSecond: beat(
      "kyoto",
      "kyoto",
      (m) => (m.invited === "poet" ? traveller : poet),
      (m) =>
        m.invited === "poet"
          ? "He’s got my load. I can use both hands for this little bowl. The paper can wait under the stone for one more sip.|他扶着我的担子呢。这只小碗，我也能双手接了。那页纸压得牢，再喝一口也无妨。"
          : "I’d saved that dry spot for a friend. Now the carrier has turned the stool, there’s room for someone coming off the road too.|那块干地方，本来给朋友留的。如今担子挪了，凳子一转，路过的人也能坐。",
      (m) =>
        m.invited === "poet"
          ? "First seat · poet → carrier|第一席 · 诗客请挑担人入座"
          : "First seat · carrier → poet|第一席 · 挑担人请诗客入座",
      [
        action("sketchSeats", "Sketch the places people made for each other|把他们让出的座位画进手记", "kyotoVerse", {
          kyotoSketch: true,
        }),
        action(
          "readTeaBook",
          "Ask the reader to turn a tea-book page|请识茶书的客人翻一页",
          "kyotoBook",
          { readSenchaBook: true },
          "sencha",
          (m) => !m.readSenchaBook,
        ),
      ],
    ),

    kyotoBook: beat(
      "kyoto",
      "kyoto",
      poet,
      "Chinese tea books have passed through Japanese readers’ hands. Here are leaves steeping loose in water. Look up from the page and see where we have put the tea seat today.|中国的茶书，到了日本读书人的手上。看，这里讲散叶入水冲泡。再抬头看看，今天咱们把茶席摆在了哪儿。",
      "Sencha on the roadside · prose and utensils travelled with readers|路旁煎茶 · 茶书和器具随往来者流传",
      [
        action("drawGathering", "Draw this gathering beside the page|在书页旁画下今天的茶席", "kyotoVerse", {
          kyotoSketch: true,
        }),
      ],
    ),

    kyotoVerse: beat("kyoto","verseV2",poet,
      "We leave the bowl on the writing ledge. What shall we remember: the damp road caught in a verse, or the potter’s bare clay beneath the glaze? Choose something to turn over in your hands.|把茶盏留在诗案上。你想记住湿路入诗的那一刻，还是釉色底下露出的胎土？挑一样，亲手翻来细看。",
      "After tea · turn the poem slip or inspect the bowl’s foot|茶后雅赏 · 展开诗笺，或翻看碗底",[
        action("readVerse","Turn the poem slip|翻开诗笺读一读","kyotoPack",{senchaAppreciation:"verse"},"senchaAesthetics"),
        action("inspectFoot","Turn the empty bowl to its foot|托起空碗，赏看圈足","kyotoPack",{senchaAppreciation:"ware"},"senchaAesthetics")]),

    kyotoPack: beat(
      "kyoto",
      "verseV2",
      notebook,
      m=>m.senchaAppreciation==="ware"?
        "A pale glaze ends above a rough clay foot. Someone made this little bowl to be held and looked at after drinking. Here tea preparation and sharing have become practices of hospitality and aesthetic cultivation.|浅釉到了圈足上方就停住，露出粗胎。小碗喝完还可以托在手上，细看它是怎样做成的。茶的制备与分享成为待客和表达审美修养的实践。":
        "‘Road dust settles. Two cups hold the rain.’ I fold this imagined line into my notebook. A roadside invitation has left room for making and sharing verse. Tea preparation and sharing have become practices of hospitality and aesthetic cultivation.|‘路尘歇，两盏留新雨。’我把这句游戏原创的小诗收进手记。路边相邀，也为写诗与读诗留出了时间。茶的制备与分享成为待客和表达审美修养的实践。",
      m=>m.senchaAppreciation==="ware"?"My observation · the unglazed foot|我的观察 · 露胎的圈足":"My observation · a poem composed for the game|我的观察 · 游戏原创诗笺",
      [
        action("keepBowl", "Wrap the empty bowl and open the Kyoto record|收起空碗，打开京都档案", "londonCoffeeArrival", {
          tea: "kyoto",
          teaObject: "bowl",
          kyotoComplete: true,
        }),
        action("rearrange", "Try the other place for the tea pole|收起茶担，换一处再摆一次", "kyotoArrival", {
          kyotoRevisit: true,
        }),
      ],
    ),
  };

  // The two waits in Cha shu surround the decant and return. Advancing with
  // the quiet rest or by individual breaths reaches the same measured state.
  function waitBeats(prefix, destination, level) {
    for (let i = 1; i <= 3; i++) {
      const id = prefix + i;
      const next = i === 3 ? destination : prefix + (i + 1);
      const voices = [
        "Hold the lid by its knob. My other hand is under the pot.|捏着盖钮就行。我另一只手托着壶呢。",
        "Take another breath with me. See the leaves settle?|跟我再呼吸一回。看到叶片慢慢定下来了吗？",
        "One more. Keep the second vessel by the spout.|再一息。让那只盂靠在壶嘴旁边。",
      ];
      const returnVoices = [
        "The liquor is back in the pot. Give it a breath to settle.|茶汤回壶了，再稍候一息。",
        "See the swirl slow? The bowls are on your side of the table.|打转的茶汤慢下来了。茶碗就在你手边。",
        "There. Set your hand near the bowl. I’ll tilt the pot.|好了，手放在碗边。我来斟。",
      ];
      const actions = [
        action("breathe", "Count one breath|数一息", next, { breaths: i, level: Math.min(level + i, 5), pour: 0 }),
      ];
      if (i < 3) {
        actions.push(
          action("restLid", "Keep the lid steady through the remaining breaths|扶稳壶盖，候满余下的呼吸", destination, {
            breaths: 3,
            level: Math.min(level + 3, 5),
            pour: 0,
          }),
        );
      }
      scenes[id] = beat(
        "teaRoom",
        "teaBrewV2",
        merchant,
        prefix === "firstBreath" ? voices[i - 1] : returnVoices[i - 1],
        prefix==="secondBreath"&&i===1?"Return the tea to the pot, then wait · 0/3 breaths|茶汤从盂回注入壶，再候息 · 0/3":
          `Breaths counted · ${i - 1}/3|已候息 · ${i - 1}/3`,
        actions,
      );
    }
  }
  waitBeats("firstBreath", "decantTea", 0);
  waitBeats("secondBreath", "offerCup", 2);
  scenes.kyotoRevisitEnd=beat("kyoto","kyoto",notebook,"I kept the bowl and the order of its guests. Which invitation would change if I placed the stall somewhere else?|我留下了茶碗，也记下了先后入座的人。换一个摆摊的位置，谁会得到邀请？","Kyoto revisit · the bowl is in your notes|京都重访 · 茶碗已收入手记",[
    action("viewBowl","Place this Kyoto bowl in the cabinet|把这只京都茶碗放入展柜","cabinetArrival"),
    action("revisitStall","Arrange another gathering|重新摆一次茶席","kyotoArrival",{kyotoRevisit:true})
  ]);
  return scenes;
})();
