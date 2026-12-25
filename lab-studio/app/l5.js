"use strict";
// Stage L5 of the lab studio: the obstacle editor and the ribbon view. The page draws what the
// engine sends (src/lab/obstacle_lab.py through lab-studio/tools/serve_lab.py) and computes no
// physics: which tiles an obstacle takes, every ribbon, count, side, balance and move comes
// from the engine (M7's functions). The page only asks, draws, and finds the tile under a tap.
window.L5 = (() => {
  const G = window.AtlasGeometry;
  const $ = (id) => document.getElementById(id);
  const C = {thick: "#427a82", thin: "#93b297", dimThick: "#2b4c53", dimThin: "#52695a", hiThick: "#dba63a", hiThin: "#ffdf8f",
    sibThick: "#7a642a", sibThin: "#9c8a55", line: "#0d2226", red: "#ff4d4d", pore: "#071214", wall: "#e8f0ec", pin: "#b3a6ff",
    pair: "#e76624", single: "#338ced", turned: "#ffb36b", ink: "#e8f0ec", muted: "#9fb8b4", grid: "#2a4d55"};
  const S = {
    live: false, mode: "edit",            // edit: a layout, no moves; run: a live run; saved: a loaded run
    base: "cell-521", obstacles: [], chosen: -1, tool: "look",
    info: null, frame: null, startFrame: null, status: null, readings: [], record: null,
    plan: [], focus: null, cam: null, playing: false, busy: false, chunk: 1, timer: 0, m7: [], layouts: 0, runs: 0,
  };
  const int = (x) => Number(x).toLocaleString("en-US");
  const signed = (x) => (x > 0 ? "+" + x : x < 0 ? "−" + -x : "0");
  const tText = (b) => (b === "inf" ? "0" : Number(b) === 0 ? "∞" : String(Number((1 / Number(b)).toFixed(3))));
  const betaOf = (T) => (T === 0 ? "inf" : 1 / T);
  const obName = (k) => (k === "rim" ? "the rim" : `${S.info.obstacles[k].kind === "pore" ? "pore" : "pinned region"} ${k + 1}`);

  async function api(path, body) {
    const opt = body === undefined ? {} : {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)};
    const r = await fetch(path, opt), j = await r.json();
    if (!r.ok || j.error) throw new Error((j.error || "HTTP " + r.status).replace(/^\w*Error: /, ""));
    return j;
  }
  function note(id, text, bad = false) { $(id).textContent = text; $(id).classList.toggle("bad", bad); }

  // ------------------------------------------------------------------ the editor
  async function setLayout(obstacles, base = S.base, chosen = -1) {
    // Ask the engine for this list of obstacles; keep the old list when it refuses.
    if (S.mode === "run") { note("tool-note", "A run is going on: press “Back to the editor” to change obstacles."); return false; }
    try {
      const ans = await api("/api/obstacle/layout", {base, obstacles});
      if (base !== S.base || S.mode !== "edit") S.cam = null;
      Object.assign(S, {mode: "edit", base, obstacles: ans.obstacles, info: ans.info, frame: ans.frame, startFrame: ans.frame,
        status: null, readings: [], record: null, chosen, layouts: S.layouts + 1});
      $("base").value = base; $("kf-wrap").hidden = true;
      dropStaleFocus(); toolNote(); render();
      return true;
    } catch (e) { note("tool-note", e.message, true); return false; }
  }
  // A ribbon's number belongs to one layout; after a change of layout look it up by name.
  function dropStaleFocus() {
    const f = S.focus;
    if (!f) return;
    if (f.type === "ribbon") {
      const row = S.info.ribbons.find((r) => r.name === f.name);
      S.focus = row ? {type: "ribbon", id: row.id, name: row.name} : null;
    } else if (f.type === "obstacle" && !S.info.obstacles[f.k]) S.focus = null;
  }
  function currentShape(x, y) {
    if ($("shape").value === "ellipse") {
      const a = Number($("ell-a").value), b = Number($("ell-b").value);
      return {mode: "ellipse", x, y, a: Math.max(a, b), b: Math.min(a, b), angle: Number($("ell-angle").value)};
    }
    return {mode: "disc", x, y, radius: Number($("radius").value)};
  }
  async function placeAt(kind, x, y) {
    if ($("shape").value !== "tiles") return setLayout(S.obstacles.concat([{kind, shape: currentShape(x, y)}]), S.base, S.obstacles.length);
    const t = pick(S.info.ideal, x, y);
    if (t < 0) return false;
    const owner = S.info.ideal[t][4], list = S.obstacles.map((o) => ({kind: o.kind, shape: o.shape.slice()}));
    if (owner >= 0) {                          // a tap on a picked tile puts it back
      if (list[owner].shape[0] !== "tiles") { note("tool-note", `That tile already belongs to ${obName(owner)}.`, true); return false; }
      list[owner].shape = list[owner].shape.filter((v, k) => k === 0 || v !== t);
      if (list[owner].shape.length === 1) list.splice(owner, 1);
      return setLayout(list);
    }
    const k = S.chosen >= 0 && list[S.chosen] && list[S.chosen].kind === kind && list[S.chosen].shape[0] === "tiles" ? S.chosen : -1;
    if (k >= 0) list[k].shape.push(t); else list.push({kind, shape: ["tiles", t]});
    return setLayout(list, S.base, k >= 0 ? k : list.length - 1);
  }
  let resizing = false, again = false;
  async function resize() {                    // the sliders act on the chosen obstacle, one request at a time
    for (const id of ["radius", "ell-a", "ell-b", "ell-angle"]) $(id + "-out").textContent = $(id).value;
    if (resizing) { again = true; return; }
    resizing = true;
    do {
      again = false;
      const ob = S.obstacles[S.chosen];
      if (S.mode !== "edit" || !ob || ob.shape[0] !== $("shape").value || ob.shape[0] === "tiles") break;
      const [, fx, fy] = ob.shape, list = S.obstacles.slice(), a = Number($("ell-a").value), b = Number($("ell-b").value);
      list[S.chosen] = {kind: ob.kind, shape: ob.shape[0] === "disc" ? ["disc", fx, fy, Number($("radius").value)]
        : ["ellipse", fx, fy, Math.max(a, b), Math.min(a, b), Number($("ell-angle").value)]};
      await setLayout(list, S.base, S.chosen);
    } while (again);
    resizing = false;
  }
  function choose(k) {
    S.chosen = k;
    const ob = S.obstacles[k];
    if (ob) {
      $("shape").value = ob.shape[0];
      if (ob.shape[0] === "disc") $("radius").value = ob.shape[3];
      if (ob.shape[0] === "ellipse") { $("ell-a").value = ob.shape[3]; $("ell-b").value = ob.shape[4]; $("ell-angle").value = ob.shape[5]; }
      for (const id of ["radius", "ell-a", "ell-b", "ell-angle"]) $(id + "-out").textContent = $(id).value;
      S.focus = {type: "obstacle", k};
    }
    shapeFields(); render();
  }
  function shapeFields() {
    const s = $("shape").value;
    $("radius-wrap").hidden = s !== "disc"; $("ellipse-wrap").hidden = s !== "ellipse";
    $("shape-row").hidden = !(S.tool === "pore" || S.tool === "pin" || S.chosen >= 0) || S.mode !== "edit";
  }
  function setTool(tool) {
    S.tool = S.mode === "edit" ? tool : "look";
    for (const b of document.querySelectorAll(".tools button")) { const on = b.dataset.tool === S.tool; b.classList.toggle("on", on); b.setAttribute("aria-pressed", String(on)); }
    $("map").classList.toggle("place", S.tool !== "look");
    if (S.tool === "pore" || S.tool === "pin") S.chosen = -1;
    toolNote(); shapeFields(); obstacleList();
  }
  function toolNote() {
    const paint = $("shape").value === "tiles";
    const text = S.mode !== "edit" ? "The obstacles stay where they are during a run."
      : S.tool === "look" ? "Tap a tile to highlight its ribbon; tap it again for the other ribbon through it. Tap an obstacle to see every ribbon it touches."
      : S.tool === "erase" ? "Tap an obstacle to remove it."
      : paint ? `Tap tiles one by one to ${S.tool === "pore" ? "cut them out" : "pin them"}; tap one again to put it back.`
      : `Tap the tiling to ${S.tool === "pore" ? "cut a pore: tiles whose centre lies inside are taken out" : "pin a region: tiles whose centre lies inside are held"}.`;
    note("tool-note", text);
  }
  function shapeText(ob) {
    const s = ob.shape;
    return s[0] === "disc" ? `disc, radius ${s[3]}` : s[0] === "ellipse" ? `ellipse ${s[3]} × ${s[4]}, ${s[5]}°` : "picked tiles";
  }
  function obstacleList() {
    const edit = S.mode === "edit";
    $("obstacle-list").innerHTML = S.info.obstacles.map((ob, k) =>
      `<li class="${k === S.chosen ? "on" : ""}"><button class="what" data-k="${k}"><b>${k + 1} ${ob.kind === "pore" ? "pore" : "pinned"}</b> · ${shapeText(ob)} · ${ob.tiles.length} tiles${ob.added ? ` (${ob.added} added so that no tile hangs loose)` : ""}</button>` +
      (edit ? `<button data-swap="${k}" title="Make it a ${ob.kind === "pore" ? "pinned region" : "pore"}">⇄</button><button data-del="${k}" title="Remove">×</button>` : "") + "</li>").join("");
    $("clear").hidden = !edit || !S.info.obstacles.length;
    $("edit-again").hidden = edit || !S.live;
    for (const b of document.querySelectorAll(".tools button")) b.disabled = !edit;
    $("base").disabled = $("m7").disabled = !edit;
  }

  // ------------------------------------------------------------------ plan and run
  function planText() {
    if (!S.plan.length) { $("plan-text").textContent = "The plan is empty: add one of the above."; return; }
    const total = S.plan.reduce((a, s) => a + s.sweeps, 0);
    const parts = S.plan.length <= 6 ? S.plan.map((s) => `T ${tText(s.beta)} for ${int(s.sweeps)}`)
      : [`T ${tText(S.plan[0].beta)} to ${tText(S.plan[S.plan.length - 2].beta)} in ${S.plan.length - 1} steps`, `T ${tText(S.plan[S.plan.length - 1].beta)} for ${int(S.plan[S.plan.length - 1].sweeps)}`];
    $("plan-text").textContent = `Plan: ${parts.join(", then ")} (${int(total)} sweeps, ${S.plan.length} stage${S.plan.length > 1 ? "s" : ""}).`;
  }
  async function presetAdd() {
    const kind = $("preset").value, sweeps = Math.max(1, Math.round(Number($("hold-sweeps").value) || 1));
    try {
      if (kind === "hold") S.plan.push({beta: betaOf(Math.max(0, Number($("hold-T").value) || 0)), sweeps});
      else if (kind === "quench") S.plan.push({beta: "inf", sweeps});
      else S.plan.push(...(await api("/api/obstacle/cooling", {size: S.info.size, schedule: kind})).stages);
      planText();
    } catch (e) { note("run-note", e.message, true); }
  }
  async function startRun() {
    stop();
    note("run-note", "Starting: the hot start is running…");
    try {
      if (S.mode === "run" || S.mode === "saved") note("run-note", "Starting again on the same obstacles…");
      const hot = $("hot-sweeps").value.trim();
      const ans = await api("/api/obstacle/start", {base: S.base, obstacles: S.obstacles, seed: $("seed").value.trim() || "lab-1", start: $("start").value,
        hot_sweeps: hot === "" ? null : Math.round(Number(hot)), read_every: Math.max(0, Math.round(Number($("read-every").value) || 0)), stages: S.plan});
      const c = ans.info.config;
      Object.assign(S, {mode: "run", info: ans.info, frame: ans.frame, startFrame: ans.info.start_frame, status: ans.status, readings: ans.readings, record: null, chosen: -1, chunk: 1, runs: S.runs + 1});
      dropStaleFocus(); setTool("look"); $("kf-wrap").hidden = true;
      note("run-note", `Seed “${c.seed}”, ${c.start === "hot" ? `${int(c.hot_sweeps)} hot sweeps before sweep 0` : "from the ideal tiling"}, ${c.read_every ? `a reading every ${c.read_every} sweeps` : "a reading at the end of every stage (M7's way)"}.`);
      render();
    } catch (e) { note("run-note", e.message, true); }
  }
  async function editAgain() {
    stop(); S.mode = "edit";
    await setLayout(S.obstacles, S.base);
    note("run-note", "");
    setTool("look");
  }
  function take(ans) { S.status = ans.status; S.frame = ans.frame; S.readings.push(...ans.readings); }
  async function command(path, body, text) {
    try { const ans = await api(path, body); take(ans); note("run-note", text(ans)); render(); } catch (e) { note("run-note", e.message, true); }
  }
  // Requests that move the run wait for each other, so that a press during play is not lost.
  let chain = Promise.resolve();
  const queued = (work) => (chain = chain.then(work, work));
  async function advance(pieces, seconds) { take(await api("/api/obstacle/advance", {pieces, seconds})); }
  function stop() { S.playing = false; clearTimeout(S.timer); $("play").textContent = "Play"; }
  function play() {
    if (S.playing) { stop(); return; }
    if (S.mode === "saved") return playSaved();
    if (S.mode !== "run") return;
    S.playing = true; $("play").textContent = "Pause"; tick();
  }
  async function tick() {
    if (!S.playing) return;
    const t0 = performance.now(), speed = $("speed").value;
    try {
      await queued(async () => { if (S.playing) await advance(speed === "max" ? S.chunk : 1, 0.25); });
      if (S.status.finished) { stop(); note("run-note", "The plan is finished. Add stages and press “Use plan now” to go on, or heat the walls."); }
      render();
    } catch (e) { stop(); note("run-note", e.message, true); return; }
    const ms = performance.now() - t0;
    if (speed === "max") S.chunk = Math.max(1, Math.min(2000, Math.round(S.chunk * (ms < 90 ? 1.6 : 0.7))));
    $("frame-time").textContent = `${Math.round(ms)} ms`;
    if (S.playing) S.timer = setTimeout(tick, speed === "max" ? 0 : Math.max(0, 1000 / Number(speed) - ms));
  }
  async function stepOnce() {
    if (S.mode === "saved") { stop(); showPicture(Math.min(Number($("kf").value) + 1, S.record.keyframes.length - 1)); return; }
    stop(); try { await queued(() => advance(1, 30)); render(); } catch (e) { note("run-note", e.message, true); }
  }
  async function toEnd() {
    stop();
    if (S.mode === "saved") { showPicture(S.record.keyframes.length - 1); return; }
    const run = S.runs; S.playing = true; $("play").textContent = "Pause";
    try {
      while (S.playing && S.runs === run && !S.status.finished) { await queued(() => advance(5000, 0.5)); render(); await new Promise((r) => setTimeout(r, 0)); }
    } catch (e) { note("run-note", e.message, true); }
    stop(); render();
  }

  // ------------------------------------------------------------------ geometry of taps
  function shifts() {
    if (!S.info.cell) return [[0, 0]];
    const [a, b] = S.info.cell, out = [[0, 0]];
    for (const i of [-1, 0, 1]) for (const j of [-1, 0, 1]) if (i || j) out.push([i * a[0] + j * b[0], i * a[1] + j * b[1]]);
    return out;
  }
  function corners(t) {
    const e = S.info.basis, [x, y, i, j] = t, a = e[i], b = e[j];
    return [[x, y], [x + a[0], y + a[1]], [x + a[0] + b[0], y + a[1] + b[1]], [x + b[0], y + b[1]]];
  }
  function contains(t, x, y) {
    const e = S.info.basis, a = e[t[2]], b = e[t[3]], dx = x - t[0], dy = y - t[1], det = a[0] * b[1] - a[1] * b[0];
    const u = (dx * b[1] - dy * b[0]) / det, v = (a[0] * dy - a[1] * dx) / det;
    return u >= 0 && u <= 1 && v >= 0 && v <= 1;
  }
  function pick(tiles, x, y) {
    for (const [sx, sy] of shifts()) for (let k = 0; k < tiles.length; k++) if (contains(tiles[k], x - sx, y - sy)) return k;
    return -1;
  }
  function tap(x, y) {
    if (!S.info) return;
    if (S.tool === "pore" || S.tool === "pin") { placeAt(S.tool, x, y); return; }
    const t0 = pick(S.info.ideal, x, y), owner = t0 >= 0 ? S.info.ideal[t0][4] : -1;
    if (S.tool === "erase") { if (owner >= 0) setLayout(S.obstacles.filter((_, k) => k !== owner)); else note("tool-note", "There is no obstacle there."); return; }
    const k = pick(S.frame.tiles, x, y);
    if (owner >= 0) { S.focus = {type: "obstacle", k: owner}; render(); return; }
    if (k < 0) { S.focus = null; render(); return; }
    const t = S.frame.tiles[k], f = S.focus;
    focusRibbon(f && f.type === "ribbon" && f.id === t[4] ? t[5] : t[4]);
  }
  function focusRibbon(id) { S.focus = {type: "ribbon", id, name: S.info.ribbons[id].name}; render(); }
  function focusSet() {
    const f = S.focus, R = S.info.ribbons;
    if (!f) return {hi: null, sib: null};
    if (f.type === "ribbon") {
      const r = R[f.id];                       // and the pieces it was joined to before the pore was cut
      return {hi: new Set([f.id]), sib: new Set([r.before, r.after].filter(Boolean).map((g) => g[0]).filter((id) => id !== f.id))};
    }
    if (f.type === "family") return {hi: new Set(R.filter((r) => r.family === f.family).map((r) => r.id)), sib: new Set()};
    return {hi: new Set(R.filter((r) => r.start === f.k || r.end === f.k || r.through[f.k]).map((r) => r.id)), sib: new Set()};
  }

  // ------------------------------------------------------------------ the map
  function sized(c) {
    const dpr = window.devicePixelRatio || 1, w = c.clientWidth, h = c.clientHeight;
    if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
    const ctx = c.getContext("2d"); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
    return {ctx, w, h};
  }
  function box() {
    let pts;
    if (S.info.cell) { const [a, b] = S.info.cell; pts = [[0, 0], a, b, [a[0] + b[0], a[1] + b[1]]]; } else pts = S.info.ideal.map((t) => [t[0], t[1]]);
    const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
    return [Math.min(...xs) - 1, Math.min(...ys) - 1, Math.max(...xs) + 1, Math.max(...ys) + 1];
  }
  const isThick = (i, j) => { const d = (j - i + 5) % 5; return d === 1 || d === 4; };
  function drawMap() {
    const c = $("map"), g = sized(c), ctx = g.ctx;
    if (!S.info || !g.w) return;
    if (!S.cam || S.cam.w !== g.w || S.cam.h !== g.h) { const keep = S.cam; S.cam = G.fit(box(), g.w, g.h, 8); if (keep && keep.user) Object.assign(S.cam, {x: keep.x, y: keep.y, z: keep.z, user: true}); }
    const cam = S.cam, P = (x, y) => G.project(cam, x, y), e = S.info.basis, R = S.info.ribbons, {hi, sib} = focusSet();
    const [wx0, wy1] = G.world(cam, 0, 0), [wx1, wy0] = G.world(cam, g.w, g.h);
    const seen = (x, y) => x > wx0 - 2 && x < wx1 + 2 && y > wy0 - 2 && y < wy1 + 2;
    const copies = $("show-copies").checked ? shifts().reverse() : [[0, 0]];      // the cell itself last, on top of its copies
    const poly = (path, t, sx, sy) => { const q = corners(t); q.forEach(([x, y], k) => { const p = P(x + sx, y + sy); k ? path.lineTo(p[0], p[1]) : path.moveTo(p[0], p[1]); }); path.closePath(); };
    const edge = (path, x, y, f) => { const a = P(x, y), b = P(x + e[f][0], y + e[f][1]); path.moveTo(a[0], a[1]); path.lineTo(b[0], b[1]); };
    const single = S.focus && S.focus.type === "ribbon" ? R[S.focus.id] : null;
    const labels = [], ghosts = new Set(single ? [...(single.before || []).slice(1), ...(single.after || []).slice(1)] : []);
    // An obstacle is highlighted by the tiles that stand on its wall (pore) or that it holds (pins):
    // its ribbons run all over the cell and would colour nearly every tile.
    const ob = S.focus && S.focus.type === "obstacle" ? S.focus.k : -1;
    const onWall = new Set(ob >= 0 ? S.frame.ends.filter((q) => (q[5] ? R[q[4]].end : R[q[4]].start) === ob).map((q) => q[6]) : []);
    const lit = (t, k) => (ob >= 0 ? t[6] === ob || onWall.has(k) : hi.has(t[4]) || hi.has(t[5]));
    copies.forEach(([sx, sy]) => {
      const home = !sx && !sy;
      ctx.globalAlpha = home ? 1 : 0.4;
      const fills = {}, outline = new Path2D(), hatch = new Path2D();
      for (let k = 0; k < S.frame.tiles.length; k++) {
        const t = S.frame.tiles[k];
        if (!seen(t[0] + sx, t[1] + sy)) continue;
        const thick = isThick(t[2], t[3]);
        let col = thick ? C.thick : C.thin;
        if (hi) col = lit(t, k) ? (thick ? C.hiThick : C.hiThin) : sib.has(t[4]) || sib.has(t[5]) ? (thick ? C.sibThick : C.sibThin) : thick ? C.dimThick : C.dimThin;
        poly(fills[col] || (fills[col] = new Path2D()), t, sx, sy); poly(outline, t, sx, sy);
        if (t[6] >= 0) {                      // a pinned tile: hatched, whatever its colour
          const q = corners(t);
          for (const u of [0.25, 0.75]) {
            const a = [q[0][0] + (q[1][0] - q[0][0]) * u, q[0][1] + (q[1][1] - q[0][1]) * u], b = [q[3][0] + (q[2][0] - q[3][0]) * u, q[3][1] + (q[2][1] - q[3][1]) * u];
            const pa = P(a[0] + sx, a[1] + sy), pb = P(b[0] + sx, b[1] + sy); hatch.moveTo(...pa); hatch.lineTo(...pb);
          }
        }
      }
      for (const [col, path] of Object.entries(fills)) { ctx.fillStyle = col; ctx.fill(path); }
      ctx.strokeStyle = C.line; ctx.lineWidth = cam.z > 9 ? 0.8 : 0.4; ctx.stroke(outline);
      ctx.strokeStyle = C.pin; ctx.lineWidth = Math.max(0.7, cam.z * 0.05); ctx.stroke(hatch);
      // pores: the tiles that were taken out; the line of the highlighted ribbon is ghosted in them
      const holes = new Path2D(), ghost = new Path2D();
      for (let k = 0; k < S.info.ideal.length; k++) {
        const t = S.info.ideal[k];
        if (t[4] < 0 || S.info.obstacles[t[4]].kind !== "pore" || !seen(t[0] + sx, t[1] + sy)) continue;
        poly(holes, t, sx, sy);
        if (ghosts.has(k)) poly(ghost, t, sx, sy);
      }
      ctx.fillStyle = C.pore; ctx.fill(holes); ctx.strokeStyle = C.pore; ctx.lineWidth = 1; ctx.stroke(holes);
      ctx.setLineDash([3, 4]); ctx.strokeStyle = C.hiThick; ctx.lineWidth = 1.2; ctx.stroke(ghost); ctx.setLineDash([]);
      S.info.obstacles.forEach((ob, k) => {
        const path = new Path2D();
        for (const [x, y, f] of ob.wall) if (seen(x + sx, y + sy)) edge(path, x + sx, y + sy, f);
        ctx.strokeStyle = ob.kind === "pore" ? C.wall : C.pin; ctx.lineWidth = Math.max(1.6, cam.z * 0.1); ctx.lineCap = "round"; ctx.stroke(path); ctx.lineCap = "butt";
        if (ob.wall.length && home) {
          const at = ob.centre || [ob.wall[0][0], ob.wall[0][1]];
          labels.push([...P(at[0], at[1]), `${ob.kind} ${k + 1}`, ob.kind === "pore" ? C.wall : C.pin]);
        }
      });
      if (single && $("show-start").checked) drawRoute(ctx, P, seen, S.startFrame.tiles, single, sx, sy, [2, 4], C.wall, 1.6);
      if (single) drawRoute(ctx, P, seen, S.frame.tiles, single, sx, sy, [], "#3b2a00", Math.max(1.5, cam.z * 0.07));
      // mismatches, with their side when there is room
      const red = new Path2D();
      for (const [x, y, f] of S.frame.mismatches) if (seen(x + sx, y + sy)) edge(red, x + sx, y + sy, f);
      ctx.strokeStyle = C.red; ctx.lineWidth = Math.max(2.4, cam.z * 0.14); ctx.stroke(red);
      if (cam.z > 18) for (const [x, y, f, side, rid] of S.frame.mismatches) {
        if (!seen(x + sx, y + sy) || (hi && ob < 0 && !hi.has(rid))) continue;
        const p = P(x + sx + e[f][0] / 2, y + sy + e[f][1] / 2), r = Math.max(6, Math.min(11, cam.z * 0.26));
        ctx.fillStyle = "#3a0d0d"; ctx.strokeStyle = C.red; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, 7); ctx.fill(); ctx.stroke();
        ctx.strokeStyle = "#fff"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(p[0] - r * 0.5, p[1]); ctx.lineTo(p[0] + r * 0.5, p[1]);
        if (side > 0) { ctx.moveTo(p[0], p[1] - r * 0.5); ctx.lineTo(p[0], p[1] + r * 0.5); }
        ctx.stroke();
      }
      // the two open ends of the highlighted ribbons, with the arrow on them
      for (const [x, y, f, arrow, rid, which] of S.frame.ends) {
        if (!hi || !(ob >= 0 ? (which ? R[rid].end : R[rid].start) === ob : hi.has(rid)) || !seen(x + sx, y + sy)) continue;
        drawEnd(ctx, P(x + sx, y + sy), P(x + sx + e[f][0], y + sy + e[f][1]), arrow, arrow !== (which ? R[rid].exit_at_start : R[rid].entry_at_start));
        if (single && home) { const p = P(x + e[f][0] / 2, y + e[f][1] / 2); labels.push([p[0], p[1] - 14, which ? "end" : "start", C.hiThin]); }
      }
    });
    ctx.globalAlpha = 1;
    if (S.info.cell) {
      const [a, b] = S.info.cell, q = [[0, 0], a, [a[0] + b[0], a[1] + b[1]], b].map((p) => P(p[0], p[1]));
      ctx.setLineDash([5, 4]); ctx.strokeStyle = "#d9e3e0"; ctx.lineWidth = 1; ctx.beginPath(); q.forEach((p, k) => (k ? ctx.lineTo(...p) : ctx.moveTo(...p))); ctx.closePath(); ctx.stroke(); ctx.setLineDash([]);
    }
    ctx.font = "600 12px 'Segoe UI', system-ui, sans-serif"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    for (const [x, y, text, col] of labels) { const w = ctx.measureText(text).width + 8; ctx.fillStyle = "rgba(8,24,28,.88)"; ctx.fillRect(x - w / 2, y - 9, w, 18); ctx.fillStyle = col; ctx.fillText(text, x, y + 0.5); }
    ctx.textAlign = "start"; ctx.textBaseline = "alphabetic";
  }
  // The route of a ribbon: through each of its tiles from the middle of one rung to the middle of the other.
  function drawRoute(ctx, P, seen, tiles, row, sx, sy, dash, col, width) {
    const e = S.info.basis, a = row.family, path = new Path2D();
    // In the start picture too, tiles carry the numbers of S.info.ribbons.
    for (const t of tiles) {
      if ((t[4] !== row.id && t[5] !== row.id) || !seen(t[0] + sx, t[1] + sy)) continue;
      const b = t[2] === a ? t[3] : t[2], x = t[0] + sx + e[a][0] / 2, y = t[1] + sy + e[a][1] / 2;
      const p = P(x, y), q = P(x + e[b][0], y + e[b][1]); path.moveTo(p[0], p[1]); path.lineTo(q[0], q[1]);
    }
    ctx.setLineDash(dash); ctx.strokeStyle = col; ctx.lineWidth = width; ctx.stroke(path); ctx.setLineDash([]);
  }
  // Single arrow: +1 points to the high end of the rung (index 3), -1 to the low end; a double
  // arrow rung carries a small square. Orange = turned over since the start.
  function drawEnd(ctx, low, high, arrow, turned) {
    ctx.strokeStyle = ctx.fillStyle = turned ? C.turned : "#ffffff";
    ctx.lineWidth = 3.5; ctx.beginPath(); ctx.moveTo(...low); ctx.lineTo(...high); ctx.stroke();
    const mid = [(low[0] + high[0]) / 2, (low[1] + high[1]) / 2];
    if (!arrow) { ctx.fillRect(mid[0] - 3.5, mid[1] - 3.5, 7, 7); return; }
    const tip = arrow > 0 ? high : low, from = arrow > 0 ? low : high, L = Math.hypot(tip[0] - from[0], tip[1] - from[1]) || 1;
    const ux = (tip[0] - from[0]) / L, uy = (tip[1] - from[1]) / L, h = Math.max(7, Math.min(13, L * 0.45));
    ctx.beginPath(); ctx.moveTo(tip[0], tip[1]); ctx.lineTo(tip[0] - ux * h - uy * h * 0.55, tip[1] - uy * h + ux * h * 0.55); ctx.lineTo(tip[0] - ux * h + uy * h * 0.55, tip[1] - uy * h - ux * h * 0.55); ctx.closePath(); ctx.fill();
  }

  // ------------------------------------------------------------------ the curve
  function curveGeom() {
    const c = $("curve"), w = c.clientWidth, h = c.clientHeight, pad = {l: 34, r: 10, t: 6}, low = 40, n = S.info.n_vertices, rows = S.readings;
    const xmax = Math.max(1, rows.length ? rows[rows.length - 1][0] / n : 1);
    // Scale on what has been read at a finite temperature, so that the hot start does not flatten the rest.
    const cold = rows.filter((r) => r[1] === "inf" || (r[1] !== null && r[1] > 0.5)).map((r) => r[2]);
    const emax = Math.max(4, ...(cold.length ? cold : rows.map((r) => r[2]))) * 1.08, bottom = h - low;
    return {w, h, pad, bottom, xmax, emax, X: (r) => pad.l + (w - pad.l - pad.r) * (r[0] / n) / xmax, Y: (v) => bottom - (bottom - pad.t) * Math.min(1, v / emax)};
  }
  function drawCurve() {
    const g = sized($("curve")), ctx = g.ctx, rows = S.readings;
    ctx.font = "10px sans-serif"; ctx.fillStyle = C.muted;
    if (rows.length < 2) { ctx.fillText(S.mode === "edit" ? "The curve builds up during a run." : "Press Play.", 40, 40); return; }
    const q = curveGeom(), {pad, bottom} = q, step = Math.max(1, Math.floor(rows.length / 3000)), shown = rows.filter((_, k) => k % step === 0 || k === rows.length - 1);
    ctx.strokeStyle = C.grid; ctx.lineWidth = 1;
    for (const f of [0, 0.5, 1]) { const v = f * q.emax, y = q.Y(v); ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(g.w - pad.r, y); ctx.stroke(); ctx.fillText(String(Math.round(v)), 6, y + (f ? 8 : 0)); }
    const area = (lo, hi, col) => { ctx.beginPath(); shown.forEach((r, k) => (k ? ctx.lineTo(q.X(r), q.Y(hi(r))) : ctx.moveTo(q.X(r), q.Y(hi(r))))); for (let k = shown.length - 1; k >= 0; k--) ctx.lineTo(q.X(shown[k]), q.Y(lo(shown[k]))); ctx.closePath(); ctx.fillStyle = col; ctx.fill(); };
    area(() => 0, (r) => r[4], C.single); area((r) => r[4], (r) => r[2], C.pair);
    ctx.setLineDash([5, 4]); ctx.strokeStyle = C.ink; const yb = q.Y(S.info.bound); ctx.beginPath(); ctx.moveTo(pad.l, yb); ctx.lineTo(g.w - pad.r, yb); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = C.ink; ctx.textAlign = "right"; ctx.fillText(`ribbon bound ${S.info.bound} (a floor; not always reached)`, g.w - pad.r - 2, yb - 4); ctx.textAlign = "start";
    // temperature in its own strip, infinity at the top edge
    const top = bottom + 6, base = g.h - 13, ts = shown.map((r) => (r[1] === null || r[1] === 0 ? Infinity : r[1] === "inf" ? 0 : 1 / r[1])), tm = Math.max(0.5, ...ts.filter((t) => t !== Infinity));
    ctx.strokeStyle = C.muted; ctx.beginPath(); shown.forEach((r, k) => { const y = base - (base - top) * Math.min(1, ts[k] / tm); k ? ctx.lineTo(q.X(r), y) : ctx.moveTo(q.X(r), y); }); ctx.stroke();
    ctx.fillStyle = C.muted; ctx.fillText("T", 6, base); ctx.fillText("0", pad.l, g.h - 2); ctx.textAlign = "right"; ctx.fillText(`${int(Math.round(q.xmax))} sweeps`, g.w - pad.r, g.h - 2); ctx.textAlign = "start";
    if (S.hover !== undefined && rows[S.hover]) {
      const r = rows[S.hover], x = q.X(r); ctx.strokeStyle = C.ink; ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, base); ctx.stroke();
      $("curve-tip").textContent = `sweep ${int(Math.round(r[0] / S.info.n_vertices))}: E ${r[2]} = 2 × ${r[3]} paired + ${r[4]} unpaired, T ${r[1] === null ? "∞" : tText(r[1])}`;
    } else $("curve-tip").textContent = "";
  }

  // ------------------------------------------------------------------ the readings
  function ribbonSentence(r, m) {
    const flips = S.status ? int(S.status.moves) : 0;
    if (r.closed) return `Ribbon ${r.name} closes on itself: ${r.tiles} tiles, no end. ${S.status ? `After ${flips} flips it is` : "Flips can bend it; it stays"} closed and crosses the same ribbons, so its net side cannot change.`;
    const same = r.start === r.end ? `starts and ends on ${r.start === "rim" ? "" : "the wall of "}${obName(r.start)}` : `runs from ${r.start === "rim" ? "" : "the wall of "}${obName(r.start)} to ${r.end === "rim" ? "" : "the wall of "}${obName(r.end)}`;
    return `Ribbon ${r.name} ${same}, ${r.tiles} tiles long. ${S.status ? `After ${flips} flips it still ends at the same two edges.` : "Flips can bend it between its ends; the ends cannot move."}`;
  }
  function focusCard() {
    const f = S.focus, el = $("focus");
    $("unfocus").hidden = !f;
    if (!f) { el.innerHTML = `<p class="small">Tap a tile, an obstacle or a row of the list below.</p>`; return; }
    const R = S.info.ribbons;
    if (f.type === "ribbon") {
      const r = R[f.id], [plus, minus, net, entry, exit] = S.frame.ribbons[f.id];
      const passes = S.info.obstacles.map((ob, k) => {
        if (ob.kind === "pin") return r.through[k] ? `runs through ${obName(k)} (${r.through[k]} tiles held)` : `passes beside ${obName(k)}`;
        const cut = R.some((q) => q.family === r.family && q.line === r.line && (q.start === k || q.end === k));
        return r.start === k || r.end === k ? `ends at ${obName(k)}` : cut ? `another piece of its line ends at ${obName(k)}` : `passes beside ${obName(k)}`;
      });
      const arrow = (v) => (v ? `${signed(v)}` : "0");
      el.innerHTML = `<p id="focus-text">${ribbonSentence(r)}</p>` +
        (passes.length ? `<p class="small" id="focus-passes">It ${passes.join("; ")}. No flip can carry a ribbon across a pore: a flip needs three tiles that close round a vertex, and no wall vertex has them.</p>` : "") +
        `<div class="eq" id="focus-eq" title="2 × net + exit − entry = D">2 × (${signed(net)}) + (${arrow(exit)}) − (${arrow(entry)}) = ${signed(r.D)}</div>` +
        `<dl><dt>mismatches</dt><dd id="focus-mis">${plus} of side +, ${minus} of side −</dd><dt>net side</dt><dd id="focus-net">${signed(net)}${!r.closed && net !== r.net_at_start ? ` (was ${signed(r.net_at_start)} at the start: a mismatch passed through the wall)` : ""}</dd>` +
        (r.closed ? "" : `<dt>wall arrows</dt><dd id="focus-ends">start ${arrow(entry)}${entry !== r.entry_at_start ? " (turned over)" : ""}, end ${arrow(exit)}${exit !== r.exit_at_start ? " (turned over)" : ""}</dd>`) +
        `<dt>D, fixed</dt><dd id="focus-D">${signed(r.D)}</dd><dt>crosses</dt><dd id="focus-cross">${r.crossings.map((n, a) => (a === r.family ? null : `${n} of family ${a}`)).filter(Boolean).join(", ")}</dd></dl>`;
      return;
    }
    const {hi} = focusSet(), list = [...hi].map((id) => R[id]);
    if (f.type === "family") { el.innerHTML = `<p>Family ${f.family}: ${list.length} ribbons. Two ribbons of one family never cross.</p>`; return; }
    const ob = S.info.obstacles[f.k];
    el.innerHTML = ob.kind === "pore"
      ? `<p id="focus-text">${obName(f.k).replace("p", "P")}: ${ob.tiles.length} tiles taken out, ${ob.wall_edges} wall edges. ${ob.ends_by_family.reduce((a, b) => a + b, 0)} ribbon ends sit on its wall, one per wall edge, and stay there.</p><dl><dt>ends by family</dt><dd id="focus-ends">${ob.ends_by_family.map((n, a) => `${a}: ${n}`).join(", ")}</dd><dt>ribbons cut</dt><dd id="focus-count">${list.length}</dd></dl>`
      : `<p id="focus-text">Pinned region ${f.k + 1}: ${ob.tiles.length} tiles held. ${list.length} ribbons run through it whole. No ribbon is cut, so no mismatch can leave here.</p><dl><dt>ribbons through</dt><dd id="focus-count">${list.length}</dd></dl>`;
  }
  function totalsCard() {
    const t = S.frame.totals, low = S.status && S.status.lowest;
    const v = (k, x) => `<span id="t-${k}">${x}</span>`;
    const rows = [["Mismatches = energy E", v("mismatches", t.mismatches)], ["pairs (+ with −) · unpaired", `${v("pairs", t.pairs)} · ${v("unpaired", t.unpaired)}`],
      ["by family 0 to 4", v("by_family", t.by_family.join(" · "))], ["Ribbons cut open · closed", `${v("open", t.open)} · ${v("closed", t.closed)}`],
      ["net side changed since the start", v("net_changed", t.net_changed)], ["Ribbon bound (E is never below)", v("bound", t.bound)]];
    if (low) rows.push(["Lowest E read so far", v("lowest", low.energy)]);
    $("totals").tBodies[0].innerHTML = rows.map(([text, n]) => `<tr><td>${text}</td><td class="n">${n}</td></tr>`).join("") +
      `<tr><td colspan="2" class="small" id="t-check">${t.invariants_ok && t.closed_rule_ok ? `<span class="good">✓</span> ends, crossings and D of all ribbons unchanged; every balance holds` : `<span class="bad">✗ a fixed quantity changed</span>`}</td></tr>`;
  }
  function ribbonTable() {
    const fam = $("family").value, {hi} = focusSet(), place = (v) => (v === "rim" ? "rim" : `pore ${v + 1}`);
    const single = S.focus && S.focus.type === "ribbon";
    const rows = S.info.ribbons.filter((r) => (fam === "" || String(r.family) === fam) && (!S.focus || S.focus.type !== "obstacle" || hi.has(r.id)));
    $("ribbons").tBodies[0].innerHTML = rows.map((r) => {
      const [plus, minus, net] = S.frame.ribbons[r.id], changed = net !== r.net_at_start;
      return `<tr data-id="${r.id}" class="${single && r.id === S.focus.id ? "on" : ""}${changed ? " changed" : ""}"><td>${r.name}</td><td>${r.tiles}</td><td>${r.closed ? "closed" : `${place(r.start)} → ${place(r.end)}`}</td><td>${plus}</td><td>${minus}</td><td class="net">${signed(net)}${changed ? ` (${signed(r.net_at_start)})` : ""}</td><td>${signed(r.D)}</td></tr>`;
    }).join("");
  }
  function statLine() {
    const e = S.frame.energy, N = S.info.counts.tiles;
    if (S.mode === "edit") { $("stat").innerHTML = `Ideal tiling with ${S.info.obstacles.length || "no"} obstacle${S.info.obstacles.length === 1 ? "" : "s"} · <b>${int(N)}</b> tiles, ${int(S.info.counts.pinned)} pinned · <b id="energy">E = ${e}</b>`; return; }
    const st = S.status, cur = st.remaining[0], left = st.remaining.reduce((a, s) => a + s.sweeps, 0);
    $("stat").innerHTML = `${S.mode === "saved" ? "Saved run · " : ""}sweep <b>${int(Math.round(st.sweeps))}</b> · <b id="energy">E = ${e}</b> · ${int(st.moves)} flips · ` +
      (st.finished ? "plan finished" : `T = ${tText(cur.beta)}${cur.zone ? ", the walls are heated next" : ""}, ${int(left)} sweeps left`);
  }
  function legend() {
    const items = [`<span><i class="sw thick"></i>thick</span><span><i class="sw thin"></i>thin</span><span><i class="sw red"></i>mismatch; its side + or − when zoomed in</span>`];
    if (S.info.obstacles.some((o) => o.kind === "pore")) items.push(`<span><i class="sw pore"></i>pore</span>`);
    if (S.info.obstacles.some((o) => o.kind === "pin")) items.push(`<span><i class="sw pin"></i>pinned tile</span>`);
    if (S.focus) items.push(`<span><i class="sw hi"></i>highlighted</span>`);
    if (S.focus && S.focus.type === "ribbon" && !S.info.ribbons[S.focus.id].closed) items.push(`<span><i class="sw sib"></i>joined to it before the pore was cut (dashed)</span>`);
    if (S.focus && S.info.ribbons.some((r) => !r.closed)) items.push(`<span>white arrow: arrow on an open end; <span style="color:${C.turned}">orange</span>: turned over since the start; square: double arrow</span>`);
    $("legend").innerHTML = items.join("");
  }
  function render() {
    if (!S.info) return;
    drawMap(); drawCurve(); focusCard(); totalsCard(); ribbonTable(); statLine(); legend(); obstacleList(); shapeFields(); planText();
    const run = S.mode === "run", saved = S.mode === "saved";
    $("play").disabled = !(saved || (run && !S.status.finished)); $("step").disabled = $("to-end").disabled = $("play").disabled;
    $("speed").disabled = saved; $("start-run").disabled = !S.live; $("start-run").textContent = run ? "Start again" : "Start run";
    $("plan-now").disabled = !run; $("damage").disabled = !run || !S.info.obstacles.length;
    $("save-run").disabled = !(run || saved); $("check-replay").disabled = !S.live || !(run || saved);
    $("mode-badge").textContent = !S.live ? "Saved runs only" : saved ? "Saved run" : run ? "Live run" : "Editor";
    $("mode-badge").className = "badge " + (S.live && !saved ? "live" : "replay");
    window.l5ready = true;
  }

  // ------------------------------------------------------------------ saved runs
  function showRecord(rec) {
    if (rec.format !== "qlab-obstacles/1") throw new Error(`This is not an obstacle run (${rec.format}).`);
    for (const ev of rec.events) if (!["pore", "pin", "plan", "brush"].includes(ev.kind)) throw new Error(`Event of kind ${ev.kind} is not known here: the run is refused.`);
    stop();
    Object.assign(S, {mode: "saved", record: rec, info: rec.info, startFrame: rec.info.start_frame, base: rec.config.base, cam: null, focus: null, chosen: -1, hover: undefined,
      obstacles: rec.info.obstacles.map((o) => ({kind: o.kind, shape: o.shape}))});
    $("base").value = S.base; $("kf").max = String(rec.keyframes.length - 1); $("kf-wrap").hidden = false;
    setTool("look"); showPicture(rec.keyframes.length - 1);
  }
  function showPicture(k) {
    const rec = S.record, f = rec.keyframes[k], r = rec.readings[f.reading], last = k === rec.keyframes.length - 1;
    const low = rec.readings.slice(0, f.reading + 1).filter((q) => q[1] !== null).reduce((a, q) => (!a || q[2] < a.energy ? {energy: q[2], attempt: q[0]} : a), null);
    S.frame = f; S.readings = rec.readings.slice(0, f.reading + 1);
    S.status = last ? rec.final : {...rec.final, attempt: r[0], sweeps: r[0] / rec.n_vertices, energy: r[2], moves: r[6], finished: false, lowest: low,
      remaining: [{beta: r[1] === null ? 0 : r[1], sweeps: Math.round((rec.final.attempt - r[0]) / rec.n_vertices), zone: null}]};
    $("kf").value = String(k); $("kf-label").textContent = `${k + 1} of ${rec.keyframes.length}, sweep ${int(Math.round(r[0] / rec.n_vertices))}`;
    render();
  }
  function playSaved() {
    if (Number($("kf").value) >= S.record.keyframes.length - 1) showPicture(0);
    S.playing = true; $("play").textContent = "Pause";
    const next = () => { if (!S.playing) return; const k = Number($("kf").value) + 1; showPicture(k); if (k >= S.record.keyframes.length - 1) stop(); else S.timer = setTimeout(next, 450); };
    S.timer = setTimeout(next, 450);
  }
  const theRecord = async () => (S.mode === "saved" ? S.record : api("/api/obstacle/record", {}));
  async function saveRun() {
    try {
      const rec = await theRecord(), a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([JSON.stringify(rec)], {type: "application/json"}));
      a.download = `obstacles-${rec.config.base}-${rec.config.seed.replace(/[^\w-]+/g, "-")}.json`; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    } catch (e) { note("run-note", e.message, true); }
  }
  async function loadRun(file) {
    try { showRecord(JSON.parse(await file.text())); note("run-note", "Saved run: Play steps through its pictures."); } catch (e) { note("run-note", "Load: " + e.message, true); }
  }
  async function checkReplay() {
    stop(); note("run-note", "The engine is making the run again…");
    try {
      const rec = await queued(theRecord), ans = await api("/api/obstacle/replay", {record: rec});
      note("run-note", ans.ok ? `Replay: the engine made the run again from its record. All ${int(rec.readings.length)} readings, ${rec.keyframes.length} pictures and the final state agree (hash ${ans.final.hash}).` : `Replay DIFFERS: ${ans.differences.join("; ")}`, !ans.ok);
    } catch (e) { note("run-note", e.message, true); }
  }

  // ------------------------------------------------------------------ mouse and touch
  function bindMap() {
    const c = $("map"), ptrs = new Map();
    let from = null, pinch = null, moved = false, frame = 0;
    const redraw = () => { if (!frame) frame = requestAnimationFrame(() => { frame = 0; drawMap(); }); };
    const at = (ev) => { const r = c.getBoundingClientRect(); return [ev.clientX - r.left, ev.clientY - r.top]; };
    c.addEventListener("pointerdown", (ev) => {
      if (!S.cam) return;
      c.setPointerCapture(ev.pointerId); ptrs.set(ev.pointerId, at(ev));
      if (ptrs.size === 1) { from = {p: at(ev), x: S.cam.x, y: S.cam.y}; moved = false; }
      if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch = {d: Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, z: S.cam.z, w: G.world(S.cam, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)}; moved = true; }
    });
    c.addEventListener("pointermove", (ev) => {
      if (!ptrs.has(ev.pointerId)) return;
      ptrs.set(ev.pointerId, at(ev));
      const cam = S.cam;
      if (pinch && ptrs.size === 2) {          // the point between the fingers stays between them
        const [a, b] = [...ptrs.values()], mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
        cam.z = G.clamp(pinch.z * Math.hypot(a[0] - b[0], a[1] - b[1]) / pinch.d, 2, 300);
        cam.x = pinch.w[0] - (mx - cam.w / 2) / cam.z; cam.y = pinch.w[1] + (my - cam.h / 2) / cam.z; cam.user = true; redraw(); return;
      }
      if (!from || ptrs.size !== 1) return;
      const p = at(ev);
      if (!moved && Math.hypot(p[0] - from.p[0], p[1] - from.p[1]) < (ev.pointerType === "touch" ? 12 : 5)) return;
      moved = true; cam.x = from.x - (p[0] - from.p[0]) / cam.z; cam.y = from.y + (p[1] - from.p[1]) / cam.z; cam.user = true; redraw();
    });
    const end = (ev) => {
      if (!ptrs.delete(ev.pointerId)) return;
      if (pinch) { pinch = null; from = null; }     // the finger that stays down does not drag or tap
      else if (from && ev.type === "pointerup" && !moved) tap(...G.world(S.cam, ...from.p));
      if (!ptrs.size) from = null;
    };
    c.addEventListener("pointerup", end); c.addEventListener("pointercancel", end);
    c.addEventListener("wheel", (ev) => { if (!S.cam) return; ev.preventDefault(); G.zoomAt(S.cam, ...at(ev), ev.deltaY < 0 ? 1.15 : 1 / 1.15, 2, 300); S.cam.user = true; redraw(); }, {passive: false});
    const zoom = (f) => { if (S.cam) { G.zoomAt(S.cam, S.cam.w / 2, S.cam.h / 2, f, 2, 300); S.cam.user = true; drawMap(); } };
    $("zoom-in").addEventListener("click", () => zoom(1.4)); $("zoom-out").addEventListener("click", () => zoom(1 / 1.4));
    $("zoom-fit").addEventListener("click", () => { S.cam = null; drawMap(); });
    const cv = $("curve"), hover = (ev) => {
      if (S.readings.length < 2) return;
      const q = curveGeom(), x = ev.clientX - cv.getBoundingClientRect().left; let best = 0;
      S.readings.forEach((r, k) => { if (Math.abs(q.X(r) - x) < Math.abs(q.X(S.readings[best]) - x)) best = k; });
      S.hover = best; drawCurve();
    };
    cv.addEventListener("pointermove", hover); cv.addEventListener("pointerdown", hover);
    cv.addEventListener("pointerleave", () => { S.hover = undefined; drawCurve(); });
  }

  async function init() {
    bindMap();
    for (const b of document.querySelectorAll(".tools button")) b.addEventListener("click", () => setTool(b.dataset.tool));
    $("shape").addEventListener("change", () => { S.chosen = -1; shapeFields(); toolNote(); obstacleList(); });
    for (const id of ["radius", "ell-a", "ell-b", "ell-angle"]) $(id).addEventListener("input", resize);
    $("base").addEventListener("change", async () => { S.plan = []; await setLayout([], $("base").value); await defaultPlan(); });
    $("m7").addEventListener("change", async () => {
      const l = S.m7.find((q) => q.name === $("m7").value); $("m7").value = "";
      if (!l) return;
      if (await setLayout(l.obstacles, l.base)) { S.plan = []; await defaultPlan(); note("tool-note", `M7's layout “${l.name}”.`); }
    });
    $("obstacle-list").addEventListener("click", (ev) => {
      const b = ev.target.closest("button"); if (!b) return;
      if (b.dataset.k !== undefined) choose(Number(b.dataset.k));
      if (b.dataset.del !== undefined) setLayout(S.obstacles.filter((_, k) => k !== Number(b.dataset.del)));
      if (b.dataset.swap !== undefined) setLayout(S.obstacles.map((o, k) => (k === Number(b.dataset.swap) ? {kind: o.kind === "pore" ? "pin" : "pore", shape: o.shape} : o)), S.base, Number(b.dataset.swap));
    });
    $("clear").addEventListener("click", () => setLayout([]));
    $("edit-again").addEventListener("click", editAgain);
    $("preset").addEventListener("change", () => { const k = $("preset").value; $("hold-T-wrap").hidden = k !== "hold"; $("hold-sweeps-wrap").hidden = k !== "hold" && k !== "quench"; });
    $("preset-add").addEventListener("click", presetAdd);
    $("plan-clear").addEventListener("click", () => { S.plan = []; planText(); });
    $("start-run").addEventListener("click", startRun);
    $("plan-now").addEventListener("click", () => queued(() => command("/api/obstacle/plan", {stages: S.plan}, () => "The plan above now replaces what was left of the old one.")));
    $("damage").addEventListener("click", () => queued(() => command("/api/obstacle/damage", {reach: Number($("dmg-reach").value), sweeps: Math.max(1, Math.round(Number($("dmg-sweeps").value))), rest_beta: betaOf(Number($("dmg-rest").value))},
      (a) => `${int(a.vertices)} vertices next to the walls are heated next; then the plan goes on.`)));
    $("play").addEventListener("click", play); $("step").addEventListener("click", stepOnce); $("to-end").addEventListener("click", toEnd);
    $("show-start").addEventListener("change", drawMap); $("show-copies").addEventListener("change", drawMap);
    $("unfocus").addEventListener("click", () => { S.focus = null; $("family").value = ""; render(); });
    $("family").addEventListener("change", () => { const v = $("family").value; S.focus = v === "" ? null : {type: "family", family: Number(v)}; render(); });
    $("ribbons").addEventListener("click", (ev) => { const tr = ev.target.closest("tr[data-id]"); if (tr) focusRibbon(Number(tr.dataset.id)); });
    $("kf").addEventListener("input", () => { stop(); showPicture(Number($("kf").value)); });
    $("save-run").addEventListener("click", saveRun); $("check-replay").addEventListener("click", checkReplay);
    $("load-run").addEventListener("change", (ev) => { if (ev.target.files[0]) loadRun(ev.target.files[0]); ev.target.value = ""; });
    window.addEventListener("resize", render);
    document.addEventListener("keydown", (ev) => {
      if (/^(INPUT|SELECT|BUTTON)$/.test(ev.target.tagName)) return;
      if (ev.key === " " || ev.key === "p") { ev.preventDefault(); if (!$("play").disabled) play(); } else if (ev.key === "n") { if (!$("step").disabled) stepOnce(); } else if (ev.key === "Escape") $("unfocus").click();
    });
    const embedded = window.L5_EMBEDDED_RUNS;
    if (embedded) {
      for (const el of document.querySelectorAll(".live-only, #editor .grid2, #editor .tools")) el.hidden = true;
      $("save-run").hidden = $("check-replay").hidden = $("runcard").hidden = $("damagecard").hidden = true;
      $("saved-pick").hidden = false; $("saved-pick").innerHTML = embedded.map((r, k) => `<option value="${k}">${r.title}</option>`).join("");
      $("saved-pick").addEventListener("change", () => showRecord(embedded[Number($("saved-pick").value)].record));
      showRecord(embedded[0].record); return;
    }
    try { S.m7 = (await api("/api/obstacle/m7", {})).layouts; S.live = true; } catch (e) { S.live = false; }
    if (!S.live) {
      $("mode-badge").textContent = "Saved runs only"; note("run-note", "No engine: press “Load run” to look at a saved run, or start the lab with Start Lab.cmd.");
      for (const el of document.querySelectorAll("#editor button, #editor select, #runcard button, #damagecard button")) el.disabled = true;
      window.l5ready = true; return;
    }
    $("m7").innerHTML += S.m7.map((l) => `<option value="${l.name}">${l.name} (${l.base.startsWith("patch") ? "patch" : l.base.slice(5) + " tiles"})</option>`).join("");
    await setLayout([{kind: "pore", shape: ["disc", 0.5, 0.5, 3.7]}]);
    await defaultPlan();
  }
  async function defaultPlan() { if (!S.plan.length) S.plan = (await api("/api/obstacle/cooling", {size: S.info.size, schedule: "fast"})).stages; planText(); }

  // For the checks: where a world point is on the screen, and the colour drawn there.
  function screenOf(x, y) { const r = $("map").getBoundingClientRect(), p = G.project(S.cam, x, y); return [r.left + p[0], r.top + p[1]]; }
  function pixel(x, y) {
    const c = $("map"), dpr = c.width / c.clientWidth, p = G.project(S.cam, x, y);
    return [...c.getContext("2d").getImageData(Math.round(p[0] * dpr), Math.round(p[1] * dpr), 1, 1).data];
  }
  document.addEventListener("DOMContentLoaded", init);
  return {S, api, render, drawMap, screenOf, pixel, pick, setLayout, showRecord, showPicture, focusRibbon, queued};
})();
