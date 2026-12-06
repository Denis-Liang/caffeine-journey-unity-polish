"use strict";
// A teaching diagram rendered on the comparison bench. Its geometry represents
// competition at one site, with no claim about receptor shape or docking pose.
const V2Molecule = (() => {
  const modern={room:"chemistry",shot:"signalBench",speaker:"Modern observation · adenosine signalling|现代观察 · 腺苷信号",widget:{type:"signalLegend"}};
  const actions=[
    {id:"testAdenosine",label:"Place adenosine at the available site|让腺苷与空位结合",to:"signalAdenosine",when:m=>m.signalLigand!=="adenosine",set:{signalLigand:"adenosine",observedAdenosine:true}},
    {id:"testCaffeine",label:"Compare the same site with caffeine|换成咖啡因，观察同一位点",to:"signalCaffeine",when:m=>m.signalLigand!=="caffeine",set:{signalLigand:"caffeine",observedCaffeine:true}},
    {id:"cabinet",label:"Take the comparison to the cabinet|带着对照结果走到展柜",to:"cabinetArrival",when:m=>m.observedAdenosine&&m.observedCaffeine,set:{comparedSignal:true}}
  ];
  const prop="One receptor site · two conditions · schematic|同一受体位点 · 两种条件 · 教学示意";
  const scenes={
    signalArrival:{...modern,line:"As we stay awake, adenosine signalling contributes to the pressure to sleep. Try each molecule at the same receptor site.|保持清醒时，腺苷信号参与形成睡眠压力。让两种分子分别占据同一受体位点，看看结果。",prop,actions},
    signalAdenosine:{...modern,line:"Adenosine occupies this available receptor. The illuminated path stands for adenosine signalling in this comparison.|腺苷占据可用的受体。亮起的路径表示这项对照中的腺苷信号。",prop,actions},
    signalCaffeine:{...modern,line:"Caffeine can occupy adenosine receptors without activating them like adenosine. This temporary interference helps explain alertness. The historical choices still belong to the people around each table.|咖啡因可以占据腺苷受体，却不会像腺苷那样激活它。这种暂时的拮抗有助于解释提神作用。桌旁的人如何待客、读报或消费，要从各自的历史中找证据。",prop,actions}
  };
  function legend(root,{m,tr,element}){
    const group=element(root,"div",undefined,"signal-legend");
    for(const [label,seen,color] of [
      ["Adenosine · signal|腺苷 · 传递信号",m.observedAdenosine,"#38867a"],
      ["Caffeine · antagonist|咖啡因 · 拮抗",m.observedCaffeine,"#ad6844"]]){
      const line=element(group,"span",(seen?"✓ ":"")+tr(label));
      line.style.setProperty("--key",color);
    }
    element(group,"small",tr("Shapes stand for occupancy. Modern diagram, not a docking simulation.|形状代表位点是否被占据。现代机制示意，并非分子对接模拟。"));
  }
  function draw(mesh,m){
    const ad=m.signalLigand==="adenosine", caf=m.signalLigand==="caffeine";
    const green="#498c7b", rust="#b66d47", brass="#c4a771", slate="#344a46";
    mesh.box(0,-.10,0,3.6,.16,2.1,"#8a7558");
    mesh.box(0,-.013,0,3.53,.04,2.04,"#47625b");
    for(const x of [-1.63,1.63])for(const z of [-.87,.87])mesh.cone(x,.014,z,.026,.026,.012,brass,12);
    // Both molecular tokens have a common seating diameter. The two
    // comparison wells remain visible, including the empty source well.
    function well(x,color){
      mesh.cone(x,.028,.42,.29,.30,.05,brass,40);
      mesh.cone(x,.056,.42,.263,.263,.008,color,40);
    }
    function token(x,z,color,marks){
      mesh.cone(x,.115,z,.16,.193,.12,color,36);
      mesh.cone(x,.188,z,.195,.17,.024,color,36);
      for(let i=0;i<marks;i++)mesh.ball(x+(i-(marks-1)/2)*.056,.209,z,.018,.010,.018,"#eedfc2",0);
    }
    well(-1.17,"#314c43");well(1.17,"#4f4338");
    if(!ad)token(-1.17,.42,green,1);
    if(!caf)token(1.17,.42,rust,2);
    const z=-.26;
    mesh.cone(0,.022,z,.255,.258,.03,"#263e39",40);
    for(let i=0;i<25;i++){
      const a=(-.10+i/24*1.20)*Math.PI, b=(-.10+(i+1)/24*1.20)*Math.PI;
      const point=t=>[.34*Math.cos(t),.115,z-.33*Math.sin(t)];
      mesh.beam(point(a),point(b),.086,brass,12);
    }
    if(ad||caf)token(0,z,ad?green:rust,ad?1:2);
    for(let i=0;i<5;i++)mesh.ball((i-2)*.105,.035,-.81,.032,.021,.032,ad?"#c9e8a5":slate,1);
    return {camera:{eye:[.53,2.15,2.45],target:[0,.035,-.01],fov:43},targets:{testAdenosine:[-1.17,.16,.42],testCaffeine:[1.17,.16,.42]}};
  }
  return {scenes,legend,draw};
})();
