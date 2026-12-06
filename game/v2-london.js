"use strict";

// Material practice is played in the 1713 reconstruction. Rosée and Edwards
// appear only on the earlier provenance card, never as Button's staff.
const V2London = (() => {
  const scenes={};
  const publicCase="londonCoffee";
  const host="Coffee keeper · reconstructed voice|咖啡馆伙计 · 重构对白";
  const reader="Reader at Button’s · reconstructed voice|巴顿咖啡馆的读者 · 重构对白";
  const traveller="My notebook|我的手记";
  const action=(id,label,to,set={})=>({id,label,to,set});
  const hold=(key,label)=>({type:"handoff",key,label});
  const beat=(id,speaker,line,prop,actions,widget)=>{
    scenes[id]={room:publicCase,shot:publicCase,speaker,line,prop,actions,...(widget?{widget}:{})};
  };
  const extract="When a reader folds a page to mark a passage, does that fold help the next reader find a thought, or choose what the next reader will notice first?|读者折起一角，给一段文字留下记号。这一折，是帮下一位找到一个念头，还是替他决定先看哪里？";
  const response={
    margin:"Leave the fold, but let the next reader add a mark of their own.|留下折角，也让下一位读者添上自己的记号。",
    pass:"Pass the page without a fold. Ask the next reader which line caught their eye.|把纸摊平再传过去，问问对方是哪一行先吸引了他。"
  };
  const custom=m=>String(m.londonReplyText||"").trim();
  function reply(m){return m.londonReplyKind==="own"&&custom(m)?[custom(m),custom(m)]:response[m.londonReplyKind]||"";}
  beat("londonCoffeeArrival","Two places and two dates|两处地点，两个年代",
    "Pasqua Rosée and his employer, Daniel Edwards, knew coffee drinking in Ottoman Smyrna (İzmir). Edwards backed Rosée’s London coffeehouse in St Michael’s Alley, around 1652. Open the later card for a different house.|帕斯夸·罗塞和雇主丹尼尔·爱德华兹都曾在奥斯曼商港士麦那（今伊兹密尔）接触咖啡习俗。约1652年，爱德华兹支持罗塞在伦敦圣迈克尔巷开设咖啡馆。翻开后一张时间卡，进入另一家店。",
    "Smyrna → London, c.1652 · Button’s, Covent Garden, 1713|士麦那→伦敦，约1652年 · 科文特花园的巴顿咖啡馆，1713年",
    [action("enterButtons","Turn to Button’s Coffeehouse, 1713|翻到1713年的巴顿咖啡馆","londonCoffeePrep")]);
  beat("londonCoffeePrep",host,
    "The beans have been roasted and cooled. Hold the pestle low in the mortar and bruise them into grounds. There is no water in the pot yet.|豆子已经烘过，也晾凉了。低握杵，在臼里把豆子研碎。壶里还没有水。",
    "Replicated working implements · preparing roasted beans|教学重构的日用器具 · 处理烘焙后的豆子",
    [action("grindBeans","Pound and grind the roasted beans|用杵把烘好的咖啡豆研碎","londonGround",{londonGround:true})]);
  beat("londonGround",host,
    "There’s the ground coffee. Take it up in the shallow spoon and tip it into the open copper pot. The lid can wait on the board.|咖啡豆已经磨碎。用浅勺舀起粉，送进敞开的铜壶。壶盖先搁在板上。",
    "Dry grounds · a public-house pot of plain metal|干咖啡粉 · 公共咖啡馆用的普通金属壶",
    [action("tipGrounds","Spoon the grounds into the pot|把咖啡粉从臼中舀入壶里","londonGroundsInPot",{londonGroundsInPot:true})]);
  beat("londonGroundsInPot",host,
    "The pot is set over the brazier. Pour hot water from the jug onto the grounds and keep it there while the two are in contact.|铜壶架在炭炉上。把罐里的热水注到粉上，让水和粉在壶里接触。",
    "Add the hot water to begin extraction.|加入热水，开始萃取。",
    [action("addHotWater","Pour hot water over the grounds and simmer|向咖啡粉注入热水并煮制","londonInfusing",{londonWet:true})]);
  beat("londonInfusing",traveller,
    "Now water meets the grounds. Caffeine and other soluble substances enter the water. The colour cannot tell me how much caffeine is in it. The keeper reaches for the lid.|现在水与粉接触，咖啡因和其他可溶成分进入水里。单凭颜色看不出有多少咖啡因。伙计伸手去拿壶盖。",
    "Modern process note · the grind prepared the beans; water contact extracts solutes.|现代过程观察 · 研磨是原料制备，水与粉接触才发生萃取。",
    [action("liftFromHeat","Fit the lid and lift the pot off the brazier|合盖，把壶移离炭炉","londonBrewed",{londonBrewed:true})]);
  beat("londonBrewed",host,
    "The grounds have had a moment to settle. Hold the side stock and steady the lid. Tip the spout above the empty dish.|沉下来的粉先留在壶底。握住侧柄，稳住盖，把壶嘴对准空杯。",
    "Move the pot; the dish stays on the board.|提壶倾倒，杯子留在操作板上。",
    [action("pourCoffee","Tip the pot to fill the coffee dish|倾壶，把煮好的咖啡倒入小杯","londonPoured",{londonPoured:true})]);
  beat("londonPoured",reader,
    "That cup is for the reading table. Set it down beside the folded sheet. Then help yourself to a page.|这杯是给读报桌的。请把它放到那份折页旁，再取一页来读。",
    "One filled dish beside the pot; one clear place beside the paper.|壶旁有一杯咖啡，折页旁留着一个空位。",
    [action("layCup","Carry the dish to the reading table|把咖啡杯端到读报桌","londonPublicSheet",{londonCupOnTable:true})]);
  beat("londonPublicSheet",reader,
    "This sheet stays in the house. You may read it first and pass it back, or open it between us. Whose hand will hold the other edge?|这份读物留在店里。你可以先独读再归还，也可以在我们中间摊开另一版。另一角要递到谁手上？",
    "Pick up the folded reading sheet, then choose a place.|先捏起折页，再选读报的位置。",
    [action("readAlone","Take the sheet to the quiet end|把折页带到桌端独读","londonReadAlone",{newspaperUse:"solo"}),
     action("shareSheet","Open it between two readers|把纸摊开，让两个人一起读","londonReadShared",{newspaperUse:"shared"})],
    hold("periodicalHand","Pick up the sheet by its edge|捏住外角，拿起折页"));
  beat("londonReadAlone","An original reading for the game|为游戏原创的短文",extract,
    "You have the only copy; the other reader waits for it.|这儿只有一份，另一位读者正等你交回。",
    [action("returnIssue","Return the page so the next reader can read|把折页还到桌中，让下一位接着读","londonDiscussion",{publicPaperReturned:true})]);
  beat("londonReadShared","An original reading for the game|为游戏原创的短文",extract,
    "The second reader holds the opposite edge and can point to the same line.|对方稳住另一角，可以直接指向你正在读的那一行。",
    [action("hearReader","Hear the other reader’s view of the fold|听同桌说说对这处折角的看法","londonDiscussion",{londonDiscussed:true})]);
  const replyActions=[action("replyMargin","Write: let the next reader add a mark|回应：也让下一位添上记号","londonDraft",{londonReplyKind:"margin"}),
    action("replyPass","Write: pass the sheet on unmarked|回应：摊平报纸再传阅","londonDraft",{londonReplyKind:"pass"}),
    action("replyOwn","Use my own written response|使用我写下的回应",m=>custom(m)?"londonDraft":"londonBlankReply",m=>custom(m)?{londonReplyKind:"own"}:{})];
  const draftWidget={type:"text",key:"londonReplyText",max:180,label:"A response in your own words (optional) |也可以在这里写自己的回应"};
  beat("londonDiscussion",reader,
    m=>m.newspaperUse==="shared"?"I can see your fold. I read the unmarked line first. Shall we send the editor two ways to read one page?|你的折角我看见了，我却先读了旁边没标记的那行。要不要给编辑写写，同一张纸可以怎样读？":"I can read it now that you have put it back. I noticed a different line. Shall we write back about who chooses what readers see?|你放回来了，我也能读到了。我留意的是另一个句子。要不要写下我们的看法，说说谁在影响读者先看到什么？",
    "Choose a response or write one, then take your folded slip to the lion.|选一个回应，也可自己写，再把折好的信投进狮口。",replyActions,draftWidget);
  beat("londonBlankReply",traveller,
    "The slip is still blank. I can write a sentence of my own or choose one of the two responses.|稿纸还是空的。我可以自己写一句，也可以选下面的回应。",
    "The receiving box is waiting for a written slip.|接稿箱要收的是写好的稿纸。",replyActions,draftWidget);
  beat("londonDraft","Beside the lion|狮头投递口旁",m=>reply(m),
    "Lift your folded response by its corner, then place it through the open mouth.|拿起折好的回应，把它送进狮子张开的嘴里。",
    [action("submitReply","Put the response through the lion’s mouth|把回应投进狮头的口中","londonSubmitted",{londonSubmission:"pending",europeObject:"issueAndSlip"})],
    hold("letterHand","Take up the folded response|捏起写好的折稿"));
  beat("londonSubmitted","Submitted for editorial selection|已提交，等待编辑选择",
    "The editor will decide which letters to select. The 1713 periodical The Guardian invited readers to feed submissions into the lion at Button’s. This was a different publication from today’s Guardian. The reading sheet and your own draft record can travel with you.|哪些来信被选用，由编辑决定。1713年的期刊《卫报》曾请读者把投稿放入巴顿咖啡馆的狮口，这份期刊与今天的同名报纸各有来历。你可以带走读物样页和自己回应的留底。",
    "Coffee provided an occasion to read together, discuss and send writing into circulation.|共饮咖啡为公开读报、讨论和参与文字传播创造了场合。",
    [action("toMilan","Take the reading record to the Milan counter|带上读报与投稿的留底，前往米兰吧台","milanArrival")]);
  const animated=new Set(["londonGround","londonGroundsInPot","londonInfusing","londonBrewed","londonPoured","londonPublicSheet","londonReadAlone","londonReadShared","londonDiscussion","londonDraft","londonSubmitted"]);
  function motion(from,to,beforeHand,afterHand){
    if(from===to)return ["londonPublicSheet","londonDraft"].includes(to)&&beforeHand!==afterHand?"coffeePaper":null;
    if(!animated.has(to)||!scenes[from])return null;
    if(to==="londonSubmitted")return "coffeePost";
    if(["londonInfusing","londonPoured"].includes(to))return "coffeePour";
    if(["londonGround","londonGroundsInPot","londonBrewed","londonPublicSheet"].includes(to))return "coffeePrep";
    return "coffeePaper";
  }
  return {scenes,reply,extract,motion,floor:-.86,
    draw:(s,m,t,k)=>V2LondonRoom.draw(s,m,t,k),wide:(s,m,t,k)=>V2LondonRoom.draw(s,m,t,k,true),
    backdrop:(s,m)=>V2LondonRoom.backdrop(s,m),camera:m=>V2LondonRoom.camera(m),targets:s=>V2LondonRoom.targets(s),
    roster:s=>V2LondonRoom.roster(s),exhibit:(s,m,options)=>V2LondonRoom.exhibit(s,m,options),inspect:m=>V2LondonRoom.inspect(m)};
})();
