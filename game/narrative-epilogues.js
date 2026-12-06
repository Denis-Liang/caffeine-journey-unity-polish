"use strict";
// Each dossier credits the particular evidence used for its account.
// Source titles and English/Chinese reading instructions are authored for the game.
const CaffeineEpilogues = (() => {
  const read = (key, title, locator, url) => ({ key, title, locator, url });
  const entry = (title, place, hook, record, reading, reconstruction, question, sources) => ({
    title, place, hook, record, reading, reconstruction, question, sources,
  });
  return {
    dossiers: {
      brew: entry(
        "From a basket to a cup|从一篮鲜叶到一杯茶",
        "Jiangnan · late Ming, with an eighth-century opening|江南 · 明末，序幕引自八世纪",
        "You turned damp leaves in a pan, then tasted an infusion. The making of tea and the making of a cup are two different transformations.|你将带着水汽的鲜叶翻炒，又品尝了冲泡后的茶汤。把鲜叶制成茶，与把茶泡成一杯水，是两件不同的事。",
        [
          "Lu Yu's Classic of Tea opens by placing the tea tree in the south. The game then moves forward by centuries. In the late Ming Cha shu, Xu Cishu describes turning fresh leaves in a heated pan, drying them in a basket and letting them cool. His brewing chapter describes adding tea to water, waiting briefly, decanting and returning the liquor. These are records of particular practices, not instructions common to all periods and regions.|陆羽《茶经》开篇写茶出于南方；游戏随即跨过几个世纪。明末许次纾《茶疏》写到将鲜叶在热锅中翻炒，转入笼中燥焙，冷却后再贮藏；烹点一节还写了先注水后下茶、稍候、分汤再回注。它们记下的是特定做法，不是历朝各地通行的规矩。",
          "Infusion moves water-soluble compounds into the cup, including caffeine and some polyphenols. Brewing conditions affect how much transfers. Some tea polyphenols interact with proteins in saliva and help give tea its astringency. Colour, bitterness and the dry feeling in your mouth are different clues; none reads out the caffeine concentration on its own.|浸泡使咖啡因、部分茶多酚等能溶于水的物质进入茶汤，冲泡条件会影响浸出的量。一些多酚会和唾液蛋白相互作用，形成茶的涩感。汤色、苦味和口腔收敛感是三种不同的线索，单凭任何一种都不能读出咖啡因浓度。",
        ],
        "The same chemical compound can be present across different preparations. A household or merchant is still choosing a way to work, steep and serve it.|不同做法可以保留同一种化合物，但人们仍要选择怎么制、怎么泡、怎么待客。",
        "The worker A-He, the scorched pinch and the repaired cloth are invented. The coloured cups are visual comparisons, not a calibrated chemical experiment or a reconstruction of the taste of a historical brew.|阿禾、被炒焦的一撮茶和补过的布是创作；样杯用来比较外观，不是经过标定的化学实验，也不能还原古代茶汤的味道。",
        "What can you learn from a cup's colour, and what would you need to measure in a laboratory?|茶汤颜色能告诉你什么？哪些问题需要进实验室测量？",
        [
          read("lu", "Lu Yu, The Classic of Tea|陆羽《茶经》", "Start with Origin, the first chapter. Compare its time and purpose with Xu's later account.|读第一篇《一之源》，再与许次纾所处的时代及写作目的对照。"),
          read("xu", "Xu Cishu, Cha shu|许次纾《茶疏》", "Read Pan-firing and Brewing. The shorter IHNS text and the AICtea transcription differ in the wording of one phrase.|读《炒茶》《烹点》；中科院自然科学史所录本与 AICtea 录本有一处用词长短差异。"),
          read("infusion", "Astill and colleagues, tea infusions|Astill 等，茶汤浸提研究", "See the abstract for how tea and preparation variables change caffeine and polyphenol contents.|看摘要中茶叶与冲泡条件如何影响咖啡因和茶多酚含量。"),
          read("taste", "Xu and colleagues, astringency|Xu 等，茶汤涩感研究", "Read the abstract and Methods for a study of EGCG and mucin mixtures.|读摘要和方法，留意研究讨论的是 EGCG 与黏蛋白的混合体系。"),
        ],
      ),
      kyoto: entry(
        "Who gets the next bowl?|下一碗茶递给谁？",
        "Kyoto · eighteenth century|京都 · 十八世纪",
        "Holding a load, shifting a stool or passing a bowl changes who can stop for tea. The social meaning of the cup is not in the leaf alone.|扶一下担子、挪一张凳子、递出一碗茶，都能改变谁可以停下来喝茶。茶的社会意义不只在茶叶里。",
        [
          "Baisaō (1675–1763), remembered as the Old Tea Seller, carried tea utensils and prepared tea for passersby in Kyoto. Edo-period readers also encountered Chinese tea books in print and used them selectively. Xu Cishu's Cha shu was among the works that circulated in Japan.|卖茶翁（1675–1763）曾携茶具在京都为路人煎茶。江户时期的日本读者也通过出版物接触中国茶书，有选择地吸收其中做法。许次纾《茶疏》是传至日本的著作之一。",
          "The travelling text and the roadside practice are different pieces of evidence. A translated or republished book can show circulation; it does not tell us who sat at a particular stall or exactly how every bowl was prepared. A 1757 inscription on Itō Jakuchū's portrait can anchor the historical person, not the game encounter.|茶书流传与街头茶事是两条不同的证据。翻译或重印证明书籍传播，不能据此知道某个摊位坐过谁、每碗茶如何冲泡。伊藤若冲所绘卖茶翁像有本人 1757 年的题记，可用来认识其人，不能用来证明游戏中的相遇。",
        ],
        "Borrowing a practice leaves room for choices about where it happens, who is welcome and what it means to be a guest. That is adaptation, not simply a duplicate of a Ming tea room.|借用一种茶事，并不妨碍人们重新选择地点、接待对象与做客的方式。这是改造，不是复制一间明代茶室。",
        "The damp manuscript and the people at the stall are imagined. The vendor scene is inspired by Baisaō; the particular bowl you passed does not come from a surviving eyewitness record.|湿书稿与摊位旁的人都是创作。卖茶场景借鉴卖茶翁；你递出的这碗茶，未见于具体的目击记录。",
        "If you know a book travelled, what other evidence would show how readers made the practice their own?|只知道一本书传到了异地，还需要什么证据才能说明当地人怎样把它变成自己的做法？",
        [
          read("baisao", "Tea in the historical context of East Asia|东亚历史中的茶", "Read section B for Baisaō and Edo-period tea practices.|读 B 节，关注卖茶翁与江户时期的茶事。"),
          read("sencha", "Zanini, Chinese tea books in Japan|Zanini，中国茶书在日本", "The conclusion discusses the circulation and selective reception of Cha shu.|读结论中《茶疏》的流传及选择性吸收。"),
          read(null, "Kyoto museum checklist · portrait and brazier|京都博物馆展品清单 · 肖像与茶炉", "Items 47 and 48. The brazier is a period comparison, not identified as Baisaō's own utensil.|第 47、48 项。茶炉是时代参照，并未标为卖茶翁本人所用。", "https://www.momak.go.jp/wp-content/uploads/sites/2/2022/03/446_list_en.pdf#page=3"),
        ],
      ),
      london: entry(
        "What a tea table can hide|茶桌上看不见的事",
        "London · nineteenth-century household|伦敦 · 十九世纪的家庭茶桌",
        "You may have served tea, lifted a caddy lid or unfolded an invoice. Each object answers a different question about the very same table.|你可能递过茶、掀过茶罐盖，也可能展开过货单。它们谈的是同一张桌子，却回答不同的问题。",
        [
          "Afternoon tea became a social occasion in privileged British households during the nineteenth century. Serving tea and making room for a guest were part of the encounter. A surviving enamel caddy made in South Staffordshire around 1765–70 carries the word green; it shows that British manufacturers marked tea categories on serving objects before the period of the game's household.|十九世纪，下午茶成为英国富裕家庭的一种社交活动。递茶、为来客留座，都是这个场合的一部分。一件约 1765 至 1770 年制于南斯塔福德郡、带有 green 字样的珐琅茶罐，说明在游戏设定的家庭时代之前，英国制造者已在器物上标出茶类。",
          "A caddy documents a particular object's design. A household custom and a record of long-distance trade require different evidence. The London room uses one table to let you read both, without asserting that this particular caddy, letter or invoice ever stood together.|茶罐能证明一件器物的设计；家庭习俗与远距离贸易则需要不同证据。游戏用一张桌子把两类材料摆在面前，但没有证据表明这些器物、信件与账单真实同桌出现过。",
        ],
        "Tea became a local habit without ceasing to be a traded commodity. Comfort at the table and conflict along the supply chain can be true at the same time.|茶成了本地习惯，却并未停止作为远方运来的货物。桌边的从容与贸易途中发生的冲突可以同时是真的。",
        "The host, parliamentarian, merchant and domestic worker are composite characters. The room is set in 1853. Documents about 1773 or 1839 are earlier records consulted from there, not events of the same afternoon.|女主人、议员、商人与管家都是合成人物。茶室设在 1853 年；1773 年或 1839 年的文件属于在这里翻看的旧事，并非同一下午发生的事件。",
        "If a museum had room for one more object beside the caddy, would you choose a household invitation, a freight invoice or a customs record? What would it add?|展柜若只能在茶罐旁再摆一件，你会选茶会邀请函、货运单还是海关文书？它能补上什么？",
        [
          read("afternoon", "Historic England, afternoon tea|英国历史遗产机构，下午茶习俗", "Read the section on how the nineteenth-century custom became a social occasion.|读十九世纪下午茶如何成为社交场合的部分。"),
          read("caddy", "Metropolitan Museum of Art, enamel caddy|大都会艺术博物馆，珐琅茶罐", "Object 2023.441.87a,b. Inspect the maker region, date range and wording on the object.|藏品 2023.441.87a,b；比较制作地、年代与器物本身的字样。"),
        ],
      ),
      boston: entry(
        "The paper that came back|被退回的纸",
        "Boston · 14–16 December 1773, and the 1774 port closure|波士顿 · 1773 年 12 月 14–16 日及 1774 年封港",
        "The paper coming back without permission matters as much as the tea going into the harbour. People tried a legal route before the destruction of the cargo.|茶被倒入港中之前，人们先试过依法退运。那张没有得到许可就被退回的纸，和倾茶本身一样重要。",
        [
          "On 14 December the meeting asked Dartmouth owner Francis Rotch to seek permission to return the tea. By the morning of 16 December he had failed to obtain clearance from Customs. The Naval Office also refused a pass. Rotch went to Governor Thomas Hutchinson at Milton. Hutchinson said he would not issue a pass while the ship lacked regular clearance. Rotch reported back to Old South Meeting House after dark; protesters destroyed the tea that evening.|12 月 14 日，集会要求“达特茅斯号”船主弗朗西斯·罗奇申请把茶运回。到 16 日上午，罗奇已未能取得海关清关文件。海务部门也没有签发通行许可。罗奇于是赴米尔顿见总督托马斯·哈钦森；总督表示，在船未正常清关前不会发放通行许可。入夜后罗奇返回老南会堂报告结果；当天晚上，抗议者毁掉了茶货。",
          "The Boston Gazette and Hutchinson both record the refusals, but describe the protest differently. An earlier leaflet directed at Boston tradespeople argued that the company’s tea would cost less. That is a claim made in the debate, not evidence that every tradesperson agreed or that the price was actually paid.|《波士顿公报》和哈钦森都记下了拒绝放行，但他们对抗议的描述不同。一张更早发给当地手工业者和商贩的传单主张，东印度公司的茶会卖得更便宜。这是争论中的一种说法，不能证明所有商贩都赞同，也不能证明后来真按这个价格成交。",
          "Hutchinson wrote his report to Lord Dartmouth on 17 December, the day after the protest. It records his account of the refusals, not the thoughts of every person in the hall. The Boston Port Act restricted loading and unloading from 1 June 1774. The fighting at Lexington and Concord began on 19 April 1775; neither later event was happening as Rotch walked back.|哈钦森在抗议次日，即 12 月 17 日，给达特茅斯勋爵写了报告。这是总督对拒绝经过的叙述，不代表会堂所有人的想法。《波士顿港口法》从 1774 年 6 月 1 日起限制港内装卸；莱克星顿与康科德战斗发生在 1775 年 4 月 19 日。这些后来的事，并不与罗奇步行返回会堂同时发生。",
        ],
        "Cheaper tea and opposition to the Tea Act could coexist. Price was one question; the retained tax, who could impose it, and the East India Company's privileged position were others. People could care about more than one of those at once.|茶可以更便宜，人也可以同时反对《茶叶法》。价格是一件事；保留的茶税、谁有权征税，以及东印度公司的销售优势，是另外几件事。人们可以同时在意这些问题。",
        "Your folded record, the clerk's wording and the London characters' reactions were written for the game. The record is not a facsimile or an authentic letter handed to you in 1773. The worker and customer are composites; the claims about lost work are an interpretation of the port restrictions, not an identified individual's receipts.|你折起的拒行记录、书记员的话和伦敦人物的反应，都为游戏所写。手里的纸不是档案影印件，也不是 1773 年交到你手上的真信。工人和顾客是合成人物；港口工作受影响是从封港规定推出的结果，不是某一名工人的真实账单。",
        "The governor's own report explains his decision. What would you add to explain why a dock worker, a tea buyer or a protest organiser understood that decision differently?|总督自己的报告能解释他为什么拒发许可。若要理解码头工、买茶人或抗议组织者为何有不同看法，你会再找什么资料？",
        [
          read("govReport", "Hutchinson's 17 December report|哈钦森 12 月 17 日报告", "Letter 1200, CO 5/763, fols. 23–24. Compare his first-person account with archival source 5b.|第 1200 号信，CO 5/763，第 23–24 叶。对照档案汇编材料 5b。"),
          read("bostonArchive", "UK National Archives, documents from 1773–74|英国国家档案馆，1773–74 年材料", "Source 5b on printed p. 28 (CO 5/160) describes the attempted departure; source 7 on p. 36 records the port restrictions. Sources 3 and 4 offer contrasting accounts.|印刷第 28 页材料 5b（CO 5/160）叙述退运尝试；第 36 页材料 7 见封港条文。材料 3、4 提供可对读的叙事。"),
          read(null, "Boston Gazette · 20 December 1773|《波士顿公报》· 1773 年 12 月 20 日", "Compare the refusals and the newspaper’s view of the people who destroyed the tea with Hutchinson’s letter.|对照总督书信，看看哪些拒绝双方都提到，以及报纸如何评价毁茶的人。", "https://www.battlefields.org/learn/primary-sources/boston-tea-party-reported-boston-gazette"),
          read(null, "Handbill to Boston tradespeople · 3 November 1773|致波士顿手工业者及商贩的传单 · 1773 年 11 月 3 日", "Read the opening price argument and note whom the author addresses. Library of Congress, rbpe.03702200.|读开篇的价格主张，并留意传单写给谁。美国国会图书馆藏，rbpe.03702200。", "https://www.loc.gov/resource/rbpe.03702200/"),
          read("boston", "US National Park Service timeline|美国国家公园管理局时间线", "Read the 14 and 16 December sections. Its hour-by-hour sequence is a modern synthesis of records.|读 12 月 14 日与 16 日各段。按小时叙述是现代机构综合史料的重构。"),
          read(null, "Currier's 1846 print|柯里尔 1846 年版画", "Library of Congress, item 91795889. Read the print as later public memory, not eyewitness evidence from 1773.|美国国会图书馆 91795889 号。它是后人的公共记忆，不是 1773 年的现场图像。", "https://www.loc.gov/item/91795889/"),
        ],
      ),
      canton: entry(
        "The other side of the tea invoice|茶叶货单的另一面",
        "Guangzhou, British India and Britain · nineteenth century|广州、英属印度与英国 · 十九世纪",
        "The tea invoice, auction slip and cargo paper look like three copies of one business. In fact they involve different decisions and different people.|购茶货单、拍卖凭据、走私货单看起来像一桩生意的三张纸，实际牵涉不同的人和不同的决定。",
        [
          "British purchases of Chinese tea required payment; silver was important in the trade. Opium produced in British India was auctioned under the East India Company's system and private traders smuggled it into China. These businesses were connected, but the auction, illicit import and later British decision to send military forces were not one transaction.|英商在中国买茶需要支付货款，白银在贸易中十分重要。英属印度生产的鸦片在东印度公司的体系下拍卖，私人商人再将其走私入境。这些生意彼此关联，但拍卖、非法输入以及后来英国决定出兵，并不是同一项交易。",
          "In 1839 Lin Zexu pressed foreign traders to surrender opium and argued against the harm caused by the trade. Britain sent forces, and the First Opium War ended with the Treaty of Nanking in 1842. The treaty was a political settlement imposed after war, not an ordinary change to a tea receipt.|1839 年，林则徐要求外商交出鸦片，并从其造成的伤害出发反对鸦片贸易。英国出兵，第一次鸦片战争以 1842 年《南京条约》告终。这份条约是战争后形成的政治安排，不是茶叶账单上一项普通的变更。",
        ],
        "Tea demand helps explain the commercial setting; it does not make opium sales or war inevitable. Identifying separate decisions keeps the people responsible for each visible.|茶叶需求帮助解释商业背景，却不意味着鸦片销售或战争必然发生。把决定一一分开，才能看见每一步由谁作出。",
        "The documents on your desk simplify several archives. The clerk and their family's account are imagined; your choice to ask for a voice or leave a gap is not proof that a named historical individual said those words.|桌面纸张综合并简化了不同史料。书办和其家人经历属于创作；你选择询问或保留空白，不意味着确有某个具名历史人物说过这些话。",
        "When somebody says a cheap cup caused a war, which two or three decisions have disappeared from that sentence?|如果有人说“一杯便宜茶引发一场战争”，这句话省略了哪两三个决定？",
        [
          read("trade", "MIT Visualizing Cultures, trade and conflict|MIT 图像史，贸易与冲突", "Read the passages on Indian auctions, intermediaries and the silver trade separately.|分别读印度拍卖、中间商与白银贸易各段。"),
          read("lin", "Lin Zexu in the primary-source teaching collection|原始材料教学集中的林则徐", "Read the Lin text beside its introduction; ask who he was addressing and what he wanted them to do.|结合导读读林则徐文书；留意他在对谁说话、希望对方做什么。"),
          read("war", "National Army Museum, the First China War|英国国家陆军博物馆，第一次鸦片战争", "Check the conflict dates and the terms described after the 1842 treaty.|核对战争年代与 1842 年条约后的变化。"),
        ],
      ),
      assam: entry(
        "Who gets named on the label?|谁的名字写上茶样签？",
        "Assam and Chinese tea districts · 1838–1852|阿萨姆与中国茶区 · 1838–1852 年",
        "You set a shipment beside a later commission, then decided which names belonged on the sample. The order of those records changes who looks like the beginning of the story.|你把一次茶叶启运和一项较晚的委托并排，再决定茶样签该写上谁。资料的先后顺序，会改变谁被看成故事的开端。",
        [
          "Assamese tea was shipped to London in 1838, before the East India Company's 1848 commission that took Robert Fortune into Chinese tea districts. Fortune collected plants and engaged Chinese tea makers. Those activities did not bring the first tea or the first tea knowledge to Assam. Research documents how colonial institutions drew on the knowledge of Singpho and other local communities.|阿萨姆茶于 1838 年运往伦敦，早于东印度公司 1848 年委托罗伯特·福琼进入中国茶区。福琼收集茶苗并招募中国制茶师傅，但这并非阿萨姆第一次有茶、更非第一次有人认识茶。研究记载，殖民机构依赖辛颇等当地社群的知识。",
          "Fortune's 1852 book records its author and gives his own account of the work. The title page establishes what he published and when. It cannot by itself identify everyone who grew, selected, prepared or carried the plants. The dates and the history of local labour come from other sources.|福琼 1852 年出版的著作写有署名，并留下他对工作的记述。书名页能证明谁在何时出版了什么，不能单凭它辨认栽培、挑选、制茶或搬运的每一个人。其他资料才能补上年代与当地劳动的历史。",
        ],
        "A commissioner, a collector, local experts and recruited makers can all be part of a transfer of knowledge. A neatly printed single name may reflect whose account was published, not whose work mattered most.|委托人、搜集者、当地熟手和受雇师傅都可能参与知识转移。印得清清楚楚的一个名字，往往首先说明谁能出版自己的讲述，而不是谁的工作最重要。",
        "The sample label is your educational reconstruction. An unnamed maker is not an invented name. The crate and workshop combine different episodes so the roles can be compared; they do not represent one documented shipment.|茶样签是你做的教学重构。“姓名未详”不是凭空取名。苗箱与工坊为比较不同角色而组合了不同事件，并不等同于一趟确有档案记载的运输。",
        "Which facts should stay on your label even if the people who did the work cannot all be named?|即使有些劳动者已无名可查，展签仍应该保留哪些事实？",
        [
          read("shipment", "Di Lu, British botanizing in late Qing China|Di Lu，清末英国植物采集活动研究", "Manuscript p. 16: compare the Assam shipment and the 1848 commission.|手稿第 16 页，对照阿萨姆茶叶启运与 1848 年委托。"),
          read("assam", "Jayeeta Sharma, A Tale of Tea|Jayeeta Sharma，阿萨姆茶业史", "Read the discussion of local knowledge, colonial plantations and their labour.|读关于当地知识、殖民茶园及其劳动关系的讨论。"),
          read("fortune", "Fortune's 1852 volume, title page|福琼 1852 年著作书名页", "Primary source. Compare what the title page identifies with what a maker's or planter's account might establish.|一手材料。对照书名页实际能证明的内容与制茶人或种植者的叙述可能提供的信息。"),
        ],
      ),
      cafe: entry(
        "A chair changes a coffeehouse|一张椅子改变咖啡馆",
        "From Yemen and Ottoman cities to European cafés and Seattle|从也门、奥斯曼城市到欧洲咖啡馆与西雅图",
        "When you moved a chair, you changed more than the floor plan: somebody could stay, and somebody else needed to pass.|你挪动的不是一件纯装饰品：有人因此能坐下，有人却要从旁边经过。",
        [
          "Coffee drinking is documented in Yemen by the fifteenth century. Coffee reached Ottoman lands by the sixteenth century, where coffeehouses became venues for meeting and conversation. Coffeehouses appeared in different European cities at different times in the seventeenth century. That history does not depend on a legend about coffee bags found after a single battle.|文献显示，至迟十五世纪也门已有饮咖啡的传统。咖啡在十六世纪传入奥斯曼地区，当地咖啡馆成为人们见面、谈话的场所。十七世纪欧洲各城出现咖啡馆的时间并不相同；这段历史不需要靠战后捡到一袋咖啡的传说来解释。",
          "Starbucks's corporate history traces its later café concept to a 1983 visit to Milan and records Il Giornale's acquisition of Starbucks assets in 1987. An organisational study describes adaptation in Seattle: customers wanted to stay, so seating was added. These sources describe one twentieth-century business, not the invention of all café seating.|星巴克企业档案把后来咖啡馆概念的一项来源追溯到 1983 年米兰之行，并记录了 Il Giornale 于 1987 年收购星巴克资产。组织研究还写到，西雅图顾客想停留，于是店里加了座位。这些资料描述的是一家二十世纪企业，并非所有咖啡馆座位的起源。",
        ],
        "The drink travelled, but customers and shopkeepers also redesigned the room: a counter can speed a short visit, while a spare chair makes a longer conversation possible.|饮品发生了传播，顾客和店主也改造了空间：柜台能让短暂停留更快，一张空椅则能让长谈成为可能。",
        "The café combines different historical settings. The blocked aisle and the customer's reactions are imaginary; no one scene reproduces a particular surviving shop plan.|咖啡馆综合了不同时地的信息。被椅子堵住的通道与顾客的反应是创作，没有照搬某家店留下的平面图。",
        "What did adding a chair improve? For whom might it make the room worse?|加一张椅子改善了什么？又会给谁带来不便？",
        [
          read("coffeeCities", "New York Botanical Garden, coffee's new publics|纽约植物园，咖啡的新公众", "Read the city comparisons and its discussion of Yemeni coffee drinking.|读城市间的比较，并看其中关于也门饮咖啡的讨论。"),
          read("ottomanCoffee", "UNESCO Courier, Turkish coffee|《联合国教科文组织信使》，土耳其咖啡", "Follow the account of neighbourhood coffeehouses and the rituals of serving.|留意街坊咖啡馆与待客做法的段落。"),
          read("milan", "Starbucks archive, Il Giornale|星巴克企业档案，Il Giornale", "Compare the company's own story with the case study of customer feedback below.|把企业自述与下方研究中的顾客反馈对读。"),
          read("chairs", "Sarasvathy and colleagues, adapting the café|Sarasvathy 等，咖啡馆的本地调整", "The Il Giornale example uses seating to show how customers reshape a concept.|找出 Il Giornale 的座位案例，看顾客怎样改变原先的构想。"),
        ],
      ),
      office: entry(
        "A coffee break can include or exclude|同一次咖啡休息，谁留在外面？",
        "A contemporary workplace · fictional case|当代职场 · 虚构案例",
        "A sleeve left for the night shift and a seat offered at lunch are two different ways of making someone part of the group.|给夜班留一个杯套，与午饭时挪出一个座位，是让别人加入的两种不同做法。",
        [
          "Histories of coffeehouses show that a shared drink can be organised for conversation as well as for service. In the twentieth-century Il Giornale case, Seattle customers' preference to linger prompted the business to add chairs. That example documents a change to a commercial space; it does not document this office or the experience of any real employee.|咖啡馆史说明，共饮既可以围绕服务安排，也可以围绕谈话组织。二十世纪的 Il Giornale 案例显示，西雅图顾客希望停留，促使店家加了椅子。这例子记录的是商业空间的变化，并不是这个办公室或某位真实员工的经历。",
          "In the game's office, one character has an awkward shift boundary and another a lunch break. A chair, a sleeve and an invitation can be read as evidence of what happened in this fictional encounter, not as data on how workers everywhere use caffeine.|在游戏里的办公室，一人要交接班，另一人有午休。椅子、杯套和邀请是这段虚构情境中的线索，不是各地员工如何摄入咖啡因的统计数据。",
        ],
        "Caffeine's physical effects do not automatically create belonging. Who can leave their station, who gets an invitation and who has time to stay shape what a shared break means.|咖啡因的生理作用并不会自行带来归属感。谁能离开工位、谁受到邀请、谁有时间留下，会改变一次集体休息的含义。",
        "There is no named real office underlying the scene. The people, their schedule and their responses are invented to explore an everyday parallel with the café's seating problem.|这个场景没有一间可指认的真实办公室。人物、班表和反应是虚构，用于探索与咖啡馆座位相似的日常问题。",
        "If an invitation is sincere but the worker cannot leave their station, what would need to change for it to become meaningful?|如果邀请是真诚的，但同事不能离开岗位，还要改变什么，邀请才有实际意义？",
        [
          read("chairs", "Sarasvathy and colleagues, chairs and customers|Sarasvathy 等，椅子与顾客", "Use the Il Giornale example as a comparison about arranging space, not as evidence about office schedules.|把 Il Giornale 当作空间安排的对照材料，不要拿它证明办公室班次。"),
          read("ottomanCoffee", "UNESCO Courier, coffee and gathering|《联合国教科文组织信使》，咖啡与聚谈", "Compare a neighbourhood gathering with the game's explicitly modern fictional workplace.|把街坊聚谈与你刚体验的虚构当代办公室作对照。"),
        ],
      ),
      origin: entry(
        "What a coffee name can do|一个咖啡名称能改变什么？",
        "Ethiopia and international coffee retail · agreement announced in 2007|埃塞俄比亚与国际咖啡零售 · 2007 年公布协议",
        "Your customer could only ask for a name they could see. Moving a label changes recognition; it cannot tell you who received money from the sale.|顾客只有看见名称，才有机会按那个名字点单。挪动标签能改变名称的可见度，不能告诉你谁拿到了这杯的销售收入。",
        [
          "Ethiopia pursued trademark protection and licensing for the names Harrar, also spelled Harar, Sidamo and Yirgacheffe. In 2007 Starbucks and Ethiopia announced an agreement that recognised the country's rights to the names and supported a voluntary, royalty-free licensing arrangement. It was a strategy for distinguishing coffees by name and managing their use in the market.|埃塞俄比亚为 Harrar（也拼作 Harar）、Sidamo、Yirgacheffe 推动商标保护与授权。2007 年，星巴克与埃塞俄比亚公布协议，确认埃方对这些名称的权利，并支持自愿、免许可费的授权安排。这项策略旨在区分咖啡名称，并管理名称如何在市场上使用。",
          "The licensing network and the name on a bag can show a change in recognition and adoption. Export price research asks a different question from a receipt at a café. Neither the agreement nor a receipt alone shows that every cup pays a particular farmer or establishes that household's long-term income.|授权网络和袋子正面的名称可以说明知名度或采用情况发生了变化。出口价格研究回答的问题与咖啡馆收据不同。协议或收据单独都不能证明每杯咖啡会向一个特定种植者付款，也不能证明该户长期收入如何。",
        ],
        "The origin name becomes more than a description when an origin country can help set the terms on which it is used. That is a change in bargaining and recognition, not proof of a guaranteed benefit for everyone.|当产地国能参与确定名称的使用条件，产地名就不仅是描述。这意味着议价与认可的变化，不意味着所有人一定获益。",
        "The sample ticket, roasting order, two credit stamps, partner voice message and customer are fictional. Your printed label is your own wording, not the agreement text or an authentic retail label.|样品系签、烘焙订单、两枚署名印、合作方语音和顾客均为教学创作。你印出的标签出自自己的选择，不是协议原文或真实零售标签。",
        "If someone claimed growers earned more, what evidence would let you distinguish recognition, processor or exporter prices, and payments to growers?|若有人说种植者收入增加了，用什么材料才能把名称认可度、加工商或出口商的价格以及实付农户的钱区分开？",
        [
          read("agreement", "WIPO, 2007 contemporaneous account|世界知识产权组织 2007 年同期报道", "September 2007 issue, pp. 2–4, Ethiopia and the Starbucks Story. Compare the explanation of trademarks and licensing.|2007 年 9 月刊第 2–4 页，读埃塞俄比亚与星巴克案例中的商标和授权部分。"),
          read("network", "WIPO, the coffee naming dispute|世界知识产权组织，咖啡命名争议", "Look for the licensing network, the agreement date and what value the names were intended to capture.|看授权网络、协议时间及争取产地名称价值的方式。"),
          read("premium", "Journal of African Economies, export prices|《非洲经济学杂志》，出口价格", "Compare the study's outcome variable with farm-gate or household income.|对照文章实际研究的指标与农户收购价或家庭收入。"),
        ],
      ),
      medicine: entry(
        "Evidence must reach the ward|证据如何抵达病房？",
        "Modern neonatal care · evidence, distribution and access|现代新生儿照护 · 临床证据、分配与可及性",
        "You could explain why the medicine is used and still be unable to tell a parent whether this ward has received it. Those questions need different records.|你能解释用药理由，却仍不能告诉家长这一病房是否收到药品。这两个问题需要两种记录。",
        [
          "Tea and coffee contain the same caffeine molecule. The hospital vial represents caffeine citrate, a medicine formulation; its label and the game model of caffeine base are not interchangeable chemical descriptions. WHO's 2022 guideline, recommendation B.4, recommends caffeine for treatment of apnoea in preterm infants. The CAP trial enrolled 2,006 infants of 500–1,250 g birth weight. The studied and recommended groups should not be enlarged to everybody who might encounter caffeine.|茶与咖啡含有同一种咖啡因分子。病房药瓶表示枸橼酸咖啡因，是药物制剂；制剂标签不能与游戏里的游离咖啡因结构模型等同。世卫组织 2022 年指南 B.4 建议用咖啡因治疗早产儿呼吸暂停。CAP 试验纳入 2,006 名出生体重 500–1,250 克的婴儿。研究与推荐针对特定人群，不能扩大到所有会接触咖啡因的人。",
          "A July–December 2022 study examined availability and use at 45 facilities across Ethiopia, Kenya, Nigeria, South Africa and five Indian states or territories. Sampling was by convenience or purposive selection, rather than at random. It could identify barriers in that sample but not establish today's nationwide coverage. Ethiopian expert consensus published online in 2025 supports implementation planning. The delivery receipt in the game would answer a smaller question about one ward and one handover.|一项在 2022 年 7 至 12 月开展的研究，调查了埃塞俄比亚、肯尼亚、尼日利亚、南非和印度五个邦或地区的 45 家机构。研究采用便利或有目的抽样，并非随机抽样。它可以指出样本中的障碍，却不能据此得到今天的全国覆盖率。2025 年在线发表的埃塞俄比亚专家共识可用于实施规划；游戏里的签收单只能回答更小的问题，即某一次交接中这间病房有无收到东西。",
        ],
        "Trials, guidelines, local inventory and longer follow-up answer different questions. A parent deserves the scope of each, not one confident answer that treats them all as the same evidence.|试验、指南、本院库存和长期随访回答的是不同问题。应把每一种证据能回答的范围讲给家长听，而不是用一句看似肯定的回答把它们混为一谈。",
        "The ward, parent, clinicians and receipt are constructed for teaching. This story does not identify a real patient, give dosage instructions or offer medical advice.|病房、家长、医护人员和签收单均为教学创作；没有可识别的真实患者，也不提供剂量或医疗建议。",
        "Which document would you show a parent asking why the treatment is used? Which record would you check to answer whether it arrived today?|家长问“为什么用这种药”时你会给他看哪份材料？如果问题是“今天到了吗”，你会查哪一份记录？",
        [
          read("who", "WHO guideline · recommendation B.4|世卫组织指南 · 建议 B.4", "Read the population and the indication for treatment, not the game character as a patient.|看推荐适用的人群与治疗指征，不要把游戏人物当患者。"),
          read("cap", "CAP trial, Schmidt and colleagues|Schmidt 等，CAP 试验", "Read the abstract, particularly Methods and study population.|读摘要，特别留意方法与受试群体。", "https://pubmed.ncbi.nlm.nih.gov/16707748/"),
          read("survey", "Ekhaguere and colleagues, five-country survey|Ekhaguere 等，五国调查", "Read Methods, Tables 1–2 and Limitations for sampling and what can be inferred.|读方法、表 1–2 与研究限制，留意抽样和可推论范围。", "https://journals.plos.org/globalpublichealth/article?id=10.1371/journal.pgph.0002486"),
          read("consensus", "Expert consensus on implementation in Ethiopia|埃塞俄比亚实施专家共识", "Compare the scope of an implementation recommendation with a national stock survey.|比较实施建议和全国库存调查可以回答的问题。"),
        ],
      ),
    },
    // A matching transition only means the player finished that story; visiting a room
    // from Journey or temporarily leaving Boston must not unseal an ending.
    completed(from, to) {
      if (["afterSip", "cupLens"].includes(from) && to === "tags") return "brew";
      if (from === "kyotoPack" && to === "cafeArrival") return "kyoto";
      if (from === "londonTable" && to === "cafeArrival") return "london";
      if (from === "returnRecord" && to === "londonTable") return "boston";
      if (["cantonReturn", "cantonRead"].includes(from) && to === "londonTable") return "canton";
      if (from === "assamMounted" && to === "londonTable") return "assam";
      if (["cafeReady", "cafeChairNote"].includes(from) && to === "coffeeFork") return "cafe";
      if (from === "officeDone" && ["coffeeFork", "chemArrival"].includes(to)) return "office";
      if (["originOrder", "originOrderSide"].includes(from) && ["coffeeFork", "chemArrival"].includes(to)) return "origin";
      if (from === "wardGoodbye" && to === "cabinetArrival") return "medicine";
      return "";
    },
    // Recover reading for clearly completed pre-dossier saves without interrupting the
    // resume point. Existing migrated v1 save evidence is deliberately not upgraded.
    previouslyCompleted(state) {
      const seen = (id) => state.seen.includes(id);
      return [
        [(seen("afterSip") || seen("cupLens")) && seen("tags"), "brew"],
        [Boolean(state.marks.kyotoComplete), "kyoto"],
        [seen("londonTable") && (state.marks.teaObject === "key" || state.history.some((h) => h.teaObject === "key")), "london"],
        [state.marks.bostonFiled, "boston"],
        [state.marks.tradeDone, "canton"],
        [state.marks.assamDone, "assam"],
        [seen("cafeReady") && seen("coffeeFork"), "cafe"],
        [seen("officeDone"), "office"],
        [seen("originOrder"), "origin"],
        [seen("wardGoodbye") && seen("cabinetArrival"), "medicine"],
      ].filter(([yes]) => yes).map(([, id]) => id);
    },
  };
})();
