"use strict";

// Dialogue, document placement and the changing shelf label share the same
// evidence flags across both languages. A pair can also hold the visitor's
// writing, which may itself contain a vertical bar or both languages.
const TradeScenes = (() => {
  const s = {};
  const act = (id, label, to, extra = {}) => ({ id, label, to, ...extra });
  const handoff = (key, label) => ({ type: "handoff", key, label });
  function beat(id, room, shot, speaker, line, prop, actions, widget) {
    s[id] = { room, shot, speaker, line, prop, actions };
    if (widget) s[id].widget = widget;
  }
  const ledger = (id, ...data) => beat(id, "canton", "canton", ...data);
  const parlor = (id, ...data) => beat(id, "london", "london", ...data);
  const planting = (id, ...data) => beat(id, "assam", "assam", ...data);
  const coffee = (id, ...data) => beat(id, "origin", "origin", ...data);
  const clerk = "Accounts clerk|账房先生";
  const writer = "Letter writer|代写书信的人";
  const keeper = "Housekeeper|管家";
  const planter = "Assam grower|阿萨姆种茶人";
  const partner = "Ethiopian cooperative partner|埃塞俄比亚合作方";
  const buyer = "Café buyer|咖啡馆采购员";
  const customer = "Returning customer|来回购的客人";
  const ledgerComplete = (m) => m.teaReceipt && m.auctionReceipt && m.cargoReceipt;

  beat(
    "cantonArrival",
    "canton",
    "wide",
    clerk,
    "Mind the ink. One paper came in with the tea. The auction slip came all the way from India. Will you help me sort them before the shutters close?|小心墨。茶款单是随茶来的，那张拍单可是从印度一路带过来的。打烊前，能搭把手理一理吗？",
    "Guangzhou counting house · early 19th century · reconstructed papers|广州商号 · 十九世纪前期 · 据史料重构的单据",
    [act("spread", "Clear a space on the counting desk|腾出一块账桌", "cantonDesk")],
  );

  ledger(
    "cantonDesk",
    clerk,
    (m) =>
      ledgerComplete(m)
        ? "That's the last counter in its groove. The purchases balance. There is still someone writing by the window.|最后一颗算珠也归位了，买卖的账平了。窗边还有个人在写信。"
        : "Tea changes hands here. Put your thumb on each paper where a different person handled the money or the goods.|茶是在这儿交割的。三张单子，钱和货过的是不同人的手。你用手指给我指出来。",
    (m) => [
      [
        m.teaReceipt ? "✓ Tea purchase" : "□ Tea purchase",
        m.auctionReceipt ? "✓ Auction" : "□ Auction",
        m.cargoReceipt ? "✓ Private cargo" : "□ Private cargo",
      ].join("   ·   "),
      [
        m.teaReceipt ? "✓ 茶款" : "□ 茶款",
        m.auctionReceipt ? "✓ 拍卖" : "□ 拍卖",
        m.cargoReceipt ? "✓ 私商货单" : "□ 私商货单",
      ].join("   ·   "),
    ],
    [
      act("silver", "Slide the tea receipt beneath the silver weight|把茶款单压在银锭下", "cantonTea", {
        when: (m) => !m.teaReceipt,
        set: { teaReceipt: true, ledgerTop: "tea" },
        add: "teaPurchase",
      }),
      act("auction", "Open the folded auction slip|拆开拍卖凭单", "cantonIndia", {
        when: (m) => !m.auctionReceipt,
        set: { auctionReceipt: true, ledgerTop: "auction" },
        add: "companyAuction",
      }),
      act("cargo", "Turn over the private trader’s cargo note|翻看私商的货单", "cantonCargo", {
        when: (m) => !m.cargoReceipt,
        set: { cargoReceipt: true, ledgerTop: "cargo" },
        add: "privateCargo",
      }),
      act("balance", "Settle the purchases and look up|结清货账，抬头看看", "cantonWindow", {
        when: ledgerComplete,
        set: { ledgerBalanced: true },
      }),
    ],
  );
  ledger(
    "cantonTea",
    clerk,
    "British buyers paid Chinese sellers in silver for tea and other goods. Put the weight on the seller's side. That's where the silver went on this purchase.|英国买家用白银向中国卖家买茶，也买别的货。这一笔，银锭该落在卖货的一边。",
    "Guangzhou · tea and silver · purchase receipt|广州 · 茶与白银 · 购货凭单",
    [act("lay", "Lay the silver on the seller’s side|把银锭放到卖家一侧", "cantonDesk")],
  );
  ledger(
    "cantonIndia",
    clerk,
    "Follow the fold to the seller's mark. In colonial India the East India Company auctioned opium to private merchants. Give the auction slip its own place.|顺着折痕找卖方的记号。在殖民统治下的印度，东印度公司拍卖鸦片，私商竞买。把拍单单独搁一边吧。",
    "British India · Company auction · before the war|英属印度 · 东印度公司拍单 · 战前",
    [act("lay", "Put the auction slip beside the Company seal|把拍单放在公司印记旁", "cantonDesk")],
  );
  ledger(
    "cantonCargo",
    clerk,
    "Private merchants smuggled opium into China. Silver from its sale helped pay for Chinese exports, including tea. See why two different traders left marks on these papers?|鸦片由私商走私入华。售得的白银又用来购买茶等中国货物。明白为什么这几张单子上是不同经手人的记号了吧？",
    "China coast · private traders · a reconstructed cargo note|中国沿海 · 私商 · 重构货单",
    [act("lay", "Place the cargo note beside the commercial account|把货单贴到账页边", "cantonDesk")],
  );

  // Let the last document slide onto the same board and open the next one
  // in one gesture. This is the same evidence trail, not a skip around it.
  const filings = [
    ["silver", "teaReceipt", "File this, then draw the purchase receipt|放好这张，再抽出购茶凭据"],
    ["auction", "auctionReceipt", "File this, then unfold the auction slip|放好这张，再展开拍卖凭单"],
    ["cargo", "cargoReceipt", "File this, then turn over the cargo note|放好这张，再翻看私商货单"],
  ];
  for (const id of ["cantonTea", "cantonIndia", "cantonCargo"]) {
    const shortcuts = filings.map(([actionId, flag, label]) => {
      const source = s.cantonDesk.actions.find((a) => a.id === actionId);
      return { ...source, id: "next-" + actionId, label, when: (m) => !m[flag] };
    });
    const balance = s.cantonDesk.actions.find((a) => a.id === "balance");
    s[id].actions.unshift(...shortcuts, { ...balance, id: "file-last", label: "File this last paper and turn to the writer|放好最后一张，朝窗边的书手转身" });
  }

  ledger(
    "cantonWindow",
    writer,
    "Please hold the paper down. My client wants to ask whether her son will be coming back from the port. Leave me a corner to finish her letter.|帮我按一下纸。托我写信的人想问，家里那个在港口做事的儿子还回不回来。给我留一角，我得把信写完。",
    "A family letter · fictional commission|家书 · 虚构委托",
    [
      act("ask", "Ask permission to carry one anonymous sentence|问她能否带走一句匿名转述", "cantonPermission", {
        set: { scribeVoice: "allowed" },
      }),
      act("copy", "Ask to copy the address and whole letter|问能否抄下地址和整封信", "cantonDeclined", {
        set: { scribeVoice: "declined" },
      }),
      act("leave", "Hold the page until the ink dries, then leave it|替她按着纸，墨干就交还", "cantonHumen", {
        set: { scribeVoice: "private" },
      }),
    ],
  );
  ledger(
    "cantonPermission",
    writer,
    "You can say a family was waiting for word from the port. Leave out their names and address. Here, I'll fold that much for your notebook.|可以说，有一家人在等港口的消息。名字和住址都别带走。这一小段，我替你折好夹进本子。",
    "Anonymous paraphrase · carried with permission|匿名转述 · 经书手许可",
    [
      act("fold", "Tuck the anonymous slip beside the ledger|把匿名纸条夹在账页旁", "cantonHumen", {
        add: "anonymousLetter",
      }),
    ],
  );
  ledger(
    "cantonDeclined",
    writer,
    "No. That address is how this will find its way home. Hold the paper for me if you like, but leave the letter here.|不行。就靠这个地址，信才回得了家。愿意的话替我压压纸，信得留下。",
    "Personal letter · retained by the writer|私人书信 · 由书手保管",
    [act("return", "Return the sheet and leave the space blank|还给她，在手记里留一处空白", "cantonHumen")],
  );
  beat(
    "cantonHumen",
    "canton",
    "wide",
    "Port reader|港边读告示的人",
    "Listen—the trading room has fallen quiet. Commissioner Lin Zexu demanded that foreign merchants surrender their opium. In 1839 the confiscated opium was destroyed at Humen. Families here had borne the harm of the trade.|听，商号里忽然静了。林则徐要求外商交出鸦片。1839年，收缴的鸦片在虎门被销毁。这门买卖的祸害，是这里的许多家庭在承受。",
    "Humen · 1839 · suppression of the opium trade|虎门 · 1839年 · 禁烟",
    [
      act("turn", "Turn from the port notice to the treaty dates|把港口告示翻到条约时间页", "cantonTreaty", {
        add: "humen1839",
      }),
    ],
  );
  ledger(
    "cantonTreaty",
    "My notebook|我的手记",
    "British merchants wanted trade to continue. The British government chose to send armed forces. The First Opium War ran from 1839 to 1842. The Treaty of Nanking closed this page in 1842.|英国商人想让贸易继续，英国政府另行作出用兵的决定。第一次鸦片战争从1839年打到1842年。这页最后记着1842年的《南京条约》。",
    "1839 · Humen     1842 · Treaty of Nanking|1839年 · 虎门销烟　1842年 · 《南京条约》",
    [
      act("price", "Pencil in “Dear tea caused the war”|铅笔写下“茶贵，所以打仗”", "cantonChallenge", {
        set: { warDraft: "price" },
        add: "treaty1842",
      }),
      act("divide", "Carry separate slips for trade and government|把商业账和政府决定分开带回", "cantonReturn", {
        set: { warDraft: "separate", ledgerLayout: "separate" },
        add: "treaty1842",
      }),
    ],
  );
  parlor(
    "cantonChallenge",
    "Member of Parliament|议员",
    "Tea cost money, yes. Which entry in that ledger gives an order to send troops? Let me see the government decision on its own sheet.|买茶确实要花钱。可你看，账本上哪一行写着出兵的命令？把政府的决定另放一张给我看。",
    "London, 1853 · pencilled draft|伦敦，1853年 · 铅笔草签",
    [
      act(
        "separate",
        "Move the government decision away from the invoices|把政府决策页从商号发票中抽出",
        "cantonReturn",
        { set: { warDraft: "revised", ledgerLayout: "separate" } },
      ),
    ],
    handoff("decisionSheet", "Government decision · Britain|政府决定 · 英国"),
  );
  parlor(
    "cantonReturn",
    (m) => (m.scribeVoice === "allowed" ? "Hostess|女主人" : keeper),
    (m) =>
      m.scribeVoice === "allowed"
        ? "Our guest brought a line the writer was willing to share. Would you read it to us? You carry everything through this house, and I haven't asked you yet.|客人还带回来一句，书手愿意让大家听听。劳烦管家来读吧。家里什么都经你的手，我还没问过你呢。"
        : "There’s a space beside the figures. The private letter stayed with its writer. I’ll leave the space open when I put the accounts away.|数字旁边空着一格。那封私信留给了书手。待会儿收账本的时候，我也给这格留着。",
    (m) =>
      m.scribeVoice === "allowed"
        ? "Business account  ·  Government decision  ·  Consented family voice|商业账 · 政府决定 · 经同意的家人转述"
        : "Business account  ·  Government decision  ·  Family voice unavailable|商业账 · 政府决定 · 缺少家人的声音",
    [
      act("family", "Invite the housekeeper to read the family’s line|请管家读书手许可的那一句", "cantonRead", {
        when: (m) => m.scribeVoice === "allowed",
        set: { tradeVoice: "family" },
      }),
      act(
        "keep",
        "File the two records and mark whose voice is missing|把两份记录放好，标明还有谁没发言",
        "londonTable",
        { set: { tradeDone: true, tradeVoice: "gap" } },
      ),
    ],
  );
  parlor(
    "cantonRead",
    keeper,
    "“A family waited for news from the port.” I'll set that here, beside the invoice. No name. Just the words the writer agreed you could bring.|“有一家人在等港口的消息。”我把这句话放在账页旁。没有姓名，就留她同意让你带来的这几个字。",
    "The anonymous slip lies beside the balanced accounts.|匿名纸条留在已经结清的账本旁。",
    [
      act("file", "Let the housekeeper lay down the paper|让管家放好纸条", "londonTable", {
        set: { tradeDone: true },
      }),
    ],
  );

  parlor(
    "assamArrival",
    keeper,
    "Mr Fortune's name is easy to find on his book. The tea sample has only the sender's name. If a guest asks who made it, what shall I say?|福琼先生的书上，他的名字倒好找。茶样的签上却只有送样人。待会儿客人问是谁制的茶，我该怎么答？",
    "A Journey to the Tea Countries of China · London, 1852|《中国茶乡之旅》· 伦敦，1852年",
    [
      act("openBook", "Open the title page and steady the plant case|翻开扉页，托稳苗箱", "assamCommission", {
        set: { sampleFace: "book" },
        add: "fortune1852",
      }),
    ],
  );
  beat(
    "assamCommission",
    "garden",
    "wide",
    "Packing assistant · reconstructed|装箱帮手 · 教学重构",
    "The East India Company commissioned Robert Fortune in 1848. He travelled in disguise in Chinese tea districts and sent seeds and plants to British India. He recruited skilled Chinese tea makers, too. Hold this case steady for a moment.|1848年东印度公司委托福琼来华。他曾乔装进入茶区，把茶籽、茶苗送往英属印度，也招募了中国制茶师傅。来，先帮我托一会儿苗箱。",
    "Chinese tea districts · after the 1848 commission|中国茶区 · 1848年委托之后",
    [
      act("balanceCase", "Rest the case beside the tools|把苗箱放稳在工具旁", "assamTools", {
        set: { caseHeld: true },
        add: "commission1848",
      }),
    ],
  );
  beat(
    "assamTools",
    "garden",
    "roast",
    "Tea maker|制茶师傅",
    "You've got the same pan and the same leaves. Go on, try. Tell me when you'd take them out.|锅给你，叶子也给你。来试试，到什么时候你会起锅？",
    "A pan, fresh leaves, a basket|一口锅，一把鲜叶，一只焙笼",
    [
      act("useTool", "Lift by the handle as soon as the pan warms|锅一热就握柄起锅", "assamUnready", {
        set: { toolAlone: true },
      }),
      act("askMaker", "Offer a leaf for the maker to judge|递一片叶，请师傅掌眼", "assamHands", {
        set: { makerAsked: true },
      }),
    ],
  );
  beat(
    "assamUnready",
    "garden",
    "roast",
    "Tea maker|制茶师傅",
    "Feel this one. The edge has softened, but the middle still springs back. The packing list counts the pans. Your hands still have to learn when to lift the leaves.|摸摸这片。边软了，中间还弹手。装箱单能数清几口锅，替不了你的手判断火候。",
    "One underworked leaf rests across the handle.|还没炒透的叶子横在锅柄上。",
    [
      act("returnLeaf", "Hand the leaf back for a second turn|把叶子交还，再翻一次", "assamHands", {
        set: { makerAsked: true },
      }),
    ],
  );
  beat(
    "assamHands",
    "garden",
    "roast",
    "Tea maker|制茶师傅",
    "Now the leaf bends along the rib. Here is when I'd lift it. If you're writing down what travels, leave room for the person who can tell.|现在顺着叶脉也能弯下来，这会儿我才起锅。你要记一路带走的东西，也给懂这个的人留个位置。",
    "Working knowledge · Chinese tea makers|工艺知识 · 中国制茶师",
    [
      act("comparePlaces", "Set down the pan and open the Assam record|放下锅，打开阿萨姆的记录", "assamField", {
        add: "makerJudgment",
      }),
    ],
  );
  beat(
    "assamField",
    "assam",
    "wide",
    planter,
    "We can find tea in our own country. Look at this local plant with me. The people who knew these trees were here before Fortune received his commission.|我们在自己的土地上认得茶。跟我看看这株本地的茶树。在福琼接到委托以前，这里就有人认识这些树了。",
    "Upper Assam · local tea knowledge|上阿萨姆 · 当地的茶树知识",
    [
      act("listen", "Hold a local leaf beside the shipment record|把本地茶叶放在运货记录旁", "assamDates", {
        add: "assamLocalKnowledge",
      }),
    ],
  );
  planting(
    "assamDates",
    planter,
    "Two dates should fit under this clip. Put the earlier record on the bottom and the later one on top.|这只夹子下能放两张纸。早的垫底，晚的叠在上面。",
    "Assam tea shipped to London · 1838   /   Company commissions Fortune · 1848|阿萨姆茶运往伦敦 · 1838年　／　公司委托福琼 · 1848年",
    [
      act("shipmentFirst", "Lay 1838 down, then place 1848 over it|先放1838年，再叠上1848年", "assamBookCredit", {
        set: { dateOrder: "1838-1848" },
        add: "assamShipment1838",
      }),
      act("commissionFirst", "Lay the commission down before the shipment|先放委托书，再放运货单", "assamDatesWrong", {
        set: { dateOrder: "1848-1838" },
      }),
    ],
  );
  planting(
    "assamDatesWrong",
    planter,
    "Run your finger along the dates. Tea from Assam was already on its way to London ten years before that commission. Turn the two sheets around.|手指按住这两个年份。阿萨姆茶运往伦敦，比那次委托早了十年。把这两张换个位置吧。",
    "1838 shipment · 1848 commission|1838年运茶 · 1848年委托",
    [
      act("restack", "Put the earlier shipment underneath|把更早的运货单垫在下面", "assamBookCredit", {
        set: { dateOrder: "1838-1848" },
        add: "assamShipment1838",
      }),
    ],
  );
  parlor(
    "assamBookCredit",
    keeper,
    "We're back at my table. I have separate spaces for the book, the plant and the work. Start with the title page. Whose account am I holding?|回到我的茶桌了。书、植株、工艺，各有一处签位。先看看扉页。我手里这本是谁写的？",
    "Book · title page   |书 · 扉页",
    [
      act(
        "collector",
        "File the book under Robert Fortune, author|把书归在“作者：罗伯特·福琼”名下",
        "assamPlantCredit",
        { set: { bookCredit: "fortune", sampleFace: "book" } },
      ),
      act("onlyCollector", "Put only the collector’s name on the whole sample|整份茶样只写收藏人", "assamOneName", {
        set: { bookCredit: "fortune", sampleFace: "collector" },
      }),
    ],
    handoff("bookEvidence", "1852 title page|1852年扉页"),
  );
  parlor(
    "assamOneName",
    "Hostess|女主人",
    "We know who published his journey. But whose hands turned the leaves in that pan? Can you give our guests something we can actually point to?|游记是哪位先生出的，我们知道。可那一锅到底是谁炒的？有没有什么凭据能指给客人看？",
    "Sample label · collector only|茶样签 · 暂时只有收藏人",
    [act("unpin", "Unpin the single name and open two more spaces|取下单人签，另腾出两格", "assamPlantCredit")],
  );
  parlor(
    "assamPlantCredit",
    keeper,
    "This 1838 slip came with the Assam record. The 1848 sheet is a commission. What belongs with the local plant?|这张1838年的单子出自阿萨姆运茶记录。1848年那张是委托书。要给本地茶树配哪张？",
    "Plant · Assam   |植株 · 阿萨姆",
    [
      act(
        "local",
        "Pin local growers’ knowledge beside the 1838 shipment|把种茶人的本地知识和1838年运货单钉在一起",
        "assamCraftCredit",
        { set: { plantCredit: "assam", sampleFace: "plant" } },
      ),
      act("toolsOnly", "Pin the 1848 commission to the local plant|把1848年委托书钉给本地茶树", "assamPlantWrong"),
    ],
    handoff("plantEvidence", "Assam plant card|阿萨姆茶树卡"),
  );
  parlor(
    "assamPlantWrong",
    keeper,
    "That explains why the Company sent him to China. The Assam shipment had already gone. Keep that earlier slip with the plant.|委托书能说明公司为什么派他赴华。阿萨姆的茶那时早就运走了。把更早的那张跟茶树放一起吧。",
    "The 1838 slip remains on the table.|1838年的运货单还在桌上。",
    [
      act("correct", "Clip the 1838 record to local knowledge|把1838年的单子和本地知识夹在一起", "assamCraftCredit", {
        set: { plantCredit: "assam", sampleFace: "plant" },
      }),
    ],
  );
  parlor(
    "assamCraftCredit",
    keeper,
    "We can credit the skill even where the papers give no maker's name. How shall I introduce the sample?|这些纸上没留下师傅的姓名，手艺的来处还是能说的。这份样茶让我怎么介绍？",
    "Craft · maker’s judgment at the pan   |工艺 · 师傅在锅边判断火候",
    [
      act("makers", "Credit the Chinese tea makers who taught the craft|给传授工艺的中国制茶师傅署名", "assamMounted", {
        set: { craftCredit: "makers", sampleFace: "craft" },
      }),
      act("unknown", "Mark the individual maker’s name unrecorded|注明制茶人的个人姓名未载", "assamMounted", {
        set: { craftCredit: "unrecorded", sampleFace: "craft" },
      }),
    ],
    handoff("craftEvidence", "Craft attribution card|工艺署名卡"),
  );
  const sampleEN = (m) =>
    m.craftCredit === "unrecorded"
      ? "Assam growers knew local tea before Fortune’s 1848 commission.\nChinese tea makers shared the craft. This maker’s name is unrecorded."
      : "Assam growers knew local tea before Fortune’s 1848 commission.\nChinese tea makers carried their craft to British India.";
  const sampleZH = (m) =>
    m.craftCredit === "unrecorded"
      ? "福琼1848年受委托以前，阿萨姆种茶人已认识本地茶。\n中国制茶师传授工艺，此份茶样的制作者姓名未载。"
      : "福琼1848年受委托以前，阿萨姆种茶人已认识本地茶。\n中国制茶师把工艺带到了英属印度。";
  parlor(
    "assamMounted",
    "Hostess|女主人",
    "I'll turn your label towards the guests. They can read the book title on its own cover. This little space is for the people who knew the leaf.|我把你写的签转向客人。书的名字，他们自己在封面上就看得见。这一点位置，留给认得茶叶的人。",
    (m) => [sampleEN(m), sampleZH(m)],
    [
      act("mount", "Slide my two-line label under the tea sample|把这两行说明塞进茶样签框", "londonTable", {
        set: { assamDone: true, sampleEN, sampleZH },
        add: "attributedTeaSample",
      }),
      act("revise", "Turn the attribution card over and revise|把署名卡翻过来，改一改", "assamCraftCredit"),
    ],
  );

  const draftOf = (m, lang) => String(m[lang === "zh" ? "shelfChinese" : "shelfEnglish"] || "");
  // A visitor can also deliberately bring a proposed claim to the partner. The
  // recognizer only flags common affirmative per-cup drafts, leaving questions
  // and explicit statements of uncertainty available to print unchanged.
  function promisesRoyalty(text) {
    const s = String(text).toLowerCase();
    if (
      /[?？]|\b(no|not|never|whether|unknown|unproven|cannot|doesn.t)\b|并非|尚|未|没有|不能|不代表|不保证|不分成|不等于/u.test(
        s,
      )
    )
      return false;
    return (
      (/\b(each|every|per)\s+(?:sold\s+)?cup\b/u.test(s) &&
        /\b(pay\w*|earn\w*|share|royalt\w*|receiv\w*|money|gets?)\b/u.test(s)) ||
      (/每.{0,5}[杯]/u.test(s) && /钱|收入|分成|报酬|提成|款|补贴|版税/u.test(s))
    );
  }
  const draftLanguage = (m) => (m.shelfTextLang === "zh" ? "zh" : "en");
  const writeBeat = (m) => (draftLanguage(m) === "zh" ? "originWriteZH" : "originWriteEN");
  const exactCopy = (m) => String(m.shelfText || "");
  const draftCaption = (m) => [exactCopy(m), exactCopy(m)];
  const printed = (m) => String(m.printedLabel || m.shelfText || "");

  beat(
    "originArrival",
    "origin",
    "wide",
    customer,
    "I meant to buy the same bag again. I know the lantern on the front. What did the other side say?|我想再买上次那袋。正面的灯笼我认得，背面写的是什么来着？",
    "Roaster’s counter · present day|烘焙商柜台 · 当代",
    [
      act("askCustomer", "Hold up the front for the customer to read|把袋子正面举给客人看", "originCustomer", {
        set: { originFirst: "customer", bagFace: "front" },
      }),
      act("listenFirst", "Play the partner’s message with subtitles|听合作方留言，看同步文字", "originVoice", {
        set: { originFirst: "partner", voiceHeard: true },
      }),
    ],
  );
  coffee(
    "originCustomer",
    customer,
    "Lantern Coffee, that's it. Only the roaster's name faces me. Is there anything on the fold?|对，是灯笼咖啡。朝我这面只看得见烘焙商。折边上还有字吗？",
    "Front of bag · LANTERN COFFEE|豆袋正面 · 灯笼咖啡",
    [
      act("flip", "Turn the fold toward the light|把折边翻到亮处", "originBack", {
        set: { bagFace: "back", customerHeard: true },
        add: "bagOrigin",
      }),
    ],
  );
  coffee(
    "originBack",
    buyer,
    "Yirgacheffe, Ethiopia. There it is, tucked into the seam. My job is to make a label someone can read from the other side of the shelf.|耶加雪菲，埃塞俄比亚。在这里，藏在折边里。我的差事，是让隔着货架的人也能看清这张签。",
    "Bag seam · Yirgacheffe, Ethiopia|折边 · 埃塞俄比亚，耶加雪菲",
    [
      act("message", "Set the bag down and replay the partner’s message|放下袋子，播放合作方留言", "originVoice", {
        set: { voiceHeard: true },
      }),
      act("papers", "Open the licensing file|翻开名称许可资料", "originDocuments", {
        when: (m) => m.voiceHeard,
      }),
    ],
  );
  coffee(
    "originVoice",
    partner,
    "Try saying Yirgacheffe before you name the shop. If our name stays in that fold, how will the next customer ask for us? Pin my sample beside yours.|你先说一遍“耶加雪菲”，再报店名试试。产地老在折边里，下个客人怎么点我们的豆？把我这张样签钉在你的旁边。",
    "Partner’s recorded message · reconstructed, captioned|合作方留言 · 教学重构，附文字",
    [
      act("compare", "Pin the origin sample beside the folded bag|把产地样签钉在豆袋折边旁", "originBack", {
        when: (m) => m.bagFace !== "back",
        set: { bagFace: "back" },
        add: "bagOrigin",
      }),
      act("files", "Lay the partner’s sample beside the license|把合作方样签放在许可摘要旁", "originDocuments", {
        when: (m) => m.bagFace === "back",
      }),
      act("replay", "Replay the message|重放留言", "originVoice", { set: { voiceHeard: true } }),
    ],
  );
  coffee(
    "originDocuments",
    partner,
    "Harrar, Sidamo, Yirgacheffe. Ethiopia wanted these names recognized where the coffee was sold. Which of these papers would you show the buyer?|哈拉尔、西达莫、耶加雪菲。埃方想让这些名字在卖咖啡的地方也得到承认。你要给采购员看哪份材料？",
    "Negotiating table · WIPO report, 2007 · reconstructed papers|协商桌 · 2007年世界知识产权组织报道 · 单据为重构",
    [
      act("license", "Hand over the name agreement|递出名称协议摘要", "originAgreement", {
        set: { originPaper: "agreement" },
        add: "ethiopianNames",
      }),
      act("receipt", "Hand over the retail receipt|递出只写零售价的单据", "originReceipt", {
        set: { originPaper: "receipt" },
        add: "retailPrice",
      }),
    ],
  );
  coffee(
    "originReceipt",
    buyer,
    "This only tells me the shop price. Where is the grower's share? I can't work it out from a shelf receipt. Pass the agreement over and let's see what it actually covers.|这张只写着零售价。农户拿多少呢？单靠货架上的价码算不出来。把那份协议递给我，我们看看上面写的究竟是什么。",
    "Retail price · no record of a grower’s income|零售价 · 未记录农户收入",
    [
      act("exchange", "Replace the receipt with the name agreement|把零售价单换成名称协议", "originAgreement", {
        set: { originPaper: "agreement" },
        add: "ethiopianNames",
      }),
    ],
  );
  coffee(
    "originAgreement",
    partner,
    "In 2007 Starbucks acknowledged Ethiopia’s rights to these three names. Distributors could join a voluntary, royalty-free licensing network. Keep the agreement beside the price tag while you write.|2007年，星巴克承认埃方对这三个名称的权利。经销商可自愿参加免许可费的授权网络。写签时，把协议和价签分开放在眼前。",
    "Name rights and licensing · export prices and household income require separate evidence|名称权利与许可 · 出口价格、农户收入各需另外举证",
    [
      act("draft", "Unfold a new label and choose a writing language|展开空白签，选书写语言", "originLanguage", {
        set: { agreementRead: true },
        add: "royaltyFreeLicense",
      }),
      act("perCup", "Try the line “Each cup pays the grower”|试写一句“每售一杯，农户就能分钱”", "originClaim", {
        set: { agreementRead: true, challengedIncome: true },
        add: "royaltyFreeLicense",
      }),
    ],
  );
  coffee(
    "originClaim",
    partner,
    "Show me the line that promises a payment per cup. The license concerns who may use the names. A sales receipt can't tell you what reached one household either. Could you mark that part for follow-up?|哪一行写着每卖一杯就给农户一笔钱？这份许可谈的是名称如何使用。零售价也推不出哪家农户实际到手多少。把这段留作待查，好吗？",
    "No per-cup payment clause · farm income remains a separate question|无逐杯付款条款 · 农户收入仍须另查",
    [
      act(
        "amend",
        "Return to my draft with the agreement open|摊开协议，回去改签",
        (m) => (m.shelfText ? writeBeat(m) : "originLanguage"),
        { set: { incomeCorrection: true } },
      ),
      act("followup", "Clip an income question to my notebook|把收入问题另夹进手记", "originLanguage", {
        set: { incomeQuestion: true, incomeCorrection: true },
        add: "incomeNeedsEvidence",
      }),
    ],
  );
  coffee(
    "originLanguage",
    buyer,
    "You'll be able to read it from the aisle in a moment. Which strip would you like to print? We can keep a draft in each language.|待会儿咱们还要退到过道上试读。你想印哪一条？中英文的草稿可以各留一份。",
    "Label press · two writing slips|印签台 · 两张草签",
    [
      act("english", "Write an English label|写英文签", "originWriteEN"),
      act("chinese", "Write a Chinese label|写中文签", "originWriteZH"),
    ],
  );
  for (const [lang, key, id] of [
    ["en", "shelfEnglish", "originWriteEN"],
    ["zh", "shelfChinese", "originWriteZH"],
  ]) {
    const drafted = (m) => draftOf(m, lang);
    const example =
      lang === "en" ? "Yirgacheffe, Ethiopia — roasted by Lantern Coffee" : "埃塞俄比亚耶加雪菲，灯笼咖啡烘焙";
    coffee(
      id,
      buyer,
      "Write exactly what you want a shopper to see. I’ll keep your spelling and the language of this slip.|你想让客人读到什么，就照样写下来。你写的用词和这一张的书写语言都会留下。",
      lang === "en" ? "English print slip|英文印签" : "Chinese print slip|中文印签",
      [
        act(
          "proof",
          "Take my draft to the stamp table|把草稿放上印签台",
          (m) => (!drafted(m).trim() ? "originBlank" : promisesRoyalty(drafted(m)) ? "originClaim" : "originCredit"),
          {
            set: {
              shelfText: drafted,
              shelfTextLang: lang,
              challengedIncome: (m) => Boolean(m.challengedIncome || promisesRoyalty(drafted(m))),
            },
          },
        ),
        act("example", "Set the origin sample in the press|用产地样签排一个底稿", id, {
          set: { [key]: example },
        }),
        act(
          "otherSlip",
          "Set this draft aside and open the other language|留好草稿，打开另一种语言",
          lang === "en" ? "originWriteZH" : "originWriteEN",
        ),
      ],
      {
        type: "text",
        key,
        label: lang === "en" ? "My English label|我的英文签" : "My Chinese label|我的中文签",
        max: 100,
      },
    );
  }
  coffee(
    "originBlank",
    buyer,
    "The strip came out blank. The shopper would still have to guess. Put down a few words, or use the partner's sample as a starting point.|印出来还是空的，客人还得猜。写几个字吧，也可以用合作方那张样签做底稿。",
    "Uninked proof|空白校样",
    [act("write", "Return the slip to the press|把签放回印台", writeBeat)],
  );
  coffee(
    "originCredit", partner,
    (m) => m.ticketCompared && m.orderCompared
      ? "The grower region is recorded on the cloth sample. Lantern signed the roasting order. Which credit goes on the proof first?|布样袋记着产地，烘焙订单由灯笼咖啡署名。校样上先盖哪一枚印？"
      : m.ticketCompared ? "Yirgacheffe, Ethiopia. Now check who signed the shop order.|系签写着埃塞俄比亚耶加雪菲。再看看店里的订单由谁署名。"
      : m.orderCompared ? "Lantern signed the roasting order. What place does the sample name?|灯笼咖啡在烘焙订单上署了名。样品上写的产地是哪里？"
      : "Read the tied sample ticket and the signature on the order. We have to account for both names before inking the proof.|先读样袋系签，再看订单署名。把两个名字的来历核清楚，才能给校样落印。",
    "Sample ticket · signed roasting order · educational reconstruction|样品系签 · 已署名的烘焙订单 · 教学重构",
    [
      act("readTicket","Read the ticket tied to the cloth sample|读布样袋上系着的产地签","originCredit",{when:m=>!m.ticketCompared,set:{ticketCompared:true}}),
      act("readOrder","Check the roaster’s signature on the order|核对订单上的烘焙商署名","originCredit",{when:m=>!m.orderCompared,set:{orderCompared:true}}),
      act("originDie","Stamp the sample origin first|按样品系签盖产地印","originFold",{when:m=>m.ticketCompared&&m.orderCompared,set:{printCredit:"origin"}}),
      act("shopDie","Stamp the roaster’s credit first|按订单署名盖烘焙商印","originFold",{when:m=>m.ticketCompared&&m.orderCompared,set:{printCredit:"roaster"}})
    ],
  );
  coffee(
    "originFold",
    partner,
    "I'll hold the bag while you turn the proof. The front catches the eye. A side label leaves room for the roaster’s name. Try it at shelf distance before you settle on a side.|我来扶袋子，你试摆这张校样。放正面一眼就看得到，放侧面就给烘焙商留了位置。摆好了，退到货架外看看。",
    draftCaption,
    [
      act("front", "Press my label onto the front|把我的签压在袋子正面", "originShelf", {
        set: { labelSide: "front", bagFace: "front", labelText: exactCopy },
      }),
      act("side", "Fold my label onto the side seam|把我的签折到侧边", "originShelf", {
        set: { labelSide: "back", bagFace: "front", labelText: exactCopy },
      }),
    ],
    handoff("labelProof", "My printed proof|我的印签校样"),
  );
  coffee(
    "originShelf",
    buyer,
    (m) =>
      m.labelSide === "front"
        ? "I can read your line from here. The customer's coming back. Shall we leave the bag facing this way?|站在这儿能读到你那行字。那位客人又来了，就让袋子这样朝外吗？"
        : "From the aisle I still see the shop name. Your line is on the fold. Want to leave it there and hear how the customer orders?|从过道看过去，我先看见的还是店名。你的签在折边上。要留在这儿，听听客人会怎么点吗？",
    (m) => (m.labelSide === "front" ? draftCaption(m) : "Facing the aisle · Lantern Coffee|朝向过道 · 灯笼咖啡"),
    [
      act("sell", "Ask the customer to order again|请客人再点一次", "originOrder", {
        set: { printedLabel: exactCopy, printedLabelLang: draftLanguage, originDone: true, coffee: "origin" },
        add: "printedOriginLabel",
      }),
      act("move", "Take it down and move the label|取下袋子，换一面贴签", "originFold"),
      act("edit", "Return to the press and change my words|回印台改字", writeBeat),
    ],
  );
  coffee(
    "originOrder",
    customer,
    (m) =>
      m.labelSide === "front"
        ? [
            `“${printed(m)}.” ${m.printCredit==='origin'?'Yirgacheffe is named on the origin stamp.':m.printCredit==='roaster'?'Lantern signed as roaster.':''} That one, please.`,
            `“${printed(m)}。”${m.printCredit==='origin'?'这枚印把耶加雪菲标作产地。':m.printCredit==='roaster'?'灯笼在印上署的是烘焙商。':''}我要这一袋。`,
          ]
        : "The one from Lantern Coffee, please. Wait—there's more writing round the side. Would you turn it towards me?|我要灯笼咖啡那袋。等等，侧边还有字。能转过来让我看看吗？",
    (m) =>
      m.labelSide === "front" ? [printed(m), printed(m)] : "Roaster’s name faces the customer.|烘焙商的名字朝着客人。",
    [
      act("turnBag", "Turn the printed side toward the customer|把印签那一面转给客人", "originOrderSide", {
        when: (m) => m.labelSide === "back",
        set: { bagFace: "back" },
      }),
      act("take", "Keep a copy and return to the counter|留一份签，回到柜台", "coffeeFork", {
        when: (m) => m.labelSide === "front",
      }),
      act("light", "Take my copy to the light table|把我印的签带到分子灯台", "chemArrival", {
        when: (m) => m.labelSide === "front",
      }),
    ],
  );
  coffee(
    "originOrderSide",
    customer,
    (m) => [
      `Now I can read it. “${printed(m)}.” ${m.printCredit==='origin'?'The origin stamp names Yirgacheffe.':m.printCredit==='roaster'?'Lantern signed as roaster.':''} May I have that bag?`,
      `现在看见了。“${printed(m)}。”${m.printCredit==='origin'?'产地印上是耶加雪菲。':m.printCredit==='roaster'?'印上署的是灯笼烘焙。':''}请给我这一袋。`,
    ],
    (m) => [printed(m), printed(m)],
    [
      act("take", "Keep a copy and return to the counter|留一份签，回到柜台", "coffeeFork"),
      act("light", "Take my copy to the light table|把我印的签带到分子灯台", "chemArrival"),
    ],
  );
  return s;
})();
