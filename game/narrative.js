"use strict";
(() => {
  const $ = (s) => document.querySelector(s);
  const L = window.CaffeineLanguage;
  const rooms = NarrativeStage.rooms;
  const pick = (v, m) => (typeof v === "function" ? v(m) : v);
  function tr(v, m = state?.marks || {}) {
    const val = pick(v, m);
    const parts = Array.isArray(val) ? val : String(val ?? "").split("|");
    return String(parts[L.current === "zh" ? 1 : 0] ?? parts[0] ?? "");
  }
  const captionNames = HumanEnding.names;
  const scenes = {...TeaScenes,...HumanSalon.scenes,...V2London.scenes,...HumanCoffee.scenes,...V2Molecule.scenes,...HumanEnding.scenes};
  const keys = Object.fromEntries(["personal","classroom","kyoto"].map(k=>[k,"humanistic-v2-"+k]));
  const route = V2Journey.stops;
  const chapterFor = V2Journey.chapter;
  const thesis = V2Journey.thesis;
  // Keep each bookmark usable in this tab if the browser denies persistent storage.
  const temporaryStorage = { localStorage: new Map(), sessionStorage: new Map() };
  function read(key, area = "localStorage") {
    try {
      const raw = temporaryStorage[area].has(key)
        ? temporaryStorage[area].get(key)
        : window[area].getItem(key);
      return JSON.parse(raw);
    } catch {
      return null;
    }
  }
  function write(key, value, area = "localStorage") {
    const raw = JSON.stringify(value);
    try {
      window[area].setItem(key, raw);
      temporaryStorage[area].delete(key);
      return true;
    } catch {
      temporaryStorage[area].set(key, raw);
      return false;
    }
  }
  const fresh = (id) => ({
    version: 2,
    beat: id,
    marks: {},
    seen: [id],
    evidence: [],
    history: [],
    walk: {},
    free: false,
    holding: "",
    panel: "",
    clock: 0,
    photos: {},
    epilogues: [],
    completedRecords: [],
    pendingRecord: "",
    handoffTrail: [],
  });
  const initialBeat = which => which === "kyoto" ? "kyotoArrival" : "molecule";
  function loadSlot(which) {
    const saved=read(keys[which]);
    if (!saved || saved.version!==2 || !Object.hasOwn(scenes,saved.beat) || !saved.marks || !Array.isArray(saved.seen))
      return fresh(initialBeat(which));
    const clean={...fresh(saved.beat), ...saved};
    clean.seen=saved.seen.filter(id=>Object.hasOwn(scenes,id));
    clean.completedRecords=(Array.isArray(saved.completedRecords)?saved.completedRecords:[]).filter(id=>Object.hasOwn(DossierReader.records(),id));
    clean.pendingRecord=clean.completedRecords.includes(saved.pendingRecord)?saved.pendingRecord:"";
    return clean;
  }
  let dossierKey = "", dossierTab = "account", dossierOrigin = "", notesReturn = null;
  let slot = "personal",
    state = loadSlot(slot),
    playing = false,
    stage = null,
    panelKind = "",
    hints = 0,
    saveOK = true,
    saveTimer,
    clockAt = 0,
    cutTimer;
  const prefs = read("humanistic-v2-settings") || {};
  let lowerResolution=read("humanistic-studio-v3-graphics")?.scaled===true;
  let reduced = prefs.reduced ?? matchMedia("(prefers-reduced-motion: reduce)").matches,
    sound = !!prefs.sound,
    audio,
    voice = null;
  const mark = () => state.marks;
  const titleFor = (room) => tr(rooms[room][1]);
  const btn = (parent, label, fn, id) => {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = label;
    if (id) b.dataset.id = id;
    b.onclick = fn;
    parent.append(b);
    return b;
  };
  function element(parent, tag, txt, cls) {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (txt !== undefined) el.textContent = txt;
    parent.append(el);
    return el;
  }
  function clock() {
    const now = performance.now();
    if (playing && clockAt && !document.hidden) state.clock += Math.min(now - clockAt, 60000);
    clockAt = now;
  }
  function save() {
    if (!playing) return;
    clock();
    if (stage && stage.room) state.walk[stage.room] = { ...stage.walk, closeYaw: stage.closeYaw };
    const persisted=write(keys[slot], state);
    if(saveOK!==persisted){
      saveOK=persisted;
      showSaveStatus();
    }
    write("humanistic-v2-active", slot, "sessionStorage");
  }
  function dirty() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(save, 180);
  }
  window.addEventListener("pagehide", save);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) save();
    clockAt = performance.now();
  });
  const chosen = () => scenes[state.beat];
  const actions = () => chosen().actions.filter((a) => !a.when || a.when(mark()));
  function frame() {
    if (!stage) stage = new NarrativeStage.Stage($("#world"), dirty);
    stage.renderer.pixelScale=lowerResolution ? .68 : 1;
    if (state.free && stage.shot !== "wide") clearPendingHands();
    stage.set(
      chosen(),
      {
        ...mark(),
        beat: state.beat,
        heldObject: state.holding,
      },
      state.free,
      state.walk[chosen().room],
      reduced,
    );
  }
  function setBookmark(which = "") {
    const fragment = which && which !== "personal" ? "#" + which : "";
    if (location.hash === fragment) return;
    try { history.replaceState(null, "", location.pathname + location.search + fragment); } catch {}
  }
  function cover() {
    PanWork.reset();
    clearPendingHands();
    if (playing) save();
    playing = false;
    setBookmark();
    write("humanistic-v2-active", null, "sessionStorage");
    if (stage) stage.visible = false;
    $("#play").hidden = true;
    $("#cover").hidden = false;
    $("#cover-kicker").textContent = tr("Chemistry × Humanistic Dimension · Assignment 2 / 32|化学 × 人文维度 · 作业 2 / 题 32");
    $("#title").textContent = tr("The Journey of Caffeine|咖啡因之旅");
    $("#thesis").textContent = tr(thesis);
    $("#cover-caption").textContent = tr("Jiangnan · a tender shoot before its first cup|江南 · 一杯茶从嫩梢开始");
    const starts = $("#starts");
    starts.replaceChildren();
    const main = loadSlot("personal");
    btn(
      starts,
      tr(main.seen.length > 1 ? "Continue my journey|继续我的旅程" : "Begin my journey|开始我的旅程"),
      () => start("personal"),
      "personal",
    );
    btn(starts,tr("Classroom route · guided questions|课堂路线 · 带着问题走"),()=>start("classroom"),"classroom");
    btn(starts,tr("Revisit Kyoto · the sencha stall|京都重访 · 路边煎茶摊"),()=>start("kyoto"),"kyoto");
    chrome();
  }
  function start(which, reset = false) {
    clearPendingHands();
    if (playing) save();
    close();
    if (stage) {
      stage.room = "";
      stage.scene = null;
      stage.m=null;
    }
    slot = which;
    setBookmark(which);
    state = reset ? fresh(initialBeat(which)) : loadSlot(which);
    playing = true;
    clockAt = performance.now();
    $("#cover").hidden = true;
    $("#play").hidden = false;
    render();
    soundCue();
    save();
    if (DossierReader.records()[state.pendingRecord]) showRecord(state.pendingRecord);
  }
  function notePosition(opener) {
    return {opener, top:$("#panel").scrollTop,
      expanded:[...$("#panel-copy").querySelectorAll("details")].map(detail=>detail.open)};
  }
  function restoreNotes(position) {
    $("#panel-copy").querySelectorAll("details").forEach((detail,i)=>{detail.open=!!position.expanded[i];});
    $("#panel").scrollTop=position.top;
    if(position.opener)$("#panel-copy").querySelector(`[data-id="${position.opener}"]`)?.focus({preventScroll:true});
  }
  function showRecord(key, origin="", opener="") {
    dossierOrigin=origin;
    notesReturn=origin==="notes"?notePosition(opener):null;
    stage?.keys.clear();
    dossierKey = key;
    dossierTab = DossierReader.defaultTab(key);
    panel("dossier");
  }
  function finishRecord(key) {
    if (!key || !DossierReader.records()[key]) return;
    if (!state.completedRecords.includes(key)) state.completedRecords.push(key);
    state.pendingRecord = key;
    save();
    showRecord(key);
  }
  function visit(id, storyAction = false) {
    clearPendingHands();
    if (!Object.hasOwn(scenes, id)) throw new Error("Unknown scene: " + id);
    const old = chosen();
    const completed=storyAction?DossierReader.ending(state.beat,id,mark()):"";
    if (stage) state.walk[old.room] = { ...stage.walk, closeYaw: stage.closeYaw };
    const freshCut = !state.seen.includes(id);
    state.beat = id;
    state.free = false;
    state.holding = "";
    state.seen = [...new Set([...state.seen, id])];
    if (slot==="kyoto" && storyAction && id==="kyotoReady") {
      // Snapshot only a preparation actually reached by this visit.
      // Replaying restores the matching journal and archive progress as well.
      state.preparedTea = {
        marks:structuredClone(mark()), walk:structuredClone(state.walk),
        seen:[...state.seen], completedRecords:[...state.completedRecords], evidence:[...state.evidence]
      };
    }
    if (id === "cabinetArrival") remember();
    hints = 0;
    $("#aid").textContent = "";
    close();
    render();
    if (old.room !== chosen().room && !reduced) {
      const area = $("#viewport");
      area.classList.remove("cut");
      void area.offsetWidth;
      area.classList.add("cut");
      $("#skipcut").hidden = freshCut;
      clearTimeout(cutTimer);
      cutTimer = setTimeout(() => {
        area.classList.remove("cut");
        $("#skipcut").hidden = true;
      }, 680);
    }
    soundCue();
    save();
    $("#line").setAttribute("tabindex", "-1");
    $("#line").focus({ preventScroll: true });
    if (!matchMedia("(max-width:720px)").matches) window.scrollTo(0, 0);
    finishRecord(completed);
  }
  let followingPickup = null;
  function clearPendingHands() {
    delete $("#play").dataset.actionPending;
    followingPickup = null;
    if (stage) stage.pendingAction = null;
  }
  function afterHands(kind, action) {
    if (!stage) return false;
    const beat = state.beat, source = state, startSlot = slot;
    if (!stage.afterMotion?.(() => {
      delete $("#play").dataset.actionPending;
      if (playing && state === source && slot === startSlot && state.beat === beat && !state.free) action();
    })) return false;
    $("#play").dataset.actionPending = kind;
    return true;
  }
  function take(a, docked=false) {
    const s = chosen(),
      m = mark();
    if (!a || !actions().some((v) => v.id === a.id)) return;
    if (a.id === PanWork.operation(state.beat) && !PanWork.ready(m)) {
      $("#pan-key")?.focus({preventScroll:true});
      $("#aid").textContent = $("#pan-instructions")?.textContent || "";
      return;
    }
    if ($("#play").dataset.actionPending==="place") return;
    if (s.widget?.type === "handoff" && state.holding !== s.widget.key) {
      if ($("#play").dataset.actionPending === "pickup") {
        followingPickup ??= a;
        return;
      }
      $("#aid").textContent = tr("Take the object first, then choose where it goes.|先拿起物件，再选要递过去的位置。");
      $("#pickup")?.focus();
      return;
    }
    if (afterHands("place", () => take(a))) return;
    const leg=GardenTrail.route(state.beat);
    if (leg && !docked) {
      if (stage.trailDock) return;
      if (!GardenTrail.ready(stage)) {
        $("#aid").textContent=tr("Follow the path until the stand is within reach.|沿路线走到架子旁，靠近后就能放下。");
        return;
      }
      const journey=state, beat=state.beat;
      GardenTrail.settle(stage,()=>{
        if(playing && journey===state && state.beat===beat)take(a,true);
      });
      return;
    }
    const next = slot==="kyoto" && a.id==="keepBowl" ? "kyotoRevisitEnd" : pick(a.to,m);
    const changes = Object.fromEntries(Object.entries(pick(a.set, m) || {}).map(([k, v]) => [k, pick(v, m)]));
    if (a.add) {
      const e = pick(a.add, m);
      if (e && !state.evidence.includes(e)) state.evidence.push(e);
    }
    Object.assign(m, changes);
    visit(next, true);
  }
  function replayPreparedTea(){
    const checkpoint=state.preparedTea;
    if(slot!=="kyoto" || !checkpoint?.seen?.includes("kyotoReady"))return;
    clearPendingHands();
    close();
    const elapsed=state.clock;
    state={...fresh("kyotoReady"),...structuredClone(checkpoint),preparedTea:checkpoint,clock:elapsed};
    if(stage){stage.room="";stage.scene=null;stage.m=null;}
    render(true);
    save();
  }
  function choices() {
    PanWork.reset();
    const root = $("#actions");
    root.replaceChildren();
    const s = chosen();
    for (const a of actions()) {
      const b = btn(root, tr(a.label), () => take(a), a.id);
      if (!state.free && a.id === PanWork.operation(state.beat)) {
        PanWork.attach({button:b,getStage:()=>stage,marks:mark(),beat:state.beat,tr,
          commit:()=>take(a),save,sound:()=>soundCue("tea")});
      }
      if (s.widget?.type === "handoff") {
        b.setAttribute("aria-disabled", String(state.holding !== s.widget.key));
        b.ondragover = (e) => e.preventDefault();
        b.ondrop = (e) => {
          e.preventDefault();
          if (e.dataTransfer.getData("text/plain") === s.widget.key) {
            take(a);
          }
        };
      }
    }
    if (state.beat==="kyotoRevisitEnd")
      btn(root,tr("Return to the start page|回到开始页"),cover,"home");
  }
  function remember() {
    if (!state.marks.openingObject) return;
    const selection=state.marks.openingObject;
    if (state.history.at(-1)!==selection) state.history.push(selection);
  }
  function widgets() {
    const root = $("#widget"),
      s = chosen(),
      w = s.widget,
      m = mark();
    root.replaceChildren();
    if (GardenTrail.route(state.beat)) {
      element(root,"p",tr("Hold WASD, the arrows or the touch pad to walk. A tap on the path takes a few steps. When within reach, press E or use the delivery button.|按住 WASD、方向键或屏幕方向盘行走，也可轻点路面走几步。走到手边后按 E 或选择放下。"),"trail-guide");
    }
    if (!w) return;
    if (w.type==="brewCompare") return V2Tea.widget(root,{m,tr,element,btn});
    if (w.type==="cityMenu") return HumanCoffee.menuWidget(root,{m,tr,element,btn});
    if (w.type==="signalLegend") return V2Molecule.legend(root,{m,tr,element});
    if (w.type==="cabinet") return HumanEnding.cabinetWidget(root,{m,tr,element,btn,render,save,remember,showRecord,finishRecord:key=>state.completedRecords.includes(key)?showRecord(key):finishRecord(key)});
    if (w.type === "text") {
      const label = element(root, "label", tr(w.label));
      const input = element(label, "textarea");
      input.id = "inscription";
      input.rows = 2;
      input.maxLength = w.max || 180;
      input.value = m[w.key] ?? "";
      input.oninput = () => {
        m[w.key] = input.value;
        m[w.key + "Lang"] = L.current;
        choices();
        save();
      };
      return;
    }
    if (w.type === "handoff") {
      const held = state.holding === w.key;
      const pickUp = (nativeDrag = false) => {
        if (state.holding === w.key) return;
        const begin = () => {
          state.holding = w.key;
          // A native drag must keep its source element attached until drop.
          if (nativeDrag === true) {
            frame();
            b.setAttribute("aria-pressed","true");
            $("#actions").querySelectorAll("button").forEach(option=>option.setAttribute("aria-disabled","false"));
          } else render();
          soundCue("paper");
          save();
          if (nativeDrag !== true) $("#actions button")?.focus({ preventScroll: true });
          if (followingPickup) {
            const next = followingPickup;
            followingPickup = null;
            take(next);
          }
        };
        if (!afterHands("pickup", begin)) begin();
      };
      const b = btn(
        root,
        (held ? "✓ " : "") + tr(w.label),
        pickUp,
        "pickup",
      );
      b.id = "pickup";
      b.className = "pickup";
      b.draggable = true;
      b.setAttribute("aria-pressed", String(held));
      b.ondragstart = (e) => {
        e.dataTransfer.setData("text/plain", w.key);
        pickUp(true);
      };
      b.ondragend = () => { if (state.holding === w.key && chosen().widget === w) render(); };
      return;
    }
    if (w.type === "rotate" || w.type === "heat") {
      const value = m[w.key] ?? w.initial ?? 0;
      const rotate = (d) => {
        m[w.key] = w.type === "heat" ? Math.max(0, Math.min(100, value + d)) : (((value + d) % 360) + 360) % 360;
        render();
        save();
      };
      btn(root, tr("Turn left|向左转"), () => rotate(-(w.step || 30)), "rotateLeft");
      element(root, "span", value + (w.type === "rotate" ? "°" : "%"), "widget-status");
      btn(root, tr("Turn right|向右转"), () => rotate(w.step || 30), "rotateRight");
    }
  }
  function chrome() {
    $("#brand").textContent = tr("The Journey of Caffeine|咖啡因之旅");
    document.title = $("#brand").textContent;
    for (const [id, t] of Object.entries({
      archive: "Historical records|原型档案",
      portrait: "Meet the cast|人物近观",
      notes: "Field notes|手记",
      menu: "Journey|旅程",
      hint: "Hint|提示",
      camera: "Camera|镜头",
      skipcut: "Skip cut|跳过转场",
      mute: sound ? "Sound on|声音已开" : "Muted|静音",
      motion: reduced ? "Motion reduced|减少动态已开" : "Reduce motion|减少动态",
      "hide-hud": $("#app").classList.contains("hud-off") ? "Show controls|显示操作" : "Hide cues|收起提示",
    }))
      $("#" + id).textContent = tr(t);
    $("#dismiss").setAttribute("aria-label", tr("Close|关闭"));
    $("#casework").setAttribute("aria-label", tr("Case notebook|案例手记"));
    $("#world").setAttribute(
      "aria-label",
      tr("Three-dimensional scene. Walk with WASD, turn with Q and R.|三维场景。用 WASD 行走，用 Q 和 R 环顾。"),
    );
    document.body.classList.toggle("still", !!reduced);
  }
  function showSaveStatus() {
    const label=!saveOK ? "Progress in this window|进度保存在当前窗口"
      : slot==="personal" ? "My journey · saved on this device|我的旅程 · 本机保存"
      : slot==="classroom" ? "Classroom highlights · separate bookmark|课堂精选 · 独立存档"
      : "Kyoto revisit · separate bookmark|京都重访 · 独立存档";
    $("#save-status").textContent=tr(label);
  }
  function render(refocus = false) {
    if (!playing) return cover();
    const s = chosen(),
      m = mark();
    $("#play").dataset.beat = state.beat;
    $("#play").dataset.slot = slot;
    const earlyLeaf=s.shot==="molecule" || state.beat==="leafReveal";
    $("#where").textContent=tr(earlyLeaf?(s.shot==="molecule"?"A modern chemical model|当代化学模型":"Lu Yu · eighth century|陆羽 · 八世纪"):rooms[s.room][0]);
    $("#place").textContent=earlyLeaf?tr(s.shot==="molecule"?"Inside a tea leaf|茶叶里面":"A southern tree|南方之嘉木"):s.shot==="roast" ? tr("Riverside tea workshop|临水制茶作坊") : titleFor(s.room);
    $("#speaker").textContent = tr(s.speaker);
    $("#line").textContent = tr(s.line);
    $("#object-label").textContent = tr(s.prop);
    $("#object-label").hidden = !s.prop;
    $("#explore").textContent = tr(state.free ? "Return to the action|回到手边" : "Walk / map|走走／地图");
    showSaveStatus();
    widgets();
    choices();
    casework();
    chrome();
    frame();
    $("#aim-label").hidden = true;
    const point = $("#world-object");
    point.hidden = !state.free;
    point.textContent = tr("Approach the table|走近手边的物件");
    if (refocus) $("#line").focus({ preventScroll: true });
  }
  function chapterIndex() {
    return chosen().shot==="molecule" || state.beat==="leafReveal" ? 0 : chapterFor(chosen().room);
  }
  function itinerary(root) {
    element(root,"p",tr("Water carries soluble compounds into each drink. Follow the cup into a tea gathering, a public reading room and the routines of a modern city.|水把可溶成分带进杯中。沿途看人们怎样用这一杯待客与作画、共读与讨论，又怎样在城市里会友、工作或通勤。"));
    element(root,"p",tr("Three comparative cases. The Huishan scroll (1518), Xu Cishu’s tea book (1597) and Edo sencha belong to different dates. Follow the dates on each record.|三个比较案例。惠山画卷（1518）、许次纾《茶疏》（1597）与江户煎茶分属不同时段。每一站的年代见本章档案。"));
    const list=element(root,"ol",undefined,"human-itinerary");
    for (const [beat,name] of route) {
      const item=element(list,"li",tr(name));
      if(state.seen.includes(beat))item.classList.add("visited");
      if(playing && route[chapterIndex()][0]===beat)item.setAttribute("aria-current","step");
    }
  }
  function casework() {
    const root=$("#casework"), index=chapterIndex(), current=route[index];
    const wasOpen=root.querySelector("details")?.open;
    root.replaceChildren();
    const heading=element(root,"p",undefined,"casework-heading");
    element(heading,"small",tr(slot==="classroom"?"Classroom question|课堂问题":"Field journal|行旅手记"));
    element(heading,"strong",tr(current[1]));
    element(root,"p",tr(current[2]),"casework-goal");
    const folded=element(root,"details",undefined,"casework-book");folded.open=!!wasOpen;
    element(folded,"summary",tr("Route and objects|路线与物件"));
    itinerary(folded);
    const collected=[];
    if(mark().salonKept)collected.push("Huishan sketch|惠山画稿");
    if(mark().kyotoComplete)collected.push("Roadside bowl|路边茶碗");
    if(HumanEnding.acquired(mark()).print)collected.push(HumanEnding.objectName("print",mark()));
    if(HumanEnding.acquired(mark()).city)collected.push(HumanEnding.objectName("city",mark()));
    if(slot==="kyoto") {
      if(state.preparedTea)btn(folded,tr("Filming checkpoint · prepared table|拍摄检查点 · 已备好的茶席"),replayPreparedTea,"preparedTea");
      else element(folded,"p",tr("A filming checkpoint is saved here after you prepare the leaf tea.|完成投叶和候汤后，这里会保存可重演的拍摄检查点。"));
    }
    if(collected.length)element(folded,"p",collected.map(x=>tr(x)).join(" · "));
  }
  function acknowledgeRecord() {
    if (panelKind === "dossier" && state.pendingRecord === dossierKey) {
      state.pendingRecord = "";
      save();
    }
  }
  function close() {
    acknowledgeRecord();
    const d = $("#panel");
    if (d.open) d.close();
    panelKind = "";
  }
  function panel(kind) {
    if (playing && PanWork.operation(state.beat)) PanWork.interrupt();
    if (kind !== "dossier") acknowledgeRecord();
    const prior = panelKind;
    panelKind = kind;
    const d = $("#panel"),
      body = $("#panel-copy");
    const scroll = d.scrollTop;
    const oldFocus = prior===kind && (kind==="dossier" || kind==="notes") ? document.activeElement : null;
    const openNotes = prior==="notes" && kind==="notes" ? notePosition() : null;
    const previousLink = oldFocus ? Array.from(body.querySelectorAll(".folio-reference a")).indexOf(oldFocus) : -1;
    const sameRecord=prior===kind && kind==="dossier" &&
      body.querySelector(".folio")?.dataset.dossier===dossierKey &&
      body.querySelector(".folio-tabs [aria-current]")?.dataset.id===dossierTab;
    const expanded=sameRecord ? [...body.querySelectorAll("details[open]")].map(detail=>detail.className):[];
    body.replaceChildren();
    d.dataset.kind = kind;
    const titles = {
      dossier: "Historical record|原型档案",
      archive: "Historical records|原型档案",
      portrait: "Meet the cast|人物近观",
      menu: "My journeys|我的旅程",
      notes: "Field notes|田野手记",
      map: "Walk and look|行走与环顾",
      camera: "Camera and controls|镜头与操作",
      caption: "An inscription in my own words|我自己的题记",
      history: "What I kept|我的参观记录",
      reset: "Restart this visit?|重新开始这次旅程？",
    };
    $("#panel-title").textContent = tr(titles[kind]);
    if (!d.open) d.showModal();
    if (kind === "archive") {
      DossierReader.drawShelf(body, { tr, element, btn, completed: state.completedRecords, open: showRecord, art });
    }
    if (kind === "portrait") AtelierPortrait.show(body, {tr, element, btn, scene: chosen(), beat:state.beat});
    if (kind === "dossier") {
      DossierReader.drawRecord(body, dossierKey, dossierTab, {tr,element,btn,art,
        choose(tab) {
          dossierTab = tab;
          panel("dossier");
          const target = body.querySelector('.folio-tabs [aria-current]');
          target.focus({preventScroll:true});
          if (d.scrollTop > target.offsetTop) target.scrollIntoView({block:"nearest"});
        },
        back: () => panel("archive"), resume: () => {
          if(dossierOrigin!=="notes"){close();return;}
          panel("notes");
          if(notesReturn)restoreNotes(notesReturn);
        },
      });
      for(const detail of body.querySelectorAll("details"))if(expanded.includes(detail.className))detail.open=true;
    }
    d.scrollTop = prior === kind ? scroll : 0;
    if (kind === "menu") {
      if (playing) {
        btn(body, tr("Resume the current moment|接着眼前这一刻"), close, "resume");
        for(const [beat,name] of route)
          if(state.seen.includes(beat) && state.beat!==beat)btn(body,tr(name),()=>visit(beat),beat);
      }
      if(playing && slot==="kyoto" && state.preparedTea)
        btn(body,tr("Replay from my prepared tea table|从我已备好的茶席重演"),replayPreparedTea,"preparedTea");
      for (const [id,name] of [["personal","My full journey|我的旅程"],["classroom","Classroom route|课堂路线"],["kyoto","Revisit Kyoto|京都重访"]])
        btn(body,tr(name),()=>start(id),id);
      btn(body,tr("Title screen|开始页"),()=>{close();cover();},"home");
      if (playing) btn(body, tr("Restart this slot…|重开此存档…"), () => panel("reset"), "reset");
    }
    if (kind === "reset") {
      element(body, "p", tr("Only this journey slot will start again.|仅重新开始当前存档。"));
      btn(body, tr("Keep my visit|保留这次旅程"), close);
      btn(body, tr("Restart this visit|重新开始当前存档"), () => start(slot, true), "confirm");
    }
    if (kind === "notes") {
      if(playing && state.completedRecords.length){
        const collection=element(body,"details",undefined,"notes-collection");
        element(collection,"summary",tr("Records from my journey|此行已走过的原型档案"));
        for(const id of state.completedRecords) {
          const record=DossierReader.records()[id];
          if(record)btn(collection,tr(record.title),e=>showRecord(id,"notes",e.currentTarget.dataset.id),"dossier-"+id);
        }
      }
      itinerary(body);
      for (const [id,record] of Object.entries(DossierReader.records())) {
        const detail=element(body,"details",undefined,"notes-collection");
        element(detail,"summary",tr(record.title));
        element(detail,"p",tr(record.field));
        element(detail,"p",tr(record.question));
        btn(detail,tr("Consult this record|查阅本篇档案"),e=>showRecord(id,"notes",e.currentTarget.dataset.id),"notes-"+id);
      }
    }
    if (kind === "map" && GardenTrail.route(state.beat)) {
      const leg=GardenTrail.route(state.beat);
      element(body,"p",tr(chosen().prop));
      const list=element(body,"ol");
      for(const stop of leg.stops) element(list,"li",tr(stop.name));
      btn(body,tr("Return to the path|回到路上"),()=>{
        close();
        $("#world").focus({preventScroll:true});
      },"resumeWalk");
    } else if (kind === "map") {
      element(
        body,
        "p",
        tr(
          "Walk with WASD or the arrow keys. Drag to look. Tap the floor to walk there. A destination button takes you straight to the working position.|WASD 或方向键行走，拖动画面环顾，轻点地面走过去。也可以选目的地直接到操作位置。",
        ),
      );
      btn(
        body,
        tr("Step away and walk|暂时离席，自由行走"),
        () => {
          close();
          state.free = true;
          render();
          save();
          $("#world").focus();
        },
        "roam",
      );
      for (const a of actions()) {
        btn(
          body,
          tr(a.label),
          () => {
            close();
            state.free = false;
            render();
            if (chosen().widget?.type === "handoff" && state.holding !== chosen().widget.key) {
              $("#pickup").focus();
            } else take(a);
          },
          a.id,
        );
      }
    }
    if (kind === "camera") {
      for (const [name, fn] of [
        ["Look left|向左环顾", () => stage.orbit(-0.32)],
        ["Look right|向右环顾", () => stage.orbit(0.32)],
        ["Move closer|拉近镜头", () => stage.zoom(0.86)],
        ["Pull back|拉远镜头", () => stage.zoom(1.15)],
        ["Face the scene again|复位镜头", () => stage.reset()],
      ])
        btn(body, tr(name), () => {
          fn();
          close();
          save();
        });
      if(stage?.renderer.gl){
        const resolution=btn(body,tr("Lower 3D resolution|降低三维分辨率"),()=>{
          lowerResolution=!lowerResolution;
          write("humanistic-studio-v3-graphics",{scaled:lowerResolution});
          stage.renderer.pixelScale=lowerResolution ? .68 : 1;
          stage.dirty=true;stage.redraw(performance.now());
          resolution.setAttribute("aria-pressed",String(lowerResolution));
          resolution.textContent=tr(lowerResolution?"3D resolution: reduced|三维分辨率：较低":"3D resolution: full|三维分辨率：完整");
        },"resolution");
        resolution.setAttribute("aria-pressed",String(lowerResolution));
        resolution.textContent=tr(lowerResolution?"3D resolution: reduced|三维分辨率：较低":"3D resolution: full|三维分辨率：完整");
      }
    }
    if (kind === "caption") {
      const m = mark();
      const lab = element(body, "label", tr("My own words|我想留下的话"));
      const input = element(lab, "textarea");
      input.rows = 3;
      input.maxLength = 180;
      input.value = m.captionDraft ?? m.personalCaption ?? "";
      input.oninput = () => {
        m.captionDraft = input.value;
        m.captionDraftLang = L.current;
        save();
      };
      btn(body, tr("Try a draft|试用一条草稿"), () => {
        m.previousDraft = input.value;
        m.captionDraft = tr("A place at the table changes who joins the conversation.|桌旁多留一个位置，能改变谁参与交谈。");
        m.captionDraftLang = L.current;
        panel("caption");
        save();
      });
      if (m.previousDraft !== undefined)
        btn(body, tr("Undo the suggested draft|撤回建议草稿"), () => {
          m.captionDraft = m.previousDraft;
          delete m.previousDraft;
          panel("caption");
          save();
        });
      btn(
        body,
        tr("Keep these words|保留这句话"),
        () => {
          m.personalCaption = input.value;
          m.captionLang = m.captionDraftLang || L.current;
          close();
          render();
          save();
        },
        "keepCaption",
      );
    }
    const focus = oldFocus?.matches("[data-language]") ? oldFocus
      : previousLink>=0 ? body.querySelectorAll(".folio-reference a")[previousLink] : null;
    (focus||$("#dismiss")).focus({ preventScroll:true });
    if(openNotes)restoreNotes(openNotes);
  }
  function art(name) {
    return window.narrativeArt?.[name] || window.fieldArt?.[name] || "art/" + name;
  }
  function soundCue(special) {
    if (voice) {
      voice.pause();
      voice = null;
    }
    if (!sound || !playing) return;
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) return;
    const room = chosen().room,
      ctx = (audio ??= new AudioContextClass());
    ctx.resume().catch(() => {});
    const now = ctx.currentTime;
    const tone = (freq, delay, duration, loud, type = "sine") => {
      const osc = ctx.createOscillator(),
        g = ctx.createGain();
      osc.type = type;
      osc.frequency.value = freq;
      g.gain.setValueAtTime(0.0001, now + delay);
      g.gain.exponentialRampToValueAtTime(loud, now + delay + 0.015);
      g.gain.exponentialRampToValueAtTime(0.0001, now + delay + duration);
      osc.connect(g).connect(ctx.destination);
      osc.start(now + delay);
      osc.stop(now + delay + duration + 0.03);
    };
    function brush(hz, duration, volume, delay = 0) {
      const n = Math.ceil(ctx.sampleRate * duration),
        buf = ctx.createBuffer(1, n, ctx.sampleRate),
        arr = buf.getChannelData(0);
      let y = 0;
      for (let i = 0; i < n; i++) {
        y = y * 0.62 + (Math.random() - 0.5) * 0.6;
        arr[i] = y * Math.sin((Math.PI * i) / n);
      }
      const src = ctx.createBufferSource(),
        g = ctx.createGain(),
        f = ctx.createBiquadFilter();
      src.buffer = buf;
      f.type = "lowpass";
      f.frequency.value = hz;
      g.gain.value = volume;
      src.connect(f);
      f.connect(g);
      g.connect(ctx.destination);
      src.start(now + delay);
    }
    if (special === "paper") {
      brush(2800, 0.18, 0.22);
      return;
    }
    switch (room) {
      case "garden":
        brush(chosen().shot === "roast" ? 4100 : 1250, 0.5, 0.19);
        brush(2100, 0.17, 0.1, 0.31);
        break;
      case "kyoto":
        brush(2600, 0.64, 0.07);
        tone(920, 0.12, 0.08, 0.016);
        tone(790, 0.33, 0.1, 0.012);
        break;
      case "salon":
      case "teaRoom":
        tone(770, 0, 0.25, 0.024);
        brush(1150, 0.49, 0.14, 0.08);
        break;
      case "seattle":
      case "milan":
      case "cafe":
        brush(4600, 0.43, 0.17);
        tone(1330, 0.06, 0.22, 0.015);
        tone(1150, 0.26, 0.24, 0.01);
        break;
      case "londonCoffee":
        brush(1800,.42,.09); tone(620,.12,.17,.015);
        break;
      default:
        brush(2700, 0.28, 0.12);
    }
  }
  function setPrefs() {
    write("humanistic-v2-settings", { sound, reduced });
    chrome();
    save();
  }
  $("#archive").onclick = () => panel("archive");
  $("#portrait").onclick = () => panel("portrait");
  $("#notes").onclick = () => {
    panel("notes");
  };
  $("#menu").onclick = () => panel("menu");
  $("#dismiss").onclick = close;
  $("#panel").addEventListener("close", () => {
    if (!$("#panel").open) panelKind = "";
  });
  $("#camera").onclick = () => panel("camera");
  $("#explore").onclick = () => {
    if (!state.free) return panel("map");
    state.free = false;
    render();
    save();
  };
  $("#world-object").onclick = () => {
    state.free = false;
    render();
    save();
  };
  $("#hint").onclick = () => {
    hints++;
    $("#aid").textContent =
      hints === 1
        ? tr(chosen().prop || "Watch the hands and the free space on the table.|看看对方的手和桌上腾出来的位置。")
        : tr(
            chosen().widget?.type === "handoff"
              ? "Pick up the dotted object, then touch the recipient or place.|先拿起虚线框里的物件，再点收件人或放置的位置。"
              : "Try this action|可以试试这个动作",
          ) +
          (chosen().widget?.type === "handoff" ? "" : " · " + tr(actions()[0]?.label || "Turn the object|翻看物件"));
  };
  $("#mute").onclick = () => {
    sound = !sound;
    if (sound) soundCue();
    else {
      voice?.pause();
      audio?.suspend();
    }
    setPrefs();
  };
  $("#motion").onclick = () => {
    reduced = !reduced;
    setPrefs();
    render();
  };
  $("#hide-hud").onclick = () => {
    $("#app").classList.toggle("hud-off");
    chrome();
  };
  $("#skipcut").onclick = () => {
    $("#viewport").classList.remove("cut");
    $("#skipcut").hidden = true;
  };
  window.addEventListener("caffeine-language", () => {
    if (!playing) {
      cover();
      if (panelKind) panel(panelKind);
      return;
    }
    const kind = panelKind;
    render();
    if (kind) panel(kind);
  });
  $("#panel").addEventListener("cancel", acknowledgeRecord);
  document.addEventListener("keydown", (e) => {
    if (!playing || $("#panel").open || e.target.closest("textarea,input,select") || e.metaKey || e.ctrlKey || e.altKey)
      return;
    const k = e.key.toLowerCase(),
      key = { arrowleft: "a", arrowright: "d", arrowup: "w", arrowdown: "s" }[k] || k;
    if (["w", "a", "s", "d"].includes(key)) {
      e.preventDefault();
      if (stage.trailDock) return;
      if (stage.shot !== "wide") {
        state.free = true;
        render();
      }
      stage.keys.add(key);
      return;
    }
    if (k === "q" || k === "r") {
      e.preventDefault();
      stage.orbit(k === "q" ? -0.14 : 0.14);
      return;
    }
    if (k === "escape") {
      if (state.free) {
        state.free = false;
        render();
      } else panel("menu");
      return;
    }
    if (k === "e" && !e.repeat) {
      if (GardenTrail.route(state.beat)) {e.preventDefault();take(actions()[0]);return;}
      if (state.free) {
        state.free = false;
        render();
      } else if (chosen().widget?.type === "handoff" && state.holding !== chosen().widget.key) $("#pickup").click();
      else $("#actions button")?.focus();
      return;
    }
  });
  document.addEventListener("keyup", (e) => {
    const k = e.key.toLowerCase();
    stage?.keys.delete({ arrowleft: "a", arrowright: "d", arrowup: "w", arrowdown: "s" }[k] || k);
    if (playing) dirty();
  });
  window.addEventListener("blur", () => stage?.keys.clear());
  function hitProp(nx,ny,dropping=false) {
    if (state.free || !stage?.cam || stage.shot==="wide") return "";
    const valid=new Set(actions().map(a=>a.id));
    if (stage.shot==="molecule") {
      const atom=Field3DBench.hitAtom(stage.cam,nx,ny,mark().moleculeAngle||0);
      const id=atom==="O"?"touchO":atom==="N"?"touchN":"";
      return !dropping && valid.has(id) ? id : "";
    }
    if ($("#pickup")) valid.add("pickup");
    if (state.beat==="shootInHand")valid.add("budGrip");
    if (chosen().widget?.type === "cabinet") {
      for (const id of Object.keys(captionNames)) valid.add("display:" + id);
    }
    let best="", nearest=Infinity;
    const rect=stage.canvas.getBoundingClientRect();
    for (const [id,point] of Object.entries(stage.hotSpots||{})) {
      if (!valid.has(id) || (dropping&&!canDrop(id))) continue;
      const p=stage.projectPoint(...point);
      if (p.depth <= .09) continue;
      const distance=Math.hypot((p.x-nx)*rect.width,(p.y-ny)*rect.height);
      if(distance<nearest){nearest=distance;best=id;}
    }
    return nearest<Math.max(21,Math.min(53,rect.height*.087)) ? best : "";
  }
  function tapWorld(nx, ny) {
    if (GardenTrail.route(state.beat)) {
      if (GardenTrail.ready(stage) && GardenTrail.hit(stage,nx,ny)) take(actions()[0]);
      else stage.tap(nx,ny);
      return;
    }
    if (state.free && chosen().room === "garden" && mark().tenderTip) {
      for (const [id, x, z] of NarrativeStage.bushes) {
        const p = stage.projectPoint(x, 0.65, z);
        if (p.depth <= 0 || Math.hypot(((p.x - nx) * stage.cam.fy) / stage.cam.fx, p.y - ny) > 0.095) continue;
        stage.moveTo(x, z + 0.76, () => {
          const picked = (mark().extraBushes ??= []);
          $("#aid").textContent = tr(
            picked.includes(id)
              ? "The lower shoot is still growing here.|留下的小梢还在长。"
              : "One tender tip goes into the basket. The stem stays on the bush.|又一枚嫩尖放进篓里，底下的小梢留在枝上。",
          );
          if (!picked.includes(id)) picked.push(id);
          frame();
          save();
        });
        return;
      }
    }
    const hit=hitProp(nx,ny);
    if (hit) {
      if (hit==="pickup") $("#pickup")?.click();
      else if(hit==="budGrip")$("#aid").textContent=tr("The growing bud is still on the branch. Tap the basket to release the shoot.|枝头的小芽还在。轻点篮口，就能松开放在篮里。");
      else if (hit.startsWith("display:")) {
        const id = hit.split(":")[1];
        if (Object.hasOwn(captionNames,id)) $("#widget .object-list [data-id='"+id+"']")?.click();
      } else {
        const a=actions().find(option=>option.id===hit);
        if(a)take(a);
      }
      return;
    }
    if (stage.shot === "wide") {
      const person = stage.people
        .map((p, i) => ({ ...p, i, screen: stage.projectPoint(p.x, 1.15, p.z) }))
        .find((p) => Math.abs(nx - p.screen.x) < 0.048 && Math.abs(ny - p.screen.y) < 0.13 && p.screen.depth > 0);
      if (person) {
        stage.moveTo(person.x, person.z + 1, () => {
          if (state.free) {
            state.free = false;
            render();
            save();
          } else {
            const a = actions()[Math.min(person.i, actions().length - 1)];
            if (a) take(a);
          }
        });
      } else stage.tap(nx, ny);
    }
  }
  let drag = null;
  const canvas = $("#world");
  function propAt(e,dropping=false){
    const r=canvas.getBoundingClientRect();
    return hitProp((e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height,dropping);
  }
  function propName(id){
    if(id==="pickup")return $("#pickup")?.textContent;
    if(id==="budGrip")return tr("Shoot in hand|手中的嫩梢");
    if(id.startsWith("display:"))return tr(captionNames[id.split(":")[1]]);
    return tr(actions().find(a=>a.id===id)?.label);
  }
  const dragDestinations={
    shootInHand:["placeBud"],
    londonPublicSheet:["readAlone","shareSheet"],
    londonDraft:["submitReply"]
  };
  const canDrop=id=>dragDestinations[state.beat]?.includes(id)??false;
  canvas.onpointerdown = (e) => {
    if(!e.isPrimary || e.button!==0 || drag)return;
    const hit=propAt(e);
    const item=(state.beat==="leafInspect" && hit==="pinchTip") ||
      (state.beat==="shootInHand" && hit==="budGrip") ||
      (hit==="pickup" && Boolean(dragDestinations[state.beat]));
    drag = { item, id:e.pointerId, x: e.clientX, y: e.clientY, last: e.clientX, dy: e.clientY, moved: false,
      base:stage.carryOffset?.slice() || [0,0,0] };
    canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove = (e) => {
    if (!drag) {
      const label=$("#aim-label");
      if(e.pointerType==="touch"||!playing||$("#panel").open){label.hidden=true;return;}
      const rect=canvas.getBoundingClientRect();
      const x=e.clientX-rect.left,y=e.clientY-rect.top;
      const id=hitProp(x/rect.width,y/rect.height);
      label.hidden=!id;
      canvas.style.cursor=id?"pointer":"grab";
      if(id){
        label.textContent=propName(id);
        label.style.left=Math.max(6,Math.min(rect.width-label.offsetWidth-6,x+13))+"px";
        label.style.top=Math.max(6,Math.min(rect.height-label.offsetHeight-6,y+14))+"px";
      }
      return;
    }
    if(e.pointerId!==drag.id)return;
    $("#aim-label").hidden=true;
    const dx = e.clientX - drag.last,
      dy = e.clientY - drag.dy;
    if (Math.hypot(e.clientX - drag.x, e.clientY - drag.y) > 5) drag.moved = true;
    if(drag.moved && drag.item){
      if(!drag.lifted){
        drag.lifted=true;
        if(state.beat==="leafInspect")take(actions().find(a=>a.id==="pinchTip"));
        else if($("#pickup") && !state.holding)$("#pickup").click();
      }
      const r=canvas.getBoundingClientRect();
      stage.moveCarry((e.clientX-drag.x)/r.width,(e.clientY-drag.y)/r.height,drag.base);
      const target=propAt(e,true);
      $("#aid").textContent=canDrop(target)?propName(target):tr("Keep holding, or release over a destination.|手里还拿着。移到要放的位置，再松开。");
    }else if (drag.moved) {
      const w = chosen().widget;
      if (w?.type === "rotate" && !state.free) {
        mark()[w.key] = Math.round(((mark()[w.key] ?? w.initial ?? 0) + dx * 0.9 + 360) % 360);
        stage.m[w.key] = mark()[w.key];
        stage.refreshClose(0);
        widgets();
        dirty();
      } else stage.orbit(-dx * 0.009, -dy * 0.004);
    }
    drag.last = e.clientX;
    drag.dy = e.clientY;
  };
  canvas.onpointerup = (e) => {
    if(!drag || drag.id!==e.pointerId)return;
    if(drag.lifted){
      const id=propAt(e,true);
      if(canDrop(id)){
        take(actions().find(a=>a.id===id));
      }else $("#aid").textContent=tr("Still in your hand. Tap the destination or drag again.|还在你手里。可以轻点目的地，或再拖一次。");
    }else if (!drag.moved) {
      const rect = canvas.getBoundingClientRect();
      tapWorld((e.clientX - rect.left) / rect.width, (e.clientY - rect.top) / rect.height);
    }
    drag = null;
    dirty();
  };
  canvas.onpointerleave = () => { $("#aim-label").hidden = true; };
  function cancelDrag(){
    drag=null;
  }
  canvas.onpointercancel=canvas.onlostpointercapture=cancelDrag;
  window.addEventListener("blur",cancelDrag);
  canvas.onwheel = (e) => {
    e.preventDefault();
    stage.zoom(e.deltaY > 0 ? 1.07 : 0.94);
  };
  $("#cover-art").style.backgroundImage =
    'linear-gradient(0deg,#20352838,transparent 35%),url("' + art("scenic-garden.webp") + '")';
  document.documentElement.style.setProperty("--sky", 'url("' + art("tea-sky.webp") + '")');
  for (const key of ["garden","kyoto"]) {
    document.documentElement.style.setProperty("--plate-" + key, 'url("' + art("scenic-" + key + ".webp") + '")');
  }
  const hash = location.hash.slice(1);
  const active = read("humanistic-v2-active", "sessionStorage");
  window.addEventListener("hashchange", () => {
    const next=location.hash.slice(1);
    if(Object.hasOwn(keys,next)) {
      if(!playing || slot!==next)start(next);
      else setBookmark(next);
    } else {
      close();
      cover();
    }
  });
  if (Object.hasOwn(keys,hash)) start(hash);
  else if(hash) cover();
  else if (Object.hasOwn(keys, active || "")) start(active);
  else cover();
})();
