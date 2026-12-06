// Offline build-time conversion from the frozen content modules to a native Unity data graph.
// Run in the worktree with: node Tools/export-content.cjs
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const crypto = require("node:crypto");
const assert = require("node:assert/strict");

const root = path.resolve(__dirname, "..");
const game = path.join(root, "game");
const child = require("node:child_process");
const tag = "0bba0debc3d4352c900c4167f5fe688e9da93df7";
const expected = new Map(child.execFileSync("git",["ls-tree",tag+":game"],{cwd:root,encoding:"utf8"})
  .trim().split("\n").filter(s=>s.includes("\t")).map(line=>[line.split("\t")[1],line.split(" ")[2].split("\t")[0]]));
const cache = new Map();
function canonical(name) {
  if (cache.has(name)) return cache.get(name);
  const candidates = [path.join(game,name)];
  if(process.env.CAFFEINE_BASELINE_CACHE) candidates.push(path.join(process.env.CAFFEINE_BASELINE_CACHE,name));
  const gitHash = buf=>crypto.createHash("sha1").update("blob "+buf.length+"\0").update(buf).digest("hex");
  for(const local of candidates.filter(fs.existsSync)) {
    const bytes=fs.readFileSync(local);
    for(const test of [bytes,Buffer.from(bytes.toString("utf8").replace(/\r\n/g,"\n"))]) {
      if(gitHash(test)===expected.get(name)){ cache.set(name,test); return test; }
    }
  }
  const bytes=child.execFileSync("git",["show",tag+":game/"+name],{cwd:root,maxBuffer:64*1024*1024});
  assert.equal(gitHash(bytes),expected.get(name));
  cache.set(name,bytes);
  return bytes;
}
const file = name => canonical(name).toString("utf8");
const writes = (dest, data) => {
  const target = path.join(root, dest);
  fs.mkdirSync(path.dirname(target), {recursive:true});
  if(fs.existsSync(target) && fs.readFileSync(target,"utf8")===data)return;
  fs.writeFileSync(target, data, "utf8");
};
const json = (dest, data) => writes(dest, JSON.stringify(data, null, 2) + "\n");
const sourceCommit = "0bba0debc3d4352c900c4167f5fe688e9da93df7";
const index = file("index.html");
assert.match(index, /name="application-version" content="humanistic-studio-v3.3"/);
const loaded = [...index.matchAll(/<script\b[^>]*\bsrc="([^"]+)"/g)].map(m => m[1]);
const modules = [
  ["narrative-tea.js","TeaScenes"], ["human-salon.js","HumanSalon.scenes"],
  ["v2-london.js","V2London.scenes"], ["human-coffee.js","HumanCoffee.scenes"],
  ["v2-molecule.js","V2Molecule.scenes"], ["human-ending.js","HumanEnding.scenes"]
];
const binding = file("narrative.js").match(/const scenes = \{(.+?)\};/)[1];
assert.deepEqual(binding.split(",").map(k => k.slice(3)), modules.map(([,name]) => name));
const context = vm.createContext({});
// HumanCoffee exposes these four renderer hooks; its story constructors don't use them.
vm.runInContext("const V2City = Object.freeze({});", context);
for (const m of loaded.filter(name => [...modules.map(x => x[0]), "v2-journey.js", "human-records.js", "dossier-reader.js"].includes(name))) {
  vm.runInContext(file(m), context, {filename:m, timeout:2000});
}
const original = {};
const ownership = {};
for (const [filename,name] of modules) {
  const table = vm.runInContext(name, context);
  for (const [id, beat] of Object.entries(table)) {
    original[id] = beat;
    ownership[id] = filename;
  }
}
const {journey,records,reader,ending} = vm.runInContext(
  "({journey:V2Journey,records:HumanRecords,reader:DossierReader,ending:HumanEnding})",context);
const pair = value => {
  const parts = Array.isArray(value) ? value : String(value ?? "").split("|");
  return {en:String(parts[0] ?? ""), zh:String(parts[1] ?? parts[0] ?? "")};
};
const get = (value, marks) => typeof value === "function" ? value(marks) : value;
const condition = (key,op,value="") => ({key,op,value});
const equal = (key,value) => condition(key,"eq",value);
const yes = key => condition(key,"truthy");
const no = key => condition(key,"falsy");
const other = (key,value) => condition(key,"ne",value);
const blank = key => condition(key,"blank");
const nonblank = key => condition(key,"nonblank");
const specimen = "{londonReplyText}";

// Every variant is evaluated by the original function against its witness marks.
// Conditions describe the ordering of those same original branches for C#.
const cases = (...variants) => [...variants, []];
const cabinet = ["tea","print","city"].map(kind => [equal("cabinetFirst",kind)]);
const textTests = {
  leafInspect:{line:cases([yes("comparedLeaves")])},
  kyotoArrival:{line:cases([yes("salonKept")])},
  kyotoGuests:Object.fromEntries(["speaker","line","prop"].map(k=>[k,cases([equal("stall","eaves")])])),
  kyotoFirst:{speaker:cases([equal("invited","poet")]),line:cases([equal("invited","poet")],[equal("support","stool")]),prop:cases([equal("invited","poet")])},
  kyotoSecond:Object.fromEntries(["speaker","line","prop"].map(k=>[k,cases([equal("invited","poet")])])),
  kyotoPack:Object.fromEntries(["line","prop"].map(k=>[k,cases([equal("senchaAppreciation","ware")])])),
  salonMade:Object.fromEntries(["line","prop"].map(k=>[k,cases([equal("salonSketch","spring")])])),
  londonDiscussion:{line:cases([equal("newspaperUse","shared")])},
  londonDraft:{line:cases([equal("londonReplyKind","own"),nonblank("londonReplyText")],[equal("londonReplyKind","margin")],[equal("londonReplyKind","pass")])},
  seattleOrder:{line:cases([equal("cityUse","commute")])},
  seattlePickup:Object.fromEntries(["line","prop"].map(k=>[k,cases([equal("cityUse","commute")])])),
  seattleRepeat:{line:cases([equal("cityDrink","latte")])},
  seattleReady:{line:cases([equal("cityDrink","latte")])},
  chemArrival:{line:cases([equal("touchedAtom","O")],[equal("touchedAtom","N")])},
  cabinetArrival:{line:cases(...cabinet)}
};
function witness(predicates) {
  const m = {};
  for (const p of predicates) {
    if (p.op === "eq") m[p.key] = p.value;
    if (p.op === "truthy") m[p.key] = true;
    if (p.op === "nonblank") m[p.key] = specimen;
    if (p.op === "aligned") m[p.key] = 0;
    if (p.key === "cabinetFirst") {
      Object.assign(m,{openingObject:p.value,objectOrder:[p.value],kyotoComplete:true,invited:"poet",
        londonSubmission:"pending",europeObject:"issueAndSlip",cityUse:"work",coffeeObject:"cityCup"});
    }
  }
  return m;
}
function variants(value,id,key) {
  let tests = [[]];
  if (typeof value === "function") {
    tests = textTests[id]?.[key];
    assert.ok(tests, "Unconverted expression: "+id+"."+key);
  }
  return tests.map(when=>({when,...pair(get(value,witness(when)))}));
}
const gates = {
  setSideBySide:[no("comparedLeaves")],extraPicking:[no("extraPick")],liftLid:[no("liftedLid")],
  recordTeaCompare:[yes("teaSeenShort"),yes("teaSeenLong")],readTeaBook:[no("readSenchaBook")],
  carryToSeat:[equal("cityUse","meet")],carryToDesk:[equal("cityUse","work")],
  carryToDoor:[equal("cityUse","commute")],testAdenosine:[other("signalLigand","adenosine")],
  testCaffeine:[other("signalLigand","caffeine")],cabinet:[yes("observedAdenosine"),yes("observedCaffeine")]
};
const branches = {replyOwn:cases([nonblank("londonReplyText")]),repeatEspresso:cases([equal("cityDrink","espresso")]),
  repeatLatte:cases([equal("cityDrink","latte")]),compare:cases([condition("alignment","aligned")])};
function actionData(a,beat) {
  const gated = a.when ? gates[a.id] : [];
  assert.ok(gated, "Unknown guard "+a.id);
  const dynamic = [a.to,a.set,a.add,...Object.values(a.set||{})].some(x=>typeof x==="function");
  const cases = dynamic ? branches[a.id] : [[]];
  assert.ok(cases, "Unknown dynamic action "+a.id);
  return {id:a.id,label:variants(a.label,beat,a.id),routes:cases.map(c=>{
    const when = [...gated,...c], m = witness(when);
    if (a.when) assert.ok(a.when(m),"Invalid guard witness "+a.id);
    const set=Object.entries(get(a.set,m)||{}).map(([key,value])=>({key,value:String(get(value,m))}));
    const to=get(a.to,m);
    assert.ok(original[to],"Missing destination "+to);
    return {when,to,set,add:get(a.add,m)||""};
  })};
}
const nodes = Object.entries(original).map(([id,n])=>({
  id, source:ownership[id], room:n.room, shot:n.shot, speaker:variants(n.speaker,id,"speaker"),
  line:variants(n.line,id,"line"),prop:variants(n.prop,id,"prop"),
  widget:n.widget?{...n.widget,label:variants(n.widget.label,id,"widgetLabel")}:null,
  actions:n.actions.map(a=>actionData(a,id))
}));
const stops = journey.stops.map(([id,title,question])=>({id,title:variants(title),question:variants(question)}));

// Capture the original record reader's visible paragraphs, chronologies, source links,
// and captions; keeping a separate literal book snapshot preserves every editorial field.
function capture(read, lang) {
  function element(parent, kind, value, cls) {
    const el = {kind,value,cls,children:[],dataset:{},setAttribute(){}};
    parent?.children.push(el);
    return el;
  }
  const root = element(null,"root");
  const tr = value => pair(value)[lang];
  function btn(parent,value,fn,id) { const el=element(parent,"button",value);el.id=id;return el; }
  read(root,{element,btn,tr,art:p=>p,choose(){},back(){},resume(){}});
  function walk(entry) {return [entry,...entry.children.flatMap(walk)];}
  return walk(root);
}
const books = Object.entries(records.books).map(([id,book]) => {
  const views = (tab,lang) => capture((root,args)=>reader.drawRecord(root,id,tab,args),lang);
  const english = views("account","en"),chinese=views("account","zh");
  const labels = lang => lang.filter(x=>x.cls==="folio-tabs")[0].children;
  const tabs = labels(english).map((button,i) => {
    const tab = button.id;
    const rows = lang => {
      const layout=views(tab,lang),content=layout.find(x=>x.cls==="folio-text");
      function descend(e) { return [e,...e.children.flatMap(descend)]; }
      return descend(content).filter(x=>x.value!==undefined&&x.value!==""||x.kind==="img");
    };
    const en=rows("en"),zh=rows("zh");
    assert.equal(en.length,zh.length,id+"/"+tab);
    return {id:tab,title:{en:button.value,zh:labels(chinese)[i].value},rows:en.map((r,i)=>{
      assert.equal(r.kind,zh[i].kind);
      return {kind:r.kind,en:r.value??r.alt??"",zh:zh[i].value??zh[i].alt??"",url:r.href||"",art:r.src||""};
    })};
  });
  return {id,title:pair(book.title),kicker:pair(book.kicker),art:book.art||"",defaultTab:reader.defaultTab(id),tabs};
});
const sources=Object.values(records.sources).map(s=>({

  id:s.id,label:pair(s.label),type:pair(records.types[s.id]),why:pair(s.why),url:s.url
}));
const triggers=[];
for(const from of Object.keys(original)) for(const to of Object.keys(original)) {
  const record=reader.ending(from,to);
  if(record)triggers.push({from,to,record});
}
function cabinetData() {
  const historyKeys={
    tea:[["salon","dpmHuishan"],["kyoto","zanini1804"]],
    print:[["londonCoffee","buttonGuardian"]],city:[["seattle","seattleMenu"]]
  };
  const defaultMarks={salonKept:true,salonSketch:"spring",kyotoComplete:true,invited:"poet",senchaAppreciation:"verse",
    londonSubmission:"pending",europeObject:"issueAndSlip",cityUse:"meet",coffeeObject:"cityCup"};
  function snapshot(id,marks,lang) {
    // Execute public cabinet presentation with real owned objects so closure-private
    // impact, historical captions and chemistry receive the exact original text.
    const layout=capture((root,args)=>ending.cabinetWidget(root,{
      ...args, m:{...defaultMarks,...marks,selectedObject:id}, render(){},save(){},remember(){},showRecord(){},finishRecord(){}
    }),lang);
    const pair=layout.find(e=>e.cls==="human-evidence-pair");
    const personal=pair.children[0].children;
    const history=pair.children[1].children.filter(e=>e.kind==="p").map(e=>({
      date:e.children.find(x=>x.kind==="strong").value.replace(/ · $/,""),
      note:e.children.find(x=>x.kind==="span").value
    }));
    const comparison=layout.find(e=>e.cls==="gallery-comparison");
    const index=["tea","print","city"].indexOf(id);
    return {chemistry:personal[1].value,limit:personal.find(e=>e.cls==="human-reconstruction").value,
      impact:comparison.children.find(e=>e.kind==="ul").children[index].children[1].value,history};
  }
  function combos(groups) {
    return groups.reduce((rows,group)=>rows.flatMap(left=>group.map(right=>[...left,...right])),[[]]);
  }
  function runs(tests,f) {
    return tests.map(when=>({when,...pair(f(witness(when)))}));
  }
  const sketches=["spring","friends"].map(v=>[yes("salonKept"),equal("salonSketch",v)]);
  const bowls=["poet","porter"].map(v=>[yes("kyotoComplete"),equal("invited",v)]);
  const choice=cases([equal("senchaAppreciation","verse")],[equal("senchaAppreciation","ware")]);
  return ["tea","print","city"].map(id=>{
    const en=snapshot(id,{},"en"),zh=snapshot(id,{},"zh");
    const heading=pair(ending.names[id]);
    let casesForName, casesForAccount, casesForChemistry;
    if(id==="tea"){
      casesForName=combos([[...sketches,[]],[...bowls,[]]]);
      casesForAccount=combos([[...sketches,[]],[...bowls,[]],choice]);
      casesForChemistry=cases([yes("teaComparisonRecorded")]);
    }else if(id==="print"){
      casesForName=cases([equal("londonSubmission","pending"),equal("europeObject","issueAndSlip")]);
      casesForAccount=cases([equal("newspaperUse","shared")]);casesForChemistry=[[]];
    }else{
      casesForName=cases(...["meet","work","commute"].map(v=>[equal("cityUse",v),equal("coffeeObject",v==="commute"?"citySleeve":"cityCup")]));
      casesForAccount=cases(...["meet","work","commute"].map(v=>[equal("cityUse",v)]));
      casesForChemistry=[[]];
    }
    const history=historyKeys[id].map(([record,source],i)=>({record,source,
      gates:(record==="salon"?sketches:record==="kyoto"?bowls:[[]]).map(when=>({when})),
      date:{en:en.history[i].date,zh:zh.history[i].date},note:{en:en.history[i].note,zh:zh.history[i].note}
    }));
    return {id,group:heading,name:runs(casesForName,m=>ending.objectName(id,m)),
      account:runs(casesForAccount,m=>ending.objectAccount(id,m)),
      chemistry:casesForChemistry.map(when=>({when,en:snapshot(id,witness(when),"en").chemistry,zh:snapshot(id,witness(when),"zh").chemistry})),
      limit:{en:en.limit,zh:zh.limit},impact:{en:en.impact,zh:zh.impact},history};
  });
}
const cabinetCases=cabinetData();
const graph={sourceCommit,thesis:pair(journey.thesis),cabinetCases,entries:[{id:"personal",to:"molecule"},{id:"classroom",to:"molecule"},{id:"kyoto",to:"kyotoArrival"}],
  stops,nodes,records:books,sources,triggers};
const graphFile="UnityRemake/Assets/Resources/JourneyGraph.json";
json(graphFile,graph);
json("Documentation/ContentLock/books-source.json",records);

// Integrations that are outside the ordinary scene/action table: store an audit index
// with the exact file and function, so these gates cannot disappear in a route-only audit.
const behaviors=[
  ["slot","narrative.js","initialBeat","personal/classroom → molecule; kyoto → kyotoArrival"],
  ["handoff","narrative.js","take","Require possession of widget.key before placing, then commit after animation."],
  ["gardenWalk","garden-trail.js","route","basketWalk, jarWalk and salonCarryWalk have stations and docking radii."],
  ["panWork","pan-work.js","operation","roastTurn → turnPan and roastScorch → removePinch require two committed pan turns."],
  ["compareTea","v2-tea.js","widget","Two observations; compare only when both short and long samples are marked."],
  ["kyotoCheckpoint","narrative.js","replayPreparedTea","Save marks, walk, seen, completedRecords and evidence at a reached kyotoReady; replay with elapsed clock."],
  ["kyotoOverride","narrative.js","take","keepBowl in Kyoto-only slot reaches kyotoRevisitEnd."],
  ["archive","dossier-reader.js","ending","On a story transition consult the exact edge; mark completed and open reader; return to original beat."],
  ["archiveCabinet","human-ending.js","cabinetWidget","finishVisit completes cabinet; original opens it only if a case object is selected."],
  ["cabinetCases","human-ending.js","acquired","Require actual sketch and/or bowl, submitted copy/slip, or the appropriate urban vessel."],
  ["cabinetChoice","human-ending.js","cabinetWidget","45-degree rotate; choose first, reorder, per-object captions/drafts and history; compare when all cases acquired."],
  ["draft","v2-london.js","custom","Trim text; empty custom reply returns to revision, no publication outcome."],
  ["read-aloud","v2-journey.js","stops","Classroom questions are bound to the chapter stops."],
  ["city-menu","v2-city.js","menuWidget","1986 source menu annotations for Solo/Doppio and the Seattle breakfast with newspaper."],
  ["receptor-legend","v2-molecule.js","legend","Keep the receptor occupancy schematic and source limits. Both observations required."],
];
const archiveElements = [...new Set(books.flatMap(b=>b.tabs.flatMap(t=>t.rows.filter(r=>r.art).map(r=>r.art))).concat(books.map(b=>b.art)).filter(Boolean))];
const fullSet = new Set(nodes.map(n=>n.id));
const reachable = new Set(), queue=["molecule","kyotoArrival","kyotoRevisitEnd"];
while(queue.length) { const id=queue.pop(); if(reachable.has(id))continue;reachable.add(id);
  for(const a of original[id].actions) { const n=nodes.find(n=>n.id===id);
    queue.push(...n.actions.find(row=>row.id===a.id).routes.map(r=>r.to)); } }
assert.equal(fullSet.size,101);
assert.equal(books.length,7);assert.equal(triggers.length,10);
assert.ok(graph.thesis.en && graph.thesis.zh);
const digest = name=>crypto.createHash("sha256").update(canonical(name)).digest("hex");
const gameIndex = ["index.html","narrative.js","v2-journey.js","human-records.js","dossier-reader.js",
  ...modules.map(m=>m[0]),"garden-trail.js","pan-work.js","v2-tea.js","v2-city.js","expedition-controls.js"];
json("Documentation/ContentLock/source-index.json",{
  repository:"Denis-Liang/caffeine-journey",tag:"humanistic-studio-v3.3",sourceCommit,
  scriptLoadOrder:loaded,sceneNamespaces:modules.map(([file,namespace])=>({file,namespace})),
  keyFiles:gameIndex.map(file=>({file:"game/"+file,sha256:digest(file)})),archiveElements,
  behaviors:behaviors.map(([id,file,entry,note])=>({id,file:"game/"+file,entry,note})),
  reachability:{method:"Graph edges with at least one guard witness plus native Kyoto keepBowl override",
    reachable:[...reachable].sort(),unreached:[...fullSet].filter(id=>!reachable.has(id))}
});
function table(lines){return lines.map(c=>"| "+c.join(" | ")+" |").join("\n");}
const counts = Object.fromEntries(modules.map(([k])=>[k,nodes.filter(n=>ownership[n.id]===k).length]));
const actionCount = nodes.reduce((n,x)=>n+x.actions.length,0);
const rows=nodes.map(n=>[n.id,n.room,n.widget?.type||"—",n.actions.map(a=>
  a.id+" → "+[...new Set(a.routes.map(r=>r.to))].join(" / ")).join(" · ")||"展柜操作",n.source]);
writes("Documentation/ContentLock/EVENT_MAP.md",[
  "# 冻结事件与转移", "",
  "分支守卫、取证、状态赋值、各语言原文见 JourneyGraph.json。表中列出源代码声明的方向。京都重访模式下 keepBowl 前往 kyotoRevisitEnd。", "",
  table([["事件","空间","器物面板","操作与方向","模块"],["---","---","---","---","---"],...rows]),""
].join("\n"));
const manifest={nodes:nodes.length,reachable:reachable.size,actions:actionCount,transitionVariants:nodes.reduce((n,x)=>n+x.actions.reduce((t,a)=>t+a.routes.length,0),0),
  sources:sources.length,archives:books.length,recordTabs:books.reduce((a,b)=>a+b.tabs.length,0),automaticRecordEdges:triggers.length,
  widgets:[...new Set(nodes.map(n=>n.widget?.type).filter(Boolean))],moduleCounts:counts};
json("Documentation/ContentLock/summary.json",manifest);
json("Evidence/Content/graph-equivalence.json",require("./verify-content.cjs")({graph,original,ending,pair,get}));
console.log(JSON.stringify(manifest));


