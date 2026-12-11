"use strict";
// Lab studio, stage L1. The page draws and explains; the Python engine (src/lab/session.py)
// decides every move. Events follow the format qlab-events/1 (docs/lab/design.md): the live
// stream and a saved run are the same list, so a run replays here without Python.
(() => {
  const G = AtlasGeometry;
  const $ = id => document.getElementById(id);
  const key = v => v.join(",");
  const ekey = e => e[0].join(",") + "|" + e[1];
  const STATUS_SHORT = {
    0: "can flip: click to flip by hand",
    1: "not a hexagon centre",
    2: "open: three tiles, but on the outline",
    3: "pinned tile in the hexagon",
    4: "forbidden by the four-level rule",
  };
  const OUTCOME = {
    accepted: "Accepted: the flip is kept",
    rejected: "Rejected: the flip is undone",
    flipped: "Flipped by hand",
    undone: "Undone: your last flip is taken back",
    redone: "Redone: the flip is made again",
    refused: "Refused",
    "no-hexagon": "Nothing to flip",
  };
  const COL = {bg: "#10292e", thick: "#427a82", thin: "#93b297", thickPin: "#2c5257", thinPin: "#5f7a62",
               edge: "#173a40", red: "#ff4d4d", can: "#ffd85e", forbid: "#ff9a3c", ok: "#5fd39a", bad: "#ff6b6b"};

  // Same 32-bit FNV-1a over the same canonical text as src/lab/session.py (checksum).
  function fnv1a(text) {
    let h = 0x811c9dc5;
    for (let i = 0; i < text.length; i++) { h ^= text.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
    return h >>> 0;
  }

  // ------------------------------------------------------------------ screen model
  class Model {
    constructor(snap) {
      this.name = snap.name; this.basis = snap.basis; this.periods = snap.periods;
      this.pp = snap.plane_periods; this.offset = snap.index_offset;
      this.tiles = snap.tiles.map((r, s) => ({s, base: r.slice(0, 5), i: r[5], j: r[6],
        present: !!snap.present[s], pinned: !!snap.pinned[s]}));
      if (this.pp) {
        const [[ax, ay], [bx, by]] = this.pp, det = ax * by - bx * ay;
        this.inv = [by / det, -bx / det, -ay / det, ax / det];
        this.copies = [];
        for (let m = -1; m <= 1; m++) for (let n = -1; n <= 1; n++)
          this.copies.push([m * ax + n * bx, m * ay + n * by, m === 0 && n === 0]);
      } else this.copies = [[0, 0, true]];
      for (const t of this.tiles) this.place(t);
      this.vertices = new Map();
      for (const [v, st, n] of snap.vertices) this.setVertex(v, st, n);
      this.mis = new Map();
      for (const e of snap.mismatches) this.addMis(e);
      this.energy = snap.energy; this.trials = snap.trials; this.flips = snap.flips;
      this.tally = Object.assign({}, snap.tally); this.nEvents = snap.n_events;
      this.curve = [[snap.n_events, snap.energy]];
    }
    proj(n) {
      let x = 0, y = 0;
      for (let a = 0; a < 5; a++) { x += n[a] * this.basis[a][0]; y += n[a] * this.basis[a][1]; }
      return [x, y];
    }
    // Shift that brings a point of the plane into the cell's fundamental parallelogram.
    wrapShift(x, y) {
      if (!this.pp) return [0, 0];
      const [a, b, c, d] = this.inv, fu = Math.floor(a * x + b * y), fv = Math.floor(c * x + d * y), P = this.pp;
      return [-(fu * P[0][0] + fv * P[1][0]), -(fu * P[0][1] + fv * P[1][1])];
    }
    polyOf(base, i, j) {
      const bi = base.slice(); bi[i]++;
      const bij = bi.slice(); bij[j]++;
      const bj = base.slice(); bj[j]++;
      const pts = [base, bi, bij, bj].map(n => this.proj(n));
      const cx = (pts[0][0] + pts[2][0]) / 2, cy = (pts[0][1] + pts[2][1]) / 2;
      const [sx, sy] = this.wrapShift(cx, cy);
      return {poly: pts.map(([x, y]) => [x + sx, y + sy]), c: [cx + sx, cy + sy]};
    }
    place(t) {
      const {poly, c} = this.polyOf(t.base, t.i, t.j);
      t.poly = poly; t.c = c; t.thick = [1, 4].includes((t.j - t.i + 5) % 5);
    }
    vpos(v) { const [x, y] = this.proj(v), [sx, sy] = this.wrapShift(x, y); return [x + sx, y + sy]; }
    setVertex(v, st, n) { this.vertices.set(key(v), {v, st, n, p: this.vpos(v)}); }
    addMis(e) {
      const a = this.proj(e[0]), f = this.basis[e[1]], b = [a[0] + f[0], a[1] + f[1]];
      const [sx, sy] = this.wrapShift((a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
      this.mis.set(ekey(e), [[a[0] + sx, a[1] + sy], [b[0] + sx, b[1] + sy]]);
    }
    index(v) { return v.reduce((s, x) => s + x, 0) + this.offset; }
    apply(ev) {
      this.nEvents = ev.n + 1; this.trials = ev.trials; this.flips = ev.flips;
      const label = ev.status === "DONE" ? ev.outcome : ev.status;
      this.tally[label] = (this.tally[label] || 0) + 1;
      if (!ev.changed) return;
      for (const [s, , nb] of ev.moves) { const t = this.tiles[s]; t.base = nb; this.place(t); }
      this.vertices.delete(key(ev.vertex));
      for (const [v, st, n] of ev.dots) this.setVertex(v, st, n);
      for (const e of ev.mismatch_before) this.mis.delete(ekey(e));
      for (const e of ev.mismatch_after) this.addMis(e);
      this.energy = ev.E; this.curve.push([ev.n + 1, ev.E]);
    }
    faceText() {
      let out = "";
      for (const t of this.tiles) out += t.present ? t.base.join(",") + "," + t.i + "," + t.j + ";" : "-;";
      return out;
    }
    checksum() { return fnv1a(this.faceText()); }
    bounds() {
      let b = [Infinity, Infinity, -Infinity, -Infinity];
      for (const t of this.tiles) if (t.present) for (const [x, y] of t.poly)
        b = [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)];
      return b;
    }
  }

  // Convex polygon test with the perimeter included (same rule as the learning studio atlas).
  function contains(points, x, y) {
    let pos = false, neg = false;
    for (let i = 0; i < points.length; i++) {
      const [ax, ay] = points[i], [bx, by] = points[(i + 1) % points.length];
      const cross = (bx - ax) * (y - ay) - (by - ay) * (x - ax);
      if (cross > 1e-9) pos = true;
      if (cross < -1e-9) neg = true;
      if (pos && neg) return false;
    }
    return true;
  }
  // The tile under a point of the plane (any periodic repeat); ties on a shared edge go to the
  // lower serial number.
  function pickTile(x, y) {
    if (!model) return null;
    let best = null;
    for (const [ox, oy] of model.copies) {
      const px = x - ox, py = y - oy;
      for (const t of model.tiles) {
        if (!t.present || (best && t.s > best.s)) continue;
        const p = t.poly;
        if (px < Math.min(p[0][0], p[1][0], p[2][0], p[3][0]) - 1e-9 || px > Math.max(p[0][0], p[1][0], p[2][0], p[3][0]) + 1e-9) continue;
        if (contains(p, px, py) && (!best || t.s < best.s)) best = t;
      }
    }
    return best;
  }
  function pickVertex(x, y, radius) {
    if (!model) return null;
    let best = null, bestD = radius;
    for (const entry of model.vertices.values()) for (const [ox, oy] of model.copies) {
      const d = Math.hypot(entry.p[0] + ox - x, entry.p[1] + oy - y);
      if (d <= bestD) { bestD = d; best = entry; }
    }
    return best;
  }

  // ------------------------------------------------------------------ state of the page
  let model = null, mode = "none", run = null, cursor = 0, current = null, selected = null, hover = null;
  const queue = []; let inflight = null, playing = false, check = null, log = [];
  // Flips that Undo can take back (newest last) and flips that Redo can make again. An undo
  // or redo is not pushed as a new flip; any other flip clears the redo list.
  let undoStack = [], redoStack = [];
  const map = $("map"), ctx = map.getContext("2d");
  const cam = {x: 0, y: 0, z: 40, w: 1, h: 1}; let dpr = 1, pending = false, userMoved = false, noDots = false;

  function setMode(next) {
    mode = next;
    const badge = $("mode-badge");
    badge.className = "badge " + (next === "live" ? "live" : next === "replay" ? "replay" : "");
    badge.textContent = next === "live" ? "Live engine" : next === "replay" ? "Replay of a saved run" : "No engine";
    for (const id of ["source-control", "seed-control", "open", "undo", "redo", "measure"])
      $(id).style.display = next === "live" ? "" : "none";
    $("timeline").hidden = next !== "replay";
    $("temp").disabled = $("temp-range").disabled = next !== "live";
  }

  // ------------------------------------------------------------------ engine access
  async function api(path, body) {
    const r = await fetch(path, body === undefined ? {} : {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
    const data = await r.json();
    if (!r.ok || data.error) throw Error(data.error || r.statusText);
    return data;
  }
  const temperature = () => Math.max(0, Number($("temp").value) || 0);
  function expectChecksum(events, value) {
    if (events.length) check = {n: events[events.length - 1].n, value};
  }
  async function fetchTrials(count, untilFlips) {
    if (inflight) return inflight;
    inflight = api("/api/trials", {count, temperature: temperature(), until_flips: untilFlips})
      .then(r => { queue.push(...r.events); expectChecksum(r.events, r.checksum); return r; })
      .finally(() => { inflight = null; });
    return inflight;
  }
  async function nextEvent() {
    if (mode === "replay") return cursor < run.events.length ? run.events[cursor++] : null;
    if (mode !== "live") return null;
    if (!queue.length) await fetchTrials(1);
    return queue.shift() || null;
  }

  // ------------------------------------------------------------------ applying and staging
  function commit(ev) {
    model.apply(ev);
    if (mode === "live") {
      log.push(ev);
      if (ev.changed && ev.kind === "undo") redoStack.push(ev);
      else if (ev.changed && ev.kind === "redo") undoStack.push(ev);
      else if (ev.changed) { undoStack.push(ev); redoStack = []; }
      updateUndoButtons();
    }
    if (check && ev.n === check.n) {
      const ok = model.checksum() === check.value;
      setSync(ok, ok ? `Screen = engine, last checked at move ${ev.n + 1} (checksum ${check.value.toString(16)})`
                     : `MISMATCH after move ${ev.n + 1}: screen ${model.checksum().toString(16)}, engine ${check.value.toString(16)}`);
      check = null;
    }
    if (mode === "replay" && cursor === run.events.length) checkEnd();
  }
  function checkEnd() {
    const ok = model.checksum() === run.final_checksum;
    setSync(ok, ok ? `End of run: screen = recorded final state (checksum ${run.final_checksum.toString(16)})`
                   : `End of run: screen ${model.checksum().toString(16)} differs from the record ${run.final_checksum.toString(16)}`);
  }
  function setSync(ok, text) { const el = $("sync"); el.textContent = text; el.className = "sync " + (ok ? "ok" : "bad"); }
  function begin(ev) { current = {ev, stage: 0}; refresh(); }
  function advance() {
    const ev = current.ev;
    // only a flip that is carried out (and then kept or undone) has a trial stage to show
    current.stage = current.stage === 0 && ev.moves ? 1 : 2;
    if (current.stage === 2) commit(ev);
    refresh();
  }
  function finished() { return !current || current.stage === 2; }
  async function step() {
    if (!model) return;
    if (!finished()) return advance();
    const ev = await nextEvent();
    if (ev) begin(ev);
  }

  // ------------------------------------------------------------------ playing
  let lastTime = 0, due = 0, stageClock = 0;
  function play(on) {
    playing = on; $("play").textContent = on ? "Pause" : "Play";
    if (on) { lastTime = performance.now(); due = 0; stageClock = 0; requestAnimationFrame(tick); }
  }
  function tick(now) {
    if (!playing) return;
    const dt = Math.min(0.25, (now - lastTime) / 1000); lastTime = now;
    const speed = Number($("speed").value), skip = $("skip").checked;
    // Keep the engine at most about 0.15 s of moves ahead of the screen, so a pause or a new
    // temperature takes effect at once (settle() shows what is already made).
    if (mode === "live" && queue.length < Math.max(4, speed * 0.15) && !inflight)
      fetchTrials(Math.min(2000, Math.max(1, Math.ceil(speed * 0.15 * (skip ? 3 : 1))))).catch(showError);
    if (mode === "replay" && cursor >= run.events.length && finished()) { play(false); refresh(); return; }
    if (speed <= 3) {
      stageClock += dt;
      if (stageClock >= 1 / (3 * speed)) {
        stageClock = 0;
        if (!finished()) advance();
        else {
          let ev = takeQueued();
          while (ev && skip && !ev.cube) { commit(ev); current = {ev, stage: 2}; ev = takeQueued(); }
          if (ev) begin(ev); else refresh();
        }
      }
    } else {
      if (!finished()) advance();
      due += speed * dt;
      let budget = 20000, last = null;
      while (due >= 1 && budget-- > 0) {
        const ev = takeQueued();
        if (!ev) { due = Math.min(due, 1); break; }
        commit(ev); last = ev;
        if (!(skip && !ev.cube)) due -= 1;
      }
      if (last) { current = {ev: last, stage: 2}; refresh(); }
    }
    requestAnimationFrame(tick);
  }
  // Show every move the engine has already made, so the next move uses the current settings
  // and a saved run holds nothing that was not shown.
  async function settle() {
    if (mode !== "live") return;
    if (inflight) await inflight.catch(() => {});
    if (queue.length || (current && current.stage < 2)) { drain(); refresh(); }
  }
  function takeQueued() {
    if (mode === "replay") return cursor < run.events.length ? run.events[cursor++] : null;
    return queue.shift() || null;
  }
  function drain() {
    if (!finished()) { current.stage = 2; commit(current.ev); }
    let ev;
    while ((ev = queue.shift())) { commit(ev); current = {ev, stage: 2}; }
  }

  // ------------------------------------------------------------------ actions
  async function openSource() {
    play(false);
    try {
      const snap = await api("/api/open", {source: $("source").value, seed: Number($("seed").value) || 0, temperature: temperature()});
      queue.length = 0; check = null; log = []; undoStack = []; redoStack = [];
      load(snap);
    } catch (e) { showError(e); }
  }
  function load(snap) {
    model = new Model(snap); current = null; selected = null; hover = null;
    undoStack = []; redoStack = []; updateUndoButtons();
    fitView(); setSync(true, "Screen and engine: not compared yet"); $("sync").className = "sync";
    refresh();
  }
  async function flipByHand(v, kind = "click") {
    play(false);
    if (inflight) await inflight.catch(() => {});
    drain();
    try {
      const r = await api("/api/flip", {vertex: v, kind});
      expectChecksum(r.events, r.checksum);
      const ev = r.events[0];
      current = {ev, stage: 2}; commit(ev); refresh();
      return ev;
    } catch (e) { showError(e); return null; }
  }
  // Take back the newest flip still standing: flip again at its new centre. All later flips
  // have been taken back already (stack order), so that hexagon is still there.
  async function undo() {
    if (mode !== "live") return;
    play(false);
    if (inflight) await inflight.catch(() => {});
    drain();
    const last = undoStack.pop();
    if (last) {
      const ev = await flipByHand(last.new_vertex, "undo");
      if (!ev || !ev.changed) undoStack.push(last);  // refused or failed: keep it for another try
    }
    updateUndoButtons();
  }
  async function redo() {
    if (mode !== "live") return;
    play(false);
    if (inflight) await inflight.catch(() => {});
    drain();
    const back = redoStack.pop();
    if (back) {
      const ev = await flipByHand(back.new_vertex, "redo");
      if (!ev || !ev.changed) redoStack.push(back);
    }
    updateUndoButtons();
  }
  function updateUndoButtons() {
    $("undo").disabled = !undoStack.length; $("redo").disabled = !redoStack.length;
    $("undo").title = undoStack.length ? `Take back flip #${undoStack[undoStack.length - 1].n + 1} (${undoStack.length} can be taken back)` : "No flip to take back";
    $("redo").title = redoStack.length ? `Make again the flip taken back last (${redoStack.length} can be made again)` : "Nothing to redo";
  }
  async function measure() {
    play(false);
    if (inflight) await inflight.catch(() => {});
    drain(); refresh();
    $("measures").textContent = "Measuring…";
    try {
      const r = await api("/api/measures");
      const m = r.measures, rows = [
        ["Mismatches (single)", m.violations_single], ["Index values present", m.index_values],
        ["Perp-space width W²", m.W2], ["Window excess (minimax)", m.window_excess],
        ["Outside window (minimax)", m.window_outside_minimax], ["Foreign vertex stars", m.foreign_star_fraction],
        ["Flippable fraction", m.flippable_fraction], ["Strain |E|", m.strain_norm],
        ["C-cluster ratio", m.c_cluster_ratio]];
      for (const k of Object.keys(m).filter(k => k.startsWith("peak_"))) rows.push(["Peak " + k.slice(5).replaceAll("_", ","), m[k]]);
      $("measures").innerHTML = `<p>At move ${r.n_events} (energy ${r.energy}).</p><table>` +
        rows.filter(([, v]) => v !== undefined).map(([k, v]) => `<tr><td>${k}</td><td class="n">${fmt(v)}</td></tr>`).join("") + "</table>";
    } catch (e) { $("measures").textContent = String(e.message || e); }
  }
  function download(name, text) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], {type: "application/json"}));
    a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }
  async function saveRun() {
    try {
      const data = mode === "live" ? await api("/api/run") : run;
      if (!data) return;
      const stamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-");
      download(`qlab-run-${data.initial.name}-${stamp}.json`, JSON.stringify(data));
    } catch (e) { showError(e); }
  }
  function loadRun(data) {
    if (data.format !== "qlab-run/1") throw Error("Not a lab run file (format qlab-run/1).");
    play(false); queue.length = 0; check = null;
    run = data; cursor = 0; setMode("replay"); load(run.initial);
    $("scrub").max = run.events.length; refresh();
  }
  function scrubTo(k) {
    k = Math.max(0, Math.min(run.events.length, k));
    model = new Model(run.initial);
    for (cursor = 0; cursor < k; cursor++) commit(run.events[cursor]);
    current = k ? {ev: run.events[k - 1], stage: 2} : null;
    if (k === run.events.length) checkEnd();
    refresh();
  }
  function showError(e) { $("why").textContent = "Engine error: " + (e.message || e); }

  // ------------------------------------------------------------------ drawing the tiling
  function resize() {
    const r = map.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return;
    dpr = Math.min(2, window.devicePixelRatio || 1);
    cam.w = r.width; cam.h = r.height;
    map.width = Math.round(r.width * dpr); map.height = Math.round(r.height * dpr);
    if (!userMoved && model) fitView(); else schedule();
  }
  function fitView() {
    if (!model || cam.w < 2) return;
    const b = model.bounds();
    Object.assign(cam, G.fit(b, cam.w, cam.h, 24));
    userMoved = false; schedule();
  }
  function schedule() { if (!pending) { pending = true; requestAnimationFrame(draw); } }
  function trace(path, poly, ox, oy) {
    poly.forEach(([x, y], k) => { const [px, py] = G.project(cam, x + ox, y + oy); k ? path.lineTo(px, py) : path.moveTo(px, py); });
    path.closePath();
  }
  function visibleCopies() {
    if (model.copies.length === 1) return model.copies;
    const b = model.bounds(), [x0, y1] = G.world(cam, 0, 0), [x1, y0] = G.world(cam, cam.w, cam.h);
    return model.copies.filter(([ox, oy]) => b[2] + ox >= x0 && b[0] + ox <= x1 && b[3] + oy >= y0 && b[1] + oy <= y1);
  }
  function draw() {
    pending = false;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = COL.bg; ctx.fillRect(0, 0, cam.w, cam.h);
    if (!model) return;
    const copies = visibleCopies();
    const ev = current && current.ev, stage = current ? current.stage : -1;
    const trialTiles = ev && ev.moves && stage === 1 ? new Set(ev.moves.map(m => m[0])) : null;
    for (const [ox, oy, main] of copies) {
      ctx.globalAlpha = main ? 1 : 0.5;
      const paths = {thick: new Path2D(), thin: new Path2D(), thickPin: new Path2D(), thinPin: new Path2D()}, outline = new Path2D();
      for (const t of model.tiles) {
        if (!t.present) continue;
        const p = paths[(t.thick ? "thick" : "thin") + (t.pinned ? "Pin" : "")];
        trace(p, t.poly, ox, oy); trace(outline, t.poly, ox, oy);
      }
      for (const k of Object.keys(paths)) { ctx.fillStyle = COL[k]; ctx.fill(paths[k]); }
      ctx.strokeStyle = COL.edge; ctx.lineWidth = 1; ctx.stroke(outline);
      // the trial flip: the three tiles drawn at their new places, over the old ones
      if (trialTiles) {
        const tp = new Path2D();
        for (const [s, , nb] of ev.moves) {
          const t = model.tiles[s], {poly} = model.polyOf(nb, t.i, t.j);
          const one = new Path2D(); trace(one, poly, ox, oy);
          ctx.fillStyle = t.thick ? "#5d9ea6" : "#b6d6b9"; ctx.fill(one); tp.addPath(one);
        }
        ctx.setLineDash([5, 4]); ctx.strokeStyle = "#fff3ba"; ctx.lineWidth = 2; ctx.stroke(tp); ctx.setLineDash([]);
      }
    }
    // Second pass, after every repeat's tiles: lines and marks, so no faded repeat paints over
    // a red edge on the cell's border.
    for (const [ox, oy, main] of copies) {
      ctx.globalAlpha = main ? 1 : 0.5;
      // mismatches (red); during a trial the hexagon's own edges show the trial values
      const red = new Path2D(), hidden = trialTiles ? new Set(ev.mismatch_before.map(ekey)) : null;
      for (const [k, [a, b]] of model.mis) {
        if (hidden && hidden.has(k)) continue;
        const [ax, ay] = G.project(cam, a[0] + ox, a[1] + oy), [bx, by] = G.project(cam, b[0] + ox, b[1] + oy);
        red.moveTo(ax, ay); red.lineTo(bx, by);
      }
      if (trialTiles) for (const e of ev.mismatch_after) {
        const a = model.proj(e[0]), f = model.basis[e[1]], b = [a[0] + f[0], a[1] + f[1]];
        const [sx, sy] = model.wrapShift((a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
        const [ax, ay] = G.project(cam, a[0] + sx + ox, a[1] + sy + oy), [bx, by] = G.project(cam, b[0] + sx + ox, b[1] + sy + oy);
        red.moveTo(ax, ay); red.lineTo(bx, by);
      }
      ctx.strokeStyle = COL.red; ctx.lineWidth = Math.max(2, Math.min(5, cam.z * 0.07)); ctx.lineCap = "round"; ctx.stroke(red);
      // after a flip: the mismatches it removed, dashed and faint, so a mismatch that moved is seen to move
      if (ev && ev.changed && stage === 2) {
        const now = new Set(ev.mismatch_after.map(ekey)), gone = new Path2D();
        for (const e of ev.mismatch_before) {
          if (now.has(ekey(e))) continue;
          const a = model.proj(e[0]), f = model.basis[e[1]], b = [a[0] + f[0], a[1] + f[1]];
          const [sx, sy] = model.wrapShift((a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
          const [ax, ay] = G.project(cam, a[0] + sx + ox, a[1] + sy + oy), [bx, by] = G.project(cam, b[0] + sx + ox, b[1] + sy + oy);
          gone.moveTo(ax, ay); gone.lineTo(bx, by);
        }
        ctx.setLineDash([3, 4]); ctx.globalAlpha *= 0.6; ctx.stroke(gone); ctx.globalAlpha = main ? 1 : 0.5; ctx.setLineDash([]);
      }
      // dots on the vertices that can flip, rings where the four-level rule forbids it
      if (cam.z >= 9 && !noDots) {
        const r = Math.max(2.2, Math.min(5.5, cam.z * 0.085)), can = new Path2D(), forbid = new Path2D();
        for (const {p, st} of model.vertices.values()) {
          if (st !== 0 && st !== 4) continue;
          const [x, y] = G.project(cam, p[0] + ox, p[1] + oy);
          if (x < -10 || y < -10 || x > cam.w + 10 || y > cam.h + 10) continue;
          const path = st === 0 ? can : forbid; path.moveTo(x + r, y); path.arc(x, y, r, 0, 2 * Math.PI);
        }
        ctx.fillStyle = COL.can; ctx.fill(can);
        ctx.strokeStyle = COL.forbid; ctx.lineWidth = 1.8; ctx.stroke(forbid);
      }
      // the current move
      if (ev) {
        if (ev.cube) {
          const hex = new Path2D();
          for (const [s] of ev.cube.tiles) trace(hex, model.tiles[s].poly, ox, oy);
          const colour = stage < 2 ? "#ffffff" : ev.outcome === "rejected" ? COL.bad : ev.outcome === "refused" ? "#c0c8c6" : COL.ok;
          if (stage !== 1) { ctx.strokeStyle = colour; ctx.lineWidth = 2.5; ctx.setLineDash(stage === 0 ? [4, 3] : []); ctx.stroke(hex); ctx.setLineDash([]); }
        }
        const centre = ev.changed && stage === 2 ? ev.new_vertex : ev.vertex;
        const [vx, vy] = model.vpos(centre), [x, y] = G.project(cam, vx + ox, vy + oy);
        ctx.beginPath(); ctx.arc(x, y, Math.max(7, Math.min(13, cam.z * 0.2)), 0, 2 * Math.PI);
        ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 2.5; ctx.stroke();
      }
      if (selected) { const s = new Path2D(); trace(s, selected.poly, ox, oy); ctx.strokeStyle = "#d9b8ff"; ctx.lineWidth = 2.5; ctx.stroke(s); }
      if (hover && hover.p) {
        const [x, y] = G.project(cam, hover.p[0] + ox, hover.p[1] + oy);
        ctx.beginPath(); ctx.arc(x, y, Math.max(6, cam.z * 0.14), 0, 2 * Math.PI); ctx.strokeStyle = "#9ee6ff"; ctx.lineWidth = 2; ctx.stroke();
      }
    }
    ctx.globalAlpha = 1;
  }

  // ------------------------------------------------------------------ panels
  const fmt = v => typeof v === "number" ? (Number.isInteger(v) ? v.toLocaleString("en-US") : v.toFixed(4)) : String(v);
  const signed = d => (d > 0 ? "+" : "") + d;
  function refresh() {
    schedule(); renderDecision(); renderTally(); renderCube(); renderCurve();
    if (mode === "replay") {
      $("scrub").value = cursor; $("scrub-label").textContent = `${cursor} / ${run.events.length}`;
      if (current && current.ev.T != null) $("temp").value = $("temp-range").value = current.ev.T;
      if (cursor < run.events.length) { $("sync").className = "sync"; $("sync").textContent = `Replay at move ${cursor} of ${run.events.length}; checked against the recorded final state at the end`; }
    }
  }
  function renderDecision() {
    const stages = [...$("stages").children];
    if (!current) {
      stages.forEach(li => li.classList.remove("on"));
      $("move-no").textContent = ""; $("why").textContent = "";
      $("decision").innerHTML = mode === "none"
        ? "<dt>No engine</dt><dd>Start the lab with <b>Start Lab.cmd</b> for live moves, or use <b>Load run</b> to replay a saved run.</dd>"
        : "<dt>Waiting</dt><dd>Press <b>Next step</b> for a Monte Carlo trial" + (mode === "live" ? ", or click a yellow dot to flip by hand." : ".") + "</dd>";
      return;
    }
    const {ev, stage} = current;
    stages.forEach(li => li.classList.toggle("on", Number(li.dataset.s) === stage));
    $("move-no").textContent = `#${ev.n + 1} · ${{click: "by hand", undo: "undo", redo: "redo"}[ev.kind] || "Monte Carlo trial"}`;
    const rows = [];
    if (ev.kind === "trial") rows.push(["Temperature", ev.T.toFixed(2)]);
    rows.push(["Picked vertex", `[${ev.vertex.join(", ")}] · index ${ev.index} · ${ev.n_tiles} tiles meet` + (ev.slot != null ? ` · ${ev.slot + 1} of ${model.vertices.size}` : "")]);
    rows.push(["Can it flip?", ev.status === "DONE" ? "Yes: three tiles close up a hexagon" : "No: " + STATUS_SHORT[{NOT_THREEFOLD: 1, OPEN: 2, PINNED: 3, FORBIDDEN: 4}[ev.status]]]);
    if (ev.cube && (stage >= 1 || !ev.moves)) {
      // shown as the opposite cube corner (centre + signs); the stored name of a periodic image in small type
      const far = ev.vertex.slice();
      for (const [f, sg] of Object.entries(ev.cube.signs)) far[Number(f)] += sg;
      const stored = far.join(",") === ev.new_vertex.join(",") ? "" : ` <small class="small">(stored as [${ev.new_vertex.join(", ")}])</small>`;
      const moves = Object.entries(ev.cube.signs).map(([f, sg]) => `${sg > 0 ? "+" : "−"}e${f}`).join(" ");
      rows.push([ev.moves ? "New centre" : "Would-be centre", `[${far.join(", ")}] = picked ${moves} · index ${ev.new_index}${stored}`]);
    }
    if (ev.dE != null && stage >= 1) {
      rows.push(["Mismatches on the hexagon", `${ev.mismatch_before.length} before → ${ev.mismatch_after.length} after`]);
      rows.push(["Energy change ΔE", signed(ev.dE)]);
      if (ev.kind === "trial") {
        rows.push(["Acceptance min(1, e^(−ΔE/T))", ev.p_accept.toFixed(4)]);
        rows.push(["Random number r", ev.draw == null ? "not drawn (ΔE ≤ 0)" : ev.draw.toFixed(4)]);
      }
    }
    if (stage === 2) {
      rows.push(["Outcome", `<span class="out ${ev.outcome}">${OUTCOME[ev.outcome]}</span>`]);
      rows.push(["Energy", `${ev.E}` + (ev.changed ? ` (was ${ev.e_before})` : "")]);
    }
    $("decision").innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("");
    $("why").textContent = stage === 2 ? ev.why
      : stage === 1 ? "Trial flip (dashed): each tile moves to the opposite face of the cube. Red edges on the hexagon's edges (six outline, three inner) are the mismatches the flip would have."
      : ev.kind === "trial" ? `The engine picked one vertex at random among all ${model.vertices.size} vertices (white ring).`
      : "You picked this vertex.";
  }
  function renderTally() {
    const t = model ? model.tally : {}, n = model ? model.vertices.size : 1, g = k => t[k] || 0;
    const allowed = g("accepted") + g("rejected");
    const rows = model ? [
      ["Monte Carlo trials", model.trials, `${(model.trials / n).toFixed(2)} sweeps`],
      ["… not a hexagon centre", g("NOT_THREEFOLD") + g("OPEN"), ""],
      ["… forbidden (four-level rule)", g("FORBIDDEN"), ""],
      ["… pinned", g("PINNED"), ""],
      ["… rejected by Metropolis", g("rejected"), ""],
      ["… accepted", g("accepted"), allowed ? `${(100 * g("accepted") / allowed).toFixed(1)} % of allowed flips` : ""],
      ["Flipped by hand", g("flipped"), ""],
      ["Undone / redone", g("undone") + " / " + g("redone"), ""],
      ["Energy E (red edges)", model.energy, `${(model.energy / model.tiles.length).toFixed(4)} per tile`],
      ["Red edges on screen", model.mis.size, model.mis.size === model.energy ? "= E" : "≠ E (error)"],
    ] : [];
    $("tally").innerHTML = rows.map(([a, b, c]) => `<tr><td>${a}</td><td class="n">${fmt(b)}</td><td class="small">${c}</td></tr>`).join("");
  }

  // ------------------------------------------------------------------ the lifted flip
  const svgNS = "http://www.w3.org/2000/svg", cube = $("cube"), flat = $("flat");
  let yaw = -0.68, pitch = -0.51;
  function el(name, attrs, text) {
    const e = document.createElementNS(svgNS, name);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (text !== undefined) e.textContent = text;
    return e;
  }
  const FACE = ["#79b8a2", "#e7bb77", "#a29ece"];
  function cubeModel(ev) {
    const c = ev.cube.centre, fams = Object.keys(ev.cube.signs).map(Number), sg = ev.cube.signs;
    const add = (n, f, s) => { const m = n.slice(); m[f] += s; return m; };
    const far = fams.reduce((n, f) => add(n, f, sg[f]), c);
    const lower = c.map((x, a) => fams.includes(a) ? Math.min(x, far[a]) : x);
    const local = n => fams.map(f => n[f] - lower[f]);
    const faces = after => ev.cube.tiles.map(([s, i, j], k) => {
      const o = after ? far : c, d = after ? -1 : 1;
      const a = add(o, i, d * sg[i]), b = add(a, j, d * sg[j]), e = add(o, j, d * sg[j]);
      return {s, k, corners: [o, a, b, e]};
    });
    return {fams, local, before: faces(false), after: faces(true), c, far};
  }
  function renderCube() {
    cube.replaceChildren(); flat.replaceChildren();
    if (!current || !current.ev.cube) {
      $("cube-label").textContent = current ? "No hexagon here, so there is no cube to show." : "";
      return;
    }
    const {ev, stage} = current, m = cubeModel(ev);
    const showAfter = stage === 1 || (stage === 2 && ev.changed);
    const faces = showAfter ? m.after : m.before, centre = showAfter ? m.far : m.c;
    const persp = p => {
      const [x, y, z] = p.map(v => v - 0.5);
      const u = Math.cos(yaw) * x + Math.sin(yaw) * z, w = -Math.sin(yaw) * x + Math.cos(yaw) * z;
      return [120 + u * 92, 98 - (Math.cos(pitch) * y - Math.sin(pitch) * w) * 92, Math.sin(pitch) * y + Math.cos(pitch) * w];
    };
    for (let b = 0; b < 8; b++) for (let a = 0; a < 3; a++) if (!((b >> a) & 1)) {
      const p = [0, 1, 2].map(k => (b >> k) & 1), q = p.slice(); q[a] = 1;
      const [x1, y1] = persp(p), [x2, y2] = persp(q);
      cube.append(el("line", {x1, y1, x2, y2, stroke: "#5f7f80", "stroke-dasharray": "3 3"}));
    }
    const drawn = faces.map(f => { const pts = f.corners.map(n => persp(m.local(n))); return {f, pts, depth: pts.reduce((s, p) => s + p[2], 0) / 4}; })
      .sort((a, b) => a.depth - b.depth);
    for (const {f, pts} of drawn)
      cube.append(el("polygon", {points: pts.map(p => p[0] + "," + p[1]).join(" "), fill: FACE[f.k], "fill-opacity": 0.75, stroke: "#10292e", "stroke-width": 1.5}));
    const [cx, cy] = persp(m.local(centre));
    cube.append(el("circle", {cx, cy, r: 5, fill: "#10292e", stroke: "#fff", "stroke-width": 2}));
    m.fams.forEach((f, a) => {
      const u = [0, 0, 0]; u[a] = 1;
      const o = persp([0, 0, 0]), e = persp(u), x2 = 26 + (e[0] - o[0]) * 0.2, y2 = 176 + (e[1] - o[1]) * 0.2;
      cube.append(el("line", {x1: 26, y1: 176, x2, y2, stroke: "#cfe", "stroke-width": 1.5}));
      cube.append(el("text", {x: 26 + (x2 - 26) * 1.6, y: 180 + (y2 - 176) * 1.6, fill: "#cfe", "font-size": 11, "text-anchor": "middle"}, "n" + f));
    });
    // the same three faces in the plane (unwrapped projection)
    const all = [...m.before, ...m.after].flatMap(f => f.corners.map(n => model.proj(n)));
    const xs = all.map(p => p[0]), ys = all.map(p => p[1]);
    const bx = [Math.min(...xs), Math.max(...xs)], by = [Math.min(...ys), Math.max(...ys)];
    const sc = Math.min(200 / (bx[1] - bx[0]), 160 / (by[1] - by[0]));
    const P = n => { const [x, y] = model.proj(n); return [120 + (x - (bx[0] + bx[1]) / 2) * sc, 100 - (y - (by[0] + by[1]) / 2) * sc]; };
    for (const f of faces) flat.append(el("polygon", {points: f.corners.map(n => P(n).join(",")).join(" "), fill: FACE[f.k], "fill-opacity": 0.8, stroke: "#10292e", "stroke-width": 1.5}));
    const [fx, fy] = P(centre);
    flat.append(el("circle", {cx: fx, cy: fy, r: 5, fill: "#10292e", stroke: "#fff", "stroke-width": 2}));
    flat.append(el("text", {x: 8, y: 16, fill: "#cfe", "font-size": 11}, showAfter ? (stage === 1 ? "trial (after)" : "after") : stage === 2 ? "before (kept)" : "before"));
    $("cube-label").textContent = `Families n${m.fams.join(", n")} · centre [${(showAfter ? m.far : m.c).join(", ")}] · tiles ${ev.cube.tiles.map(t => t[0]).join(", ")}. A flip moves the centre to the opposite corner of the cube.`;
  }
  let drag3 = null;
  cube.addEventListener("pointerdown", e => { drag3 = {x: e.clientX, y: e.clientY, yaw, pitch}; cube.setPointerCapture(e.pointerId); });
  cube.addEventListener("pointermove", e => { if (!drag3) return; yaw = drag3.yaw + (e.clientX - drag3.x) * 0.012; pitch = Math.max(-1.5, Math.min(1.5, drag3.pitch + (e.clientY - drag3.y) * 0.012)); renderCube(); });
  cube.addEventListener("pointerup", () => { drag3 = null; });

  // ------------------------------------------------------------------ energy curve
  const curve = $("curve"), cctx = curve.getContext("2d");
  function renderCurve() {
    const r = curve.getBoundingClientRect(), w = Math.max(1, r.width), h = Math.max(1, r.height);
    curve.width = Math.round(w * dpr); curve.height = Math.round(h * dpr);
    cctx.setTransform(dpr, 0, 0, dpr, 0, 0); cctx.clearRect(0, 0, w, h);
    if (!model) return;
    const pts = model.curve, tMax = Math.max(1, model.nEvents), eMax = Math.max(4, ...pts.map(p => p[1]));
    const X = t => 30 + (w - 36) * t / tMax, Y = e => h - 14 - (h - 22) * e / eMax;
    cctx.strokeStyle = "#2a4d55"; cctx.beginPath(); cctx.moveTo(30, 6); cctx.lineTo(30, h - 14); cctx.lineTo(w - 6, h - 14); cctx.stroke();
    cctx.fillStyle = "#9fb8b4"; cctx.font = "10px Segoe UI, sans-serif";
    cctx.fillText(String(eMax), 4, 12); cctx.fillText("0", 18, h - 12); const sweeps = model.trials / Math.max(1, model.vertices.size);
    cctx.textAlign = "right"; cctx.fillText(`${model.nEvents.toLocaleString("en-US")} moves (trials and hand flips) · ${sweeps.toFixed(2)} sweeps`, w - 6, h - 2); cctx.textAlign = "left";
    cctx.strokeStyle = "#ffd85e"; cctx.lineWidth = 1.5; cctx.beginPath();
    pts.forEach(([t, e], k) => { if (k) cctx.lineTo(X(t), Y(pts[k - 1][1])); k ? cctx.lineTo(X(t), Y(e)) : cctx.moveTo(X(t), Y(e)); });
    cctx.lineTo(X(model.nEvents), Y(model.energy)); cctx.stroke();
    $("curve-label").textContent = `E = ${model.energy}`;
  }

  // ------------------------------------------------------------------ inspector and pointer
  function describeVertex(entry) {
    return `<b>Vertex</b> [${entry.v.join(", ")}]<br>index ${model.index(entry.v)} · ${entry.n} tiles meet<br>${STATUS_SHORT[entry.st]}`;
  }
  function describeTile(t) {
    const s = t.base.reduce((a, b) => a + b, 0) + model.offset;
    return `<b>Tile ${t.s}</b> · ${t.thick ? "thick (72°)" : "thin (36°)"}${t.pinned ? " · pinned" : ""}<br>families n${t.i}, n${t.j} · lowest corner [${t.base.join(", ")}]<br>corner indices ${s}, ${s + 1}, ${s + 1}, ${s + 2}`;
  }
  const vertexRadius = () => Math.max(0.2, 11 / cam.z);
  let drag = null;
  map.addEventListener("pointerdown", e => { drag = {id: e.pointerId, x: e.clientX, y: e.clientY, cx: cam.x, cy: cam.y, moved: false}; map.setPointerCapture(e.pointerId); });
  map.addEventListener("pointermove", e => {
    const r = map.getBoundingClientRect(), px = e.clientX - r.left, py = e.clientY - r.top;
    if (drag && drag.id === e.pointerId) {
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (Math.hypot(dx, dy) > 3) drag.moved = true;
      if (drag.moved) { userMoved = true; cam.x = drag.cx - dx / cam.z; cam.y = drag.cy + dy / cam.z; schedule(); return; }
    }
    if (!model) return;
    const [x, y] = G.world(cam, px, py), v = pickVertex(x, y, vertexRadius());
    const tip = $("tip");
    if (v) { hover = v; tip.innerHTML = describeVertex(v); }
    else { hover = null; const t = pickTile(x, y); tip.innerHTML = t ? describeTile(t) : ""; }
    tip.hidden = !tip.innerHTML; tip.style.left = Math.min(px + 14, cam.w - 240) + "px"; tip.style.top = (py + 14) + "px";
    schedule();
  });
  map.addEventListener("pointerleave", () => { $("tip").hidden = true; hover = null; schedule(); });
  map.addEventListener("pointerup", e => {
    if (!drag || drag.id !== e.pointerId) return;
    const moved = drag.moved; drag = null;
    if (moved || !model) return;
    const r = map.getBoundingClientRect(), [x, y] = G.world(cam, e.clientX - r.left, e.clientY - r.top);
    const v = pickVertex(x, y, vertexRadius());
    if (v) {
      $("inspect").innerHTML = describeVertex(v);
      if (mode === "live" && v.n === 3) return flipByHand(v.v);
      if (mode === "live") { $("why").textContent = `This vertex cannot flip: ${STATUS_SHORT[v.st]}.`; return; }
      return;
    }
    selected = pickTile(x, y);
    $("inspect").innerHTML = selected ? describeTile(selected) : "Empty space.";
    schedule();
  });
  map.addEventListener("wheel", e => {
    e.preventDefault();
    const r = map.getBoundingClientRect();
    G.zoomAt(cam, e.clientX - r.left, e.clientY - r.top, Math.exp(-e.deltaY * 0.0015), 2, 400); userMoved = true; schedule();
  }, {passive: false});
  $("zoom-in").onclick = () => { G.zoomAt(cam, cam.w / 2, cam.h / 2, 1.4, 2, 400); schedule(); };
  $("zoom-out").onclick = () => { G.zoomAt(cam, cam.w / 2, cam.h / 2, 1 / 1.4, 2, 400); schedule(); };
  $("fit").onclick = fitView;

  // ------------------------------------------------------------------ controls
  $("temp-range").oninput = () => { $("temp").value = $("temp-range").value; settle(); };
  $("temp").oninput = () => { $("temp-range").value = $("temp").value; settle(); };
  $("step").onclick = () => { play(false); step().catch(showError); };
  $("play").onclick = () => { if (playing) { play(false); settle(); } else play(true); };
  $("undo").onclick = () => undo();
  $("redo").onclick = () => redo();
  $("open").onclick = openSource;
  $("measure").onclick = measure;
  $("save-run").onclick = saveRun;
  $("load-run").onchange = async e => {
    const file = e.target.files[0]; if (!file) return;
    try { loadRun(JSON.parse(await file.text())); } catch (err) { showError(err); }
    e.target.value = "";
  };
  $("scrub").oninput = () => { play(false); scrubTo(Number($("scrub").value)); };
  $("back").onclick = () => { play(false); scrubTo(cursor - 1); };
  $("fwd").onclick = () => { play(false); step(); };
  document.addEventListener("keydown", e => {
    if (e.target.tagName === "INPUT" || e.target.tagName === "SELECT") return;
    if (e.key === " " || e.key === "n") { e.preventDefault(); play(false); step().catch(showError); }
    if (e.key === "p") $("play").click();
    if (e.key === "u" || (e.key === "z" && (e.ctrlKey || e.metaKey) && !e.shiftKey)) { e.preventDefault(); undo(); }
    if (e.key === "r" || (e.key === "z" && (e.ctrlKey || e.metaKey) && e.shiftKey) || (e.key === "y" && (e.ctrlKey || e.metaKey))) { e.preventDefault(); redo(); }
  });
  new ResizeObserver(resize).observe(map);
  new ResizeObserver(() => renderCurve()).observe(curve);

  // ------------------------------------------------------------------ start
  async function start() {
    if (window.QLAB_EMBEDDED_RUN) { $("save-run").hidden = true; loadRun(window.QLAB_EMBEDDED_RUN); return; }
    try {
      const s = await api("/api/sources");
      $("source").replaceChildren(...s.sources.map(x => new Option(x.label, x.name)));
      $("source").value = s.current || "cell-199";
      setMode("live");
      load(await api("/api/state"));
    } catch (e) {
      setMode("none"); refresh();
    }
  }

  // Hooks for the acceptance tests (tools/check_lab.py) and for the curious.
  window.qlab = {
    get model() { return model; }, get mode() { return mode; }, get cursor() { return cursor; },
    pickTile: (x, y) => { const t = pickTile(x, y); return t ? t.s : null; },
    pickVertex: (x, y, r) => { const v = pickVertex(x, y, r); return v ? v.v : null; },
    tileCentres: () => model.tiles.map(t => [t.s, t.c[0], t.c[1]]),
    tilePolys: () => model.tiles.map(t => t.poly),
    faceText: () => model.faceText(), checksum: () => model.checksum(),
    async runUntilFlips(n, T) {
      play(false); drain();
      if (T !== undefined) { $("temp").value = T; }
      const start = model.flips;
      while (model.flips - start < n) {
        const r = await fetchTrials(5000, n - (model.flips - start));
        drain();
        if (!r.events.length) break;
      }
      refresh();
      return {flips: model.flips - start, checksum: model.checksum(), sync: $("sync").textContent};
    },
    flipByHand: v => flipByHand(v),
    undo: () => undo(), redo: () => redo(), settle: () => settle(),
    queued: () => queue.length,
    clearMarks() { current = null; selected = null; hover = null; refresh(); },
    toScreen: (x, y) => G.project(cam, x, y), get dpr() { return dpr; },
    // Paint check: the canvas pixel at every red edge's midpoint is red and the pixel at every
    // tile centre has its tile's colour (main copy, on screen, away from the border).
    paintAudit() {
      current = null; selected = null; hover = null;
      const W = map.width, H = map.height;
      const grab = () => ctx.getImageData(0, 0, W, H).data;
      const hex = c => [1, 3, 5].map(k => parseInt(c.slice(k, k + 2), 16));
      const near = (p, q, tol) => p.every((v, k) => Math.abs(v - q[k]) <= tol);
      // the pixels within one device pixel of a point (an antialiased 2 px line may straddle it)
      const around = (img, x, y) => {
        const [sx, sy] = G.project(cam, x, y);
        if (sx < 8 || sy < 8 || sx > cam.w - 8 || sy > cam.h - 8) return null;
        const cx = Math.round(sx * dpr), cy = Math.round(sy * dpr), out = [];
        for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
          const i = ((cy + dy) * W + cx + dx) * 4; out.push([img[i], img[i + 1], img[i + 2]]);
        }
        return out;
      };
      const out = {red: 0, redOk: 0, tiles: 0, tilesOk: 0, dots: 0, dotsOk: 0, firstBad: null};
      noDots = true; draw(); let img = grab(); noDots = false;
      for (const [a, b] of model.mis.values()) {
        const ps = around(img, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); if (!ps) continue;
        out.red++; if (ps.some(p => near(p, hex(COL.red), 30))) out.redOk++; else out.firstBad ??= ["red", ps[4]];
      }
      // a tile centre closer to a red line than the line's half width plus 2 px is not judged
      // (at small zoom a 2 px line can cover the centre of a thin tile)
      const lw = Math.max(2, Math.min(5, cam.z * 0.07)) / 2 + 2;
      const segs = [...model.mis.values()].map(([a, b]) => [G.project(cam, a[0], a[1]), G.project(cam, b[0], b[1])]);
      const segDist = ([x, y], [[ax, ay], [bx, by]]) => {
        const dx = bx - ax, dy = by - ay, t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)));
        return Math.hypot(x - ax - t * dx, y - ay - t * dy);
      };
      out.skipped = 0;
      for (const t of model.tiles) {
        if (!t.present) continue;
        const ps = around(img, t.c[0], t.c[1]); if (!ps) continue;
        const sc = G.project(cam, t.c[0], t.c[1]);
        if (segs.some(seg => segDist(sc, seg) < lw)) { out.skipped++; continue; }
        const want = hex(COL[(t.thick ? "thick" : "thin") + (t.pinned ? "Pin" : "")]);
        out.tiles++; if (near(ps[4], want, 12)) out.tilesOk++; else out.firstBad ??= ["tile", t.s, ps[4], want];
      }
      draw(); img = grab();
      if (cam.z >= 9) for (const v of model.vertices.values()) {
        if (v.st !== 0) continue;
        const ps = around(img, v.p[0], v.p[1]); if (!ps) continue;
        out.dots++; if (near(ps[4], hex(COL.can), 30)) out.dotsOk++; else out.firstBad ??= ["dot", v.v, ps[4]];
      }
      return out;
    },
    get undoDepth() { return undoStack.length; }, get redoDepth() { return redoStack.length; },
    loadRun, scrubTo,
    playToEnd() { play(false); scrubTo(run.events.length); return {checksum: model.checksum(), sync: $("sync").textContent}; },
    ready: null,
  };
  window.qlab.ready = start();
})();
