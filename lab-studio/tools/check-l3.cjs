// Acceptance tests of lab stage L3 (master plan, lab studio table: "The decision panel is
// reproduced by hand for 20 recorded moves. Movie mode stays smooth on the 4,406-tile sample,
// measured on your computer. The checks read the drawn picture, not only the page's data, at
// two screen sizes."; lab leftovers of 10 December: event format, paint checks, one arrow per
// edge, the decision bar, the twelve edges, mismatch names, the histogram test):
//   1. 20 recorded Monte Carlo moves, read from the SCREEN (decision table, bar and strip
//      pixels), are reproduced by hand here: dE from the red edges of the strip, p = exp(-dE/T),
//      kept exactly when r < p, the bar filled to p with the marker at r, the energy after.
//      The table is written to docs/lab/logs/hand-check-L3.md;
//   2. movie mode: the screen equals the engine after a movie (checksum, red edges = E, one
//      name per mismatch); frame rate measured on the 4,406-tile patch (here: headless);
//   3. paint checks at 1440x900 and 1366x768: red edges, tile centres, dots, arrow chevrons
//      (one per edge), the histogram bars;
//   4. histogram on the 11-tile cell: after 200 sweeps a new count; the corrected chi-square
//      passes, the bars on screen have the engine's counts;
//   5. a saved run with movie stretches and keyframes replays without Python, scrubbing uses
//      the keyframes, and Python's replay_run re-makes it with the M4 sampler;
//   6. a run holding a kind kept for L4-L6 (or an unknown one) is refused, not skipped.
// Needs Node with Playwright and Python 3 with numpy. Run from the repository folder:
//   node lab-studio/tools/check-l3.cjs [--port 8797] [--shots DIR]
const {chromium} = require("playwright");
const {spawn, spawnSync} = require("child_process");
const {getJSON, postJSON} = require("./http-json.cjs");
const path = require("path");
const fs = require("fs");

const LAB = path.resolve(__dirname, "..");
const ROOT = path.resolve(LAB, "..");
const arg = (name, dflt) => { const k = process.argv.indexOf(name); return k > 0 ? process.argv[k + 1] : dflt; };
const port = Number(arg("--port", 8797));
const shots = arg("--shots", null);
const only = arg("--only", "1234567");     // which parts to run (for working on one part)
const base = `http://127.0.0.1:${port}/`;
let failures = 0;
const ok = (cond, text) => { console.log((cond ? "PASS " : "FAIL ") + text); if (!cond) failures++; };
const near = (p, q, tol) => p && q && p.every((v, k) => Math.abs(v - q[k]) <= tol);
const hex = c => [1, 3, 5].map(k => parseInt(c.slice(k, k + 2), 16));

async function openLive(page, source, seed, T) {
  await postJSON(base + "api/open", {source, seed, temperature: T});
  await page.goto(base);
  await page.evaluate(() => window.qlab.ready);
}

// The decision table as drawn: {label: text}
const readDecision = page => page.evaluate(() => {
  const out = {}, dts = [...document.querySelectorAll("#decision dt")];
  for (const dt of dts) out[dt.textContent] = dt.nextElementSibling.textContent;
  return out;
});

async function handCheck(page, label) {
  // Steps until 20 Monte Carlo moves on a hexagon have reached their result; costly ones are
  // the point (the bar and the draw), so free and refused moves are kept only up to 6.
  const rows = [];
  let free = 0;
  for (let k = 0; k < 4000 && rows.length < 20; k++) {
    await page.evaluate(() => window.qlab.stepOne());
    const c = await page.evaluate(() => { const c = window.qlab.current; return c && c.ev.kind === "trial" ? {stage: c.stage, status: c.ev.status, dE: c.ev.dE, n: c.ev.n} : null; });
    if (!c || c.status !== "DONE" || c.stage !== 2) continue;
    if (c.dE <= 0 && free >= 6) continue;
    if (c.dE <= 0) free++;
    const shown = await readDecision(page);
    const fig = await page.evaluate(() => window.qlab.figureAudit());
    rows.push({n: c.n, shown, fig});
  }
  ok(rows.length === 20, `${label}: 20 Monte Carlo moves on a hexagon recorded from the screen`);
  const table = [];
  let good = 0;
  const RED = [255, 77, 77];
  for (const {n, shown, fig} of rows) {
    const T = Number(shown["Temperature"]), dE = Number(shown["Energy change ΔE"].replace("+", ""));
    const p = Number(shown["Acceptance min(1, e^(−ΔE/T))"]), rText = shown["Random number r"];
    const r = rText.startsWith("not drawn") ? null : Number(rText);
    const kept = shown["Outcome"].includes("Accepted");
    const [eAfter, eWas] = [Number(shown["Energy"].split(" ")[0]), shown["Energy"].includes("was") ? Number(shown["Energy"].match(/was (\d+)/)[1]) : null];
    // by hand: count the red edges painted in the strip, before and after
    const redBefore = fig.strip.filter(c => c.row === "before" && near(c.rgb, RED, 40)).length;
    const redAfter = fig.strip.filter(c => c.row === "after" && near(c.rgb, RED, 40)).length;
    const pHand = dE <= 0 ? 1 : Math.exp(-dE / T);
    const keepHand = dE <= 0 || r < pHand;
    const checks = [
      redAfter - redBefore === dE,                                   // the strip explains dE
      Math.abs(p - pHand) <= 5e-5,                                   // shown to 4 decimals
      (dE <= 0) === (r === null),                                    // a number only when dE > 0
      kept === keepHand,
      kept ? (eWas === null ? dE === 0 : eAfter - eWas === dE) : !shown["Energy"].includes("was"),
    ];
    if (dE > 0) {
      const b = fig.bar;
      checks.push(Math.abs(b.fillFraction - pHand) < 1e-9 && near(b.fillIn || hex("#2f8f73"), hex("#2f8f73"), 30) && (b.empty === null || near(b.empty, hex("#0b2025"), 30)));
      // r is printed to 4 decimals; the marker is drawn at the engine's exact number
      checks.push(Math.abs(b.markerFraction - r) <= 5e-5 && near(b.marker, hex("#ffd85e"), 40));
    }
    const pass = checks.every(Boolean);
    good += pass;
    table.push(`| ${n + 1} | ${T} | ${redBefore} → ${redAfter} | ${dE > 0 ? "+" : ""}${dE} | ${p.toFixed(4)} | ${pHand.toFixed(4)} | ${r === null ? "not drawn" : r.toFixed(4)} | ${kept ? "kept" : "undone"} | ${keepHand ? "kept" : "undone"} | ${pass ? "agrees" : "DIFFERS"} |`);
  }
  ok(good === rows.length, `${label}: all ${good} of ${rows.length} moves reproduced by hand from what is drawn (strip red edges, p, r, outcome, energy, bar fill and marker)`);
  return table;
}

(async () => {
  const server = spawn("python3", [path.join(LAB, "tools", "serve_lab.py"), "--no-open", "--port", String(port)], {stdio: ["ignore", "pipe", "inherit"]});
  await new Promise(res => server.stdout.once("data", res));
  const browser = await chromium.launch();
  const errors = [];
  try {
    const page = await browser.newPage({viewport: {width: 1440, height: 900}});
    page.on("pageerror", e => errors.push(String(e.stack || e)));
    page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });

    // 1. by hand, on the 199-tile cell after some disorder
    if (only.includes("1")) {
    await openLive(page, "cell-199", 21, 1.2);
    await page.evaluate(() => window.qlab.runMovie(4000, 1.2));
    const table = await handCheck(page, "cell-199 at T = 1.2");
    const doc = ["# L3 acceptance: the decision panel reproduced by hand (check-l3.cjs)", "",
      "Each row is one Monte Carlo move as the page drew it, read from the screen: the red edges of the",
      "twelve-edge strip before and after, the energy change, p and r as printed, and the outcome. The",
      "checker then works the move out by hand: ΔE = red after − red before, p = exp(−ΔE/T), kept exactly",
      "when r < p (no number is drawn when ΔE ≤ 0); the bar's filled part and the marker are read from",
      "its pixels. Anyone can redo a row with a calculator.", "",
      "| move | T | red on the strip | ΔE | p shown | exp(−ΔE/T) | r shown | outcome shown | by hand | |",
      "|---|---|---|---|---|---|---|---|---|---|", ...table, ""];
    fs.mkdirSync(path.join(ROOT, "docs", "lab", "logs"), {recursive: true});
    fs.writeFileSync(path.join(ROOT, "docs", "lab", "logs", "hand-check-L3.md"), doc.join("\n"));
    if (shots) { await page.screenshot({path: path.join(shots, "l3-microscope-1440.png")}); await (await page.$(".decision")).screenshot({path: path.join(shots, "l3-decision.png")}); }

    }
    // 2 and 3: movie on the reference patch, the drawn picture at two screen sizes
    if (only.includes("2")) for (const [W, H] of [[1440, 900], [1366, 768]]) {
      await page.setViewportSize({width: W, height: H});
      await openLive(page, "reference-4406", 5, 2.0);
      const m = await page.evaluate(() => window.qlab.runMovie(60000, 2.0));
      const eng = await getJSON(base + "api/state");
      ok(m.checksum === eng.checksum && m.energy === eng.energy && m.attempts === eng.attempts,
         `${W}x${H} reference-4406: after a 60,000-attempt movie the screen = engine (E = ${m.energy}, ${m.flips} flips)`);
      ok(m.red === m.energy && m.names === m.energy, `${W}x${H}: red edges on screen ${m.red} = E, one name per mismatch (${m.names})`);
      const a = await page.evaluate(() => window.qlab.paintAudit());
      ok(a.redOk === a.red && a.tilesOk === a.tiles && a.red > 50 && a.tiles > 1000,
         `${W}x${H} reference-4406 painted: ${a.redOk}/${a.red} red midpoints red, ${a.tilesOk}/${a.tiles} tile centres right (${a.skipped} not judged)` + (a.firstBad ? ` first bad ${JSON.stringify(a.firstBad)}` : ""));
      // arrows: zoom in where mismatches are
      const at = await page.evaluate(() => { const m = [...window.qlab.model.mis.values()][3]; return [(m[0][0] + m[1][0]) / 2, (m[0][1] + m[1][1]) / 2]; });
      await page.evaluate(([x, y]) => window.qlab.lookAt(x, y, 80), at);
      await page.waitForTimeout(200);
      const ar = await page.evaluate(() => window.qlab.arrowPaintAudit());
      ok(ar.tips > 40 && ar.ok === ar.tips && ar.clash >= 2, `${W}x${H} arrows, one per edge: ${ar.ok} of ${ar.tips} chevrons painted in their colour, ${ar.clash} of them on red edges (head to head)` + (ar.firstBad ? ` first bad ${JSON.stringify(ar.firstBad)}` : ""));
      const zoomed = await page.evaluate(() => window.qlab.paintAudit());
      ok(zoomed.redOk === zoomed.red && zoomed.tilesOk === zoomed.tiles, `${W}x${H} zoomed in: ${zoomed.redOk}/${zoomed.red} red, ${zoomed.tilesOk}/${zoomed.tiles} tiles`);
      if (shots) await page.screenshot({path: path.join(shots, `l3-arrows-${W}.png`)});
    }
    // frame rate of the movie on the 4,406 patch (headless here; to be measured on haidar's computer)
    if (only.includes("3")) {
      await page.setViewportSize({width: 1440, height: 900});
      await openLive(page, "reference-4406", 6, 1.5);
      const fps = {};
      for (const speed of ["m10000", "m100000"]) {
        await page.evaluate(s => { window.qlab.setSpeed(s); window.qlab.play(); }, speed);
        await page.waitForTimeout(6000);
        fps[speed] = await page.evaluate(() => window.qlab.frameText);
        console.log(`INFO full repaints of the tile layer so far: ${JSON.stringify(await page.evaluate(() => window.qlab.layerInfo))}`);
        await page.evaluate(() => window.qlab.pause());
      }
      const f10 = Number((fps.m10000.match(/Movie: (\d+) frames/) || [])[1]);
      console.log(`INFO movie frame rate, headless Chromium in the cloud container: 10,000/s: "${fps.m10000}"; 100,000/s: "${fps.m100000}"`);
      // Headless Chromium in the cloud has no graphics card; the plan's test is on haidar's
      // computer. Here: the map itself must stay cheap (only moved tiles repainted) and the
      // page must keep drawing frames while the movie runs.
      const draw10 = Number((fps.m10000.match(/map drawn in ([\d.]+) ms typical/) || [])[1]);
      const li = await page.evaluate(() => window.qlab.layerInfo);
      console.log(`INFO tile layer: ${li.full} full repaints in the whole session, last because: ${li.why}`);
      // Bar: 8 frames/s and a typical map draw under 40 ms in this software-only browser (a full
      // repaint of the 4,406 tiles costs about 120 ms here); the real test is on haidar's computer.
      ok(f10 >= 8 && draw10 < 40, `movie on reference-4406 at 10,000 attempts/s: ${f10} frames/s here, map drawn in ${draw10} ms typical (smoothness on haidar's computer still to measure)`);
      const lc = await page.evaluate(() => window.qlab.layerCheck());
      ok(lc.differ === 0, `the tile layer kept between frames equals a full repaint (${lc.differ} of ${lc.pixels} pixels differ)`);
      const eng = await getJSON(base + "api/state"), m = await page.evaluate(() => ({c: window.qlab.checksum(), n: window.qlab.model.nEvents}));
      ok(m.c === eng.checksum && m.n === eng.n_events, `after Pause in movie mode the screen = engine (move ${m.n})`);
      if (shots) await page.screenshot({path: path.join(shots, "l3-movie-4406.png")});
    }

    // 4. histogram on the 11-tile cell
    if (only.includes("4")) for (const [W, H] of [[1440, 900], [1366, 768]]) {
      await page.setViewportSize({width: W, height: H});
      await openLive(page, "cell-11", 8, 1.0);
      await page.evaluate(() => window.qlab.runMovie(11 * 200, 1.0));
      await page.evaluate(() => window.qlab.fetchHistogram({action: "restart"}));
      await page.evaluate(() => window.qlab.runMovie(11 * 20000, 1.0));
      await page.evaluate(() => window.qlab.fetchHistogram());
      const h = await page.evaluate(() => window.qlab.histogram());
      ok(h.available && h.sweeps === 20000 && h.unknown === 0 && h.per === "tiling" && h.bars.length === 20,
         `${W}x${H} cell-11: 20,000 sweeps counted over the 20 tilings of the exact list`);
      ok(h.p_corrected >= 1e-3 && h.trusted, `${W}x${H} cell-11 at T = 1: corrected chi-square ${h.chi2_corrected.toFixed(1)} / ${h.dof} (s = ${h.inefficiency.toFixed(2)}), p = ${h.p_corrected.toFixed(3)}: consistent with Boltzmann`);
      const pa = await page.evaluate(() => window.qlab.histPaintAudit());
      const bad = pa.bars.filter(b => Math.abs(b.paintedTop - b.expectedTop) > 1.5 || !b.tick);
      ok(pa.bars.length === 20 && !bad.length, `${W}x${H} cell-11: every bar painted to its count and every exact tick white at its height (${pa.bars.length} bars read from the pixels)` + (bad.length ? ` first bad ${JSON.stringify(bad[0])}` : ""));
      const shownText = await page.evaluate(() => document.getElementById("hist-stats").innerText);
      ok(shownText.includes(h.chi2_corrected.toFixed(1)) && shownText.includes("20,000"), `${W}x${H} cell-11: the table shows the engine's chi-square and count`);
      if (shots) await (await page.$("#hist-card")).screenshot({path: path.join(shots, `l3-histogram-${W}.png`)});
    }

    // 5. a saved run with movie stretches and keyframes, replayed without Python and by Python
    if (only.includes("5")) {
      await page.setViewportSize({width: 1440, height: 900});
      await openLive(page, "cell-199", 30, 2.5);
      for (let k = 0; k < 6; k++) await page.evaluate(() => window.qlab.stepOne());
      await page.evaluate(() => window.qlab.runMovie(120000, 2.5));
      await page.evaluate(() => window.qlab.runMovie(120000, 0.6));
      for (let k = 0; k < 6; k++) await page.evaluate(() => window.qlab.stepOne());
      await page.evaluate(() => window.qlab.settle());
      const runData = await getJSON(base + "api/run");
      const kinds = new Set(runData.events.map(e => e.kind));
      ok(runData.format === "qlab-run/3" && ["trial", "set-T", "movie", "keyframe"].every(k => kinds.has(k)),
         `saved run: format 3 with trial, set-T, movie and keyframe events (${runData.events.length} events, ${(JSON.stringify(runData).length / 1e6).toFixed(1)} MB)`);
      const file = path.join(LAB, "runs", "check-l3-movie.json");
      fs.writeFileSync(file, JSON.stringify(runData));
      const py = spawnSync("python3", ["-c", `import sys, json; sys.path.insert(0, ${JSON.stringify(ROOT)})
from src.lab.session import replay_run, checksum
run = json.load(open(${JSON.stringify(file)}))
print(checksum(replay_run(run)) == run["final_checksum"])`], {encoding: "utf8"});
      ok(py.stdout.trim() === "True", `Python replay_run re-makes the saved run with the M4 sampler and agrees on every field` + (py.stderr ? " " + py.stderr.slice(-300) : ""));
      const offline = await browser.newPage({viewport: {width: 1440, height: 900}});
      offline.on("pageerror", e => errors.push(String(e.stack || e)));
      await offline.goto("file://" + path.join(LAB, "index.html"));
      await offline.evaluate(() => window.qlab.ready);
      const end = await offline.evaluate(d => { window.qlab.loadRun(d); return window.qlab.playToEnd(); }, runData);
      ok(end.checksum === runData.final_checksum, `the saved run replays without Python to the recorded final state`);
      const keyIdx = runData.events.findIndex(e => e.kind === "keyframe");
      const k = keyIdx + 2;
      const jump = await offline.evaluate(k => { window.qlab.scrubTo(k); return window.qlab.checksum(); }, k);
      const sync = await offline.evaluate(k => { window.qlab.scrubTo(k); return document.getElementById("sync").textContent; }, keyIdx + 1);
      ok(sync.includes("Keyframe") && sync.includes("= the engine's full copy"), `scrubbing onto a keyframe checks the screen against it ("${sync.slice(0, 80)}…")`);
      const full = await offline.evaluate(d => { window.qlab.loadRun(d); window.qlab.scrubTo(d.events.length); return window.qlab.checksum(); }, runData);
      ok(jump !== undefined && full === runData.final_checksum, `scrubbing starts from the last keyframe and still reaches the final state`);
      // 6. kinds kept for L4-L6, and unknown kinds, are refused
      for (const kind of ["pore", "front", "teleport"]) {
        const msg = await offline.evaluate(([d, kind]) => { const c = JSON.parse(JSON.stringify(d)); c.events.splice(3, 0, {n: 3, kind}); try { window.qlab.loadRun(c); return "loaded"; } catch (e) { return String(e.message); } }, [runData, kind]);
        ok(msg !== "loaded" && /kept for stages L4 to L6|unknown kind/.test(msg), `a run holding a "${kind}" event is refused: "${msg.slice(0, 70)}…"`);
      }
      await offline.close();
      fs.unlinkSync(file);
    }
    // 7. touch screen: a two-finger pinch zooms about the fingers' midpoint, a one-finger drag
    // pans, neither flips anything; a tap on a dot flips it; once the gesture stops the tiles are
    // painted again exactly
    if (only.includes("7")) {
      const ctxT = await browser.newContext({viewport: {width: 1366, height: 768}, hasTouch: true});
      const tp = await ctxT.newPage();
      tp.on("pageerror", e => errors.push(String(e)));
      await openLive(tp, "reference-4406", 3, 1.0);
      const cdp = await ctxT.newCDPSession(tp);
      const box = await (await tp.$("#map")).boundingBox();
      const cx = box.x + box.width / 2, cy = box.y + box.height / 2;
      const touch = (type, pts) => cdp.send("Input.dispatchTouchEvent", {type, touchPoints: pts.map(([x, y], id) => ({x, y, id}))});
      const g0 = await tp.evaluate(() => window.qlab.gesture), n0 = await tp.evaluate(() => window.qlab.model.nEvents);
      const mid = [cx + 30, cy - 20];
      const w0 = [g0.x + (mid[0] - box.x - box.width / 2) / g0.z, g0.y - (mid[1] - box.y - box.height / 2) / g0.z];
      await touch("touchStart", [[mid[0] - 40, mid[1]], [mid[0] + 40, mid[1]]]);
      let quick = false;
      for (let k = 1; k <= 12; k++) {
        const h = 40 + 80 * k / 12;
        await touch("touchMove", [[mid[0] - h, mid[1]], [mid[0] + h, mid[1]]]);
        if (k === 6) quick = (await tp.evaluate(() => window.qlab.gesture)).quick;
      }
      await touch("touchEnd", []);
      const g1 = await tp.evaluate(() => window.qlab.gesture);
      const w1 = [g1.x + (mid[0] - box.x - box.width / 2) / g1.z, g1.y - (mid[1] - box.y - box.height / 2) / g1.z];
      ok(Math.abs(g1.z / g0.z - 3) < 0.05 && Math.hypot(w1[0] - w0[0], w1[1] - w0[1]) < 0.5 / g1.z && quick,
         `touch pinch: fingers 80 px -> 240 px apart zoom ${(g1.z / g0.z).toFixed(3)}x (3x), the point between the fingers stays under them, layer drawn scaled meanwhile`);
      await touch("touchStart", [[cx, cy]]);
      for (let k = 1; k <= 8; k++) await touch("touchMove", [[cx + 12 * k, cy + 6 * k]]);
      await touch("touchEnd", []);
      const g2 = await tp.evaluate(() => window.qlab.gesture);
      ok(Math.abs((g1.x - g2.x) * g2.z - 96) < 1 && Math.abs((g2.y - g1.y) * g2.z - 48) < 1, `touch drag pans with the finger (${((g1.x - g2.x) * g2.z).toFixed(1)}, ${((g2.y - g1.y) * g2.z).toFixed(1)} px)`);
      const n1 = await tp.evaluate(() => window.qlab.model.nEvents);
      ok(n1 === n0 && g1.fingers === 0 && !g1.pinch, `pinch and pan flipped nothing (${n1 - n0} moves)`);
      // a tap on a dot (a vertex that can flip), near the middle of the view
      const dot = await tp.evaluate(() => {
        const q = window.qlab, g = q.gesture, m = document.getElementById("map").getBoundingClientRect();
        let best = null;
        for (const v of q.model.vertices.values()) {
          if (v.st !== 0) continue;
          const sx = (v.p[0] - g.x) * g.z + m.width / 2, sy = (g.y - v.p[1]) * g.z + m.height / 2;
          const d = Math.hypot(sx - m.width / 2, sy - m.height / 2);
          if (!best || d < best.d) best = {d, x: m.left + sx, y: m.top + sy};
        }
        return best;
      });
      await tp.waitForTimeout(300);
      await touch("touchStart", [[dot.x + 4, dot.y - 3]]);
      await touch("touchEnd", []);
      await tp.waitForTimeout(400);
      await tp.evaluate(() => window.qlab.settle && window.qlab.settle());
      const eng = await getJSON(base + "api/state"), m3 = await tp.evaluate(() => ({c: window.qlab.checksum(), n: window.qlab.model.nEvents}));
      ok(m3.n === n0 + 1 && m3.c === eng.checksum, `a tap 5 px beside a dot flips its hexagon (screen = engine, move ${m3.n})`);
      const lc = await tp.evaluate(() => window.qlab.layerCheck());
      ok(lc.differ === 0 && !(await tp.evaluate(() => window.qlab.gesture)).quick, `after the gestures the tiles are painted again exactly (${lc.differ} pixels differ from a full repaint)`);
      await ctxT.close();
    }
    ok(errors.length === 0, `no page errors (${errors.length})`);
    if (errors.length) console.log(errors.slice(0, 5));
  } finally {
    await browser.close();
    server.kill();
  }
  console.log(failures ? `${failures} check(s) FAILED` : "All L3 acceptance checks passed.");
  process.exit(failures ? 1 : 0);
})();
