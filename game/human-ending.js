"use strict";

const HumanEnding = (() => {
  const names = {
    tea:"East Asian tea gathering|东亚茶会",
    print:"The public reading table|公共读报桌",
    city:"The urban coffee counter|城市咖啡吧"
  };
  const ids = Object.keys(names);
  const question = "What did extraction make possible, and what did people decide to do together?|萃取让什么成为可能？又是人们自己决定一起做什么？";
  const collectedSketch = m=>m.salonKept && ["spring","friends"].includes(m.salonSketch);
  const collectedBowl = m=>m.kyotoComplete && ["poet","porter"].includes(m.invited);
  function acquired(m) {
    return {
      tea: Boolean(collectedSketch(m)||collectedBowl(m)),
      print: m.londonSubmission==="pending" && m.europeObject==="issueAndSlip",
      city: ["meet","work","commute"].includes(m.cityUse) && m.coffeeObject===(m.cityUse==="commute"?"citySleeve":"cityCup")
    };
  }
  function display(m) {
    const saved=Array.isArray(m.objectOrder)?m.objectOrder:[];
    const order=[...new Set([...saved.filter(k=>ids.includes(k)),...ids])];
    const available=acquired(m);
    const selected=available[m.selectedObject]?m.selectedObject:order.find(k=>available[k])||"";
    return {order,available,selected,rotation:Number.isFinite(m.objectRotation)?m.objectRotation:0};
  }
  function objectName(key,m) {
    if (!acquired(m)[key]) return names[key];
    if (key==="tea") {
      if (collectedSketch(m)&&collectedBowl(m)) return "Sketch and sencha bowl|画稿与煎茶碗";
      return collectedBowl(m)?"Roadside sencha bowl|路边煎茶碗":"Huishan sketch|惠山小稿";
    }
    if (key==="print") return "Issue and reply slip|读物与投稿存根";
    return m.cityUse==="commute"?"Commuter’s sleeve|通勤杯套":"Porcelain cup and saucer|堂饮瓷杯与托碟";
  }
  const joinCopy = items => {
    const pairs=items.map(item=>item.split("|"));
    return [pairs.map(p=>p[0]).join(" "),pairs.map(p=>p[1]).join("")];
  };
  function objectAccount(key,m) {
    if (key==="tea") {
      const parts=[];
      if(collectedSketch(m)) parts.push(m.salonSketch==="spring"
        ?"My sketch leaves the spring and pines more room than the human figures.|我的画让泉水与松林占了比人物更大的篇幅。"
        :"I made room in my sketch for the friends and for the person tending the kettle.|我让友人和照看茶水的人都进入画面。");
      if(collectedBowl(m)) parts.push(m.invited==="poet"
        ?"The poet drank first, then took the pole so the carrier could receive a bowl.|诗客先喝了茶，又扶住担子，让挑担人也能接碗。"
        :"The carrier had to set the load down before taking the first bowl. The next seat was for the poet.|挑担人先卸下重量，才接得住第一碗。接下来把座位让给诗客。");
      if(collectedBowl(m) && m.senchaAppreciation==="verse")
        parts.push("We read the verse slip after serving.|奉茶之后，我们一起读了诗笺。");
      if(collectedBowl(m) && m.senchaAppreciation==="ware")
        parts.push("We turned the emptied bowl to examine its foot and glaze.|喝完，我们转过空碗，一起看圈足和釉面。");
      return joinCopy(parts);
    }
    if(key==="print")return joinCopy([m.newspaperUse==="shared"
      ?"I placed the issue between two readers so we could discuss the same passage.|我把读物放在两位读者之间，好让我们讨论同一段文字。"
      :"I read at the small table, then returned the issue so the next reader could use it.|我在小桌上独读，又把读物归还给下一位读者。",
      "My reply went into the lion’s mouth. I kept its slip while it awaited the editor’s choice.|我的回应从狮口投入，存根留在手中，稿件仍等候编辑挑选。"]);
    return {meet:"I stayed with a friend. Two open cups and a chair made time for conversation.|我留下会友，两只开口瓷杯和一个座位为交谈留出了时间。",work:"I chose a seat to read or work alone. The porcelain cup and saucer stayed beside my page.|我选了独自读写的座位，把瓷杯和托碟放在手边的书页旁。",commute:"I took the lidded paper cup to my bus. The sleeve travelled with me and is the part I kept.|我把带盖纸杯带上通勤巴士，留下了一路握着的杯套。"}[m.cityUse];
  }
  const impact={
    tea:"Hospitality and aesthetic cultivation|待客礼仪与审美修养",
    print:"Public reading and discussion|公共阅读与思想交流",
    city:"Urban consumption and social habits|城市消费与社交习惯"
  };
  const history={
    tea:[{record:"salon",source:"dpmHuishan",when:"1518 · Huishan|1518 年 · 惠山",note:"A gathering became a handscroll, a preface and poems.|一次雅集留下画卷、序文与诗。",applicable:collectedSketch},
      {record:"kyoto",source:"zanini1804",when:"Edo Japan · 1804|江户日本 · 1804 年",note:"Japanese publication gave selected Chinese tea writings a new readership, after Baisaō’s lifetime.|卖茶翁身后，日本刊行所选中国茶书，让新的读者能够继续研读。",applicable:collectedBowl}],
    print:[{record:"londonCoffee",source:"buttonGuardian",when:"1713 · Button’s, London|1713 年 · 伦敦巴顿咖啡馆",note:"Readers could submit writing through the lion’s head for the periodical The Guardian to consider.|读者可经狮头投稿，供当时的期刊《卫报》挑选。"}],
    city:[{record:"seattle",source:"seattleMenu",when:"1986 · Seattle|1986 年 · 西雅图",note:"The menu kept Italian drink names while offering a breakfast with a local newspaper.|菜单保留意式饮品名称，也把本地报纸纳入早餐组合。"}]
  };
  function chemistry(key,m) {
    if(key==="tea")return m.teaComparisonRecorded
      ?"Hot water extracted caffeine and other soluble compounds. Changing just the contact time let me compare the infusions.|热水浸出咖啡因等可溶成分。我只改变接触时间，对照两份茶汤。"
      :"I divided one leaf infusion between guests. The colour alone cannot measure its caffeine.|我把一壶散叶茶分给客人。单凭汤色量不出咖啡因。";
    if(key==="print")return "Ground coffee met hot water before I poured it. Serving the brew made the coffee available to readers at the table.|咖啡粉先与热水接触，煮出的饮料才被倒进杯子，送到读者桌上。";
    return "The machine drove hot water through the grounds. In equal aliquots, adding plain water increased volume and lowered concentration while the amount of caffeine stayed the same.|热水在压力下通过咖啡粉。等分萃取液后，只向一杯加清水：体积增大、浓度降低，咖啡因总量保持。";
  }
  const limit={
    tea:"The drawing and serving order are game reconstructions.|小稿与奉茶的先后为游戏重构。",
    print:"The room, passage and submitted reply are reconstructions. The historical periodical kept editorial discretion.|室内布置、读物短文与玩家投稿为重构。历史上的选稿由编辑决定。",
    city:"The store, people and this order are contemporary reconstructions.|这家门店、顾客和这次点单是当代情境重构。"
  };
  function cabinetLine(m) {
    const v=display(m);
    if(m.openingObject && v.order[0]===m.openingObject && v.available[m.openingObject])
      return joinCopy([impact[m.openingObject],question]);
    return question;
  }
  function chemLine(m) {
    if (m.touchedAtom === "O") return "Find the two carbonyl oxygens you touched in the leaf. Turn the coffee tracing until both oxygens and all the bonds match the tea model.|找出你在叶片模型里碰过的两处羰基氧。转动咖啡样的描图，让两处氧和每一条键都与茶样重合。";
    if (m.touchedAtom === "N") return "Find the four ring nitrogens you touched in the leaf. Turn the coffee tracing until those four positions and all the bonds match the tea model.|找出你在叶片模型里碰过的四个环氮。转动咖啡样的描图，让四处氮和每一条键都与茶样重合。";
    return "Both drawings have the formula C₈H₁₀N₄O₂. Rotate the coffee tracing over the fixed tea model and check how the atoms are connected.|两张图都写着 C₈H₁₀N₄O₂。转动咖啡样的描图，对照固定的茶样，检查原子之间如何连接。";
  }
  const chem = {room:"chemistry",shot:"chem",speaker:"At the light table|分子灯台"};
  const scenes = {
    chemArrival:{...chem,line:chemLine,prop:"C₈H₁₀N₄O₂ · modern structural models|C₈H₁₀N₄O₂ · 当代结构模型",
      widget:{type:"rotate",key:"alignment",step:45,initial:90},
      actions:[{id:"compare",label:"Compare the atoms and bonds|对照原子与化学键",
        to:m=> Number.isFinite(m.alignment) && m.alignment%360===0 ? "chemIdentical" : "chemOffset"}]},
    chemOffset:{...chem,
      line:"The carbonyls cast two outlines. The formula alone leaves more than one possible arrangement. Turn the tracing and check the bonds again.|羰基旁还看得到两道轮廓。只凭分子式，原子仍可能有不同的连接方式。再转一转描图，检查每条键。",
      prop:"Tea model fixed · coffee tracing movable|茶样固定 · 咖啡样可转动",
      actions:[{id:"rotateAgain",label:"Take the edge and turn again|捏住边缘，再试一次",to:"chemArrival"}]},
    chemIdentical:{...chem,
      line:"All the atoms and bonds coincide. Both plants contain caffeine. When tea steeps, some caffeine and tea polyphenols enter the water. The colour alone cannot measure the caffeine in a cup.|原子和化学键都重合了。两种植物里都有咖啡因。浸泡茶叶时，部分咖啡因及茶多酚进入水中。只看汤色量不出杯中的咖啡因。",
      prop:"One molecular structure · different occasions for drinking|同一分子结构 · 不同饮用场合",
      actions:[{id:"openMechanism",label:"Try the modern receptor comparison|试一试现代受体对照",to:"signalArrival",set:{structureMatched:true},add:"matchedStructure"}]},
    cabinetArrival:{room:"cabinet",shot:"cabinet",speaker:"The next visitor|下一位来客",line:cabinetLine,
      prop:"Choose the object the next visitor will see first.|选一件物品，让下一位来客先看到它。",
      widget:{type:"cabinet"},actions:[]},
  };
  function cabinetWidget(root,{m,tr,element,btn,render,save,remember,showRecord,finishRecord}) {
    const {order,available,selected,rotation} = display(m);
    m.objectOrder = order;
    m.selectedObject = selected;
    const frame = element(root,"div",undefined,"human-cabinet");
    const row = element(frame,"div",undefined,"object-list");
    const update = id => {save();render();if (id) root.querySelector('[data-id="'+id+'"]')?.focus({preventScroll:true});};
    for (const id of order) {
      const label = tr(objectName(id,m))+(available[id] ? "" : " · "+tr("not collected|未取得"));
      const tab = btn(row,label,()=>{
        m.selectedObject=id;
        m.objectRotation=0;
        m.captionEditor="";
        update(id);
      },id);
      tab.disabled=!available[id];
      tab.setAttribute("aria-pressed",String(id===selected));
    }
    if (!selected) {
      element(frame,"p",tr("The three places are empty. A visit to a gathering can leave an object here.|三处展位都空着。走完一次相聚，才会带回相应的物件。"),"cab-label");
      return;
    }
    const pair=element(frame,"div",undefined,"human-evidence-pair");
    const own=element(pair,"section");
    element(own,"h3",tr("Chemistry observed|我观察到的化学过程"));
    element(own,"p",tr(chemistry(selected,m)));
    element(own,"h3",tr("Cultural practice|我的文化实践"));
    element(own,"p",tr(objectAccount(selected,m)));
    if(selected==="print" && m.londonReplyKind){
      const reply=m.londonReplyKind==="own"?m.londonReplyText:
        tr(m.londonReplyKind==="margin"?"Let the next reader add a mark.|也让下一位读者添上记号。":"Pass the sheet on unmarked.|把没有记号的读物传给下一位。");
      if(reply)element(own,"blockquote",reply,"human-player-caption");
    }
    element(own,"p",tr(limit[selected]),"human-reconstruction");
    const records=element(pair,"section");
    element(records,"h3",tr("Evidence of adaptation|在地改造的证据"));
    for (const entry of history[selected].filter(entry=>!entry.applicable||entry.applicable(m))) {
      const line=element(records,"p");
      element(line,"strong",tr(entry.when)+" · ");
      element(line,"span",tr(entry.note));
      const dossier = typeof DossierReader==="undefined" ? null : DossierReader.records()[entry.record];
      const source = dossier?.reading?.find(ref=>ref.id===entry.source);
      if (source) {
        const a=element(line,"a",tr(source.label));
        a.href=source.url; a.target="_blank"; a.rel="noopener noreferrer";
      }
      const b=btn(line,tr("Open record|打开档案"),()=>showRecord(entry.record),"record-"+entry.record);
      b.className="human-record-link";
    }
    if (ids.every(id=>available[id])) {
      const compare=element(frame,"details",undefined,"gallery-comparison");
      compare.open=Boolean(m.galleryCompared);
      element(compare,"summary",tr("Compare the three cultural outcomes|并排比较三种文化影响"));
      const list=element(compare,"ul");
      for(const id of ids){const item=element(list,"li");element(item,"strong",tr(names[id]));element(item,"span",tr(impact[id]));}
      element(compare,"p",tr(V2Journey.thesis));
      compare.ontoggle=()=>{if(m.galleryCompared!==compare.open){m.galleryCompared=compare.open;save();}};
    }
    const tools=element(frame,"div",undefined,"cab-tools");
    btn(tools,tr("Turn object|转动物件"),()=>{
      m.objectRotation=(rotation+45)%360; update("turn");
    },"turn");
    const first=m.openingObject===selected && order[0]===selected;
    const rank=btn(tools,tr(first?"First in the cabinet|已放在首位":"Put this object first|把这件放到首位"),()=>{
      m.objectOrder=[selected,...order.filter(k=>k!==selected)];
      m.openingObject=selected; m.objectRotation=0;
      m.personalCaption=m.humanCaptions?.[selected]||"";
      remember?.();update("offerFirst");
    },"offerFirst");
    rank.disabled=first;
    if (m.humanCaptions?.[selected]) {
      const q=element(own,"blockquote",m.humanCaptions[selected],"human-player-caption");
      q.setAttribute("aria-label",tr("My interpretation|我的解读"));
    }
    const edit=btn(tools,tr("Write my interpretation|题一句自己的解读"),()=>{
      m.captionEditor=m.captionEditor===selected?"":selected;update();
      root.querySelector("#human-caption")?.focus({preventScroll:true});
    },"caption");
    edit.setAttribute("aria-expanded",String(m.captionEditor===selected));
    if (m.captionEditor===selected) {
      const editor=element(frame,"div",undefined,"human-caption-editor");
      const label=element(editor,"label",tr("My interpretation of this object|我对这件物品的解读"));
      const input=element(label,"textarea");
      input.id="human-caption";input.maxLength=180;input.rows=2;
      input.value=m.humanCaptionDrafts?.[selected]??m.humanCaptions?.[selected]??"";
      input.oninput=()=>{(m.humanCaptionDrafts??={})[selected]=input.value;save();};
      btn(editor,tr("Attach caption|保存题记"),()=>{
        (m.humanCaptions??={})[selected]=input.value.trim();
        if (selected===m.openingObject) m.personalCaption=m.humanCaptions[selected];
        m.captionEditor="";remember?.();update("caption");
      },"pinCaption");
    }
    btn(tools,tr("Finish my visit|完成本次参观"),()=>finishRecord("cabinet"),"finishVisit");
  }
  return {names,scenes,display,acquired,collectedSketch,collectedBowl,objectName,objectAccount,cabinetWidget,question};
})();
