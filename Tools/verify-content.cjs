"use strict";
const assert = require("node:assert/strict");

// Compare the table-driven port to executable reference callbacks from the pinned tag.
// These are content tests independent of Unity and of its C# condition evaluator.
module.exports = function verify({graph,original,ending,pair,get}) {
  let assertions=0;
  function same(actual,wanted,id) {
    assertions++;
    assert.deepEqual(JSON.parse(JSON.stringify(actual)),JSON.parse(JSON.stringify(wanted)),id);
  }
  function allMatch(predicates,marks) {
    return predicates.every(p=>{
      const value=marks[p.key];
      switch(p.op) {
        case "eq":return String(value)===p.value;
        case "ne":return String(value)!==p.value;
        case "truthy":return !!value;
        case "falsy":return !value;
        case "nonblank":return String(value??"").trim().length>0;
        case "blank":return String(value??"").trim().length===0;
        case "aligned":return Number.isFinite(value)&&value%360===0;
        default:throw Error("Unknown condition "+p.op);
      }
    });
  }
  function readText(cases,m) {
    const row=cases.find(c=>allMatch(c.when,m));
    assert.ok(row,"No matching text variant");
    const insert=s=>s==="{londonReplyText}"?String(m.londonReplyText??"").trim():s;
    return {en:insert(row.en),zh:insert(row.zh)};
  }
  const values = {
    comparedLeaves:[true,false],extraPick:[true,false],liftedLid:[true,false],teaSeenShort:[true,false],teaSeenLong:[true,false],
    salonKept:[true,false],stall:["eaves","road"],invited:["poet","porter"],support:["stool","pole"],readSenchaBook:[true,false],
    salonSketch:["spring","friends"],senchaAppreciation:["ware","verse"],newspaperUse:["shared","solo"],
    londonReplyKind:["own","margin","pass"],londonReplyText:["  我的回应 | My reply.  ","  ","","{londonReplyText}"],
    cityUse:["meet","work","commute"],cityDrink:["espresso","latte"],signalLigand:["adenosine","caffeine"],
    observedAdenosine:[true,false],observedCaffeine:[true,false],touchedAtom:["O","N"],alignment:[0,45,90,360,-360,405],
    openingObject:["tea","city","print"],objectOrder:[["print","tea","city"],["city","print","tea"],["tea","city","print"]],
    kyotoComplete:[true,false],londonSubmission:["pending",""],europeObject:["issueAndSlip",""],coffeeObject:["cityCup","citySleeve"],
    teaComparisonRecorded:[true,false]
  };
  let seed=62639;
  function next() { seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed; }
  const samples=[{}];
  for(const id of ["tea","print","city"]) {
    samples.push({openingObject:id,objectOrder:[id],salonKept:true,salonSketch:"spring",kyotoComplete:true,
      invited:"poet",cityUse:"work",coffeeObject:"cityCup",europeObject:"issueAndSlip",londonSubmission:"pending"});
  }
  for (const [k,vs] of Object.entries(values)) for(const v of vs)samples.push({[k]:v});
  for(let i=0;i<512;i++) {
    const m={};
    for(const [k,vs] of Object.entries(values)){
      const draw=next()%(vs.length+1);
      if(draw<vs.length)m[k]=vs[draw];
    }
    samples.push(m);
  }
  const actionCoverage=new Set(),textCoverage=new Set(), routes = new Set();
  for(const m of samples) {
    const display=ending.display(m);
    m.cabinetFirst=m.openingObject&&m.openingObject===display.order[0]&&display.available[m.openingObject]?m.openingObject:"";
    for(const node of graph.nodes) {
      const baseline=original[node.id];
      for(const prop of ["line","speaker","prop"]) {
        const expected=pair(get(baseline[prop],m));
        same(readText(node[prop],m),expected,node.id+" "+prop);
        textCoverage.add(node.id+":"+prop+":"+node[prop].findIndex(x=>allMatch(x.when,m)));
      }
      for(let i=0;i<node.actions.length;i++) {
        const a=node.actions[i],reference=baseline.actions[i],route=a.routes.find(o=>allMatch(o.when,m));
        const enabled=!reference.when||Boolean(reference.when(m));
        same(!!route,enabled,node.id+"/"+a.id+" availability");
        if(!enabled)continue;
        actionCoverage.add(node.id+"/"+a.id);
        routes.add(node.id+"/"+a.id+"/"+a.routes.indexOf(route));
        const expectedSet=Object.entries(get(reference.set,m)||{}).map(([key,v])=>({key,value:String(get(v,m))}));
        same(route.set,expectedSet,node.id+"/"+a.id+" setters");
        same(route.to,get(reference.to,m),node.id+"/"+a.id+" dest");
        same(route.add,get(reference.add,m)||"",node.id+"/"+a.id+" evidence");
        same(readText(a.label,m),pair(get(reference.label,m)),node.id+"/"+a.id+" label");
      }
    }
    for(const c of graph.cabinetCases){
      same(readText(c.name,m),pair(ending.objectName(c.id,m)),"cabinet "+c.id+" name");
      same(readText(c.account,m),pair(ending.objectAccount(c.id,m)),"cabinet "+c.id+" account");
    }
  }
  const actionTotal=graph.nodes.reduce((sum,n)=>sum+n.actions.length,0);
  const routeTotal=graph.nodes.reduce((sum,n)=>sum+n.actions.reduce((v,a)=>v+a.routes.length,0),0);
  same(actionCoverage.size,actionTotal,"Every original action must have an enabled sample");
  same(routes.size,routeTotal,"Every lowered route must execute in a reference comparison");
  const textTotal=graph.nodes.reduce((sum,n)=>sum+n.line.length+n.speaker.length+n.prop.length,0);
  same(textCoverage.size,textTotal,"Every lowered line/speaker/prop variant must match baseline");
  return {source:graph.sourceCommit,sampleStates:samples.length,comparisons:assertions,distinctActions:actionCoverage.size,
    executedActionVariants:routes.size,executedNodeTextVariants:textCoverage.size,
    scope:"Offline comparison to the original callbacks. Excludes Unity input, traversal, rendering, persistence, and performance."};
};

