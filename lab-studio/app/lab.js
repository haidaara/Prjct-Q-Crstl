"use strict";
// Lab studio, stages L1 to L3. The page draws and explains; the Python engine
// (src/lab/session.py, src/lab/panels.py, src/lab/microscope.py, src/lab/histogram.py) decides
// every move with the M4 sampler and computes every number. Events follow the format
// qlab-events/3 (docs/lab/design-L3.md; version 1 and 2 runs still replay): the live stream and
// a saved run are the same list, so a run replays here without Python.
(() => {
  const G = AtlasGeometry, P = LabPanels, L3 = LabL3;
  const KINDS = ["trial", "click", "undo", "redo", "set-T", "movie", "keyframe"];
  const RESERVED = ["pin", "pore", "brush", "front"];      // kept for stages L4 to L6
  const MC_NAME = {ACCEPTED: "accepted", THERMAL: "rejected", NOT_THREEFOLD: "NOT_THREEFOLD", OPEN: "OPEN", PINNED: "PINNED", FORBIDDEN: "FORBIDDEN"};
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
    movie: "Movie stretch",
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
      this.dirty = [];        // plane boxes whose tiles must be painted again (tile layer)
      this.hasArrows = Array.isArray(snap.arrows);
      if (this.hasArrows) for (const t of this.tiles) t.arrows = snap.arrows[t.s];
      this.vertices = new Map();
      for (const [v, st, n] of snap.vertices) this.setVertex(v, st, n);
      // slot order (the list the sampler picks from); a flip puts the new centre in the old slot
      this.slotVert = snap.vertices.map(r => r[0]);
      this.slotOf = new Map(this.slotVert.map((v, k) => [key(v), k]));
      this.mis = new Map();
      for (const e of snap.mismatches) this.addMis(e);
      // mismatch names (L3): edge -> name, and the recent places of every name (its trail)
      this.names = new Map(); this.trails = new Map();
      for (const [id, low, fam] of snap.mismatch_names || []) { this.names.set(ekey([low, fam]), id); this.trails.set(id, [this.midpoint([low, fam])]); }
      this.energy = snap.energy; this.trials = snap.trials; this.flips = snap.flips;
      this.attempts = snap.attempts ?? snap.trials; this.T = snap.temperature;
      this.tally = Object.assign({}, snap.tally); this.nEvents = snap.n_events;
      this.curve = [[this.attempts, snap.energy]]; this.tSeries = [[this.attempts, this.T]];
      this.accSeries = []; this.accMark = [this.attempts, this.tally.accepted || 0];
      this.w2Series = []; this.peakSeries = [];
    }
    midpoint(e) {
      const a = this.proj(e[0]), f = this.basis[e[1]], mx = a[0] + f[0] / 2, my = a[1] + f[1] / 2;
      const [sx, sy] = this.wrapShift(mx, my);
      return [mx + sx, my + sy];
    }
    // The names of one flip: [[name, low, family, +1 arrives / -1 leaves]] (engine's bookkeeping)
    applyNames(mis) {
      if (!mis) return;
      const arriving = new Set(mis.filter(m => m[3] > 0).map(m => m[0]));
      for (const [id, low, fam, sign] of mis) {
        const k = ekey([low, fam]);
        if (sign > 0) {
          this.names.set(k, id);
          const trail = this.trails.get(id) || [];
          trail.push(this.midpoint([low, fam])); this.trails.set(id, trail.slice(-12));
        } else {
          this.names.delete(k);
          if (!arriving.has(id)) this.trails.delete(id);
        }
      }
    }
    moveSlot(oldV, newV) {
      const slot = this.slotOf.get(key(oldV));
      if (slot === undefined) return;
      this.slotOf.delete(key(oldV)); this.slotVert[slot] = newV; this.slotOf.set(key(newV), slot);
    }
    // Acceptance rate over the last stretch (at least max(N, 200) attempts): accepted / attempts.
    sampleRate() {
      const gap = Math.max(this.vertices.size, 200), [a0, c0] = this.accMark, acc = this.tally.accepted || 0;
      if (this.attempts - a0 >= gap) { this.accSeries.push([this.attempts, (acc - c0) / (this.attempts - a0)]); this.accMark = [this.attempts, acc]; }
    }
    // One accepted flip of a movie stretch (row of microscope.movie_row).
    applyRow(row) {
      const [att, slot, nc, dE, moves, arrows, mis, dots] = row;
      const old = this.slotVert[slot];
      this.vertices.delete(key(old)); this.moveSlot(old, nc);
      moves.forEach(([s, nb], k) => { const t = this.tiles[s]; t.base = nb; this.place(t); t.arrows = arrows[k]; });
      for (const [sl, st, n] of dots) this.setVertex(this.slotVert[sl], st, n);
      for (const [, low, fam, sign] of mis) { if (sign > 0) this.addMis([low, fam]); else this.mis.delete(ekey([low, fam])); }
      this.applyNames(mis);
      this.energy += dE; this.flips++; this.attempts = att;
      this.curve.push([att, this.energy]); this.thin();
    }
    // Long runs: keep the curve at most a few thousand points (every other point dropped).
    thin() { if (this.curve.length > 6000) this.curve = this.curve.filter((p, k) => k % 2 === 0 || k === this.curve.length - 1); }
    // The end of a movie stretch: the sampler's own counters, the energy check.
    finishMovie(ev) {
      for (const [name, n] of Object.entries(ev.counts)) this.tally[MC_NAME[name] || name] = n;
      this.attempts = ev.to; this.trials = ev.to; this.T = ev.T;
      this.curve.push([ev.to, this.energy]); this.sampleRate();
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
      if (t.bb && this.dirty) this.dirty.push(t.bb);          // where the tile was
      const {poly, c} = this.polyOf(t.base, t.i, t.j);
      t.poly = poly; t.c = c; t.thick = [1, 4].includes((t.j - t.i + 5) % 5);
      const xs = poly.map(p => p[0]), ys = poly.map(p => p[1]);
      t.bb = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
      if (this.dirty) this.dirty.push(t.bb);                  // where it is now
    }
    vpos(v) { const [x, y] = this.proj(v), [sx, sy] = this.wrapShift(x, y); return [x + sx, y + sy]; }
    setVertex(v, st, n) { this.vertices.set(key(v), {v, st, n, p: this.vpos(v)}); }
    addMis(e) {
      const a = this.proj(e[0]), f = this.basis[e[1]], b = [a[0] + f[0], a[1] + f[1]];
      const [sx, sy] = this.wrapShift((a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
      this.mis.set(ekey(e), [[a[0] + sx, a[1] + sy], [b[0] + sx, b[1] + sy]]);
    }
    index(v) { return v.reduce((s, x) => s + x, 0) + this.offset; }
    apply(ev, rowsDone = 0) {
      this.nEvents = ev.n + 1;
      if (ev.kind === "set-T") { this.T = ev.T; this.tSeries.push([this.attempts, ev.T]); return; }
      if (ev.kind === "keyframe") return;
      if (ev.kind === "movie") {
        for (let k = rowsDone; k < ev.rows.length; k++) this.applyRow(ev.rows[k]);
        this.finishMovie(ev); return;
      }
      this.trials = ev.trials; this.flips = ev.flips;
      if (ev.kind === "trial") {
        this.attempts = ev.attempt ?? ev.trials;
        if (ev.T != null && ev.T !== this.T) { this.T = ev.T; this.tSeries.push([this.attempts, ev.T]); }   // version 1 and 2 runs
      }
      const label = ev.status === "DONE" ? ev.outcome : ev.status;
      this.tally[label] = (this.tally[label] || 0) + 1;
      if (ev.kind === "trial") this.sampleRate();
      if (!ev.changed) return;
      for (const [s, , nb] of ev.moves) { const t = this.tiles[s]; t.base = nb; this.place(t); }
      if (ev.arrows) for (const [s, codes] of ev.arrows) this.tiles[s].arrows = codes;
      this.vertices.delete(key(ev.vertex)); this.moveSlot(ev.vertex, ev.new_vertex);
      for (const [v, st, n] of ev.dots) this.setVertex(v, st, n);
      for (const e of ev.mismatch_before) this.mis.delete(ekey(e));
      for (const e of ev.mismatch_after) this.addMis(e);
      this.applyNames(ev.mis);
      this.energy = ev.E; this.curve.push([this.attempts, ev.E]); this.thin();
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

  // ------------------------------------------------------------------ L2 panels (engine records)
  // A panel record (qlab-panel/1) belongs to one event number n: it shows the state after
  // move n + 1 (n = -1: the start). Live, it comes with a batch of trials and is shown when the
  // screen reaches that move; in a replay it is the latest keyframe recorded in the run.
  let panel = null, lastAsk = 0, panelKey = "", peakBase = null;
  const pendingPanels = new Map();
  const panelsOn = () => !$("perp").closest(".panels").hidden;
  function wantPanel(small) {
    if (mode !== "live" || !panelsOn()) return false;
    const movie = playing && $("speed").value.startsWith("m");
    const now = performance.now(), gap = (model && model.vertices.size > 600 ? 1500 : 500) * (movie ? 2 : 1);
    if (!small && !$("follow").checked) return false;
    if (now - lastAsk < gap && !(small && !playing)) return false;
    lastAsk = now; return true;
  }
  function takePanel(r) {
    if (r.panel_error) { $("perp-asof").textContent = r.panel_error; return; }
    if (!r.panel) return;
    if (r.panel.n <= (model ? model.nEvents - 1 : -1)) setPanel(r.panel); else pendingPanels.set(r.panel.n, r.panel);
  }
  function setPanel(p) {
    if (p === panel) return;
    panel = p || null;
    outsideSet = new Set();
    if (panel && panel.perp) {
      const e = runPlacement() ? 5 : 4;
      for (const q of panel.perp.points) { const x = q.length > 5 ? q[e] : q[4]; if (x === null || x > 1e-9) outsideSet.add(q[0].join(",")); }
      if (model) {
        const t = panel.attempts ?? model.attempts;
        if (!model.w2Series.length || model.w2Series[model.w2Series.length - 1][0] !== t) {
          model.w2Series.push([t, panel.perp.W2]);
          const pk = panel.diffraction && panel.diffraction.tracked[3];
          if (pk) { if (model.peak0 === undefined) model.peak0 = pk.height; model.peakSeries.push([t, model.peak0 ? pk.height / model.peak0 : null]); }
        }
      }
    }
    schedule(); renderPanels(); renderCurve();
  }
  const runPlacement = () => $("placement").value === "run";
  function keyframe() {
    if (!run || !run.panels || !model) return null;
    let best = null;
    for (const p of run.panels) if (p.n <= model.nEvents - 1) best = p;
    return best;
  }
  let outsideSet = new Set();
  const cam = {x: 0, y: 0, z: 40, w: 1, h: 1}; let dpr = 1, pending = false, userMoved = false, noDots = false, noOverlays = false;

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
  async function fetchTrials(count, untilFlips, bulk = false) {
    if (inflight) return inflight;
    const withPanel = wantPanel(count <= 3);
    // the twelve-edge strip is sent only when the moves are watched one by one (up to 50 per second)
    const sp = $("speed").value, detail = !bulk && (!playing || (!sp.startsWith("m") && Number(sp) <= 50));
    inflight = api("/api/trials", {count, temperature: temperature(), until_flips: untilFlips, panels: withPanel, detail})
      .then(r => { queue.push(...r.events); expectChecksum(r.events, r.checksum); takePanel(r); return r; })
      .finally(() => { inflight = null; });
    return inflight;
  }
  // Movie mode: a stretch of attempts made by the engine at full speed; only kept flips come back.
  let movieAhead = 0;
  async function fetchMovie(attempts) {
    if (inflight) return inflight;
    const withPanel = wantPanel(false);
    movieAhead += attempts;
    inflight = api("/api/movie", {attempts, temperature: temperature(), panels: withPanel})
      .then(r => { queue.push(...r.events); expectChecksum(r.events, r.checksum); takePanel(r); return r; })
      .finally(() => { inflight = null; movieAhead -= attempts; });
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
    model.apply(ev, current && current.ev === ev && current.rows ? current.rows : 0);
    if (ev.kind === "keyframe") {
      const ok = model.checksum() === ev.snapshot.checksum;
      setSync(ok, ok ? `Keyframe at move ${ev.n + 1}: screen = the engine's full copy (checksum ${ev.snapshot.checksum.toString(16)})`
                     : `KEYFRAME MISMATCH at move ${ev.n + 1}: screen ${model.checksum().toString(16)}, record ${ev.snapshot.checksum.toString(16)}`);
    }
    if (pendingPanels.has(ev.n)) { setPanel(pendingPanels.get(ev.n)); pendingPanels.delete(ev.n); }
    if (mode === "live") {
      log.push(ev);
      if (ev.changed && ev.kind === "undo") redoStack.push(ev);
      else if (ev.changed && ev.kind === "redo") undoStack.push(ev);
      else if (ev.changed) { undoStack.push(ev); redoStack = []; }
      updateUndoButtons();
    }
    if (check && ev.n === check.n) {
      const ok = model.checksum() === check.value;
      setSync(ok, ok ? `Screen = engine, last checked at move ${(ev.n + 1).toLocaleString("en-US")} (checksum ${check.value.toString(16)})`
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
    if (!["trial", "click", "undo", "redo"].includes(ev.kind)) { current.stage = 2; commit(ev); refresh(); return; }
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
    if (on) { lastTime = performance.now(); due = 0; stageClock = 0; screenClock = model ? model.attempts : 0; frameStats = {n: 0, t0: lastTime, shown0: model ? model.attempts : 0, draws: [], full0: layer.full}; requestAnimationFrame(tick); }
    else $("frame-time").textContent = "";
  }
  let frameStats = {n: 0, t0: 0, drawMs: 0, shown0: 0};
  function tick(now) {
    if (!playing) return;
    const dt = Math.min(0.25, (now - lastTime) / 1000); lastTime = now;
    if ($("speed").value.startsWith("m")) { movieTick(now, dt); requestAnimationFrame(tick); return; }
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
  // Movie: the screen's attempt clock runs at the chosen rate; the kept flips whose attempt number
  // it has passed are put on the screen, so the flips appear at their own moments in the run.
  let screenClock = 0, lastSide = 0, engineBound = false;
  function movieTick(now, dt) {
    const rate = Number($("speed").value.slice(1)), fastest = rate >= 1000000;
    if (mode === "live") {
      const ahead = queuedAttempts();
      const want = fastest ? 60000 : Math.max(200, Math.round(rate * 0.25));
      if (!inflight && ahead < (fastest ? 1 : rate * 0.5)) fetchMovie(want).catch(showError);
    }
    screenClock = fastest ? Infinity : Math.max(screenClock, model.attempts) + rate * dt;
    // the screen never runs ahead of the attempts the engine has sent: when the chosen rate is
    // faster than the engine, the movie shows the engine's own pace (and says so)
    if (!fastest && mode === "live") {
      const sent = model.attempts + queuedAttempts() - movieAhead;
      engineBound = screenClock > sent; if (engineBound) screenClock = sent;
    }
    let budget = fastest ? 1e9 : 200000;
    while (budget > 0) {
      if (!current || current.stage === 2 || !current.ev.rows) {
        const ev = takeQueued();
        if (!ev) break;
        if (ev.kind !== "movie") { if (["trial", "click", "undo", "redo"].includes(ev.kind)) { commit(ev); current = {ev, stage: 2}; } else { commit(ev); } continue; }
        current = {ev, stage: 1, rows: 0};
      }
      const ev = current.ev;
      while (current.rows < ev.rows.length && ev.rows[current.rows][0] <= screenClock && budget-- > 0) {
        model.applyRow(ev.rows[current.rows]); current.rows++;
      }
      if (current.rows < ev.rows.length || ev.to > screenClock) { if (mode === "replay" && fastest) {} else break; }
      current.stage = 2; commit(ev); current.rows = ev.rows.length;
    }
    if (mode === "replay" && cursor >= run.events.length && finished()) { play(false); refresh(); }
    // the map every frame; the side panels, curves and window panels four times a second
    schedule();
    if (now - lastSide > 250 || !playing) { lastSide = now; refresh(); }
    const t1 = performance.now();
    frameStats.n++;
    if (t1 - frameStats.t0 > 1500) {
      const frames = frameStats.n, ms = (t1 - frameStats.t0) / frames, shown = model.attempts - frameStats.shown0;
      const dr = (frameStats.draws || []).slice().sort((a, b) => a - b), med = dr.length ? dr[dr.length >> 1] : lastDrawMs, worst = dr.length ? dr[dr.length - 1] : lastDrawMs;
      const full = layer.full - (frameStats.full0 ?? layer.full);
      $("frame-time").textContent = `Movie: ${(1000 / ms).toFixed(0)} frames/s (${ms.toFixed(1)} ms each; map drawn in ${med.toFixed(1)} ms typical, ${worst.toFixed(1)} ms slowest, ${full} full repaint${full === 1 ? "" : "s"}) · ${Math.round(shown * 1000 / (t1 - frameStats.t0)).toLocaleString("en-US")} attempts/s on screen${engineBound ? " (the engine is slower than the chosen speed: the movie runs at the engine's pace)" : ""}`;
      frameStats = {n: 0, t0: t1, shown0: model.attempts, draws: [], full0: layer.full};
    }
  }
  function queuedAttempts() {
    let a = movieAhead;
    for (const ev of queue) if (ev.kind === "movie") a += ev.to - ev.from;
    if (current && current.ev.kind === "movie" && current.stage !== 2) a += current.ev.to - Math.max(current.ev.from, model.attempts);
    return a;
  }
  function takeQueued() {
    if (mode === "replay") return cursor < run.events.length ? run.events[cursor++] : null;
    return queue.shift() || null;
  }
  function drain() {
    if (!finished()) { current.stage = 2; commit(current.ev); if (current.rows !== undefined) current.rows = current.ev.rows.length; }
    let ev;
    while ((ev = queue.shift())) { commit(ev); current = {ev, stage: 2}; }
  }
  // The engine works ahead of the screen while playing (a batch of trials is fetched before it
  // is shown). On Pause, on a step taken while playing, and when the temperature changes, the
  // moves the engine has already made are put on the screen at once, so the screen, the saved
  // run and the next move all start from the engine's own state; the panels are then asked for
  // that state, so "the state on screen" is true.
  let settling = null;
  function settle() {
    if (mode !== "live") return Promise.resolve();
    if (settling) return settling;
    settling = (async () => {
      if (inflight) await inflight.catch(() => {});
      const behind = queue.length > 0 || !finished();
      drain(); refresh();
      if (!playing && (behind || (panel && model && panel.n !== model.nEvents - 1))) {
        if (panelsOn()) setPanel(await api("/api/panels"));
      }
    })().catch(showError).finally(() => { settling = null; });
    return settling;
  }
  function pause() { const was = playing; play(false); return was ? settle() : Promise.resolve(); }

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
    $("repeats-control").hidden = !model.pp;
    panel = null; pendingPanels.clear(); peakBase = null;
    if (mode === "live") api("/api/panels").then(setPanel).catch(e => { $("perp-asof").textContent = String(e.message || e); });
    undoStack = []; redoStack = []; updateUndoButtons();
    fitView(); setSync(true, "Screen and engine: not compared yet"); $("sync").className = "sync";
    refresh();
  }
  async function flipByHand(v, kind = "click") {
    play(false);
    if (inflight) await inflight.catch(() => {});
    drain();
    try {
      const r = await api("/api/flip", {vertex: v, kind, panels: true});
      takePanel(r);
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
    if (!["qlab-run/1", "qlab-run/2", "qlab-run/3"].includes(data.format)) throw Error("Not a lab run file (format qlab-run/1, 2 or 3).");
    for (const ev of data.events) {
      if (KINDS.includes(ev.kind)) continue;
      throw Error(RESERVED.includes(ev.kind) ? `Event ${ev.n} is of kind "${ev.kind}", a name kept for stages L4 to L6 whose contents are not fixed yet: this page cannot show it.`
                                             : `Event ${ev.n} is of an unknown kind "${ev.kind}": refused, not skipped.`);
    }
    play(false); queue.length = 0; check = null;
    run = data; cursor = 0; setMode("replay"); load(run.initial);
    $("scrub").max = run.events.length; refresh();
  }
  // Jump to move k: start from the last keyframe before it (a full snapshot), not from the start.
  function scrubTo(k) {
    k = Math.max(0, Math.min(run.events.length, k));
    let from = 0;
    model = new Model(run.initial);
    // start from the last keyframe BEFORE the event scrubbed to, so that landing on a keyframe
    // checks the replayed screen against the engine's copy rather than the copy against itself
    for (let j = k - 2; j >= 0; j--) if (run.events[j].kind === "keyframe") { model = new Model(run.events[j].snapshot); from = j; break; }
    current = null;
    for (cursor = from; cursor < k; cursor++) commit(run.events[cursor]);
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

  // ------------------------------------------------------------------ arrows (L2)
  // Codes from the engine, per tile in polygon edge order: +-1 double arrow, +-2 single arrow,
  // sign + = head at the high end of the edge. Polygon edges: (0,1) (1,2) (3,2) (0,3) as
  // (low corner, high corner). The page does not decide any direction.
  const EDGE_ENDS = [[0, 1], [1, 2], [3, 2], [0, 3]];
  // L3: arrows appear from a closer zoom, so that they do not turn into texture (lab review A12).
  const ARROW_ZOOM = 45, REPEAT_ALPHA = 0.3;
  const arrowMode = () => $("arrow-mode").value;
  const showArrows = () => arrowMode() !== "off" && model && model.hasArrows && cam.z >= ARROW_ZOOM && !noDots;
  // One arrow per edge (L3 default): the arrows of the two tiles on an edge are grouped by the
  // edge's midpoint. A matched edge (both point the same way) shows one arrow on the line; a
  // mismatched edge shows its two opposite single arrows, each just on its own tile's side, so
  // the clash sits on the red line; an open edge shows its one arrow on the line. The codes and
  // so every direction are the engine's; the page only groups and places them.
  let lastArrowTips = [];
  function drawEdgeArrows(tiles, ox, oy) {
    const s = Math.min(0.1, 10 / cam.z), gap = s * 0.55, groups = new Map(), halo = new Path2D(), single = new Path2D(), double = new Path2D();
    const [x0, y1] = G.world(cam, -40, -40), [x1, y0] = G.world(cam, cam.w + 40, cam.h + 40);
    for (const t of tiles) {
      if (!t.arrows) continue;
      const cx = t.c[0] + ox, cy = t.c[1] + oy;
      if (cx < x0 - 1 || cx > x1 + 1 || cy < y0 - 1 || cy > y1 + 1) continue;
      t.arrows.forEach((code, k) => {
        const [lo, hi] = EDGE_ENDS[k], a = t.poly[code > 0 ? lo : hi], b = t.poly[code > 0 ? hi : lo];
        const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, id = Math.round(mx * 1e4) + "," + Math.round(my * 1e4);
        if (!groups.has(id)) groups.set(id, []);
        groups.get(id).push({code, a, b, c: t.c});
      });
    }
    const tips = [];
    for (const list of groups.values()) {
      const one = list[0];
      let ux = one.b[0] - one.a[0], uy = one.b[1] - one.a[1]; const L = Math.hypot(ux, uy); ux /= L; uy /= L;
      const clash = list.length === 2 && ((list[1].b[0] - list[1].a[0]) * ux + (list[1].b[1] - list[1].a[1]) * uy) < 0;
      const draws = clash ? list : [one];
      for (const e of draws) {
        let vx = e.b[0] - e.a[0], vy = e.b[1] - e.a[1]; const M = Math.hypot(vx, vy); vx /= M; vy /= M;
        const mx = (e.a[0] + e.b[0]) / 2, my = (e.a[1] + e.b[1]) / 2;
        const pull = clash ? 0.16 : 0;
        const qx = mx + (e.c[0] - mx) * pull + ox, qy = my + (e.c[1] - my) * pull + oy;
        const isDouble = Math.abs(e.code) === 1, offs = isDouble ? [gap + s * 0.3, s * 0.3 - gap] : [s * 0.35];
        const path = isDouble ? double : single;
        for (const o of offs) {
          const tx = qx + vx * o, ty = qy + vy * o;
          const p1 = G.project(cam, tx - s * vx + 0.62 * s * vy, ty - s * vy - 0.62 * s * vx);
          const p0 = G.project(cam, tx, ty);
          const p2 = G.project(cam, tx - s * vx - 0.62 * s * vy, ty - s * vy + 0.62 * s * vx);
          for (const pth of [path, halo]) { pth.moveTo(p1[0], p1[1]); pth.lineTo(p0[0], p0[1]); pth.lineTo(p2[0], p2[1]); }
          // a point on the chevron's arm (on the segment tip -> p1), a little behind the tip (for the paint check)
          tips.push({x: tx - 0.45 * s * vx + 0.279 * s * vy, y: ty - 0.45 * s * vy - 0.279 * s * vx, double: isDouble, clash});
        }
      }
    }
    const w = Math.max(1.4, Math.min(2.6, cam.z * 0.03));
    ctx.lineCap = "round"; ctx.lineJoin = "round";
    ctx.strokeStyle = "rgba(5,16,19,0.55)"; ctx.lineWidth = w + 2.2; ctx.stroke(halo);
    ctx.strokeStyle = "#ffffff"; ctx.lineWidth = w; ctx.stroke(single);
    ctx.strokeStyle = "#a8e8ff"; ctx.lineWidth = w; ctx.stroke(double);
    return tips;
  }
  function drawArrows(list, ox, oy) {
    // chevrons of at most about 10 pixels, whatever the zoom
    const s = Math.min(0.1, 10 / cam.z), gap = s * 0.55, halo = new Path2D(), single = new Path2D(), double = new Path2D();
    const [x0, y1] = G.world(cam, -40, -40), [x1, y0] = G.world(cam, cam.w + 40, cam.h + 40);
    for (const [poly, c, codes] of list) {
      if (!codes) continue;
      const cx = c[0] + ox, cy = c[1] + oy;
      if (cx < x0 || cx > x1 || cy < y0 || cy > y1) continue;
      for (let k = 0; k < 4; k++) {
        const code = codes[k], [lo, hi] = EDGE_ENDS[k];
        const a = poly[code > 0 ? lo : hi], b = poly[code > 0 ? hi : lo];
        let ux = b[0] - a[0], uy = b[1] - a[1]; const L = Math.hypot(ux, uy); ux /= L; uy /= L;
        // middle of the edge, pulled a little toward the tile's centre
        const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
        const qx = mx + (c[0] - mx) * 0.3 + ox, qy = my + (c[1] - my) * 0.3 + oy;
        const tips = Math.abs(code) === 1 ? [gap + s * 0.3, s * 0.3 - gap] : [s * 0.35];
        const path = Math.abs(code) === 1 ? double : single;
        for (const t of tips) {
          const tx = qx + ux * t, ty = qy + uy * t;
          const p1 = G.project(cam, tx - s * ux + 0.62 * s * uy, ty - s * uy - 0.62 * s * ux);
          const p0 = G.project(cam, tx, ty);
          const p2 = G.project(cam, tx - s * ux - 0.62 * s * uy, ty - s * uy + 0.62 * s * ux);
          for (const pth of [path, halo]) { pth.moveTo(p1[0], p1[1]); pth.lineTo(p0[0], p0[1]); pth.lineTo(p2[0], p2[1]); }
        }
      }
    }
    const w = Math.max(1.4, Math.min(2.6, cam.z * 0.03));
    ctx.lineCap = "round"; ctx.lineJoin = "round";
    ctx.strokeStyle = "rgba(5,16,19,0.55)"; ctx.lineWidth = w + 2.2; ctx.stroke(halo);
    ctx.strokeStyle = "#ffffff"; ctx.lineWidth = w; ctx.stroke(single);
    ctx.strokeStyle = "#a8e8ff"; ctx.lineWidth = w; ctx.stroke(double);
  }
  // The tiles are painted on their own layer, kept between frames: when flips move a few
  // tiles, only the small boxes around their old and new places are painted again (movie mode
  // on the 4,406-tile patch). Any change of view, size or tiling paints the whole layer.
  const layer = {canvas: document.createElement("canvas"), key: "", model: null, full: 0, why: "", cam: null, paintedAt: 0};
  let gestureUntil = 0;
  const gesturing = () => !!(pinch || (drag && drag.moved) || performance.now() < gestureUntil);
  // Paints the tiles of every copy; with a filter, only the tiles it lets through.
  function paintTiles(g, copies, keep) {
    for (const [ox, oy, main] of copies) {
      g.globalAlpha = main ? 1 : REPEAT_ALPHA;
      const paths = {thick: new Path2D(), thin: new Path2D(), thickPin: new Path2D(), thinPin: new Path2D()}, outline = new Path2D();
      for (const t of model.tiles) {
        if (!t.present || (keep && !keep(t, ox, oy))) continue;
        const p = paths[(t.thick ? "thick" : "thin") + (t.pinned ? "Pin" : "")];
        trace(p, t.poly, ox, oy); trace(outline, t.poly, ox, oy);
      }
      for (const k of Object.keys(paths)) { g.fillStyle = COL[k]; g.fill(paths[k]); }
      g.strokeStyle = COL.edge; g.lineWidth = 1; g.stroke(outline);
    }
    g.globalAlpha = 1;
  }
  // The tile layer is kept between frames; after flips only the boxes round the moved tiles are
  // painted again, in ONE pass: the boxes are clipped together, the tiles touching any of them
  // (found through a coarse grid of the boxes) painted once.
  function paintTileLayer(copies) {
    const c = layer.canvas, key = [cam.x, cam.y, cam.z, cam.w, cam.h, dpr, map.width, map.height, copies.length].join("|");
    const g = c.getContext("2d");
    if (key !== layer.key || layer.model !== model || model.dirty.length > 6000) {
      layer.full++; layer.why = key !== layer.key ? `view changed (${layer.key} -> ${key})` : layer.model !== model ? "new model" : `${model.dirty.length} moved tiles`;
      layer.whys = [...(layer.whys || []).slice(-9), layer.why];
      c.width = map.width; c.height = map.height;
      g.setTransform(dpr, 0, 0, dpr, 0, 0); g.fillStyle = COL.bg; g.fillRect(0, 0, cam.w, cam.h);
      paintTiles(g, copies, null);
      layer.key = key; layer.model = model; layer.cam = {x: cam.x, y: cam.y, z: cam.z, w: cam.w, h: cam.h}; layer.paintedAt = performance.now(); model.dirty = [];
      return;
    }
    if (!model.dirty.length) return;
    const pad = 3 / cam.z;      // the outline's width and its antialiasing, in plane units
    const T0 = performance.now();
    const clip = new Path2D(), grid = new Map(), cell = 2;
    let any = false;
    for (const bb of model.dirty) for (const [ox, oy] of copies) {
      const box = [bb[0] + ox - pad, bb[1] + oy - pad, bb[2] + ox + pad, bb[3] + oy + pad];
      const [sx0, sy0] = G.project(cam, box[0], box[3]), [sx1, sy1] = G.project(cam, box[2], box[1]);
      if (sx1 < 0 || sy1 < 0 || sx0 > cam.w || sy0 > cam.h) continue;
      // whole device pixels: a clip edge through a pixel would blend old and new paint there
      const fx0 = Math.floor(sx0 * dpr) / dpr, fy0 = Math.floor(sy0 * dpr) / dpr, fx1 = Math.ceil(sx1 * dpr) / dpr, fy1 = Math.ceil(sy1 * dpr) / dpr;
      clip.rect(fx0, fy0, fx1 - fx0, fy1 - fy0); any = true;
      const wide = box;   // a tile whose box misses this one cannot paint inside it (its outline's antialiasing reaches 1 px out, less than pad)
      for (let gx = Math.floor(wide[0] / cell); gx <= Math.floor(wide[2] / cell); gx++)
        for (let gy = Math.floor(wide[1] / cell); gy <= Math.floor(wide[3] / cell); gy++) {
          const k = gx + "," + gy; if (!grid.has(k)) grid.set(k, []); grid.get(k).push(wide);
        }
    }
    model.dirty = [];
    if (!any) return;
    const keep = (t, ox, oy) => {
      const x0 = t.bb[0] + ox, y0 = t.bb[1] + oy, x1 = t.bb[2] + ox, y1 = t.bb[3] + oy;
      for (let gx = Math.floor(x0 / cell); gx <= Math.floor(x1 / cell); gx++)
        for (let gy = Math.floor(y0 / cell); gy <= Math.floor(y1 / cell); gy++) {
          const list = grid.get(gx + "," + gy); if (!list) continue;
          for (const b of list) if (!(x0 > b[2] || x1 < b[0] || y0 > b[3] || y1 < b[1])) return true;
        }
      return false;
    };
    const T1 = performance.now();
    let kept = 0; const keep2 = (t, ox, oy) => keep(t, ox, oy) && ++kept;
    g.save(); g.clip(clip); g.fillStyle = COL.bg; g.fill(clip);
    const T2 = performance.now();
    paintTiles(g, copies, keep2);
    g.restore();
    layer.t = [T1 - T0, T2 - T1, performance.now() - T2, kept];
  }
  function trace(path, poly, ox, oy) {
    poly.forEach(([x, y], k) => { const [px, py] = G.project(cam, x + ox, y + oy); k ? path.lineTo(px, py) : path.moveTo(px, py); });
    path.closePath();
  }
  function visibleCopies() {
    if (model.copies.length === 1 || !$("show-repeats").checked) return model.copies.filter(c => c[2]);
    const b = model.bounds(), [x0, y1] = G.world(cam, 0, 0), [x1, y0] = G.world(cam, cam.w, cam.h);
    return model.copies.filter(([ox, oy]) => b[2] + ox >= x0 && b[0] + ox <= x1 && b[3] + oy >= y0 && b[1] + oy <= y1);
  }
  let lastDrawMs = 0;
  function draw() {
    const t0 = performance.now();
    drawInner();
    lastDrawMs = performance.now() - t0;
    if (frameStats.draws) frameStats.draws.push(lastDrawMs);
  }
  function drawInner() {
    pending = false;
    $("arrow-note").textContent = arrowMode() === "off" || !model ? ""
      : !model.hasArrows ? "This run has no arrows (recorded before stage L2)."
      : cam.z < ARROW_ZOOM ? "Zoom in to see the arrows." : "";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = COL.bg; ctx.fillRect(0, 0, cam.w, cam.h);
    if (!model) return;
    const copies = visibleCopies();
    // only a move (not a movie stretch, a temperature change or a keyframe) is marked on the map
    const ev = current && ["trial", "click", "undo", "redo"].includes(current.ev.kind) ? current.ev : null, stage = current ? current.stage : -1;
    const trialTiles = ev && ev.moves && stage === 1 ? new Set(ev.moves.map(m => m[0])) : null;
    const L = layer.cam;
    if (gesturing() && L && layer.model === model && L.w === cam.w && L.h === cam.h && performance.now() - layer.paintedAt < 200) {
      // during a pan or zoom: the layer painted for the camera L, scaled and moved to the camera
      // now; the tiles are painted again every 200 ms (to fill the edges) and once it stops
      const k = cam.z / L.z, tx = cam.w / 2 * (1 - k) + (L.x - cam.x) * cam.z, ty = cam.h / 2 * (1 - k) + (cam.y - L.y) * cam.z;
      ctx.globalAlpha = 1; ctx.imageSmoothingEnabled = true;
      ctx.setTransform(dpr * k, 0, 0, dpr * k, dpr * tx, dpr * ty); ctx.drawImage(layer.canvas, 0, 0, layer.canvas.width / dpr, layer.canvas.height / dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    } else {
      paintTileLayer(copies);
      ctx.globalAlpha = 1;
      ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(layer.canvas, 0, 0); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    for (const [ox, oy, main] of copies) {
      ctx.globalAlpha = main ? 1 : REPEAT_ALPHA;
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
      ctx.globalAlpha = main ? 1 : REPEAT_ALPHA;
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
        ctx.setLineDash([3, 4]); ctx.globalAlpha *= 0.6; ctx.stroke(gone); ctx.globalAlpha = main ? 1 : REPEAT_ALPHA; ctx.setLineDash([]);
      }
      // arrows: one per edge (L3 default) or each tile's own four, drawn just inside the tile (L2)
      if (showArrows()) {
        const moved = trialTiles ? ev.arrows : null;
        const trialView = trialTiles && moved ? moved.map(([s, codes]) => {
          const t = model.tiles[s], {poly, c} = model.polyOf(ev.moves.find(m => m[0] === s)[2], t.i, t.j);
          return {poly, c, arrows: codes};
        }) : [];
        const still = model.tiles.filter(t => t.present && !(trialTiles && trialTiles.has(t.s)));
        if (arrowMode() === "edge") {
          const tips = drawEdgeArrows([...still, ...trialView], ox, oy);
          if (main) lastArrowTips = tips;
        } else {
          drawArrows(still.map(t => [t.poly, t.c, t.arrows]), ox, oy);
          drawArrows(trialView.map(t => [t.poly, t.c, t.arrows]), ox, oy);
        }
      }
      // mismatch names and trails (L3): where each named mismatch has been
      if ($("show-trails").checked && model.trails && model.trails.size && !noDots && !noOverlays) {
        const tr = new Path2D(), labels = [];
        for (const [id, pts] of model.trails) {
          for (let k = 1; k < pts.length; k++) {
            const [ax, ay] = pts[k - 1], [bx, by] = pts[k];
            if (Math.hypot(bx - ax, by - ay) > 2.5) continue;       // a jump across the cell border
            const p = G.project(cam, ax + ox, ay + oy), q = G.project(cam, bx + ox, by + oy);
            tr.moveTo(p[0], p[1]); tr.lineTo(q[0], q[1]);
          }
          if (cam.z >= 40 && main) { const [x, y] = pts[pts.length - 1]; labels.push([id, ...G.project(cam, x + ox, y + oy)]); }
        }
        ctx.strokeStyle = "rgba(255,216,94,0.55)"; ctx.lineWidth = 1.5; ctx.stroke(tr);   // solid: a dashed path costs several times more
        ctx.font = "bold 11px Segoe UI, sans-serif"; ctx.fillStyle = "#ffd85e";
        for (const [id, x, y] of labels) if (x > 0 && y > 0 && x < cam.w && y < cam.h) ctx.fillText("#" + id, x + 5, y - 5);
      }
      if (cam.z >= 9 && !noDots) {
        const byIndex = $("dots").value === "index", r = Math.max(2.2, Math.min(byIndex ? 8 : 5.5, cam.z * 0.085));
        if (byIndex) {
          // vertex index colours (L2); the number itself is written when zoomed in
          const paths = {1: new Path2D(), 2: new Path2D(), 3: new Path2D(), 4: new Path2D()}, labels = [];
          for (const {v, p} of model.vertices.values()) {
            const [x, y] = G.project(cam, p[0] + ox, p[1] + oy);
            if (x < -10 || y < -10 || x > cam.w + 10 || y > cam.h + 10) continue;
            const k = model.index(v);
            if (!paths[k]) continue;
            paths[k].moveTo(x + r + 0.6, y); paths[k].arc(x, y, r + 0.6, 0, 2 * Math.PI);
            if (cam.z >= 60) labels.push([x, y, k]);
          }
          for (const k of [1, 2, 3, 4]) { ctx.fillStyle = P.INDEX_COLOUR[k]; ctx.fill(paths[k]); ctx.strokeStyle = "#0b1d21"; ctx.lineWidth = 1; ctx.stroke(paths[k]); }
          ctx.fillStyle = "#0b1d21"; ctx.font = `bold ${Math.round(r * 1.5)}px Segoe UI, sans-serif`; ctx.textAlign = "center"; ctx.textBaseline = "middle";
          for (const [x, y, k] of labels) ctx.fillText(String(k), x, y + 0.5);
          ctx.textAlign = "left"; ctx.textBaseline = "alphabetic";
        } else {
          // dots on the vertices that can flip, rings where the four-level rule forbids it
          const can = new Path2D(), forbid = new Path2D();
          for (const {p, st} of model.vertices.values()) {
            if (st !== 0 && st !== 4) continue;
            const [x, y] = G.project(cam, p[0] + ox, p[1] + oy);
            if (x < -10 || y < -10 || x > cam.w + 10 || y > cam.h + 10) continue;
            const path = st === 0 ? can : forbid; path.moveTo(x + r, y); path.arc(x, y, r, 0, 2 * Math.PI);
          }
          ctx.fillStyle = COL.can; ctx.fill(can);
          ctx.strokeStyle = COL.forbid; ctx.lineWidth = 1.8; ctx.stroke(forbid);
        }
      }
      // vertices outside their window in perpendicular space (L2, from the engine's panel)
      if ($("show-outside").checked && outsideSet.size && !noDots && !noOverlays) {
        const r = Math.max(4, Math.min(9, cam.z * 0.14)), ring = new Path2D();
        for (const kk of outsideSet) {
          const entry = model.vertices.get(kk);
          if (!entry) continue;
          const [x, y] = G.project(cam, entry.p[0] + ox, entry.p[1] + oy);
          if (x < -10 || y < -10 || x > cam.w + 10 || y > cam.h + 10) continue;
          ring.moveTo(x + r, y); ring.arc(x, y, r, 0, 2 * Math.PI);
        }
        ctx.strokeStyle = P.OUTSIDE; ctx.lineWidth = 2; ctx.stroke(ring);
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
    if (model.pp && !noDots) {
      // the fundamental cell: the parallelogram spanned by the two plane periods
      const [[ax, ay], [bx, by]] = model.pp, cell = new Path2D();
      trace(cell, [[0, 0], [ax, ay], [ax + bx, ay + by], [bx, by]], 0, 0);
      ctx.setLineDash([7, 5]); ctx.strokeStyle = "#f2f7f8"; ctx.lineWidth = 1.5; ctx.stroke(cell); ctx.setLineDash([]);
    }
  }

  // ------------------------------------------------------------------ panels
  const fmt = v => typeof v === "number" ? (Number.isInteger(v) ? v.toLocaleString("en-US") : v.toFixed(4)) : String(v);
  const signed = d => (d > 0 ? "+" : "") + d;
  function refresh() {
    if (mode === "replay") setPanel(keyframe());
    if (histWanted()) fetchHistogram(false); else $("hist-card").hidden = true;
    schedule(); renderDecision(); renderTally(); renderCube(); renderCurve(); renderPanels();
    if (mode === "replay") {
      $("scrub").value = cursor; $("scrub-label").textContent = `${cursor} / ${run.events.length}`;
      if (current && current.ev.T != null) $("temp").value = $("temp-range").value = current.ev.T;
      if (cursor < run.events.length && !(current && current.ev.kind === "keyframe")) { $("sync").className = "sync"; $("sync").textContent = `Replay at move ${cursor} of ${run.events.length}; checked against the recorded final state at the end`; }
    }
  }
  function renderFigures(ev, stage) {
    const trial = ev && ev.kind === "trial" && ev.status === "DONE" && stage >= 1;
    $("bar-wrap").hidden = !(trial && ev.dE > 0);
    $("boltz-wrap").hidden = !trial;
    $("strip-wrap").hidden = !(ev && ev.edges && stage >= 1);
    if (trial && ev.dE > 0) L3.drawBar($("bar"), stage === 2 ? ev : Object.assign({}, ev, {draw: null}));
    if (trial) L3.drawBoltzmann($("boltz"), ev.T, ev.dE);
    if (ev && ev.edges && stage >= 1) {
      L3.drawStrip($("strip"), ev);
      const outline = ev.edges.filter(e => e.place === "outline"), changed = outline.filter(e => e.before !== e.after);
      const innerBad = ev.edges.filter(e => e.place !== "outline" && (e.before === "single" || e.after === "single")).length;
      let names = "";
      if (stage === 2 && ev.changed && ev.mis) {
        const out = ev.mis.filter(m => m[3] < 0).map(m => m[0]), inn = ev.mis.filter(m => m[3] > 0).map(m => m[0]);
        const walk = out.filter(id => inn.includes(id));
        names = walk.length ? ` Mismatch #${walk[0]} walks one step along its ribbon.`
          : inn.length === 2 ? ` A pair is born: #${inn[0]} and #${inn[1]}.`
          : out.length === 2 ? ` A pair is gone: #${out[0]} and #${out[1]} meet and vanish.`
          : inn.length === 1 ? ` Mismatch #${inn[0]} is born at the open outline.`
          : out.length === 1 ? ` Mismatch #${out[0]} leaves through the open outline.` : "";
      }
      $("strip-note").textContent = `${changed.length} of the 6 outline edges change` + (changed.length ? " (both boxed edges; an open one cannot)" : "") +
        `; inner edges with a mismatch: ${innerBad} (the two-edge rule of M3 says 0). ΔE = ${ev.dE > 0 ? "+" : ""}${ev.dE}.` + names;
    }
  }
  function renderDecision() {
    const stages = [...$("stages").children];
    renderFigures(current && current.ev, current ? current.stage : -1);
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
    if (!["trial", "click", "undo", "redo"].includes(ev.kind)) {
      $("move-no").textContent = `#${ev.n + 1} · ${{"set-T": "temperature", movie: "movie stretch", keyframe: "keyframe"}[ev.kind]}`;
      const rows = [];
      if (ev.kind === "movie") {
        const a = ev.to - ev.from;
        rows.push(["Attempts", `${(ev.from + 1).toLocaleString("en-US")} to ${ev.to.toLocaleString("en-US")} (${a.toLocaleString("en-US")}, ${(a / model.vertices.size).toFixed(1)} sweeps)`]);
        rows.push(["Temperature", String(ev.T)]);
        rows.push(["Flips kept", `${ev.rows.length.toLocaleString("en-US")} (${(100 * ev.rows.length / Math.max(1, a)).toFixed(2)} % of attempts)`]);
        rows.push(["Sampler", "M4 plain Metropolis, uniform pick (no rejection-free speed-up)"]);
      } else if (ev.kind === "set-T") rows.push(["New temperature", `${ev.T} from attempt ${ev.attempt.toLocaleString("en-US")}`]);
      $("decision").innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("");
      $("why").textContent = L3.whyText(ev, model.vertices.size);
      return;
    }
    $("move-no").textContent = `#${ev.n + 1} · ${{click: "by hand", undo: "undo", redo: "redo"}[ev.kind] || "Monte Carlo trial" + (ev.attempt ? ` (attempt ${ev.attempt.toLocaleString("en-US")})` : "")}`;
    const rows = [];
    if (ev.kind === "trial") rows.push(["Temperature", ev.T.toFixed(2)]);
    rows.push(["Picked vertex", `[${ev.vertex.join(", ")}] · index ${ev.index} · ${ev.n_tiles} tiles meet` + (ev.slot != null ? ` · ${ev.slot + 1} of ${model.vertices.size}` : "")]);
    rows.push(["Can it flip?", ev.status === "DONE" ? "Yes: three tiles close up a hexagon" : "No: " + STATUS_SHORT[{NOT_THREEFOLD: 1, OPEN: 2, PINNED: 3, FORBIDDEN: 4}[ev.status]]]);
    if (ev.cube && stage >= 1) {
      // the centre moves to the opposite corner of the cube: old centre + the three signs.
      // On a periodic cell the engine stores the reduced image; show that in small type.
      const far = cubeModel(ev).far, same = far.join() === ev.new_vertex.join();
      rows.push([ev.changed || ev.status === "DONE" ? "New centre" : "Centre would move to",
        `[${far.join(", ")}] · index ${ev.new_index}` + (same ? "" : ` <span class="small">(stored as its cell image [${ev.new_vertex.join(", ")}])</span>`)]);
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
      const shape = {accepted: "✓", flipped: "✓", redone: "✓", rejected: "✗", undone: "↶", refused: "⊘", "no-hexagon": "·"}[ev.outcome] || "";
      rows.push(["Outcome", `<span class="out ${ev.outcome}"><span class="shape">${shape}</span>${OUTCOME[ev.outcome]}</span>`]);
      rows.push(["Energy", `${ev.E}` + (ev.changed ? ` (was ${ev.e_before})` : "")]);
    }
    $("decision").innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("");
    $("why").textContent = stage === 2 ? L3.whyText(ev, model.vertices.size)
      : stage === 1 && !ev.moves ? `Would-be flip, not allowed: the three tiles would move to the opposite faces of the cube and the centre would get index ${ev.new_index}, which the four-level rule forbids (only 1 to 4 are allowed). Nothing moves.`
      : stage === 1 ? "Trial flip (dashed): each tile moves to the opposite face of the cube. The strip below shows the hexagon's edges before and after: the six outline edges stay, the three inner edges are replaced by three new ones at the new centre. Red = a mismatch."
      : ev.kind === "trial" ? `The M4 sampler picked one vertex at random among all ${model.vertices.size} vertices (white ring).`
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
    flat.append(el("text", {x: 8, y: 16, fill: "#cfe", "font-size": 11}, showAfter ? (stage === 1 ? (ev.moves ? "trial (after)" : "would-be (not allowed)") : "after") : stage === 2 ? "before (kept)" : "before"));
    $("cube-label").textContent = `Families n${m.fams.join(", n")} · centre [${(showAfter ? m.far : m.c).join(", ")}] · tiles ${ev.cube.tiles.map(t => t[0]).join(", ")}. A flip moves the centre to the opposite corner of the cube.`;
  }
  let drag3 = null;
  cube.addEventListener("pointerdown", e => { drag3 = {x: e.clientX, y: e.clientY, yaw, pitch}; cube.setPointerCapture(e.pointerId); });
  cube.addEventListener("pointermove", e => { if (!drag3) return; yaw = drag3.yaw + (e.clientX - drag3.x) * 0.012; pitch = Math.max(-1.5, Math.min(1.5, drag3.pitch + (e.clientY - drag3.y) * 0.012)); renderCube(); });
  cube.addEventListener("pointerup", () => { drag3 = null; });

  // ------------------------------------------------------------------ energy curve
  const curve = $("curve"), cctx = curve.getContext("2d");
  function renderCurve() {
    if (!model) { L3.drawCurves(curve, [], 1, 1); return; }
    const tMax = Math.max(1, model.attempts), N = Math.max(1, model.vertices.size);
    const strips = [
      {name: "E", colour: "#ffd85e", points: model.curve.concat([[tMax, model.energy]]), step: true, min: 0},
      {name: "T", colour: "#ff9a3c", points: model.tSeries.concat([[tMax, model.T]]), step: true, min: 0},
      {name: "accept", colour: "#5fd39a", points: model.accSeries, min: 0, dots: model.accSeries.length < 60},
      {name: "W²", colour: "#9ee6ff", points: model.w2Series, dots: true},
      {name: "I/I₀ pk4", colour: "#c9a4ff", points: model.peakSeries, dots: true, min: 0},
    ];
    L3.drawCurves(curve, strips, tMax, N);
    $("curve-label").textContent = `E = ${model.energy} · T = ${model.T}`;
  }

  // ------------------------------------------------------------------ L3 histogram (engine record)
  let hist = null, histAsk = 0, histBusy = null;
  const histSources = ["cell-11", "cell-29"];
  function histWanted() { return mode === "live" && model && histSources.includes(model.name); }
  async function fetchHistogram(force, body) {
    if (!histWanted()) return;
    if (histBusy) { if (!force) return; await histBusy; }
    const now = performance.now();
    if (!force && now - histAsk < 1000) return;
    histAsk = now;
    const job = (async () => {
      try { hist = await api("/api/histogram", body); renderHistogram(); } catch (e) { $("hist-note").textContent = String(e.message || e); }
    })();
    histBusy = job;
    try { await job; } finally { if (histBusy === job) histBusy = null; }
  }
  let histLayout = null;
  function renderHistogram() {
    $("hist-card").hidden = !histWanted();
    if (!histWanted()) return;
    if (!hist || !hist.available) {
      $("hist-note").textContent = hist ? hist.why : "Waiting for the engine…";
      L3.drawHistogram($("hist"), null); $("hist-stats").innerHTML = ""; histLayout = null; return;
    }
    $("hist-note").textContent = `State after every sweep since attempt ${hist.since_attempt.toLocaleString("en-US")} (${hist.reason}), at T = ${hist.T}. Bars: share of sweeps in each ${hist.per}; white ticks: the exact Boltzmann probability.`;
    histLayout = L3.drawHistogram($("hist"), hist);
    const rows = [["Sweeps counted", hist.sweeps.toLocaleString("en-US"), hist.unknown ? `${hist.unknown} in no listed state (error)` : ""]];
    if (hist.chi2 !== undefined) {
      const pc = hist.p_corrected, verdict = hist.sweeps < 200 ? "too few sweeps to judge"
        : !hist.trusted ? "correction not yet reliable (blocking plateau not found): run longer"
        : pc >= 1e-3 ? "consistent with the exact weights" : "NOT consistent with the exact weights";
      rows.push(["Pearson χ² / dof", `${hist.chi2.toFixed(1)} / ${hist.dof}`, `p = ${hist.p_value.toExponential(2)} (as if every sweep were independent)`]);
      rows.push(["Inefficiency s = 2τ", hist.inefficiency.toFixed(2), `largest over ${hist.inefficiency_from} bars (M4 blocking${hist.no_plateau ? `; no plateau on ${hist.no_plateau} rare bar(s)` : ""})`]);
      rows.push(["χ² / s", `${hist.chi2_corrected.toFixed(1)} / ${hist.dof}`, `p = ${pc == null ? "–" : pc.toExponential(2)}: ${verdict}`]);
    }
    $("hist-stats").innerHTML = rows.map(([a, b, c]) => `<tr><td>${a}</td><td class="n">${b}</td><td class="small">${c}</td></tr>`).join("");
  }
  $("hist-restart").onclick = () => { settle().then(() => fetchHistogram(true, {action: "restart"})); };

  // ------------------------------------------------------------------ L2 panels: drawing
  const perpCanvas = $("perp"), diffCanvas = $("diff");
  let perpMark = null, diffMark = null;
  function asOf(p) {
    if (!p) return "";
    const screen = model ? model.nEvents - 1 : -1;
    const at = p.n < 0 ? "at the start" : `as of move ${p.n + 1}`;
    if (p.n === screen) return `Engine values ${at} (the state on screen).`;
    return `Engine values ${at}; the screen is at move ${screen + 1}. ` +
      (mode === "replay" ? "A replay shows the panels at the moves recorded in the run." : "They catch up when the engine sends the next panel.");
  }
  function renderPanels() {
    const mark = perpMark || (hover && hover.v ? key(hover.v) : null);
    const k = [panel && panel.n, model ? model.nEvents : -1, $("placement").value, panel && panel.perp ? panel.perp.points.length : 0, mark, diffMark && diffMark.join(), $("diff-mode").value,
               perpCanvas.clientWidth, perpCanvas.clientHeight, diffCanvas.clientWidth, mode].join("|");
    if (k === panelKey) return;
    panelKey = k;
    if (!panel) {
      P.drawPerp(perpCanvas, null); P.drawDiffraction(diffCanvas, null);
      const why = mode === "replay" ? "This run carries no panel records (recorded before stage L2)."
        : mode === "live" ? "Waiting for the engine…" : "Start the lab, or load a run.";
      $("perp-asof").textContent = why; $("diff-asof").textContent = why;
      $("perp-stats").innerHTML = $("diff-stats").innerHTML = ""; $("diff-grid").textContent = "";
      return;
    }
    const {diffraction: d} = panel, perp = perpView(panel.perp);
    P.drawPerp(perpCanvas, perp, {mark});
    P.drawDiffraction(diffCanvas, d, {mode: $("diff-mode").value, mark: diffMark});
    $("perp-asof").textContent = $("diff-asof").textContent = asOf(panel);
    const n = perp.points.length;
    const runRow = panel.perp.run_outside !== undefined
      ? [["run-outside", `Outside (run placement: ${panel.perp.run_placement})`, `${panel.perp.run_outside.toLocaleString("en-US")} of ${n.toLocaleString("en-US")}`, `${(100 * panel.perp.run_fraction).toFixed(2)} % · followed in a run`]] : [];
    $("perp-stats").innerHTML = [
      ...runRow,
      ["outside", runRow.length ? "Outside (minimax placement)" : "Outside their window", `${panel.perp.outside.toLocaleString("en-US")} of ${n.toLocaleString("en-US")}`, `${(100 * panel.perp.fraction).toFixed(2)} %` + (runRow.length ? " · jumps" : "")],
      ["excess", "Worst excess (minimax)", fmt6(panel.perp.excess), panel.perp.excess < 0 ? "< 0: ideal cut (yes/no test)" : panel.perp.excess === 0 ? "on the edge" : "> 0: sticks out"],
      ["W2", "Width W² (spread)", fmt6(perp.W2), `ideal ${perp.ideal_W2.toFixed(4)}`],
      ["strain", "Cell strain |E|", fmt6(perp.strain_norm), perp.strain_norm ? "removed before drawing" : "none"],
    ].map(([k, a, b, c]) => `<tr><td>${a}</td><td class="n" data-k="${k}">${b}</td><td class="small">${c}</td></tr>`).join("") +
      (model && model.pp ? `<tr><td colspan="3" class="small">Periodic cell: finitely many points, on a regular lattice in each window (the approximant's signature), not the dense filling of the infinite tiling.</td></tr>` : "");
    $("diff-grid").textContent = `(${d.grid})`;
    if (!peakBase || peakBase.name !== model.name) peakBase = {name: model.name, n: panel.n, h: Object.fromEntries(d.tracked.map(t => [t.name, t.height]))};
    const base = peakBase.n < 0 ? "at the start" : `at move ${peakBase.n + 1}`;
    $("diff-stats").innerHTML = `<tr><td colspan="3" class="small">Tracked peaks (M2): height |S(Q)|²/N² (lab normalisation; Tang-Jarić divide by N), 1 = every vertex in phase. I/I₀ compares with the same peak ${base}, so a weak peak is not mistaken for a faded one.</td></tr>` +
      `<tr class="small"><td>peak</td><td class="n">height</td><td class="n">I/I₀</td></tr>` +
      d.tracked.map((t, a) => { const h0 = peakBase.h[t.name];
        return `<tr><td>${a + 1} · m = (${t.m.join(", ")}) <span class="small">|Q| ${Math.hypot(...t.Q).toFixed(2)}</span></td><td class="n" data-peak="${t.name}">${fmt6(t.height)}</td><td class="n" data-ratio="${t.name}">${h0 ? (t.height / h0).toFixed(3) : "–"}</td></tr>`; }).join("") +
      `<tr><td colspan="3" class="small">${d.spots.length.toLocaleString("en-US")} spots above ${d.floor} of ${d.computed.toLocaleString("en-US")} wave vectors computed; each also at −Q.</td></tr>`;
  }
  // The window panel drawn at the chosen placement: the engine gives every point relative to the
  // minimax placement and its excess at both placements; moving all points by the difference of
  // the two origins is the only arithmetic done here.
  function perpView(perp) {
    if (!runPlacement() || perp.run_origin === undefined) return perp;
    const dx = perp.origin[0] - perp.run_origin[0], dy = perp.origin[1] - perp.run_origin[1];
    return Object.assign({}, perp, {points: perp.points.map(q => [q[0], q[1], q[2] + dx, q[3] + dy, q[5], q[4]]),
      outside: perp.run_outside, excess: perp.run_excess, placement: perp.run_placement});
  }
  const fmt6 = v => v === null || v === undefined ? "–" : Number.isInteger(v) ? String(v) : v.toFixed(6);
  function pointer(canvas, e) { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; }
  perpCanvas.addEventListener("pointermove", e => {
    if (!panel) return;
    const p = P.hitPerp(perpCanvas, perpView(panel.perp), ...pointer(perpCanvas, e));
    perpMark = p ? p[0].join(",") : null;
    hover = p ? (model.vertices.get(perpMark) || null) : null;
    perpCanvas.title = p ? `Vertex [${p[0].join(", ")}] · index ${p[1]} · window coordinate (${p[2].toFixed(4)}, ${p[3].toFixed(4)}) · ` +
      (p[4] === null ? "no window" : p[4] > 1e-9 ? `outside by ${p[4].toFixed(4)}` : `inside, margin ${(-p[4]).toFixed(4)}`) : "";
    if (hover) $("inspect").innerHTML = describeVertex(hover);
    schedule(); renderPanels();
  });
  perpCanvas.addEventListener("pointerleave", () => { perpMark = null; hover = null; schedule(); renderPanels(); });
  diffCanvas.addEventListener("pointermove", e => {
    if (!panel) return;
    const h = P.hitDiffraction(diffCanvas, panel.diffraction, ...pointer(diffCanvas, e), $("diff-mode").value);
    diffMark = h ? h.q : null;
    $("diff-hover").textContent = h ? `Q = (${h.q[0].toFixed(3)}, ${h.q[1].toFixed(3)}), |Q| = ${Math.hypot(...h.q).toFixed(3)}, I = ${h.I.toExponential(3)}` +
      (h.qperp !== undefined ? `, |Q⊥| = ${h.qperp}` : "") : "";
    renderPanels();
  });
  diffCanvas.addEventListener("pointerleave", () => { diffMark = null; $("diff-hover").textContent = ""; renderPanels(); });
  $("diff-mode").onchange = () => renderPanels();
  $("placement").onchange = () => { const p = panel; panel = null; setPanel(p); };
  for (const id of ["arrow-mode", "show-trails", "show-outside", "show-repeats", "dots"]) $(id).onchange = () => { updateLegend(); schedule(); };
  function updateLegend() {
    const idx = $("dots").value === "index";
    document.querySelectorAll(".lg-status").forEach(e => { e.hidden = idx; });
    document.querySelectorAll(".lg-index").forEach(e => { e.hidden = !idx; });
    document.querySelectorAll(".lg-arrows").forEach(e => { e.hidden = arrowMode() === "off"; });
    document.querySelectorAll(".lg-trails").forEach(e => { e.hidden = !$("show-trails").checked; });
    document.querySelectorAll(".lg-outside").forEach(e => { e.hidden = !$("show-outside").checked; });
  }
  updateLegend();

  // ------------------------------------------------------------------ inspector and pointer
  function describeVertex(entry) {
    const k = model.index(entry.v), chip = P.INDEX_COLOUR[k] ? `<i class="chip" style="background:${P.INDEX_COLOUR[k]}"></i>` : "";
    let out = `<b>Vertex</b> [${entry.v.join(", ")}]<br>${chip}index ${k} · ${entry.n} tiles meet<br>${STATUS_SHORT[entry.st]}`;
    const p = panel && panel.perp ? panel.perp.points.find(q => q[0].join(",") === key(entry.v)) : null;
    if (p) {
      const e = p[4];
      out += `<br><span class="perp-line">Perpendicular space ${panel.n < 0 ? "at the start" : "as of move " + (panel.n + 1)}: ` +
        `(<span data-w="x">${p[2].toFixed(6)}</span>, <span data-w="y">${p[3].toFixed(6)}</span>) · ` +
        (e === null ? "no window" : e > 1e-9 ? `<b style="color:${P.OUTSIDE}">outside</b> its window by <span data-w="e">${e.toFixed(6)}</span>`
          : `inside, margin <span data-w="e">${(-e).toFixed(6)}</span>`) + "</span>";
    }
    return out;
  }
  function describeTile(t) {
    const s = t.base.reduce((a, b) => a + b, 0) + model.offset;
    let out = `<b>Tile ${t.s}</b> · ${t.thick ? "thick (72°)" : "thin (36°)"}${t.pinned ? " · pinned" : ""}<br>families n${t.i}, n${t.j} · lowest corner [${t.base.join(", ")}]<br>corner indices ${s}, ${s + 1}, ${s + 1}, ${s + 2}`;
    if (t.arrows) {
      // which corner the double arrows meet at, read from the engine's codes
      const k = t.arrows.findIndex(c => Math.abs(c) === 1), [lo, hi] = EDGE_ENDS[k];
      const apex = t.arrows[k] > 0 ? hi : lo, names = ["lowest corner", "corner along n" + t.i, "top corner", "corner along n" + t.j];
      const red = EDGE_ENDS.filter(([lo, hi]) => isRed(t.poly[lo], t.poly[hi])).length;
      out += `<br>Double arrows meet at the ${names[apex]} (${t.thick ? "72°" : "144°"}); single arrows point to the obtuse ends` +
        `<br>Red edges on this tile: ${red}`;
    }
    return out;
  }
  // Is the edge from a to b (plane points) one of the engine's red edges? Compared by midpoint,
  // in any periodic repeat.
  function isRed(a, b) {
    const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
    for (const [p, q] of model.mis.values()) for (const [ox, oy] of model.copies)
      if (Math.abs((p[0] + q[0]) / 2 + ox - mx) < 1e-6 && Math.abs((p[1] + q[1]) / 2 + oy - my) < 1e-6) return true;
    return false;
  }
  const vertexRadius = () => Math.max(0.2, 11 / cam.z);
  // Map gestures. Mouse: drag pans, wheel zooms, click picks. Touch screen: one finger pans,
  // two fingers pinch (zoom about the fingers' midpoint and pan with it), a tap picks; a finger
  // lifted after a pan or a pinch never flips a hexagon. Touchpad pinch arrives as a wheel event
  // with ctrlKey. While a gesture runs the kept tile layer is drawn scaled (cheap) and the tiles
  // are painted again once it stops.
  let drag = null, pinch = null, tapBlocked = false;
  const fingers = new Map();
  const TAP_SLOP = {mouse: 3, pen: 6, touch: 10};
  function endGestureSoon(ms = 160) { gestureUntil = performance.now() + ms; setTimeout(schedule, ms + 20); }
  function startPinch() {
    const [a, b] = [...fingers.values()], r = map.getBoundingClientRect();
    const mx = (a.x + b.x) / 2 - r.left, my = (a.y + b.y) / 2 - r.top;
    const [wx, wy] = G.world(cam, mx, my);
    pinch = {d0: Math.max(10, Math.hypot(a.x - b.x, a.y - b.y)), z0: cam.z, wx, wy};
    drag = null; tapBlocked = true; $("tip").hidden = true;
  }
  map.addEventListener("pointerdown", e => {
    fingers.set(e.pointerId, {x: e.clientX, y: e.clientY});
    map.setPointerCapture(e.pointerId);
    if (fingers.size === 2) { startPinch(); return; }
    if (fingers.size > 2) return;
    tapBlocked = false;
    drag = {id: e.pointerId, x: e.clientX, y: e.clientY, cx: cam.x, cy: cam.y, moved: false, slop: TAP_SLOP[e.pointerType] || 3};
  });
  map.addEventListener("pointermove", e => {
    const r = map.getBoundingClientRect(), px = e.clientX - r.left, py = e.clientY - r.top;
    if (fingers.has(e.pointerId)) fingers.set(e.pointerId, {x: e.clientX, y: e.clientY});
    if (pinch && fingers.size >= 2) {
      const [a, b] = [...fingers.values()];
      const mx = (a.x + b.x) / 2 - r.left, my = (a.y + b.y) / 2 - r.top, d = Math.max(10, Math.hypot(a.x - b.x, a.y - b.y));
      cam.z = G.clamp(pinch.z0 * d / pinch.d0, 2, 400);
      cam.x = pinch.wx - (mx - cam.w / 2) / cam.z; cam.y = pinch.wy + (my - cam.h / 2) / cam.z;
      userMoved = true; schedule(); return;
    }
    if (drag && drag.id === e.pointerId) {
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (Math.hypot(dx, dy) > drag.slop) drag.moved = true;
      if (drag.moved) { userMoved = true; cam.x = drag.cx - dx / cam.z; cam.y = drag.cy + dy / cam.z; schedule(); return; }
    }
    if (!model || e.pointerType === "touch") return;      // no hover on a touch screen
    const [x, y] = G.world(cam, px, py), v = pickVertex(x, y, vertexRadius());
    const tip = $("tip");
    if (v) { hover = v; tip.innerHTML = describeVertex(v); }
    else { hover = null; const t = pickTile(x, y); tip.innerHTML = t ? describeTile(t) : ""; }
    tip.hidden = !tip.innerHTML; tip.style.left = Math.min(px + 14, cam.w - 240) + "px"; tip.style.top = (py + 14) + "px";
    schedule();
  });
  map.addEventListener("pointerleave", e => { if (e.pointerType !== "touch") { $("tip").hidden = true; hover = null; schedule(); } });
  function liftFinger(e, cancelled) {
    fingers.delete(e.pointerId);
    if (pinch) {
      if (fingers.size < 2) {
        pinch = null; endGestureSoon();
        // the finger still down pans on from where it is, without a jump
        const [id, f] = [...fingers.entries()][0] || [];
        drag = id === undefined ? null : {id, x: f.x, y: f.y, cx: cam.x, cy: cam.y, moved: true, slop: 10};
      }
      return null;
    }
    if (!drag || drag.id !== e.pointerId) return null;
    const moved = drag.moved; drag = null;
    if (moved) endGestureSoon(0);
    return cancelled || moved || tapBlocked ? null : e;
  }
  map.addEventListener("pointercancel", e => liftFinger(e, true));
  map.addEventListener("pointerup", ev => {
    const e = liftFinger(ev, false);
    if (!e || !model) return;
    const touch = e.pointerType === "touch";
    const r = map.getBoundingClientRect(), [x, y] = G.world(cam, e.clientX - r.left, e.clientY - r.top);
    const v = pickVertex(x, y, touch ? Math.max(0.2, 20 / cam.z) : vertexRadius());   // a fingertip is wider than a cursor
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
    // a touchpad pinch comes as small ctrlKey steps: zoom faster per step than for a mouse wheel
    const k = e.ctrlKey ? 0.01 : 0.0015, dy = e.deltaMode === 1 ? e.deltaY * 33 : e.deltaY;
    G.zoomAt(cam, e.clientX - r.left, e.clientY - r.top, Math.exp(-dy * k), 2, 400); userMoved = true;
    endGestureSoon(); schedule();
  }, {passive: false});
  $("zoom-in").onclick = () => { G.zoomAt(cam, cam.w / 2, cam.h / 2, 1.4, 2, 400); userMoved = true; schedule(); };
  $("zoom-out").onclick = () => { G.zoomAt(cam, cam.w / 2, cam.h / 2, 1 / 1.4, 2, 400); userMoved = true; schedule(); };
  $("fit").onclick = fitView;

  // ------------------------------------------------------------------ controls
  $("temp-range").oninput = () => { $("temp").value = $("temp-range").value; };
  $("temp").oninput = () => { $("temp-range").value = $("temp").value; };
  // Moves already made at the old temperature go on the screen now, so the next move shown
  // is the first one at the new temperature.
  $("temp-range").onchange = $("temp").onchange = () => { if (mode === "live" && (queue.length || inflight)) settle(); };
  $("step").onclick = () => { pause().then(step).catch(showError); };
  $("play").onclick = () => playing ? pause() : play(true);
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
    if (!$("keys").hidden) { $("keys").hidden = true; if (e.key === "?") return; }
    if (e.key === "?") { $("keys").hidden = false; return; }
    if (e.key === "a") { const sel = $("arrow-mode"), opts = ["edge", "tile", "off"]; sel.value = opts[(opts.indexOf(sel.value) + 1) % 3]; updateLegend(); schedule(); }
    if (mode === "replay" && e.key === "ArrowLeft") { play(false); scrubTo(cursor - 1); }
    if (mode === "replay" && e.key === "ArrowRight") { play(false); step(); }
    if (e.key === " " || e.key === "n") { e.preventDefault(); pause().then(step).catch(showError); }
    if (e.key === "p") playing ? pause() : play(true);
    if (e.key === "u" || (e.key === "z" && (e.ctrlKey || e.metaKey) && !e.shiftKey)) { e.preventDefault(); undo(); }
    if (e.key === "r" || (e.key === "z" && (e.ctrlKey || e.metaKey) && e.shiftKey) || (e.key === "y" && (e.ctrlKey || e.metaKey))) { e.preventDefault(); redo(); }
  });
  $("keys").onclick = () => { $("keys").hidden = true; };
  new ResizeObserver(resize).observe(map);
  new ResizeObserver(() => renderCurve()).observe(curve);
  new ResizeObserver(() => renderPanels()).observe(perpCanvas);
  new ResizeObserver(() => renderPanels()).observe(diffCanvas);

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

  // Hooks for the acceptance tests (tools/check-lab.cjs, check-l2.cjs) and for the curious.
  window.qlab = {
    draw: () => draw(), get lastDrawMs() { return lastDrawMs; },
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
        const r = await fetchTrials(5000, n - (model.flips - start), true);   // bulk: no strips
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
        // a thin tile seen small: its own 1 px outline (antialiased) can reach its centre
        const own = t.poly.map(q => G.project(cam, q[0], q[1]));
        if (own.some((q, k) => segDist(sc, [q, own[(k + 1) % 4]]) < 2.5)) { out.skipped++; continue; }
        const want = hex(COL[(t.thick ? "thick" : "thin") + (t.pinned ? "Pin" : "")]);
        out.tiles++; if (near(ps[4], want, 12)) out.tilesOk++; else out.firstBad ??= ["tile", t.s, ps[4], want];
      }
      noOverlays = true; draw(); img = grab(); noOverlays = false;
      // the dashed outline of the periodic cell is drawn over the dots; a dot within 3 px of it
      // is not judged
      const cellSegs = model.pp ? (([[ax, ay], [bx, by]]) => { const c = [[0, 0], [ax, ay], [ax + bx, ay + by], [bx, by]].map(q => G.project(cam, q[0], q[1]));
        return c.map((q, k) => [q, c[(k + 1) % 4]]); })(model.pp) : [];
      if (cam.z >= 9) for (const v of model.vertices.values()) {
        if (v.st !== 0) continue;
        const ps = around(img, v.p[0], v.p[1]); if (!ps) continue;
        if (cellSegs.some(seg => segDist(G.project(cam, v.p[0], v.p[1]), seg) < 3)) { out.skipped++; continue; }
        out.dots++; if (near(ps[4], hex(COL.can), 30)) out.dotsOk++; else out.firstBad ??= ["dot", v.v, ps[4]];
      }
      return out;
    },
    // L3 paint checks: read the drawn pixels, not the page's data.
    // Arrows (one per edge): at a point on each chevron's arm the canvas must show the arrow's
    // colour (white single, blue double), and the number of chevrons must be what the engine's
    // codes give: one per matched or open edge, two per red edge (two for a double arrow).
    arrowPaintAudit() {
      current = null; selected = null; hover = null;
      $("arrow-mode").value = "edge"; noOverlays = true; draw(); noOverlays = false;
      const W = map.width, H = map.height, img = ctx.getImageData(0, 0, W, H).data;
      const out = {tips: 0, ok: 0, clash: 0, firstBad: null};
      for (const t of lastArrowTips) {
        const [sx, sy] = G.project(cam, t.x, t.y);
        if (sx < 6 || sy < 6 || sx > cam.w - 6 || sy > cam.h - 6) continue;
        out.tips++; if (t.clash) out.clash++;
        const want = t.double ? [168, 232, 255] : [255, 255, 255];
        let good = false;
        for (let dy = -1; dy <= 1 && !good; dy++) for (let dx = -1; dx <= 1 && !good; dx++) {
          const i = ((Math.round(sy * dpr) + dy) * W + Math.round(sx * dpr) + dx) * 4;
          good = Math.abs(img[i] - want[0]) <= 40 && Math.abs(img[i + 1] - want[1]) <= 40 && Math.abs(img[i + 2] - want[2]) <= 40;
        }
        if (good) out.ok++; else out.firstBad ??= [t, [sx, sy]];
      }
      return out;
    },
    // The decision figures: the bar is filled up to p, empty after it, and the marker sits at r;
    // the strip paints red exactly the edges the engine calls a mismatch.
    figureAudit() {
      const res = {};
      if (current && current.ev.kind === "trial" && current.ev.dE > 0 && current.stage === 2) {
        const ev = current.ev, c = $("bar"), lay = L3.drawBar(c, ev), g = c.getContext("2d"), d = Math.min(2, window.devicePixelRatio || 1);
        const px = (x, y) => Array.from(g.getImageData(Math.round(x * d), Math.round(y * d), 1, 1).data.slice(0, 3));
        const mid = lay.y + lay.h / 2, away = x => lay.marker == null || Math.abs(x - lay.marker) > 6;
        const fillIn = lay.fill - 3 > lay.x0 + 1 && away(lay.fill - 3) ? px(lay.fill - 3, mid) : null;
        const empty = lay.fill + 3 < lay.x1 - 1 && away(lay.fill + 3) ? px(lay.fill + 3, mid) : null;
        res.bar = {p: ev.p_accept, fillFraction: (lay.fill - lay.x0) / (lay.x1 - lay.x0), fillIn, empty, marker: lay.marker != null ? px(lay.marker, mid) : null,
                   markerFraction: lay.marker != null ? (lay.marker - lay.x0) / (lay.x1 - lay.x0) : null, r: ev.draw};
      }
      if (current && current.ev.edges && current.stage >= 1) {
        const c = $("strip"), lay = L3.drawStrip(c, current.ev), g = c.getContext("2d"), d = Math.min(2, window.devicePixelRatio || 1);
        res.strip = lay.cells.map(([x, y, kind, row]) => ({kind, row, rgb: Array.from(g.getImageData(Math.round(x * d), Math.round(y * d), 1, 1).data.slice(0, 3))}));
      }
      return res;
    },
    // The histogram: every bar's top, read from the pixels of its column, against its count.
    histPaintAudit() {
      if (!histLayout || !hist) return null;
      const c = $("hist"), g = c.getContext("2d"), d = Math.min(2, window.devicePixelRatio || 1), out = [];
      const px = (x, y) => g.getImageData(Math.round(x * d), Math.round(y * d), 1, 1).data;
      // the white ticks cross the bars, so the bars are read with the ticks left out ...
      L3.drawHistogram(c, hist, false);
      histLayout.bars.forEach(([x, yTop, yTick, count]) => {
        let y = histLayout.base - 1;
        while (y > 0) { const p = px(x, y); if (!(Math.abs(p[0] - 60) < 20 && Math.abs(p[1] - 143) < 20 && Math.abs(p[2] - 155) < 20)) break; y -= 0.5; }
        out.push({count, share: count / Math.max(1, hist.sweeps), paintedTop: y + 0.5, expectedTop: yTop});
      });
      // ... and the ticks beside the bar, where nothing else is drawn
      L3.drawHistogram(c, hist);
      histLayout.bars.forEach(([x, yTop, yTick, count, xt], k) => { const p = px(xt, yTick); out[k].tick = p[0] > 200 && p[1] > 200 && p[2] > 200; });
      return {bars: out, sweeps: hist.sweeps, base: histLayout.base};
    },
    async runMovie(attempts, T) {
      play(false); await settle();
      if (T !== undefined) $("temp").value = T;
      let left = attempts;
      while (left > 0) { const a = Math.min(100000, left); await fetchMovie(a); left -= a; }
      drain(); refresh();
      return {attempts: model.attempts, energy: model.energy, flips: model.flips, checksum: model.checksum(), sync: $("sync").textContent,
              red: model.mis.size, names: model.names.size};
    },
    histogram: () => hist, fetchHistogram: (body) => fetchHistogram(true, body),
    get frameText() { return $("frame-time").textContent; },
    get gesture() { return {pinch: !!pinch, fingers: fingers.size, quick: gesturing(), z: cam.z, x: cam.x, y: cam.y}; },
    get layerInfo() { return {full: layer.full, why: layer.why, whys: layer.whys, t: layer.t}; },
    setSpeed(v) { $("speed").value = v; },
    play: () => play(true), pause: () => pause(),
    get current() { return current; },
    stepOne: () => step(),
    // The tile layer kept between frames (only the boxes round moved tiles painted again)
    // against a layer painted whole from the same state: how many pixels differ.
    layerCheck() {
      draw();
      const W = layer.canvas.width, H = layer.canvas.height, a = layer.canvas.getContext("2d").getImageData(0, 0, W, H).data;
      layer.key = ""; draw();
      const b = layer.canvas.getContext("2d").getImageData(0, 0, W, H).data;
      let differ = 0, worst = 0;
      for (let i = 0; i < a.length; i += 4) { const d = Math.max(Math.abs(a[i] - b[i]), Math.abs(a[i + 1] - b[i + 1]), Math.abs(a[i + 2] - b[i + 2])); if (d > 8) differ++; worst = Math.max(worst, d); }
      return {pixels: W * H, differ, worst};
    },
    get undoDepth() { return undoStack.length; }, get redoDepth() { return redoStack.length; },
    get panel() { return panel; },
    lookAt(x, y, z) { cam.x = x; cam.y = y; if (z) cam.z = z; userMoved = true; schedule(); },
    describeVertex: label => { const e = model.vertices.get(label.join(",")); return e ? describeVertex(e) : null; },
    describeTile: s => describeTile(model.tiles[s]),
    panelText: () => ({perp: $("perp-stats").innerText, diff: $("diff-stats").innerText, asof: $("perp-asof").textContent}),
    // Every edge with two tiles, from the arrows on screen: do the two arrows point the same
    // way? Returns the edges where they do not (by midpoint) and the red edges on screen.
    arrowAudit() {
      const spot = (x, y) => (Math.round(x * 1e5) + 0) + "," + (Math.round(y * 1e5) + 0);   // no "-0"
      const edges = new Map();
      for (const t of model.tiles) {
        if (!t.present || !t.arrows) continue;
        t.arrows.forEach((code, k) => {
          const [lo, hi] = EDGE_ENDS[k], a = t.poly[code > 0 ? lo : hi], b = t.poly[code > 0 ? hi : lo];
          let mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
          const [sx, sy] = model.wrapShift(mx + 1e-7, my + 1e-7); mx += sx; my += sy;
          const id = spot(mx, my);
          if (!edges.has(id)) edges.set(id, []);
          edges.get(id).push([Math.abs(code), b[0] - a[0], b[1] - a[1]]);
        });
      }
      let shared = 0, open = 0, mixed = 0;
      const reversed = [];
      for (const [id, list] of edges) {
        if (list.length === 1) { open++; continue; }
        shared++;
        const [[k0, x0, y0], [k1, x1, y1]] = list;
        if (k0 !== k1) mixed++;
        else if (x0 * x1 + y0 * y1 < 0) reversed.push(id);
      }
      const red = [...model.mis.values()].map(([p, q]) => {
        let mx = (p[0] + q[0]) / 2, my = (p[1] + q[1]) / 2;
        const [sx, sy] = model.wrapShift(mx + 1e-7, my + 1e-7);
        return spot(mx + sx, my + sy);
      });
      return {shared, open, mixed, reversed: reversed.sort(), red: red.sort(), energy: model.energy};
    },
    loadRun, scrubTo,
    playToEnd() { play(false); scrubTo(run.events.length); return {checksum: model.checksum(), sync: $("sync").textContent}; },
    ready: null,
  };
  window.qlab.ready = start();
})();
