"use strict";
// Stage L4 of the lab studio: the annealing console. The page draws what the engine sends
// (src/lab/console.py through lab-studio/tools/serve_lab.py) and never computes physics:
// every move, reading, zone, healing time and comparison comes from the engine.
window.L4 = (() => {
  const G = window.AtlasGeometry;
  const $ = (id) => document.getElementById(id);
  const RUNS = ["A", "B"];
  const COLOR = {A: "#6cc4ff", B: "#ffad5c"};
  const S = {
    sel: "A", live: false, playing: false, busy: false, brushOn: false,
    runs: {A: null, B: null},          // {info, status, frame, readings, cam, replay?}
    draft: {A: [], B: []},             // plan tables (beta as number or "inf")
    zone: {A: null, B: null},          // {how, slots}
    strokes: {A: [], B: []},
    diff: null, chunk: 20, lastTick: 0, frameMs: 0,
    peaks: {A: null, B: null}, spot: null, phase: {A: null, B: null},
  };
  const fmt = (x, d = 4) => (x === null || x === undefined || Number.isNaN(x)) ? "–" : Number(x).toFixed(d);
  const int = (x) => Number(x).toLocaleString("en-US");
  const betaNum = (b) => (b === "inf" ? Infinity : Number(b));
  const tOf = (b) => { const v = betaNum(b); return v === Infinity ? 0 : (v === 0 ? Infinity : 1 / v); };
  const tText = (b) => { const t = tOf(b); return t === Infinity ? "∞" : fmt(t, 3).replace(/\.?0+$/, ""); };

  async function api(path, body) {
    const opt = body === undefined ? {} : {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)};
    const r = await fetch(path, opt);
    const j = await r.json();
    if (!r.ok || j.error) throw new Error(j.error || ("HTTP " + r.status));
    return j;
  }
  function note(text, bad = false) { const el = $("run-note"); el.textContent = text; el.classList.toggle("bad", bad); }

  // ------------------------------------------------------------------ plan table
  const PRESET_FIELDS = {
    linear_beta: [["beta_start", "β from", 0], ["beta_end", "to", 4], ["steps", "steps", 9], ["sweeps", "sweeps", 1600]],
    linear_temperature: [["t_start", "T from", 3], ["t_end", "to", 0.25], ["steps", "steps", 9], ["sweeps", "sweeps", 1600]],
    geometric_temperature: [["t_start", "T from", 3], ["t_end", "to", 0.25], ["steps", "steps", 9], ["sweeps", "sweeps", 1600]],
    hold: [["beta", "β", 1], ["sweeps", "sweeps", 200]],
    quench: [["sweeps", "sweeps", 200]],
    tang_jaric: [["sweeps_per_step", "sweeps per step", 200]],
    tang_jaric_heating: [["sweeps_per_step", "sweeps per step", 200]],
  };
  function presetFields() {
    const kind = $("preset-kind").value;
    $("preset-fields").innerHTML = PRESET_FIELDS[kind].map(([k, label, v]) =>
      `<label>${label} <input type="number" data-k="${k}" value="${v}" step="any" min="0"></label>`).join(" ");
  }
  async function presetAdd() {
    const body = {kind: $("preset-kind").value};
    for (const el of $("preset-fields").querySelectorAll("input")) body[el.dataset.k] = Number(el.value);
    for (const k of ["steps", "sweeps", "sweeps_per_step"]) if (k in body) body[k] = Math.round(body[k]);
    try {
      const p = await api("/api/anneal/preset", body);
      S.draft[S.sel].push(...p.stages);
      drawPlan();
      $("plan-note").textContent = `Added: ${p.name} (built by M6's schedules module).`;
    } catch (e) { $("plan-note").textContent = "Engine: " + e.message; }
  }
  function drawPlan() {
    const rows = S.draft[S.sel];
    const tb = $("plan").querySelector("tbody");
    tb.innerHTML = rows.map((st, k) => `<tr data-k="${k}"><td>${k + 1}</td>` +
      `<td><input data-f="T" value="${tText(st.beta)}"></td><td><input data-f="beta" value="${st.beta === "inf" ? "inf" : st.beta}"></td>` +
      `<td><input data-f="sweeps" type="number" min="0" step="1" value="${st.sweeps}"></td><td><button data-del="${k}" title="Remove">×</button></td></tr>`).join("");
    drawPlanPlot();
  }
  function planEdit(ev) {
    const tr = ev.target.closest("tr"); if (!tr || ev.target.tagName !== "INPUT") return;
    const st = S.draft[S.sel][Number(tr.dataset.k)], f = ev.target.dataset.f, v = ev.target.value.trim();
    if (f === "sweeps") st.sweeps = Math.max(0, Math.round(Number(v) || 0));
    else if (f === "beta") st.beta = /^inf/i.test(v) ? "inf" : Math.max(0, Number(v) || 0);
    else { const t = /^(∞|inf)/i.test(v) ? Infinity : Number(v); st.beta = t === 0 ? "inf" : (t === Infinity ? 0 : 1 / Math.max(t, 1e-9)); }
    drawPlan();
  }
  function drawPlanPlot() {
    const c = $("plan-plot"), g = sized(c);
    const run = S.runs[S.sel];
    // Done stages from the engine's log, then what is left (engine) or the draft (no run yet).
    let segs = [];
    if (run && run.status) {
      for (const s of run.status.stage_log) segs.push({b: s.stage.beta, sw: s.stage.sweeps, zone: !!s.stage.zone, done: true});
      for (const s of run.status.remaining) segs.push({b: s.beta, sw: s.sweeps, zone: !!s.zone, done: false});
    } else segs = S.draft[S.sel].map((s) => ({b: s.beta, sw: s.sweeps, zone: false, done: false}));
    const total = segs.reduce((a, s) => a + s.sw, 0) || 1;
    const tmax = Math.max(1, ...segs.map((s) => tOf(s.b)).filter((t) => t !== Infinity));
    const y = (b) => { const t = tOf(b); return t === Infinity ? 4 : g.h - 14 - (g.h - 22) * Math.min(t, tmax) / tmax; };
    let x0 = 0;
    for (const s of segs) {
      const x1 = x0 + s.sw;
      g.ctx.strokeStyle = s.zone ? "#ffb36b" : (s.done ? "#5fd39a" : "#9fb8b4");
      g.ctx.lineWidth = 2;
      g.ctx.beginPath(); g.ctx.moveTo(4 + (g.w - 8) * x0 / total, y(s.b)); g.ctx.lineTo(4 + (g.w - 8) * x1 / total, y(s.b)); g.ctx.stroke();
      x0 = x1;
    }
    g.ctx.fillStyle = "#9fb8b4"; g.ctx.font = "10px sans-serif";
    g.ctx.fillText(`T from 0 (bottom) to ${fmt(tmax, 2)}, top line T = ∞ · ${int(total)} sweeps${run ? " · green done, orange damage" : " (draft)"}`, 6, g.h - 2);
  }

  // ------------------------------------------------------------------ runs
  function runSettings() {
    return {label: S.sel, cell: Number($("cell").value), seed: Math.round(Number($("seed").value) || 0),
      start: $("start").value, hot_sweeps: Math.round(Number($("hot-sweeps").value) || 0),
      rule: $("rule").value, read_every: Math.max(1, Math.round(Number($("read-every").value) || 1)),
      stages: S.draft[S.sel]};
  }
  async function newRun() {
    stop();
    try {
      const body = runSettings();
      const ans = await api("/api/anneal/new", body);
      S.runs[S.sel] = {info: ans.info, status: ans.status, frame: ans.frame, readings: ans.readings, cam: null, settings: body};
      S.zone[S.sel] = null; S.strokes[S.sel] = []; S.diff = null; S.started = (S.started || 0) + 1;
      $("kf-wrap-" + S.sel).hidden = true;
      S.peaks[S.sel] = null; S.phase[S.sel] = null;      // measured on the old run
      if ($("layer").value === "diff") $("layer").value = "type";
      note(`Run ${S.sel} started: ${int(ans.info.n_tiles)} tiles, ${int(ans.info.n_vertices)} vertices, seed ${body.seed}. ${ans.info.engine}.`);
      render();
    } catch (e) { note("Engine: " + e.message, true); }
  }
  function copyRun() {
    const other = S.sel === "A" ? "B" : "A";
    S.draft[other] = S.draft[S.sel].map((s) => ({...s}));
    S.copied = {...runSettings(), label: other};
    note(`Run ${other} will start with the same settings and plan; change what should differ, then start it.`);
    select(other);
  }
  function select(label) {
    S.sel = label;
    for (const r of RUNS) $("tab-" + r).classList.toggle("on", r === label);
    $("new-run").textContent = `Start run ${label}`;
    $("copy-run").textContent = `Copy to ${label === "A" ? "B" : "A"}`;
    const st = (S.runs[label] && S.runs[label].settings) || (S.copied && S.copied.label === label ? S.copied : null);
    if (st) {
      $("cell").value = st.cell; $("seed").value = st.seed; $("start").value = st.start;
      $("hot-sweeps").value = st.hot_sweeps; $("rule").value = st.rule; $("read-every").value = st.read_every;
    }
    $("hot-wrap").hidden = $("start").value !== "hot";
    drawPlan();
  }
  async function applyPlan() {
    const run = S.runs[S.sel];
    if (!run || run.replay) { note("Start the run first; until then the table is the plan it starts with."); return; }
    try {
      const ans = await api("/api/anneal/plan", {label: S.sel, stages: S.draft[S.sel]});
      run.status = ans.status;
      note(`Run ${S.sel}: from sweep ${fmt(ans.status.sweeps, 0)} on, the plan is the table (event recorded at attempt ${int(ans.status.attempt)}).`);
      render();
    } catch (e) { note("Engine: " + e.message, true); }
  }

  async function advance(label, sweeps) {
    const run = S.runs[label];
    if (!run || run.replay || run.status.finished) return false;
    const ans = await api("/api/anneal/advance", {label, sweeps, frame: true});
    run.status = ans.status; run.frame = ans.frame;
    if (ans.readings.length) run.readings.push(...ans.readings);
    return true;
  }
  async function tick() {
    if (!S.playing || S.busy) return;
    S.busy = true;
    const t0 = performance.now();
    try {
      const speed = $("speed").value;
      const dt = Math.min(0.5, (t0 - (S.lastTick || t0)) / 1000) || 0.1;
      let sweeps = speed === "max" ? S.chunk : Math.max(1, Math.round(Number(speed) * dt));
      let moved = false;
      for (const r of RUNS) moved = (await advance(r, sweeps)) || moved;
      const ms = performance.now() - t0;
      if (speed === "max") S.chunk = Math.max(1, Math.min(200000, Math.round(S.chunk * (ms < 120 ? 1.5 : 0.7))));
      if (!moved) { stop(); note("Both plans are finished. Add stages and press “Use this plan now” to go on."); }
      S.diff = null;
      render();
      S.frameMs = performance.now() - t0;
      $("frame-time").textContent = `${fmt(S.frameMs, 0)} ms per frame · ${sweeps} sweep${sweeps === 1 ? "" : "s"} per frame`;
    } catch (e) { stop(); note("Engine: " + e.message, true); }
    S.lastTick = t0; S.busy = false;
    if (S.playing) requestAnimationFrame(() => setTimeout(tick, 0));
  }
  function play() {
    if (S.playing) { stop(); return; }
    if (!RUNS.some((r) => S.runs[r] && !S.runs[r].replay)) {
      if (RUNS.some((r) => S.runs[r] && S.runs[r].replay)) { playSaved(); return; }
      note("Start run A (and B if you like) first."); return;
    }
    S.playing = true; S.lastTick = 0; $("play").textContent = "Pause"; tick();
  }
  function stop() { S.playing = false; clearTimeout(S.savedTimer); $("play").textContent = "Play"; }
  // A saved run has no engine behind it: Play steps through its stage ends, and the curves
  // grow with it (they hold the readings up to the stage end shown). Nothing is computed.
  function playSaved() {
    const saved = RUNS.filter((r) => S.runs[r] && S.runs[r].replay);
    const atEnd = saved.every((r) => Number($("kf-" + r).value) >= Number($("kf-" + r).max));
    for (const r of saved) if (atEnd) { $("kf-" + r).value = "0"; showKeyframe(r); }
    S.playing = true; $("play").textContent = "Pause"; render();
    note("Saved runs: Play steps through the end of every stage; the curves grow with it. Drag the stage sliders under the maps to go back.");
    const step = () => {
      if (!S.playing) return;
      let more = false;
      for (const r of saved) {
        const k = $("kf-" + r), v = Number(k.value);
        if (v < Number(k.max)) { k.value = String(v + 1); showKeyframe(r); more = true; }
      }
      render();
      if (more) S.savedTimer = setTimeout(step, 900); else stop();
    };
    S.savedTimer = setTimeout(step, 900);
  }
  async function stepOnce() {
    stop();
    try { for (const r of RUNS) await advance(r, 1); S.diff = null; render(); } catch (e) { note("Engine: " + e.message, true); }
  }
  async function toEnd() {
    stop();
    try {
      for (const r of RUNS) {
        const run = S.runs[r];
        if (!run || run.replay) continue;
        const left = run.status.remaining.reduce((a, s) => a + s.sweeps, 0);
        let done = 0;
        while (done < left) {
          const k = Math.min(left - done, Math.max(1, Math.floor(20e6 / run.info.n_vertices)));
          await advance(r, k); done += k;
        }
      }
      S.diff = null; render();
    } catch (e) { note("Engine: " + e.message, true); }
  }

  // ------------------------------------------------------------------ brush
  function brushToggle() {
    S.brushOn = !S.brushOn;
    $("brush-on").textContent = S.brushOn ? "Brush: on" : "Brush: off";
    $("brush-on").setAttribute("aria-pressed", String(S.brushOn));
    for (const r of RUNS) $("map-" + r).classList.toggle("brush", S.brushOn);
  }
  function brushMode() {
    const paint = $("brush-mode").value === "paint";
    $("radius-wrap").hidden = !paint; $("fraction-wrap").hidden = paint;
  }
  async function brushAt(label, pts) {
    const run = S.runs[label];
    if (!run || run.replay) { $("brush-note").textContent = `Start run ${label} first.`; return; }
    const paint = $("brush-mode").value === "paint";
    const how = paint ? {mode: "paint", radius: Number($("brush-radius").value), points: S.strokes[label].concat(pts)}
      : {mode: "disc", fraction: Number($("brush-fraction").value), x: pts[0][0], y: pts[0][1]};
    try {
      const ans = await api("/api/anneal/zone", {label, how});
      if (paint) S.strokes[label] = how.points;
      S.zone[label] = {how, slots: ans.slots};
      $("brush-apply").disabled = false; $("brush-clear").disabled = false;
      $("brush-note").textContent = `Run ${label}: ${ans.slots.length} vertices in the zone (computed by the engine${ans.how.mode === "disc" ? `, M6's disc round vertex slot ${ans.how.centre_slot}` : ""}).`;
      S.brushLabel = label;
      render();
    } catch (e) { $("brush-note").textContent = "Engine: " + e.message; }
  }
  async function brushApply() {
    const label = S.brushLabel, z = label && S.zone[label];
    if (!z) return;
    const T = Number($("brush-T").value);
    const hot = T === 0 ? "inf" : 1 / T;
    const restText = $("brush-rest").value.trim();
    const rest = restText === "" ? null : (Number(restText) === 0 ? "inf" : 1 / Number(restText));
    try {
      const ans = await api("/api/anneal/brush", {label, how: z.how, hot_beta: T >= 1000 ? 0 : hot,
        sweeps: Math.max(1, Math.round(Number($("brush-sweeps").value))), rest_beta: rest});
      const run = S.runs[label];
      run.status = ans.status; run.frame = ans.frame;
      S.zone[label] = {how: z.how, slots: ans.slots, applied: ans.zone};
      S.strokes[label] = [];
      $("brush-note").textContent = `Run ${label}: zone ${ans.zone} (${ans.slots.length} vertices) is heated first; the healing time is counted from the end of the damage.`;
      render();
    } catch (e) { $("brush-note").textContent = "Engine: " + e.message; }
  }
  function brushClear() {
    for (const r of RUNS) { S.zone[r] = null; S.strokes[r] = []; }
    $("brush-apply").disabled = true; $("brush-clear").disabled = true; render();
  }

  // ------------------------------------------------------------------ drawing helpers
  function sized(c) {
    const dpr = window.devicePixelRatio || 1, w = c.clientWidth, h = c.clientHeight;
    if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
    const ctx = c.getContext("2d"); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
    return {ctx, w, h};
  }
  function viridis(t) {     // perceptually even sequential map (5 anchors of viridis, linear between)
    const a = [[68, 1, 84], [59, 82, 139], [33, 145, 140], [94, 201, 98], [253, 231, 37]];
    t = Math.max(0, Math.min(1, t)) * 4; const k = Math.min(3, Math.floor(t)), f = t - k;
    const c = a[k].map((v, i) => Math.round(v + (a[k + 1][i] - v) * f));
    return `rgb(${c[0]},${c[1]},${c[2]})`;
  }
  function phaseColour(phi, amp) {   // cyclic hue for the phase, washed toward grey where |A| is weak
    const h = ((phi + Math.PI) / (2 * Math.PI)) * 360, sat = Math.round(20 + 60 * Math.min(1, amp / 0.3));
    return `hsl(${h.toFixed(1)},${sat}%,52%)`;
  }
  function phasonMax() {
    let m = 0;
    for (const r of RUNS) { const f = S.runs[r] && S.runs[r].frame; if (f && f.phason) for (const v of f.phason) if (v > m) m = v; }
    return m || 1;
  }
  function cellBox(info) {
    const [c0, c1] = info.cell, pts = [[0, 0], c0, [c0[0] + c1[0], c0[1] + c1[1]], c1];
    return [Math.min(...pts.map((p) => p[0])) - 1, Math.min(...pts.map((p) => p[1])) - 1, Math.max(...pts.map((p) => p[0])) + 1, Math.max(...pts.map((p) => p[1])) + 1];
  }
  function drawMap(label) {
    const c = $("map-" + label), g = sized(c), run = S.runs[label];
    if (!run || !run.frame) { g.ctx.fillStyle = "#9fb8b4"; g.ctx.fillText(`Run ${label} not started`, 12, 20); return; }
    const info = run.info, f = run.frame, e = info.basis, ctx = g.ctx;
    if (!run.cam || run.cam.w !== g.w || run.cam.h !== g.h) { const keep = run.cam; run.cam = G.fit(cellBox(info), g.w, g.h, 8); if (keep && keep.user) Object.assign(run.cam, {x: keep.x, y: keep.y, z: keep.z, user: true}); }
    const cam = run.cam, P = (x, y) => G.project(cam, x, y);
    const [c0, c1] = info.cell;
    const layer = $("layer").value, pmax = phasonMax();
    const diffSet = layer === "diff" && S.diff ? new Set((label === "A" ? S.diff.only_a : S.diff.only_b).map((t) => t.join(","))) : null;
    const shifts = [];
    for (const a of [-1, 0, 1]) for (const b of [-1, 0, 1]) shifts.push([a * c0[0] + b * c1[0], a * c0[1] + b * c1[1], a === 0 && b === 0]);
    for (const [sx, sy, home] of shifts) {
      ctx.globalAlpha = home ? 1 : 0.28;
      f.tiles.forEach((t, k) => {
        const [x, y, i, j] = t, ei = e[i], ej = e[j];
        const p = [P(x + sx, y + sy), P(x + sx + ei[0], y + sy + ei[1]), P(x + sx + ei[0] + ej[0], y + sy + ei[1] + ej[1]), P(x + sx + ej[0], y + sy + ej[1])];
        const thick = ((j - i + 5) % 5 === 1) || ((j - i + 5) % 5 === 4);
        let fill = thick ? "#427a82" : "#93b297";
        if (layer === "phason") fill = viridis(f.phason[k] / pmax);
        else if (layer === "phase" && S.phase[label] && S.phase[label].attempt === f.attempt) fill = phaseColour(...S.phase[label].tiles[k]);
        else if (diffSet) fill = diffSet.has(t.join(",")) ? "#e8c547" : (thick ? "#2c4f55" : "#55705a");
        ctx.fillStyle = fill; ctx.strokeStyle = "#0d2226"; ctx.lineWidth = 0.6;
        ctx.beginPath(); ctx.moveTo(...p[0]); for (let q = 1; q < 4; q++) ctx.lineTo(...p[q]); ctx.closePath(); ctx.fill(); ctx.stroke();
      });
      ctx.strokeStyle = "#ff4d4d"; ctx.lineWidth = Math.max(2, cam.z * 0.12);
      for (const [x, y, fam] of f.mismatches) { const a = P(x + sx, y + sy), b = P(x + sx + e[fam][0], y + sy + e[fam][1]); ctx.beginPath(); ctx.moveTo(...a); ctx.lineTo(...b); ctx.stroke(); }
    }
    ctx.globalAlpha = 1;
    // cell outline
    ctx.setLineDash([5, 4]); ctx.strokeStyle = "#d9e3e0"; ctx.lineWidth = 1;
    const q = [P(0, 0), P(c0[0], c0[1]), P(c0[0] + c1[0], c0[1] + c1[1]), P(c1[0], c1[1])];
    ctx.beginPath(); ctx.moveTo(...q[0]); for (let k = 1; k < 4; k++) ctx.lineTo(...q[k]); ctx.closePath(); ctx.stroke(); ctx.setLineDash([]);
    // zone
    const z = S.zone[label];
    if (z) {
      ctx.strokeStyle = z.applied ? "#ffb36b" : "#ffe08a"; ctx.lineWidth = 1.5;
      const r = Math.max(3, cam.z * 0.18);
      for (const s of z.slots) { const v = f.vertices[s]; if (!v) continue; const p = P(v[0], v[1]); ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, 7); ctx.stroke(); }
      if (z.how.mode === "paint" && !z.applied) {
        ctx.strokeStyle = "rgba(255,224,138,.5)"; ctx.lineWidth = Math.max(1, 2 * z.how.radius * cam.z); ctx.lineCap = "round";
        ctx.beginPath(); z.how.points.forEach((pt, k) => { const p = P(pt[0], pt[1]); k ? ctx.lineTo(...p) : ctx.moveTo(...p); }); ctx.stroke(); ctx.lineCap = "butt";
      }
    }
    $("perp-" + label).hidden = !$("show-perp").checked || !f.perp;
    if ($("show-perp").checked && f.perp) drawPerp(label);
  }
  function drawPerp(label) {
    const c = $("perp-" + label), g = sized(c), run = S.runs[label], ctx = g.ctx;
    if (!run || !run.frame || !run.frame.perp) return;
    let ext = 0; for (const p of Object.values(run.info.windows)) for (const [x, y] of p) ext = Math.max(ext, Math.abs(x), Math.abs(y));
    const s = (Math.min(g.w, g.h) / 2 - 6) / (ext * 1.5), X = (x) => g.w / 2 + x * s, Y = (y) => g.h / 2 - y * s;
    const IC = {1: "#6cc4ff", 2: "#5fd39a", 3: "#ffd85e", 4: "#ff8fb1"};
    for (const [k, poly] of Object.entries(run.info.windows)) {
      ctx.strokeStyle = IC[k]; ctx.globalAlpha = 0.6; ctx.lineWidth = 1;
      ctx.beginPath(); poly.forEach(([x, y], q) => q ? ctx.lineTo(X(x), Y(y)) : ctx.moveTo(X(x), Y(y))); ctx.closePath(); ctx.stroke();
    }
    ctx.globalAlpha = 1;
    for (const [x, y, k, out] of run.frame.perp) {
      ctx.fillStyle = IC[k];
      if (out) { ctx.strokeStyle = "#ff4d4d"; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(X(x) - 3, Y(y) - 3); ctx.lineTo(X(x) + 3, Y(y) + 3); ctx.moveTo(X(x) + 3, Y(y) - 3); ctx.lineTo(X(x) - 3, Y(y) + 3); ctx.stroke(); }
      else ctx.fillRect(X(x) - 1, Y(y) - 1, 2, 2);
    }
    ctx.fillStyle = "#9fb8b4"; ctx.font = "10px sans-serif";
    ctx.fillText(`outside: ${run.frame.outside} (×)`, 5, 11);
  }

  // ------------------------------------------------------------------ curves
  function direction(readings) {
    // For each reading: "cool" if its stage's beta is above the previous stage's, "heat" if
    // below, "hold" for the first stage; damage readings are left out of the e(T) plot.
    const out = []; let prev = null, cur = null, dir = "hold";
    for (const r of readings) {
      if (r[1] === null) { out.push(null); continue; }
      if (r[7] !== null) { out.push("zone"); continue; }
      const b = betaNum(r[1]);
      if (cur === null) cur = b;
      else if (b !== cur) { prev = cur; cur = b; dir = b > prev ? "cool" : "heat"; }
      out.push(dir);
    }
    return out;
  }
  function axes(ctx, g, x0, x1, y0, y1, xl, yl, pad) {
    ctx.strokeStyle = "#2a4d55"; ctx.fillStyle = "#9fb8b4"; ctx.font = "10px sans-serif"; ctx.lineWidth = 1;
    ctx.strokeRect(pad.l, pad.t, g.w - pad.l - pad.r, g.h - pad.t - pad.b);
    for (let k = 0; k <= 4; k++) {
      const xv = x0 + (x1 - x0) * k / 4, yv = y0 + (y1 - y0) * k / 4;
      ctx.fillText(xl(xv), pad.l + (g.w - pad.l - pad.r) * k / 4 - 8, g.h - pad.b + 12);
      ctx.fillText(yl(yv), 2, g.h - pad.b - (g.h - pad.t - pad.b) * k / 4 + 3);
    }
  }
  function mark(ctx, shape, x, y, r) {
    ctx.beginPath();
    if (shape === "cool") ctx.arc(x, y, r, 0, 7);
    else if (shape === "heat") { ctx.moveTo(x, y - r * 1.2); ctx.lineTo(x + r * 1.1, y + r * 0.8); ctx.lineTo(x - r * 1.1, y + r * 0.8); ctx.closePath(); }
    else ctx.rect(x - r, y - r, 2 * r, 2 * r);
    ctx.fill();
  }
  function drawET() {
    const c = $("eT"), g = sized(c), ctx = g.ctx, pad = {l: 44, r: 8, t: 8, b: 18};
    const live = RUNS.filter((r) => S.runs[r]);
    let tmax = 0.5, emax = 0.05;
    for (const r of live) {
      for (const row of S.runs[r].readings) { const t = tOf(row[1]); if (t !== Infinity && row[1] !== null) tmax = Math.max(tmax, t); if (t !== Infinity) emax = Math.max(emax, row[2] / S.runs[r].info.n_tiles); }
      for (const s of (S.runs[r].status.remaining || [])) { const t = tOf(s.beta); if (t !== Infinity) tmax = Math.max(tmax, t); }
    }
    tmax = Math.min(tmax * 1.05, 8); emax *= 1.08;
    const X = (t) => pad.l + (g.w - pad.l - pad.r) * Math.min(t === Infinity ? tmax : t, tmax) / tmax, Y = (e) => g.h - pad.b - (g.h - pad.t - pad.b) * e / emax;
    axes(ctx, g, 0, tmax, 0, emax, (v) => fmt(v, 2), (v) => fmt(v, 3), pad);
    ctx.fillText("T", g.w - 14, g.h - pad.b - 3);
    const pub = live.length && S.runs[live[0]].info.published;
    if (pub) {
      ctx.setLineDash([4, 4]); ctx.strokeStyle = "#d9e3e0"; ctx.lineWidth = 1; ctx.beginPath(); let first = true;
      for (const [b, e] of pub.points) { if (b === 0) continue; const t = 1 / b; if (t > tmax) continue; first ? ctx.moveTo(X(t), Y(e)) : ctx.lineTo(X(t), Y(e)); first = false; }
      ctx.stroke(); ctx.setLineDash([]);
    }
    for (const r of live) {
      const run = S.runs[r], n = run.info.n_tiles, dir = direction(run.readings);
      const stride = Math.max(1, Math.floor(run.readings.length / 4000));
      ctx.fillStyle = COLOR[r]; ctx.globalAlpha = 0.35;
      run.readings.forEach((row, k) => { if (k % stride || !dir[k] || dir[k] === "zone" || tOf(row[1]) === Infinity) return; ctx.fillRect(X(tOf(row[1])) - 1, Y(row[2] / n) - 1, 2, 2); });
      ctx.globalAlpha = 1;
      // stage means (engine: mean of the readings in the second half of each finished stage)
      let prevB = null;
      for (const s of run.status.stage_log) {
        if (s.stage.zone || s.late_mean_energy === null) continue;
        const b = betaNum(s.stage.beta);
        if (b === 0) { prevB = b; continue; }
        const shape = prevB === null || b === prevB ? "hold" : (b > prevB ? "cool" : "heat");
        prevB = b;
        ctx.fillStyle = COLOR[r]; ctx.strokeStyle = "#0d2226"; mark(ctx, shape, X(tOf(s.stage.beta)), Y(s.late_mean_energy / n), 4.5);
      }
    }
  }
  function seriesValue(kind, run, k) {
    const row = run.readings[k];
    if (kind === "energy") return row[2] / run.info.n_tiles;
    if (kind === "T") { const t = tOf(row[1]); return row[1] === null ? null : (t === Infinity ? null : t); }
    if (kind === "W2") return row[3];
    if (kind === "outside") return row[4] / run.info.n_vertices;
    if (kind === "mean_index") return row[5];
    if (kind === "acc") { if (k === 0) return null; const p = run.readings[k - 1]; return (row[6] - p[6]) / Math.max(1, row[0] - p[0]); }
    return null;
  }
  function drawTS() {
    const c = $("ts"), g = sized(c), ctx = g.ctx, pad = {l: 44, r: 8, t: 8, b: 18}, kind = $("series").value;
    const live = RUNS.filter((r) => S.runs[r]);
    let xmax = 1, ymin = Infinity, ymax = -Infinity;
    for (const r of live) {
      const run = S.runs[r]; if (!run.readings.length) continue;
      xmax = Math.max(xmax, run.readings[run.readings.length - 1][0] / run.info.n_vertices);
      for (let k = 0; k < run.readings.length; k++) { const v = seriesValue(kind, run, k); if (v === null) continue; ymin = Math.min(ymin, v); ymax = Math.max(ymax, v); }
    }
    if (!(ymax >= ymin)) { ymin = 0; ymax = 1; }
    if (kind === "mean_index") { const d = Math.max(0.01, Math.abs(ymax - 2.5), Math.abs(ymin - 2.5)); ymin = 2.5 - d; ymax = 2.5 + d; }
    if (ymax === ymin) { ymax += 0.5; ymin -= 0.5; }
    const X = (x) => pad.l + (g.w - pad.l - pad.r) * x / xmax, Y = (y) => g.h - pad.b - (g.h - pad.t - pad.b) * (y - ymin) / (ymax - ymin);
    axes(ctx, g, 0, xmax, ymin, ymax, (v) => int(Math.round(v)), (v) => fmt(v, 3), pad);
    if (kind === "mean_index") { ctx.setLineDash([3, 3]); ctx.strokeStyle = "#9fb8b4"; ctx.beginPath(); ctx.moveTo(pad.l, Y(2.5)); ctx.lineTo(g.w - pad.r, Y(2.5)); ctx.stroke(); ctx.setLineDash([]); }
    const notes = [];
    for (const r of live) {
      const run = S.runs[r], nv = run.info.n_vertices, stride = Math.max(1, Math.floor(run.readings.length / 3000));
      ctx.strokeStyle = COLOR[r]; ctx.lineWidth = 1.3; ctx.beginPath(); let pen = false;
      for (let k = 0; k < run.readings.length; k += stride) {
        const v = seriesValue(kind, run, k); if (v === null) { pen = false; continue; }
        const x = X(run.readings[k][0] / nv), y = Y(v); pen ? ctx.lineTo(x, y) : ctx.moveTo(x, y); pen = true;
      }
      ctx.stroke();
      ctx.setLineDash([2, 3]);
      for (const p of run.status.passages) { if (p.at === p.from) continue; const x = X(p.at / nv); ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, g.h - pad.b); ctx.stroke(); }
      ctx.setLineDash([]);
      const last = run.status.passages[run.status.passages.length - 1];
      if (last && last.at > last.from) notes.push(`${r}: E = 2 after ${fmt((last.at - last.from) / nv, 1)} sweeps (${int(last.moves)} accepted moves)${beforeDamage(last)}`);
    }
    $("passage-note").textContent = notes.join(" · ");
    $("passage-note").style.color = "#d9e3e0";
  }

  // ------------------------------------------------------------------ peaks and spot phase
  async function measurePeaks() {
    for (const r of RUNS) {
      const run = S.runs[r];
      if (!run || run.replay) continue;
      if (S.peaks[r] && S.peaks[r].attempt === run.status.attempt) continue;
      S.peaks[r] = await api("/api/anneal/peaks", {label: r});
    }
    if (S.spot) await measurePhase();
    drawPeaks();
  }
  async function measurePhase() {
    if (!S.spot) return;
    const radius = Number($("phase-radius").value) || 2.5;
    for (const r of RUNS) {
      const run = S.runs[r];
      if (!run || run.replay) continue;
      if (S.phase[r] && S.phase[r].attempt === run.status.attempt && S.phase[r].radius === radius && S.phase[r].m.join() === S.spot.join()) continue;
      S.phase[r] = await api("/api/anneal/phase", {label: r, m: S.spot, radius});
    }
    const a = S.phase.A || S.phase.B;
    if (a) $("phase-note").textContent = `Spot m = (${a.m.join(", ")}), |Q| = ${fmt(Math.hypot(...a.Q), 3)}; radius ${a.radius} edge lengths; whole-sample amplitude |F|/N = ${fmt(a.F, 3)}. A uniform colour means the spot's waves stay in step; a change of colour across a region is a phase slip of this spot (phason strain seen by it).`;
  }
  function peakGeom() {
    const c = $("peaks"), pad = {l: 44, r: 8, t: 8, b: 18}, w = c.clientWidth, h = c.clientHeight;
    let xmax = 1, ymin = 0.01;
    for (const r of RUNS) if (S.peaks[r]) for (const p of S.peaks[r].peaks) { xmax = Math.max(xmax, p.qperp2); ymin = Math.min(ymin, Math.max(p.ratio, 1e-3)); }
    xmax *= 1.08; const lo = Math.log10(ymin) - 0.1, hi = Math.log10(1.6);
    return {pad, w, h, xmax, lo, hi, X: (x) => pad.l + (w - pad.l - pad.r) * x / xmax, Y: (y) => h - pad.b - (h - pad.t - pad.b) * (Math.log10(Math.max(y, 1e-3)) - lo) / (hi - lo)};
  }
  function drawPeaks() {
    const c = $("peaks"), g = sized(c), ctx = g.ctx, q = peakGeom();
    axes(ctx, g, 0, q.xmax, q.lo, q.hi, (v) => fmt(v, 1), (v) => fmt(Math.pow(10, v), 2), q.pad);
    ctx.fillText("|Q⊥|²", g.w - 36, g.h - q.pad.b - 3);
    ctx.setLineDash([3, 3]); ctx.strokeStyle = "#9fb8b4"; ctx.beginPath(); ctx.moveTo(q.pad.l, q.Y(1)); ctx.lineTo(g.w - q.pad.r, q.Y(1)); ctx.stroke(); ctx.setLineDash([]);
    RUNS.forEach((r, k) => {
      if (!S.peaks[r]) return;
      for (const p of S.peaks[r].peaks) {
        const x = q.X(p.qperp2) + (k ? 4 : -4), y = q.Y(p.ratio);
        const chosen = S.spot && S.spot.join() === p.m.join();
        ctx.fillStyle = COLOR[r]; ctx.beginPath(); ctx.arc(x, y, chosen ? 6 : 3.5, 0, 7); ctx.fill();
        if (chosen) { ctx.strokeStyle = "#fff"; ctx.lineWidth = 1.5; ctx.stroke(); }
      }
    });
    const parts = RUNS.filter((r) => S.peaks[r]).map((r) => `${r} at sweep ${int(Math.round(S.peaks[r].attempt / S.runs[r].info.n_vertices))}`);
    if (!S.live) { $("peaks-note").textContent = "The peaks are measured by the engine: open the live lab (Start Lab.cmd)."; drawWheel(); return; }
    $("peaks-note").textContent = parts.length ? `Measured by the engine (M2's structure factor): ${parts.join(", ")}. ${S.peaks.A ? S.peaks.A.peaks.length : S.peaks.B.peaks.length} peaks; dashed line: I = I₀.` : "Measured by the engine when you press the button or a run pauses.";
    drawWheel();
  }
  function drawWheel() {
    const c = $("phase-wheel"), g = sized(c), ctx = g.ctx, cx = g.w / 2, cy = g.h / 2, R = Math.min(cx, cy) - 14;
    for (let k = 0; k < 72; k++) {
      const a0 = -Math.PI + k * Math.PI / 36, a1 = a0 + Math.PI / 36 + 0.01;
      ctx.fillStyle = phaseColour(a0 + Math.PI / 72, 1); ctx.beginPath(); ctx.moveTo(cx, cy); ctx.arc(cx, cy, R, -a1, -a0); ctx.closePath(); ctx.fill();
    }
    ctx.fillStyle = "#9fb8b4"; ctx.font = "10px sans-serif"; ctx.fillText("0", cx + R + 3, cy + 3); ctx.fillText("±π", cx - R - 14, cy + 3); ctx.fillText("π/2", cx - 6, cy - R - 3);
  }
  async function pickPeak(ev) {
    const r = $("peaks").getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top, q = peakGeom();
    let best = null;
    RUNS.forEach((l, k) => { if (S.peaks[l]) for (const p of S.peaks[l].peaks) { const d = Math.hypot(q.X(p.qperp2) + (k ? 4 : -4) - x, q.Y(p.ratio) - y); if (d < 12 && (!best || d < best.d)) best = {d, m: p.m}; } });
    if (!best) return;
    S.spot = best.m;
    try { await measurePhase(); $("layer").value = "phase"; render(); } catch (e) { note("Engine: " + e.message, true); }
  }

  // ------------------------------------------------------------------ status, legend
  function statText(label) {
    const run = S.runs[label]; if (!run) return "not started";
    const st = run.status, f = run.frame, n = run.info.n_tiles;
    const rem = st.remaining || [], cur = rem[0];
    const T = cur ? tText(cur.beta) : "–";
    const watch = st.passages.length && st.passages[st.passages.length - 1];
    const parts = [`${run.replay ? "saved run · " : ""}${n} tiles · sweep ${int(Math.round(st.sweeps))}`, `E = ${st.energy} (${fmt(st.energy / n, 4)} per tile)`,
      st.finished ? "plan finished" : `T = ${T}${cur && cur.zone ? ` (zone ${cur.zone} hot)` : ""}, ${int(cur.sweeps)} sweeps left in this stage, ${rem.length - 1} after`];
    if (f && f.outside !== undefined) parts.push(`outside ${f.outside}`);
    if (watch && watch.at > watch.from) parts.push(`E = 2 reached ${fmt((watch.at - watch.from) / run.info.n_vertices, 1)} sweeps after ${watch.energy_before_damage == null ? "the start" : "the damage"}${beforeDamage(watch)}`);
    return parts.join(" · ");
  }
  // A time after damage is a repair only if the run stood at E = 2 when the damage began
  // (Independent review L4): say which energy it stood at, as the engine recorded it.
  function beforeDamage(p) {
    if (p.energy_before_damage == null) return "";
    return p.energy_before_damage === 2 ? " (E was 2 before the damage: a repair)"
      : ` (E was ${p.energy_before_damage} before the damage, not 2: not a repair of a healed tiling)`;
  }
  function legend() {
    const layer = $("layer").value, items = [`<span><i class="sw thick"></i>Thick</span><span><i class="sw thin"></i>Thin</span><span><i class="sw red"></i>Mismatch</span><span>× in the inset: vertex outside its window (mean placement, M6)</span>`];
    if (layer === "phason") {
      const m = phasonMax(), stops = [0, .25, .5, .75, 1].map((t) => viridis(t)).join(",");
      items.push(`<span>phason field |h̃ − ⟨h̃⟩| per tile (mean of its corners), one scale for A and B: <i class="ramp" style="background:linear-gradient(90deg,${stops})"></i> 0 … ${fmt(m, 3)}</span>`);
    }
    if (layer === "phase") items.push(S.spot ? `<span>phase of spot (${S.spot.join(",")}) round each tile: hue = phase (wheel below the peak plot), grey = weak local amplitude</span>` : "<span>Choose a spot on the peak plot first.</span>");
    if (layer === "diff") items.push(S.diff ? `<span><i class="sw" style="background:#e8c547"></i>tiles that the other run does not have, after the best shift of the whole tiling: ${S.diff.different} of ${S.diff.n_tiles} in A, ${S.diff.only_b.length} in B (shift ${S.diff.shift.join(",")})</span>` : "<span>Comparing…</span>");
    items.push(`<span style="color:${COLOR.A}">A</span><span style="color:${COLOR.B}">B</span> on the curves`);
    $("legend4").innerHTML = items.join("");
  }
  async function render() {
    if ($("layer").value === "diff" && !S.diff && S.runs.A && S.runs.B && !S.runs.A.replay && !S.runs.B.replay && !S.diffBusy) {
      S.diffBusy = true;
      try { S.diff = await api("/api/anneal/compare", {}); } catch (e) { note("Engine: " + e.message, true); $("layer").value = "type"; }
      S.diffBusy = false;
    }
    for (const r of RUNS) { drawMap(r); $("stat-" + r).textContent = statText(r); }
    drawET(); drawTS(); drawPlanPlot(); legend();
    if (!S.playing && S.live && !S.peakBusy && RUNS.some((r) => S.runs[r] && !S.runs[r].replay && (!S.peaks[r] || S.peaks[r].attempt !== S.runs[r].status.attempt))) {
      S.peakBusy = true;
      measurePeaks().catch((e) => note("Engine: " + e.message, true)).finally(() => { S.peakBusy = false; if ($("layer").value === "phase") RUNS.forEach(drawMap); });
    } else drawPeaks();
    $("mode-badge").textContent = S.live ? "Live engine" : "No engine (saved runs only)";
    $("mode-badge").className = "badge " + (S.live ? "live" : "replay");
    window.l4ready = true;
  }

  // ------------------------------------------------------------------ map gestures (mouse and touch)
  function bindMap(label) {
    const c = $("map-" + label), ptrs = new Map();
    let drag = null, pinch = null, painted = [];
    const worldAt = (ev) => { const r = c.getBoundingClientRect(); return G.world(S.runs[label].cam, ev.clientX - r.left, ev.clientY - r.top); };
    c.addEventListener("pointerdown", (ev) => {
      if (!S.runs[label] || !S.runs[label].cam) return;
      c.setPointerCapture(ev.pointerId); ptrs.set(ev.pointerId, [ev.clientX, ev.clientY]);
      if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch = {d: Math.hypot(a[0] - b[0], a[1] - b[1]), z: S.runs[label].cam.z}; drag = null; painted = []; return; }
      if (S.brushOn) { painted = [worldAt(ev)]; return; }
      drag = {x: ev.clientX, y: ev.clientY, cx: S.runs[label].cam.x, cy: S.runs[label].cam.y};
    });
    c.addEventListener("pointermove", (ev) => {
      if (!ptrs.has(ev.pointerId)) return;
      ptrs.set(ev.pointerId, [ev.clientX, ev.clientY]);
      const cam = S.runs[label] && S.runs[label].cam; if (!cam) return;
      if (pinch && ptrs.size === 2) {
        const [a, b] = [...ptrs.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]);
        const r = c.getBoundingClientRect(); G.zoomAt(cam, (a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top, (pinch.z * d / pinch.d) / cam.z, 2, 400); cam.user = true; drawMap(label); return;
      }
      if (S.brushOn && painted.length && $("brush-mode").value === "paint") {
        const w = worldAt(ev), last = painted[painted.length - 1];
        if (Math.hypot(w[0] - last[0], w[1] - last[1]) > Number($("brush-radius").value) / 2) painted.push(w);
        return;
      }
      if (drag) { cam.x = drag.cx - (ev.clientX - drag.x) / cam.z; cam.y = drag.cy + (ev.clientY - drag.y) / cam.z; cam.user = true; drawMap(label); }
    });
    const end = (ev) => {
      ptrs.delete(ev.pointerId);
      if (ptrs.size < 2) pinch = null;
      if (S.brushOn && painted.length && ptrs.size === 0) { const pts = painted.map((p) => [Number(p[0].toFixed(4)), Number(p[1].toFixed(4))]); painted = []; brushAt(label, pts); }
      if (ptrs.size === 0) drag = null;
    };
    c.addEventListener("pointerup", end); c.addEventListener("pointercancel", end);
    c.addEventListener("wheel", (ev) => {
      const cam = S.runs[label] && S.runs[label].cam; if (!cam) return; ev.preventDefault();
      const r = c.getBoundingClientRect(); G.zoomAt(cam, ev.clientX - r.left, ev.clientY - r.top, ev.deltaY < 0 ? 1.15 : 1 / 1.15, 2, 400); cam.user = true; drawMap(label);
    }, {passive: false});
    c.addEventListener("dblclick", () => { if (S.runs[label]) { S.runs[label].cam = null; drawMap(label); } });
  }

  // ------------------------------------------------------------------ save, load, replay
  async function saveRun() {
    const run = S.runs[S.sel]; if (!run) { note(`Run ${S.sel} has not been started.`); return; }
    try {
      const rec = run.replay ? run.record : await api("/api/anneal/record", {label: S.sel});
      const blob = new Blob([JSON.stringify(rec)], {type: "application/json"});
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob);
      a.download = `anneal-${S.sel}-cell${rec.config.cell}-seed${rec.config.seed}.json`; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 2000);
      S.lastRecord = rec;
    } catch (e) { note("Engine: " + e.message, true); }
  }
  function showRecord(rec, label) {
    S.peaks[label] = null; S.phase[label] = null;
    if (rec.format !== "qlab-anneal/1") throw new Error(`Not a console run (${rec.format}).`);
    for (const ev of rec.events) if (!["plan", "brush"].includes(ev.kind)) throw new Error(`Event of kind ${ev.kind} is not known here: the run is refused.`);
    const last = rec.keyframes[rec.keyframes.length - 1];
    const cellInfo = rec.info || null;
    S.runs[label] = {replay: true, record: rec, info: cellInfo || {n_tiles: last ? last.tiles.length : rec.n_vertices, n_vertices: rec.n_vertices, cell: rec.cell, basis: rec.basis, windows: {}},
      status: {attempt: rec.final.attempt, sweeps: rec.final.attempt / rec.n_vertices, energy: rec.final.energy, finished: true, remaining: rec.final.remaining, passages: rec.passages, stage_log: rec.stage_log},
      frame: last ? {...last, vertices: [], perp: null} : null, readings: rec.readings, cam: null};
    const k = $("kf-" + label);
    k.max = String(Math.max(0, rec.keyframes.length - 1)); k.value = k.max;
    $("kf-wrap-" + label).hidden = !rec.keyframes.length;
    showKeyframe(label);
  }
  function showKeyframe(label) {
    const run = S.runs[label]; if (!run || !run.replay) return;
    const k = Number($("kf-" + label).value), kf = run.record.keyframes[k], st = run.record.stage_log[k];
    if (!kf) return;
    run.frame = {...kf, vertices: [], perp: null};
    const rec = run.record, upto = kf.attempt, last = k >= rec.keyframes.length - 1;
    if (last) {          // the last stage end shown: the whole record (it may go on past it)
      run.readings = rec.readings;
      run.status = {...run.status, attempt: rec.final.attempt, sweeps: rec.final.attempt / rec.n_vertices, energy: rec.final.energy,
        finished: !(rec.final.remaining || []).length, passages: rec.passages, stage_log: rec.stage_log, remaining: rec.final.remaining};
    } else {
      run.readings = rec.readings.filter((r) => r[0] <= upto);
      run.status = {...run.status, attempt: upto, sweeps: upto / rec.n_vertices, energy: kf.energy, finished: false,
        passages: rec.passages.filter((p) => p.at <= upto), stage_log: rec.stage_log.slice(0, k + 1),
        remaining: rec.stage_log.slice(k + 1).map((s) => s.stage)};
    }
    $("kf-label-" + label).textContent = `${k + 1} of ${run.record.keyframes.length}: sweep ${int(kf.attempt / run.record.n_vertices)}, E = ${kf.energy}${st && st.stage.zone ? " (after damage)" : ""}`;
  }
  async function loadRun(file) {
    try {
      const rec = JSON.parse(await file.text());
      showRecord(rec, S.sel);
      note(`Saved run shown as ${S.sel}: curves from its readings, the tiling at the end of its last stage. "Check replay" makes it again in the engine.`);
      render();
    } catch (e) { note("Load: " + e.message, true); }
  }
  async function checkReplay() {
    const run = S.runs[S.sel]; if (!run) return;
    try {
      const rec = run.replay ? run.record : await api("/api/anneal/record", {label: S.sel});
      const ans = await api("/api/anneal/replay", {record: rec});
      note(ans.ok ? `Replay of ${S.sel}: the engine made the run again from its record; all ${int(rec.readings.length)} readings, ${rec.passages.length} passages, ${rec.stage_log.length} stages, ${rec.keyframes.length} stage-end tilings and the final state agree exactly (hash ${ans.final.hash}).`
        : `Replay of ${S.sel} DIFFERS: ${ans.differences.join("; ")}`, !ans.ok);
      S.lastReplay = ans;
    } catch (e) { note("Engine: " + e.message, true); }
  }

  // ------------------------------------------------------------------ start
  async function init() {
    presetFields(); brushMode();
    S.draft.A = [{beta: 0, sweeps: 20}, {beta: 1, sweeps: 200}, {beta: 2, sweeps: 200}, {beta: 3, sweeps: 200}, {beta: 4, sweeps: 200}, {beta: "inf", sweeps: 200}];
    S.draft.B = S.draft.A.map((s) => ({...s}));
    $("preset-kind").addEventListener("change", presetFields);
    $("preset-add").addEventListener("click", presetAdd);
    $("plan").addEventListener("change", planEdit);
    $("plan").addEventListener("click", (ev) => { const k = ev.target.dataset && ev.target.dataset.del; if (k !== undefined) { S.draft[S.sel].splice(Number(k), 1); drawPlan(); } });
    $("row-add").addEventListener("click", () => { S.draft[S.sel].push({beta: 1, sweeps: 100}); drawPlan(); });
    $("plan-clear").addEventListener("click", () => { S.draft[S.sel] = []; drawPlan(); });
    $("plan-apply").addEventListener("click", applyPlan);
    $("start").addEventListener("change", () => { $("hot-wrap").hidden = $("start").value !== "hot"; });
    $("new-run").addEventListener("click", newRun);
    $("copy-run").addEventListener("click", copyRun);
    for (const r of RUNS) {
      $("tab-" + r).addEventListener("click", () => select(r)); bindMap(r);
      $("kf-" + r).addEventListener("input", () => { stop(); showKeyframe(r); render(); });
    }
    $("play").addEventListener("click", play);
    $("step").addEventListener("click", stepOnce);
    $("to-end").addEventListener("click", toEnd);
    $("layer").addEventListener("change", () => { S.diff = null; render(); });
    $("peaks").addEventListener("click", pickPeak);
    $("peaks-now").addEventListener("click", () => measurePeaks().catch((e) => note("Engine: " + e.message, true)));
    $("phase-radius").addEventListener("change", () => measurePhase().then(render).catch((e) => note("Engine: " + e.message, true)));
    $("series").addEventListener("change", render);
    $("show-perp").addEventListener("change", render);
    $("brush-on").addEventListener("click", brushToggle);
    $("brush-mode").addEventListener("change", brushMode);
    $("brush-apply").addEventListener("click", brushApply);
    $("brush-clear").addEventListener("click", brushClear);
    $("save-run").addEventListener("click", saveRun);
    $("check-replay").addEventListener("click", checkReplay);
    $("load-run").addEventListener("change", (ev) => ev.target.files[0] && loadRun(ev.target.files[0]));
    window.addEventListener("resize", () => render());
    document.addEventListener("keydown", (ev) => { if (ev.target.tagName === "INPUT" || ev.target.tagName === "SELECT") return; if (ev.key === " " || ev.key === "p") { ev.preventDefault(); play(); } else if (ev.key === "n") stepOnce(); else if (ev.key === "b") brushToggle(); });
    if (!window.L4_EMBEDDED_RUNS) { try { await api("/api/sources"); S.live = true; } catch (e) { S.live = false; } }
    if (window.L4_EMBEDDED_RUNS) {
      for (const [label, rec] of Object.entries(window.L4_EMBEDDED_RUNS)) showRecord(rec, label);
      $("save-run").hidden = true; $("check-replay").hidden = true;      // the viewer allows no downloads, and there is no engine
      note("Preview: saved runs, shown without Python. Move the slider under a tiling to see it at the end of each stage. The live console (start a run, brush, peaks, spot phase) needs the engine: Start Lab.cmd.");
    }
    else if (S.live) { await newRun(); }
    drawPlan();
    render();
  }
  // For the checks: where a world point of a run is on the screen, and the colour drawn there.
  function screenOf(label, x, y) {
    const c = $("map-" + label), r = c.getBoundingClientRect(), p = G.project(S.runs[label].cam, x, y);
    return [r.left + p[0], r.top + p[1]];
  }
  function pixel(id, px, py) {
    const c = $(id), dpr = c.width / c.clientWidth;
    const d = c.getContext("2d").getImageData(Math.round(px * dpr), Math.round(py * dpr), 1, 1).data;
    return [d[0], d[1], d[2], d[3]];
  }
  function mapPixel(label, x, y) { const p = G.project(S.runs[label].cam, x, y); return pixel("map-" + label, p[0], p[1]); }
  document.addEventListener("DOMContentLoaded", init);
  return {S, api, measurePeaks, measurePhase, peakGeom, phaseColour, screenOf, pixel, mapPixel, viridis, phasonMax, render, showRecord, advance, select, newRun, applyPlan, brushAt, brushApply, toEnd, checkReplay, seriesValue};
})();
