"use strict";
// Lab studio, stage L3: drawing of the decision (acceptance bar with the random number, the
// Boltzmann curve, the twelve edges of the flip), the sentence template, the live curves and
// the histogram of visited tilings. Pure drawing: every number comes from the engine's events
// (format qlab-events/3, src/lab/session.py, src/lab/microscope.py) and histogram record
// (src/lab/histogram.py). The page decides nothing.
window.LabL3 = (() => {
  const INK = "#e8f0ec", MUTED = "#9fb8b4", LINE = "#2a4d55", RED = "#ff4d4d", OK = "#5fd39a",
        BAD = "#ff6b6b", FILL = "#2f8f73", BAR_BG = "#0b2025", DRAW = "#ffd85e", SINGLE = "#ffffff", DOUBLE = "#a8e8ff";

  function setup(canvas) {
    const r = canvas.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1);
    const w = Math.max(1, r.width), h = Math.max(1, r.height);
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
    ctx.font = "11px Segoe UI, sans-serif";
    return {ctx, w, h, dpr};
  }
  const f4 = x => x.toFixed(4);

  // ---------------------------------------------------------------- the sentence (qlab-why/1)
  // Written from the event's numbers; version 3 events store no sentence. One template, kept
  // here, versioned by the run's "why_template". Version 1 and 2 events carry their own.
  const TEMPLATE = "qlab-why/1";
  function whyText(ev, nVertices) {
    if (ev.why) return ev.why;
    if (ev.kind === "set-T") return `The temperature is set to T = ${ev.T} from attempt ${ev.attempt.toLocaleString("en-US")} on.`;
    if (ev.kind === "movie") return `Movie: attempts ${(ev.from + 1).toLocaleString("en-US")} to ${ev.to.toLocaleString("en-US")} at T = ${ev.T}; ${ev.rows.length.toLocaleString("en-US")} flips kept. A rejected attempt changes nothing, so only kept flips are sent.`;
    if (ev.kind === "keyframe") return "Keyframe: a full copy of the state, so that a replay can jump here.";
    if (ev.status === "NOT_THREEFOLD")
      return `${ev.n_tiles} tiles meet at this vertex. A flip needs exactly three tiles closing up a hexagon around it, so nothing can move here.`;
    if (ev.status === "OPEN")
      return "Three tiles meet here, but they do not close up around the vertex (it lies on the outline or on a pore edge), so there is no hexagon to flip.";
    if (ev.status === "PINNED") return "The hexagon contains a pinned tile (the fixed outline), so it may not move.";
    if (ev.status === "FORBIDDEN")
      return `The flip would move this vertex from index ${ev.index} to index ${ev.new_index}, outside the four levels 1 to 4 of the model, so the four-level rule forbids it (a short hexagon with centre index ${ev.index}).`;
    const d = ev.dE, a = ev.mismatch_before.length, b = ev.mismatch_after.length;
    const counted = `On the hexagon's edges (six on its outline, three inside before and three other ones after) the mismatches go from ${a} to ${b}, ` +
      (d ? `so the energy changes by ${d > 0 ? "+" : ""}${d}.` : "so the energy does not change: the mismatch has only moved.");
    if (ev.kind === "click") return "You flipped it by hand (no Monte Carlo test). " + counted;
    if (ev.kind === "undo") return "Undo: this flip takes back your last flip (no Monte Carlo test). " + counted;
    if (ev.kind === "redo") return "Redo: this flip makes again the flip you took back (no Monte Carlo test). " + counted;
    if (d <= 0) return counted + " The energy does not rise, so Metropolis always accepts (no random number is drawn).";
    const p = ev.p_accept, r = ev.draw;
    const head = counted + ` It costs energy: accepted only with probability exp(−${d}/T) = ${f4(p)}.`;
    return ev.outcome === "accepted" ? head + ` The random number ${f4(r)} is below it, so the flip is kept.`
                                     : head + ` The random number ${f4(r)} is not below it, so the flip is undone.`;
  }

  // ---------------------------------------------------------------- acceptance bar
  // A 0-1 bar filled to p = exp(-dE/T); the random number r dropped on it as a marker. Kept when
  // the marker lands in the filled part. Drawn only when dE > 0 (the only case with a draw).
  const BAR = {left: 10, right: 10, top: 16, height: 18};
  function drawBar(canvas, ev) {
    const {ctx, w, h} = setup(canvas);
    if (!ev) return null;
    const x0 = BAR.left, x1 = w - BAR.right, y = BAR.top, bh = BAR.height, X = v => x0 + (x1 - x0) * v;
    ctx.fillStyle = BAR_BG; ctx.fillRect(x0, y, x1 - x0, bh);
    ctx.fillStyle = FILL; ctx.fillRect(x0, y, X(ev.p_accept) - x0, bh);
    ctx.strokeStyle = LINE; ctx.lineWidth = 1; ctx.strokeRect(x0 + 0.5, y + 0.5, x1 - x0 - 1, bh - 1);
    ctx.fillStyle = MUTED; ctx.textAlign = "left"; ctx.fillText("0", x0, y + bh + 12);
    ctx.textAlign = "right"; ctx.fillText("1", x1, y + bh + 12);
    ctx.textAlign = "center"; ctx.fillStyle = INK;
    ctx.fillText(`p = e^(−ΔE/T) = ${f4(ev.p_accept)}`, Math.min(Math.max(X(ev.p_accept), x0 + 70), x1 - 70), y - 5);
    if (ev.draw != null) {
      const rx = X(ev.draw), kept = ev.outcome === "accepted";
      ctx.strokeStyle = DRAW; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(rx, y - 3); ctx.lineTo(rx, y + bh + 3); ctx.stroke();
      ctx.fillStyle = DRAW; ctx.beginPath(); ctx.moveTo(rx - 6, y + bh + 10); ctx.lineTo(rx + 6, y + bh + 10); ctx.lineTo(rx, y + bh + 3); ctx.closePath(); ctx.fill();
      ctx.fillStyle = kept ? OK : BAD; ctx.textAlign = rx > w / 2 ? "right" : "left";
      ctx.fillText(`r = ${f4(ev.draw)} ${kept ? "< p: kept ✓" : "≥ p: undone ✗"}`, rx + (rx > w / 2 ? -9 : 9), y + bh + 13);
    }
    ctx.textAlign = "left";
    return {x0, x1, y, h: bh, fill: X(ev.p_accept), marker: ev.draw != null ? X(ev.draw) : null};
  }

  // ---------------------------------------------------------------- Boltzmann curve
  function drawBoltzmann(canvas, T, dE) {
    const {ctx, w, h} = setup(canvas);
    const xMax = Math.max(6, (dE || 0) + 1), l = 26, r = w - 8, t = 8, b = h - 16;
    const X = x => l + (r - l) * x / xMax, Y = p => b - (b - t) * p;
    ctx.strokeStyle = LINE; ctx.beginPath(); ctx.moveTo(l, t); ctx.lineTo(l, b); ctx.lineTo(r, b); ctx.stroke();
    ctx.fillStyle = MUTED; ctx.fillText("1", l - 10, t + 8); ctx.fillText("0", l - 10, b + 3);
    ctx.textAlign = "right"; ctx.fillText("ΔE", r, h - 3); ctx.textAlign = "left";
    for (let x = 1; x < xMax; x++) { ctx.fillText(String(x), X(x) - 3, h - 3); }
    ctx.strokeStyle = DRAW; ctx.lineWidth = 1.5; ctx.beginPath();
    for (let k = 0; k <= 120; k++) {
      const x = xMax * k / 120, p = T > 0 ? Math.exp(-x / T) : (x === 0 ? 1 : 0);
      k ? ctx.lineTo(X(x), Y(p)) : ctx.moveTo(X(x), Y(p));
    }
    ctx.stroke();
    ctx.fillStyle = MUTED; ctx.fillText(`e^(−ΔE/T), T = ${T}`, X(xMax * 0.45), t + 10);
    if (dE != null && dE > 0) {
      const p = T > 0 ? Math.exp(-dE / T) : 0;
      ctx.strokeStyle = INK; ctx.setLineDash([3, 3]); ctx.beginPath(); ctx.moveTo(X(dE), b); ctx.lineTo(X(dE), Y(p)); ctx.lineTo(l, Y(p)); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = INK; ctx.beginPath(); ctx.arc(X(dE), Y(p), 4, 0, 2 * Math.PI); ctx.fill();
    }
  }

  // ---------------------------------------------------------------- the twelve edges
  // Two rows of nine edges: before (six outline + three inner) and after (the same six outline
  // edges + the three NEW inner edges). Each edge is a short line with the arrows of its tiles;
  // red when the two single arrows clash. The two outline edges of M3's two-edge rule are
  // bracketed. Returns {cells: [[x, y, kind]]} for the paint check.
  const KIND_COLOUR = {single: RED, ok: "#7fa7a0", open: "#56747a"};
  function drawStrip(canvas, ev) {
    const {ctx, w, h} = setup(canvas);
    if (!ev || !ev.edges) return null;
    const outline = ev.edges.filter(e => e.place === "outline");
    const before = [...outline, ...ev.edges.filter(e => e.place === "inner-before")];
    const after = [...outline, ...ev.edges.filter(e => e.place === "inner-after")];
    const toggled = new Set((ev.toggled || []).map(e => e[0].join(",") + "|" + e[1]));
    const key = e => e.edge[0].join(",") + "|" + e.edge[1];
    const left = 52, cw = (w - left - 4) / 9, rows = [[before, "before", "arrows_before", 24], [after, "after", "arrows_after", 58]];
    const cells = [];
    ctx.fillStyle = MUTED; ctx.font = "10px Segoe UI, sans-serif";
    ctx.fillText("outline (6)", left + cw * 2.1, 9); ctx.fillText("inner (3)", left + cw * 6.6, 9);
    ctx.strokeStyle = LINE; ctx.beginPath(); ctx.moveTo(left + cw * 6, 11); ctx.lineTo(left + cw * 6, h - 2); ctx.stroke();
    for (const [list, label, arrowsKey, y] of rows) {
      ctx.fillStyle = MUTED; ctx.textAlign = "left"; ctx.font = "11px Segoe UI, sans-serif"; ctx.fillText(label, 4, y + 4);
      list.forEach((e, k) => {
        const kind = e[label], cx = left + cw * (k + 0.5), half = Math.min(15, cw * 0.38);
        if (k < 6 && toggled.has(key(e))) {
          ctx.strokeStyle = DRAW; ctx.lineWidth = 1; ctx.strokeRect(cx - half - 3, y - 11, 2 * half + 6, 22);
        }
        ctx.strokeStyle = KIND_COLOUR[kind] || "#cccccc"; ctx.lineWidth = kind === "single" ? 4 : 2;
        ctx.setLineDash(kind === "open" ? [3, 3] : []);
        ctx.beginPath(); ctx.moveTo(cx - half, y); ctx.lineTo(cx + half, y); ctx.stroke(); ctx.setLineDash([]);
        cells.push([cx, y, kind, label]);
        // the arrows of the tiles on this edge, above (first tile) and below (second tile)
        (e[arrowsKey] || []).forEach((code, j) => {
          const dir = code > 0 ? 1 : -1, s = 4, ay = y + (j ? 7 : -7), tips = Math.abs(code) === 1 ? [3, -2] : [0];
          ctx.strokeStyle = Math.abs(code) === 1 ? DOUBLE : SINGLE; ctx.lineWidth = 1.4;
          for (const t of tips) {
            const tx = cx + dir * (t + 2);
            ctx.beginPath(); ctx.moveTo(tx - dir * s, ay - s * 0.7); ctx.lineTo(tx, ay); ctx.lineTo(tx - dir * s, ay + s * 0.7); ctx.stroke();
          }
        });
      });
    }
    ctx.textAlign = "left";
    return {cells};
  }

  // ---------------------------------------------------------------- live curves
  // Stacked strips sharing one time axis in sweeps (attempts / N). series: {name: [[t, v], ...]}.
  function drawCurves(canvas, strips, tMax, sweepsPer) {
    const {ctx, w, h} = setup(canvas);
    const shown = strips.filter(s => s.points.length);
    if (!shown.length) return;
    const l = 46, r = w - 8, gap = 4, axis = 13, sh = (h - axis - gap * (shown.length - 1)) / shown.length;
    const X = t => l + (r - l) * t / Math.max(1, tMax);
    shown.forEach((s, k) => {
      const top = k * (sh + gap), bottom = top + sh;
      const vals = s.points.map(p => p[1]).filter(v => v != null && isFinite(v));
      let lo = s.min ?? Math.min(...vals), hi = s.max ?? Math.max(...vals);
      if (!(hi > lo)) { hi = lo + 1; }
      const Y = v => bottom - 3 - (sh - 8) * (v - lo) / (hi - lo);
      ctx.strokeStyle = LINE; ctx.lineWidth = 1; ctx.strokeRect(l + 0.5, top + 0.5, r - l - 1, sh - 1);
      ctx.fillStyle = s.colour; ctx.font = "bold 11px Segoe UI, sans-serif"; ctx.fillText(s.name, l + 5, top + 12); ctx.font = "11px Segoe UI, sans-serif";
      ctx.fillStyle = MUTED; ctx.textAlign = "right";
      ctx.fillText(fmtAxis(hi), l - 3, top + 11); ctx.fillText(fmtAxis(lo), l - 3, bottom - 2); ctx.textAlign = "left";
      ctx.strokeStyle = s.colour; ctx.lineWidth = 1.4; ctx.beginPath();
      let started = false, last = null;
      for (const [t, v] of s.points) {
        if (v == null || !isFinite(v)) continue;
        const x = X(t), y = Y(v);
        if (!started) { ctx.moveTo(x, y); started = true; }
        else if (s.step) { ctx.lineTo(x, Y(last)); ctx.lineTo(x, y); }
        else ctx.lineTo(x, y);
        last = v;
      }
      if (s.step && started) ctx.lineTo(X(tMax), Y(last));
      ctx.stroke();
      if (s.dots) { ctx.fillStyle = s.colour; for (const [t, v] of s.points) if (v != null) { ctx.beginPath(); ctx.arc(X(t), Y(v), 2.2, 0, 2 * Math.PI); ctx.fill(); } }
    });
    ctx.fillStyle = MUTED; ctx.textAlign = "right";
    ctx.fillText(`${(tMax / sweepsPer).toFixed(2)} sweeps (${Math.round(tMax).toLocaleString("en-US")} attempts)`, r, h - 1);
    ctx.textAlign = "left"; ctx.fillText("0", l, h - 1);
  }
  const fmtAxis = v => Math.abs(v) >= 100 ? Math.round(v).toString() : Math.abs(v) >= 1 ? v.toFixed(1) : v.toFixed(3);

  // ---------------------------------------------------------------- histogram
  // Bars = fraction of sweeps spent in each tiling (or energy level); white ticks = the exact
  // Boltzmann probability at the current T (M4's exact list). Returns the layout for the paint
  // check: [[x, yTop of bar, yTick, count, x of the tick's end beside the bar]]. With ticks false
  // the ticks are left out (the paint check reads the bars alone, then the ticks).
  function drawHistogram(canvas, rep, ticks = true) {
    const {ctx, w, h} = setup(canvas);
    if (!rep || !rep.bars) return null;
    const bars = rep.bars, n = Math.max(1, rep.sweeps), l = 34, r = w - 6, t = 8, b = h - 26;
    const top = Math.max(...bars.map(x => Math.max(x.p, x.count / n)), 1e-9) * 1.1;
    const bw = (r - l) / bars.length, Y = v => b - (b - t) * v / top, out = [];
    ctx.strokeStyle = LINE; ctx.beginPath(); ctx.moveTo(l, t); ctx.lineTo(l, b); ctx.lineTo(r, b); ctx.stroke();
    ctx.fillStyle = MUTED; ctx.textAlign = "right"; ctx.fillText(top.toFixed(2), l - 3, t + 8); ctx.fillText("0", l - 3, b); ctx.textAlign = "center";
    let lastE = null;
    bars.forEach((x, k) => {
      const cx = l + bw * (k + 0.5), f = x.count / n;
      ctx.fillStyle = "#3c8f9b"; ctx.fillRect(cx - bw * 0.36, Y(f), bw * 0.72, b - Y(f));
      if (ticks) { ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(cx - bw * 0.45, Y(x.p)); ctx.lineTo(cx + bw * 0.45, Y(x.p)); ctx.stroke(); }
      if (x.E !== lastE) { ctx.fillStyle = MUTED; ctx.fillText(`E=${x.E}`, cx, b + 12); lastE = x.E; }
      out.push([cx, Y(f), Y(x.p), x.count, cx + bw * 0.405]);
    });
    ctx.textAlign = "left"; ctx.fillStyle = MUTED;
    ctx.fillText(rep.per === "tiling" ? `${bars.length} tilings (up to a shift), sorted by energy` : `${rep.states.toLocaleString("en-US")} tilings in ${bars.length} energy levels`, l, h - 2);
    return {bars: out, base: b};
  }

  return {TEMPLATE, whyText, drawBar, drawBoltzmann, drawStrip, drawCurves, drawHistogram, BAR, FILL, BAR_BG, DRAW};
})();
