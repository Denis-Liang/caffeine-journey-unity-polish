"use strict";
const NarrativeStage = (() => {
  const { Mesh, Renderer, camera, ground, project } = Expedition3D;
  const rooms = {
    garden: ["Jiangnan · late Ming|江南 · 明末", "Spring terraces|春日茶垄", "merchant guestA"],
    teaRoom: ["Jiangnan · late Ming|江南 · 明末", "The merchant’s table|商人的茶桌", "merchant guestA guestB"],
    kyoto: ["Kyoto · 18th century|京都 · 18 世纪", "Tea beside the road|路边的茶席", "merchant guestA guestB"],
    salon:["Wuxi · a reconstructed Ming gathering|无锡 · 重构的明代文人茶会","By the Huishan spring|惠山泉边的书案","host merchant guestA"],
    londonCoffee:["London · from the 1652 introduction to Button’s in 1713|伦敦 · 从 1652 年前后的引入到 1713 年的巴顿咖啡馆","The coffeehouse reading table|咖啡馆的读报桌","coffeeKeeper buttonReader"],
    milan:["Milan · espresso bars, 1983|米兰 · 1983 年的意式咖啡吧","At the bar|吧台旁","worker guestA"],
    seattle:["Seattle · reconstructed neighbourhood store|西雅图 · 重构的街区连锁门店","The pickup counter|取杯台","worker buyer"],
    chemistry:["A modern chemical comparison|现代化学对照","Two cups at the light table|灯台上的两杯饮品","pharm"],
    cabinet: ["The visitor’s collection|来客的收藏", "My cabinet|我的展柜", "host"],
  };
  const variants={milan:"cafe",seattle:"office",chemistry:"office"};
  const exterior = (r) => r === "garden" || r === "kyoto";
  const interior = (r) => ["london", "cafe", "ward"].includes(r);
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  const empty = new Float32Array(0);
  const bushes = [
    ["budA", 8, 7],
    ["budB", 13, 5.1],
    ["budC", 18, 9.1],
  ];
  const duration = {
    lift: 2.5, rest: 2.2, serve: 4.5, pluck: 1.65, deposit: 1.7,
    paperLift: 1.50, paperRest: 1.45, paperFile: 1.85, testLine: 1.55, seatExchange: 2.8, kyotoGuestSeat:4.4, task: 1.5, cityWork:1.4, cityGrip:1.2, cityCarry:2.0, teaDivide:4.2, teaCarry:5.8, coffeePrep:2.4, coffeePour:2.75, coffeePaper:1.7, coffeePost:2.4
  };
  // Protect contact, bearing weight, release and rest even when a GPU misses
  // its nominal frame time. Intermediate poses follow elapsed real time.
  const coffeeStops=[.14,.28,.43,.54,.65,.76,.85,.95,1];
  // Seat and turn the filter before reaching for a cup. At the Seattle
  // counter give each pour, replacement of the pitcher and lid its own beat.
  const counterTiming = {
    milanDose: {seconds: 3.60, stops: [.12,.28,.44,.62,.78,.91,1]},
    milanDosed: {seconds: 2.30, stops: [.10,.22,.39,.54,.69,.82,.93,1]},
    milanLocked: {seconds: 3.15, stops: [.10,.22,.29,.46,.58,.67,.79,.85,.88,.94,1]},
    milanCup: {seconds: 2.40, stops: [.10,.22,.26,.46,.60,.72,.76,.86,.94,1]},
    milanRunning: {seconds: 2.10, stops: [.10,.22,.42,.60,.82,1]},
    milanStopped: {seconds: 1.80, stops: [.10,.20,.38,.60,.82,1]},
    milanBar: {seconds: 4.80, stops: [.10,.20,.29,.42,.56,.69,.81,.92,1]},
    milanSamples: {seconds: 3.55, stops: [.08,.16,.33,.46,.57,.65,.80,.92,.98,1]},
    seattlePickup: {seconds: 3.55, stops: [.066,.08,.25,.38,.475,.525,.594,.615,.71,.786,.824,.854,.969,1]},
  };
  const contactStops = {
    coffeePrep:coffeeStops,coffeePour:coffeeStops,coffeePaper:coffeeStops,coffeePost:coffeeStops,
    lift: [.16,.32,.43,.54,.67,.84,1], rest: [.18,.39,.58,.72,.81,.92,1],
    serve: [.10,.20,.30,.40,.49,.55,.60,.645,.69,.73,.79,.84,.90,.953,.982,1],
    pluck: [.17,.34,.39,.49,.66,.82,1], deposit: [.18,.38,.54,.69,.78,.90,1],
    paperLift: [.19,.34,.45,.59,.76,.88,1], paperRest: [.18,.36,.55,.69,.79,.89,1],
    paperFile: [.17,.34,.53,.68,.80,.91,1], testLine: [.15,.31,.36,.51,.71,.85,1],
    kyotoGuestSeat: [.13,.20,.26,.34,.40,.43,.49,.55,.61,.67,.73,.77,.84,.89,.94,1],
    seatExchange: [.10,.19,.29,.34,.42,.47,.54,.62,.69,.72,.76,.80,.84,.88,.93,.97,1],
    teaCarry:[.12,.21,.27,.33,.39,.45,.51,.57,.63,.69,.75,.81,.88,1],
    teaDivide:[.10,.18,.26,.32,.37,.42,.47,.52,.57,.62,.67,.72,.77,.82,.88,.94,1],
    cityWork:[.16,.30,.42,.60,.78,.90,1], cityGrip:[.16,.30,.42,.60,.78,.90,1], cityCarry:[.16,.30,.42,.60,.78,.90,1],
    task: [.2,.4,.6,.8,1]
  };
  const wideChoiceBeats = new Set(["salonCompose","londonReading","seattlePickup","cabinetArrival"]);
  function workBetween(before, next) {
    if (!before) return null;
    const from = before.beat, to = next.beat;
    if (from==="leafInspect" && to==="shootInHand") return "pluck";
    if (from==="shootInHand" && to==="harvest") return "deposit";
    if (from!==to && ["kyotoFirst","kyotoSecond"].includes(to)) return "kyotoGuestSeat";
    if (HumanSalon.motion(from,to)) return "seatExchange";
    const tea=V2Tea.motion(from,to);
    if(tea)return tea;
    const london=V2London.motion(from,to,before.heldObject,next.heldObject);
    if(london)return london;
    const city=HumanCoffee.motion(before,next);
    if(city)return city;
    return null;
  }
  class Stage {
    constructor(canvas, changed) {
      this.canvas = canvas;
      this.drawn = "";
      this.renderer = new Renderer(canvas,{exhibition:true});
      this.renderer.onTextureReady = () => { this.dirty = true; };
      this.changed = changed;
      this.walk = { x: 12, z: 10, yaw: 0.16, pitch: 0.34, zoom: 1 };
      this.closeYaw = 0;
      this.keys = new Set();
      this.last = 0;
      this.dirty = true;
      this.lastFrame = 0;
      this.visible = true;
      // The notebook and a background tab suspend presentation. Resume the
      // current reach and camera move from the time the player last saw.
      const panel = document.querySelector("#panel");
      let pausedAt = null;
      const syncClock = () => {
        const now = performance.now();
        if (document.hidden || panel?.open) {
          pausedAt ??= now;
        } else if (pausedAt !== null) {
          for (const clock of [this.workMotion, this.cameraBlend, this.customsUntil]) {
            if (clock) clock.at += now - Math.max(pausedAt, clock.at);
          }
          this.last = now;
          pausedAt = null;
        }
      };
      if (panel) new MutationObserver(syncClock).observe(panel, {attributes: true, attributeFilter: ["open"]});
      document.addEventListener("visibilitychange", syncClock);
      syncClock();
      this.onFrame = this.onFrame.bind(this);
      requestAnimationFrame(this.onFrame);
      new ResizeObserver(() => {
        if (this.shot === "milan" && this.angle) this.updateMilanView();
        this.dirty = true;
      }).observe(canvas);
    }
    set(scene, marks, wide, walk, reduce) {
      const roomChanged = this.room !== scene.room,
        newShot = wide ? "wide" : scene.shot;
      const cut = this.scene !== scene || this.shot !== newShot;
      this.roaming = Boolean(wide);
      if (cut) {
        this.navigated = false;
        this.cameraBlend = !reduce && this.renderer.gl && !roomChanged && !wide && NarrativeCamera.get(marks.beat) && this.lastView
          ? {from:this.lastView,at:performance.now()} : null;
      }
      this.scene = scene;
      const kind = workBetween(this.m, marks);
      const fromPose = this.hotSpots?.__carry;
      const canAnimate = !reduce && !wide && this.renderer.gl;
      if (cut) {
        this.pendingAction = null;
        this.customsUntil = null;
        if (canAnimate && this.room === "customs" && marks.beat === "customsReturn" &&
            ["customsDesk","customsDuty"].includes(this.m?.beat)) {
          this.customsUntil = { at: performance.now(), frame: 0, fromPose, fromHand: this.m.heldObject === "petitionHand" };
        }
      }
      if (cut || reduce) this.workMotion = null;
      if (kind && canAnimate) {
        this.workMotion = { kind, frame: 0, at: performance.now(), fromPose, fromAngle: this.angle, releaseOffset: this.carryOffset };
        if (kind === "serve") this.cameraBlend = null;
      }
      if (cut || kind) {
        this.carryOffset = null;
        this.carryDirty = false;
      }
      if (reduce) this.customsUntil = null;
      this.room = scene.room;
      const sceneKey = [newShot, this.room, window.CaffeineLanguage?.current, JSON.stringify(marks)].join("/");
      const snapToEnd=reduce && !this.reduce;
      const meshChanged = cut || snapToEnd || this.sceneKey !== sceneKey;
      this.sceneKey = sceneKey;
      const trail=GardenTrail.route(marks.beat);
      const enteringTrail=trail && (roomChanged || this.m?.beat!==marks.beat);
      const savedTrail=!this.m ? walk : null;
      if (this.m?.beat!==marks.beat || roomChanged) this.trailDock=null;
      this.m = marks;
      this.shot = wide ? "wide" : scene.shot;
      this.reduce = reduce;
      this.visible = true;
      if (roomChanged) {
        this.walk = {x:12,z:10,yaw:.16,pitch:.34,zoom:1,...walk};
        this.checkRestoredWalk=!trail && Number.isFinite(walk?.x) && Number.isFinite(walk?.z);
      }
      if(enteringTrail){
        this.walk=GardenTrail.initial(trail,marks.beat,savedTrail);
        this.facing=this.walk.trailFacing??trail.initialFacing??this.walk.yaw+Math.PI;
      }
      if(roomChanged && !trail && this.room==="garden") GardenTrail.clearFurniture(this.walk);
      if (cut) {
        this.target = null;
        this.keys.clear();
        this.closeYaw = roomChanged ? walk?.closeYaw || 0 : this.closeYaw;
        this.since = performance.now();
      }
      this.dirty = true;
      this.canvas.dataset.shot = this.shot;
      this.canvas.dataset.room = this.room;
      const theme =
        this.shot === "molecule"
          ? "molecular"
          : this.m.night
            ? "night"
            : this.m.dawn
              ? "dawn"
              : exterior(this.room)
                ? "garden"
                : this.room;
      const viewport = this.canvas.parentElement;
      viewport.dataset.sky = theme;
      const plate=this.shot==="wide" && (this.room==="kyoto" || this.room==="garden")?this.room:null;
      if (plate) {
        viewport.dataset.scenic = plate;
        viewport.style.setProperty("--scenic", "var(--plate-" + plate + ")");
      } else delete viewport.dataset.scenic;
      if (this.shot === "wide") this.prepareWorld();
      else if (meshChanged) this.prepareClose();
      this.redraw(performance.now());
      // Building the first pose of any workstation can take several frames.
      // Begin the movement only after that initial posture has been drawn.
      if (kind && this.workMotion) this.workMotion.at = performance.now();
    }
    prepareWorld() {
      const type = variants[this.room] || this.room;
      const key = [
        type, this.roaming || this.navigated,
        this.m.night,
        this.m.dawn,
        this.m.backFromBoston,
        this.m.stall,
        this.m.officeChoice,
        this.room, this.sceneKey, this.m.firstSeat,
        this.m.extraBushes?.join(","),
      ].join("/");
      if (this.drawn === key) return;
      const mesh = new Mesh(!!this.renderer.gl);
      mesh.indexedActors=this.renderer.gl?"layered":false;
      mesh.walkableWorld=true;this.renderer.studioRoom=this.room;
      if (exterior(type)) Field3DExteriors.build(mesh, type);
      else if (interior(type)) Field3DInteriors.build(mesh, type);
      else NarrativeSets.build(mesh, type, this.m);
      StudioWalker.registerFloor(this.room,mesh);
      StudioWalker.registerPanels(this.room,mesh);
      const placement = AtelierBlocking.arrange(mesh, this.room, this.m, this.closeYaw,
        this.roaming || this.navigated || this.m.beat==="salonCarryWalk");
      this.people = placement.people;
      this.obstacle = placement.obstacle;
      this.restoreWalkablePosition();
      if (this.room === "garden") GardenTrail.leaveCargo(mesh,this.m);
      if (this.room === "garden")
        for (const [id, x, z] of bushes)
          Field3DCast.prop(mesh, id, x, 0.02, z, { room: "garden", picked: this.m.extraBushes?.includes(id) });
      this.renderer.setScene(mesh, { fog: this.m.night ? "#303e49" : "#bdbcb0", haze: [30, 83] });
      this.drawn = key;
    }
    prepareClose() {
      this.drawn = "";
      this.refreshClose(0);
    }
    updateMilanView() {
      this.angle = HumanCoffee.view("milan", {
        ...this.m, workPhase: this.workMotion?.frame ?? 1,
        workKind: this.workMotion?.kind, workFrom: this.workMotion?.fromPose,
        viewportAspect: this.canvas.clientWidth / (this.canvas.clientHeight || 1),
      });
    }
    refreshClose(t, customsMotion = this.customsUntil?.frame) {
      NarrativeMaterials.setAngle(this.closeYaw);
      const m = new Mesh(true),
        s = this.shot,
        opt = {
          ...this.m, time: t, viewportAspect: this.canvas.clientWidth / (this.canvas.clientHeight || 1), rotation: this.m.alignment ?? 90,
          workPhase: this.workMotion?.frame ?? 1, workKind: this.workMotion?.kind,
          workFrom: this.workMotion?.fromPose ?? this.customsUntil?.fromPose,
          workFromAngle: this.workMotion?.fromAngle,
          releaseOffset: this.workMotion?.releaseOffset, carryOffset: this.carryOffset,
          customsMotion, motionFromHand: this.customsUntil?.fromHand
        };
      m.indexedActors=this.renderer.gl?"layered":false;
      this.renderer.studioRoom=this.room;
      let angle;
      this.hotSpots = {};
      if(V2Tea.handlesShot(s) || s==="signalBench"){
        const view=s==="signalBench"?V2Molecule.draw(m,opt):V2Tea.draw(m,s,opt);
        this.hotSpots=view.targets;
        angle=view.camera;
        if(this.room==="kyoto"){
          NarrativeMaterials.dress(m,"kyoto",opt);
          AtelierSurfaces.dress(m,"kyoto",NarrativeMaterials.openBack);
        }
      } else if (["roast", "infuse", "chem"].includes(s)) {
        Field3DBench.build(m, s, opt);
        if (m.roastTargets) Object.assign(this.hotSpots,m.roastTargets);
        if (m.panHandle) this.hotSpots.panGrip = m.panHandle;
        if (opt.beat === "cupLens") NarrativeTable.extraction(m);
        angle = Field3DBench.camera(s);
      } else if (s === "molecule") {
        const focus = opt.beat === "carbonylStudy" ? "O" : opt.beat === "nitrogenStudy" ? "N" : null;
        Field3DBench.molecule(m, 0, 0, 0, 1.1, ((opt.moleculeAngle || 0) * Math.PI) / 180, { focus });
        angle = { eye: [0, 0.2, 4.8], target: [0, 0, 0], fov: 37 };
      } else if (s === "leaf") {
        if(opt.beat==="leafReveal")m.data = CaffeineSpecimen.mesh().data.slice();
        NarrativeTable.leafStudy(m, opt, t);
        this.hotSpots=NarrativeTable.targets(m);
        angle = opt.beat === "leafReveal"
          ? { eye: [0, 0.95, 5.4], target: [-0.1, 0.12, 0], fov: 34 }
          : { eye: [.22, .97, 2.05], target: [.16, .40, .05], fov: 39 };
      } else {
        const type = this.room === "cafe" && s === "office" ? "cafe" : { vial: "pharmacy" }[s] || s;
        NarrativeTable.draw(
          m,
          type,
          {
            ...opt,
            rightsNoted: opt.rightsNoted ?? (opt.bostonFiled && opt.heardRights),
            labelText: opt.labelText || opt.printedLabel || opt.shelfText,
            objectRotation: opt.objectRotation || 0,
          },
          t,
        );
        this.hotSpots = NarrativeTable.targets(m);
        NarrativeMaterials.dress(m, type, opt);
        AtelierSurfaces.dress(m, type, NarrativeMaterials.openBack);
        const handoffView = type === "london" && NarrativeTable.londonView?.(opt);
        angle = (type==="londonCoffee" && V2London.camera(opt)) ||
          (["milan","seattle"].includes(type) && HumanCoffee.view(type,opt)) ||
          (type === "salon" && HumanSalon.view(opt)) || handoffView || (opt.cupStudy
          ? {eye:[1.49,.83,1.28],target:[1.34,.30,.15],fov:34}
          : (type === "customs" ? NarrativeTable.camera("customs") : NarrativeCamera.get(opt.beat)) || NarrativeTable.camera(type,opt));
      }
      if (this.room === "origin" && this.m.shelfDistance) {
        angle = { ...angle, eye: angle.eye.map((v, i) => angle.target[i] + (v - angle.target[i]) * 1.35) };
      }
      this.angle = angle;
      const clinical = ["family","pharmacy","chemistry"].includes(this.room);
      const daylight = s === "molecule" ? null : clinical ? [-1.15,-.4,.45] : [-1.45,-.5,.94];
      this.renderer.setScene(m, {fog:clinical?"#b5c6c4":"#b5b09b",haze:[13,40],center:[0,.25,0],range:6,daylight});
      this.dirty = true;
    }
    afterMotion(action) {
      if (!this.workMotion && !this.customsUntil) return false;
      this.pendingAction = action;
      return true;
    }
    moveCarry(dx, dy, base = [0,0,0]) {
      const cam = this.cam, leaf = this.shot === "leaf";
      const anchor = leaf ? this.hotSpots.budGrip : this.hotSpots.pickup;
      if (!anchor) return;
      const offset = base || [0,0,0];
      const depth = this.projectPoint(...anchor).depth;
      const world = cam.right.map((v,i) => 2 * depth * (dx*v/cam.fx - dy*cam.up[i]/cam.fy));
      const bounds = leaf ? [[-.17,.44],[-.22,.19],[-.13,.22]]
        : this.room === "customs" ? [[-.31,.32],[-.14,.18],[-.23,.14]]
        : [[-.46,.19],[-.17,.23],[-.14,.24]];
      this.carryOffset = world.map((v,i) => clamp(v + offset[i], ...bounds[i]));
      this.carryDirty = true;
    }
    orbit(dx, dy = 0) {
      if (this.shot === "wide") {
        this.walk.yaw += dx;
        this.walk.pitch = clamp(this.walk.pitch + dy, 0.12, 0.78);
      } else {
        const rear = NarrativeMaterials.isRear(this.closeYaw);
        this.closeYaw += dx;
        if (rear !== NarrativeMaterials.isRear(this.closeYaw)) this.refreshClose(0);
      }
      this.dirty = true;
      this.changed();
    }
    zoom(factor) {
      this.walk.zoom = clamp(this.walk.zoom * factor, 0.68, 1.5);
      this.dirty = true;
      this.changed();
    }
    reset() {
      Object.assign(this.walk, { yaw: 0.16, pitch: 0.34, zoom: 1 });
      const rear = NarrativeMaterials.isRear(this.closeYaw);
      this.closeYaw = 0;
      if (rear && this.shot !== "wide") this.refreshClose(0);
      this.dirty = true;
      this.changed();
    }
    restoreWalkablePosition() {
      if(!this.checkRestoredWalk || !(this.roaming || this.navigated) || GardenTrail.route(this.m.beat))return;
      this.checkRestoredWalk=false;
      const w=this.walk;
      if(this.canWalk(w.x,w.z))return;
      // Older rooms allowed saved positions inside a person, furniture or beyond
      // a floor edge. Search outward only on the first return to that walking map.
      const cx=clamp(w.x,2,22),cz=clamp(w.z,4,12);
      for(let ring=0;ring<=132;ring++){
        const radius=.16*ring,n=Math.max(1,Math.ceil(2*Math.PI*radius/.20));
        for(let i=0;i<n;i++){
          const a=2*Math.PI*i/n,x=cx+radius*Math.cos(a),z=cz+radius*Math.sin(a);
          if(!this.canWalk(x,z))continue;
          Object.assign(w,{x,z,travel:0,legMotion:0});
          this.walkCycle=null;this.target=null;this.dirty=true;
          this.changed();
          return;
        }
      }
    }
    startNavigation() {
      if (this.navigated) return;
      this.navigated=true;
      if (!this.roaming && this.shot==="wide" && this.people?.some(p=>p.id==="player")) this.prepareWorld();
      this.restoreWalkablePosition();
    }
    moveTo(x, z, done) {
      this.startNavigation();
      const path = AtelierBlocking.route([this.walk.x,this.walk.z],[clamp(x,2,22),clamp(z,4,12)],(px,pz)=>this.canWalk(px,pz));
      this.target = path.length ? {path, index:0, done} : null;
      if (!this.target) done?.();
    }
    canWalk(x, z) {
      if (this.room==="garden" && !GardenTrail.permits(x,z)) return false;
      const box = this.obstacle;
      if (box && x>box[0] && x<box[1] && z>box[2] && z<box[3]) return false;
      if (StudioWalker.onDeck(this.room) && !Field3DExteriors.bridgeAllows(x,z)) return false;
      if(!StudioWalker.floorAllows(this.room,x,z))return false;
      if(this.people?.some(p=>Math.hypot(p.x-x,p.z-z)<.36))return false;
      return x >= 2 && x <= 22 && z >= 4 && z <= 12;
    }
    step(dt) {
      const w = this.walk;
      let dx = 0,
        dz = 0;
      if (this.keys.size) {
        this.startNavigation();
        const h = Number(this.keys.has("d")) - Number(this.keys.has("a")),
          v = Number(this.keys.has("s")) - Number(this.keys.has("w"));
        dx = h * Math.cos(w.yaw) + v * Math.sin(w.yaw);
        dz = v * Math.cos(w.yaw) - h * Math.sin(w.yaw);
        this.target = null;
      } else if (this.target) {
        let [tx,tz] = this.target.path[this.target.index];
        const finalApproach=this.trailDock && this.target.index===this.target.path.length-1;
        if (Math.hypot(tx-w.x,tz-w.z)<(finalApproach?.009:.095)) {
          if (++this.target.index>=this.target.path.length) {
            const done=this.target.done;this.target=null;done?.();return false;
          }
          [tx,tz]=this.target.path[this.target.index];
        }
        dx=tx-w.x;dz=tz-w.z;
      }
      const length = Math.hypot(dx, dz);
      if (!length) return false;
      const outdoors=StudioWalker.onDeck(this.room);
      const direction=Math.atan2(dx,dz),current=this.facing??Math.PI;
      const delta=Math.atan2(Math.sin(direction-current),Math.cos(direction-current));
      this.facing=current+clamp(delta,-7*dt,7*dt);
      const strideFactor=Math.max(.18,Math.cos(delta));
      const step = Math.min(dt*(outdoors?1.65:1.48)*strideFactor, this.keys.size ? 2 : length) / length;
      const oldX=w.x,oldZ=w.z;
      const x = w.x + dx * step,
        z = w.z + dz * step;
      if (this.canWalk(x, w.z)) w.x = x;
      if (this.canWalk(w.x, z)) w.z = z;
      const distance=Math.hypot(w.x-oldX,w.z-oldZ);
      if(distance<.00001)return Math.abs(delta)>.006;
      w.travel=(w.travel||0)+distance;
      if(GardenTrail.route(this.m.beat)){
        GardenTrail.observe(this);
        w.trailFacing=this.facing;
        this.changed();
      }
      return true;
    }
    onFrame(t) {
      if (this.visible && !document.hidden && !document.querySelector("#panel[open]") && this.scene) {
        const dt = clamp((t - this.last) / 1000, 0, this.shot==="wide" ? .16 : .09);
        const moving = this.shot === "wide" && this.step(dt);
        GardenTrail.advance(this,dt);
        if(this.shot==="wide"){
          const last=this.walk.legMotion||0;
          this.walk.legMotion=moving?Math.min(1,last+8*dt):Math.max(0,last-6*dt);
          if(last!==this.walk.legMotion)this.dirty=true;
        }
        if (this.customsUntil) {
          const reading = this.customsUntil;
          const stops = reading.fromHand ? [.11,.213,.30,.3875,.47,.545,.629,.72,.8145,.9475,1]
            : [.125,.25,.35,.47,.60,.735,.925,1];
          const next = stops.find(stop => stop > reading.frame) ?? 1;
          const elapsed = Math.floor((t-reading.at)/(reading.fromHand ? 2600 : 2200)*30)/30;
          const p = Math.min(next,elapsed);
          if (p>this.customsUntil.frame) {
            this.customsUntil.frame=p;
            this.refreshClose(0,p);
            if(p===1)this.customsUntil=null;
          }
        }
        if(this.workMotion){
          const motion=this.workMotion;
          const timing = motion.kind === "cityWork" ? counterTiming[this.m.beat] : null;
          const shortOrder = timing === counterTiming.seattlePickup && this.m.cityDrink !== "latte" && this.m.cityUse !== "commute";
          const seconds = shortOrder ? 2.40 : timing?.seconds ?? duration[motion.kind];
          const elapsed = Math.max(0,t-motion.at)/(1000*seconds);
          const stops = timing?.stops ?? contactStops[motion.kind];
          const nextContact = stops.find(stop => stop > motion.frame) ?? 1;
          // Use the display timestamp. The stop itself still receives an exact
          // pose even when a late frame crosses contact or release.
          const p = Math.min(nextContact, elapsed);
          if(p>motion.frame){
            motion.frame=p;
            this.refreshClose(0);
            if(p===1)this.workMotion=null;
          }
        }
        if(this.carryDirty){this.carryDirty=false;this.refreshClose(0);}
        const handWork=this.shot==="roast" || this.shot==="infuse";
        const water=this.shot==="dock" && this.m.night;
        const walker=this.shot==="wide" && (this.roaming || this.navigated);
        const interval=this.renderer.gl?450:950;
        const ambient=!this.reduce && (handWork || water || walker) && t-this.lastFrame>interval;
        if (this.dirty || moving || this.cameraBlend || ambient) {
          if (ambient && !walker && !this.dirty && !this.cameraBlend) this.refreshClose(t/1000);
          this.redraw(t, moving);
          GardenTrail.finish(this);
        }
        if (!this.workMotion && !this.cameraBlend && typeof StudioLayerCache !== "undefined") StudioLayerCache.warmScene(this);
        if (this.pendingAction && !this.workMotion && !this.customsUntil) {
          const action = this.pendingAction;
          this.pendingAction = null;
          action();
        }
      }
      this.last = t;
      requestAnimationFrame(this.onFrame);
    }
    redraw(t, moving = false) {
      if (!this.scene || !this.visible) return;
      let eye, target, fov;
      let extendingOrbit=false;
      const aspect = this.renderer.resize();
      let dynamic = empty;
      if (this.shot === "wide") {
        const trail=GardenTrail.route(this.m.beat);
        const w=this.walk, composed=!this.roaming && !this.navigated && !trail;
        const overview=this.room==="garden"||this.room==="kyoto";
        const pitch = composed ? Math.max(.11,w.pitch-.17) : w.pitch;
        const dist = (composed ? (overview?7.8:5.35) : trail?5.65:7.85) * w.zoom * clamp(1.05/aspect,1,1.48);
        const yaw=w.yaw+(composed?.24:0);
        target=composed ? (this.room==="kyoto"?[10.45,.87,7.1]:[11.85,1.03,6.65]) : trail ? [w.x-1.2*Math.sin(yaw),.98,w.z-1.2*Math.cos(yaw)] : [w.x,1.12,w.z-1.4];
        eye=[target[0]+Math.sin(yaw)*dist*Math.cos(pitch),target[1]+Math.sin(pitch)*dist,target[2]+Math.cos(yaw)*dist*Math.cos(pitch)];
        fov=aspect<.85?57:43;
        if (!composed) {
          const body=[w.x,StudioWalker.groundHeight(this.room,w.x,w.z)+1.04,w.z];
          const allowed=StudioWalker.limitCamera(this.room,body,eye),last=this.orbitClearance;
          const ratio=last?.room===this.room && !this.reduce
            ? Math.min(allowed,last.ratio+2.6*clamp((t-last.time)/1000,0,.18)) : allowed;
          this.orbitClearance={room:this.room,ratio,time:t};
          if(ratio<1){
            extendingOrbit=ratio<allowed-.0001;
            eye=eye.map((n,i)=>body[i]+(n-body[i])*ratio);
            target=target.map((n,i)=>body[i]+(n-body[i])*ratio*ratio);
            const reach=Math.hypot(eye[0]-body[0],eye[1]-body[1],eye[2]-body[2]);
            eye[1]+=.85*Math.max(0,1.35-reach);
          }
          const actor={x:w.x,y:.018,z:w.z,id:"player",room:this.room,yaw:this.facing??Math.PI,walking:moving,travel:w.travel||0,legMotion:w.legMotion||0,stride:moving?Math.sin(t/92):0,time:this.reduce?0:t/1000};
          dynamic=StudioWalker.pose(this,actor);
        }
      } else {
        let { eye: e, target: a, fov: f } = this.angle;
        target = a;
        fov = f;
        const yaw = this.closeYaw + (this.shot === "leaf" ? ((this.m.leafAngle || 0) * Math.PI) / 180 : 0),
          dx = e[0] - a[0],
          dz = e[2] - a[2],
          tableChoice=(this.shot==="london" && !this.m.cupStudy && ["londonServe","showRefusal"].includes(this.m.beat))
            || wideChoiceBeats.has(this.m.beat),
          choicePhase = this.workMotion?.kind === "serve" && !this.workMotion.fromPose?.cupStudy ? 1-this.workMotion.frame : 0,
          mobile = clamp((tableChoice?1.66:1.2+.46*choicePhase) / Math.max(.38, aspect), 1, tableChoice?2.65:1.76) * this.walk.zoom;
        eye = [
          a[0] + (Math.cos(yaw) * dx + Math.sin(yaw) * dz) * mobile,
          a[1] + (e[1] - a[1]) * mobile,
          a[2] + (Math.cos(yaw) * dz - Math.sin(yaw) * dx) * mobile,
        ];
      }
      if (this.cameraBlend) {
        const {from,at}=this.cameraBlend;
        const p=this.workMotion?.kind==="serve"?this.workMotion.frame:clamp((t-at)/430,0,1), ease=p*p*(3-2*p);
        const mix=(a,b)=>a+(b-a)*ease;
        eye=eye.map((v,i)=>mix(from.eye[i],v));target=target.map((v,i)=>mix(from.target[i],v));
        fov=mix(from.fov,fov);
        if (p>=1) this.cameraBlend=null;
      }
      this.lastView={eye,target,fov};
      this.cam = camera(eye, target, fov, aspect || 1.6);
      this.renderer.draw(this.cam, dynamic);
      GardenTrail.paint(this);
      if (this.shot === "roast") PanWork.follow(this);
      this.dirty = extendingOrbit;
      this.lastFrame = t;
    }
    tap(nx, ny) {
      if (!this.cam || this.shot !== "wide") return;
      const loc = ground(this.cam, nx, ny);
      if (!loc) return;
      if (GardenTrail.route(this.m.beat)) GardenTrail.steer(this,...loc);
      else this.moveTo(...loc);
    }
    projectPoint(x, y, z) {
      return project(this.cam, x, y, z);
    }
  }
  return { Stage, rooms, bushes };
})();
