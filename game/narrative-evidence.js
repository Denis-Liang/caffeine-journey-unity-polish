"use strict";

// Each source key resolves in sources.js. Only player actions award testimony or inventory.
const NarrativeEvidence = (() => {
  const fact = (source, en, zh) => ({ kind: "fact", source, en, zh });
  const reading = (source, en, zh) => ({ kind: "reading", source, en, zh });
  const reconstruction = (source, en, zh) => ({ kind: "reconstruction", source, en, zh });

  return {
    garden: [
      fact(
        "nist",
        "In caffeine’s structural formula, both oxygens belong to C=O groups. All four nitrogens are in the rings, and three carry a methyl group.",
        "在咖啡因的结构式中，两个氧都属于羰基 C=O。四个氮都在环上，其中三个各连着一个甲基。",
      ),
      fact(
        "lu",
        "The opening line comes from Lu Yu’s eighth-century Classic of Tea. Our walk with the picker starts centuries later in late-Ming Jiangnan.",
        "开头的引文出自8世纪陆羽的《茶经》。与采茶人一起走进茶园，已经是数百年后的明末江南。",
      ),
      fact(
        "xuQuote",
        "Xu Cishu’s chapter on firing tea describes putting newly picked leaves into the pan and turning them quickly. The linked transcription reads 旋摘旋炒.",
        "许次纾在《茶疏·炒茶》中写到鲜叶下锅后要迅速翻炒。链接所用的录本文字为“旋摘旋炒”。",
      ),
      fact(
        "xu",
        "When the leaves give off their fragrance, the maker moves them to a lined basket to dry, then waits for them to cool before storage.",
        "茶香初发，师傅把叶子转到铺了衬纸的焙笼，焙干、放凉以后才入罐。",
      ),
      reading(
        "xu",
        "Different motions answer different changes in the leaf. The hand at the pan carries knowledge that a crate of plants alone cannot transport.",
        "翻炒、移笼和收罐看的是叶子不同阶段的变化。即使运走一箱茶树，起锅时手上的判断还得向人学。",
      ),
      reconstruction(
        "xu",
        "A-He, her mended basket strap and the scorched edge of the practice leaf were written for this visit.",
        "阿禾、修补过的篮带，以及你练习时炒焦的那一片叶缘，都是为这次参访创作的。",
      ),
    ],
    teaRoom: [
      fact(
        "xu",
        "In one method in Cha shu, water goes in first. The maker adds leaves, covers the pot, waits about three breaths, decants, returns the liquor and waits again before serving.",
        "《茶疏·烹点》记有一种泡法：先注水，再投叶、加盖，候约三息，倒进另一器皿，回注，稍候，再给客人斟茶。",
      ),
      fact(
        "infusion",
        "Brewing transfers some caffeine and polyphenols from leaf to water. Time and preparation affect the amount extracted.",
        "冲泡时，部分咖啡因和茶多酚从叶片进入水中。浸泡时间和操作方法都会影响浸出的量。",
      ),
      reading(
        "taste",
        "The drying sensation in the mouth is partly linked to tea polyphenols interacting with salivary proteins. The colour of these samples gives no measurement of caffeine.",
        "茶多酚与唾液蛋白相互作用，会带来口中的收敛感。单看桌上两杯茶汤的颜色，无法量出其中的咖啡因。",
      ),
      reconstruction(
        "xu",
        "The merchant, the porter, the occupied stool and the shipping tags are staged. The tea book supplies the brewing sequence.",
        "商人、脚夫、被挡住的凳子和两张货签是创作的情景。泡茶顺序有茶书可查。",
      ),
    ],
    kyoto: [
      fact(
        "baisao",
        "Baisaō (1675–1763) carried brewing utensils through Kyoto and offered tea to people who passed. The implements made a portable tea gathering possible.",
        "卖茶翁（1675—1763）曾携茶具行走京都，为过往的人烹茶。一副挑得动的茶具，便能撑起路边的一席茶。",
      ),
      fact(
        "sencha",
        "Japanese readers adapted Chinese tea writings into works about sencha. Edo literati developed their own practice around leaf tea.",
        "日本读者把中国茶书的部分内容译入煎茶著作。江户文人围绕散叶茶发展出自己的饮茶方式。",
      ),
      reading(
        "sencha",
        "The choice of a roadside setting changes who can join the gathering. It is one way to see what happens when people take up a practice locally.",
        "茶席摆在路边，能加入茶席的人也随之改变。一个地方怎样接过别处的茶事，可以从谁坐到了桌边看出来。",
      ),
      reconstruction(
        "baisao",
        "The wet poem, the porter with both hands full and the person who offers the next seat are inventions. Baisaō’s itinerant tea selling is documented.",
        "雨打湿的诗稿、腾不出手的脚夫和替下一位让座的人是虚构的。卖茶翁携具设摊有史料为据。",
      ),
    ],
    london: [
      fact(
        "caddy",
        "A surviving enamel tea caddy from South Staffordshire, dated about 1765–70, bears the word ‘green’. The Met suggests it belonged in a lockable tea chest.",
        "一只约1765—1770年制于南斯塔福德郡的珐琅茶罐上写着“green”。大都会艺术博物馆推测它原先收在可上锁的茶匣里。",
      ),
      fact(
        "afternoon",
        "Afternoon tea developed as a social occasion in nineteenth-century Britain. The 1853 drawing room represents a wealthy household.",
        "下午茶在19世纪英国发展成一种社交活动。1853年的这间会客厅呈现的是一户富裕家庭的生活。",
      ),
      reading(
        "caddy",
        "Following the caddy through the house brings the keeper’s work into view. A surviving object identifies the kind of vessel, but seldom names every hand that carried it.",
        "跟着茶罐在屋里走一圈，便会看见管家的工作。传世器物能让人辨认茶具，却很少留下每位端茶人的名字。",
      ),
      reconstruction(
        "afternoon",
        "The hostess, MP, merchant and keeper are composite characters. The first cup and the papers they uncover depend on the guest’s actions.",
        "女主人、议员、茶商与管家都是合成人物。第一杯递给谁、又露出哪张纸，由来客的动作决定。",
      ),
    ],
    dock: [
      fact(
        "boston",
        "The Tea Act let the East India Company undercut rival tea while the colonial import duty remained. In Boston, the Dartmouth lay at the wharf with its tea still aboard.",
        "《茶叶法》让东印度公司的茶取得低价优势，殖民地进口茶税仍在。停在波士顿码头的“达特茅斯号”也还载着那批茶。",
      ),
      fact(
        "boston",
        "The Dartmouth arrived on November 28. A twenty-day customs deadline hung over the cargo. On December 14 a public meeting required its owner, Francis Rotch, to seek a clearance to go back.",
        "“达特茅斯号”11月28日抵达，货物面临20天的海关期限。12月14日，集会要求船主弗朗西斯·罗奇申请清关，把茶运回去。",
      ),
      reading(
        "colony",
        "A household could welcome a lower price and still dispute who had the right to tax its purchase, or who got to sell it.",
        "一家人盼着茶便宜些，也可以同时质疑两件事：谁有权给这笔买卖征税？谁有资格卖这批茶？",
      ),
      reconstruction(
        "boston",
        "The rope, the shopkeeper’s calculation and the worker’s unfinished shift give this wharf a household perspective. Their words are imagined.",
        "潮湿的缆绳、店主算的家用账和工人没能结束的一班活，从一家人的角度重构了码头。他们的对白出自创作。",
      ),
    ],
    customs: [
      fact(
        "bostonArchive",
        "A 1774 British legal brief recounts the owner asking customs for clearance to return the tea. Customs refused. A naval officer also withheld a permit to pass the fort.",
        "英国1774年的一份法律咨询材料记载，船主向海关申请清关，希望将茶运回。海关拒绝了，海务官随后也未发给通过要塞的许可。",
      ),
      fact(
        "govReport",
        "The governor’s own December 17 dispatch places the customs refusal before Rotch’s visit to him. Rotch took the request to Milton himself.",
        "总督12月17日的报告中，先有海关拒绝清关，后有罗奇来见他。亲自去米尔顿求准的人是罗奇。",
      ),
      reading(
        "bostonArchive",
        "A request shows what the shipowner tried. To prove permission to depart, the clerk would need a clearance that had actually been issued.",
        "退运申请能说明船主采取了什么行动。要证明船获准离港，还得出示真正发下来的清关文件。",
      ),
      reconstruction(
        "bostonArchive",
        "The papers on this counter and the clerk’s gesture are teaching props. The archive records the refusal, without preserving this exchange across the counter.",
        "柜台上的纸张和书记员推回文件的动作是教学重构。档案记载了拒绝清关这件事，这段柜台对话则是创作的。",
      ),
    ],
    hall: [
      fact(
        "boston",
        "The people at Old South Meeting House waited while Rotch went to Milton on December 16. He returned after dark to report the governor’s answer.",
        "12月16日罗奇去了米尔顿，大家留在老南会堂等消息。天黑后，他回到会堂转述总督的答复。",
      ),
      fact(
        "govReport",
        "Hutchinson wrote to Lord Dartmouth the next day that he had refused to grant a pass until the ship had regular customs clearance.",
        "哈钦森次日写信给伦敦的达特茅斯勋爵，说自己已明确拒绝：船要先办妥海关手续，才能取得通行许可。",
      ),
      reading(
        "bostonArchive",
        "The officer writing from Castle William on December 17 and the Boston newspaper writing on December 23 described the same night from different sides. Reading both helps identify the speaker’s loyalties.",
        "12月17日从威廉堡写信的军官，与12月23日刊发报道的波士顿报纸，从不同立场讲述了同一夜。两份材料对读，能看出说话者在意什么。",
      ),
      reconstruction(
        "boston",
        "The remarks about a family’s shopping money and a merchant’s livelihood are imagined. The choice of whom to hear changes the guest’s notes.",
        "关于家里买茶的钱和商人如何维生的谈话是虚构的。来客选择听谁讲，留下的手记就会不同。",
      ),
    ],
    aftermath: [
      fact(
        "bostonArchive",
        "Tea was thrown into the harbour on the evening of December 16, 1773. The Boston Port Act restricted loading and unloading from June 1, 1774.",
        "1773年12月16日晚，茶叶被倒入港湾。《波士顿港口法》从1774年6月1日起限制港内装卸货物。",
      ),
      fact(
        "lexington",
        "Other coercive measures and months of political confrontation followed. Fighting at Lexington and Concord began on April 19, 1775.",
        "殖民地又经历其他强制措施和持续数月的政治对峙。莱克星顿与康科德的战斗发生在1775年4月19日。",
      ),
      reading(
        "bostonArchive",
        "Putting the two dates beside each other reveals a cost of closing the port. The effects could reach people whose wages depended on unloading ships.",
        "将两个日期并排放好，能看见封港的代价：靠装卸挣工钱的人，也会失去活计。",
      ),
      reconstruction(
        "govReport",
        "The dated refusal carried to London is a field-note copy of the reported answer. Nobody is known to have taken this particular object to an 1853 tea table.",
        "带回伦敦的拒行记录，是根据报告整理的手记副本。这张游戏里的纸有没有出现在1853年的某张茶桌上，没有史料可证。",
      ),
    ],
    canton: [
      fact(
        "trade",
        "British buyers used silver to buy Chinese goods, including tea. The East India Company auctioned Indian opium under colonial rule. Private merchants smuggled it into China and silver from those sales re-entered trade.",
        "英国买家用白银购买茶等中国货物。东印度公司在殖民统治下的印度拍卖鸦片，私人商人将其走私入华，销售所得白银又流入贸易。",
      ),
      fact(
        "lin",
        "In 1839, Commissioner Lin Zexu pressed foreign traders to surrender opium and stop the traffic. Chinese officials destroyed surrendered stocks at Humen.",
        "1839年，林则徐要求外国商人缴出鸦片、断绝走私，清政府在虎门销毁收缴的鸦片。",
      ),
      fact(
        "war",
        "Britain’s government chose military intervention. The First Opium War ended in 1842 with the Treaty of Nanking.",
        "英国政府决定动用武力。1842年《南京条约》签订，第一次鸦片战争结束。",
      ),
      reading(
        "war",
        "Balancing the silver ledger explains commercial interests. The decision to send forces has to be traced to political actors and dated records.",
        "把银账算平，能解释商人的利益。要弄清谁决定出兵，还得另找作决定的人和有日期的文件。",
      ),
      reconstruction(
        "lin",
        "The scribe and the letter entrusted to her are fictional. Carrying her anonymous words requires her permission. Her words are separate from Lin’s documented position.",
        "书手与托她代笔的人是虚构的。能否把一段话匿名带走，得先问她。她说的话与林则徐有据可查的立场分开记录。",
      ),
    ],
    assam: [
      fact(
        "shipment",
        "Assam tea shipped to London in 1838. Fortune received the East India Company’s commission to work in China in 1848. The shipment predates his commission by ten years.",
        "阿萨姆茶于1838年启运伦敦。东印度公司委托福琼赴华是在1848年，两件事相差十年。",
      ),
      fact(
        "assam",
        "People in Assam, including Singpho communities, had knowledge of local tea. Chinese tea makers brought skills to British India. Colonial employers controlled recruitment and plantations.",
        "阿萨姆当地人，包括辛颇人，早已熟悉本地茶树。中国制茶师傅也将技艺带到英属印度。殖民当局与经营者掌握了招募和种植园的权力。",
      ),
      fact(
        "fortune",
        "Robert Fortune published his account in London in 1852. The title page gives the writer’s name. A title page tells us less about who knew how to judge the leaves in the pan.",
        "福琼的游记1852年在伦敦出版，书名页印着作者姓名。至于谁会判断锅里的叶子何时可以起锅，这一页并没有交代。",
      ),
      reading(
        "shipment",
        "Comparing the dates gives a reason to credit Assamese knowledge as well as the Chinese makers and the collector. Evidence for a worker’s labour does not always give a personal name.",
        "比较日期，就能看出除了采集者和中国师傅，还应写入阿萨姆当地人的知识。有时能查明谁做了哪一类工作，却查不到个人姓名。",
      ),
      reconstruction(
        "assam",
        "The sample, the learner and both workshop demonstrations are staged. The two teaching visits occupy separate places and times.",
        "茶样、学徒和两地的操作示范是重构的。两次请教各有自己的地点与年代。",
      ),
    ],
    cafe: [
      fact(
        "coffeeCities",
        "People in Yemen were drinking coffee by the fifteenth century. Coffeehouses later attracted different publics in Venice, London and Paris at different points in the seventeenth century.",
        "至迟到15世纪，也门已经有人饮用咖啡。后来到了17世纪，咖啡馆才先后在威尼斯、伦敦、巴黎等城市吸引各自的顾客。",
      ),
      fact(
        "ottomanCoffee",
        "Coffee entered Ottoman life in the sixteenth century. Coffeehouses became places for neighbours to meet, talk and exchange news.",
        "咖啡在16世纪进入奥斯曼帝国的城市生活，街坊在咖啡馆相聚、聊天、交换消息。",
      ),
      reading(
        "chairs",
        "When customers ask for somewhere to sit, a shop has to decide how much space to leave for company and how much for passing through.",
        "顾客想多坐一会儿，店里便要重新安排空间：人们在哪儿聊天？进出的通道又留在哪里？",
      ),
      reconstruction(
        "milan",
        "This neighbourhood shop, its roaster and the crowd at the door were created for the game. The historical example about chairs can be read at its own seat.",
        "街角门店、烘焙商和门口赶时间的人都是创作的。店内那把椅子旁，另有真实咖啡馆添座的史料。",
      ),
    ],
    office: [
      fact(
        "milan",
        "The Starbucks company archive links Schultz’s 1983 visit to Milan with the espresso bars he opened in Seattle. Il Giornale acquired Starbucks assets in 1987.",
        "据星巴克公司档案，舒尔茨1983年的米兰之行影响了他后来在西雅图开设的意式咖啡吧。1987年，Il Giornale 收购了星巴克的资产。",
      ),
      fact(
        "chairs",
        "An independent business study describes how Il Giornale added chairs in response to customers who wanted to linger.",
        "一项独立商业研究记载，顾客希望能在店里久坐，Il Giornale 后来便添了椅子。",
      ),
      reading(
        "chairs",
        "A chair gives people time to talk. Walking back to work together can also give a newcomer a chance to show someone around.",
        "拉开一把椅子，能让人有时间聊一会儿。一起走回工位，也能让新人有机会把自己熟悉的事介绍给别人。",
      ),
      reconstruction(
        "chairs",
        "The new colleague, the invitation to lunch and the spare sleeves left for the night shift belong to this fictional workplace.",
        "新同事、午饭邀约，以及为夜班留下的备用杯套，都属于游戏虚构的办公室。",
      ),
    ],
    origin: [
      fact(
        "agreement",
        "In 2007 Starbucks acknowledged Ethiopia’s rights to the names Harrar (also Harar), Sidamo and Yirgacheffe. Ethiopian partners chose voluntary, royalty-free licensing to increase recognition and control over the names.",
        "2007年，星巴克承认埃塞俄比亚对哈拉尔（Harrar，也拼作Harar）、西达莫（Sidamo）和耶加雪菲（Yirgacheffe）这些名称的权利。埃方选择自愿、免许可费的授权，希望提高产地的辨识度，并掌握名称的使用。",
      ),
      fact(
        "network",
        "WIPO describes a network of licensed distributors. Joining the network records adoption of the naming arrangement.",
        "世界知识产权组织记录了加入许可网络的经销商。加入网络能说明这些商家采用了这套名称安排。",
      ),
      reading(
        "premium",
        "An export price, a retail receipt and a grower’s household income measure different things. To establish what reached a household would require evidence about payments along the supply chain.",
        "出口价、零售小票上的售价和种植者家的收入，指的是三件事。要知道钱最终到了哪家农户手里，还得查供应链各环节的实际支付。",
      ),
      reconstruction(
        "agreement",
        "The partner’s recorded message, the printer and the customer’s second order form a teaching scene. Changing the front label lets the customer read the place name you chose.",
        "合作方的留言、印签机和顾客第二次点单是教学情景。把名称移到袋子正面，顾客就能读出你选的名字。",
      ),
    ],
    chemistry: [
      fact(
        "theine",
        "O’Brine’s 1883 chemistry handbook (p. 137) dates the identification of theine with caffeine to 1838.",
        "奥布赖恩1883年的化学手册第137页记录，茶中的theine与咖啡中的caffeine在1838年被确认为同一物质。",
      ),
      fact(
        "nist",
        "Caffeine has the formula C₈H₁₀N₄O₂. NIST gives its two-ring structure, including two carbonyl groups and three N-methyl groups.",
        "咖啡因的分子式是C₈H₁₀N₄O₂。NIST资料给出它的双环结构，含两个羰基和三个连在氮上的甲基。",
      ),
      reading(
        "nist",
        "A formula gives the atom counts. Turning the models until the atoms and bonds coincide lets you compare how those atoms are connected.",
        "分子式说明各种原子的数目。让两份模型的原子和键一一叠合，还能对照这些原子是怎样连接的。",
      ),
      reconstruction(
        "theine",
        "The two rotating structures are a modern comparison. The light table illustrates the historical identification using a tool available to us today.",
        "灯台上可转动的模型，是今天用来比较结构的工具。游戏用这种方式来说明当年的鉴定结果。",
      ),
    ],
    family: [
      fact(
        "who",
        "WHO’s 2022 guideline B.4 recommends caffeine for treating apnoea in preterm infants. A pause in breathing is the condition the clinical team is discussing here.",
        "世卫组织2022年指南B.4推荐用咖啡因治疗早产儿呼吸暂停。眼前医护团队讨论的是这个具体的呼吸问题。",
      ),
      fact(
        "vial",
        "The sealed medicine is caffeine citrate. C₈H₁₀N₄O₂ describes caffeine base. The medicine label identifies the citrate formulation used in the ward.",
        "密封药瓶里的是枸橼酸咖啡因。C₈H₁₀N₄O₂表示咖啡因游离碱，瓶签写明的是病房使用的枸橼酸咖啡因制剂。",
      ),
      fact(
        "cap",
        "The CAP trial randomly assigned 2,006 infants weighing 500–1,250 g at birth to caffeine or placebo. The evidence concerns a defined group under neonatal care.",
        "CAP试验将2,006名出生体重500—1,250克的婴儿随机分入咖啡因组或安慰剂组。这项研究针对的是接受新生儿照护的特定人群。",
      ),
      reading(
        "cap",
        "To explain this study to a parent, start with whom the trial enrolled and what the clinicians were treating. A claim about drinking coffee in everyday life would need different evidence.",
        "向家长解释时，可以先说试验研究了哪些婴儿、医生在处理什么情况。要判断普通人日常喝咖啡有什么作用，还需要别的证据。",
      ),
      reconstruction(
        "who",
        "The parent’s questions and the conversation beside the cot were written for this visit. The clinical team remains responsible for treatment.",
        "床边的对话与这位家长的问题是为本次参访写的。临床治疗由医护团队负责。",
      ),
    ],
    pharmacy: [
      fact(
        "survey",
        "From July through December 2022, investigators studied 45 selected facilities across Ethiopia, Kenya, Nigeria, South Africa and five Indian states. Policies, supply and prices varied.",
        "2022年7月至12月，研究者调查了埃塞俄比亚、肯尼亚、尼日利亚、南非及印度五个邦，共45家选取的医疗机构。供货、价格和政策各有差异。",
      ),
      fact(
        "consensus",
        "A local and international expert panel considered implementation in Ethiopian hospitals. The report describes recommendations and work towards adoption.",
        "当地与国际专家共同讨论了如何在埃塞俄比亚医院推行这项治疗。论文记述了专家建议和推动落地的工作。",
      ),
      reading(
        "survey",
        "To establish delivery here today, read a dated receipt from this ward. To establish lasting national access, follow facilities over time and document how they were selected.",
        "要确定今天这家病房是否到货，应看本院有日期的签收记录。要判断全国能否长期获得药品，还得持续随访，并说明被调查的机构如何选出。",
      ),
      reconstruction(
        "consensus",
        "This ward’s cart and delivery record are simulated props. The receipt applies only to the delivery witnessed inside the game.",
        "这家病房的推车和到货单是模拟道具。这张收据只证明玩家在游戏中见到的这一次签收。",
      ),
    ],
    cabinet: [
      fact(
        "shipment",
        "The 1838 Assam shipment can be checked independently of any label chosen for the sample. The other objects likewise have dated sources in their scenes.",
        "不管给茶样选了哪种署名，1838年阿萨姆茶启运的史料都可以独立核对。其他物件也各有所在场景的史料。",
      ),
      reading(
        "network",
        "A label can make a name visible. To explain how that recognition affected someone’s livelihood, the visitor needs another kind of record.",
        "一张标签能让人看见一个名字。要说明这份认可怎样改变了某人的生计，还需要另一种记录。",
      ),
      reconstruction(
        "govReport",
        "The exhibition brings separate times and places together. The visitor’s chosen objects and personal inscription belong to this game.",
        "展柜把不同年代、不同地点的经历放在一起。来客选定的物件和亲笔题签属于这次游戏。",
      ),
    ],
  };
})();
