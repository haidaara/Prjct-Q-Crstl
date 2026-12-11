"use strict";
// Lab studio, stage L2: drawing of the perpendicular-space (window) panel and the diffraction
// panel. Pure drawing: every number comes from the engine's panel record (format qlab-panel/1,
// src/lab/panels.py), which is built from the M2 measures.
window.LabPanels = (() => {
  // Index colours, validated as a set of four on the lab's dark surface (dataviz validator:
  // CVD and normal-vision separation pass for all pairs). Index is always also written as a
  // number (facet titles, inspector), so colour is never the only cue.
  const INDEX_COLOUR = {1: "#338ced", 2: "#e76624", 3: "#00a888", 4: "#c9a4ff"};
  const OUTSIDE = "#ff6bd6";
  const INK = "#e8f0ec", MUTED = "#9fb8b4", LINE = "#2a4d55";

  function setup(canvas) {
    const r = canvas.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1);
    const w = Math.max(1, r.width), h = Math.max(1, r.height);
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
    return {ctx, w, h};
  }
  const radius = poly => Math.max(...poly.map(([x, y]) => Math.hypot(x, y)));

  // ---------------------------------------------------------------- perpendicular space
  // Four facets, one per index value, all on the same scale. Returns the layout so that the
  // page can find the point under the pointer.
  function perpLayout(w, h, perp) {
    const R = Math.max(...Object.values(perp.windows).map(radius));
    let far = 0;
    for (const p of perp.points) far = Math.max(far, Math.hypot(p[2], p[3]));
    const extent = Math.max(1.25 * R, 1.05 * far);
    const fw = w / 2, fh = (h - 4) / 2, size = Math.min(fw, fh);
    const scale = (size / 2 - 14) / extent;
    const centre = k => [((k - 1) % 2) * fw + fw / 2, Math.floor((k - 1) / 2) * fh + fh / 2 + 8];
    const toScreen = (k, x, y) => { const [cx, cy] = centre(k); return [cx + x * scale, cy - y * scale]; };
    return {scale, extent, fw, fh, centre, toScreen};
  }

  function drawPerp(canvas, perp, opts = {}) {
    const {ctx, w, h} = setup(canvas);
    if (!perp) return null;
    const L = perpLayout(w, h, perp);
    ctx.font = "11px Segoe UI, sans-serif";
    for (let k = 1; k <= 4; k++) {
      const poly = perp.windows[String(k)], [cx, cy] = L.centre(k);
      ctx.beginPath();
      poly.forEach(([x, y], a) => { const [px, py] = L.toScreen(k, x, y); a ? ctx.lineTo(px, py) : ctx.moveTo(px, py); });
      ctx.closePath();
      ctx.fillStyle = "rgba(255,255,255,0.05)"; ctx.fill();
      ctx.strokeStyle = "#cfe8e2"; ctx.lineWidth = 1.2; ctx.stroke();
      ctx.fillStyle = INDEX_COLOUR[k]; ctx.beginPath(); ctx.arc(cx - L.fw / 2 + 12, cy - L.fh / 2 + 4, 4.5, 0, 2 * Math.PI); ctx.fill();
      ctx.fillStyle = INK; ctx.fillText(`index ${k}`, cx - L.fw / 2 + 21, cy - L.fh / 2 + 8);
    }
    // points: inside first, then outside on top with a ring
    const counts = {1: 0, 2: 0, 3: 0, 4: 0}, out = {1: 0, 2: 0, 3: 0, 4: 0};
    for (const pass of [0, 1]) for (const p of perp.points) {
      const [, k, x, y, e] = p, outside = e === null || e > 1e-9;
      if ((pass === 1) !== outside || !(k >= 1 && k <= 4)) continue;
      if (!pass) counts[k]++; else { counts[k]++; out[k]++; }
      const [px, py] = L.toScreen(k, x, y);
      ctx.beginPath(); ctx.arc(px, py, outside ? 3.2 : 2.1, 0, 2 * Math.PI);
      ctx.fillStyle = INDEX_COLOUR[k]; ctx.fill();
      if (outside) { ctx.strokeStyle = OUTSIDE; ctx.lineWidth = 1.6; ctx.stroke(); }
    }
    for (let k = 1; k <= 4; k++) {
      const [cx, cy] = L.centre(k);
      ctx.fillStyle = out[k] ? OUTSIDE : MUTED;
      ctx.fillText(`${counts[k]} pts${out[k] ? ` · ${out[k]} out` : ""}`, cx - L.fw / 2 + 21, cy - L.fh / 2 + 21);
    }
    // a marked vertex (hover or selection in the tiling)
    if (opts.mark) {
      const p = perp.points.find(q => q[0].join(",") === opts.mark);
      if (p) {
        const [px, py] = L.toScreen(p[1], p[2], p[3]);
        ctx.beginPath(); ctx.arc(px, py, 7, 0, 2 * Math.PI); ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 2; ctx.stroke();
      }
    }
    // scale bar: one unit of the perpendicular coordinate
    ctx.strokeStyle = MUTED; ctx.lineWidth = 1; ctx.beginPath();
    ctx.moveTo(8, h - 6); ctx.lineTo(8 + L.scale, h - 6); ctx.moveTo(8, h - 9); ctx.lineTo(8, h - 3); ctx.moveTo(8 + L.scale, h - 9); ctx.lineTo(8 + L.scale, h - 3); ctx.stroke();
    ctx.fillStyle = MUTED; ctx.fillText("1 unit", 12 + L.scale, h - 2);
    return L;
  }

  function hitPerp(canvas, perp, px, py) {
    if (!perp) return null;
    const r = canvas.getBoundingClientRect(), L = perpLayout(r.width, r.height, perp);
    let best = null, bestD = 7;
    for (const p of perp.points) {
      const [sx, sy] = L.toScreen(p[1], p[2], p[3]), d = Math.hypot(sx - px, sy - py);
      if (d < bestD) { bestD = d; best = p; }
    }
    return best;
  }

  // ---------------------------------------------------------------- diffraction
  function diffLayout(w, h, diff) {
    const size = Math.min(w, h), scale = (size / 2 - 12) / diff.qmax;
    return {cx: w / 2, cy: h / 2, scale, rmax: size / 26};
  }
  function spotRadius(I, L, mode) {
    if (mode === "log") return I > 0 ? Math.max(0, L.rmax * (Math.log10(I) + 5) / 5) : 0;
    return L.rmax * Math.sqrt(I);       // area proportional to the intensity
  }
  function drawDiffraction(canvas, diff, opts = {}) {
    const {ctx, w, h} = setup(canvas);
    if (!diff) return null;
    const L = diffLayout(w, h, diff), mode = opts.mode || "area";
    ctx.fillStyle = "#06161a"; ctx.beginPath(); ctx.arc(L.cx, L.cy, diff.qmax * L.scale + 6, 0, 2 * Math.PI); ctx.fill();
    ctx.strokeStyle = LINE; ctx.lineWidth = 1; ctx.stroke();
    ctx.fillStyle = "rgba(255,255,255,0.92)";
    for (const s of diff.spots) {
      const r = spotRadius(s[2], L, mode);
      if (r < 0.35) continue;
      for (const sg of [1, -1]) {
        ctx.beginPath(); ctx.arc(L.cx + sg * s[0] * L.scale, L.cy - sg * s[1] * L.scale, r, 0, 2 * Math.PI); ctx.fill();
      }
    }
    // the four tracked peaks of M2 (and their partners at -Q)
    ctx.font = "bold 11px Segoe UI, sans-serif";
    diff.tracked.forEach((t, a) => {
      for (const sg of [1, -1]) {
        const x = L.cx + sg * t.Q[0] * L.scale, y = L.cy - sg * t.Q[1] * L.scale;
        if (Math.hypot(t.Q[0], t.Q[1]) > diff.qmax) continue;
        ctx.beginPath(); ctx.arc(x, y, spotRadius(t.height, L, mode) + 4, 0, 2 * Math.PI);
        ctx.strokeStyle = "#ffd85e"; ctx.lineWidth = 1.5; ctx.stroke();
        if (sg === 1) { ctx.fillStyle = "#ffd85e"; ctx.fillText(String(a + 1), x + spotRadius(t.height, L, mode) + 5, y - 4); }
      }
    });
    ctx.font = "11px Segoe UI, sans-serif"; ctx.fillStyle = MUTED;
    ctx.fillText(`|Q| ≤ ${diff.qmax}`, 6, h - 6);
    if (opts.mark) {
      const [qx, qy] = opts.mark;
      ctx.beginPath(); ctx.arc(L.cx + qx * L.scale, L.cy - qy * L.scale, 9, 0, 2 * Math.PI); ctx.strokeStyle = "#9ee6ff"; ctx.lineWidth = 2; ctx.stroke();
    }
    return L;
  }
  function hitDiffraction(canvas, diff, px, py, mode) {
    if (!diff) return null;
    const r = canvas.getBoundingClientRect(), L = diffLayout(r.width, r.height, diff);
    let best = null, bestD = Infinity;
    for (const s of diff.spots) for (const sg of [1, -1]) {
      const x = L.cx + sg * s[0] * L.scale, y = L.cy - sg * s[1] * L.scale, d = Math.hypot(x - px, y - py);
      const reach = Math.max(6, spotRadius(s[2], L, mode) + 2);
      if (d < reach && d < bestD) { bestD = d; best = {q: [sg * s[0], sg * s[1]], I: s[2], qperp: s[3]}; }
    }
    return best;
  }

  return {INDEX_COLOUR, OUTSIDE, drawPerp, hitPerp, drawDiffraction, hitDiffraction};
})();
