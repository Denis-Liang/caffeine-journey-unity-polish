"use strict";

// An authored path ties each step to a footprint on the floor. The supporting
// sole keeps its world transform while the hips, shoulders and other foot move.
const KyotoSteps = (() => {
  const clamp = t => Math.max(0, Math.min(1, t));
  const mix = (a,b,t) => a+(b-a)*t;
  const turn = (a,b,t) => a+t*Math.atan2(Math.sin(b-a),Math.cos(b-a));
  function path(points, heading) {
    const last=points.length-1;
    function curve(t) {
      const u=clamp(t)*last, i=Math.min(last-1,Math.floor(u)), q=u-i;
      const a=points[Math.max(0,i-1)], b=points[i], c=points[i+1], d=points[Math.min(last,i+2)];
      return b.map((v,k)=>.5*(2*v+(-a[k]+c[k])*q+(2*a[k]-5*v+4*c[k]-d[k])*q*q+
        (-a[k]+3*v-3*c[k]+d[k])*q*q*q));
    }
    const divisions=last*24, arc=[0];
    let prev=points[0];
    for(let i=1;i<=divisions;i++) {
      const next=curve(i/divisions);
      arc.push(arc[i-1]+Math.hypot(next[0]-prev[0],next[1]-prev[1]));
      prev=next;
    }
    return progress=>{
      const t=clamp(progress), distance=t*arc[divisions];
      let i=1;
      while(i<divisions && arc[i]<distance)i++;
      const param=(i-1+(distance-arc[i-1])/(arc[i]-arc[i-1]||1))/divisions;
      const [x,z]=curve(param), a=curve(param-.001), b=curve(param+.001);
      return {x,z,yaw:heading(t,Math.atan2(b[0]-a[0],b[1]-a[1]))};
    };
  }

  function walk(path, phase, count, scale, options={}) {
    const t=clamp(phase), step=Math.min(count-1,Math.floor(t*count)), q=t*count-step;
    const root=path(t), c=Math.cos(root.yaw), s=Math.sin(root.yaw);
    const walkFeet={}, footYaw={}, footPitch={};
    const swingSide=(step%2===0)!==Boolean(options.rightFirst)?'left':'right';
    const wave=Math.sin(Math.PI*q)**2;
    const sway=(swingSide==='left'?-1:1)*.012*scale*wave;
    const x=root.x+c*sway,z=root.z-s*sway;
    const land=(index)=>index<0?0:index>=count-2?1:(index+1.43)/count;
    for(const [name,side] of [['left',1],['right',-1]]) {
      const swing=name===swingSide;
      const before=land(step-(swing?2:1)),after=swing?land(step):before;
      function print(at) {
        const p=path(at), foot=(at===0?options.start:at===1?options.end:null)?.[name]||[side*.10,-.008];
        const a=Math.cos(p.yaw), b=Math.sin(p.yaw);
        return {x:p.x+scale*(a*foot[0]+b*foot[1]),z:p.z+scale*(a*foot[1]-b*foot[0]),yaw:p.yaw};
      }
      const a=print(before),b=print(after),u=swing?q*q*(3-2*q):0;
      const dx=mix(a.x,b.x,u)-x,dz=mix(a.z,b.z,u)-z;
      const lift=Math.min(.108,Math.hypot(a.x-b.x,a.z-b.z)/(scale*4))*(swing?wave:0);
      // The gravel slab reaches -.2675; the actors' calibrated floor is -.275.
      // Keep the bevel of the supporting shoe a millimetre above the visible grit.
      walkFeet[name]=[(c*dx-s*dz)/scale,.085+(options.floorOffset??.0075)/scale+lift,(s*dx+c*dz)/scale];
      footYaw[name]=turn(a.yaw,b.yaw,u)-root.yaw;
      footPitch[name]=swing && lift>0?.17*wave*Math.cos(Math.PI*q):0;
    }
    const stride=Math.max(-1,Math.min(1,(walkFeet.left[2]-walkFeet.right[2])/.52));
    return {x,z,yaw:root.yaw,walkFeet,footYaw,footPitch,stride};
  }
  return {path,walk,turn};
})();

// Contact points, furniture and complete articulated characters share world coordinates.
// All ink, including the player's label, is part of the mesh.
const NarrativeTable = (() => {
  const brass = "#b58b49",
    ivory = "#f3e7cc",
    ink = "#3f4238";
  const walnut = "#674535",
    honey = "#b58255",
    cream = "#ece5d1";
  const green = "#365949",
    red = "#914d39",
    pewter = "#93aaa7";
  const TAU = Math.PI * 2;
  const cache = new Map();
  const localized = new Set();
  let building;
  function currentLanguage() {
    return typeof window !== "undefined" && window.CaffeineLanguage?.current === "zh" ? "zh" : "en";
  }

  function openBack() {
    return typeof NarrativeMaterials !== "undefined" && NarrativeMaterials.openBack;
  }
  function meshFor(key, build) {
    if (openBack() && [
      "tea room", "customs", "meeting room", "label counter", "canton shop", "nursery bench",
      "cafe aisle", "office", "family quiet corner", "receiving window", "display cabinet"
    ].includes(key)) key += " cutaway";
    let variant = localized.has(key) ? key + "/" + currentLanguage() : key;
    if (!cache.has(variant)) {
      const parent = building, m = new Expedition3D.Mesh();
      building = key;
      try { build(m); } finally { building = parent; }
      if (localized.has(key)) variant = key + "/" + currentLanguage();
      const geometry=m.pack();
      geometry.staticScenery=true;
      cache.set(variant,geometry);
    }
    if (building && localized.has(key)) localized.add(building);
    return cache.get(variant);
  }

  // Stationary assemblies recur on every animation frame. Preserve their
  // transformed vertex blocks for the renderer, including their baked colours.
  // A moving prop has at most four placements cached, even during a long pour.
  const placements=new WeakMap();
  function place(s,data,x,y,z,yaw=0,scale=1) {
    if(s.blocks && !x && !y && !z && !yaw && scale===1){
      s.appendPacked(data);
      return;
    }
    const c=Math.cos(yaw)*scale, a=Math.sin(yaw)*scale;
    if(s.blocks && data.length>=288){
      let recent=placements.get(data);
      if(!recent){recent=new Map();placements.set(data,recent);}
      const key=[x,y,z,yaw,scale].join("/");
      let packed=recent.get(key);
      if(!packed){
        packed=new Float32Array(data.length);
        for(let i=0;i<data.length;i+=6){
          packed[i]=x+c*data[i]+a*data[i+2];
          packed[i+1]=y+scale*data[i+1];
          packed[i+2]=z-a*data[i]+c*data[i+2];
          packed[i+3]=data[i+3]; packed[i+4]=data[i+4]; packed[i+5]=data[i+5];
        }
        if(recent.size>=4)recent.delete(recent.keys().next().value);
        packed.staticScenery=data.staticScenery;
        recent.set(key,packed);
      }
      s.appendPacked(packed);
      return;
    }
    for(let i=0;i<data.length;i+=6){
      s.data.push(x+c*data[i]+a*data[i+2],y+scale*data[i+1],z-a*data[i]+c*data[i+2],
        data[i+3],data[i+4],data[i+5]);
    }
  }

  function rect(s, a, b, c, d, color) {
    s.tri(a, b, c, color);
    s.tri(a, c, d, color);
  }
  function line(s, points, thickness, color, sides = 5) {
    for (let i = 1; i < points.length; i++) s.beam(points[i - 1], points[i], thickness, color, sides);
  }
  function loop(s, fn, segments, thickness, color) {
    const p = [];
    for (let i = 0; i <= segments; i++) p.push(fn((i * TAU) / segments));
    line(s, p, thickness, color, 5);
  }
  function dish(s, x, y, z, r, profile, sides = 18) {
    for (let j = 1; j < profile.length; j++) {
      const [lo, h0] = profile[j - 1],
        [hi, h1, col] = profile[j];
      for (let i = 0; i < sides; i++) {
        const a = (i * TAU) / sides,
          b = ((i + 1) * TAU) / sides;
        const p = (rad, h, t) => [x + rad * r * Math.cos(t), y + h * r, z + rad * r * Math.sin(t)];
        rect(s, p(lo, h0, a), p(lo, h0, b), p(hi, h1, b), p(hi, h1, a), col);
      }
    }
  }

  const glyphCache = new Map();
  function glyphRuns(str) {
    if (!str || typeof document === "undefined") return null;
    if (glyphCache.has(str)) return glyphCache.get(str);
    const c = document.createElement("canvas"),
      size = 19;
    const ctx = c.getContext("2d");
    if (!ctx) return null;
    const font = "bold " + size + 'px "Noto Sans CJK SC","Arial",sans-serif';
    ctx.font = font;
    const w = Math.max(1, Math.min(1024, Math.ceil(ctx.measureText(str).width) + 2));
    c.width = w;
    c.height = 23;
    ctx.font = font;
    ctx.textBaseline = "top";
    ctx.fillStyle = "#000";
    ctx.fillText(str, 1, 0, w - 1);
    const bytes = ctx.getImageData(0, 0, w, c.height).data,
      runs = [];
    for (let row = 0; row < c.height; row++) {
      let start = -1;
      for (let col = 0; col <= w; col++) {
        const on = col < w && bytes[(row * w + col) * 4 + 3] > 100;
        if (on && start < 0) start = col;
        if (!on && start >= 0) {
          runs.push([start, col, row]);
          start = -1;
        }
      }
    }
    const result = { runs, w, h: c.height };
    if (glyphCache.size >= 140) glyphCache.delete(glyphCache.keys().next().value);
    glyphCache.set(str, result);
    return result;
  }
  function print(s, str, x, y, z, maxWidth, height, color = ink, upright = false) {
    const g = glyphRuns(String(str).slice(0, 72));
    if (!g) return;
    const scale = Math.min(maxWidth / g.w, height / g.h),
      left = x - (g.w * scale) / 2;
    const top = upright ? y + (g.h * scale) / 2 : z - (g.h * scale) / 2;
    const at = (a, b) => (upright ? [left + a * scale, top - b * scale, z] : [left + a * scale, y, top + b * scale]);
    for (const [lo, hi, row] of g.runs) rect(s, at(lo, row), at(hi, row), at(hi, row + 1), at(lo, row + 1), color);
  }
  function lang(en, zh) {
    if (building) localized.add(building);
    return currentLanguage() === "zh" ? zh : en;
  }
  function paper(s, x, z, w, d, title, { y = 0.015, stock = ivory, band = green, fold = false, seal = false } = {}) {
    s.box(x, y + 0.009, z, w, 0.018, d, stock);
    // Rule and three lines below the heading are deliberate typographic marks.
    s.box(x, y + 0.02, z - d * 0.34, w * 0.86, 0.003, 0.016, band);
    print(s, title, x, y + 0.023, z - d * 0.13, w * 0.87, d * 0.28, ink);
    for (let i = 0; i < 3; i++) {
      const width = w * (i === 2 ? 0.43 : 0.72);
      s.box(x - w * 0.36 + width / 2, y + 0.02, z + d * (0.095 + i * 0.092), width, 0.003, 0.009, "#b7aa8a");
    }
    if (fold) s.box(x, y + 0.02, z + 0.013, w * 0.94, 0.004, 0.011, "#c2ae86");
    if (seal) {
      s.cone(x + w * 0.32, y + 0.033, z + d * 0.27, 0.064, 0.062, 0.025, red, 11);
      s.cone(x + w * 0.32, y + 0.048, z + d * 0.27, 0.041, 0.039, 0.006, "#b97858", 10);
    }
  }
  // Bounds are the actual edges of each work surface. Feet stay on the
  // room floor; a worker can slide along an edge to receive a document.
  const spaces = {
    londonCoffee: {top:[-2.1,2.2,-.89,.70],floor:-.86,size:1.14},
    vienna: {top:[-2.40,2.12,-.82,.73],floor:-.83,size:1.13},
    milan: {top:[-2.06,2.10,-.85,.63],floor:-.84,size:1.14},
    seattle: {top:[-1.91,1.98,-.82,.68],floor:-.84,size:1.14},
    teaRoom:   { top: [-1.72, 1.82, -0.54, 0.96], floor: -1.04, size: 1.27 },
    london:    { top: [-2.10, 2.10, -1.39, 1.19], floor: -1.11, size: 1.48 },
    customs:   { top: [-1.92, 1.77, -0.82, 1.19], floor: -1.13, size: 1.35 },
    aftermath: { top: [-1.91, 1.91, -1.00, 0.92], floor: -1.13, size: 1.35 },
    canton:    { top: [-1.91, 1.91, -0.95, 1.26], floor: -1.18, size: 1.4 },
    assam:     { top: [-1.72, 1.62, -0.96, 1.29], floor: -1.13, size: 1.36 },
    origin:    { top: [-1.99, 1.69, -0.94, 0.96], floor: -1.14, size: 1.36 },
    coffeeCherry: { top: [-1.9, 1.95, -1.1, 1.0], floor: -1.13, size: 1.35 },
    family:    { top: [-1.42, 1.22, -0.49, 0.825], floor: -0.615, size: 1.09 },
    pharmacy:  { top: [-2.28, 2.28, -1.005, 0.645], floor: -0.64, size: 1.10 },
    office:    { top: [-1.90, 0.62, -0.66, 0.64], floor: -0.605, size: 1.10 },
    dock:      { floor: 0.007, size: 0.95 },
    hall:      { floor: -0.38, size: 1.01 },
    kyoto:     { floor: -0.275, size: 0.94 },
    salon:     { floor: -0.754, size: 1.04 },
    cafe:      { floor: -0.615, size: 1.08 },
    leaf:      { floor: -1.29, size: 1.40 }
  };
  const rooms = new WeakMap();
  const occupied = new WeakMap();
  const hotSpots = new WeakMap();
  const poseCache = new Map();
  function tabletop(s, tone = walnut, room = rooms.get(s)) {
    const { top: [xl, xr, zb, zf], floor } = spaces[room];
    const x = (xl + xr) / 2, z = (zb + zf) / 2, width = xr - xl, depth = zf - zb;
    s.box(0, floor - 0.065, 0, 17, 0.13, 14, "#847563");
    s.box(x, -0.085, z, width, 0.148, depth, tone);
    for (let i = 1; i < 5; i++) s.box(x, -0.009, zb + depth * i / 5, width - 0.012, 0.006, 0.009, "#795b46");
    for (const side of [-1, 1]) {
      s.box(x, -0.14, z + side * (depth / 2 - 0.024), width - 0.014, 0.046, 0.038, "#936b49");
      s.box(x, -0.214, z + side * (depth / 2 - 0.16), width - 0.30, 0.108, 0.064, tone);
      for (const end of [-1, 1]) {
        const px = x + end * (width / 2 - 0.18), pz = z + side * (depth / 2 - 0.17);
        s.box(px, (floor - 0.13) / 2, pz, 0.095, -floor - 0.13, 0.095, tone);
        s.box(px, floor + 0.077, pz, 0.12, 0.137, 0.12, "#735642");
      }
    }
  }
  function backwall(s, wall, wood, glass) {
    if (openBack()) return;
    s.box(0, 1.12, -2.67, 17, 4.5, 0.18, wall);
    for (let j = -2; j <= 2; j++) {
      const x = j * 1.64;
      s.box(x, 1.56, -2.52, 1.39, 2.53, 0.11, wood);
      s.box(x, 1.56, -2.44, 1.26, 2.35, 0.05, glass);
      s.box(x, 1.56, -2.39, 0.031, 2.35, 0.055, wood);
      s.box(x, 1.47, -2.39, 1.27, 0.035, 0.055, wood);
    }
    s.box(0, 0.3, -2.32, 9, 0.1, 0.31, wood);
  }
  const chairMesh = new Map();
  function workSeat(s, a) {
    // Seat height follows the sitting pelvis. The rear stretcher and back
    // remain outside the character's coat in a reverse shot.
    const clinical = ["family", "pharmacy", "office"].includes(a.room);
    const tone = clinical ? "#728e86" : a.room === "london" ? "#765743" : "#927452";
    const key = tone + (a.room === "dock" ? "-low" : "");
    if (!chairMesh.has(key)) {
      const b = new Expedition3D.Mesh();
      for (const dx of [-0.187, 0.187]) for (const dz of [-0.165, 0.165])
        b.beam([dx * 1.12, 0.013, dz * 1.12], [dx, 0.454, dz], 0.026, tone, 7);
      for (const dx of [-0.187, 0.187]) {
        b.beam([dx * 1.03, 0.17, -0.17], [dx * 1.03, 0.17, 0.17], 0.018, tone, 6);
        if (a.room !== "dock")
          b.beam([dx, 0.41, -0.178], [dx, 0.79, -0.25], 0.023, tone, 7);
      }
      b.box(0, 0.434, 0, 0.444, 0.053, 0.412, tone);
      b.box(0, 0.466, 0, 0.422, 0.041, 0.393, clinical ? "#8ca59a" : "#ac8b64");
      if (a.room !== "dock") b.box(0, 0.745, -0.24, 0.415, 0.095, 0.04, tone);
      chairMesh.set(key, b.pack());
    }
    place(s, chairMesh.get(key), a.x, a.y, a.z, a.yaw, a.scale);
  }

  function station(s, x, z, coat, skin, side, id, settings = {}) {
    const room = rooms.get(s);
    const { floor, size } = spaces[room];
    return { id, room, x, y: floor, z, coat, skin, scale: size, side, lean: 0.06,
      yaw: Math.atan2(-0.48 * x, 0.25 - z), gaze: [0, 0.16, 0.12], ...settings };
  }
  function perform(s, a) {
    if(s.omitVisitor && a.id==="player")return;
    if(s.rosterDetail) a={...a,detail:s.rosterDetail};
    remember(s, a);
    if (a.seated && !a.useExistingSeat) workSeat(s, a);
    const key=JSON.stringify(a);
    let data = poseCache.get(key);
    if (!data || (s.indexedActors && !data.indexed)) {
      data = Field3DCast.packed(a,s.indexedActors);
      if (poseCache.size >= 14) poseCache.delete(poseCache.keys().next().value);
    } else poseCache.delete(key);
    poseCache.set(key, data);
    const from=s.vertexCount;
    s.appendPacked(data);
    s.markActor(from);
  }
  const backgroundRoles = {
    dock: "worker", hall: "resident", aftermath: "resident", canton: "scribe",
    assam: "grower", kyoto: "wayfarer", origin: "barista", family: "parent",
    pharmacy: "parent", customs: "trader"
  };

  // Test actual shoulder locations: an actor turns, leans across the edge,
  // and uses the nearer arm. All lengths remain the rig's anatomical lengths.
  function reachPose(a, point, grip) {
    const dx = point[0] - a.x, dz = point[2] - a.z;
    let best;
    const room = a.room;
    for (const turn of [-0.48, 0.48]) {
      const yaw = Math.atan2(dx, dz) + turn;
      const options = { ...a, room, yaw, lean: a.lean, gaze: a.lookAt || point };
      const shoulders = Field3DCast.landmarks(options).shoulder;
      for (const side of ["left", "right"]) {
        const anchor = shoulders[side];
        const distance = Math.hypot(point[0] - anchor[0], point[1] - anchor[1], point[2] - anchor[2]);
        if (!best || distance < best.distance)
          best = { options: { ...options, reach: [{ side, point, grip }] }, distance };
      }
    }
    return best;
  }

  function takePosition(s, actor, point, grip) {
    const { top } = spaces[actor.room];
    if (!top || actor.fixed) return perform(s, reachPose(actor, point, grip).options);
    const [xl, xr, zb, zf] = top;
    const [tx, , tz] = point;
    const c = actor.seated ? 0.145 * actor.scale : 0.155 * actor.scale;
    const offset = actor.side * actor.scale * 0.29;
    const clamp = (v, min, max) => Math.max(min, Math.min(v, max));
    const x = clamp(tx + offset, xl - c, xr + c);
    const z = clamp(tz - 0.22 * actor.scale, zb - c, zf + c);
    const candidates = [
      [actor.x, actor.z], [actor.side < 0 ? xl - c : xr + c, z],
      [x, zb - c], [x, zf + c], [actor.side > 0 ? xl - c : xr + c, z],
      [actor.side < 0 ? xl - c : xr + c, tz + 0.57 * actor.scale],
      [tx - offset, zb - c], [tx - offset, zf + c], [tx, zb - c], [tx, zf + c]
    ];
    let best;
    for (const [px, pz] of candidates) {
      if (px > xl - c && px < xr + c && pz > zb - c && pz < zf + c) continue;
      const pose = reachPose({ ...actor, x: px, z: pz }, point, grip);
      const beyond = Math.max(0, pose.distance - (Field3DCast.reachLimit - 0.035) * actor.scale);
      // Retain the assigned seat whenever the hand can reach. Otherwise find
      // the nearest accessible edge with a clear line of sight from the player.
      const neighbors = occupied.get(s) || [];
      const crowding = neighbors.reduce((sum, other) => {
        if (other.id === actor.id) return sum;
        const clearance = (other.scale + actor.scale) * 0.235;
        return sum + Math.max(0, clearance - Math.hypot(px - other.x, pz - other.z)) * 14;
      }, 0);
      const digit = Field3DCast.landmarks(pose.options).fingertip[pose.options.reach[0].side];
      const gap = Math.hypot(...digit.map((v, i) => v - point[i]));
      const score = gap * 120 + beyond * 18 + crowding + Math.hypot(px - actor.x, pz - actor.z) * 0.25
        + (pz > zf && !(actor.id === "player" && actor.room === "london") ? 0.38 : 0) + pose.distance * 0.07;
      if (!best || score < best.score) best = { score, actor: pose.options };
    }
    perform(s, best.actor);
  }

  function remember(s, a) {
    if (!occupied.has(s)) occupied.set(s, []);
    const others = occupied.get(s);
    const existing = others.findIndex(other => other.id === a.id);
    if (existing >= 0) others[existing] = a;
    else others.push(a);
  }
  function person(s, x, z, cloth, skin, side, role, active, t, settings = {}) {
    const a = station(s, x, z, cloth, skin, side, role, settings);
    remember(s, a);
    if (!active) perform(s, a);
    return a;
  }

  function hand(s, tip, side, cloth, skin = "#c38f70", grip = "relaxed", actor) {
    const room = rooms.get(s);
    const a = actor || station(s, tip[0] + side * 0.85, tip[2] - 0.45, cloth, skin,
      side, backgroundRoles[room] || "worker", { seated: room === "pharmacy" });
    takePosition(s, { ...a, lean: a.seated ? 0.34 : 0.43 }, tip, grip);
  }

  function playerHand(s, x, y, z) {
    const room = rooms.get(s), side = x < -0.6 ? -1 : 1;
    const seatX = room === "london" ? x - 0.18 * side : x + 0.73 * side;
    const seatZ = room === "london" ? spaces.london.top[3] + 0.24 : z + 0.62;
    const a = station(s, seatX, seatZ, "#657a6c", "#b8876c", side, "player",
      { seated: ["pharmacy","london"].includes(room) });
    hand(s, [x, y, z], a.side, a.coat, a.skin, "pinch", a);
  }
  function saucer(s, x, z, scale = 1, tea = true, mismatch = false) {
    const porcelain = mismatch ? "#d4d8c1" : "#f0e8cf",
      trim = mismatch ? "#7d9b98" : "#9a774f";
    const cup = meshFor("cup-" + tea + "-" + mismatch, (m) => {
      if (typeof AtelierObjects !== "undefined") {
        AtelierObjects.teacup(m, {y: 0.038, radius: 0.228, height: 0.235, kind: "porcelain", handle: true,
          liquid: tea ? 0.78 : 0, saucer: true, line: trim, glaze: porcelain});
        return;
      }
      dish(m, 0, 0.008, 0, 1, [
        [0, 0],
        [0.31, 0, porcelain],
        [0.38, 0.041, porcelain],
        [0.4, 0.059, trim],
        [0.36, 0.067, porcelain],
        [0, 0.032, porcelain],
      ]);
      dish(m, 0, 0.046, 0, 1, [
        [0, 0],
        [0.13, 0, trim],
        [0.145, 0.048, porcelain],
        [0.226, 0.17, porcelain],
        [0.237, 0.235, trim],
        [0.219, 0.24, porcelain],
        [0.19, 0.145, porcelain],
        [0.09, 0.066, porcelain],
        [0, 0.061, porcelain],
      ]);
      if (tea) m.cone(0, 0.235, 0, 0.208, 0.212, 0.012, "#a16c38", 20);
      loop(m, (a) => [0.247 + 0.084 * Math.cos(a), 0.175 + 0.084 * Math.sin(a), 0], 12, 0.017, trim);
      for (let k = 0; k < 9; k++) {
        const a = (k * TAU) / 9;
        m.ball(0.216 * Math.sin(a), 0.188, 0.216 * Math.cos(a), 0.015, 0.015, 0.012, trim, 0);
      }
    });
    place(s, cup, x, 0, z, 0, scale * 0.62);
  }
  function pot(s, x, z) {
    if (typeof AtelierObjects !== "undefined") {
      AtelierObjects.teapot(s, {kind:"english", x, y:.014, z, radius:.25, height:.39});
      return;
    }
    const data = meshFor("silver pot", (m) => {
      dish(m, 0, 0, 0, 1, [
        [0, 0.01],
        [0.25, 0.012, pewter],
        [0.28, 0.07, "#d7d8c3"],
        [0.2, 0.14, pewter],
        [0.41, 0.25, "#b5c1b5"],
        [0.44, 0.48, "#b7c7bc"],
        [0.34, 0.6, "#e6e4ca"],
        [0.24, 0.63, pewter],
        [0.27, 0.68, "#cbd3c1"],
        [0.19, 0.75, "#bdc7bb"],
        [0, 0.76, "#dee1c9"],
      ]);
      m.ball(0, 0.795, 0, 0.07, 0.06, 0.07, walnut, 1);
      line(
        m,
        [
          [0.34, 0.3, 0],
          [0.56, 0.4, 0],
          [0.65, 0.58, 0],
          [0.77, 0.64, 0],
        ],
        0.071,
        "#c9d3c4",
        8,
      );
      const handle = [
        [-0.33, 0.58, 0],
        [-0.54, 0.61, 0],
        [-0.63, 0.51, 0],
        [-0.65, 0.33, 0],
        [-0.55, 0.23, 0],
        [-0.36, 0.28, 0],
      ];
      line(m, handle, 0.055, walnut, 7);
      for (let i = 0; i < 10; i++) {
        const a = (i * TAU) / 10;
        line(
          m,
          [
            [0.38 * Math.cos(a), 0.29, 0.38 * Math.sin(a)],
            [0.435 * Math.cos(a), 0.48, 0.435 * Math.sin(a)],
          ],
          0.009,
          "#d9decd",
          4,
        );
      }
    });
    place(s, data, x, 0.014, z, 0, 0.66);
  }
  function envelope(s, x, z, open) {
    s.box(x, 0.034, z, 0.76, 0.035, 0.45, "#e0cca4");
    line(
      s,
      [
        [x - 0.35, 0.057, z - 0.18],
        [x, 0.062, z + 0.045],
        [x + 0.35, 0.057, z - 0.18],
      ],
      0.009,
      "#ae9771",
      4,
    );
    if (open) s.tri([x - 0.36, 0.058, z - 0.22], [x + 0.36, 0.058, z - 0.22], [x, 0.12, z - 0.47], "#ecddbb");
    s.cone(x + 0.02, 0.065, z + 0.028, 0.071, 0.064, 0.014, "#8f493a", 10);
  }
  function servingTray(s, x, z) {
    const tray = meshFor("engraved oval silver tray", b => {
      const rows = [[.62,.355,.094,"#777e73"],[.62,.355,.118,"#c4c8b8"],
        [.603,.34,.132,"#e0dec4"],[.57,.303,.126,"#adb3a5"],
        [.53,.255,.116,"#c5c9b9"],[0,0,.116,"#c2c6b5"]];
      for(let j=1;j<rows.length;j++) {
        const [rx,rz,y,tone]=rows[j], [ax,az,ay]=rows[j-1];
        for(let k=0;k<44;k++) {
          const u=k*TAU/44, v=(k+1)*TAU/44;
          const low=[ax*Math.cos(u),ay,az*Math.sin(u)], next=[ax*Math.cos(v),ay,az*Math.sin(v)];
          const high=[rx*Math.cos(u),y,rz*Math.sin(u)];
          if(rx===0) b.tri(low,next,high,tone);
          else rect(b,low,next,[rx*Math.cos(v),y,rz*Math.sin(v)],high,tone);
        }
      }
      for(const side of [-1,1]) {
        const handle = [];
        for(let j=0;j<=12;j++) {
          const a=-Math.PI/2+j*Math.PI/12;
          handle.push([side*(.552+.122*Math.cos(a)),.125+.019*Math.cos(a),.139*Math.sin(a)]);
        }
        line(b,handle,.0095,"#bac0af",9);
        for (const end of [-1,1]) b.ball(side*.55,.132,end*.14,.029,.008,.020,"#d1d0b8",1);
      }
      for (let j=0;j<22;j++) {
        const a=j*TAU/22, xx=.565*Math.cos(a), zz=.287*Math.sin(a);
        b.tri([xx-.013,.123,zz],[xx,.124,zz+.007],[xx+.010,.123,zz],"#919a8a");
      }
      for(const px of [-.35,.35]) for(const pz of [-.17,.17])
        b.ball(px,.062,pz,.042,.038,.033,"#8c9387",1);
    });
    place(s,tray,x,0,z);
  }
  function servingPose(actor,motion){
    const {feet,bodyYaw,lean,gaze,stride,point,side,grip,closure,aim,palm}=motion;
    return {...actor,x:feet[0],z:feet[1],yaw:bodyYaw,lean,gaze,stride,
      reach:[{side,point,grip,closure,aim,palm}]};
  }
  function receivingPose(actor,motion){
    return {...actor,yaw:motion.yaw,lean:motion.lean,gaze:motion.gaze,reach:[motion.under,motion.brace]};
  }
  function londonCast(s,m){
    const returned=!!(m.refusal||m.governorReport),who=returned?m.shownTo||"keeper":m.firstCup||"keeper";
    const service=returned?null:LondonService.sample(m),company={};
    for(const [id,[x,z,coat,skin,side]] of Object.entries(LondonService.costumes)){
      const actor=station(s,x,z,coat,skin,side,id,{seated:id!=="keeper"});
      company[id]=actor;
      remember(s,actor);
      if(returned){if(id!==who)perform(s,actor);continue;}
      const p=LondonService.places[id];
      if(!p){perform(s,actor);continue;}
      const motion=service.receiver?.id===id?service.receiver:LondonService.waiting(id);
      perform(s,receivingPose(actor,motion));
    }
    if(service){
      const player=station(s,0,0,"#657a6c","#b8876c",1,"player");
      perform(s,servingPose(player,service.giver));
    }
    return {service,company,who};
  }
  // Same poses as the live renderer; queried by the offline contact and continuity test.
  function inspectLondon(m){
    const service=LondonService.sample(m);
    const actor=(id,opts)=>Field3DCast.landmarks({room:"london",id,y:spaces.london.floor,scale:spaces.london.size,...opts});
    const giver=actor("player",servingPose({},service.giver));
    if(!service.receiver)return {service,giver};
    const r=service.receiver,[x,z]=LondonService.costumes[r.id];
    return {service,giver,recipient:actor(r.id,receivingPose({x,z,seated:r.id!=="keeper"},r))};
  }
  function caddyLid(s,opened){
    const panel=meshFor("London hinged caddy lid "+opened,b=>{
      const wood=meshFor("London caddy lid leaf",leaf=>{
        leaf.box(0,0,.254,.763,.052,.514,"#9aa781");
        leaf.box(0,.029,.254,.694,.010,.435,"#6d8468");
        leaf.box(0,-.029,.254,.64,.008,.375,"#c4b592");
        leaf.box(0,-.036,.254,.386,.005,.197,"#e4d3a5");
        for(const x of [-.195,.195])leaf.cone(x,-.039,.254,.010,.010,.005,brass,8);
      });
      const mark=meshFor("London green tea lid mark",f=>print(f,lang("GREEN","绿茶"),0,0,0,.312,.108,"#3c5b46"));
      const a=opened?1.27:0, cs=Math.cos(a),sn=Math.sin(a);
      function sheet(data,markSide=false){
        for(let i=0;i<data.length;i+=6){
          const y=markSide ? -.039 : data[i+1], z=markSide ? .254-data[i+2] : data[i+2];
          b.data.push(data[i],cs*y+sn*z,cs*z-sn*y,data[i+3],data[i+4],data[i+5]);
        }
      }
      sheet(wood);sheet(mark,true);
    });
    place(s,panel,1.48,.422,-1.234);
  }
  function london(s, m, t) {
    place(
      s,
      meshFor("tea room", (b) => {
        backwall(b, "#789083", "#756452", "#eee4c1");
        tabletop(b, walnut, "london");
        b.box(0, 0.004, -0.16, 4.14, 0.02, 2.44, "#b9b397");
        for (const x of [-2.0, 2.0]) b.box(x, 0.02, -0.16, 0.028, 0.006, 2.38, "#d9ca9c");
        pot(b, -1.22, -0.85);
        b.box(-0.14, 0.052, -1.04, 0.75, 0.065, 0.51, "#826541");
        b.box(-0.14, 0.095, -1.04, 0.73, 0.034, 0.48, "#e6d6ad");
        b.box(-0.14, 0.124, -1.04, 0.75, 0.026, 0.51, "#567363");
        print(b, "1852", -0.14, 0.143, -1.04, 0.45, 0.14, "#ead6a5");
        b.box(1.48,.056,-.98,.72,.09,.49,"#66654a");
        for(const side of [-1,1]){
          b.box(1.48+side*.339,.236,-.98,.042,.328,.49,"#3c6759");
          b.box(1.48,.236,-.98+side*.227,.639,.328,.036,"#416658");
          b.beam([1.48+side*.238-.030,.417,-1.228],[1.48+side*.238+.030,.417,-1.228],.019,brass,9);
        }
        b.box(1.48,.117,-.98,.619,.05,.409,"#a69165");
        b.box(1.48, 0.17, -0.718, 0.13, 0.12, 0.022, brass);
        b.box(1.48, 0.17, -0.701, 0.024, 0.063, 0.012, "#4c4939");
      }),
      0,
      0,
      0,
    );
    const rec = m.firstCup,
      returned = Boolean(m.refusal || m.governorReport);
    // Older saves store the recipient and scene. New visits also record the
    // player's inspection, so the lid and invoice keep their visible state.
    const caddyOpened=!!m.caddyOpened||(rec==="keeper"&&m.beat!=="keeperFirst");
    const invoiceSpread=!!m.invoiceSpread||(rec==="trader"&&m.beat!=="traderFirst");
    caddyLid(s,caddyOpened);
    const {service,company,who}=londonCast(s,m);
    const [, , activeCoat, activeSkin, activeSide]=LondonService.costumes[who]||LondonService.costumes.keeper;
    const attendant=company[who]||company.keeper;
    const [trayX, ,trayZ]=LondonService.source;
    s.shadow(trayX, 0.033, trayZ, 0.64, 0.37, "#908970");
    servingTray(s, trayX, trayZ);
    const china = {radius:0.1414,height:0.1457,kind:"porcelain",handle:true,
      liquid:0.78,saucer:false,line:"#7d9b98",glaze:"#d4d8c1"};
    const cup = meshFor("single London cup", b => {
      if (typeof AtelierObjects !== "undefined") AtelierObjects.teacup(b, china);
      else {
        dish(b,0,0,0,1,[[0,.003],[.067,.004,ivory],[.086,.032,ivory],[.143,.142,ivory],[.135,.146,pewter],
          [.124,.086,ivory],[.064,.018,ivory],[0,.015,ivory]]);
        loop(b,a=>[.157+.038*Math.cos(a),.083+.044*Math.sin(a),0],14,.009,ivory);
      }
    });
    const plate = meshFor("matching London saucer", b => {
      if (typeof AtelierObjects !== "undefined") AtelierObjects.teasaucer(b,china);
      else dish(b,0,0,0,1,[[0,-.006],[.15,-.007,ivory],[.236,.018,ivory],[.219,.026,pewter],[0,.001,ivory]]);
    });
    const pickups={};
    const plateX=returned?(m.rightsNoted?.14:-1.48):trayX;
    const plateY=returned?.029:LondonService.source[1], plateZ=returned?.15:trayZ;
    place(s,plate,plateX,plateY,plateZ);
    if(!returned){
      // Three empty saucers are already at the guests' places. The cup travels
      // on the giver's fingers and then in the receiver's hands; the tray stays here.
      for(const p of Object.values(LondonService.places))place(s,plate,...p.dish);
      const trace=meshFor("wet arc in the cup well",b=>{
        const arc=Array.from({length:28},(_,i)=>{
          const a=-.36+i*.139;
          return [.063*Math.cos(a),.00095,.063*Math.sin(a)];
        });
        line(b,arc,.0014,"#a39473",5);
        b.ball(-.042,.0012,-.044,.007,.0013,.0034,"#a99772",1);
        b.ball(-.056,.0012,-.038,.003,.0012,.0024,"#b8ac8b",1);
      });
      place(s,trace,plateX,plateY,plateZ);
    }
    const at=service?service.cup:[plateX,plateY,plateZ];
    place(s,cup,...at,service?.yaw||0);
    if(m.beat==="londonServe"){
      pickups.pickup=[at[0],at[1]+.097,at[2]];
      if(m.heldObject==="cupLift")pickups.restCup=[trayX,plateY+.018,trayZ];
    }
    if(service)pickups.__carry=service;
    const openLetter=!!m.letterOpened||m.beat==="bostonLetter";
    if(!returned&&!openLetter){
      // The original letter stays underneath the MP's empty saucer. A waxed
      // corner remains visible when the first cup reaches this place setting.
      const folded=meshFor("folded letter sealed on its exposed wing",b=>{
        b.box(0,.003,0,.54,.006,.285,"#dbcca7");
        rect(b,[-.269,.006,-.14],[.269,.006,-.14],[.193,.0068,.027],[-.186,.0068,.071],"#eadab9");
        line(b,[[-.269,.007,-.14],[-.186,.0075,.071],[.193,.0075,.027]],.0018,"#a18f70",5);
        b.cone(-.222,.010,.055,.024,.022,.007,"#964e3c",13);
      });
      const [letterX,,letterZ]=LondonService.places.mp.dish;
      place(s,folded,letterX-.095,.014,letterZ+.040,-.13);
      if(m.beat==="mpFirst")pickups.openLetter=[letterX-.301,.03,letterZ+.14];
    }else if(!returned){
      paper(s,-1.46,.49,.78,.42,lang("Boston","波士顿"),{stock:"#ead8af",band:"#a58e68"});
      line(s,[[-1.55,.036,.29],[-1.55,.037,.47],[-1.55,.036,.68]],.0022,"#b39d79",5);
      s.cone(-1.80,.039,.64,.020,.018,.005,"#964e3c",13);
    }else envelope(s,-.86,.46,true);
    if(m.beat==="keeperFirst")pickups.turnLid=[1.48,.451,-.85];
    const invoiceX=m.showed_mp ? 1.12 : invoiceSpread ? .69 : .63;
    const invoiceZ=m.showed_mp ? -.66 : invoiceSpread ? -.46 : -.65;
    const invoiceWidth=invoiceSpread||returned ? .84 : .46;
    paper(
      s,
      invoiceX,invoiceZ,invoiceWidth,.38,
      lang("Invoice", "账页"),
      { stock: "#e1cda0", band: "#8b6949" },
    );
    if(!invoiceSpread&&!returned){
      line(s,[[invoiceX-.18,.038,invoiceZ+.12],[invoiceX,.052,invoiceZ+.109],[invoiceX+.18,.038,invoiceZ+.089]],.004,"#aa9474",5);
    }
    if(m.beat==="traderFirst")pickups.spread=[invoiceX,.044,invoiceZ];
    if (m.tradeDone) {
      const hasVoice = m.tradeVoice === "family";
      paper(
        s,
        -1.25,
        0.94,
        1.22,
        0.41,
        hasVoice ? lang("Family account", "家属转述") : lang("Voice unrecorded", "声音待访"),
        { stock: "#d6ddc3", band: green },
      );
    }
    if (m.beat?.startsWith("assam") && m.dateOrder) {
      const credits = [
        [m.bookCredit, lang("Book · Fortune", "书 · 福琼")],
        [m.plantCredit, lang("Plant · Assam", "茶树 · 阿萨姆")],
        [
          m.craftCredit,
          m.craftCredit === "makers"
            ? lang("Chinese tea makers", "中国制茶师傅")
            : lang("Name unrecorded", "个人姓名未载"),
        ],
      ];
      credits.forEach(([known, label], i) => {
        const x = -1.19 + i * 1.17;
        if (known) paper(s, x, 0.92, 1.12, 0.39, label, { band: green });
        else s.box(x, 0.023, 0.92, 1.12, 0.018, 0.39, "#b4a98b");
      });
    }
    if (m.assamDone) {
      const lines = String(lang(m.sampleEN || "", m.sampleZH || "")).split(/\n/);
      s.box(0.33, 0.031, 0.99, 1.66, 0.03, 0.41, "#efe4c7");
      lines.slice(0, 2).forEach((l, i) => print(s, l, 0.33, 0.05, 0.93 + i * 0.14, 1.56, 0.12, ink));
    }
    if (returned) {
      const to = m.shownTo,
        keeper = to === "keeper" || to === "housekeeper";
      const x = keeper || !to ? 1.04 : to === "mp" ? -1.16 : to === "host" ? -0.50 : 0.65;
      const pageZ = to === "host" || to === "trader" ? -0.69 : 0.22;
      const height = m.heldObject === "recordHand" ? 0.31 : 0.04;
      paper(s, x, pageZ, 1.3, 0.89, lang("Return requested", "请求退运"), { fold: true, seal: false, y: height });
      print(
        s,
        lang("16 Dec 1773 · no pass", "1773 年 12 月 16 日 · 拒发通行证"),
        x,
        height + 0.027,
        pageZ + 0.27,
        1.11,
        0.12,
        red,
      );
      if (m.beat === "showRefusal") pickups.pickup = [x,height+.031,pageZ];
      if (m.beat === "returnLondon") pickups.paper = [x,height+.031,pageZ];
      if (["dock","hall"].includes(m.bostonWitness)) {
        const onWharf = m.bostonWitness === "dock";
        paper(s, onWharf ? .53 : -.03, onWharf ? .84 : .75, 1.11, .36,
          onWharf ? lang("Wharf · 16 Dec", "栈桥 · 12 月 16 日") : lang("Witness · 17 Dec", "见证者 · 12 月 17 日"),
          {stock:onWharf ? "#dfe6d0" : "#e4d6c4",band:onWharf ? green : "#946c58"});
      }
      if (m.heldObject === "recordHand") playerHand(s, x + 0.55, height + 0.023, pageZ + 0.23);
      hand(s, [x + (activeSide > 0 ? 0.59 : -0.59), height + 0.033, pageZ - 0.15], activeSide, activeCoat, activeSkin, "pinch", attendant);
      if (m.rightsNoted) paper(s, -0.37, -0.71, 0.84, 0.52, lang("Duty & privilege", "税与特权"), { band: red });
    }
    if (m.beat === "londonTable") {
      pickups.letter = returned ? [-.86,.05,.46] : openLetter ? [-1.46,.04,.49] : [-1.96,.03,.08];
      pickups.book = [-.14,.143,-1.04];
      pickups.invoice = [invoiceX,.038,invoiceZ];
    }
    if (["londonServe","showRefusal"].includes(m.beat)) {
      for (const id of m.beat === "londonServe" ? ["mp","trader","keeper"] : ["mp","keeper"]) {
        const a = occupied.get(s).find(p => p.id === id);
        if (a) pickups[id] = actorTarget(a);
      }
    }
    hotSpots.set(s,pickups);
  }
  // Three strands turn about the centre line. Control points are in the same
  // world space as the rig's fingertips, the bollard and the ship's rail.
  function hawser(s, points, radius, steps) {
    const twist = [[],[],[]];
    let travelled = 0, last;
    for (let j=0;j<=steps;j++) {
      const along = j/steps*(points.length-1);
      const k = Math.min(points.length-2,Math.floor(along)), u = along-k;
      const a = points[Math.max(0,k-1)], b = points[k], c = points[k+1], d = points[Math.min(points.length-1,k+2)];
      const p = b.map((x,i)=>.5*(2*x+(-a[i]+c[i])*u+(2*a[i]-5*x+4*c[i]-d[i])*u*u+(-a[i]+3*x-3*c[i]+d[i])*u*u*u));
      const tangent = b.map((x,i)=>.5*(-a[i]+c[i]+2*(2*a[i]-5*x+4*c[i]-d[i])*u+3*(-a[i]+3*x-3*c[i]+d[i])*u*u));
      const length = Math.hypot(...tangent)||1;
      const [tx,ty,tz] = tangent.map(v=>v/length);
      const sideLength = Math.hypot(tx,tz)||1;
      const nx=tz/sideLength,nz=-tx/sideLength;
      if(last) travelled += Math.hypot(...p.map((v,i)=>v-last[i]));
      for(let n=0;n<3;n++){
        const angle = TAU*(travelled/(radius*4.2)+n/3);
        const C=.46*radius*Math.cos(angle), S=.46*radius*Math.sin(angle);
        twist[n].push([p[0]+nx*C+ty*nz*S,p[1]+(tz*nx-tx*nz)*S,p[2]+nz*C-ty*nx*S]);
      }
      last=p;
    }
    for(let i=0;i<3;i++) line(s,twist[i],radius*.58,["#ad976e","#927c55","#bea67a"][i],6);
  }

  function dock(s, m, t) {
    const atNight=m.beat==="wharfNight", dawn=m.beat==="dockDawn", after=atNight||dawn;
    const base=meshFor("wharf deck and moored vessel/"+atNight,b=>{
      b.box(0,-.44,-26,122,.12,78,atNight?"#334b4f":"#547b7f");
      place(b,meshFor("quay caulked decking",v=>AtelierObjects.exhibit(v,"wharfPlanks")),0,0,.41);
      const post=meshFor("quay bollard",v=>AtelierObjects.exhibit(v,"wharfBollard"));
      for(const x of [-1.83,1.86])place(b,post,x,.006,-1.12);
      // Open deck inside the historic working vessel's planked hull.
      for(let i=0;i<9;i++){
        const outside=Math.abs(i-4)/4;
        const stem=-2.91+.47*outside*outside, stern=3.28-.36*outside*outside;
        b.box((stem+stern)/2,.249,-2.24+(i-4)*.118,stern-stem,.055,.114,i%2?"#887357":"#79664e");
      }
      b.beam([.64,.24,-2.43],[.61,2.88,-2.43],.063,"#6b543d",9);
      b.beam([-.51,1.4,-2.44],[1.68,1.4,-2.42],.047,"#81694c",7);
      for(const x of [-1.54,2.4])b.beam([x,.24,-2.38],[.61,2.4,-2.43],.015,"#585c50",6);
      const coamingX=-.38,z=-2.18;
      for(const sign of [-1,1]){
        b.box(coamingX+sign*.442,.316,z,.043,.084,.55,"#574c3c");
        b.box(coamingX,.316,z+sign*.26,.90,.084,.038,"#675440");
      }
      // The breast line always remains secured. Its small working end can be handled.
      const turns=Array.from({length:39},(_,i)=>{
        const u=i/38,a=-1.51-u*TAU*1.7;
        return [-1.83+.159*Math.cos(a),.401-.09*u,-1.12+.159*Math.sin(a)];
      });
      hawser(b,[[-1.17,.319,-1.82],[-1.46,.302,-1.58],turns[0]],.025,28);
      line(b,turns,.028,"#9c8762",9);
      hawser(b,[turns.at(-1),[-1.65,.12,-.81],[-1.53,.049,-.41],[-1.09,.047,.07],[-.89,.048,.26]],.024,52);
      const coil=Array.from({length:99},(_,i)=>{
        const u=i/98,a=-1.46+u*TAU*3.1,r=.305-u*.105;
        return [-.86+r*Math.cos(a),.034+.008*u,.493+r*.75*Math.sin(a)];
      });
      hawser(b,coil,.021,260);
      // A low coopered box serves as a writing and counting surface on the quay.
      b.box(.77,.283,.32,.69,.54,.49,"#735c43");
      for(let i=0;i<5;i++)b.box(.77+(i-2)*.144,.562,.32,.139,.033,.54,i%2?"#9c805b":"#aa916c");
      for(const x of [.49,1.05])b.box(x,.276,.57,.031,.51,.012,"#5a5a4b");
      // An actual seat supports the worker's hip at dock height.
      b.box(-1.03,.418,-.03,.36,.060,.34,"#887358");
      for(const x of [-1.16,-.90])for(const zz of [-.14,.08])
        b.beam([x,.405,zz],[x+(x+1.03)*.23,.008,zz],.029,"#69573d",7);
    });
    place(s,base,0,0,0);
    if(!after){
      for(let i=0;i<6;i++)s.box(-.38+(i-2.5)*.139,.351,-2.18,.136,.039,.48,i%2?"#8c7759":"#987f60");
      const cargo=meshFor("tea chest aboard Dartmouth",b=>AtelierObjects.exhibit(b,"wharfChest"));
      place(s,cargo,-2.04,.279,-2.18,-.12);
    }else{
      const leafDrift=meshFor("wet tea beside the hull",b=>{
        for(let j=0;j<52;j++){
          const a=j*2.39996,r=.07+.047*Math.sqrt(j);
          const x=r*Math.cos(a),z=r*.42*Math.sin(a);
          leaf(b,x,.001+(j%3)*.001,z,.026+(j%5)*.006,.009,a,"#716544");
        }
      });
      for(let i=0;i<4;i++)place(s,leafDrift,-.82+i*.54,-.363+.003*Math.sin(t+i),-1.536-.042*(i%2),i*.77,.75);
    }
    const p=m.beat==="dockRope"?0:m.workKind==="testLine"?m.workPhase:1;
    const fingerClose=ease((p-.05)/.27), tension=ease((p-.36)/.48);
    const slack=[-.37,.485,.382], taut=[-.27,.600,.488];
    const end=slack.map((v,i)=>lerp(v,taut[i],tension));
    const workerAt=[-.649,.618,.233];
    const worker=station(s,-1.03,-.03,"#586962","#b98265",-1,"worker",{seated:true,fixed:true,useExistingSeat:true});
    const tail=[[-.79,.060,.32],[-.76,.115,.332],[-.697,.394,.251],workerAt,
      [-.547,.431+.143*tension,.288+.045*tension],end];
    hawser(s,tail,.018,52);
    hand(s,workerAt,-1,worker.coat,worker.skin,"hold",worker);
    const picks={};
    if(!after){
      const player=station(s,.23,.29,"#677568","#bd9475",1,"player",{seated:true,fixed:true,lookAt:m.beat==="dockWork"?[-2.04,.64,-2.18]:m.beat==="dockPrice"?[.94,.60,.33]:end});
      const loose=[-.185,.532,.553];
      const target=loose.map((v,i)=>lerp(v,end[i],fingerClose));
      hand(s,target,1,player.coat,player.skin,fingerClose<.94?"relaxed":"hold",player);
      const coins=[.92,.585,.33];
      const pile=meshFor("worn copper change",b=>{
        b.cone(0,.004,0,.032,.032,.008,"#986e43",22);
        b.cone(0,.009,0,.026,.026,.002,"#ac8659",22);
        line(b,[[-.010,.011,.008],[-.004,.011,-.012],[.007,.011,-.015],[.012,.011,.003]],.0024,"#927450",5);
      });
      const counted=m.heardPrice;
      const stackX = counted ? .96 : .984, stackZ = counted ? .312 : .33;
      for(let i=0;i<7;i++){
        if(i<4) place(s,pile,stackX,coins[1]+i*.009,stackZ,.2*i);
        else place(s,pile,.79+(i-4)*.051,.585,.376+Math.sin(i)*.031,i);
      }
      const seller=station(s,1.24,.15,"#795d49","#b48a67",1,"merchant",{fixed:true});
      hand(s,[stackX,.625,stackZ],1,seller.coat,seller.skin,"pluck",seller);
      const request=[.564,.602,.375];
      paper(s,request[0],request[2],.32,.256,lang("Request","申请"),{y:.572,band:"#705646",stock:"#e0cfab",fold:true});
      Object.assign(picks,{rope:slack,price:coins,listenPrice:coins,worker:workerAt,listenWorker:workerAt,office:request});
    }else if(atNight){
      const lamp=meshFor("quay witness lantern",b=>AtelierObjects.exhibit(b,"wharfLantern"));
      place(s,lamp,.675,.581,.34,.08);
      picks.bring=[.675,.752,.34];
    }else{
      const pageAt=[.74,.585,.31];
      paper(s,pageAt[0],pageAt[2],.53,.34,lang("Dec 17 · account","十七日 · 转述"),{y:.574,band:"#826a4d",stock:"#dfceb0"});
      const witness=station(s,1.23,.16,"#746458","#aa8169",1,"resident",{fixed:true});
      hand(s,[.962,.606,.278],1,witness.coat,witness.skin,"pinch",witness);
      picks.write=pageAt;
    }
    hotSpots.set(s,picks);
  }
  const lerp=(a,b,t)=>a+(b-a)*t;
  const ease=t=>{t=Math.max(0,Math.min(1,t));return t*t*(3-2*t);};
  // Fictional educational prop, not a facsimile. Ruled ink, folds and edge
  // curl are real surface geometry, so they follow the page even in motion.
  function petitionCurl(x,z){
    return .010*Math.pow(Math.max(0,(z+.225)/.450),5)
      +.014*Math.max(0,x/.32)**4*Math.max(0,z/.225)**2
      +.004*Math.exp(-((z-.007)**2)/.00012)+.0016*Math.sin(x*11+z*6);
  }
  function customsLeaf(s,pose,returned=false){
    const data=meshFor("customs leaf/"+returned,b=>{
      const title=lang("Request to return","退运申请");
      const w=.64,d=.45;
      const edge=(u,v)=>[u*w/2+(1-Math.abs(v))*.002*Math.sin(v*13),0,v*d/2+(1-Math.abs(u))*.002*Math.sin(u*11)];
      const stocks=["#e1cfa8","#e8d7b2","#e3d0ab","#e8d6af","#e5d4af"];
      const lower=q=>[q[0],-.0044,q[2]];
      const wall=(A,B)=>rect(b,A,B,lower(B),lower(A),"#aa916a");
      for(let j=0;j<14;j++)for(let i=0;i<18;i++){
        const u=i/9-1,v=j/7-1,U=u+1/9,V=v+1/7;
        const a=edge(u,v),q=edge(U,v),c=edge(U,V),e=edge(u,V);
        rect(b,a,q,c,e,stocks[(i*3+j*7+(i*j)%7)%5]);
        rect(b,lower(e),lower(c),lower(q),lower(a),"#c9b38a");
        if(j===0)wall(a,q); if(j===13)wall(c,e);
        if(i===0)wall(e,a); if(i===17)wall(q,c);
      }
      const stroke=(x,z,w,h,col)=>rect(b,[x,.0047,z],[x+w,.0047,z],[x+w,.0047,z+h],[x,.0047,z+h],col);
      print(b,lang("BOSTON  /  1773","波士顿  ·  1773"),0,.0047,-.167,.35,.043,"#755041");
      stroke(-.272,-.126,.544,.002,"#7a6951");
      print(b,title,0,.0047,-.086,.50,.058,"#3f3027");
      print(b,lang("Dartmouth  ·  Francis Rotch","达特茅斯号  ·  弗朗西斯·罗奇"),0,.0047,-.021,.50,.038,"#61513b");
      for(let j=0;j<4;j++){
        const z=.018+j*.034;
        stroke(-.267,z,.534,.0016,"#b4a07c");
        for(let i=0;i<9-j;i++){
          const x=-.254+i*.054;
          stroke(x,z-.009,.023+.014*(.5+.5*Math.sin(i*7.3+j*14)),.0022,"#82765b");
        }
      }
      print(b,returned?lang("RETURNED","已退回"):lang("OWNER’S REQUEST","船主请求"),-.119,.0047,.173,.24,.037,returned?"#8a4234":"#695943");
      stroke(-.268,.198,.536,.0016,"#a79872");
      for(let i=0;i<b.data.length;i+=6){
        const x=b.data[i],z=b.data[i+2];
        b.data[i+1]+=petitionCurl(x,z);
      }
    });
    const {object:[x,y,z],yaw,pitch}=pose;
    const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
    for(let i=0;i<data.length;i+=6){
      const u=data[i], h=data[i+1], v=data[i+2], depth=v*cp-h*sp;
      s.data.push(x+u*cy+depth*sy,y+h*cp+v*sp,z-u*sy+depth*cy,data[i+3],data[i+4],data[i+5]);
    }
  }

  function customsRoom(b) {
    // Staged as a small port office, not a replica of the surviving 19th-century Custom House.
    const walnut="#54372a", dark="#302622", brassage="#a27643", panel="#424e48";
    const floor=spaces.customs.floor;
    b.box(0,floor-.055,.66,32,.11,18,"#54483b");
    for(let i=-15;i<=15;i++){
      const x=i*.39;
      b.box(x,floor+.006,.40,.388,.012,11,["#5f5141","#5a4e3e","#645444","#514638"][Math.abs(i)%4]);
      b.box(x-.19,floor+.013,.44,.006,.004,11,"#352e29");
    }
    if(!openBack()){
    b.box(0,1.13,-3.42,21,3.75,.12,"#555e54");
    // The side return closes the room in the oblique wide and narrow views.
    b.box(-4.26,1.13,1.85,.17,3.75,10.6,"#535e52");
    b.box(-4.16,-.36,1.85,.07,.77,10.6,"#384840");
    b.box(-4.10,-.04,1.85,.075,.054,10.6,"#66634c");
    for(let z=-2.9;z<6;z+=.70){
      b.box(-4.10,-.339,z,.019,.494,.64,"#47534b");
      b.box(-4.085,-.337,z,.017,.405,.53,"#525e50");
    }
    for(const z of [-2.15,-.35,1.45,3.2]){
      b.box(-4.10,1.05,z,.047,2.10,.105,"#5c6553");
      b.box(-4.058,.83,z,.025,1.62,.022,"#77735a");
    }
    b.box(0,-.42,-3.35,21,.68,.061,"#343f3a");
    b.box(0,-.070,-3.30,21,.075,.095,"#5a5c48");
    b.box(0,-.687,-3.32,21,.13,.08,"#2d332d");
    for(let x=-8;x<=8;x+=.7){
      b.box(x,-.36,-3.302,.655,.46,.03,panel);
      b.box(x,-.36,-3.278,.567,.353,.026,"#4c5548");
      for(const q of [-1,1])b.box(x+q*.283,-.36,-3.262,.016,.355,.012,"#68705d");
    }
    // Tall window moved off the clerk's silhouette. Individual glass squares are bevelled.
    const wx=1.8,wz=-3.25;
    b.box(wx,1.31,wz,1.51,2.02,.14,"#2b322c");
    b.box(wx,1.31,wz+.08,1.385,1.896,.05,"#817a5d");
    for(let j=0;j<6;j++)for(let i=0;i<4;i++){
      const x=wx+.31*(i-1.5), y=.48+.30*j;
      const palette=["#91a7a3","#a9b7ab","#c0c3ae","#d8ccae","#e6d1ab","#f0d9b8"];
      b.box(x,y,wz+.115,.297,.286,.027,palette[j]);
      const pane=wz+.130;
      // Small, matte forms behind the glazing give the port office a real
      // direction. Lead strips still break the view at their intersections.
      if(j<3){
        for(let q=0;q<5;q++){
          const u=((i*29+j*13+q*17)%59)/59;
          const xx=x-.116+.187*u, yy=y-.101+.043*q, len=.025+.034*u;
          b.tri([xx,yy,pane],[xx+len,yy+.003,pane],[xx+.012,yy+.006,pane],j===0?"#9caaa1":"#c6c4ad");
        }
      }
      if(j===1){
        const xx=x-.11+(i%2)*.026, yy=y+.064, h=.043+(i%3)*.011;
        b.box(xx+.069,yy+h/2,pane,.138,h,.004,"#7e8d83");
        b.tri([xx,yy+h,pane+.003],[xx+.062,yy+h+.029,pane+.003],[xx+.138,yy+h,pane+.003],"#849288");
      }
      if(i===2 && j<=3){
        const mast=x+.037-.018*j;
        b.beam([mast+.009,y-.14,pane+.008],[mast-.009,y+.14,pane+.008],.006,"#6a7e75",5);
        if(j===3){
          b.beam([mast-.104,y+.052,pane+.008],[mast+.108,y+.066,pane+.008],.004,"#788980",5);
          b.beam([mast-.086,y+.054,pane+.006],[mast+.006,y-.113,pane+.006],.0027,"#89988c",4);
        }
      }
      b.box(x-.136,y,wz+.136,.008,.268,.007,"#d8d1b5");
      b.box(x,y-.138,wz+.136,.29,.009,.007,"#8d9889");
    }
    b.box(wx,.271,wz+.16,1.66,.10,.37,"#615b45");
    b.box(wx,.329,wz+.16,1.55,.023,.32,"#9d9472");
    // Left: locked ledger cabinet, shelf uprights and document boxes.
    const cx=-2.83, cz=-3.10;
    b.box(cx,1.13,cz,1.50,2.22,.30,"#3d2f25");
    for(const sign of [-1,1])b.box(cx+sign*.73,1.12,cz+.25,.086,2.25,.58,"#6c4b33");
    b.box(cx,2.23,cz+.26,1.60,.125,.66,"#745239");
    b.box(cx,2.305,cz+.27,1.69,.055,.70,"#947154");
    for(const h of [.32,.90,1.49,2.07]){
      b.box(cx,h,cz+.235,1.49,.066,.59,"#6d5038");
      b.box(cx,h+.037,cz+.531,1.49,.016,.023,"#a58056");
    }
    for(let row=0;row<3;row++)for(let i=0;i<6;i++){
      const xx=cx-.563+i*.221,yy=.35+row*.585;
      const h=.27+(i*3+row)%6*.034, col=["#5e5b48","#725144","#474f44","#715f44","#785c48","#4e625b"][(i+row*3)%6];
      b.box(xx,yy+h/2,cz+.355,.159,h,.264,col,(i%3-1)*.07);
      for(const r of [.18,.77])b.box(xx,yy+h*r,cz+.491,.145,.011,.012,brassage);
      b.box(xx,yy+h*.55,cz+.492,.078,.080,.013,"#ad9873");
      for(const dy of [.029,.116,.202]){
        if(dy>h-.029)continue;
        b.box(xx,yy+dy,cz+.493,.147,.004,.008,"#a18554");
        b.box(xx,yy+dy-.006,cz+.493,.117,.002,.007,"#514a32");
      }
      for(let l=0;l<3;l++)b.box(xx-(l===2?.012:0),yy+h*.58-.015*l,cz+.503,.054-l*.009,.0018,.004,"#7d6c51");

    }
    // Warm practical lantern on a small wall bracket, no bright bar crossing the face.
    const lx=.32,lz=-3.10;
    b.beam([lx,1.97,lz-.215],[lx,1.97,lz+.17],.027,"#392e23",10);
    b.beam([lx,1.97,lz+.17],[lx,1.71,lz+.17],.018,"#392e23",10);
    b.cone(lx,1.555,lz+.17,.108,.085,.231,"#d9a96b",10);
    b.ball(lx,1.528,lz+.22,.053,.090,.043,"#ffd596",2);
    b.ball(lx,1.510,lz+.255,.021,.058,.017,"#f7e6b3",2);
    for(let i=0;i<6;i++){
      const a=i*TAU/6;
      b.beam([lx+.101*Math.cos(a),1.45,lz+.17+.101*Math.sin(a)],[lx+.085*Math.cos(a),1.68,lz+.17+.085*Math.sin(a)],.008,"#4c3c2c",6);
    }
    b.cone(lx,1.423,lz+.17,.123,.13,.035,"#4d3c2b",12);
    b.cone(lx,1.698,lz+.17,.13,.053,.076,"#65513a",12);
    }
    // Use V9's physical table bounds so mobile hit areas and actor reach still agree.
    const [left,right,rear,front]=spaces.customs.top;
    const dx=(left+right)/2,dz=(rear+front)/2,w=right-left,d=front-rear;
    b.box(dx,-.101,dz,w,.185,d,walnut);
    b.box(dx,-.026,dz,w+.061,.048,d+.055,"#7f5a3d");
    b.box(dx,.000,dz,w,.008,d,"#684832");
    b.box(dx,-.137,front,w-.04,.045,.028,"#9b714c");
    b.box(dx,-.179,front-.014,w-.074,.038,.049,dark);
    b.box(dx,-.23,front-.20,w-.34,.087,.087,"#503b2e");
    for(const x of [left+.2,right-.21])for(const z of [rear+.17,front-.17]){
      b.beam([x,-.23,z],[x*.984,floor+.026,z],.064,"#634737",9);
      b.box(x,-.264,z,.16,.14,.153,walnut);
      b.box(x*.984,floor+.061,z,.187,.12,.177,dark);
    }
    // Long-grain boards, runner scratches, and darkened joints. Everything is
    // flush or slightly inset, so the sheet never snags on decorative lines.
    for(const z of [-.48,-.126,.235,.59,.93]){
      b.box(dx,.0048,z,w-.05,.0014,.006,"#563c2c");
      b.box(dx,.005,z+.005,w-.07,.001,.0023,"#a07551");
    }
    for(let j=0;j<135;j++){
      const u=((j*57)%137)/137,v=((j*83)%139)/139,x=-1.79+3.34*u,z=-.77+1.92*v;
      const l=.06+.26*((j*23)%39)/39;
      const col=["#7f573d","#71503a","#8b6043","#634631","#a07550"][j%5];
      rect(b,[x,.0061,z],[x+l*.58,.0061,z+.0015],[x+l,.0061,z+.0024],[x+l*.49,.0061,z+.0037],col);
    }
    b.box(.68,.013,-.313,1.11,.020,.729,"#38564d");
    for(const x of [.119,1.181])b.box(x,.025,-.313,.012,.004,.684,"#988560");
    for(const z of [-.648,.022])b.box(.65,.025,z,1.07,.004,.012,"#988560");
    // Two battered folios have inset pages and brass corners rather than solid cubes.
    for(const [x,z,y,col,tilt] of [[-1.30,-.47,.018,"#5c6851",.10],[-1.34,-.47,.119,"#344b45",-.055]]){
      b.box(x,y+.012,z,.61,.025,.422,col,tilt);
      b.box(x,y+.05,z,.576,.058,.39,"#c4aa7c",tilt);
      for(let i=0;i<5;i++)b.box(x+.003,y+.03+.009*i,z+.193,.544,.002,.009,"#a98b61",tilt);
      b.box(x,y+.087,z,.62,.025,.426,col,tilt);
      for(const sx of [-1,1])for(const sz of [-1,1])b.box(x+sx*.264,y+.101,z+sz*.182,.054,.007,.045,brassage,tilt);
    }
    b.cone(1.35,.086,-.51,.109,.092,.12,"#203b38",12);
    b.cone(1.35,.161,-.51,.067,.067,.047,brassage,14);
    b.cone(1.35,.187,-.51,.057,.053,.014,"#332922",12);
    const feather=t=>[1.35+.15*t+.027*t*t,.19+.60*t,-.51-.13*t-.012*Math.sin(Math.PI*t)];
    const vane=(t,k)=>{const p=feather(t),u=Math.max(0,(t-.28)/.72);
      const w=.084*Math.sin(Math.PI*u)**.77*(k<0?.65:1);
      return [p[0]+w*k,p[1]-.052*Math.abs(k)*Math.sin(Math.PI*u),p[2]+.025*k+.051*k*k*Math.sin(Math.PI*u)];};
    line(b,Array.from({length:17},(_,i)=>feather(i/16)),.0038,"#b69a73",8);
    for(const sign of [-1,1]) for(let i=0;i<38;i++){
      const t=.31+i*.69/38,T=t+.69/38, c=i%7===0?"#a98b64":i%3?"#c7b492":"#b9a180";
      rect(b,vane(t,0),vane(t,sign*.48),vane(T,sign*.48),vane(T,0),c);
      rect(b,vane(t,sign*.48),vane(t+.002,sign),vane(T-.003,sign*(i%8===0?.86:1)),vane(T,sign*.48),c);
    }
    // Nested, lip-bevelled ink tray and eyelets; a seal belongs to the desk
    // and does not appear on an unapproved document.
    for(const [y,r,h,col] of [[.019,.116,.025,"#624630"],[.038,.106,.012,"#a5824e"],[.048,.093,.009,"#2a2321"]])
      b.cone(.91,y,-.478,r,r*.99,h,col,28);
  }
  // The coordinates are supports, measured against the counter top and the folio.
  // Model origin is the centre of the sheet; one near corner stays in the same pads.
  const petitionSurface={
    blotter:{object:[-.35,.018,.57],yaw:-.09,pitch:0},
    intake:{object:[-.43,.010,.20],yaw:-.045,pitch:0},
    read:{object:[-.66,.010,-.37],yaw:-.045,pitch:0},
    returned:{object:[-.37,.018,.31],yaw:-.179,pitch:0},
    held:{object:[-.27,.221,.735],yaw:-.17,pitch:.23},
    filed:{object:[-1.17,.029,.235],yaw:.035,pitch:0},
  };
  const visitorRest=[.015,.145,.98];
  const pointMix=(a,b,t)=>a.map((value,i)=>lerp(value,b[i],t));
  const pageMix=(a,b,t)=>({
    object:pointMix(a.object,b.object,t),yaw:lerp(a.yaw,b.yaw,t),pitch:lerp(a.pitch,b.pitch,t),
  });
  function pagePoint(p,u,h,v){
    const cy=Math.cos(p.yaw),sy=Math.sin(p.yaw),cp=Math.cos(p.pitch),sp=Math.sin(p.pitch);
    const depth=v*cp-h*sp, pos=p.object;
    return [pos[0]+u*cy+depth*sy,pos[1]+h*cp+v*sp,pos[2]-u*sy+depth*cy];
  }
  // On the actual curled sheet this pad straddles the top and bottom skins.
  const paperCorner=p=>pagePoint(p,.252,petitionCurl(.252,.219)-.0022,.219);
  function petitionPose(m){
    const {blotter,intake,read,returned,held,filed}=petitionSurface;
    const after=!!(m.clearanceReturned||m.customsReply||m.refusal);
    const holder=["petitionHand","returnedPaper"].includes(m.heldObject);
    const filing=m.beat==="hallDoor",duty=m.beat==="customsDuty";
    const surface=filing?filed:after?returned:duty?intake:blotter;
    const prior=m.workFrom?.type==="petition"?m.workFrom:null;
    const offset=m.carryOffset||[0,0,0],t=m.workPhase??1;
    const carried={object:held.object.map((v,i)=>v+offset[i]),
      yaw:held.yaw+offset[0]*.36,pitch:held.pitch+offset[1]*.31};
    let page=holder?carried:surface, closure=holder?1:0;
    let finger=holder?paperCorner(page):visitorRest;
    let clerkPhase=after?1:0;
    if(m.customsMotion!=null){
      const motion=m.customsMotion;
      const incoming=m.motionFromHand ? .30 : 0;
      clerkPhase=incoming?Math.max(0,(motion-incoming)/(1-incoming)):motion;
      const pull=ease((clerkPhase-.125)/.225),push=ease((clerkPhase-.47)/.265);
      page=pageMix(pageMix(intake,read,pull),returned,push);
      if(incoming && motion<incoming){
        const handoff=motion/incoming, from=prior||{...held,finger:paperCorner(held),closure:1};
        page=pageMix(from,intake,ease(handoff/.71));
        page.object[1]+=.035*Math.sin(Math.PI*ease(handoff/.71));
        closure=1-ease((handoff-.71)/.12);
        finger=pointMix(paperCorner(page),visitorRest,ease((handoff-.83)/.17));
      }else{
        closure=0;finger=visitorRest;
      }
    }else if(m.workKind==="paperLift"){
      const from=prior||{...surface,finger:visitorRest,closure:0};
      const reach=ease(t/.24), grasp=ease((t-.24)/.16), lift=ease((t-.40)/.60);
      page=pageMix(from,carried,lift);
      closure=lerp(from.closure,1,grasp);
      finger=lift>0?paperCorner(page):pointMix(from.finger,paperCorner(from),reach);
    }else if(m.workKind==="paperRest" || m.workKind==="paperFile"){
      const from=prior||{...held,closure:1},dest=surface;
      if(filing){
        const travel=ease(t/.48),tuck=ease((t-.48)/.31);
        const above={object:[dest.object[0],.103,dest.object[2]+.15],yaw:dest.yaw,pitch:.19};
        page=pageMix(pageMix(from,above,travel),dest,tuck);
        page.object[1]+=.070*Math.sin(Math.PI*travel)*(1-tuck);
      }else{
        const lower=ease(t/.74);
        page=pageMix(from,dest,lower);
        page.object[1]+=.025*Math.sin(Math.PI*lower);
      }
      const onSurface=filing ? .79 : .74;
      closure=lerp(from.closure,0,ease((t-onSurface)/.10));
      const restingHand=filing?[-.65,.17,.98]:visitorRest;
      finger=pointMix(paperCorner(page),restingHand,ease((t-onSurface-.10)/(1-onSurface-.10)));
    }else if(filing){
      finger=[-.65,.17,.98];
    }
    return {type:"petition",...page,closure,finger,clerkPhase,after};
  }
  function travelFolio(){
    return meshFor("visitor's travel folio",folder=>{
      folder.box(0,.010,0,.796,.017,.60,"#4c4036");
      folder.box(0,.020,0,.786,.006,.587,"#8c7054");
      // Inner leather pocket at the far edge. Its lip stands above the sheet.
      folder.box(0,.041,-.208,.784,.013,.17,"#71533e");
      folder.box(0,.049,-.128,.779,.010,.014,"#9c7754");
      for(const side of [-1,1]){
        folder.box(side*.384,.032,-.181,.014,.024,.218,"#644a37");
        for(let j=0;j<9;j++)folder.box(side*.375,.050,-.285+j*.019,.004,.002,.009,"#c7ad85");
      }
      for(let j=0;j<35;j++)folder.box(-.373+j*.022,.052,-.141,.010,.002,.003,"#bda17d");
      print(folder,lang("RETURN PAPERS","退回文件"),0,.052,-.225,.339,.062,"#debf8d");
    });
  }
  function customs(s, m, t) {
    rooms.set(s,"customs");
    place(s,meshFor("customs",customsRoom),0,0,0);
    const pose=petitionPose(m),p=pose.clerkPhase,back=pose.after;
    const at=(u,h,v)=>pagePoint(pose,u,h,v);
    s.cone(.91,.091,-.478,.068,.061,.07,brass,24);
    s.cone(.91,.145,-.478,.043,.061,.083,"#624031",24);
    s.ball(.91,.200,-.478,.073,.037,.069,"#775238",2);
    const pad=petitionSurface.blotter.object;
    s.box(pad[0],.009,pad[2],.762,.007,.544,"#857464",-.09);
    s.box(pad[0],.014,pad[2],.745,.003,.526,"#c3b79b",-.09);
    const folio=petitionSurface.filed;
    place(s,travelFolio(),folio.object[0],0,folio.object[2],folio.yaw);
    customsLeaf(s,pose,back&&p>=.56);
    const gaze=pose.object, point=pose.finger;
    const bearer=station(s,Math.max(-1.43,Math.min(-.22,point[0]-.43)),1.25,"#62796d","#b8876c",-1,"player",{
      fixed:true,scale:1.30,lean:.34,yaw:2.82,gaze,
      reach:[{side:"right",point,grip:"pinch",closure:pose.closure}],
    });
    perform(s,bearer);
    place(s,meshFor("empty clearance pocket",b=>{
      b.box(.73,.012,.48,.63,.016,.452,"#6b4835");
      b.box(.73,.023,.48,.589,.006,.404,"#a18f72");
      b.box(.73,.028,.48,.527,.005,.331,"#bcac8c");
      for(const xx of [.44,1.02])b.box(xx,.032,.48,.025,.015,.408,"#806247");
      for(const zz of [.285,.677])b.box(.73,.032,zz,.581,.015,.025,"#8e6d4c");
      print(b,lang("CLEARANCE","通关许可"),.73,.032,.441,.442,.063,"#5c4938");
      print(b,lang("NOT ISSUED","未签发"),.73,.033,.536,.267,.041,"#754334");
    }),0,0,0);
    place(s,meshFor("customs duty tab",b=>{
      b.box(.605,.028,-.203,.397,.006,.156,"#c6b08b",-.055);
      print(b,lang("TEA DUTY","茶税"),.605,.032,-.208,.315,.049,"#53463a");
    }),0,0,0);
    const contact=at(-.11,petitionCurl(-.11,-.208)+.001,-.208);
    const rest=[-.69,.029,-.57];
    const release=ease((p-.735)/.19),reach=ease(p/.12);
    const touch=back?reach*(1-release):0;
    const finger=pointMix(rest,contact,touch);
    finger[1]+=(back?.038:0)*Math.sin(Math.PI*release);
    const look=back?at(0,.045,0):[-.41,.20,.22];
    const clerkGaze=pointMix(look,[.19,.64,1.25],back?ease((p-.74)/.26):.08);
    const official=station(s,-.75,-.830,"#304a54","#c99573",-1,"clerk",{
      scale:1.31,fixed:true,yaw:-.08+.20*touch,lean:.10+.24*touch,gaze:clerkGaze,
      reach:[{side:"left",point:finger,grip:"rest",closure:.27*touch}],
    });
    perform(s,official);
    const pocket=[.73,.046,.48];
    const spots={__carry:pose};
    if(m.beat==="customsDesk"){
      Object.assign(spots,{
        pickup:at(0,.029,0),offer:actorTarget(official),
        filingEdge:pagePoint(petitionSurface.intake,-.11,.033,-.15),
        duty:[.605,.035,-.203],restPaper:pagePoint(petitionSurface.blotter,0,.023,0),clearancePocket:pocket,
      });
    }else if(m.beat==="customsReturn"){
      Object.assign(spots,{
        pickup:at(0,.029,0),takeBack:pagePoint(petitionSurface.filed,0,.032,.05),
        restPaper:pagePoint(petitionSurface.returned,0,.022,0),clearancePocket:pocket,
      });
    }else if(m.beat==="customsDuty"){
      spots.request=pagePoint(petitionSurface.intake,0,.022,0);
    }
    hotSpots.set(s,spots);
    if(m.inspectContact)return {page:[...pose.object,pose.yaw],contact,finger,actor:official,bearer,pose};
  }
  function hall(s, m, t) {
    const returned = Boolean(m.governorReport || m.refusal);
    place(
      s,
      meshFor("meeting room", (b) => {
        b.box(0, -0.46, 0, 14, 0.16, 13, "#866f51");
        backwall(b, "#b6aa8a", "#82694d", "#e1d9bb");
        for (let j = 0; j < 3; j++) {
          const z = -1.88 + j * 1.36;
          for (const x of [-1.84, 1.77]) {
            b.box(x, 0.01, z, 2.15, 0.11, 0.48, "#9c7952");
            b.box(x, 0.28, z - 0.22, 2.15, 0.46, 0.083, "#705442");
            for (const end of [-0.78, 0.78]) b.box(x + end, -0.22, z, 0.095, 0.39, 0.36, "#6e513b");
          }
        }
      }),
      0,
      0,
      0,
    );
    const speakers = [
      [-1.20, 0.82, "worker", "#656a60", -1], [1.56, -1.87, "mp", "#5e5350", 1],
      [1.15, 0.82, "resident", "#897564", 1]
    ];
    if(m.petitionFiled || m.clearanceReturned){
      // The visitor carries the owner’s returned application to the bench.
      // The later governor’s report has its own sheet at the centre table.
      const carried=meshFor("folio with the returned application",b=>{
        place(b,travelFolio(),0,0,0);
        customsLeaf(b,{object:[0,.029,0],yaw:0,pitch:0},true);
      });
      place(s,carried,-2.07,.066,.85,.03,.76);
    }
    const selected = returned || !m.heardRights ? "worker" : "resident";
    for (const [x, z, id, coat, side] of speakers) {
      const a = person(s, x, z, coat, "#bd9174", side, id, selected === id, t,
        { seated: true, fixed: true, useExistingSeat: true, yaw: -side * 0.63 });
      if (id !== selected) continue;
      const point = returned ? [-0.70, 0.27, 0.62] : [x - side * 0.33, 0.49, 1.16];
      hand(s, point, side, a.coat, a.skin, returned ? "pinch" : "relaxed", a);
    }
    if (returned) {
      s.box(-0.03, 0.168, 0.44, 1.65, 0.10, 0.75, "#806247");
      for (const x of [-0.62, 0.55]) s.box(x, -0.12, 0.44, 0.079, 0.5, 0.3, "#756048");
      paper(s, -0.04, 0.44, 1.49, 0.75, lang("No pass issued", "总督未准放行"), { fold: true, y: 0.23, band: red });
    }
  }
  function aftermath(s, m) {
    tabletop(s, "#71604f");
    const years = ["1773", "1774", "1775"];
    const captions = [
      lang("Return refused", "退运受阻"),
      lang("Port closure", "封港措施"),
      lang("Armed conflict", "武装冲突"),
    ];
    for (let i = 0; i < 3; i++) {
      const x = (i - 1) * 1.22,
        z = i === 2 ? -0.44 : i === 1 && !m.portYear ? -0.3 : 0.21;
      const held = i === 1 && m.heldObject === "datesHand",
        y = held ? 0.23 : 0.015;
      paper(s, x, z, 1.08, 0.95, years[i], { y, band: [red, green, "#53667b"][i], fold: i === 0 });
      print(s, captions[i], x, y + 0.03, z + 0.18, 0.79, 0.16, "#495549");
      if (held) playerHand(s, x + 0.4, y + 0.032, z + 0.22);
    }
    hand(s, [-1.48, 0.067, 0.43], -1, "#70654c");
  }
  function ceramicBowl(s, x, z, full) {
    if (typeof AtelierObjects !== "undefined") {
      AtelierObjects.teacup(s,{x,y:0.021,z,radius:0.4,height:0.32,kind:"stoneware",handle:false,liquid:full?0.82:0});
      return;
    }
    dish(s, x, 0.02, z, 1, [
      [0, 0.008],
      [0.15, 0.008, "#567972"],
      [0.16, 0.07, "#6e8a79"],
      [0.3, 0.15, "#abc3a9"],
      [0.4, 0.31, "#a9c4b3"],
      [0.39, 0.34, "#dce2c6"],
      [0.36, 0.33, "#d5ddc2"],
      [0.27, 0.14, "#9bb39f"],
      [0, 0.08, "#bdc9ab"],
    ]);
    if (full) s.cone(x, 0.271, z, 0.337, 0.341, 0.013, "#b9a55e", 16);
  }
  function chair(s, x, z, color, turn = 0, bag = false) {
    const frame = meshFor("seat" + color, (b) => {
      for (const xx of [-0.3, 0.3]) for (const zz of [-0.29, 0.29]) b.box(xx, -0.31, zz, 0.078, 0.63, 0.082, "#745c48");
      b.box(0, 0.044, 0, 0.78, 0.11, 0.77, "#86684f");
      b.box(0, 0.12, 0.015, 0.71, 0.085, 0.69, color);
      for (const xx of [-0.3, 0.3]) b.box(xx, 0.43, -0.31, 0.077, 0.8, 0.072, "#745c48");
      b.box(0, 0.77, -0.31, 0.69, 0.22, 0.081, color);
    });
    const chairScale = 0.70;
    const y = spaces[rooms.get(s)].floor + 0.625 * chairScale;
    place(s, frame, x, y, z, turn, chairScale);
    if (bag) {
      const satchel = meshFor("travelling bag", (b) => {
        b.box(0, 0.31, 0.008, 0.6, 0.36, 0.39, "#756446");
        b.box(0, 0.45, 0.077, 0.63, 0.1, 0.31, "#a7865a");
        for (const xx of [-0.21, 0.2]) b.box(xx, 0.33, 0.215, 0.046, 0.24, 0.023, "#5f513e");
        loop(b, (a) => [0.101 * Math.cos(a), 0.53 + 0.065 * Math.sin(a), 0.007], 12, 0.018, "#68533d");
      });
      place(s, satchel, x, y, z, turn, chairScale);
    }
  }
  function leaf(s, x, y, z, l, w, a, color) {
    const end = [x + Math.cos(a) * l, y + 0.19 * l, z + Math.sin(a) * l];
    const mid = [x + Math.cos(a) * l * 0.53, y + 0.19 * l, z + Math.sin(a) * l * 0.53];
    const edges = [-1, 1].map((sign) => [
      mid[0] - Math.sin(a) * w * sign,
      mid[1] - 0.11 * l,
      mid[2] + Math.cos(a) * w * sign,
    ]);
    s.tri([x, y, z], edges[0], mid, color);
    s.tri(mid, edges[0], end, color);
    s.tri([x, y, z], mid, edges[1], "#779064");
    s.tri(mid, end, edges[1], "#779064");
    line(s, [[x, y + 0.006, z], mid, end], 0.008, "#99a96f", 4);
  }
  function canton(s, m, t) {
    place(
      s,
      meshFor("canton shop", (b) => {
        tabletop(b, "#887052", "canton");
        backwall(b, "#a6a081", "#604e3e", "#c3ba91");
        b.box(-0.99, 0.035, -0.63, 0.94, 0.055, 0.4, "#a68657");
        for (const x of [-1.34, -1.16, -0.98, -0.8, -0.62]) {
          b.beam([x, 0.083, -0.79], [x, 0.083, -0.47], 0.01, "#694c37", 4);
          for (let i = 0; i < 3; i++) b.ball(x, 0.084, -0.71 + i * 0.08, 0.046, 0.028, 0.037, "#534535", 0);
        }
        for (let i = 0; i < 4; i++) b.cone(0.75 + i * 0.1, 0.055, -0.7, 0.093, 0.093, 0.056, "#b9b9a4", 11);
        b.box(1.47, 0.106, -0.8, 0.27, 0.18, 0.2, "#43524a");
        b.beam([1.45, 0.18, -0.81], [1.58, 0.74, -0.94], 0.019, "#85654a", 6);
      }),
      0,
      0,
      0,
    );
    const docs = [
      ["tea", lang("Tea · China", "中国茶款"), "#947849"],
      ["auction", lang("Auction · India", "印度拍单"), "#677b66"],
      ["cargo", lang("Private cargo", "私商货单"), red],
    ];
    const finger = docs.findIndex(([id]) => id === m.ledgerTop);
    docs.forEach(([id, title, band], i) => {
      const x = (i - 1) * 1.23,
        z = m[id + "Receipt"] ? 0.26 : 0.02;
      paper(s, x, z, 1.1, 0.85, title, { band, seal: id === "auction", fold: id === "auction" && !m.auctionReceipt });
      if (id === "tea" && m.teaReceipt) {
        s.cone(x + 0.31, 0.085, z + 0.26, 0.125, 0.084, 0.1, "#c0c4b1", 9);
        s.cone(x + 0.31, 0.14, z + 0.26, 0.084, 0.14, 0.056, "#d5d8c8", 9);
      }
    });
    if (m.ledgerLayout === "separate") {
      paper(s, -0.93, 0.94, 1.43, 0.42, lang("1839–1842 · War", "1839–1842 · 战争"), { stock: "#ded5b7", band: red });
      paper(s, 0.91, 0.99, 1.44, 0.43, lang("1842 · Treaty", "1842 · 条约"), { stock: "#d5ded0", band: green });
    } else if (m.ledgerBalanced) {
      if (m.scribeVoice === "allowed")
        paper(s, 0.23, 0.94, 1.22, 0.49, lang("Anonymous account", "匿名转述"), { stock: "#d5ded0" });
      else envelope(s, 1.15, -0.41, false);
      const x = m.scribeVoice === "allowed" ? 0.68 : 1.48;
      hand(s, [x, 0.075, m.scribeVoice === "allowed" ? 1.04 : -0.24], 1, "#57756a", "#bd926d");
    } else {
      const x = finger < 0 ? -1.55 : (finger - 1) * 1.23 + (finger === 2 ? 0.47 : -0.45);
      hand(s, [x, 0.058, finger === 1 ? -0.32 : 0.29], x > 0.2 ? 1 : -1, "#4f6771", "#c59572");
    }
  }
  function assam(s, m, t) {
    place(
      s,
      meshFor("nursery bench", (b) => {
        tabletop(b, "#a38859", "assam");
        backwall(b, "#809472", "#7e6c46", "#b1bd88");
        b.box(-1.14, 0.23, -0.22, 0.95, 0.43, 0.75, "#966d46");
        for (const xx of [-1.53, -0.76]) b.box(xx, 0.27, 0.17, 0.066, 0.49, 0.045, "#715a43");
        b.box(-1.14, 0.471, -0.22, 0.85, 0.075, 0.66, "#5b4e37");
        for (let i = 0; i < 3; i++) {
          const x = -1.39 + i * 0.235,
            y = 0.51,
            z = -0.22 + i * 0.039;
          b.beam([x, y, z], [x + 0.047, y + 0.528, z - 0.019], 0.024, "#677244", 5);
          for (let j = 0; j < 5; j++)
            leaf(b, x + 0.015, y + j * 0.095, z, 0.26 - j * 0.02, 0.068, Math.PI * j * 0.76 + 2 * i, "#4b734a");
        }
        b.box(0.97, 0.077, -0.55, 0.88, 0.14, 0.69, "#725842");
        b.box(0.97, 0.148, -0.55, 0.84, 0.031, 0.64, "#decda1");
        b.box(0.97, 0.18, -0.55, 0.88, 0.034, 0.69, "#5d6761");
        print(b, "1852", 0.97, 0.201, -0.55, 0.63, 0.22, "#e7d6aa");
      }),
      0,
      0,
      0,
    );
    const reversed = m.dateOrder === "1848-1838",
      z = m.dateOrder ? 0.45 : 0.59;
    paper(s, reversed ? 0.72 : -0.59, z, 1.11, 0.64, "1838", { band: green, seal: true });
    paper(s, reversed ? -0.59 : 0.72, m.dateOrder ? z : 0.08, 1.1, 0.64, "1848", { band: red });
    const weave = meshFor("maker scoop", (b) => {
      dish(
        b,
        0,
        0.045,
        0,
        1,
        [
          [0, 0],
          [0.09, 0.018, "#9f8359"],
          [0.215, 0.086, "#bc9f71"],
          [0.2, 0.116, "#ddc48a"],
          [0, 0.036, "#b49c6c"],
        ],
        10,
      );
      for (let i = -2; i < 3; i++) b.beam([i * 0.06, 0.101, -0.13], [i * 0.062, 0.103, 0.12], 0.009, "#dbbd82", 4);
      b.beam([0, 0.08, -0.17], [0.06, 0.12, -0.59], 0.038, "#98774d", 7);
    });
    const craft = m.sampleFace === "craft",
      plant = m.sampleFace === "plant";
    place(s, weave, craft ? 1.13 : -0.11, 0.007, craft ? .24 : -0.29, 0.55);
    if (plant || m.plantCredit) leaf(s, -1.52, 0.1, 0.45, 0.42, 0.11, 0.3, "#5a7d50");
    if (m.bookCredit || m.plantCredit || m.craftCredit) {
      const heading = craft
        ? m.craftCredit === "unrecorded"
          ? lang("Maker · unrecorded", "制作者 · 未记名")
          : lang("Tea makers · craft", "制茶人 · 工艺")
        : plant
          ? lang("Assam · local plant", "阿萨姆 · 当地茶树")
          : lang("Fortune · author", "福琼 · 作者");
      paper(s, 0.55, 1.05, 1.72, 0.37, heading, { stock: "#d9e0c7" });
    }
    hand(
      s,
      [craft ? 1.30 : plant ? -1.32 : 0.79, craft ? .139 : plant ? .14 : .201, craft ? 0.30 : plant ? 0.51 : -0.56],
      craft || !plant ? 1 : -1,
      "#5e714f",
      "#97694e",
      "relaxed",
    );
  }
  function stool(s, x, z, turn) {
    const low = meshFor("tea stool", (b) => {
      b.box(0, 0.139, 0, 0.57, 0.079, 0.42, "#b39264");
      for (const dx of [-0.21, 0.21])
        for (const dz of [-0.13, 0.13]) b.beam([dx, 0.107, dz], [dx * 1.15, -0.27, dz * 1.2], 0.038, "#846848", 5);
    });
    place(s, low, x, 0, z, turn);
  }
  function teaKettle(s, x, z, yaw) {
    if (typeof AtelierObjects !== "undefined") {
      return AtelierObjects.teapot(s, {kind:rooms.get(s) === "kyoto" ? "sencha" : "kettle",
        x, y:.003, z, yaw, radius:.26, height:.51}).grip;
    }
    const kettle = meshFor("travelling kettle", (b) => {
      dish(b, 0, 0, 0, 1, [
        [0, 0.022],
        [0.16, 0.022, "#6c6853"],
        [0.25, 0.094, "#756e57"],
        [0.26, 0.24, "#786f57"],
        [0.205, 0.31, "#918568"],
        [0.112, 0.34, "#7c7159"],
        [0.15, 0.36, "#a09471"],
        [0, 0.383, "#988966"],
      ]);
      b.cone(0, 0.396, 0, 0.035, 0.027, 0.038, "#625e4b", 9);
      line(
        b,
        [
          [0.18, 0.146, 0],
          [0.31, 0.195, 0],
          [0.38, 0.287, 0],
          [0.415, 0.29, 0],
        ],
        0.047,
        "#8f8265",
        8,
      );
      const points = [];
      for (let j = 0; j < 13; j++)
        points.push([-0.18 * Math.cos((j * Math.PI) / 12), 0.29 + 0.285 * Math.sin((j * Math.PI) / 12), -0.012]);
      line(b, points, 0.018, "#585849", 6);
    });
    place(s, kettle, x, 0, z, yaw);
    return [x,.572,z];
  }
  function joinedBench(b, w, d, h) {
    // Local origin is on the ground. Through-tenons remain visible at the ends of the aprons.
    const top = h-.035;
    for (let j=0;j<3;j++) b.box(0,top+.018,(j-1)*d/3,w,.036,d/3-.006,j===1?"#ba8650":"#ac7947");
    for(const side of [-1,1]){
      const x=side*(w*.5-.053);
      b.box(x,top-.033,0,.048,.075,d-.018,"#805737");
      b.box(0,top-.046,side*(d*.5-.048),w+.012,.049,.034,"#936440");
      for(const end of [-1,1]){
        const z=end*(d*.5-.049);
        b.beam([x+side*.021,0,z+end*.02],[x,top,z],.034,"#765338",4);
      }
      b.box(x,h*.38,0,.033,.030,d-.036,"#96683f");
    }
    b.box(0,h*.38,0,w-.06,.028,.034,"#987047");
  }

  function carryingYoke() {
    return meshFor("bound bamboo and two wicker panniers",b=>{
      const poleY=x=>-.072*x*x;
      for(let i=-7;i<7;i++){
        const a=i*.1,c=a+.1;
        b.beam([a,poleY(a),0],[c,poleY(c),0],.020,"#aa8551",10);
        if(i%2===0)b.beam([a-.009,poleY(a),0],[a+.008,poleY(a),0],.023,"#6e6244",10);
      }
      for(const x of [-.58,.58]){
        const rim=-.36,rad=.168,base=-.58;
        dish(b,x,base,0,rad,[[0,0],[.79,0,"#725336"],[1,1.31,"#ad8657"],[.89,1.31,"#c7a476"],[.72,.22,"#7b5c40"],[0,.22,"#725940"]],24);
        for(let i=0;i<20;i++){
          const a=i*TAU/20,point=(r,y)=>[x+Math.cos(a)*r,y,Math.sin(a)*r];
          b.beam(point(rad*.8,base+.005),point(rad,rim),.006,"#7c5b38",5);
        }
        for(let i=0;i<7;i++) loop(b,a=>[x+Math.cos(a)*rad*(.82+i*.03),base+.025+i*.032,Math.sin(a)*rad*(.82+i*.03)],24,.0055,i%2?"#bc9566":"#a17b4d");
        for(const sign of [-1,1])line(b,[[x-.115,rim,sign*.11],[x-.05,-.18,sign*.055],[x,poleY(x)+.017,0],[x+.06,-.18,sign*.05],[x+.115,rim,sign*.11]],.009,"#66563b");
        for(let j=-1;j<=1;j++)b.beam([x+j*.012,poleY(x),-.025],[x+j*.012,poleY(x),.024],.008,"#c1a378",7);
      }
    });
  }


  const smoothPortion=(t,from,to)=>{
    const u=Math.max(0,Math.min(1,(t-from)/(to-from)));
    return u*u*(3-2*u);
  };
  const carrierRoad=KyotoSteps.path(
    [[2.36,.395],[1.95,.92],[1.42,1.32],[.66,1.43],[.02,1.26],[-.47,.78],[-.47,.35],[-.44,.015]],
    (p,tangent)=>KyotoSteps.turn(KyotoSteps.turn(tangent,-1.68,smoothPortion(p,.45,.60)),-.36,smoothPortion(p,.57,.94))
  );
  const guestSize={wayfarer:.96,poet:.945};
  const guestSeat=[.14,.06];
  const seatSetback=.40;
  const readyAtSeat=yaw=>[guestSeat[0]+seatSetback*Math.sin(yaw),guestSeat[1]+seatSetback*Math.cos(yaw)];
  function seatPath(id,yaw){
    const target=readyAtSeat(yaw),carrier=id==='wayfarer';
    // The carrier comes through the aisle between the load and the seat. The
    // poet walks around the front of the bowl stand, leaving the desk clear.
    const points=carrier?[[-.44,.015],[-.35,.16],[-.33,.37],[-.24,.56],[-.04,.59],target]:
      [[1.32,.59],[1.12,.85],[.84,1.03],[.55,.99],[.29,.84],target];
    const start=carrier?-.36:-1.01;
    return KyotoSteps.path(points,p=>{
      const sideTurn=carrier?.56:-1.30;
      return KyotoSteps.turn(KyotoSteps.turn(start,sideTurn,smoothPortion(p,0,.40)),yaw,smoothPortion(p,.54,1));
    });
  }
  const exchangePaths={
    first:{wayfarer:seatPath('wayfarer',-.29),poet:seatPath('poet',-.29)},
    second:{wayfarer:seatPath('wayfarer',.08),poet:seatPath('poet',.08)},
    leave:{
      wayfarer:KyotoSteps.path([readyAtSeat(-.29),[-.08,.64],[-.25,.59],[-.32,.36],[-.325,.13],[-.31,-.17]],
        p=>KyotoSteps.turn(-.29,-.75,Math.sin(Math.PI*p)**2)-.07*p),
      poet:KyotoSteps.path([readyAtSeat(-.29),[.11,.82],[-.09,1.12],[-.33,1.12],[-.59,.90],[-.68,.70]],
        p=>KyotoSteps.turn(-.29,-2.93,smoothPortion(p,.16,.98)))
    }
  };
  function lowerToStool(standing,weight,yaw,scale,setback=seatSetback) {
    // Keep both soles where the last step landed. Shift the hips back over
    // the seat as they lower, then reverse the transfer before walking away.
    const pull=setback*weight;
    return {...standing,x:standing.x-pull*Math.sin(yaw),z:standing.z-pull*Math.cos(yaw),
      seated:weight===1,seatBlend:weight,
      walkFeet:Object.fromEntries(Object.entries(standing.walkFeet).map(([side,f])=>[side,[f[0],f[1],f[2]+pull/scale]]))};
  }

  function kyoto(s, m, t) {
    const sheltered = ["eaves", "shelter"].includes(m.stall);
    const choosing=m.beat==="kyotoArrival"||m.beat==="kyotoGuests";
    const invite = choosing?null:m.invited || m.firstGuest;
    place(
      s,
      meshFor("kyoto" + sheltered, (b) => {
        b.box(0,-.403,0,28,.25,23,sheltered?"#8d8874":"#9c9782");
        b.box(0,-.276,-.23,11,.017,4.28,"#a6a089",.03);
        const ground=-.276, moss="#77836c";
        // The compact fallback retains the road edge without the full roadside set.
        if(typeof StudioKyotoSet==="undefined")for(let i=0;i<17;i++){
          const x=-5.65+i*.70,z=-1.69+Math.sin(i*.41)*.17;
          b.ball(x,ground-.005,z,.42+(i%2)*.06,.132+(i%3)*.021,.27,["#8c8977","#95907c","#807f70","#a29a84"][i%4],1);
          if(i%2===0)b.ball(x+.15,ground+.061,z+.09,.24,.041,.18,moss,0);
          if(i%3===0)b.ball(x+.14,ground+.085,z-.75,.66,.18,.34,"#7f8871",1);
        }
        const bamboo=(x,z,h,split)=>{
          const colors=["#74836b","#819075","#92a079","#6d806c"];
          for(let j=0;j<4;j++){
            let last=[x+j*.107,ground,z-.081*j];
            for(let k=1;k<=7;k++){
              const q=k/7,next=[x+j*.104+q*q*(split+j*.031),ground+q*h*(.85+j*.063),z-.082*j-q*.102];
              b.beam(last,next,.023*(1.-.3*q),colors[(j+k)%4],6);
              if(k<7) b.ball(...next,.026,.019,.020,"#677762",0);
              for(const side of [-1,1]){
                const tip=[next[0]+side*(.14+.18*q),next[1]-.047-k*.006,next[2]+.068*(side+j%2)];
                if(k>2)leaf(b,...tip,.19+.025*(j%2),.045,j+side,"#657f64");
              }
              last=next;
            }
          }
        };
        for(const [xx,zz,hh,lean] of [[-4.15,-2.62,2.15,.16],[-2.55,-3.04,1.85,-.23],[2.35,-2.51,2.42,.40],[3.11,-3.08,2.17,-.14],[4.4,-2.39,2.5,.25]])bamboo(xx,zz,hh,lean);
        for(let i=0;i<31;i++){
          const x=((i*1.713)%8)-4,z=((i*.799)%4)-1.4;
          b.ball(x,ground+.010,z,.053+(i%6)*.008,.023,.033+i%4*.013,["#b6ae97","#898c76","#a29c81"][i%3],0);
        }
        for (let i = 0; i < 12; i++) {
          const x = ((i * 1.744) % 6) - 3,
            z = ((i * 0.71) % 3) - 1.45;
          b.shadow(x, -0.267, z, 0.17 + 0.029 * (i % 4), 0.046, "#829186");
        }
        if(sheltered){
          for(const [xx,zz] of [[-2.17,-1.64],[2.09,-1.64],[-2.17,-.44],[2.09,-.44]]){
            b.box(xx,.786,zz,.14,2.12,.14,"#77654e");
            b.box(xx,-.208,zz,.21,.11,.217,"#89816c");
            b.beam([xx,.998,zz],[xx+.19,1.47,zz],.038,"#645541",7);
          }
          b.box(-.04,1.79,-1.66,4.62,.105,.148,"#867357");
          b.box(-.04,1.67,-.44,4.62,.127,.176,"#90795a");
          for(let j=0;j<24;j++){
            const x=-2.38+j*.201,a=[x,1.897,-1.792],c=[x,1.688,-.27];
            b.beam(a,c,.026,j%2?"#7b6e55":"#9c8863",7);
            if(j%4===0)b.beam([x,1.71,-.22],[x+.018,1.58,-.20],.010,"#59625b",5);
          }
          rect(b,[-2.47,1.885,-1.85],[2.39,1.885,-1.85],[2.39,1.735,-.23],[-2.47,1.735,-.23],"#827058");
        }
      }),
      0,
      0,
      0,
    );
    const firstPoet=invite==="poet", second=Boolean(invite&&m.nextInvited&&m.beat!=="kyotoFirst"), progress=m.workPhase??1;
    const ramp=(v,a,b)=>{const u=Math.max(0,Math.min(1,(v-a)/(b-a)));return u*u*(3-2*u);};
    const mix=(a,b,v)=>a+(b-a)*v;
    const between=(a,b,v)=>a.map((n,i)=>mix(n,b[i],v));
    const first=invite?(second?1:progress):0, swap=second?progress:0;
    const firstID=firstPoet?"poet":"wayfarer", nextID=firstPoet?"wayfarer":"poet";
    const previousRoadBeat=["kyotoArrival","kyotoPrepare","kyotoSteep","kyotoReady","kyotoPoured"].includes(m.beat);
    const arrival=m.senchaPrepBackdrop?(m.senchaApproach??0):previousRoadBeat?0:1;
    const roadPose=KyotoSteps.walk(carrierRoad,arrival,9,guestSize.wayfarer);
    const seat=guestSeat;
    const low=Boolean(invite)&&m.support==="stool", cant=low?ramp(first,.30,.50):0;
    const shoulder=Field3DCast.landmarks({id:"wayfarer",room:"kyoto",scale:guestSize.wayfarer,y:-.275,...roadPose,lean:.035}).shoulder.left;
    const present=ramp(arrival,.66,.985);
    // On the road the bamboo bears on the shoulder and follows its rise.
    // The last two steps turn the bearer and bring the pole into the host's hand.
    const yokeYaw=KyotoSteps.turn(roadPose.yaw+Math.PI/2,0,present);
    const yoke=[mix(shoulder[0],roadPose.x-.90,present),mix(shoulder[1]+.024,.91,present)-.175*cant,
      mix(shoulder[2],roadPose.z+.32,present)-.029*(low?cant:first)];
    const bambooAt=(u)=>[yoke[0]+u*Math.cos(yokeYaw),yoke[1]-.072*u*u,yoke[2]-u*Math.sin(yokeYaw)];
    const shifted=low?ramp(first,.14,.35):0;
    const spare=[mix(-1.80,yoke[0],shifted),-.275,mix(.62,roadPose.z+.32-.029,shifted)];
    place(s,meshFor("load bench under both panniers",b=>joinedBench(b,1.53,.41,.43)),...spare);
    // The seller can draw the empty support beneath the two baskets without
    // putting a hand between either pannier and its bearing surface.
    const bail=[.04,.640,-.30];
    place(s,meshFor("load bench pull bail",b=>{
      for(const side of [-1,1]){
        const x=bail[0]+side*.069;
        b.beam([x,.403,-.153],[x,bail[1],bail[2]],.014,"#846342",8);
      }
      b.beam([bail[0]-.079,bail[1],bail[2]],[bail[0]+.079,bail[1],bail[2]],.015,"#94724e",12);
    }),...spare);
    place(s,carryingYoke(),...yoke,yokeYaw);
    const poleTip=bambooAt(-.03);
    const stoolTurn=ramp(swap,.385,.465), stoolYaw=mix(-.29,.08,stoolTurn);
    place(s,meshFor("mortised guest stool",b=>joinedBench(b,.44,.38,.442)),seat[0],-.275,seat[1],stoolYaw);
    // A short outer rail gives fingers a real underside when turning the stool.
    const gripZ=.17, gripX=-.348, gripY=.466;
    place(s,meshFor("guest stool lifting rail",b=>{
      for(const z of [gripZ-.060,gripZ+.060])b.beam([-.181,.395,z],[gripX,gripY,z],.013,"#705334",8);
      b.beam([gripX,gripY,gripZ-.070],[gripX,gripY,gripZ+.070],.015,"#896947",12);
    }),seat[0],-.275,seat[1],stoolYaw);
    // The work ledge ends behind the carrier's heels, outside the path to the stool.
    if(typeof StudioKyotoSet==="undefined")place(s,meshFor("shallow tea work ledge",b=>joinedBench(b,.90,.49,.46)),-.57,-.275,-.505);
    if(!m.senchaPrepBackdrop) {
      V2Tea.restingKyotoPot(s,[-.33,.186,-.62]);
      V2Tea.restingKyotoTools(s);
    }
    // This small serving stand is in front of the writing desk. The bowl
    // travels across the guest's lap from the side, clear of belly and sleeves.
    place(s,meshFor("low tea service stand with open hand clearance",b=>{
      joinedBench(b,.34,.245,.526);
      for(const [dx,dz] of [[-.023,-.045],[-.023,.045],[.049,0]]){
        b.cone(dx,.549,dz,.017,.012,.046,"#956d46",10);
        b.cone(dx,.571,dz,.013,.013,.004,"#a99e7b",10);
      }
    }),.558,-.275,.493);
    place(s,meshFor("poetry ledge with bowl return",b=>joinedBench(b,.86,.37,.62)),.98,-.275,.12);
    place(s,meshFor("writing desk bowl rest",b=>{
      b.cone(0,.003,0,.114,.127,.006,"#796a55",24);
      for(const [dx,dz] of [[-.023,-.045],[-.023,.045],[.049,0]])
        b.cone(dx,.022,dz,.014,.011,.033,"#a89572",10);
    }),.638,.346,.199);
    if(!m.senchaTurnBowl){
      paper(s,1.12,.12,.48,.31,lang("Verse","诗笺"),{y:.349,stock:"#e0d4ad"});
      if(firstPoet)s.ball(1.26,.394,.06,.057,.028,.043,"#5f675e",1);
    }
    const actors={};
    for(const id of ["wayfarer","poet"]){
      const isFirst=id===firstID, size=guestSize[id], enters=isFirst?first:swap;
      const path=(isFirst?exchangePaths.first:exchangePaths.second)[id],yaw=isFirst?-.29:.08;
      const enter=isFirst?ramp(enters,.145,.49):ramp(enters,id==="wayfarer"?.55:.49,.74);
      const sit=isFirst?ramp(enters,.49,.67):ramp(enters,.74,.835);
      let pose;
      if(id==="wayfarer" && !enters)pose=roadPose;
      else if(isFirst && second && swap>.53){
        const t=ramp(swap,.53,id==="poet"?.81:.755);
        pose=KyotoSteps.walk(exchangePaths.leave[id],t,id==="poet"?4:3,size);
      }else{
        const standing=KyotoSteps.walk(path,enter,id==="poet"?5:3,size);
        const weight=isFirst && second?1-.38*ramp(swap,.255,.373)-.62*ramp(swap,.465,.53):sit;
        pose=lowerToStool(standing,weight,yaw,size);
      }
      actors[id]=station(s,pose.x,pose.z,id==="poet"?"#727385":"#996c42",id==="poet"?"#bc9072":"#b98a66",isFirst?-1:1,id,
        {fixed:true,scale:size,useExistingSeat:true,...pose,lean:mix(.035,.075,pose.seatBlend||0),gaze:[.02,.53,.39]});
    }
    const sellerFeet=V2Tea.sellerAtPole();
    const host=station(s,sellerFeet.x,sellerFeet.z,"#415c61","#bd9070",-1,"merchant",{fixed:true,scale:.99,...sellerFeet,lean:.25});
    function poleArms(actor,weight=1){
      const axis=[Math.cos(yokeYaw),0,-Math.sin(yokeYaw)];
      const grip=(side,along)=>{
        const sign=side==="left"?1:-1,localX=sign*.218*actor.scale, localZ=.102*actor.scale;
        const c=Math.cos(actor.yaw), sn=Math.sin(actor.yaw);
        const rest=[actor.x+c*localX+sn*localZ,actor.y+.665*actor.scale,actor.z-sn*localX+c*localZ];
        return {side,grip:"teapotHandle",point:between(rest,bambooAt(along),ramp(weight,0,.62)),closure:ramp(weight,.62,1),
          diameter:.040,axis,axisSense:side==="left"?-1:1,palm:[0,1,0],elbowPole:[sign*.76,-.70,-.3]};
      };
      const reaches=actor.id==="poet"?[grip("right",.65),grip("left",.40)]:
        [grip("right",mix(-.30,.50,present)),grip("left",mix(-.16,.66,present))];
      const roadLook=[actor.x+.87*Math.sin(actor.yaw),actor.y+1.22,actor.z+.87*Math.cos(actor.yaw)];
      perform(s,{...actor,reach:reaches,gaze:between(roadLook,reaches[0].point,present)});
    }
    const ready=[.558,.298,.493], held=[.126,.485,.447], returned=[.638,.385,.199];
    const firstBowl=second?between(held,returned,ramp(swap,.015,.31)):between(ready,held,ramp(first,.71,.98));
    if(!second){
      const arc=Math.sin(Math.PI*ramp(first,.71,.98));
      firstBowl[1]+=.069*arc; firstBowl[2]+=.053*arc;
    }else firstBowl[1]+=.055*Math.sin(Math.PI*ramp(swap,.015,.31));
    const spareReady=[.804,.298,.493];
    const nextBowl=between(m.senchaServings===2?spareReady:ready,held,ramp(swap,.84,.99));
    const nextArc=Math.sin(Math.PI*ramp(swap,.84,.99));
    nextBowl[1]+=.060*nextArc; nextBowl[2]+=.053*nextArc;
    // Support the foot with the heel of the near hand. The other hand comes
    // underneath once the bowl has cleared the board, keeping all ten fingers
    // below the drinking lip. Wrist and thumb orientation are explicit.
    function bowlHands(actor,center,engage,assist,farServe=false){
      const reaches=[];
      const flank=ramp(center[0],.19,.55);
      for(const [side,sign,weight] of [["left",1,engage],["right",-1,assist]]){
        if(weight<=0)continue;
        // At the stand the wrist enters from the guest-facing edge of the
        // foot. As the bowl moves to centre, rotate the forearm under its side.
        const sideShift=side==="left"?-.060*flank:0;
        const bottom=[center[0]+sign*.026+sideShift,center[1]-.003,center[2]-(side==="left"?.030:.019)];
        const rest=[actor.x+sign*.136,actor.y+mix(1,.63,actor.seatBlend||0),actor.z+.295];
        const aim=side==="left"?between([-.32,.008,.95],[.94,.015,farServe?.57:.32],flank):[.32,.008,.95];
        const point=between(rest,bottom,weight);
        point[1]-=.053*Math.sin(Math.PI*weight);
        reaches.push({side,grip:"underCup",point,closure:.92,
          aim,palm:[0,1,0]});
      }
      return reaches;
    }
    function cradle(actor,center,engage,assist,farServe=false){
      perform(s,{...actor,reach:bowlHands(actor,center,engage,assist,farServe),
        lean:.18+(farServe?.23:0)*ramp(center[0],.50,.75)*engage,gaze:center});
    }
    if(!m.senchaPrepBackdrop){
      const kneel=low?ramp(first,0,.12)*(1-ramp(first,.50,.65)):0;
      const pull=low?ramp(first,.015,.13)*(1-ramp(first,.36,.45)):0;
      const letGo=low?ramp(first,.51,.63):0;
      const reach=letGo<1?[V2Tea.sellerPoleGrip(poleTip,1-letGo,1-ramp(letGo,0,.34))]:[];
      const bailAt=spare.map((n,i)=>n+bail[i]);
      if(pull>0)reach.push({side:"right",grip:"teapotHandle",point:bailAt,readyHand:{},engagement:pull,
        closure:ramp(first,.104,.14)*(1-ramp(first,.35,.38)),axis:[1,0,0],diameter:.030,palm:[0,-1,0]});
      perform(s,{...host,reach,lean:mix(.25,.36,kneel),crouch:.80*kneel,
        gaze:between(between(poleTip,bailAt,kneel),[-.67,.34,-.51],letGo)});
    }
    const firstGuest=actors[firstID], nextGuest=actors[nextID];
    if(second){
      if(swap<=.53){
        const releaseBowl=1-ramp(swap,.31,.40), releaseAssist=1-ramp(swap,.18,.28);
        const reaches=bowlHands(firstGuest,firstBowl,1,releaseAssist);
        if(releaseBowl<1)Object.assign(reaches[0],{readyHand:{},engagement:releaseBowl,closure:.92*releaseBowl});
        const c=Math.cos(stoolYaw),sn=Math.sin(stoolYaw);
        const grip=[seat[0]+gripX*c+gripZ*sn,-.275+gripY,seat[1]-gripX*sn+gripZ*c];
        const grasp=ramp(swap,.28,.38)*(1-ramp(swap,.473,.53));
        if(grasp>0)reaches.push({side:"right",grip:"teapotHandle",point:grip,readyHand:{},engagement:grasp,
          closure:ramp(swap,.36,.385)*(1-ramp(swap,.465,.49)),diameter:.030,axis:[sn,0,c],axisSense:-1,palm:[0,-1,0]});
        perform(s,{...firstGuest,reach:reaches,lean:mix(.18,.38,grasp),crouch:.39*grasp,gaze:between(firstBowl,grip,grasp)});
      }else if(firstPoet&&swap>.79)poleArms(firstGuest,ramp(swap,.79,.89));
      else perform(s,firstGuest);
      if(swap>.73)cradle(nextGuest,nextBowl,ramp(swap,.73,.84),ramp(swap,.87,.985),true);
      else if(nextID==="wayfarer"&&swap<.54)poleArms(nextGuest,1-ramp(swap,.43,.54));
      else perform(s,nextGuest);
    }else{
      if(invite&&first>.52)cradle(firstGuest,firstBowl,ramp(first,.52,.71),ramp(first,.76,.92));
      else if(firstID==="wayfarer"&&first<.22)poleArms(firstGuest,1-ramp(first,.10,.22));
      else perform(s,firstGuest);
      if(nextID==="wayfarer")poleArms(nextGuest);
      else if(nextID==="poet")perform(s,{...nextGuest,gaze:[1.12,.35,.12]});
    }
    // The first guest lowers the empty bowl onto the free corner of the
    // writing desk before turning the stool. It stays there through the handoff.
    if(!m.senchaPrepBackdrop){
      if(!m.senchaTurnBowl)V2Tea.bowl(s,firstBowl,{liquid:second?0:.73});
      if(m.senchaServings===2)V2Tea.spareStand(s);
      if(m.senchaServings===2||second||first>.92)V2Tea.bowl(s,nextBowl,{liquid:.73});
    }
    const bowlTarget=at=>[at[0],at[1]+.055,at[2]];
    hotSpots.set(s,{braceLoad:poleTip,lowStool:[spare[0]-.31,.158,spare[2]+.07],
      poetBowl:bowlTarget(firstBowl),passNext:bowlTarget(nextBowl),sketchSeats:[1.12,.38,.12]});
  }
  function liddedCup() {
    return meshFor("paper cup", (b) => {
      if (typeof AtelierObjects !== "undefined") {
        AtelierObjects.paperCup(b,{radius:.102,height:.259,liquid:.70,lid:true,sleeve:true});
      } else {
        b.cone(0,.128,0,.075,.101,.256,"#eee1c3",24);
        b.cone(0,.125,0,.087,.095,.112,"#a4865c",24);
        b.cone(0,.26,0,.106,.104,.023,"#6a776b",24);
        b.box(0,.273,.055,.035,.006,.009,"#48584d");
      }
    });
  }
  function cafe(s, m, t) {
    place(
      s,
      meshFor("cafe aisle", (b) => {
        b.box(0, -0.68, 0, 12, 0.13, 9, "#a39f87");
        backwall(b, "#9eab91", "#786650", "#dcdcc2");
        for (const x of [-1.47, 1.17]) {
          b.cone(x, 0.021, -0.04, 0.68, 0.68, 0.1, "#ab815c", 18);
          b.cone(x, -0.22, -0.04, 0.075, 0.079, 0.45, "#6a7264", 9);
          b.cone(x, -0.55, -0.04, 0.32, 0.12, 0.14, "#64756b", 11);
        }
        place(b, liddedCup(), -1.43, 0.084, -0.2, 0, 0.72);
        place(b, liddedCup(), 1.1, 0.084, -0.05, 0, 0.63);
      }),
      0,
      0,
      0,
    );
    const x = m.cafeSeat === "wall" ? -1.46 : m.cafeSeat === "shared" ? 1.09 : -0.23;
    chair(s, x, 0.71, "#8c9a7c", m.cafeSeat === "wall" ? 0.49 : -0.49);
    person(s, -1.50, -0.94, "#8f7865", "#b98c71", -1, "barista", false, t, { seated: true });
    const seat = [x,-.07,.71];
    const tablePoints = { wall:[-1.47,.075,-.04], share:[1.17,.075,-.04] };
    const cupPoint = m.cafeSeat === "shared" ? [1.10,.16,-.05] : [-1.43,.167,-.20];
    const options = {
      cafeDoor:{pullIntoAisle:seat}, cafeBlocked:{drawBack:seat},
      cafeSeating:{pickup:seat,...tablePoints}, cafeReady:{takeCoffee:cupPoint,chairNote:seat}
    };
    if(options[m.beat]) hotSpots.set(s,options[m.beat]);
  }
  function office(s, m, t) {
    const walking = ["walk", "desk", "follow"].includes(m.officeChoice);
    const seated = ["chair", "seat", "sit"].includes(m.officeChoice);
    place(
      s,
      meshFor("office", (b) => {
        b.box(0, -0.68, 0.25, 12, 0.15, 9, "#a4a695");
        backwall(b, "#a7b9b0", "#829b95", "#d4ddcd");
        b.box(-0.64, -0.003, -0.01, 2.52, 0.14, 1.3, "#b49370");
        for (const xx of [-1.66, 0.37])
          for (const zz of [-0.43, 0.4]) b.box(xx, -0.34, zz, 0.09, 0.61, 0.09, "#728079");
        b.box(-1.19, 0.111, -0.34, 0.64, 0.048, 0.37, "#72847d");
        b.box(-1.19, 0.3, -0.48, 0.69, 0.38, 0.044, "#526562");
        b.box(-1.19, 0.31, -0.453, 0.6, 0.29, 0.013, "#92aca2");
        for (let i = 0; i < 4; i++) b.box(-1.2, 0.36 - i * 0.041, -0.441, 0.46 - i * 0.065, 0.011, 0.007, "#b9cdc0");
      }),
      0,
      0,
      0,
    );
    if (!seated) chair(s, 1.02, 0.5, "#749183", 0.13, !walking);
    place(s, liddedCup(), -0.08, 0.071, 0.22, 0, 0.72);
    if (walking) {
      for (let i = 0; i < 3; i++) s.box(0.72 + i * 0.18, 0.075, -0.29 - i * 0.14, 0.33, 0.059, 0.19, "#b19665", -0.22);
      person(s, 1.52, -0.74, "#a38259", "#9b684e", 1, "worker", false, t);
    } else if (seated) {
      const colleague = station(s, 0.81, 0.12, "#657c83", "#a5775e", 1, "colleague", { seated: true });
      hand(s, [-0.014, 0.162, 0.22], 1, colleague.coat, colleague.skin, "hold", colleague);
    }
  }
  function bagModel(m, title, small, back = false) {
    const rows = [
      [-0.49, 0.01, 0.34],
      [-0.53, 0.13, 0.37],
      [-0.52, 0.9, 0.34],
      [-0.41, 1.16, 0.2],
      [-0.41, 1.26, 0.17],
    ];
    const front = "#bd966a",
      shadow = "#9e7954",
      side = "#ab835c";
    let last;
    for (const [left, y, z] of rows) {
      const row = [
        [left, y, z],
        [-left, y, z],
        [-left - 0.06, y, -z],
        [left + 0.06, y, -z],
      ];
      if (last)
        for (let i = 0; i < 4; i++)
          rect(m, last[i], last[(i + 1) % 4], row[(i + 1) % 4], row[i], [front, shadow, front, side][i]);
      last = row;
    }
    m.box(0, 1.26, 0, 0.87, 0.075, 0.34, "#a17b51");
    m.box(0, 1.27, 0.168, 0.81, 0.034, 0.021, "#d8bb8e");
    if (back) {
      m.box(0.3, 0.63, 0.354, 0.032, 1.03, 0.017, "#94784e");
      m.box(0.32, 0.63, 0.36, 0.017, 1.03, 0.014, "#ccb183");
    } else {
      // The shop's lantern can be picked out at shelf distance.
      m.box(0, 0.999, 0.295, 0.14, 0.21, 0.012, "#664e38");
      m.ball(0, 0.979, 0.315, 0.118, 0.105, 0.028, "#d8b274", 1);
      m.box(0, 1.08, 0.307, 0.18, 0.023, 0.025, "#71553d");
      m.box(0, 0.872, 0.331, 0.13, 0.024, 0.021, "#71553d");
    }
    // Folded side gussets converge beneath the valve and the heat-sealed
    // top. Tiny alternating ribs make the crimp read correctly on the shelf.
    for (const sign of [-1,1]) {
      const x = sign*.52;
      line(m,[[x,.14,-.27],[sign*.45,.29,0],[x,.14,.28]],.009,"#997349",5);
      line(m,[[sign*.465,.30,0],[sign*.458,.84,-.02],[sign*.405,1.16,0]],.007,"#b6966c",5);
    }
    for (let j=0;j<28;j++) m.box(-.378+j*.028,1.28,.179,.009,.024,.006,"#c0a078");
    const trim = small ? "#94764e" : "#547f70";
    const w = small ? 0.69 : 0.92,
      h = small ? 0.34 : 0.54;
    m.box(0, 0.63, 0.363, w, h, 0.025, "#eee2bf");
    m.box(0, 0.63 + h * 0.35, 0.38, w * 0.92, 0.03, 0.014, trim);
    const lines = wrap(title, Math.max(small ? 19 : 16, Math.ceil(String(title).length / 5)));
    const step = Math.min(0.118, (h * 0.66) / Math.max(1, lines.length));
    lines.forEach((txt, i) =>
      print(m, txt, 0, 0.62 + ((lines.length - 1) * step) / 2 - i * step, 0.384, w * 0.86, step, ink, true),
    );
  }
  function wrap(text, limit) {
    const result = [],
      words = String(text || "")
        .split(/\s+/)
        .filter(Boolean);
    let ln = "";
    for (const word of words) {
      if (word.length > limit) {
        if (ln) result.push(ln);
        ln = "";
        for (let i = 0; i < word.length; i += limit) result.push(word.slice(i, i + limit));
      } else if (ln && ln.length + word.length + 1 > limit) {
        result.push(ln);
        ln = word;
      } else ln = ln ? ln + " " + word : word;
    }
    if (ln) result.push(ln);
    return result;
  }
  function sampleSack() {
    return meshFor("open woven coffee sample", b => AtelierObjects.exhibit(b, "sampleSack"));
  }
  function die(b, credit) {
    AtelierObjects.exhibit(b, credit === "roaster" ? "roasterDie" : "originDie");
  }
  function creditName(mode){
    return mode==="roaster"?lang("Roasted by Lantern","烘焙 · 灯笼咖啡"):lang("Origin · Yirgacheffe","产地 · 耶加雪菲");
  }
  function proofTools(s,m){
    const chosen=m.beat==="originCredit"?"origin":(m.printCredit||"origin"),printing=m.beat==="originFold",q=printing?(m.workPhase??1):0;
    const edge=(v,a,b)=>{let n=Math.max(0,Math.min(1,(v-a)/(b-a)));return n*n*(3-2*n);};
    const pad=[.22,.069,-.52],form=[-.12,.062,-.23],rack=chosen==="roaster"?[.63,.018,-.50]:[-.38,.018,-.68];
    const pressPt=(i)=>rack[i]+(pad[i]-rack[i])*edge(q,0,.25)+(form[i]-pad[i])*edge(q,.35,.75);
    const height=.004+.145*(Math.sin(Math.PI*edge(q,0,.25))+Math.sin(Math.PI*edge(q,.35,.75)))+.129*edge(q,.87,1);
    const tilt=-1.07*(1-edge(q,0,.25))-.19*Math.sin(Math.PI*edge(q,.35,.75));
    const at=[pressPt(0),pressPt(1)+height+.086*Math.abs(Math.sin(tilt)),pressPt(2)];
    const gripAt=[at[0]-.042,at[1]+.195*Math.cos(tilt),at[2]+.195*Math.sin(tilt)];
    // The two cradles expose the carved face before the block is picked up.
    for(const [x,z] of [[-.38,-.68],[.63,-.50]]){
      s.box(x,.012,z-.063,.34,.018,.29,"#897655");
      for(const dx of [-.117,.117])s.box(x+dx,.044,z-.154,.039,.072,.064,"#ad9268");
    }
    place(s,sampleSack(), -1.46,.005,.19,.10,1.18);
    const sampleTicket=meshFor("string sample ticket",b=>{
      b.box(0,0,0,.34,.152,.009,"#e6d2a5");
      print(b,"Yirgacheffe",0,.018,.009,.31,.059,ink,true);
      print(b,"Ethiopia",0,-.044,.009,.24,.044,ink,true);
    });
    place(s,sampleTicket,-1.45,.29,.450);
    line(s,[[-1.54,.49,.37],[-1.59,.48,.40],[-1.58,.35,.451]],.005,"#74613e");
    const orderX=-.12;
    s.box(orderX,.018,-.27,.79,.028,.65,"#74614d");
    paper(s,orderX,-.27,.73,.59,lang("Order / proof","订单 / 校样"),{y:.032,stock:"#efe1bf",band:"#916245"});
    print(s,lang("Roaster: Lantern","烘焙商：灯笼咖啡"),orderX,.058,-.043,.62,.076,ink);
    for(const dx of [-.29,.29])s.cone(orderX+dx,.058,-.50,.013,.013,.006,"#947f5a",9);
    s.box(pad[0],.032,pad[2],.36,.053,.225,"#6d6656");
    s.box(pad[0],.063,pad[2],.322,.013,.185,"#50413b");
    s.box(pad[0],.047,pad[2]-.165,.354,.029,.111,"#ada483");
    const lifted=printing && m.heldObject==="labelProof";
    const slip=lifted?[-.48,.24,.04]:[form[0],.057,form[2]];
    if(printing){
      s.box(slip[0],slip[1],slip[2],.39,.005,.186,"#f4ead4");
      rect(s,[slip[0]+.16,slip[1]+.004,slip[2]+.09],[slip[0]+.20,slip[1]+.004,slip[2]+.09],
        [slip[0]+.22,slip[1]+.021,slip[2]+.072],[slip[0]+.16,slip[1]+.004,slip[2]+.069],"#ddcdae");
    }
    if(printing&&q>=.75 || m.labelSide && m.printCredit || lifted){
      s.box(slip[0],slip[1]+.004,slip[2],.304,.003,.149,chosen==="roaster"?"#456368":"#954e3c");
      print(s,creditName(chosen),slip[0],slip[1]+.007,slip[2],.275,.097,"#f4e4c7");
    }
    if(m.beat==="originCredit"&&m.orderCompared){
      line(s,[[orderX-.29,.062,-.044],[orderX-.26,.062,-.023],[orderX-.20,.062,-.083]],.006,"#426954");
    }
    if(m.beat==="originCredit"&&m.ticketCompared)
      s.beam([-1.59,.30,.458],[-1.56,.338,.458],.007,"#476a51",5);
    const tool=(credit,x,y,z,pitch)=>{
      const data=meshFor("type block "+credit,b=>die(b,credit)),cs=Math.cos(pitch),sn=Math.sin(pitch);
      for(let i=0;i<data.length;i+=6)
        s.data.push(x+data[i],y+cs*data[i+1]-sn*data[i+2],z+sn*data[i+1]+cs*data[i+2],data[i+3],data[i+4],data[i+5]);
    };
    if(lifted)tool(chosen,rack[0],.10,rack[2],-1.07);
    else tool(chosen,...at,tilt);
    if(chosen==="origin")tool("roaster",.63,.10,-.50,-1.07);
    else tool("origin",-.38,.10,-.68,-1.07);
    if(printing){
      const worker=station(s,-.43,-1.15,"#4a6e62","#a37555",-1,"barista",{});
      if(lifted)hand(s,[slip[0]-.185,slip[1]+.003,slip[2]],-1,worker.coat,worker.skin,"pinch",worker);
      else hand(s,gripAt,-1,worker.coat,worker.skin,"hold",worker);
    }
    return {originDie:[-.38,.18,-.80],shopDie:[.63,.18,-.62],proof:printing?slip:[orderX,.06,-.16],sample:[-1.45,.29,.450]};
  }

  function origin(s, m, t) {
    const back = m.bagFace === "back";
    const label = m.labelSide && (m.labelText || m.printedLabel);
    const name =
      label && (m.labelSide === "back") === back
        ? label
        : back
          ? lang("Yirgacheffe, Ethiopia", "埃塞俄比亚，耶加雪菲")
          : lang("Lantern Coffee", "灯笼咖啡");
    place(
      s,
      meshFor("label counter", (b) => {
        tabletop(b, "#a78363", "origin");
        backwall(b, "#789285", "#737969", "#dfdfc8");
        for (let i = 0; i < 3; i++) {
          const x = -1.85 + i * 0.19;
          b.ball(x, 0.081, -0.44 + (i % 2) * 0.14, 0.105, 0.075, 0.069, "#73523a", 0);
        }
      }),
      0,
      0,
      0,
    );
    const tools=proofTools(s,m);
    const packet = new Expedition3D.Mesh();
    bagModel(packet, name, !(label && (m.labelSide === "back") === back), back);
    if(label && (m.labelSide==="back")===back && m.printCredit){
      packet.box(0,.437,.385,.81,.119,.009,m.printCredit==="origin"?"#944d39":"#45606a");
      print(packet,creditName(m.printCredit),0,.437,.393,.75,.092,"#f5e8cc",true);
    }
    const bagYaw = back ? -0.25 : 0.14, bagSize = 0.55;
    place(s, packet.pack(), -0.87, 0.005, -0.39, bagYaw, bagSize);
    const receipt = m.originPaper === "receipt",
      agreement = m.originPaper === "agreement";
    paper(s, 0.92, agreement ? 0.43 : 0.13, 0.91, 0.68, lang("Licence · 2007", "2007 年许可"), { band: green });
    paper(s, receipt ? 0.51 : 1.18, receipt ? 0.6 : -0.61, 0.67, 0.42, lang("Retail", "零售价"), { band: red });
    if (label && m.beat!=="originFold") {
      const px = -0.45 * bagSize, pz = 0.376 * bagSize;
      const labelCorner = [-0.87 + px*Math.cos(bagYaw)+pz*Math.sin(bagYaw), 0.005+0.62*bagSize,
        -0.39-px*Math.sin(bagYaw)+pz*Math.cos(bagYaw)];
      const barista = station(s,-1.23,-1.18,"#4e7068","#986d56",-1,"barista",{fixed:true});
      hand(s,labelCorner,-1,barista.coat,barista.skin,"pinch",barista);
    }
    const recorder = [-.23,.046,.28];
    if (["originArrival","originBack","originVoice"].includes(m.beat)) {
      const [x,y,z] = recorder;
      s.box(x,y,z,.178,.074,.273,"#53635e");
      s.box(x,y+.041,z-.051,.131,.009,.087,"#91b6ac");
      for(let i=0;i<5;i++) s.box(x-.055+i*.025,y+.04,z+.097,.01,.004,.016,"#354640");
      s.tri([x-.018,y+.048,z+.029],[x+.022,y+.048,z+.051],[x-.018,y+.048,z+.074],"#d6cbaa");
    }
    const face = [-.87,.35,-.19], fold = [-.61,.40,-.37], agreementPoint = [.92,.042,agreement ? 0.43 : 0.13];
    const retail = [receipt ? 0.51 : 1.18, 0.038, receipt ? 0.60 : -0.61];
    const options = {
      originArrival:{askCustomer:face,listenFirst:recorder}, originCustomer:{flip:fold},
      originBack:{message:recorder,papers:agreementPoint}, originVoice:{replay:recorder,compare:face,files:agreementPoint},
      originDocuments:{license:agreementPoint,receipt:retail},originReceipt:{exchange:agreementPoint},
      originCredit:{readTicket:tools.sample,readOrder:tools.proof,originDie:tools.originDie,shopDie:tools.shopDie},originFold:{pickup:tools.proof,front:face,side:fold},originShelf:{move:fold,edit:face},originOrder:{turnBag:face}
    };
    if(options[m.beat]) hotSpots.set(s,options[m.beat]);
  }
  function vial(s, x, z, scale = 1, y = 0, yaw = 0) {
    const v = meshFor("sealed citrate vial", b => {
      AtelierObjects.exhibit(b, "citrateVial");
      print(b,"CITRATE",0,.252,.177,.187,.053,"#3e655e",true);
    });
    place(s, v, x, y + 0.007, z, yaw, scale * 0.23);
  }
  function family(s, m, t) {
    place(
      s,
      meshFor("family quiet corner", (b) => {
        b.box(0, -0.69, 0, 11, 0.15, 8, "#b3b9a9");
        backwall(b, "#b4c4b4", "#8faaa2", "#dce5d2");
        b.box(-0.1, -0.051, 0.17, 2.64, 0.12, 1.31, "#a48f70");
        for (const xx of [-1.16, 1.0]) b.box(xx, -0.36, 0.18, 0.09, 0.59, 0.09, "#829e92");
        // A curtain screens the cot; an empty chair remains in reach.
        if (!openBack()) for (let i = 0; i < 11; i++)
          b.box(-2.25 + i * 0.13, 1.02, -1.76 + (i % 2) * 0.06, 0.155, 2.38, 0.1, i % 2 ? "#a8bdac" : "#bacbbe");
      }),
      0,
      0,
      0,
    );
    const close = m.familyApproach === "sit",
      read = m.parentPreference === "read";
    chair(s, close ? 0.64 : 1.64, close ? 1.39 : 1.23, "#8aaba1", close ? -2.56 : -2.27);
    const presenting=m.familyApproach==="label";
    const discussing=["familyCards","familyTrial","familyOverreach","familyNext"].includes(m.beat);
    const evidence=discussing||read||m.clinicalDone;
    const trial=m.beat==="familyTrial"||m.beat==="familyOverreach";
    const towardsParent=trial?(m.workPhase??1):0;
    const vx=presenting?.12:.23;
    vial(s,vx,-.17,1.51,.017,presenting?-.20:.13);
    // The tray locates the sealed vial without obscuring its label.
    s.box(vx,.013,-.17,.24,.021,.213,"#698a83");
    for(const z of [-.283,-.057])s.box(vx,.025,z,.255,.025,.015,"#acbab0");
    const noteX=-.87,noteZ=.49;
    const noteY=.029;
    paper(s,noteX,noteZ,.68,.43,lang("My question","我的问题"),{y:noteY,stock:"#ede2bf",band:"#9a7760",fold:!m.questionCopied});
    if(m.beat==="familyNext")print(s,lang("Ward supply?","病房到货？"),noteX,.057,noteZ+.118,.54,.063,"#44584e");
    const board=[.64,.04,.47];
    if(evidence){
      const clipboard = meshFor("ward evidence board", b => AtelierObjects.exhibit(b,"evidenceBoard"));
      place(s,clipboard,board[0],0,board[2]);
      paper(s,board[0],board[2],.655,.447,"WHO B.4",{y:.061,stock:"#f2edd9",band:"#4c766e"});
      print(s,lang("Preterm infants","早产儿"),.64,.087,.609,.46,.062,"#36594e");
    }
    const trialX=.80-.44*towardsParent,trialZ=-.12+.22*towardsParent;
    if(discussing){
      place(s,liddedCup(),-.79,.011,-.228,0,.88);
      paper(s,trialX,trialZ,.62,.336,"CAP · 2006",{y:.029,band:"#8b684b",stock:"#dfd6c0"});
      s.box(trialX+.22,.06,trialZ+.091,.19,.008,.10,"#966e4e");
      print(s,"2,006",trialX+.22,.065,trialZ+.091,.16,.068,"#fbefd6");
      const pharmacist=station(s,1.37,.20,"#afc0b1","#a57a5c",1,"pharmacist",{seated:true});
      hand(s,trial?[trialX+.274,.058,trialZ+.094]:[.949,.085,.438],1,pharmacist.coat,pharmacist.skin,"pinch",pharmacist);
    }else if(m.beat==="familyNurse")person(s,.89,-.8,"#77998f","#916b54",1,"nurse",false,t);
    const parent=station(s,-1.48,.43,"#a67d77","#a97860",-1,"parent",{seated:true});
    hand(s,[noteX-.30,noteY+.022,noteZ+.075],-1,parent.coat,parent.skin,"pinch",parent);
    const vialPoint=[vx,.16,-.17],question=[noteX,.055,noteZ];
    const familyPoint=actorTarget(occupied.get(s).find(a=>a.id==="parent"));
    const trialPoint=[trialX,.07,trialZ],who=[.64,.088,.48];
    const options={
      familyArrival:{sit:[close?.64:1.64,-.12,close?1.39:1.23],turnVial:vialPoint},
      familyListen:{write:question},familyLabel:{giveTime:vialPoint,together:question},
      familyPause:{listenFirst:familyPoint},familyCards:{population:trialPoint,scope:who,everyone:[-.79,.18,-.228]},
      familyTrial:{precise:trialPoint},familyOverreach:{reviseClinical:trialPoint},familyNext:{receiving:question}
    };
    if(options[m.beat])hotSpots.set(s,options[m.beat]);

  }
  function pharmacy(s, m, t) {
    place(
      s,
      meshFor("receiving window", (b) => {
        b.box(0, -0.72, 0, 14, 0.16, 9, "#b5bcac");
        backwall(b, "#92a99e", "#6e8883", "#cdd6c5");
        b.box(0, -0.055, -0.18, 4.56, 0.13, 1.65, "#aac0b2");
        for (const x of [-1.87, 1.87]) b.box(x, -0.34, -0.18, 0.095, 0.59, 0.09, "#748e86");
        b.box(0, 0.94, -1.18, 4.96, 0.075, 0.13, "#66837c");
        for (const x of [-2.14, 2.14]) b.box(x, 0.84, -1.18, 0.066, 1.82, 0.11, "#66837c");
      }),
      0,
      0,
      0,
    );
    // The wheels, push bar and sealed cartons are a single rigid trolley.
    const trolley = meshFor("pharmacy trolley", (b) => {
      for (const xx of [-0.44, 0.44])
        for (const zz of [-0.24, 0.24]) {
          b.ball(xx, -0.49, zz, 0.071, 0.104, 0.086, "#587068", 1);
          b.beam([xx, -0.42, zz], [xx, 0.45, zz], 0.029, "#8baba3", 7);
        }
      for (const yy of [-0.27, 0.29]) {
        b.box(0, yy, 0, 1.04, 0.07, 0.65, "#8ba69b");
        b.box(0, yy + 0.07, -0.3, 1.04, 0.1, 0.025, "#afc6b8");
      }
      for (const zz of [-0.24, 0.24]) b.beam([-0.44, 0.41, zz], [-0.58, 0.6, zz], 0.027, "#748e84", 6);
      b.beam([-0.58, 0.6, -0.24], [-0.58, 0.6, 0.24], 0.038, "#667e74", 7);
      for (const xx of [-0.25, 0.17]) {
        b.box(xx, 0.462, 0, 0.36, 0.24, 0.41, "#c6ae8b");
        b.box(xx, 0.59, 0, 0.081, 0.016, 0.4, "#e4d4ad");
        b.box(xx, 0.46, 0.215, 0.22, 0.09, 0.014, "#e5e0c9");
      }
    });
    const cartX = m.receiptToNurse ? -1.15 : m.cartAtWindow ? -1.62 : -2.31;
    place(s, trolley, cartX, 0.01, m.receiptToNurse ? -1.52 : m.cartAtWindow ? 0.78 : 0.59, 0.16, 0.87);
    const names = [
      lang("Ward receipt", "本院到货单"),
      lang("45 facilities", "45 家机构"),
      lang("Consensus", "专家共识"),
    ];
    const documents = {};
    names.forEach((name, i) => {
      const id = ["receipt", "survey", "consensus"][i];
      const z = id === "receipt" && m.receiptToNurse ? -0.58 : m.medCard === id ? 0.36 : -0.03;
      const x = -1.22 + i * 1.18,
        held = m.heldObject === ["localRecord", "surveyFile", "localPlan"][i],
        y = held ? 0.245 : 0.015;
      documents[id] = [x,y+.031,z];
      paper(s, x, z, 1.03, 0.66, name, { y, band: ["#5b7c72", "#987c4b", "#74849a"][i] });
      if (held) playerHand(s, x + 0.4, y + 0.021, z + 0.27);
    });
    vial(s, 1.72, -0.32, 0.8);
    if (m.receiptToNurse) {
      const arm = person(s, -1.46, -1.28, "#73918a", "#805a47", -1, "nurse", true, t, { seated: true });
      hand(s, [-1.38, 0.064, -0.49], -1, "#73918a", "#805a47", "pinch", arm);
    }
    if (m.medCard) {
      const x = {receipt:-1.22, survey:-.04, consensus:1.14}[m.medCard] ?? -.04;
      const handed = m.medCard === "receipt" && m.receiptToNurse;
      if (!handed) {
        const side = m.medCard === "receipt" ? -1 : 1;
        hand(s, [x + .43*side, 0.052, 0.43], side, "#a67d77", "#a97860");
      }
    }
    const fileAtBeat = {pharmReceipt:"receipt", pharmSurvey:"survey", pharmConsensus:"consensus"}[m.beat];
    if (fileAtBeat) {
      if (!occupied.get(s)?.some(a => a.id === "nurse"))
        person(s,-1.66,-1.32,"#73918a","#805a47",-1,"nurse",false,t,{seated:true,yaw:0.54});
      if (!occupied.get(s)?.some(a => a.id === "parent"))
        person(s,1.74,.96,"#a67d77","#a97860",1,"parent",false,t,{seated:true,yaw:-2.23});
      const find = id => actorTarget(occupied.get(s).find(a=>a.id===id));
      hotSpots.set(s,{pickup:documents[fileAtBeat],nurse:find("nurse"),family:find("parent")});
    } else if (m.beat === "pharmacyWindow") hotSpots.set(s,documents);
    else if (m.beat === "pharmNoReceipt") hotSpots.set(s,{find:documents.receipt});
  }
  function key(s, x, y, z, yaw) {
    const k=meshFor("warded brass tea chest key", b=>AtelierObjects.exhibit(b,"teaChestKey"));
    place(s, k, x, y, z, yaw);
  }
  function cabinet(s, m) {
    const room = meshFor("display cabinet", b => {
      b.box(0,-.18,.12,5.57,.30,2.45,"#73533c");
      b.box(0,-.01,.10,5.39,.06,2.34,"#74826c");
      if (!openBack()) {
        b.box(0,.85,-1.12,5.59,2.05,.16,"#475f50");
        for (const x of [-2.71,2.71]) b.box(x,.85,-.04,.12,2.05,2.23,"#72573d");
      }
      const mount=meshFor("museum specimen mount",part=>AtelierObjects.exhibit(part,"cabinetMount"));
      for (const x of [-1.6,0,1.6]) place(b,mount,x,0,.12);
    });
    place(s,room,0,0,0);
    const view=HumanEnding.display(m), targets={};
    const local=text=>{const [en,zh]=text.split("|");return lang(en,zh);};
    const first=meshFor("human cabinet first-position marker",b=>{
      b.box(0,.034,.93,1.17,.024,.060,"#b79559");
      b.box(0,.083,.976,.77,.134,.030,"#4a5145");
      print(b,lang("FIRST","首位"),0,.084,.994,.60,.10,"#f1ddaa",true);
    });
    const riser=meshFor("raised specimen platform",b=>AtelierObjects.exhibit(b,"liftRiser"));
    for(const [i,id] of view.order.entries()){
      const x=(i-1)*1.6,selected=id===view.selected;
      const present=view.available[id],shelf=selected && present ? .305 : .139;
      if(i===0 && m.openingObject===id && present)place(s,first,x,0,0);
      const branch=id==="tea"?[m.salonKept,m.salonSketch,m.kyotoComplete,m.invited].join("/")
        :id==="print"?[m.newspaperUse,m.londonReplyKind].join("/"):m.cityUse;
      const card=meshFor("human cabinet card/"+id+"/"+(present?branch:"empty"),b=>{
        const title=local(HumanEnding.objectName(id,present?m:{}));
        const copy=!present?lang("Not collected","本次未取得"):id==="tea"?lang("Tea gathering","待客与审美"):
          id==="print"?lang("Readers' contributions","公共读物与投稿"):lang("Time in the city","城市饮用习惯");
        b.box(0,.082,.018,1.27,.173,.05,"#735e45");
        b.box(0,.090,.047,1.21,.144,.012,present?"#e6dcc0":"#c6c5ae");
        print(b,title,0,.113,.055,1.14,.078,"#30473e",true);
        print(b,copy,0,.058,.055,1.05,.056,"#674e38",true);
      });
      place(s,card,x,0,.74);
      if(!present)continue;
      if(selected)place(s,riser,x,.138,.12);
      const angle=selected?view.rotation*Math.PI/180:0;
      if(id==="tea"){
        const sketch=HumanEnding.collectedSketch(m);
        if(sketch){
          const mount=meshFor("Mount for the cabinet tea sketch",b=>{
            for(const sign of [-1,1]){
              b.beam([sign*.36,0,-.015],[sign*.36,.61,-.18],.024,"#776246",8);
              b.beam([sign*.33,0,-.34],[sign*.36,.49,-.16],.021,"#674f38",8);
            }
            b.beam([-.46,.066,.015],[.46,.066,.015],.025,"#886a47",8);
          });
          place(s,mount,x,shelf,.12,angle);
          const sheet=meshFor("Cabinet tea sketch/"+m.salonSketch,b=>
            HumanSalon.art(b,m.salonSketch,{at:[-.05,.402,-.052],width:1.16,height:.68,tilt:.13,yaw:0,progress:1}));
          const start=s.vertexCount;
          place(s,sheet,x,shelf,.12,angle);
          const ct=Math.cos(.13);
          s.inkReceiver={start,end:s.vertexCount,normal:[Math.sin(angle)*ct,Math.sin(.13),Math.cos(angle)*ct]};
        }
        if(HumanEnding.collectedBowl(m)){
          const dx=sketch?.34:0,dz=sketch?.29:.09;
          const at=[x+Math.cos(angle)*dx+Math.sin(angle)*dz,shelf,.12-Math.sin(angle)*dx+Math.cos(angle)*dz];
          V2Tea.bowl(s,at,{liquid:0,scale:sketch?1.68:2.72,yaw:angle});
        }
      }else if(id==="print"){
        V2London.exhibit(s,m,{x,y:shelf,z:.12,scale:1.75,yaw:angle});
      }else{
        HumanCoffee.cityCup(s,m,{x,y:shelf,z:.12,scale:2.35,yaw:angle,exhibit:true});
      }
      const height=id==="tea" && HumanEnding.collectedSketch(m) ? .40:id==="print" ? .075:id==="city"&&m.cityUse!=="commute" ? .17:.14;
      targets["display:"+id]=[x,shelf+height,.18];
    }
    hotSpots.set(s,targets);
  }

  function extraction(s) {
    // A contemporary magnifier sits over the brewed liquor, outside the period dialogue.
    const cup = Field3DBench.infusionCup();
    const x = cup[0], y = cup[1]+.38, z = cup[2]+.09, radius = .195;
    loop(s,a=>[x+radius*Math.cos(a),y+radius*Math.sin(a),z],36,.011,brass);
    s.beam([x+.132,y-.136,z],[x+.32,.22,z],.021,"#926e46",9);
    s.cone(x+.32,.118,z,.028,.024,.19,brass,10);
    s.cone(x+.32,.023,z,.107,.087,.04,"#866a46",16);
    Field3DBench.molecule(s,x,y,z,.137,0);
    paper(s,.40,.57,.78,.26,lang("Caffeine in water","水相中的咖啡因"),{band:green,y:.018});
    paper(s,-.68,.59,1.18,.26,lang("Tea polyphenols · astringency","茶多酚 · 涩感"),{band:brass,y:.018});
  }
  function leafStudy(s, m, t) {
    rooms.set(s, "leaf");
    if (m.beat === "leafReveal") {
      s.ball(0.38, 1.06, -0.08, 0.055, 0.06, 0.04, "#f5dd86", 1);
      return;
    }
    const specimenScale = .195;
    const specimenPoint = p => [p[0]*specimenScale,.31+p[1]*specimenScale,p[2]*specimenScale];
    const parts=CaffeineSpecimen.parts(), cut=specimenPoint(parts.cut);
    place(s,parts.root,0,.31,0,0,specimenScale);
    const sprigRoot = specimenPoint([-0.43,-0.98,0.02]);
    const growth = meshFor("tea hedge at hand", b => {
      const branch = [[-0.19,-1.29,-0.1],[-0.27,-0.86,-0.06],[-0.15,-0.48,0.03],sprigRoot];
      line(b, branch, 0.029, "#736745", 8);
      for (let i = 0; i < 17; i++) {
        const a = 2.40 * i, h = -0.87 + (i % 6) * 0.113;
        const root = [-0.22, h, -0.038], dx = Math.cos(a), dz = Math.sin(a);
        const span = 0.25 + (i % 5) * 0.07;
        const end = [root[0] + dx * span, h + 0.23, root[2] + dz * span];
        b.beam(root,end,.012,"#786d46",6);
        for (let j = 1; j < 5; j++) {
          const q = j / 4;
          leaf(b,root[0]+dx*span*q, h+0.23*q, root[2]+dz*span*q,
            .21 + (j%3)*.042,.041+(j%2)*.013, a+(j%2?1:-1)*.86, j%2?"#446845":"#567a48");
        }
      }
      b.box(0,-1.36,0,22,.14,22,"#968769");
      // Terrace ridges and tea hedges encircle the clearing so the field
      // continues behind both pickers as the player orbits the shoot.
      for (let layer = 0; layer < 2; layer++) {
        const radius = 12.5 - 3.3 * layer;
        const crest = a => {
          const height = 0.58 + .60*Math.sin(3*a+.3) + .34*Math.sin(7*a) + .18*Math.cos(11*a);
          return [radius*Math.cos(a),height + (layer ? 0.10 : 1.18),radius*Math.sin(a)];
        };
        for (let j=0;j<80;j++) {
          const p = crest(j*TAU/80), q = crest((j+1)*TAU/80);
          rect(b,[p[0],-1.30,p[2]],[q[0],-1.30,q[2]],q,p,layer ? "#819779" : "#a7b4a2");
        }
      }
      const hedge = meshFor("trimmed rows of tea", m => {
        const leaves = ["#627f49","#728c52","#809758","#899e61"];
        for (let row=0; row<8; row++) {
          const axisZ = row >= 6, side = row%2 ? 1 : -1, rank = Math.floor(row/2);
          const count = axisZ ? 34 : 84, length = axisZ ? 3.7 : 9.0;
          const bend = u => .14*Math.sin(u*6.7+row*.46)+.047*Math.cos(13*u-row);
          const point = (u, h, width) => {
            const lengthwise = (u-.5)*length;
            const cross = side*(axisZ ? 2.8 : 2.45+rank*1.02)+bend(u)+width;
            return axisZ ? [cross,h,lengthwise] : [lengthwise,h,cross];
          };
          const widthAt = u => .27*Math.min(1,16*u,16*(1-u))*(1+.14*Math.sin(u*51+row));
          const heightAt = u => .46 + .055*Math.sin(u*28+row*.42)+.027*Math.cos(u*91+row);
          let prev;
          for (let j=0; j<=count; j++) {
            const u = j/count, w=widthAt(u), h=heightAt(u);
            const r = [[-.71,-1.235],[-1,-1.13],[-.90,-1.28+h*.77],[-.61,-1.28+h*.94],
              [-.12,-1.28+h],[.43,-1.28+h*.98],[.86,-1.28+h*.85],[1,-1.12],[.67,-1.235]]
              .map(([edge,y])=>point(u,y,w*edge));
            if (prev) for(let k=0;k<r.length-1;k++) {
              const tint = k<2 || k>6 ? "#51694a" : k===2 || k===6 ? "#647c4d" : leaves[(Math.floor(j/3)+k+row)%3];
              rect(m,prev[k],r[k],r[k+1],prev[k+1],tint);
            }
            prev=r;
          }
          for (let j=1; j<count*3; j++) {
            const u=j/(count*3), random=Math.sin(j*2.4+row*.5), ang=2.4*j+row*.7;
            const p = point(u,-1.28+heightAt(u)-Math.abs(random)*.031+.006,widthAt(u)*random*.76);
            const dx = .070*Math.cos(ang), dz=.070*Math.sin(ang);
            const left=[p[0]+.52*dx-.29*dz,p[1]+.018,p[2]+.52*dz+.29*dx];
            const right=[p[0]+.52*dx+.29*dz,p[1]+.018,p[2]+.52*dz-.29*dx];
            const tip=[p[0]+dx,p[1]+.030,p[2]+dz];
            m.tri(p,left,tip,leaves[j%4]); m.tri(p,tip,right,leaves[(j+1)%4]);
          }
        }
      });
      place(b,hedge,0,0,0);
      b.shadow(-.21,-1.291,.02,.43,.26,"#7f7759");
      for (let i = 0; i < 95; i++) {
        const x = -3.9 + (i*1.918)%8, z = -2.7 + (i*.937)%5.1;
        if (i%3 === 0) b.ball(x,-1.288,z,.034+(i%5)*.015,.013,.03,"#92876b",0);
        else b.tri([x-.014,-1.285,z],[x+.014,-1.285,z],[x+.019,-1.22+(i%5)*.015,z-.022],"#7b8658");
      }
    });
    place(s,growth,0,0,0);
    const basketX=.48, basketY=.006, basketZ=.22, size=.78;
    const basket=meshFor("basket with repaired bail and plaited lip", b=>{
      AtelierObjects.exhibit(b,"basket");
      // Each layer lies across the previous one; leave a shallow hollow for the new shoot.
      for(let j=0;j<62;j++){
        const a=j*2.39996, r=.055+(j%8)*.017;
        leaf(b,r*Math.cos(a),.131+(j%7)*.015,r*Math.sin(a),.122+(j%4)*.014,.034,
          a+2.17+(j%3)*.21,["#70824d","#81945e","#617749"][j%3]);
      }
    });
    place(s,basket,basketX,basketY,basketZ,0,size);
    const rim=[basketX,basketY+.345*size,basketZ+.01];
    const handle=[basketX+.034,basketY+.716*size,basketZ-.005];
    const mix=(a,b,u)=>a.map((v,i)=>lerp(v,b[i],u));
    const phase=m.workPhase??1, carrying=m.beat==="shootInHand", placed=m.beat==="harvest"||m.tenderTip;
    const observed=m.workFrom?.type==="shoot"?m.workFrom:null;
    const offset=m.carryOffset||[0,0,0];
    const lifted=[cut[0]+.095,cut[1]+.18,cut[2]+.107];
    const rest=[basketX-.115,basketY+.196,basketZ+.085];
    const ready=[cut[0]-.071,cut[1]+.045,cut[2]+.032];
    const unoccupied=[.13,.39,.16];
    const restPose = {object:cut,finger:ready,pitch:0,roll:0,closure:0};
    const pose = {...restPose};
    if(carrying){
      const approach=ease(phase/.22), close=ease((phase-.22)/.17);
      const raise=ease((phase-.39)/.61);
      const from=observed||restPose;
      pose.object=mix(from.object,lifted.map((v,i)=>v+offset[i]),raise);
      pose.roll=lerp(from.roll,-.31+offset[0]*.30,raise);
      pose.pitch=lerp(from.pitch,-.12+offset[1]*.34,raise);
      pose.finger=raise>0?pose.object:mix(from.finger,from.object,approach);
      pose.closure=lerp(from.closure,1,close);
    } else if(placed){
      const from=observed||{object:lifted,pitch:-.12,roll:-.31,closure:1};
      const carry=ease(phase/.55), lower=ease((phase-.55)/.25);
      const above=[rest[0],Math.max(from.object[1],rim[1]+.085),rest[2]];
      // Travel over the mouth first. Roll the leaf flat above the rim,
      // then lower the cutting onto the layer below it before opening the pads.
      pose.object=mix(mix(from.object,above,carry),rest,lower);
      pose.pitch=lerp(from.pitch,-1.39,carry);
      pose.roll=lerp(from.roll,0,carry);
      pose.closure=lerp(from.closure,0,ease((phase-.80)/.08));
      pose.finger=mix(pose.object,unoccupied,ease((phase-.88)/.12));
    } else if(m.leafFace==="old"){
      pose.finger=specimenPoint([-.57,-.03,.06]);
      pose.closure=.35;
    }
    const {object:pinch,roll,pitch,closure,finger}=pose;
    const cs=Math.cos(roll),sn=Math.sin(roll),cp=Math.cos(pitch),sp=Math.sin(pitch);
    for(let i=0;i<parts.tip.length;i+=6){
      const d=parts.tip,x=(d[i]-parts.cut[0])*specimenScale,y=(d[i+1]-parts.cut[1])*specimenScale;
      const up=sn*x+cs*y, depth=(d[i+2]-parts.cut[2])*specimenScale;
      s.data.push(pinch[0]+cs*x-sn*y,pinch[1]+cp*up-sp*depth,pinch[2]+sp*up+cp*depth,d[i+3],d[i+4],d[i+5]);
    }

    // Keep the same wrist on the shoot throughout. A continuous weight shift
    // across the bush brings the basket within reach without swapping arms.
    const loaded=Math.min(.39,Math.max(0,(rest[0]-cut[0])*.87));
    const firstStep=(lifted[0]-cut[0])*.87;
    const across=carrying?.5*ease((phase-.39)/.61):placed?.5+.5*ease(phase/.55):0;
    const footwork=KyotoSteps.walk(u=>{
      const advance=u<=.5?firstStep*(2*u):firstStep+(loaded-firstStep)*(2*u-1);
      return {x:-.39+advance,z:-.24,yaw:1+.15*advance};
    },across,2,spaces.leaf.size,{floorOffset:0});
    const picking=station(s,footwork.x,footwork.z,"#576c62","#a77d60",-1,"player",{
      ...footwork,fixed:true,lean:.24,gaze:pinch,
      reach:[{side:"right",point:finger,grip:"pluck",closure}],
    });
    perform(s,picking);
    const picker=station(s,.83,-.21,"#77876a","#b68867",1,"picker",{fixed:true});
    hand(s,handle,1,picker.coat,picker.skin,"hold",picker);
    hotSpots.set(s,{pinchTip:cut,takeShoot:cut,compareTip:cut,setSideBySide:specimenPoint([-1.04,.14,.10]),
      budGrip:pinch,placeBud:rim,carryBasket:handle,__carry:{type:"shoot",...pose}});
  }
  const roomEntry=KyotoSteps.path([[-2.03,.27],[-2.06,-.20],[-1.98,-.64],[-1.79,-.75],[-1.48,-.744],[-1.15,-.68]],
    (u,tangent)=>KyotoSteps.turn(tangent,.29,smoothPortion(u,.43,.95)));
  function teaRoom(s, m, t) {
    tabletop(s, "#98714f");
    backwall(s, "#b4ad92", "#684f3b", "#caceb0");
    const picked=Boolean(m.firstSeat), phase=picked?(m.workPhase??1):0;
    const clear=smoothPortion(phase,0,.22), walk=smoothPortion(phase,.16,.68);
    const sit=smoothPortion(phase,.69,.84), reach=smoothPortion(phase,.83,.93);
    const slide=smoothPortion(phase,.93,1), floor=spaces.teaRoom.floor,size=spaces.teaRoom.size;
    const boxX=-1.81-1.04*clear, boxZ=-.28+.02*clear;
    s.box(boxX, floor+.24, boxZ,.65,.48,.39,"#94734f");
    s.box(boxX, floor+.49, boxZ,.69,.046,.43,"#b39569");
    for(const off of [-.21,.21])s.box(boxX+off,floor+.25,boxZ+.205,.055,.47,.027,"#655943");

    // The doorway pause, six footsteps and sit all share one floor. The
    // stool is already under the guest when their weight reaches it.
    const stance=KyotoSteps.walk(roomEntry,walk,8,size,{floorOffset:0});
    const hips=lowerToStool(stance,sit,.29,size,.40);
    const endSeat=lowerToStool(KyotoSteps.walk(roomEntry,1,8,size,{floorOffset:0}),1,.29,size,.40);
    const seatMesh=meshFor("tea-room doorway stool",b=>{
      b.box(0,.459,0,.350,.060,.284,"#a68962");
      for(const dx of [-.126,.126])for(const dz of [-.091,.091])
        b.beam([dx*1.12,.012,dz*1.10],[dx,.431,dz],.026,"#816449",8);
      for(const dx of [-.126,.126])b.beam([dx*1.08,.16,-.098],[dx*1.08,.16,.098],.015,"#8b7052",6);
    });
    place(s,seatMesh,endSeat.x+.052,floor,endSeat.z-.027,.29,size);
    const basket=[-1.02+.11*slide,.002,-.397];
    // Keep the red-stitched bale and its arched handle on the same rigid mesh.
    const leaves=meshFor("tea-room red-stitched harvest basket",b=>{
      AtelierObjects.exhibit(b,"basket");
      for(let j=0;j<5;j++)b.beam([j*.011-.012,.702,.009],[j*.011-.008,.728,-.007],.005,"#9a5545",6);
    });
    place(s,leaves,...basket,0,.50);
    const bale=[basket[0]+.017,basket[1]+.358,basket[2]-.0025];
    const lid=[-1.37+(m.firstSeat==="pot"?.17*slide:0),.037,-.383];
    s.cone(lid[0],lid[1]-.020,lid[2],.081,.049,.025,"#a3a58d",24);
    s.ball(lid[0],lid[1]+.011,lid[2],.019,.023,.019,"#867a61",1);
    const handTo=m.firstSeat==="pot"?[lid[0]-.036,.041,lid[2]]:bale;
    const porter=station(s,hips.x,hips.z,"#627568","#c49370",-1,"porter",
      {...hips,yaw:stance.yaw,useExistingSeat:true,lean:.07+.18*reach,gaze:picked?handTo:[-1.22,.42,-.45]});
    if(reach>0){
      const rest=[porter.x+.017,.03,porter.z+.36], point=rest.map((v,i)=>v+(handTo[i]-v)*reach);
      porter.reach=[m.firstSeat==="pot"?{side:"left",point,grip:"pinch",closure:.56*reach}:
        {side:"left",point,grip:"teapotHandle",axis:[1,0,0],diameter:.024,palm:[0,-1,0],closure:reach}];
    }
    perform(s,porter);
    const handle=teaKettle(s,.36,-.16,m.kettleSteady?0:.18);
    const merchant=station(s,.82,-.79,"#7e634c","#c19974",1,"merchant",
      {fixed:true,yaw:-.52,lean:.19,gaze:handle,reach:[{side:"left",point:handle,grip:"hold"}]});
    perform(s,merchant);
    hotSpots.set(s,{passBasket:bale,catchLid:lid,clearStool:[boxX,floor+.49,boxZ],steadyKettle:handle});
    if (typeof AtelierObjects !== "undefined") {
      AtelierObjects.teacup(s, {x:-0.54,y:.012,z:.02,radius:.126,height:.124,kind:"porcelain",
        handle:false,saucer:false,liquid:.76,glaze:"#e2e2cb",line:"#77908b"});
    } else ceramicBowl(s,-0.54,.02,true);

  }
  function coffeeCherry(s, m, t) {
    tabletop(s, "#9c795a");
    s.ball(1.02, 0.42, 0, 0.44, 0.48, 0.39, "#a34738", 2);
    s.ball(0.79, 0.4, 0.22, 0.33, 0.36, 0.24, "#e6bd92", 2);
    s.ball(0.77, 0.41, 0.34, 0.21, 0.3, 0.13, "#bdbb87", 2);
    s.beam([0.78, 0.2, 0.42], [0.78, 0.64, 0.42], 0.018, "#897863", 6);
    s.beam([1, 0.8, -0.02], [1.14, 1.04, -0.11], 0.035, "#6a7450", 7);
    s.ball(1.38, 1.02, -0.12, 0.32, 0.075, 0.15, "#617d57", 1);
    Field3DBench.molecule(s, -0.66, 0.92, 0, 0.56, 0);
    paper(s, 0.08, 0.53, 0.97, 0.39, lang("Coffee seed", "咖啡种子"));
  }
  const cityKit={meshFor,place,station,perform,paper,print,lang,line,loop,rect,workSeat,openBack,hotSpots};
  function cityRoom(s,m) {
    HumanCoffeeRooms.draw(s,m,rooms.get(s),cityKit);
  }
  function londonCoffee(s,m,t){
    if(m.wide)V2London.wide(s,m,t,cityKit);
    else V2London.draw(s,m,t,cityKit);
  }
  function salon(s,m,t) {
    hotSpots.set(s,HumanSalon.render(s,m,t,{model:meshFor,place,actor:perform}));
  }
  const scenes = {
    salon,londonCoffee,
    vienna:cityRoom,milan:cityRoom,seattle:cityRoom,
    teaRoom,
    coffeeCherry,
    london,
    dock,
    customs,
    hall,
    aftermath,
    canton,
    assam,
    kyoto,
    cafe,
    office,
    origin,
    family,
    pharmacy,
    cabinet,
  };
  const angles = {
    salon: [[-.42,1.54,2.47],[.43,.135,-.084],40],
    vienna:[[2.63,2.10,2.24],[-.20,.23,.03],46],
    milan:[[-1.92,1.54,2.72],[-.08,.30,-.11],44],
    seattle:[[-2.06,1.68,2.71],[-.15,.24,-.01],46],
    teaRoom: [[0.62, 1.48, 2.99], [-0.06, 0.23, -0.13], 41],
    coffeeCherry: [[0, 1.68, 4.0], [0, 0.65, 0], 36],
    london: [[0.54, 2.16, 4.24], [0, 0.25, -0.18], 41],
    dock: [[.54,1.57,3.31], [-.15,.56,-.29], 43],
    customs: [[1.52,1.77,2.17],[-.30,.36,.04],44],
    hall: [[0.34, 2.28, 4.02], [0, 0.37, -0.22], 42],
    aftermath: [[0.12, 3.57, 3.24], [0, 0.03, 0], 42],
    canton: [[0.3, 3.2, 4.15], [0, 0.26, 0], 41],
    assam: [[0.58, 2.42, 3.76], [0, 0.34, 0], 42],
    kyoto: [[.59, 1.41, 3.58], [-.10, .38, -.24], 45],
    cafe: [[0.28, 2.08, 3.76], [0, 0.22, -0.1], 41],
    office: [[0.43, 2.19, 4.03], [0, 0.29, -0.16], 42],
    origin: [[0.27, 1.33, 2.9], [-0.17, 0.26, -0.18], 41],
    family: [[0.23, 1.99, 3.58], [0, 0.38, 0.09], 40],
    pharmacy: [[0.25, 2.83, 3.73], [0, 0.28, -0.09], 41],
    cabinet: [[0.2, 2.12, 4.55], [0, 0.37, -0.13], 40],
  };
  function draw(s, scene, marks = {}, t = 0) {
    if (scenes[scene]) {
      rooms.set(s, scene);
      const detail=s.rosterDetail;
      if(marks?.senchaPrepBackdrop)s.rosterDetail="walk";
      try{scenes[scene](s,marks||{},Number(t)||0);}
      finally{s.rosterDetail=detail;}
    }
  }
  function camera(scene,marks) {
    const [eye, target, fov] = angles[scene] || angles.london;
    if(scene==="kyoto" && marks?.beat==="kyotoSecond" && marks.workKind==="kyotoGuestSeat"){
      // Pass the camera toward the lifting hand as the bowl is put down,
      // then open the aisle in time to see the next guest walk in and sit.
      const q=marks.workPhase, side=smoothPortion(q,.035,.375)*(1-smoothPortion(q,.485,.79));
      const blend=(from,to)=>from.map((v,i)=>v+(to[i]-v)*side);
      return {eye:blend(eye,[-2.01,1.40,2.12]),target:blend(target,[.20,.42,.32]),fov:fov-side};
    }
    return { eye: [...eye], target: [...target], fov };
  }
  function actorTarget(a) {
    const k = Field3DCast.landmarks(a);
    return k.head.map((v,i) => .45*v + .55*(k.shoulder.left[i] + k.shoulder.right[i])/2);
  }
  function targets(s) { return hotSpots.get(s) || {}; }
  function roster(s) {
    return (occupied.get(s) || []).map(({id,x,y,z,yaw,seated}) => ({id,x,y,z,yaw,seated:!!seated}));
  }
  const floorLevel = scene => spaces[scene]?.floor;
  return { draw, camera, londonView:marks=>LondonService.view(marks), inspectLondon, leafStudy, extraction, floorLevel, floorY: floorLevel, roster, targets, inspectCustoms: marks => customs(new Expedition3D.Mesh(),{ ...marks,inspectContact:true }) };
})();
