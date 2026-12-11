// Acceptance tests of lab stage L2 (master plan, lab studio table: "The perfect tiling shows
// no red edge and every point inside the window. Inspector values equal the M2 measures."; M2
// section: "no red edge on the perfect tiling with a fixed outline, and exactly two on a
// periodic cell in its lowest state"):
//   1. arrows on screen: on every shared edge the two tiles' arrows are of one kind, and they
//      point opposite ways exactly on the red edges; none on the perfect patch, two on cells;
//   2. perpendicular space: every point inside its window on the perfect patch and the ideal
//      cells; after disorder the panel's numbers equal M2's, computed separately in Python
//      from the engine's state (tools/m2_values.py, no lab code);
//   3. the inspector's window coordinate for sampled vertices equals M2's excess;
//   4. diffraction: the four tracked peak heights on screen equal M2's measure_all;
//   5. a saved run carries panel keyframes that replay without Python; an L1 run still replays.
// Needs Node with Playwright and Python 3 with numpy. Run from the repository folder:
//   node lab-studio/tools/check-l2.cjs [--port 8798] [--shots DIR]
const {chromium} = require("playwright");
const {spawn, spawnSync} = require("child_process");
const {getJSON, postJSON} = require("./http-json.cjs");
const path = require("path");
const fs = require("fs");

const LAB = path.resolve(__dirname, "..");
const arg = (name, dflt) => { const k = process.argv.indexOf(name); return k > 0 ? process.argv[k + 1] : dflt; };
const port = Number(arg("--port", 8798));
const shots = arg("--shots", null);
const base = `http://127.0.0.1:${port}/`;
let failures = 0;
const ok = (cond, text) => { console.log((cond ? "PASS " : "FAIL ") + text); if (!cond) failures++; };
const close = (a, b, tol = 6e-7) => Math.abs(a - b) <= tol;

function m2Values(snap) {
  const r = spawnSync("python3", [path.join(LAB, "tools", "m2_values.py")], {input: JSON.stringify(snap), maxBuffer: 1 << 28});
  if (r.status !== 0) throw Error(String(r.stderr));
  return JSON.parse(r.stdout);
}

async function waitPanel(page) {
  for (let k = 0; k < 400; k++) {
    const s = await page.evaluate(() => { const p = window.qlab.panel, m = window.qlab.model; return p && m && p.n === m.nEvents - 1; });
    if (s) return true;
    await page.waitForTimeout(100);
  }
  return false;
}

// What the page shows, read from the screen (tables and inspector), not from the engine record.
async function screenValues(page, sample) {
  return page.evaluate(sample => {
    const num = sel => { const el = document.querySelector(sel); return el ? Number(el.textContent.replace(/,/g, "")) : NaN; };
    const cell = label => document.querySelector(`#perp-stats td[data-k="${label}"]`).textContent;
    const outside = cell("outside");
    const peaks = {};
    for (const td of document.querySelectorAll("#diff-stats td[data-peak]")) peaks[td.dataset.peak] = Number(td.textContent);
    const inspector = {};
    for (const label of sample) {
      const div = document.createElement("div"); div.innerHTML = window.qlab.describeVertex(label) || "";
      const e = div.querySelector('[data-w="e"]');
      inspector[label.join(",")] = e ? (div.textContent.includes("outside") ? 1 : -1) * Number(e.textContent) : null;
    }
    return {outside: Number(outside.split(" of ")[0].replace(/,/g, "")), of: Number(outside.split(" of ")[1].replace(/,/g, "")),
      excess: Number(cell("excess")), W2: Number(cell("W2")), peaks, inspector,
      audit: window.qlab.arrowAudit(), energy: window.qlab.model.energy, points: window.qlab.panel.perp.points.length};
  }, sample);
}

async function compareWithM2(page, label, expectRed) {
  ok(await waitPanel(page), `${label}: the panels show the state on screen`);
  const snap = await getJSON(base + "api/state");
  const m2 = m2Values(snap);
  const labels = snap.vertices.map(v => v[0]);
  const sample = labels.filter((_, k) => k % Math.max(1, Math.floor(labels.length / 30)) === 0).slice(0, 30);
  const s = await screenValues(page, sample);
  const a = s.audit;
  ok(a.mixed === 0 && a.shared > 0, `${label}: ${a.shared} shared edges, each with two arrows of one kind`);
  ok(JSON.stringify(a.reversed) === JSON.stringify(a.red), `${label}: arrows point opposite ways on exactly the ${a.red.length} red edges`);
  ok(a.red.length === s.energy && s.energy === m2.single, `${label}: red edges ${a.red.length} = energy ${s.energy} = M2 reversed single pairs ${m2.single}`);
  if (expectRed !== undefined) ok(a.red.length === expectRed, `${label}: ${expectRed} red edge(s) expected, ${a.red.length} shown`);
  const M = m2.measures, n = s.of;
  ok(n === M.n_vertices && s.points === n, `${label}: ${n} points in the window panel = M2's ${M.n_vertices} vertices`);
  ok(close(s.outside / n, M.window_outside_minimax, 1e-12), `${label}: outside on screen ${s.outside} = M2 ${Math.round(M.window_outside_minimax * n)}`);
  ok(close(s.excess, M.window_excess), `${label}: window excess on screen ${s.excess} = M2 ${M.window_excess}`);
  ok(close(s.W2, M.W2), `${label}: width W² on screen ${s.W2} = M2 ${M.W2}`);
  const names = Object.keys(s.peaks);
  ok(names.length === 4 && names.every(k => close(s.peaks[k], M[k])), `${label}: 4 tracked peak heights on screen = M2 (${names.map(k => s.peaks[k]).join(", ")})`);
  const bad = Object.entries(s.inspector).filter(([k, e]) => e === null || !close(e, m2.excess[k]));
  ok(!bad.length, `${label}: inspector window excess = M2 for ${Object.keys(s.inspector).length} sampled vertices` + (bad.length ? ` (first bad ${JSON.stringify(bad[0])})` : ""));
  return {s, M};
}

(async () => {
  const server = spawn("python3", [path.join(LAB, "tools", "serve_lab.py"), "--no-open", "--port", String(port)], {stdio: ["ignore", "pipe", "inherit"]});
  await new Promise(res => server.stdout.once("data", res));
  const browser = await chromium.launch();
  const errors = [];
  try {
    const page = await browser.newPage({viewport: {width: 1700, height: 1000}});
    page.on("pageerror", e => errors.push(String(e)));
    page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });

    // 1-4 on the lowest states
    for (const [source, red] of [["reference-4406", 0], ["cell-199", 2], ["cell-1364", 2]]) {
      await postJSON(base + "api/open", {source, seed: 3, temperature: 1});
      await page.goto(base);
      await page.evaluate(() => window.qlab.ready);
      ok(await page.evaluate(() => window.qlab.model.name) === source, `${source}: the engine opened ${source}`);
      const {s, M} = await compareWithM2(page, `${source}, lowest state`, red);
      ok(s.outside === 0 && s.excess < 0, `${source}, lowest state: every point strictly inside its window (excess ${s.excess})`);
      ok(M.index_values === 4, `${source}, lowest state: four index values`);
      if (shots) await page.screenshot({path: path.join(shots, `l2-${source}-lowest.png`)});
    }

    // 2-4 after disorder, then 5
    for (const [source, flips, T] of [["cell-199", 400, 3.0], ["reference-4406", 400, 2.0]]) {
      await postJSON(base + "api/open", {source, seed: 9, temperature: T});
      await page.goto(base);
      await page.evaluate(() => window.qlab.ready);
      await page.evaluate(([n, T]) => window.qlab.runUntilFlips(n, T), [flips, T]);
      // one hand flip asks the engine for fresh panels at the state on screen
      await page.evaluate(async () => { const v = [...window.qlab.model.vertices.values()].find(e => e.st === 0); await window.qlab.flipByHand(v.v); });
      const {s} = await compareWithM2(page, `${source}, ${flips} flips at T = ${T}`);
      ok(s.outside > 0 && s.excess > 0, `${source} after disorder: ${s.outside} points outside their windows`);
      if (shots) {
        await page.selectOption("#dots", "index");
        await page.screenshot({path: path.join(shots, `l2-${source}-hot.png`)});
        await page.selectOption("#dots", "status");
      }

      const runData = await getJSON(base + "api/run");
      ok(runData.format === "qlab-run/3" && runData.panels.length >= 3, `${source}: saved run has ${runData.panels.length} panel keyframes`);
      const offline = await browser.newPage({viewport: {width: 1700, height: 1000}});
      offline.on("pageerror", e => errors.push(String(e)));
      await offline.goto("file://" + path.join(LAB, "index.html"));
      await offline.evaluate(() => window.qlab.ready);
      const end = await offline.evaluate(d => { window.qlab.loadRun(d); const r = window.qlab.playToEnd(); const a = window.qlab.arrowAudit();
        return {...r, n: window.qlab.panel && window.qlab.panel.n, asof: window.qlab.panelText().asof, rev: a.reversed.length, red: a.red.length, same: JSON.stringify(a.reversed) === JSON.stringify(a.red)}; }, runData);
      ok(end.checksum === runData.final_checksum, `${source}: replay without Python reaches the recorded final state`);
      ok(end.n === runData.events.length - 1 && end.asof.includes("the state on screen"), `${source}: replay shows the last panel keyframe at the last move ("${end.asof}")`);
      ok(end.same && end.red === runData.final_energy, `${source}: replay arrows point opposite ways on exactly the ${end.red} red edges`);
      const mid = runData.panels[Math.floor(runData.panels.length / 2)];
      const midShown = await offline.evaluate(k => { window.qlab.scrubTo(k + 1); return {n: window.qlab.panel.n, text: window.qlab.panelText().perp}; }, mid.n);
      ok(midShown.n === mid.n && midShown.text.includes(mid.perp.W2.toFixed(6)), `${source}: scrubbing to move ${mid.n + 1} shows that keyframe (W² ${mid.perp.W2.toFixed(6)})`);
      // an L1 run (no arrows, no panels) still replays
      const old = JSON.parse(JSON.stringify(runData));
      old.format = "qlab-run/1"; delete old.panels; delete old.initial.arrows;
      for (const ev of old.events) delete ev.arrows;
      const oldEnd = await offline.evaluate(async d => { window.qlab.loadRun(d); const r = window.qlab.playToEnd();
        await new Promise(res => requestAnimationFrame(() => requestAnimationFrame(res)));
        return {...r, note: document.getElementById("arrow-note").textContent, asof: window.qlab.panelText().asof}; }, old);
      ok(oldEnd.checksum === old.final_checksum && oldEnd.note.includes("no arrows") && oldEnd.asof.includes("no panel"),
         `${source}: an L1 run still replays, saying it has no arrows and no panels`);
      await offline.close();
    }
    // 6. Pause: the moves the engine made ahead of the screen go on screen, and the panels are
    //    then the state on screen (Claude lab review A2/A3).
    {
      await postJSON(base + "api/open", {source: "cell-199", seed: 4, temperature: 3});
      await page.goto(base);
      await page.evaluate(() => window.qlab.ready);
      await page.fill("#temp", "3");
      await page.selectOption("#speed", "3000");   // the fastest microscope speed (one event per attempt)
      await page.click("#play"); await page.waitForTimeout(3000); await page.click("#play");
      // wait for the pause to finish: the panel of the move on screen can already be shown
      // while the batch the engine made ahead is still on its way
      await page.evaluate(() => window.qlab.settle());
      await page.waitForFunction(() => window.qlab.panel && window.qlab.panel.n === window.qlab.model.nEvents - 1, null, {timeout: 20000}).catch(() => {});
      const r = await page.evaluate(() => ({n: window.qlab.panel.n, screen: window.qlab.model.nEvents, asof: window.qlab.panelText().asof}));
      const eng = await getJSON(base + "api/panels");
      ok(r.screen > 1000 && r.n === r.screen - 1 && eng.n === r.n && r.asof.includes("the state on screen"),
         `after Pause the screen is at the engine's move (${r.screen} = ${eng.n + 1}) and the panels say "${r.asof}"`);
    }
    // 7. Narrow screens (1366x768): the tiling keeps the wide column, controls on the right (A1).
    {
      await page.setViewportSize({width: 1366, height: 768}); await page.waitForTimeout(500);
      const b = await page.evaluate(() => { const r = s => document.querySelector(s).getBoundingClientRect();
        const st = r(".stage-wrap"), sd = r(".side"); return {stageW: st.width, stageR: st.right, sideL: sd.left, sideTop: sd.top, stageTop: st.top}; });
      ok(b.stageW > 700 && b.sideL >= b.stageR && Math.abs(b.sideTop - b.stageTop) < 2, `at 1366x768 the tiling is ${Math.round(b.stageW)} px wide with the controls beside it`);
      await page.setViewportSize({width: 1700, height: 1000});
    }
    ok(errors.length === 0, `no page errors (${errors.length})`);
    if (errors.length) console.log(errors.slice(0, 5));
  } finally {
    await browser.close();
    server.kill();
  }
  console.log(failures ? `${failures} check(s) FAILED` : "All L2 acceptance checks passed.");
  process.exit(failures ? 1 : 0);
})();
