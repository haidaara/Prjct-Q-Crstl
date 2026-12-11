// Acceptance tests of lab stage L1 (master plan, lab studio table):
//   1. picking: every tile is found at its centre and just inside each of its edges, a point on a
//      shared edge goes to the lower serial, a point outside an open patch finds nothing, every
//      vertex is found at its own position (also in the repeats of a periodic cell);
//   2. after 10,000 flips the state on screen equals the engine's state (faces, vertex statuses,
//      red edges, energy, checksum);
//   3. a saved run replays without Python to the same final state;
//   4. Undo takes back flips one at a time, Redo makes them again.
// Needs Node with Playwright and Python 3 for the engine. Run from the repository folder:
//   node lab-studio/tools/check-lab.cjs [--port 8799]
const {chromium} = require("playwright");
const {spawn} = require("child_process");
const path = require("path");
const fs = require("fs");
const {getJSON, postJSON} = require("./http-json.cjs");

const LAB = path.resolve(__dirname, "..");
const port = Number(process.argv[process.argv.indexOf("--port") + 1]) || 8799;
const base = `http://127.0.0.1:${port}/`;
let failures = 0;
const ok = (cond, text) => { console.log((cond ? "PASS " : "FAIL ") + text); if (!cond) failures++; };

function faceTextOf(snap) {
  return snap.tiles.map((r, s) => snap.present[s] ? r.join(",") + ";" : "-;").join("");
}

async function pickingTests(page, source) {
  const r = await page.evaluate(() => {
    const q = window.qlab, m = q.model, out = {tiles: m.tiles.length, centre: 0, repeat: 0, inside: 0, insideTotal: 0,
      shared: 0, sharedTotal: 0, outside: null, vertex: 0, vertexTotal: 0, firstBad: null};
    const copies = m.copies.filter(c => !c[2]);
    for (const t of m.tiles) {
      if (!t.present) continue;
      if (q.pickTile(t.c[0], t.c[1]) === t.s) out.centre++; else out.firstBad ??= ["centre", t.s];
      if (copies.length) {
        const [ox, oy] = copies[t.s % copies.length];
        if (q.pickTile(t.c[0] + ox, t.c[1] + oy) === t.s) out.repeat++; else out.firstBad ??= ["repeat", t.s];
      }
      for (let k = 0; k < 4; k++) {
        const a = t.poly[k], b = t.poly[(k + 1) % 4], mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
        const d = Math.hypot(t.c[0] - mid[0], t.c[1] - mid[1]), e = 1e-4;
        const pin = [mid[0] + (t.c[0] - mid[0]) * e / d, mid[1] + (t.c[1] - mid[1]) * e / d];
        out.insideTotal++;
        if (q.pickTile(pin[0], pin[1]) === t.s) out.inside++; else out.firstBad ??= ["inside", t.s, k];
        // exactly on the edge: the lowest serial among the tiles that contain the midpoint
        const got = q.pickTile(mid[0], mid[1]);
        out.sharedTotal++;
        if (got !== null && got <= t.s) out.shared++; else out.firstBad ??= ["edge", t.s, k, got];
      }
    }
    if (!m.pp) { const b = m.bounds(); out.outside = q.pickTile(b[2] + 5, b[3] + 5); }
    for (const v of m.vertices.values()) {
      out.vertexTotal++;
      const got = q.pickVertex(v.p[0], v.p[1], 1e-6);
      if (got && got.join(",") === v.v.join(",")) out.vertex++; else out.firstBad ??= ["vertex", v.v];
    }
    return out;
  });
  ok(r.centre === r.tiles, `${source}: ${r.centre} of ${r.tiles} tiles found at their centres`);
  if (r.repeat) ok(r.repeat === r.tiles, `${source}: ${r.repeat} of ${r.tiles} tiles found at the centre of a repeat`);
  ok(r.inside === r.insideTotal, `${source}: ${r.inside} of ${r.insideTotal} points just inside an edge pick their own tile`);
  ok(r.shared === r.sharedTotal, `${source}: ${r.shared} of ${r.sharedTotal} edge midpoints pick the lowest serial of the tiles that hold them`);
  if (r.outside !== null || source.startsWith("reference")) ok(r.outside === null, `${source}: a point outside the patch picks nothing`);
  ok(r.vertex === r.vertexTotal, `${source}: ${r.vertex} of ${r.vertexTotal} vertices found at their own position`);
  if (r.firstBad) console.log("   first failure:", JSON.stringify(r.firstBad));
}

async function screenEqualsEngine(page, source, label) {
  const screen = await page.evaluate(() => {
    const m = window.qlab.model;
    return {faces: m.faceText(), checksum: m.checksum(), energy: m.energy, red: [...m.mis.keys()].sort(),
      verts: [...m.vertices.values()].map(v => v.v.join(",") + ":" + v.st + ":" + v.n).sort(), flips: m.flips};
  });
  const snap = await getJSON(base + "api/state");
  const red = snap.mismatches.map(e => e[0].join(",") + "|" + e[1]).sort();
  const verts = snap.vertices.map(([v, st, n]) => v.join(",") + ":" + st + ":" + n).sort();
  ok(screen.faces === faceTextOf(snap), `${source}: ${label}: faces on screen = engine (${snap.tiles.length} tiles)`);
  ok(screen.checksum === snap.checksum, `${source}: ${label}: checksum on screen ${screen.checksum.toString(16)} = engine ${snap.checksum.toString(16)}`);
  ok(JSON.stringify(screen.verts) === JSON.stringify(verts), `${source}: ${label}: ${verts.length} vertex statuses on screen = engine`);
  ok(JSON.stringify(screen.red) === JSON.stringify(red) && screen.energy === snap.energy,
     `${source}: ${label}: ${red.length} red edges and energy ${screen.energy} on screen = engine`);
  return snap;
}

// Paint check: what is drawn, not only what the page holds (Claude lab review, A9).
async function paintTests(page, source, label) {
  const r = await page.evaluate(() => window.qlab.paintAudit());
  ok(r.red === r.redOk && r.tiles === r.tilesOk && r.tiles > 0 && r.dots === r.dotsOk,
     `${source}: ${label}: painted pixels: ${r.redOk} of ${r.red} red-edge midpoints red, ${r.tilesOk} of ${r.tiles} tile centres in their tile's colour (${r.skipped} not judged: under a red line, a thin tile's own outline or the cell outline), ${r.dotsOk} of ${r.dots} flippable vertices yellow`);
  if (r.firstBad) console.log("   first failure:", JSON.stringify(r.firstBad));
}

// Undo takes back flips one at a time and Redo makes them again (independent review of L1, 10 Dec).
async function undoTests(page, source) {
  const r = await page.evaluate(async () => {
    const q = window.qlab, flippable = () => [...q.model.vertices.values()].filter(e => e.st === 0);
    const start = q.checksum();
    await q.flipByHand(flippable()[0].v);
    const one = q.checksum();
    await q.flipByHand(flippable()[3].v);
    const two = q.checksum();
    await q.undo(); const u1 = q.checksum();
    await q.undo(); const u2 = q.checksum(), emptyUndo = q.undoDepth;
    await q.redo(); const r1 = q.checksum();
    await q.redo(); const r2 = q.checksum();
    await q.undo(); await q.flipByHand(flippable()[5].v); const redoAfterNew = q.redoDepth;
    await q.undo(); await q.undo(); const back = q.checksum();
    // Monte Carlo flips are taken back too
    const mc = await q.runUntilFlips(3, 3.0); const depth = q.undoDepth;
    for (let k = 0; k < depth; k++) await q.undo();
    return {start, one, two, u1, u2, r1, r2, emptyUndo, redoAfterNew, back, mcFlips: mc.flips, depth, end: q.checksum(),
            sync: document.getElementById("sync").textContent};
  });
  ok(r.u1 === r.one && r.u2 === r.start && r.emptyUndo === 0, `${source}: two Undos after two flips restore the starting tiling, one flip at a time`);
  ok(r.r1 === r.one && r.r2 === r.two, `${source}: two Redos make the two flips again`);
  ok(r.redoAfterNew === 0 && r.back === r.start, `${source}: a new flip clears Redo; undoing back restores the start`);
  ok(r.depth === r.mcFlips && r.end === r.start, `${source}: ${r.mcFlips} Monte Carlo flips are taken back by Undo too (${r.sync})`);
  await screenEqualsEngine(page, source, "after undo and redo");
}

(async () => {
  const server = spawn("python3", [path.join(LAB, "tools", "serve_lab.py"), "--no-open", "--port", String(port)], {stdio: ["ignore", "pipe", "inherit"]});
  await new Promise(res => server.stdout.once("data", res));
  const browser = await chromium.launch();
  const errors = [];
  try {
    const page = await browser.newPage({viewport: {width: 1300, height: 850}});
    page.on("pageerror", e => errors.push(String(e)));
    page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
    for (const [source, flips, T] of [["cell-199", 10000, 2.0], ["cell-1364", 10000, 1.5], ["reference-4406", 10000, 1.0]]) {
      await postJSON(base + "api/open", {source, seed: 7, temperature: T});
      await page.goto(base);
      await page.evaluate(() => window.qlab.ready);
      await pickingTests(page, source);
      await undoTests(page, source);
      // 25 flips by hand, then Monte Carlo trials until 10,000 flips are made
      const hand = await page.evaluate(async () => {
        let n = 0;
        for (let k = 0; k < 25; k++) {
          const v = [...window.qlab.model.vertices.values()].filter(e => e.st === 0)[k * 7 % 50];
          if (v) { await window.qlab.flipByHand(v.v); n++; }
        }
        return n;
      });
      const res = await page.evaluate(([n, T]) => window.qlab.runUntilFlips(n, T), [flips, T]);
      ok(res.flips >= flips, `${source}: ${hand} flips by hand, then ${res.flips} Monte Carlo flips at T = ${T}`);
      ok(res.sync.startsWith("Screen = engine"), `${source}: live indicator says "${res.sync}"`);
      await screenEqualsEngine(page, source, `after ${hand + res.flips} flips`);
      await paintTests(page, source, `after ${hand + res.flips} flips`);
      for (let k = 0; k < 3; k++) await page.click("#zoom-in");
      await paintTests(page, source, "zoomed in 2.7x");
      await page.click("#fit");
      await pickingTests(page, source + " (after the flips)");
      // the saved run replays on a page with no engine (opened from disk)
      const runData = await getJSON(base + "api/run");
      const file = path.join(LAB, "runs", `check-${source}.json`);
      fs.writeFileSync(file, JSON.stringify(runData));
      const offline = await browser.newPage();
      offline.on("pageerror", e => errors.push(String(e)));
      await offline.goto("file://" + path.join(LAB, "index.html"));
      await offline.evaluate(() => window.qlab.ready);
      ok(await offline.evaluate(() => window.qlab.mode) === "none", `${source}: page opened from disk has no engine`);
      const end = await offline.evaluate(d => { window.qlab.loadRun(d); return window.qlab.playToEnd(); }, runData);
      ok(end.checksum === runData.final_checksum, `${source}: saved run of ${runData.events.length} events replays to the recorded final state (${end.checksum.toString(16)})`);
      ok(end.sync.startsWith("End of run: screen = recorded"), `${source}: replay indicator says "${end.sync}"`);
      const mid = Math.floor(runData.events.length / 2);
      const back = await offline.evaluate(k => { window.qlab.scrubTo(k); window.qlab.scrubTo(k - 1); window.qlab.scrubTo(k); return window.qlab.checksum(); }, mid);
      const fwd = await offline.evaluate(k => { window.qlab.scrubTo(0); for (let i = 0; i < k; i++) {} window.qlab.scrubTo(k); return window.qlab.checksum(); }, mid);
      ok(back === fwd, `${source}: stepping back and forth at move ${mid} gives the same screen state`);
      await offline.close();
      fs.unlinkSync(file);
    }
    // a laptop-sized window: the tiling keeps the wide column, picking and painting still hold
    for (const [w, h] of [[1366, 768], [1280, 720]]) {
      const small = await browser.newPage({viewport: {width: w, height: h}});
      small.on("pageerror", e => errors.push(String(e)));
      await fetch(base + "api/open", {method: "POST", body: JSON.stringify({source: "cell-199", seed: 3, temperature: 2.0})});
      await small.goto(base);
      await small.evaluate(() => window.qlab.ready);
      const box = await small.evaluate(() => { const m = document.getElementById("map").getBoundingClientRect(), s = document.querySelector(".side").getBoundingClientRect(); return {map: m.width, side: s.width, mapLeft: m.left, sideLeft: s.left}; });
      ok(box.map > box.side && box.mapLeft < box.sideLeft, `${w}x${h}: tiling ${Math.round(box.map)} px wide on the left, controls ${Math.round(box.side)} px on the right`);
      await small.evaluate(() => window.qlab.runUntilFlips(2000, 2.0));
      await pickingTests(small, `cell-199 at ${w}x${h}`);
      await paintTests(small, `cell-199 at ${w}x${h}`, "after 2,000 flips");
      await small.close();
    }
    ok(errors.length === 0, `no page errors (${errors.length})`);
    if (errors.length) console.log(errors.slice(0, 5));
  } finally {
    await browser.close();
    server.kill();
  }
  console.log(failures ? `${failures} check(s) FAILED` : "All L1 acceptance checks passed.");
  process.exit(failures ? 1 : 0);
})();
