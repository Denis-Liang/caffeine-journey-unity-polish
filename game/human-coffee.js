"use strict";

const HumanCoffee = (() => {
  const scenes = {};
  const action = (id, label, to, set={}) => ({id, label, to, set});
  const held = (key,label) => ({type:"handoff",key,label});
  const add = (id,room,speaker,line,prop,actions,widget) => {
    scenes[id]={room,shot:room,speaker,line,prop,actions,...(widget?{widget}:{})};
  };
  const milan="Milan · at the espresso bar|米兰 · 浓缩咖啡吧", barista="Seattle · the barista|西雅图 · 咖啡师";
  add("milanArrival","milan",milan,
    "Starbucks dates Howard Schultz’s visit to the espresso bars of Milan to 1983. At this reconstructed standing counter, pull one short espresso and see which practices travel to Seattle.|据星巴克的企业史，霍华德·舒尔茨于1983年在米兰接触当地的意式咖啡吧。在这座重构的站饮吧台做一份浓缩，再看哪些做法传到了西雅图。",
    "The barista is waiting beside the machine. Select the brew group to begin.|咖啡师候在机器旁。点冲煮头，请她到机前操作。",
    [action("watchBar","Call the barista to the machine|请咖啡师到机前操作","milanDose")]);
  add("milanDose","milan",milan,
    "Once the barista is in front of the machine, tip a measure of roasted, ground coffee into the metal basket. The grounds are still dry.|等咖啡师在机前站稳，把一勺烘焙磨好的咖啡粉倒进金属粉碗。此时粉还是干的。",
    "Measure of grounds · empty basket on its rest|装粉量勺 · 支架上的空粉碗",
    [action("doseGrounds","Tip the grounds into the filter basket|把咖啡粉装进粉碗","milanDosed",{espressoDosed:true})]);
  add("milanDosed","milan",milan,
    "Take the black handle. Lift the lugs into the notches under the group and turn the handle until the filter seats.|握住黑柄，抬起手柄，把两侧卡耳对准冲煮头下的槽口，再转到锁止位置。",
    "Filled basket · bayonet ears and brew socket|装粉的粉碗 · 卡耳与机头座",
    [action("lockPortafilter","Lift and lock the portafilter|抬起手柄，旋转锁紧","milanLocked",{espressoLocked:true})]);
  add("milanLocked","milan",milan,
    "The handle has stopped turning. Set the little porcelain cup on the grate beneath both spouts.|手柄已经锁紧。将小瓷杯放在接水盘上，对准两个出液口。",
    "Twin outlets above a slotted drip tray|两孔出液嘴 · 漏水格栅",
    [action("placeCup","Place the demitasse under the spouts|把浓缩杯放到出液嘴下","milanCup",{espressoCupInPlace:true})]);
  add("milanCup","milan",milan,
    "Press the mechanical switch. The pump sends hot water through the bed of coffee. Watch the stream and the level in the cup.|按下机械开关。泵推动热水通过粉层。看一看出液的细流和杯内液面。",
    "Cup centred · the pump is off|杯口已经对正 · 泵未启动",
    [action("startPump","Start extraction|启动萃取","milanRunning",{espressoStarted:true})]);
  add("milanRunning","milan",milan,
    "Water is passing through the grounds. Soluble compounds, including caffeine, enter the cup. Stop the pump to keep this shot.|热水正在通过粉层，咖啡因等可溶成分随液体进入杯中。停止泵送，留住这一份浓缩。",
    "Pump running · teaching model of a single shot|泵送中 · 单份浓缩的教学模型",
    [action("stopPump","Stop the pump|停止萃取","milanStopped",{espressoStopped:true})]);
  add("milanStopped","milan",milan,
    "The stream has stopped. Lift the little cup by its handle, walk it to the tasting board and set it down.|液流停了。握住杯耳，端到旁边的品尝台，再放下。",
    "One shot collected · the gauge falls|已接得一份浓缩 · 压力表回落",
    [action("liftShot","Lift the finished espresso|端起萃取好的浓缩","milanBar",{espressoPulled:true})]);
  const observer="At the comparison board · modern teaching model|对照台 · 现代教学示意";
  add("milanBar","milan",observer,
    "This side of the counter is a present-day teaching comparison. Split the same collected shot equally between two matching glasses.|柜台这一侧是现代教学对照。将刚才同一份浓缩等分到两只相同的玻璃杯。",
    "One collected shot · two empty graduated glasses|一份萃取液 · 两只空刻度杯",
    [action("splitShot","Split the same shot into two equal samples|把同一份浓缩分为两份等量样品","milanSamples",{equalAliquots:true})]);
  add("milanSamples","milan",observer,
    "A and B now contain equal volumes and equal amounts of caffeine. Leave A alone. Add one matching volume of caffeine-free water to B.|甲、乙两杯现在体积相同，咖啡因总量也相同。保持甲杯不动，只给乙杯加一份等体积、不含咖啡因的水。",
    "A = 1 volume · B = 1 volume · equal caffeine amounts|甲为一份体积 · 乙为一份体积 · 咖啡因等量",
    [action("addWater","Pour the caffeine-free water into sample B|只给乙杯倒入不含咖啡因的水","milanDiluted",{dilutionAdded:true})]);
  add("milanDiluted","milan",observer,
    "B now holds two volume units. Compared with A, its caffeine per unit of volume is half as high. What happened to the total caffeine already in B?|乙杯变成两份体积，单位体积的咖啡因只有甲杯的一半。原来在乙杯里的咖啡因总量怎样了？",
    "Same shot · relative volumes A 1, B 2 · relative concentrations A 1, B ½|同份浓缩 · 相对体积甲1乙2 · 相对浓度甲1乙½",
    [action("sameAmount","The total stayed the same|总量没变","milanMenu",{dilutionRecorded:true}),action("lessCaffeine","B lost half its caffeine|乙杯少掉了一半咖啡因","milanCheck")]);
  add("milanCheck","milan",observer,
    "Trace what entered or left the glass. You added caffeine-free water and kept the whole sample. Try comparing total amount with amount per unit of volume again.|回想刚才的操作。你倒进了不含咖啡因的水，原有样品也全留在杯里。请再比较整杯总量和单位体积的含量。",
    "B rose from 1 to 2 while the control stayed at 1.|乙杯液位由1升到2，作为对照的甲杯仍是1。",
    [action("compareAgain","Compare the two glasses again|重新比较两杯","milanDiluted")]);
  add("milanMenu","milan","At the menu archive|在菜单档案前",
    "Both glasses retain the same total caffeine. Now compare a standing espresso order in Milan with what a Seattle café offered on its 1986 printed menu.|两杯的咖啡因总量仍然相同。接下来，把米兰站饮的一份浓缩与1986年西雅图咖啡馆印在菜单上的选择放在一起看。",
    "1983 contact in Milan · 1985 company founding · April 1986 shop opening · 1987 purchase of Starbucks assets and adoption of its name|1983年米兰接触 · 1985年创办公司 · 1986年4月门店开业 · 1987年收购星巴克资产并采用其名",
    [action("readMenu","Open the 1986 menu comparison|对读1986年菜单原件的摘录","milanMenuRead",{cityMenuRead:true})]);
  add("milanMenuRead","milan","Seattle Public Library · menu object|西雅图公共图书馆 · 菜单原件",
    "The menu lists espresso drinks in Solo and Doppio columns. Its breakfast special adds a muffin, fresh juice and the Seattle Post-Intelligencer to American coffee or espresso. Ordering could now include the local morning paper.|菜单把意式饮品分为 Solo 和 Doppio 两栏。早餐组合可选美式咖啡或浓缩，配松饼、鲜榨果汁和当地报纸《西雅图邮讯报》。点咖啡也可以连同本地晨报一起点。",
    "Source object · Espresso Il Giornale menu, 1986 · spl_menu_00417|原件 · 1986年 Il Giornale 菜单 · spl_menu_00417",
    [action("traceRoute","Carry the menu comparison to Seattle today|带着这组菜单对照，走进当代西雅图","seattleArrival")],{type:"cityMenu"});
  add("seattleArrival","seattle",barista,
    "Welcome. Before I take out a cup, decide how you will use this visit. A friend waits at the round table, a reading desk is free and the bus stop is outside.|欢迎。取杯前先选你想怎样用这段时间。朋友在圆桌边等你，阅读工作桌还空着，公交站就在门外。",
    "Contemporary neighbourhood café · a teaching reconstruction|当代街区咖啡馆 · 教学重构",
    [action("chooseMeet","Sit down to meet a friend|堂饮会友","seattleOrder",{cityUse:"meet",cafeStay:"stay"}),action("chooseWork","Stay to read or work alone|堂饮，独自阅读或工作","seattleOrder",{cityUse:"work",cafeStay:"work"}),action("chooseGo","Take a cup on the commute|外带通勤","seattleOrder",{cityUse:"commute",cafeStay:"go"})]);
  const orderName=m=>m.cityDrink==="latte"?["latte","拿铁"]:["espresso","浓缩"];
  add("seattleOrder","seattle",barista,m=>m.cityUse==="commute"?"I’ve taken out a paper cup, sleeve and lid for your journey. Your cup is still empty. Which drink would you like?|我已为通勤备好纸杯、杯套和杯盖。杯子还是空的，你想点哪一种？":"A porcelain cup and saucer are ready for you to use here. The cup is still empty. What would you like?|为你备好了堂饮瓷杯和托碟，杯子还是空的。你想点哪一种？",
    "Either drink contains one espresso shot. The latte also includes milk.|两款都使用一份浓缩，拿铁另加牛奶。",
    [action("orderEspresso","Order an espresso|点一份浓缩","seattleReady",{cityDrink:"espresso"}),action("orderLatte","Order a latte|点一杯拿铁","seattleReady",{cityDrink:"latte"})]);
  add("seattleReady","seattle",barista,m=>{const n=orderName(m);return ["Your ticket reads “"+n[0]+".” I can make that order now, or you can try finding it again as a returning customer.","点单上写的是“"+n[1]+"”。现在就可以制作，也可以先模拟一次回访，再点同款。"]},
    "Marked order ticket · selected service vessel|已勾选的点单 · 按用途备好的杯具",
    [action("makeOrder","Prepare the drink in the selected cup|在刚才选定的杯具中制作饮品","seattlePickup",{cityPrepared:true}),action("repeatOrder","Try ordering the same drink on a return visit|按第一次的订单再点一次","seattleRepeat")]);
  const repeat=(id,kind,label)=>action(id,label,m=>m.cityDrink===kind?"seattleReady":"seattleMismatch");
  add("seattleRepeat","seattle",barista,m=>{const n=orderName(m);return ["Your previous ticket says “"+n[0]+".” Match it on the menu before I fill your cup.","上次的点单写着“"+n[1]+"”。先在菜单上找出同款，我再往杯里倒。"]},"One ticket stays on the rail.|第一张点单留在票轨上。",
    [repeat("repeatEspresso","espresso","Repeat espresso|再点浓缩"),repeat("repeatLatte","latte","Repeat latte|再点拿铁")]);
  add("seattleMismatch","seattle",barista,"That mark would order something different. The first ticket still hangs in the rail and your cup is empty.|这次勾的是另一款。第一张点单还在票轨上，你的杯子仍是空的。","Compare the marked drink on the first ticket.|对照第一张单上的饮品。",[action("correctTicket","Check the first ticket|重新核对点单","seattleRepeat")]);
  const serviceActions=[
    {...action("carryToSeat","Carry the cup and saucer to your friend|托起杯碟，走到朋友桌边","seattleStay"),when:m=>m.cityUse==="meet"},
    {...action("carryToDesk","Carry the cup and saucer to the reading desk|托起杯碟，放在自己的工作桌旁","seattleWork"),when:m=>m.cityUse==="work"},
    {...action("carryToDoor","Carry the lidded cup towards the bus|握住带盖的纸杯，走向公交站","seattleGo"),when:m=>m.cityUse==="commute"}];
  add("seattlePickup","seattle",barista,m=>m.cityUse==="commute"?"Your drink is poured and capped for the journey. Grip the sleeve and carry the cup to the door.|饮品已倒入纸杯并盖好，适合带走。握住杯套，再走向出口。":"I’ve filled your porcelain cup. Slide one hand under the saucer and steady the cup by the ear before you move.|瓷杯里已经倒好。先用一只手托住碟底，再用另一只手稳住杯耳。",
    m=>m.cityUse==="commute"?"Lid locked · paper cup and corrugated sleeve|杯盖就位 · 纸杯与瓦楞杯套":"Glazed porcelain cup resting in its saucer|瓷杯坐在托碟的凹圈里",serviceActions,held("cityCupHand","Pick up your prepared drink|拿起备好的饮品"));
  const endCity=(id,who,line,prop,object)=>add(id,"seattle",who,line,prop,[action("toLight","Keep the object and compare the molecules|收好这件物品，去灯台比较分子","chemArrival",{coffee:"city",coffeeObject:object})]);
  endCity("seattleStay","At the shared table|共桌的朋友","Two porcelain cups share the round table. I move mine aside so we can talk face to face. Your cup and saucer will carry that meeting into the cabinet.|两只瓷杯同在圆桌上。我把自己的杯子向旁边移，让我们面对面交谈。你的瓷杯和托碟将把这次相聚带进展柜。","For here · two facing seats and two cups|堂饮会友 · 相对的座位和两杯咖啡","cityCup");
  endCity("seattleWork","At the reading desk|独自阅读的桌边","You set your cup and saucer beside the open notebook. The order buys a stretch of time to read and work without a meeting. The friend remains at the other table.|你把杯碟搁在打开的笔记本旁。这杯饮品给你独自阅读或工作留出一段时间，朋友仍在另一张桌边。","For here · one reader and one work surface|堂饮工作 · 一位读者与一处书写面","cityCup");
  endCity("seattleGo","Outside the café|门外的通勤者","The lid stays on as you leave for the bus. When your drink is finished the corrugated sleeve is the object you keep. The same kind of coffee has served a different timetable.|你端着带盖的杯子去赶车。饮品喝完后，留下的是瓦楞杯套。同一种咖啡适应了另一种城市作息。","To go · the sleeve travels with the cup|外带通勤 · 杯套随饮品上路","citySleeve");
  return {scenes,view:V2City.view,motion:V2City.motion,cityCup:V2City.cityCup,menuWidget:V2City.menuWidget};
})();

const HumanCoffeeRooms = (() => {
  const mix=(a,b,u)=>a+(b-a)*u;
  const between=(a,b,u)=>a.map((v,i)=>mix(v,b[i],u));
  const move=(p,a,b)=>{const n=Math.max(0,Math.min(1,(p-a)/(b-a)));return n*n*(3-2*n);};
  const add=(a,b)=>a.map((v,i)=>v+b[i]);
  function arc(a,b,u,lift=.08){const v=between(a,b,u);v[1]+=lift*Math.sin(Math.PI*u);return v;}
  const tau=2*Math.PI;
  const oak="#835638",ink="#453c32",ivory="#eee5ce",iron="#3a4543",brass="#aa8954";
  const phase=m=>m.workKind==="task"?(m.workPhase??1):1;

  function sidewalls(b,kind){
    const tones={vienna:["#c5b39a","#694a39","#96775b"],milan:["#c2b99e","#a89c81","#89765f"],
      seattle:["#aab4a9","#6d7970","#8d9d91"]}[kind];
    for(const sign of [-1,1]){
      const x=sign*3.65,face=x-sign*.062;
      b.box(x,1.06,.64,.11,3.90,5.80,tones[0]);
      b.box(face,-.28,.64,.041,1.12,5.80,tones[1]);
      b.box(face-sign*.035,.291,.64,.095,.066,5.80,tones[2]);
      for(let i=0;i<5;i++){
        const z=-1.61+i*1.08;
        b.box(face-sign*.026,1.14,z,.041,1.57,.043,tones[2]);
        if(kind==="vienna") b.box(face-sign*.025,1.62,z+.44,.033,.030,.83,tones[2]);
        if(kind==="seattle")b.box(face-sign*.034,.92,z+.43,.021,.83,.77,"#b9c6ba");
      }
    }
  }
  function pedestal(b,x,z,r,stone,steel){
    b.cone(x,-.040,z,r,r*.985,.084,stone,46);
    b.cone(x,-.115,z,r*.966,r*.951,.038,steel,46);
    b.cone(x,-.51,z,.061,.075,.75,steel,16);
    b.cone(x,-.747,z,.187,.096,.098,steel,20);
    for(let i=0;i<4;i++){
      const a=(i+.5)*tau/4,X=x+Math.cos(a)*r*.70,Z=z+Math.sin(a)*r*.70;
      b.beam([x,-.717,z],[X,-.798,Z],.032,steel,8);b.ball(X,-.804,Z,.050,.016,.049,steel,1);
    }
  }
  function bentChair(s,k,x,z,yaw,modern=false){
    const chair=k.meshFor("city chair/"+modern,b=>{
      const colour=modern?"#515f58":oak;
      b.cone(0,.503,0,.241,.244,.046,modern?"#967753":"#af8a5e",36);
      b.cone(0,.531,0,.216,.218,.013,modern?"#a5845c":"#b3966f",36);
      for(const dx of [-.164,.164])for(const dz of [-.145,.145])
        b.beam([dx*1.22,.015,dz*1.33],[dx,.486,dz],modern?.019:.025,colour,9);
      const pts=[[-.182,.16,-.170],[-.188,.48,-.176]];
      for(let i=0;i<=20;i++){
        const a=Math.PI-i*Math.PI/20;pts.push([.198*Math.cos(a),.713+.294*Math.sin(a),-.216-.038*Math.sin(a)]);
      }
      pts.push([.188,.48,-.176],[.182,.16,-.170]);k.line(b,pts,modern?.019:.023,colour,9);
      if(modern)b.box(0,.784,-.225,.36,.133,.034,"#8b714f");
      else{
        const inner=Array.from({length:21},(_,i)=>{const a=Math.PI-i*Math.PI/20;return [.128*Math.cos(a),.632+.195*Math.sin(a),-.224];});
        k.line(b,inner,.014,colour,7);
        k.loop(b,a=>[.213*Math.cos(a),.308,.204*Math.sin(a)],28,.013,colour);
      }
    });k.place(s,chair,x,-.829,z,yaw);
  }
  function demitasse(b,x,y,z,size=1,coffee=true){
    AtelierObjects.teacup(b,{x,y,z,radius:.101*size,height:.104*size,handle:true,liquid:coffee?.67:0,saucer:false,beverage:"coffee",tone:"#633d26"});
  }
  function service(b,x,z,size=1){
    AtelierObjects.teasaucer(b,{x,y:.012,z,radius:.104*size,height:.099*size});
    demitasse(b,x,.012,z,size);
  }
  function newspaperSheet(s,k,pos,angle){
    const packed=k.meshFor("public Vienna newspaper and reading rod",b=>{
      // Two folded leaves rise either side of the crease; their free edges
      // stay separate from the handle and the two brass spring clips.
      for(const side of [-1,1]){
        const p=(w,d,h=0)=>[side*w,.013+w*.056+h,d];
        for(const layer of [0,.0026,.0052])k.rect(b,p(.011,-.203,layer),p(.377,-.201,layer),p(.386,.206,layer),p(.013,.212,layer),layer?ivory:"#b6a78b");
        for(let column=0;column<2;column++)for(let row=0;row<13;row++){
          const left=.040+column*.158,d=-.075+row*.0195;
          const width=.118+(.014*((row*7+column*3)%3));
          k.rect(b,p(left,d,.006),p(left+width,d,.006),p(left+width,d+.003,.006),p(left,d+.003,.006),row===0?ink:"#7d7768");
        }
      }
      b.beam([0,.040,-.234],[0,.040,.319],.020,"#765034",12);
      b.ball(0,.040,.319,.026,.025,.028,"#503b2c",2);
      for(const z of [-.160,.160])b.box(0,.055,z,.082,.013,.014,brass);
      k.print(b,"ZEITUNG",-.188,.048,-.153,.300,.083,ink);
      k.print(b,"WIEN",.198,.048,-.153,.196,.073,ink);
    });k.place(s,packed,...pos,angle);
  }
  function sheetPoint(center,yaw,x,y,z){return [center[0]+Math.cos(yaw)*x+Math.sin(yaw)*z,center[1]+y,center[2]-Math.sin(yaw)*x+Math.cos(yaw)*z];}
  function vienna(s,m,k){
    const base=k.meshFor("Vienna coffeehouse reading room "+k.openBack(),b=>{
      b.box(0,-.870,-.03,8.1,.074,6.2,"#8d7360");
      if(!k.openBack()){
        sidewalls(b,"vienna");
        b.box(0,1.10,-2.13,8.0,4.05,.13,"#c3b39c");
        b.box(0,-.22,-2.035,7.9,1.17,.088,"#6e4c39");
        for(const x of [-2.29,-.36,1.57]){
          b.box(x,.93,-2.024,1.48,1.22,.054,"#b0bbc0");
          b.box(x,.74,-1.98,.031,1.13,.03,oak);
          const rim=[[x-.761,.30,-1.974],[x-.761,1.43,-1.974]];
          for(let i=0;i<=24;i++){const a=Math.PI-i*Math.PI/24;rim.push([x+.761*Math.cos(a),1.43+.37*Math.sin(a),-1.974]);}
          rim.push([x+.761,.30,-1.974]);k.line(b,rim,.039,oak,9);
          for(const z of [.01,.083])b.box(x,.314,-2.02+z,1.56,.052,.075,"#977455");
        }
        b.box(0,-.10,-1.78,6.2,.060,.375,"#8d7155");
      }
      pedestal(b,-1.40,.00,.638,"#d4d1c2",iron);pedestal(b,.79,-.03,.862,"#dfd9c6",iron);
      for(const [x,z,r] of [[-1.40,0,.638],[.79,-.03,.862]]){
        for(let i=0;i<4;i++){
          const a=-.52+i*.32;const q=(t,shift)=>[x+r*(t*.84-.46),-.007,z+r*(a+.12*Math.sin(t*4+i)+shift)];
          k.line(b,[q(0,0),q(.28,0),q(.54,.045),q(.81,.018),q(1,0)],.0025,"#aea997",4);
        }
      }
      // A low freestanding public rack has through-slots for the wooden rods.
      const x=-.39,z=.005;
      for(const dx of [-.34,.34]){
        b.beam([x+dx,-.822,z-.16],[x+dx,.041,z-.16],.021,oak,8);
        b.beam([x+dx,-.822,z+.16],[x+dx,.041,z+.16],.021,oak,8);
        b.box(x+dx,.006,z,.036,.083,.455,oak);
      }
      for(const dz of [-.180,.175])b.box(x,.017,z+dz,.706,.051,.026,oak);
      b.box(x,-.043,z,.647,.027,.355,"#976c48");
      for(let j=0;j<3;j++)b.box(x-.018,-.013+j*.006,z-.008,.59,.005,.30,"#c8bea9");
      service(b,-1.62,-.265);AtelierObjects.teasaucer(b,{x:1.29,y:.012,z:-.32,radius:.105,height:.104});
      for(const [x,z] of [[-1.73,-.07],[1.32,-.01]]){
        b.cone(x,.073,z,.049,.056,.143,"#aab7b3",16);b.cone(x,.144,z,.055,.051,.006,"#cdd1c2",16);
      }
    });k.place(s,base,0,0,0);
    const p=phase(m),beat=m.beat,solo=m.newspaperUse==="solo",shared=m.newspaperUse==="shared";
    const rack=[-.39,.040,.005],lift=[-.34,.34,.14],small=[-1.34,-.004,.125],common=[.67,-.004,.13];
    let pos=rack,yaw=0,touch=0,guestWeight=0,feet=-.50;
    if(beat==="viennaReading"&&m.heldObject==="newspaperHand"){
      pos=arc(rack,lift,move(p,.36,.95),.023);touch=move(p,.02,.34);
    }else if(beat==="viennaSolo"||beat==="viennaShared"){
      const u=move(p,.05,.91);pos=arc(lift,solo?small:common,u,.046);yaw=mix(0,solo?-.28:.22,u);touch=1;feet=mix(-.50,pos[0]-.18,u);
      guestWeight=shared?move(p,.51,.94):0;
    }else if(beat==="viennaExchange"){
      if(solo){const u=move(p,.04,.81);pos=arc(small,rack,u,.235);yaw=mix(-.28,0,u);feet=pos[0]-.18;touch=1-move(p,.80,1);guestWeight=move(p,.78,1);}
      else{pos=common;yaw=.22;touch=.75;feet=.40;guestWeight=1;}
    }
    newspaperSheet(s,k,pos,yaw);
    const grip=sheetPoint(pos,yaw,0,.040,.285),edge=sheetPoint(pos,yaw,.312,.04,-.166);
    const reader=k.station(s,feet,.705,"#6f796d","#bd916f",1,"player",{yaw:Math.PI-.31});
    const wait=[feet+.105,.17,.507];
    k.perform(s,{...reader,gaze:pos,lean:.16,reach:[{side:"right",point:between(wait,grip,touch),grip:"hold",closure:touch,aim:[0,-.22,-.97],palm:[-.90,-.1,.07]}]});
    const guestX=solo&&beat==="viennaExchange"?mix(.53,-.25,move(p,.57,1)):.58;
    const guestZ=solo&&beat==="viennaExchange"?mix(-.86,-.69,move(p,.57,1)):-.86;
    const guest=k.station(s,guestX,guestZ,"#845950","#c69571",1,"guestB",{seated:!(solo&&beat==="viennaExchange"),yaw:-.04,useExistingSeat:true});
    const at=solo&&beat==="viennaExchange"?sheetPoint(pos,yaw,0,.042,-.226):edge;
    const resting=[guestX+.22,.005,-.48];
    k.perform(s,{...guest,gaze:pos,lean:.21,reach:[{side:"left",grip:"pinch",closure:guestWeight,point:between(resting,at,guestWeight)}]});
    bentChair(s,k,.58,-.86,0);bentChair(s,k,-1.55,-.77,-.22);
    const carryCoffee=shared&&beat==="viennaExchange"?move(p,.20,.91):0;
    const companion=arc([1.29,.012,-.32],[1.05,.0,-.59],carryCoffee,.123);
    demitasse(s,...companion);
    const cups=k.station(s,mix(1.59,1.36,carryCoffee),mix(-.60,-.70,carryCoffee),"#53524c","#c3987a",1,"barista",{yaw:-.09});
    const coffeeHand=add(companion,[.118,.063,-.008]);
    const reachCoffee=beat==="viennaExchange"&&shared?move(p,.01,.18)*(1-move(p,.89,1)):0;
    k.perform(s,{...cups,gaze:pos,lean:.28,reach:[{side:"right",grip:"cupGrip",closure:reachCoffee,point:between([cups.x-.19,.13,cups.z+.19],coffeeHand,reachCoffee)}]});
    k.hotSpots.set(s,{reachRack:rack,pickup:grip,readAlone:[-1.47,.025,.28],shareSheet:[.83,.03,.30],
      returnPaper:rack,joinCoffee:[1.29,.093,-.32],toMilan:solo?[-1.62,.088,-.265]:[1.05,.09,-.59]});
  }
  function draw(s,m,room,k){
    if(room==="vienna")return vienna(s,m,k);
    return V2City.draw(s,m,room,{...k,sidewalls,pedestal,bentChair,service});
  }
  return {draw};
})();
