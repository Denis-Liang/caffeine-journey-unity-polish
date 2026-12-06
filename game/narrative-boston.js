"use strict";
// The two refusals are different events. The player stays in Boston while Rotch travels.
const BostonScenes = (() => {
  const scenes = {};
  const a = (id, label, to, set = {}, add) => ({ id, label, to, set, add });
  const b = (id, room, shot, speaker, line, actions, prop, widget) => {
    scenes[id] = { room, shot, speaker, line, actions, prop, widget };
  };
  const hold = (key, label) => ({ type: "handoff", key, label });
  const has = (action, when) => ({ ...action, when });
  const pass = (id, to, who, reply) => a(id, reply, to, { shownTo: who, ["showed_" + who]: true });
  const already = (m) => (m.refusal ? "bostonRevisit" : "dockRope");
  b(
    "londonArrival",
    "london",
    "wide",
    "Housekeeper|管家",
    "Mind the rim. The silver pot is hot. The first cup is on my tray. Will you serve it? Out in the street, a tea seller calls to the coachmen.|小心杯沿，银壶烫手。第一杯茶在我盘子上，你来递给客人好吗？窗外卖茶的人正在招呼车夫。",
    [a("takeTray", "Come to the housekeeper’s tray|上前接手管家的茶盘", "londonServe", { tray: true })],
    "London, 1853 · a wealthy household|伦敦，1853 年 · 一户富裕人家",
  );
  b(
    "londonServe",
    "london",
    "london",
    "Hostess|女主人",
    "One saucer doesn’t match. Never mind, there’s enough tea. Who shall have the first cup?|有只茶碟不成套。没关系，茶是够的。第一杯请谁喝？",
    [
      a("mp", "Offer the MP his cup|把杯子递给议员", "mpFirst", { firstCup: "mp" }),
      a("trader", "Offer the tea merchant the first cup|把第一杯茶递给茶商", "traderFirst", { firstCup: "trader" }),
      a("keeper", "Offer the housekeeper the first cup|把第一杯茶递给管家", "keeperFirst", { firstCup: "keeper" }),
    ],
    "Drag the cup to a guest, or lift it and tap a person. Set it on the saucer to change your mind.|把杯子拖给客人，或先托杯再点人物。想换人，可以先把杯放回茶碟。",
    hold("cupLift", "Lift the cup|托起茶杯"),
  );
  b(
    "mpFirst",
    "london",
    "london",
    "Member of Parliament|议员",
    "A coaster, please. Oh, what’s this fold? A letter from Boston. My aunt kept it under the saucer.|我找个杯垫。咦，这折痕是什么？一封波士顿来信。姨母把它压在茶碟底下了。",
    [
      a("openLetter", "Unfold the letter|沿折痕展开旧信", "bostonLetter", { letterOpened: true }),
      a("leaveLetter", "Leave the letter by the window|把信放回窗边", "londonTable"),
    ],
    "A folded letter under the mismatched saucer|不成套的茶碟下，露出一封折叠的信",
  );
  b(
    "traderFirst",
    "london",
    "london",
    "Tea merchant|茶商",
    "Thank you. See the folded invoice beside my saucer? Open it. Its last line only names a port.|多谢。看到我杯碟旁的折页了吗？你来摊开外页吧。最后一行只写到港口。",
    [a("spread", "Spread out the invoice|摊开露出的账页", "londonTable", { invoiceSpread: true })],
    "A folded invoice beside the merchant’s saucer|茶商的杯碟旁有一页折起的账单",
  );
  b(
    "keeperFirst",
    "london",
    "london",
    "Housekeeper|管家",
    "Look inside the green caddy. I know who entered the sample. But who made it? No one put that name down.|看看绿茶罐盖里。我知道是谁登的记，可这茶是谁做的？那个名字没人写。",
    [a("turnLid", "Lift the caddy lid towards the guests|掀开茶匣，让宾客看内盖", "londonTable", { caddyOpened: true })],
    "GREEN · mark inside the lid|GREEN／绿茶 · 内盖的旧记号",
  );
  b(
    "londonTable",
    "london",
    "london",
    "Hostess|女主人",
    (m) =>
      m.assamDone
        ? [
            "Here is our sample. " + (m.sampleEN || "The makers’ label is beside the book."),
            "这是咱们的茶样。" + (m.sampleZH || "制茶师的说明就放在书旁。"),
          ]
        : m.tradeDone
          ? "Leave the account open beside the cup. Whose words shall we hear next?|让账页摊在杯边。接下来该听听谁的话？"
          : "Why does the invoice end at the port? And who taught the people who made this sample? The letter can wait here if you like.|为什么账上写到港口就停了？做出这份茶样的人，是跟谁学的？不急，旧信可以先放在这儿。",
    [
      a("letter", "Read the Boston letter|读波士顿旧信", "bostonLetter", { letterOpened: true }),
      a("invoice", "Follow the invoice to Guangzhou|带着账页走进广州商号", "cantonArrival"),
      a("book", "Open Fortune’s 1852 book|打开福琼 1852 年的书", "assamArrival"),
      has(a("showAgain", "Lay out the refusal again|再把拒行记录摊到桌上", "showRefusal"), (m) => m.refusal),
      has(
        a("key", "Take the key into the next chapter|收下茶匣钥匙，前往咖啡馆", "cafeArrival", {
          tea: "london",
          teaObject: "key",
        }),
        (m) => m.tradeDone && m.assamDone,
      ),
    ],
    (m) =>
      m.refusal
        ? "Cold cup · returned petition · Boston, 16 Dec 1773|凉茶 · 被退回的申请 · 波士顿，1773 年 12 月 16 日"
        : "A silver pot, a book and a letter by the window|银壶、书，还有窗边的旧信",
  );
  b(
    "bostonLetter",
    "london",
    "london",
    "A guest by the window|窗边的客人",
    "If the people of Boston wouldn’t let the tea come ashore, why didn’t the ship just take it back to England?|既然波士顿人不让茶上岸，那艘船为什么不直接把茶运回英格兰？",
    [
      a("follow", "Follow the crease to Boston|顺着折痕走进波士顿", already),
      a("putDown", "Put the letter down|放下信，留在茶桌旁", "londonTable"),
    ],
    "Family letter · reconstructed|家书 · 教学重构",
  );
  b(
    "dockRope",
    "dock",
    "dock",
    "Dock runner · composite|码头跑腿人 · 合成人物",
    "Feel how wet that mooring rope is. Dartmouth is still tied up. The men on the wharf have been watching the same sealed hold for days.|摸摸缆绳，都湿透了。达特茅斯号还系在原处。码头上的人已经盯着那扇封着的货舱好几天了。",
    [a("rope", "Test the rope beside the sealed hold|拉一下舱边的湿缆绳", "dockVoices")],
    "Boston · December 16, 1773, morning|波士顿 · 1773 年 12 月 16 日上午",
  );
  b(
    "dockVoices",
    "dock",
    "dock",
    "Dock runner|码头跑腿人",
    "It pulls tight, and the ship stays fast. The shopkeeper is counting coins. The stevedore is watching the closed hatch. Who shall we ask?|绳绷紧了，船还系着。店主在数硬币，工人盯着紧闭的舱盖。我们先问谁？",
    [
      a(
        "price",
        "Count the change with the shopkeeper|跟店主一起数茶钱",
        "dockPrice",
        { heardPrice: true },
        "companyPrice",
      ),
      a(
        "worker",
        "Take the other end of the worker’s rope|替工人接住缆绳另一头",
        "dockWork",
        { heardWorker: true },
        "deadline",
      ),
    ],
  );
  b(
    "dockPrice",
    "dock",
    "dock",
    "Shopkeeper · reconstruction|店主 · 重构对白",
    "Company tea could sell for less. My customers count pennies. That matters at our table. But the ship is still here, and the duty is still on it.|公司的茶能卖得便宜些。我的顾客买东西连零钱都要数，这关系到一家人的日子。可船还在，税也还在。",
    [
      a(
        "office",
        "Carry the owner’s request to customs|带着船主的退运申请去海关",
        "customsDoor",
        { request: true },
        "returnRequest",
      ),
      has(
        a(
          "listenWorker",
          "Ask the worker about the deadline|去问工人，期限是哪天",
          "dockWork",
          { heardWorker: true },
          "deadline",
        ),
        (m) => !m.heardWorker,
      ),
    ],
  );
  b(
    "dockWork",
    "dock",
    "dock",
    "Stevedore · reconstruction|码头工 · 重构对白",
    "We’ve unloaded nothing. The deadline is on us. If I stand here another day, who pays me? Ask the owner what he tried before you call this a choice.|一件都没卸。期限就要到了。再站一天，谁给我工钱？你先问问船主试过什么办法，再说他还有得选吧。",
    [
      a(
        "office",
        "Carry the owner’s request to customs|带着船主的退运申请去海关",
        "customsDoor",
        { request: true },
        "returnRequest",
      ),
      has(
        a(
          "listenPrice",
          "Ask the shopkeeper what tea would cost|问店主，这茶原本会卖多少钱",
          "dockPrice",
          { heardPrice: true },
          "companyPrice",
        ),
        (m) => !m.heardPrice,
      ),
    ],
  );
  b(
    "customsDoor",
    "customs",
    "wide",
    "Customs clerk · reconstruction|海关书记员 · 重构对白",
    "Rotch has already asked to send Dartmouth back with the tea. Lay his request on the counter. See what is missing beside it.|罗奇已经为达特茅斯号申请载茶返航。把他的申请放到柜台上，看看旁边还少了什么。",
    [a("window", "Step up to the customs window|走到海关窗口", "customsDesk")],
    "Boston customs · file of the attempted return|波士顿海关 · 已办理的退运申请记录",
  );
  b(
    "customsDesk",
    "customs",
    "customs",
    "Customs clerk|海关书记员",
    "There’s his name. He owns the ship. What in this file gives her leave to sail?|这是他的名字，他是船主。这卷文件里，哪一张准许这艘船出港？",
    [
      a(
        "offer",
        "Slide the request across the counter|把退运申请推到窗口另一边",
        "customsReturn",
        { clearanceReturned: true },
        "customsAnswer",
      ),
      a("duty", "Point to the tea duty first|先指给他看茶税那一栏", "customsDuty", { taxAsked: true }, "teaDuty"),
    ],
    "Lift the request. Slide it to the clerk’s writing edge, or lay it back on the blotter.|拿起申请，滑到书记员一边的收件边，或放回吸墨垫。",
    hold("petitionHand", "Pick up the request|拿起申请单"),
  );
  b(
    "customsDuty",
    "customs",
    "customs",
    "Customs clerk|海关书记员",
    "The Tea Act left the duty in place. A price can fall while a tax survives. These are the papers Rotch brought us.|《茶叶法》保留了这笔税。价格可以便宜下来，税却依然存在。这就是罗奇送来的文件。",
    [
      a(
        "request",
        "Place the request beside the empty clearance space|把请求单放到空着的许可栏旁",
        "customsReturn",
        { clearanceReturned: true },
        "customsAnswer",
      ),
    ],
  );
  b(
    "customsReturn",
    "customs",
    "customs",
    "Customs clerk|海关书记员",
    "You’ve brought me a request. Where is the clearance? I can’t clear this cargo for the return trip. Take the paper back.|你带来的是请求，通关许可在哪儿？这批货我不能放行。纸你拿回去。",
    [a("takeBack", "Slip the returned request into the travel folio|把退回的申请放进随身文书夹", "hallDoor", {petitionFiled:true})],
    "Pick up the returned sheet. Your travel folio is open on the left.|取回这张纸。左边敞开的是你的文书夹。",
    hold("returnedPaper", "Take back the sheet by its near corner|捏住近侧纸角，收回申请"),
  );
  b(
    "hallDoor",
    "customs",
    "customs",
    "Runner|跑腿人",
    "Keep that sheet with you. Rotch has gone to Milton to ask Governor Hutchinson for a pass. At Old South, the merchant waits by the door and a resident keeps a place on the bench.|把这张纸收好。罗奇去米尔顿找总督申请通行证了。去老南会堂等消息吧，商人在门边，一位居民守着长凳上的空位。",
    [
      a(
        "door",
        "Sit near the door with the merchant|在靠门的商人身旁坐下",
        "hallPrice",
        { heardPrice: true },
        "companyPrice",
      ),
      a(
        "bench",
        "Make room on the residents’ bench|在居民的长凳边挪出空位",
        "hallRights",
        { heardRights: true },
        "taxRights",
      ),
    ],
    "The request is in your folio. Choose where to wait at Old South.|申请已收入夹中。去老南会堂，选个地方等消息。",
  );
  b(
    "hallPrice",
    "hall",
    "hall",
    "Merchant by the door|门边的商人",
    "At home we put a coin by for tea each week. These prices would stretch it further. I have to mind the door; could you ask the people on the bench what they think?|我家每星期都要留点零钱买茶。价钱降下来，就能多买一点。我得看着门，能劳你问问长凳上的人是怎么想的吗？",
    [
      a(
        "wait",
        "Keep a place for the returning shipowner|替回来的船主留出过道",
        "rotchBack",
        { governorReport: true, refusal: true },
        "governorRefusal",
      ),
      has(
        a(
          "listen",
          "Listen at the residents’ bench|到长凳边听居民说完",
          "hallRights",
          { heardRights: true },
          "taxRights",
        ),
        (m) => !m.heardRights,
      ),
    ],
  );
  b(
    "hallRights",
    "hall",
    "hall",
    "Resident · reconstruction|会堂居民 · 重构对白",
    "Who speaks for us when Parliament taxes our tea? And why should the Company have that selling privilege? I understand the pull of a cheaper cup.|议会对茶征税的时候，谁代表我们开口？公司又凭什么享有这种销售特权？我也知道便宜一杯茶对家里意味着什么。",
    [
      a(
        "wait",
        "Stand aside as Rotch comes in|罗奇进门，给他让开过道",
        "rotchBack",
        { governorReport: true, refusal: true },
        "governorRefusal",
      ),
      has(
        a(
          "listen",
          "Hear the concern at the door|也听听门边商人担心什么",
          "hallPrice",
          { heardPrice: true },
          "companyPrice",
        ),
        (m) => !m.heardPrice,
      ),
    ],
  );
  b(
    "rotchBack",
    "hall",
    "hall",
    "Francis Rotch · paraphrased report|弗朗西斯·罗奇 · 据记录转述",
    "I asked the governor for a pass. Without the customary clearance he would give me none. The ship may not take the tea back.|我向总督请求发给通行证。没有常规清关手续，他不肯给。船没法把茶运回去。",
    [
      has(
        a(
          "both",
          "Ask whether a lower price could authorize the ship to leave|追问：价格再低，能代替出港许可吗？",
          "rotchQuestion",
        ),
        (m) => m.heardPrice && m.heardRights,
      ),
      a("wharf", "Take his answer to the worker first|先把消息送给等着收工的人", "wharfNight", {
        bostonWitness: "dock",
        night: true,
      }),
      a(
        "stay",
        "Stay to record the resident’s reason|先留下，记下居民的理由",
        "hallNight",
        { bostonWitness: "hall", heardRights: true, night: true },
        "taxRights",
      ),
    ],
    "16 December · governor’s refusal reported in Boston|12 月 16 日 · 船主回到波士顿报告总督拒发通行证",
  );
  b(
    "rotchQuestion",
    "hall",
    "hall",
    "Runner|跑腿人",
    "The governor asked for clearance, not a price. You’ve heard what both benches have at stake. Who needs the news first?|总督要看的是清关手续。两边在意的事你都听过了。谁最需要先听到这个消息？",
    [
      a("wharf", "Carry the answer down to the wharf|去把答复带到栈桥", "wharfNight", {
        bostonWitness: "dock",
        night: true,
      }),
      a("stay", "Write down the resident’s reason here|留在会堂，记下居民的理由", "hallNight", {
        bostonWitness: "hall",
        night: true,
      }),
    ],
  );
  b(
    "wharfNight",
    "dock",
    "dock",
    "Stevedore|码头工",
    "No pass? Then there goes tomorrow’s shift. Look out past the piles. Tea is floating on the water. The protesters have emptied the chests tonight.|没给通行证？那明天的活也悬了。看，栈桥木桩外面，茶叶漂在水上。抗议者今晚把茶倒进了港里。",
    [
      a(
        "bring",
        "Bring his account back from the waterfront|从海边带回工人的见闻",
        "winterTable",
        { night: false },
        "wharfAccount",
      ),
    ],
    "Griffin’s Wharf · night of 16 December|格里芬码头 · 12 月 16 日夜",
  );
  b(
    "hallNight",
    "hall",
    "wide",
    "Resident|会堂居民",
    "Hear that from the harbor? The benches are emptying. From here we can hear the noise. What happened on the waterfront will have to wait for a witness.|听见港边传来的动静了吗？人都散了。坐在这儿只能听到声音。码头上究竟发生了什么，要等见过的人来说。",
    [
      a("morning", "Find a waterfront witness the next morning|次日到港边找见证者", "dockDawn", {
        night: false,
        dawn: true,
      }),
    ],
    "Meeting house · night of 16 December|老南会堂 · 12 月 16 日夜",
  );
  b(
    "dockDawn",
    "dock",
    "dock",
    "Waterfront witness · reconstruction|港边见证者 · 重构对白",
    "They boarded the ships last night and emptied the tea into the harbor. You heard it from the meeting house. We saw it from here.|昨晚抗议者登船，把茶倒进港里。你们在会堂听见动静，我们在这里亲眼看到了。",
    [a("write", "Record what the witness saw|记下见证者亲眼所见", "winterTable", { dawn: false }, "morningAccount")],
    "Boston · December 17, 1773|波士顿 · 1773 年 12 月 17 日",
  );
  b(
    "winterTable",
    "aftermath",
    "aftermath",
    "My field notes|我的手记",
    "There’s the refusal dated December 16. This other sheet records the Boston Port Act. Which sheet belongs beside the petition as the next chapter?|拒行记录的日期是 12 月 16 日。另一张记着《波士顿港口法》。申请单旁边，下一个时期放哪张？",
    [
      a(
        "port",
        "Place the 1774 port closure beside the 1773 refusal|把 1774 年封港措施放在 1773 年拒行记录旁",
        "winterDates",
        { portYear: 1774 },
        "portAct",
      ),
      a("battle", "Try the April 1775 fighting record|试放 1775 年 4 月武装冲突记录", "dateGap"),
    ],
    null,
    hold("datesHand", "Lift a dated sheet|拿起带日期的纸页"),
  );
  b(
    "dateGap",
    "aftermath",
    "aftermath",
    "My field notes|我的手记",
    "There’s a year missing. The port closure took effect on June 1, 1774. The fighting at Lexington and Concord began on April 19, 1775.|中间少了一年。封港措施于 1774 年 6 月 1 日生效，莱克星顿与康科德的武装冲突始于 1775 年 4 月 19 日。",
    [
      a(
        "insert",
        "Make space for the 1774 sheet|腾出位置，插入 1774 年的纸页",
        "winterDates",
        { portYear: 1774 },
        "portAct",
      ),
    ],
  );
  b(
    "winterDates",
    "aftermath",
    "aftermath",
    "My field notes|我的手记",
    "1773, the tea in the harbor. 1774, the port closure and other coercive measures. The disputes continued. Armed conflict followed in 1775. I fold them as three separate records.|1773，港中倾茶。1774，封港和其他强制措施。争议仍在继续，到 1775 年才爆发武装冲突。我把它们分作三份记录。",
    [
      a(
        "london",
        "Carry the refusal back to the London tea table|带着拒行记录回到伦敦的同一张茶桌",
        "returnLondon",
        { backFromBoston: true },
        "conflict1775",
      ),
    ],
  );
  b(
    "returnLondon",
    "london",
    "london",
    "Housekeeper|管家",
    (m) => m.bostonWitness === "dock"
      ? "Let me move the cold cup. Your note is from the wharf that night. Put it beside the dated refusal so we don’t mistake what you saw for what this paper proves.|我把凉茶移开。你这张是当晚在栈桥记下的。摆在拒行记录旁，咱们别把现场所见和这张纸能证明的事混为一谈。"
      : m.bostonWitness === "hall"
        ? "Let me move the cold cup. You heard the harbour from the hall, then recorded a witness the next morning. Keep that note separate from the refusal.|我把凉茶移开。你在会堂听见港边动静，次日才采访到见证者。把这张转述和拒行记录分开放。"
        : "He said the tea cost less. Here, let me move your cup. It’s gone cold.|刚才那位先生说，茶便宜了。来，我帮你挪挪杯子。茶已经凉了。",
    [
      a("price", "For some households, it did.|有些家庭确实能省钱。", "returnHostess"),
      a("paper", "Give her the dated refusal|直接把带日期的拒行记录递给她", "keeperReads", {
        shownTo: "keeper",
        showed_keeper: true,
      }),
    ],
    "Cold cup pushed aside · space for the paper|凉掉的杯子移到一旁 · 桌心给纸页留出位置",
  );
  b(
    "returnHostess",
    "london",
    "london",
    "Hostess|女主人",
    "Then why ask to take the cargo home? Let one of us read the paper you brought.|那他为什么要把货运回去？让我们读读你带回来的纸。",
    [a("pass", "Unfold the refusal in the middle of the table|在桌心展开拒行记录", "showRefusal")],
  );
  b(
    "showRefusal",
    "london",
    "london",
    "Housekeeper|管家",
    "Who should read it? There’s room beside the pot now.|想先给谁看？茶壶旁空出来了。",
    [
      pass("keeper", "keeperReads", "keeper", "Slide it to the housekeeper|把纸推给管家"),
      pass("mp", "mpReads", "mp", "Pass it to the MP|把纸传给议员"),
    ],
    null,
    hold("recordHand", "Pick up the dated refusal|拿起注明日期的拒行记录"),
  );
  b(
    "keeperReads",
    "london",
    "london",
    "Housekeeper|管家",
    "This says ‘request’. Did anyone give him leave? No signature on the back. Now I see why he came back without the ship moving.|这上面写的是“请求”。有人准他走了吗？翻过来也没有准行签字。怪不得他回来了，船却还没动。",
    [
      has(pass("mp", "mpReads", "mp", "Let the MP read it too|转给议员也看一下"), (m) => !m.showed_mp),
      a("note", "Make room for what I heard|替亲耳听见的说法留出位置", "returnRecord", {
        rightsNoted: (m) => !!m.heardRights,
      }),
    ],
  );
  b(
    "mpReads",
    "london",
    "london",
    "Member of Parliament|议员",
    "I’ll move the price sheet. The owner sought clearance. The governor declined a pass without it. Nothing in the cheaper price could authorize the ship to leave.|我把价格那页挪开。船主申请过清关；缺了那道手续，总督就拒发通行证。茶价再便宜，也代替不了这份许可。",
    [
      has(
        pass("keeper", "keeperReads", "keeper", "Let the housekeeper turn it over|请管家翻看纸背"),
        (m) => !m.showed_keeper,
      ),
      a("note", "Lay my witness note beside it|把自己的见闻放在旁边", "returnRecord", {
        rightsNoted: (m) => !!m.heardRights,
      }),
    ],
  );
  b(
    "returnRecord",
    "london",
    "london",
    "My field notes|我的手记",
    (m) =>
      m.heardRights
        ? "I heard the objection to the tax and the Company’s privilege. I can set it beside the dated refusal. The housekeeper puts the cup back in the middle.|税权与公司的特权，我亲耳听人反对过。把这条记在拒行记录旁。管家这才把杯子放回桌心。"
        : "I heard what the price meant to a family. I can leave a space for the voices I missed, or go back and listen.|我听见有人讲低价对家里的意义。另一边的声音我还没听全，可以先留空，也可以回去再听。",
    [
      a("file", "Clip the record behind the tea-chest key|把记录夹在茶匣钥匙背面", "londonTable", {
        bostonFiled: true,
      }),
      a("revisit", "Revisit the two voices|回去听听另一方", "bostonRevisit"),
    ],
  );
  b(
    "bostonRevisit",
    "dock",
    "dock",
    "Runner|跑腿人",
    "Your dated record is safe on the London table. Whose words are missing from the margin?|那张带日期的记录留在伦敦桌上。页边还少了谁的话？",
    [
      a("worker", "Go back to the worker at the rope|再找缆绳边的工人", "dockWork", { heardWorker: true }, "deadline"),
      a(
        "bench",
        "Listen beside the residents’ bench|到居民的长凳旁再听一遍",
        "hallRights",
        { heardRights: true },
        "taxRights",
      ),
      a("back", "Return to my paper in London|回伦敦拿我的记录", "showRefusal"),
    ],
  );
  return scenes;
})();
