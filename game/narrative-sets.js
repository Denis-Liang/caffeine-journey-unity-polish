"use strict";

// Hand-modelled stage sets. Local coordinates use the walker's ground plane;
// the working surface takes the rear of the set and leaves a clear centre aisle.
const NarrativeSets = (() => {
  const rafters = "#624939";
  const joinery = "#785842";
  const paper = "#e8dbb6";
  const brass = "#b39459";

  function quad(m, a, b, c, d, colour) {
    m.tri(a, b, c, colour);
    m.tri(a, c, d, colour);
  }

  function planks(m, colours, front = 16, back = -1) {
    m.box(12, -0.32, (front + back) / 2, 27, 0.6, front - back, colours[0]);
    // Flush boards with alternating butt joints. A single top face per board
    // keeps the floor affordable on the software renderer.
    for (let row = 0, z = back; z < front; z += 0.65, row++) {
      for (let x = -2 - (row % 2) * 2.7, i = 0; x < 26; x += 5.4, i++) {
        const left = Math.max(-1.5, x),
          right = Math.min(25.5, x + 5.36);
        if (right <= left) continue;
        quad(
          m,
          [left, -0.009, z],
          [left, -0.009, z + 0.62],
          [right, -0.009, z + 0.62],
          [right, -0.009, z],
          colours[(row * 3 + i) % colours.length],
        );
      }
    }
  }

  function windowFrame(m, x, y, z, w, h, glass, trim, columns = 3, rows = 3) {
    m.box(x, y, z, w + 0.13, h + 0.14, 0.16, trim);
    m.box(x, y, z + 0.1, w, h, 0.06, glass);
    for (let i = 1; i < columns; i++) m.box(x - w / 2 + (i * w) / columns, y, z + 0.15, 0.045, h, 0.05, trim);
    for (let i = 1; i < rows; i++) m.box(x, y - h / 2 + (i * h) / rows, z + 0.15, w, 0.044, 0.05, trim);
    m.box(x, y - h / 2 - 0.12, z + 0.11, w + 0.38, 0.14, 0.42, trim);
  }

  function table(m, x, z, w = 3.4, depth = 1.35, height = 1.12, wood = joinery) {
    for (const side of [-1, 1])
      for (const end of [-1, 1])
        m.box(x + side * (w / 2 - 0.16), height / 2, z + end * (depth / 2 - 0.15), 0.16, height, 0.16, wood);
    m.box(x, height - 0.16, z, w - 0.18, 0.25, depth - 0.19, wood);
    m.box(x, height, z, w, 0.13, depth, wood);
  }

  function bench(m, x, z, w, wood, back = true) {
    for (const side of [-1, 1]) {
      m.box(x + side * (w / 2 - 0.22), 0.24, z, 0.15, 0.48, 0.5, wood);
      if (back) m.box(x + side * (w / 2 - 0.14), 0.75, z - 0.27, 0.11, 0.92, 0.12, wood);
    }
    m.box(x, 0.49, z, w, 0.115, 0.66, wood);
    if (back) m.box(x, 0.95, z - 0.27, w, 0.52, 0.12, wood);
  }

  function sheet(m, x, y, z, colour = paper, yaw = 0, sealed = false) {
    const co = Math.cos(yaw),
      si = Math.sin(yaw);
    const at = (dx, dz) => [x + dx * co + dz * si, z - dx * si + dz * co];
    m.box(x, y + 0.018, z, 0.46, 0.028, 0.65, colour, yaw);
    for (let i = 0; i < 3; i++) {
      const [lx, lz] = at(-0.02, -0.17 + i * 0.085);
      m.box(lx, y + 0.034, lz, 0.31 - (i % 2) * 0.054, 0.009, 0.016, "#92836b", yaw);
    }
    if (sealed) {
      const [sx, sz] = at(0.13, 0.2);
      m.cone(sx, y + 0.047, sz, 0.055, 0.061, 0.03, "#934e3a", 8);
    }
  }

  function barrel(m, x, z, r = 0.58) {
    const h = r * 2.5;
    m.cone(x, h * 0.25, z, r * 0.82, r, h * 0.48, "#88694b", 12);
    m.cone(x, h * 0.73, z, r, r * 0.83, h * 0.51, "#97734d", 12);
    for (const y of [0.17, 0.49, 0.82]) {
      const radius = r * (y === 0.49 ? 1.015 : 0.93);
      m.cone(x, h * y, z, radius, radius, 0.075, "#454b47", 12);
    }
    m.cone(x, h * 0.992, z, r * 0.78, r * 0.8, 0.041, "#ad8960", 12);
    m.box(x, h * 1.011, z, r * 1.35, 0.024, 0.034, "#6b513e", 0.42);
  }

  function crate(m, x, y, z, w = 1.32, h = 0.88, d = 0.96) {
    m.box(x, y + h / 2, z, w, h, d, "#a27d52");
    for (const edge of [-1, 1]) {
      m.box(x + edge * w * 0.34, y + h / 2, z, 0.1, h + 0.04, d + 0.045, "#715a40");
      m.box(x, y + h / 2, z + edge * d * 0.51, w, 0.1, 0.05, "#be9c64");
    }
    m.box(x, y + h * 0.77, z + d * 0.516, w * 0.38, 0.16, 0.017, paper);
  }

  function lantern(m, x, y, z, lit = true) {
    m.box(x, y, z, 0.28, 0.4, 0.25, lit ? "#ffcb78" : "#b8aa88");
    for (const k of [-1, 1])
      for (const j of [-1, 1]) m.box(x + k * 0.145, y, z + j * 0.132, 0.033, 0.45, 0.031, "#4d4132");
    m.cone(x, y + 0.28, z, 0.247, 0.07, 0.15, rafters, 4, Math.PI / 4);
    m.box(x, y - 0.24, z, 0.33, 0.07, 0.3, rafters);
    m.beam([x, y + 0.35, z], [x, y + 0.5, z], 0.023, rafters, 5);
  }

  function rope(m, a, b, sag, colour = "#8d7856", radius = 0.032, steps = 7) {
    let last = a;
    for (let i = 1; i <= steps; i++) {
      const t = i / steps;
      const next = [
        a[0] + (b[0] - a[0]) * t,
        a[1] + (b[1] - a[1]) * t - 4 * sag * t * (1 - t),
        a[2] + (b[2] - a[2]) * t,
      ];
      m.beam(last, next, radius, colour, 5);
      last = next;
    }
  }

  function ropeCoil(m, x, z) {
    let last;
    for (let i = 0; i <= 35; i++) {
      const a = i * 0.5,
        r = 0.15 + 0.011 * i;
      const next = [x + r * Math.cos(a), 0.052, z + r * 0.7 * Math.sin(a)];
      if (last) m.beam(last, next, 0.039, "#aa9268", 5);
      last = next;
    }
  }

  function wharfShip(m, night) {
    // Sectional hull with a blunt stern, hollowed deck and tapered bow.
    const stations = [
      [-0.7, 0.72, 1.26],
      [0.6, 1.26, 1.24],
      [3.2, 1.57, 0.99],
      [8.7, 1.65, 0.96],
      [12.5, 1.51, 1.0],
      [15.4, 1.09, 1.31],
      [17.5, 0.09, 1.69],
    ];
    const cz = -2.3;
    const edge = (i, side, tier) => {
      const [x, w, y] = stations[i];
      return [x, y + [0, -0.32, -1.05, -1.58][tier], cz + side * w * [1, 1.02, 0.78, 0.34][tier]];
    };
    for (let i = 0; i < stations.length - 1; i++) {
      for (const side of [-1, 1])
        for (let k = 0; k < 3; k++)
          quad(
            m,
            edge(i, side, k),
            edge(i + 1, side, k),
            edge(i + 1, side, k + 1),
            edge(i, side, k + 1),
            ["#594238", "#a78755", "#665545"][k],
          );
      quad(m, edge(i, -1, 0), edge(i, 1, 0), edge(i + 1, 1, 0), edge(i + 1, -1, 0), "#a4835e");
      for (const side of [-1, 1]) m.beam(edge(i, side, 0), edge(i + 1, side, 0), 0.09, "#dab779", 5);
    }
    const rear = stations[0];
    m.box(rear[0], 0.52, cz, 0.17, 1.4, 2 * rear[1], "#6c5040");
    // Furled canvas, footropes, shrouds and spars signal a merchant vessel
    // still alongside. The sealed hatch and rig stay in place during the day.
    for (const [x, height] of [
      [3, 6.1],
      [9.0, 7.25],
      [13.8, 5.25],
    ]) {
      m.cone(x, (height + 1) / 2, cz, 0.115, 0.054, height - 1, "#6c523b", 8);
      for (const [y, width] of [
        [height * 0.68, 3.3],
        [height * 0.89, 2.5],
      ]) {
        m.beam([x - width / 2, y, cz - 0.28], [x + width / 2, y, cz + 0.28], 0.065, rafters, 6);
        for (let j = 0; j < 6; j++) {
          const q = j / 5 - 0.5;
          m.ball(x + width * q * 0.9, y - 0.11, cz + q * 0.55, 0.3, 0.12, 0.13, night ? "#aaa99a" : "#d0c6a8", 0);
        }
      }
      for (const s of [-1, 1])
        for (const dx of [-0.65, 0.65])
          rope(m, [x + dx, 1.17, cz + s * 1.3], [x, height * 0.89, cz], 0.05, "#5a5348", 0.022, 5);
    }
    for (const [a, b] of [
      [
        [-0.6, 1.75, cz],
        [3, 6.1, cz],
      ],
      [
        [3, 6.1, cz],
        [9, 7.25, cz],
      ],
      [
        [9, 7.25, cz],
        [13.8, 5.25, cz],
      ],
      [
        [13.8, 5.25, cz],
        [18.8, 2.4, cz],
      ],
    ])
      rope(m, a, b, 0.32, "#5d5749", 0.026);
    m.beam([15.0, 1.04, cz], [19.2, 2.51, cz], 0.08, rafters, 7);
    m.box(6.1, 1.07, cz, 2.05, 0.2, 1.58, "#584c3b");
    for (const x of [5.5, 6.7]) m.box(x, 1.2, cz, 0.11, 0.065, 1.62, "#aba291");
    m.box(0.48, 1.74, cz, 1.62, 1.0, 1.66, "#695548");
    m.box(0.48, 2.27, cz, 1.8, 0.14, 1.85, "#9a7c54");
  }

  function distantShore(m, night, dawn) {
    const silhouette = night ? "#344957" : dawn ? "#957969" : "#8c8e81";
    m.box(12, -0.64, -16, 78, 1.2, 5, night ? "#34424e" : "#808a82");
    for (let i = 0; i < 14; i++) {
      const x = -19 + i * 4.8,
        h = 1.3 + ((i * 9) % 7) * 0.3,
        w = 2.7 + (i % 4) * 0.35;
      m.box(x, h / 2 - 0.18, -14, w, h, 1.5, silhouette);
      const base = h - 0.18,
        ridge = base + 0.72;
      m.tri([x - w * 0.53, base, -13.2], [x, ridge, -13.2], [x + w * 0.53, base, -13.2], silhouette);
      if (i % 3 === 0) m.box(x + 0.75, h + 0.3, -14, 0.31, 1.2, 0.38, silhouette);
      if (i % 3 === 1 && night) m.box(x, h * 0.63, -13.22, 0.29, 0.34, 0.055, "#d9ad6f");
    }
  }

  function dock(m, context) {
    const { night, dawn } = context;
    const water = night ? "#34525e" : dawn ? "#6c878d" : "#63878b";
    m.box(12, -0.78, -5, 87, 0.24, 34, water);
    distantShore(m, night, dawn);
    for (let i = 0; i < 62; i++) {
      const x = -14 + ((i * 47) % 84) * 0.6,
        z = -12 + ((i * 59) % 54) * 0.24;
      m.box(x, -0.644, z, 0.45 + (i % 5) * 0.26, 0.009, 0.075, night ? "#70848b" : "#a2b3aa", 0.04 * ((i % 4) - 2));
    }
    planks(
      m,
      night ? ["#5e5c57", "#68645a", "#625f57", "#76695a"] : ["#9b8469", "#a48a6c", "#97836b", "#a79170"],
      16,
      2.18,
    );
    m.box(12, -0.5, 2.13, 27, 1, 0.25, "#665a49");
    for (const x of [0, 5, 11, 17, 23]) {
      m.cone(x, 0.11, 2.3, 0.19, 0.16, 1.55, "#645945", 9);
      m.cone(x, 0.66, 2.3, 0.195, 0.19, 0.11, "#4c5150", 9);
    }
    wharfShip(m, night);
    rope(m, [17.15, 1.47, -2.32], [17, 0.48, 2.3], 0.23, "#927d5e", 0.06);
    rope(m, [0.47, 1.17, -1.15], [0, 0.5, 2.3], 0.27, "#7d6b50", 0.06);
    ropeCoil(m, 15.2, 3.3);
    for (const [x, z] of [
      [1.3, 4.3],
      [2.6, 4.4],
      [22.3, 3.6],
    ])
      barrel(m, x, z);
    for (const [x, y, z] of [
      [20, 0, 3.5],
      [21.36, 0, 3.47],
      [20.6, 0.88, 3.48],
      [4, 0, 3.88],
    ])
      crate(m, x, y, z);
    for (const x of [3.5, 19.2]) {
      m.box(x, 1.57, 2.64, 0.15, 3.14, 0.15, rafters);
      m.box(x + 0.23, 3.08, 2.64, 0.58, 0.12, 0.15, rafters);
      lantern(m, x + 0.47, 2.51, 2.64, night || dawn);
    }
    if (night || dawn) {
      // Broken chest slats and patches of leaves in the water remain visible
      // to the waterfront witness that night and to the visitor next morning.
      for (let i = 0; i < 13; i++) {
        const x = 15.8 + ((i * 3) % 11) * 0.63,
          z = -2.5 + ((i * 7) % 9) * 0.38;
        m.shadow(x, -0.61, z, 0.3 + (i % 3) * 0.09, 0.16, night ? "#525649" : "#657651");
        if (i % 4 === 0) m.box(x, -0.58, z, 0.9, 0.045, 0.14, "#ac8a5d", i * 0.43);
      }
    }
  }

  function customs(m) {
    planks(m, ["#877461", "#988169", "#8f7861", "#9e876f"]);
    m.box(12, 2.8, 0.2, 27, 5.65, 0.36, "#bac0ad");
    m.box(12, 0.74, 0.42, 27, 1.5, 0.18, "#5e7368");
    m.box(12, 1.5, 0.47, 27, 0.13, 0.24, "#4d655c");
    for (const x of [2.3, 21.6]) windowFrame(m, x, 3.18, 0.43, 2.37, 2.71, "#c8d9d0", "#6d7363");
    for (const x of [6.4, 17.8]) {
      m.box(x, 1.94, 0.72, 2.05, 3.82, 0.56, "#645340");
      for (let i = 0; i < 5; i++)
        for (let j = 0; j < 2; j++) {
          const dx = x + (j - 0.5) * 0.88,
            y = 0.4 + i * 0.72;
          m.box(dx, y, 1.05, 0.78, 0.58, 0.15, ["#826a4c", "#8c7453", "#967e5c"][(i + j) % 3]);
          m.box(dx, y + 0.06, 1.141, 0.22, 0.105, 0.034, paper);
          m.box(dx, y - 0.08, 1.153, 0.19, 0.045, 0.05, brass);
        }
    }
    // Deep counter between traveler and clerk, receiving slot interrupted
    // at the centre so the request can visibly pass across.
    m.box(12, 0.61, 4.2, 7.8, 1.21, 1.18, rafters);
    for (let i = 0; i < 6; i++) m.box(8.81 + i * 1.27, 0.59, 4.83, 1.14, 0.9, 0.085, "#947655");
    m.box(12, 1.26, 4.25, 8.02, 0.16, 1.55, "#916941");
    for (const x of [8.2, 10.56, 13.44, 15.8]) m.box(x, 2.43, 3.94, 0.15, 2.26, 0.16, rafters);
    m.box(12, 3.6, 3.94, 7.81, 0.19, 0.23, rafters);
    for (const x of [9.38, 14.62]) windowFrame(m, x, 2.52, 3.91, 2.13, 1.98, "#97aaa2", "#806745", 4, 3);
    m.box(12, 3.32, 3.94, 2.72, 0.34, 0.14, "#c5c5ac");
    sheet(m, 11.57, 1.35, 4.55, paper, -0.15);
    sheet(m, 12.15, 1.37, 4.58, "#c9c4a7", 0.17);
    m.cone(13.1, 1.4, 4.48, 0.12, 0.12, 0.16, "#4c4236", 8);
    m.cone(13.1, 1.57, 4.48, 0.065, 0.09, 0.23, "#8e603e", 8);
    lantern(m, 10.3, 3.13, 4.48);
    bench(m, 4.5, 5.3, 3.3, "#76634c");
    table(m, 20.6, 4.5, 2.71, 1.22);
    for (let i = 0; i < 4; i++) sheet(m, 20.56 + i * 0.036, 1.2 + i * 0.035, 4.4, paper, i * 0.057);
  }

  function hall(m, { night, dawn }) {
    planks(m, ["#987f61", "#a08867", "#99836a", "#a79373"]);
    const cream = night ? "#b9af92" : "#dbd1b3",
      wood = "#796047",
      creamTrim = "#ede0bf";
    m.box(12, 3.04, 0.12, 27, 6.15, 0.38, cream);
    m.box(12, 0.69, 0.36, 27, 1.39, 0.2, wood);
    m.box(12, 1.38, 0.45, 27, 0.15, 0.26, "#a78861");
    for (const x of [2.0, 6.7, 17.3, 22.0])
      windowFrame(m, x, 3.61, 0.37, 2.6, 3.18, night ? "#778083" : dawn ? "#dcbd91" : "#cad4bf", creamTrim, 3, 4);
    // Raised pulpit, canopy and balcony ends frame an open central aisle.
    m.box(12, 0.22, 1.86, 4.2, 0.44, 2.35, "#a7885f");
    m.box(12, 0.1, 3.3, 3.19, 0.2, 0.65, "#b69a70");
    m.box(12, 0.95, 2.12, 2.14, 1.05, 0.86, wood);
    m.box(12, 1.55, 2.12, 2.37, 0.16, 1.04, "#c2a476");
    m.box(12, 3.57, 1.65, 3.06, 0.2, 2.01, wood);
    m.cone(12, 3.78, 1.65, 1.58, 0.42, 0.31, "#b9a072", 6);
    for (const x of [10.92, 13.08]) m.box(x, 2.21, 1.03, 0.12, 2.6, 0.12, wood);
    for (const x of [4.4, 19.6]) {
      m.box(x, 3.81, 1.85, 5.8, 0.2, 2.5, wood);
      m.box(x, 4.04, 3.05, 5.8, 0.43, 0.19, "#baa582");
      for (let i = 0; i < 5; i++) m.box(x - 2.23 + i * 1.11, 4.08, 3.16, 0.89, 0.26, 0.05, wood);
      for (const offset of [-2.46, 2.46]) m.box(x + offset, 1.86, 2.89, 0.23, 3.72, 0.23, creamTrim);
    }
    for (const x of [4.0, 20.1]) for (const z of [4.65, 6.25, 7.85]) bench(m, x, z, 4.35, wood);
    // A diagonal wash across the floor anchors the winter light direction.
    if (!night)
      for (const x of [3.6, 19.4]) {
        for (let r = 0; r < 3; r++)
          for (let c = 0; c < 2; c++) {
            const px = x + c * 0.65 + r * 0.16,
              pz = 8.6 + r * 0.48;
            quad(
              m,
              [px, 0.009, pz],
              [px + 0.53, 0.009, pz],
              [px + 0.69, 0.009, pz + 0.4],
              [px + 0.16, 0.009, pz + 0.4],
              dawn ? "#c8aa7b" : "#c7ad82",
            );
          }
      }
    for (const x of [8.4, 15.7]) lantern(m, x, 2.15, 1.17, true);
  }

  function chineseRoof(m, x, z, w, d, h, rise, colour) {
    // The ridge overhangs a shallow middle slope; the lifted eaves
    // turn up at both ends. Four bays show the roof line in profile.
    for (const side of [-1, 1])
      for (let i = 0; i < 6; i++) {
        const roofPoint = (n, k) => {
          const dx = (n / 6 - 0.5) * w,
            lift = Math.pow(Math.abs(dx) / (w / 2), 3) * 0.39;
          return [x + dx, h + rise * (1 - k) + lift * k, z + side * d * 0.5 * k];
        };
        const a = roofPoint(i, 0),
          b = roofPoint(i + 1, 0),
          c = roofPoint(i + 1, 1),
          e = roofPoint(i, 1);
        quad(m, a, b, c, e, colour);
        m.beam(e, c, 0.076, "#a6a391", 5);
        for (const k of [0.34, 0.68]) m.beam(roofPoint(i, k), roofPoint(i + 1, k), 0.039, "#78847a", 5);
      }
    m.beam([x - w * 0.55, h + rise, z], [x + w * 0.55, h + rise, z], 0.096, "#839084", 6);
  }

  function sampan(m, x, z) {
    for (const side of [-1, 1]) {
      const a = [x - 2.34, 0.57, z],
        b = [x - 1.3, 0.11, z + side * 0.6],
        c = [x + 1.4, 0.1, z + side * 0.59],
        d = [x + 2.63, 0.44, z];
      quad(m, a, b, c, d, "#977553");
      for (const [p, q] of [
        [a, b],
        [b, c],
        [c, d],
      ])
        m.beam(p, q, 0.1, "#c2a67b", 5);
    }
    for (const dx of [-0.63, 0.6]) m.box(x + dx, 0.13, z, 0.22, 0.09, 1.04, joinery);
    for (let i = 0; i < 6; i++) {
      const a = (Math.PI * i) / 6,
        b = (Math.PI * (i + 1)) / 6;
      const at = (dx, ang) => [x + dx, 0.17 + 0.81 * Math.sin(ang), z + 0.63 * Math.cos(ang)];
      quad(m, at(-0.81, a), at(0.91, a), at(0.91, b), at(-0.81, b), ["#c1a573", "#b39a6b"][i % 2]);
    }
  }

  function countingDesk(m, x, z) {
    table(m, x, z, 5.25, 1.6, 1.12, "#79523c");
    const top = 1.196;
    sheet(m, x - 0.94, top, z, paper, -0.13, true);
    sheet(m, x - 0.3, top, z + 0.1, "#d1c6a7", 0.24);
    m.box(x + 1.05, top + 0.021, z, 0.97, 0.064, 0.65, rafters);
    m.box(x + 1.05, top + 0.062, z, 0.84, 0.026, 0.54, "#d0ac73");
    for (let i = 0; i < 6; i++) {
      const px = x + 0.72 + i * 0.13;
      m.beam([px, top + 0.09, z - 0.23], [px, top + 0.09, z + 0.23], 0.013, "#665640", 4);
      for (let b = 0; b < 3; b++)
        m.ball(px, top + 0.092, z - 0.14 + b * 0.078 + (i % 4) * 0.033, 0.045, 0.038, 0.036, "#5a4936", 0);
    }
    m.box(x + 1.05, top + 0.089, z - 0.02, 0.89, 0.039, 0.049, rafters);
  }

  function canton(m) {
    m.box(12, -0.76, -8, 64, 0.4, 18, "#748e85");
    planks(m, ["#ad8e6b", "#b79b76", "#aa8b68", "#b29772"], 16, 0.9);
    m.box(12, -0.4, 0.76, 27, 0.72, 0.29, "#746755");
    // A river view divides the counting ledge and the letter writer's table.
    sampan(m, 12, -4.15);
    sampan(m, 18.6, -8.3);
    for (const x of [-1, 5.2, 18.8, 25.0]) {
      m.box(x, 2.18, 1.3, 0.27, 4.36, 0.28, "#754d3b");
      m.box(x, 0.16, 1.3, 0.54, 0.32, 0.51, "#8a8b78");
    }
    for (const x of [2.07, 21.88]) {
      m.box(x, 2.05, 0.97, 5.65, 4.11, 0.23, "#c4b99d");
      windowFrame(m, x, 2.66, 1.13, 3.99, 1.84, "#9fae9a", "#6f5744", 7, 3);
      chineseRoof(m, x, 1.09, 7.17, 3.06, 4.16, 0.84, "#69786e");
    }
    m.box(12, 4.19, 1.23, 26, 0.23, 0.3, "#7d583d");
    for (const x of [1.89, 22.24]) {
      m.beam([x, 4.1, 1.63], [x, 3.72, 1.63], 0.035, rafters, 5);
      m.ball(x, 3.42, 1.63, 0.31, 0.4, 0.29, "#a34e3b", 1);
      m.cone(x, 3.08, 1.63, 0.19, 0.19, 0.1, "#ba915a", 8);
    }
    countingDesk(m, 6.5, 4.17);
    table(m, 18.35, 4.17, 3.2, 1.31, 1.07, "#8b6042");
    sheet(m, 18.14, 1.15, 4.28, paper, -0.12);
    m.box(18.85, 1.22, 4.0, 0.34, 0.13, 0.26, "#464842");
    m.beam([18.6, 1.16, 4.41], [18.95, 1.18, 4.18], 0.022, "#6d5439", 5);
    for (let i = 0; i < 3; i++) crate(m, 1.0 + i * 0.99, 0, 4.13, 1.0, 0.8, 0.83);
    m.box(12, 0.05, 1.12, 10, 0.1, 0.13, "#d3bea0");
  }

  function teaTree(m, x, z, size, tint) {
    const root = [x, 0.06, z];
    m.beam(root, [x + 0.12 * size, 1.08 * size, z], 0.12 * size, "#755a3f", 6);
    for (let i = 0; i < 5; i++) {
      const ang = 1.22 * i + 0.31,
        spread = (0.51 + 0.08 * (i % 2)) * size;
      const end = [x + Math.cos(ang) * spread, (1.14 + 0.16 * (i % 3)) * size, z + Math.sin(ang) * spread];
      m.beam([x + 0.08 * size, 0.7 * size, z], end, 0.06 * size, "#866849", 5);
      m.ball(end[0], end[1] + 0.11 * size, end[2], 0.52 * size, 0.24 * size, 0.49 * size, tint[i % tint.length], 0);
    }
  }

  function assam(m) {
    m.box(12, -0.37, 6, 34, 0.68, 22, "#a19869");
    // Folded ridges and converging tea rows make the trial field legible.
    for (let i = 0; i < 9; i++) {
      const x = -11 + i * 5.5,
        h = 2.3 + ((i * 7) % 5) * 0.65;
      m.tri([x - 5.0, -0.28, -7.5], [x, h, -9.1], [x + 5.8, -0.28, -7.5], ["#93a28f", "#8ba191", "#9bac95"][i % 3]);
    }
    for (let row = 0; row < 3; row++)
      for (let i = 0; i < 8; i++) {
        const x = 1.02 + i * 3.03 + (row % 2) * 0.53,
          z = -3.45 + row * 1.48;
        m.ball(x, 0.43, z, 1.3, 0.53, 0.69, ["#748557", "#799256", "#82945a"][(row + i) % 3], 0);
      }
    const earth = ["#baa880", "#c3ad81", "#bda57c"];
    for (let j = 0; j < 9; j++) {
      const z = 1 + j * 1.65,
        mid = 13 - 0.17 * j;
      quad(
        m,
        [mid - 2, 0.003, z - 1.63],
        [mid + 2, 0.003, z - 1.63],
        [mid + 2.18, 0.003, z],
        [mid - 2.18, 0.003, z],
        earth[j % 3],
      );
    }
    teaTree(m, 19.9, 2.34, 1.8, ["#69854c", "#839b59", "#739052"]);
    teaTree(m, 22.6, 4.0, 1.44, ["#718750", "#9aab65", "#78914f"]);
    table(m, 6.9, 4.65, 4.4, 1.38, 1.04, "#907149");
    for (let i = 0; i < 3; i++) {
      const px = 5.59 + i * 1.27;
      m.cone(px, 1.13, 4.65, 0.47, 0.54, 0.061, "#b99864", 12);
      for (let j = 0; j < 6; j++)
        m.ball(
          px + Math.cos(j * 1.9) * 0.21,
          1.18,
          4.65 + Math.sin(j * 2.1) * 0.18,
          0.095,
          0.025,
          0.056,
          ["#6d864d", "#98a761"][j % 2],
          0,
        );
    }
    // A glazed transport case and locally rooted shrubs sit on opposite sides.
    crate(m, 3.08, 0, 3.3, 2.3, 0.73, 1.25);
    for (let i = 0; i < 3; i++) {
      const px = 2.4 + i * 0.68;
      m.beam([px, 0.76, 3.31], [px + 0.05, 1.32, 3.31], 0.027, "#78774a", 5);
      m.ball(px + 0.08, 1.31, 3.31, 0.18, 0.09, 0.15, "#768c50", 0);
    }
    for (const dx of [-1.14, 1.14])
      for (const dz of [-0.61, 0.61]) m.box(3.08 + dx, 1.19, 3.3 + dz, 0.069, 0.93, 0.073, joinery);
    for (const side of [-1, 1]) {
      const z = 3.3 + side * 0.61;
      m.box(3.08, 1.65, z, 2.36, 0.08, 0.08, joinery);
      for (const dx of [-1.14, 0, 1.14]) m.beam([3.08 + dx, 1.65, z], [3.08 + dx, 2.01, 3.3], 0.039, joinery, 5);
    }
    m.box(3.08, 2.01, 3.3, 2.37, 0.085, 0.08, joinery);
    bench(m, 17.3, 4.25, 2.7, "#9d7b52", false);
  }

  function office(m) {
    m.box(12, -0.24, 7, 27, 0.44, 18, "#8d9b96");
    for (let rz = 0; rz < 9; rz++)
      for (let rx = 0; rx < 13; rx++) {
        const x = -1 + rx * 2.1,
          z = -1 + rz * 2.0;
        quad(
          m,
          [x, -0.017, z],
          [x + 2.08, -0.017, z],
          [x + 2.08, -0.017, z + 1.98],
          [x, -0.017, z + 1.98],
          ["#a4b0a8", "#a8b2a9", "#a2aba2"][(rx + rz * 2) % 3],
        );
      }
    m.box(12, 2.47, 0.11, 27, 5.0, 0.3, "#d4d3bd");
    m.box(12, 0.15, 0.3, 27, 0.3, 0.14, "#637f74");
    for (const x of [2.2, 6.4, 10.6, 14.8, 19, 23.2]) {
      windowFrame(m, x, 3.05, 0.36, 3.65, 2.73, "#bbd0cc", "#697d76", 2, 1);
      for (let j = 0; j < 4; j++) m.box(x, 4.16 - j * 0.18, 0.56, 3.61, 0.042, 0.15, "#9fada5");
    }
    // Occupied workstations and the shared break table face one another.
    for (const x of [3.1, 8.0]) {
      table(m, x, 3.58, 3.74, 1.41, 1.07, "#b29573");
      m.box(x, 1.65, 3.42, 1.41, 0.88, 0.1, "#45524f");
      m.box(x, 1.65, 3.48, 1.29, 0.75, 0.038, "#96b4b4");
      m.box(x, 1.18, 3.42, 0.15, 0.28, 0.095, "#535f5c");
      m.box(x, 1.15, 3.43, 0.61, 0.043, 0.34, "#576561");
      m.box(x, 1.15, 3.94, 0.78, 0.042, 0.28, "#606d69", 0.07);
      m.box(x - 0.23, 1.73, 3.51, 0.57, 0.26, 0.014, "#c4d8d4");
    }
    table(m, 18.35, 3.8, 5.01, 1.59, 1.05, "#a78b64");
    for (const x of [17.1, 17.65, 18.32]) {
      m.cone(x, 1.29, 3.82, 0.109, 0.145, 0.29, "#d1ba91", 12);
      m.cone(x, 1.44, 3.82, 0.15, 0.134, 0.039, "#e4ddbd", 12);
    }
    m.box(19.6, 1.26, 3.77, 0.66, 0.29, 0.42, "#b18d62");
    for (let i = 0; i < 5; i++) m.box(19.36 + i * 0.095, 1.43, 3.77, 0.07, 0.09, 0.34, "#dbc49d");
    m.box(22.2, 1.31, 2.72, 1.34, 2.58, 1.27, "#9baea3");
    m.box(22.2, 1.43, 3.38, 1.21, 2.18, 0.08, "#b2bfb3");
    m.box(21.83, 1.52, 3.45, 0.045, 0.54, 0.055, "#677a70");
    m.cone(12.4, 0.36, 2.52, 0.36, 0.45, 0.71, "#966c54", 10);
    teaTree(m, 12.4, 2.52, 1.08, ["#526f54", "#73916b", "#587a58"]);
  }

  function cabinet(m) {
    planks(m, ["#635949", "#726451", "#6b5d4b", "#766750"]);
    m.box(12, 2.94, 0.13, 27, 5.92, 0.28, "#39554a");
    for (const x of [4.0, 12.0, 20.0]) {
      m.box(x, 2.63, 0.39, 6.35, 4.83, 0.3, "#8b7553");
      m.box(x, 2.62, 0.57, 6.09, 4.58, 0.08, "#365649");
      m.box(x, 1.14, 2.45, 5.8, 2.18, 1.36, "#72553b");
      m.box(x, 2.23, 2.48, 5.99, 0.15, 1.57, "#b19a6a");
      m.box(x, 2.33, 2.5, 5.79, 0.066, 1.36, "#788473");
      for (const side of [-1, 1]) {
        m.box(x + side * 2.84, 3.13, 1.89, 0.13, 1.64, 0.13, brass);
        m.box(x + side * 1.33, 1.12, 3.16, 2.35, 1.61, 0.057, "#947554");
        m.box(x + side * 1.33, 1.14, 3.23, 2.14, 1.37, 0.063, "#71553c");
      }
      m.box(x, 3.97, 2.47, 5.88, 0.11, 1.53, "#b9a577");
      m.cone(x, 4.61, 1.04, 0.31, 0.18, 0.28, "#ac9565", 12);
      m.cone(x, 4.46, 1.04, 0.264, 0.264, 0.019, "#f5dea4", 12);
      // Pools of lamplight fall on the dark lining behind each object.
      quad(
        m,
        [x - 0.43, 4.35, 0.65],
        [x + 0.43, 4.35, 0.65],
        [x + 1.73, 2.37, 0.65],
        [x - 1.73, 2.37, 0.65],
        "#64765b",
      );
      m.box(x, 2.87, 1.84, 4.93, 0.045, 0.12, "#bba777");
    }
    m.box(12, 0.009, 7.7, 4.07, 0.027, 9.3, "#927d58");
    m.box(12, 0.028, 7.7, 3.84, 0.02, 9.1, "#526957");
  }

  function bowl(m, x, y, z, full = false) {
    m.cone(x, y + 0.088, z, 0.105, 0.215, 0.17, "#b4c4a6", 14);
    m.cone(x, y + 0.18, z, 0.192, 0.195, 0.025, full ? "#bba455" : "#e4e1be", 14);
  }

  function teaRoom(m) {
    planks(m, ["#af8963", "#a67f59", "#b18e68", "#9d7755"]);
    m.box(12, 2.23, 0.11, 27, 4.46, 0.31, "#d3c3a0");
    m.box(12, 0.54, 0.31, 27, 1.1, 0.16, "#987449");
    for (const x of [1.7, 5.7, 18.3, 22.3]) {
      windowFrame(m, x, 2.73, 0.35, 3.28, 2.11, "#b4be9e", "#775c3e", 6, 3);
      m.box(x, 3.93, 0.53, 3.72, 0.12, 0.34, "#977549");
    }
    for (const x of [-1, 8.12, 15.88, 25]) {
      m.box(x, 2.12, 1.15, 0.28, 4.25, 0.28, "#79533a");
      m.box(x, 0.14, 1.15, 0.46, 0.28, 0.47, "#8e8a73");
    }
    m.box(12, 4.19, 1.15, 27, 0.34, 0.42, "#715037");
    m.box(12, 2.1, 0.37, 5.75, 4.16, 0.25, "#8a7251");
    m.box(12, 2.01, 0.56, 5.16, 3.72, 0.11, "#a6b79b");
    // A small stone arch and river, seen through the open rear bay, connect
    // the teahouse with the lane the porter has just crossed.
    quad(m, [9.52, 1.58, 0.63], [14.48, 1.58, 0.63], [14.48, 0.24, 0.63], [9.52, 0.24, 0.63], "#82a69c");
    for (let i = 0; i < 8; i++) {
      const t = i / 8,
        u = (i + 1) / 8;
      const p = (v) => [9.42 + 5.16 * v, 1.02 + 0.89 * Math.sin(v * Math.PI), 0.71];
      const a = p(t),
        b = p(u);
      quad(m, a, b, [b[0], b[1] - 0.25, 0.71], [a[0], a[1] - 0.25, 0.71], "#b7b69d");
    }
    chineseRoof(m, 12, 1.43, 26.9, 2.85, 4.48, 0.83, "#636e63");
    for (const [x, z, shade] of [
      [4.15, 4.33, "#825c3c"],
      [20.08, 4.31, "#8e6948"],
    ]) {
      table(m, x, z, 3.48, 1.65, 0.96, shade);
      bench(m, x, z + 1.36, 2.74, shade, false);
      bench(m, x, z - 1.31, 2.74, shade, false);
      bowl(m, x - 0.82, 1.036, z + 0.21, true);
      bowl(m, x + 0.77, 1.036, z - 0.25);
      m.ball(x, 1.24, z, 0.25, 0.19, 0.24, "#69816a", 0);
      m.cone(x, 1.41, z, 0.17, 0.1, 0.08, "#789273", 10);
      m.beam([x + 0.15, 1.23, z], [x + 0.4, 1.37, z], 0.071, "#789273", 6);
    }
    crate(m, 1.18, 0, 3.08, 1.18, 0.83, 0.94);
    m.cone(2.25, 0.46, 2.46, 0.36, 0.48, 0.89, "#a58a55", 12);
    // A short coloured repair thread distinguishes this batch's basket.
    m.beam([2.11, 0.87, 2.82], [2.2, 0.58, 2.89], 0.033, "#a94635", 5);
  }

  function salon(m) {
    // Educational reconstruction of a writing pavilion beside the Huishan spring.
    // The well head surrounds actual water and the open colonnade frames the gathering.
    m.box(12,-.35,8,34,.64,27,"#89927d");
    for(let j=0;j<24;j++)for(let i=0;i<6;i++) {
      const x=7.40+i*1.53+(j%2)*.73,z=-.5+j*.58;
      m.box(x,-.035,z,1.51,.075,.567,(i+2*j)%4?"#aaa899":"#bbb5a0");
    }
    for(const x of [6.1,17.7])for(const z of [3.9,8.9]) {
      m.cone(x,.12,z,.23,.21,.24,"#777f76",10);
      m.cone(x,1.59,z,.105,.120,2.85,"#72553f",10);
      m.box(x,3.12,z,.49,.14,.19,"#6a4833");
    }
    for(const z of [3.9,8.9]) m.box(11.9,3.28,z,12.3,.27,.23,"#73513a");
    for(let i=0;i<16;i++)m.beam([5.93+i*.8,3.41,3.50],[5.93+i*.8,3.52,9.12],.066,"#876749",8);
    // A low garden wall and overlapping ridges carry the player's gaze beyond the paper.
    m.box(12,.48,1.68,28,.98,.27,"#d5cfba");
    m.box(12,1.02,1.68,28,.11,.34,"#777c72");
    for(let i=0;i<14;i++) {
      const x=-4+i*2.9;
      m.ball(x,.42,-4.5-(i%3)*1.22,3.7,1.15+.66*Math.sin(i*.67)**2,2.6,"#788c83",1);
      m.ball(x-1,.09,-11,6.2,2.9+.8*Math.sin(i)**2,3.4,"#91a399",1);
    }
    const pine=(x,z,h,angle)=>{
      const p=[x-.22,h*.58,z+.10],q=[x+.20,h*.85,z-.06];
      m.beam([x,0,z],p,.16,"#655843",9);m.beam(p,q,.104,"#6b5f49",8);
      m.beam(q,[x+.32,h,z],.067,"#71664d",7);
      for(let j=0;j<6;j++){
        const a=angle+j*2.39,r=.80-.055*j,y=h*(.54+.072*j);
        const h1=[x+Math.cos(a)*r,y+.18,z+Math.sin(a)*r];
        m.beam([x+.03,y-.17,z],h1,.055,"#72644c",7);
        m.ball(h1[0],h1[1]+.18,h1[2],.80-.046*j,.21,.60,"#526b56",1);
        m.ball(h1[0]-.21,h1[1]+.24,h1[2]-.10,.53,.16,.40,"#657c60",1);
      }
    };
    pine(4.69,5.66,3.6,.33);pine(18.92,2.9,4.05,.96);pine(21.02,4.3,3.5,1.47);
    const wx=16.62,wz=4.2;
    m.cone(wx,.19,wz,.86,.81,.37,"#83877b",12);
    m.cone(wx,.389,wz,.595,.595,.012,"#586f69",32);
    for(let i=0;i<16;i++){
      const a=i*Math.PI/8,b=(i+1)*Math.PI/8,pt=(v,r,y)=>[wx+Math.cos(v)*r,y,wz+Math.sin(v)*r];
      quad(m,pt(a,.80,.36),pt(b,.80,.36),pt(b,.81,.56),pt(a,.81,.56),"#9fa092");
      quad(m,pt(a,.81,.56),pt(b,.81,.56),pt(b,.57,.56),pt(a,.57,.56),i%3?"#b3b1a0":"#aaa998");
      quad(m,pt(a,.57,.56),pt(b,.57,.56),pt(b,.57,.39),pt(a,.57,.39),"#85877c");
    }
    for(let i=0;i<8;i++)m.ball(4.9+i*.29,.17,6.7+.23*Math.sin(i),.43,.28+.14*(i%3),.34,"#818c78",1);
  }

  const builders = { londonCoffee:(mesh,marks)=>V2London.backdrop(mesh,marks), salon, dock, customs, hall, canton, assam, office, cabinet, teaRoom };
  function build(mesh, room, context = {}) {
    if (!Object.hasOwn(builders, room)) return false;
    builders[room](mesh, context);
    if (typeof NarrativeMaterials !== "undefined") NarrativeMaterials.wide(mesh, room, context);
    return true;
  }
  return { build };
})();
