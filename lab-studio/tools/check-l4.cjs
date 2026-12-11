// Acceptance tests of lab stage L4, the annealing console (master plan, lab studio table:
// "The annealing console: schedule editor, damage brush, heating and cooling curves building
// up, two runs side by side. Acceptance test: a scripted run and the same run driven from the
// lab give identical results for the same seed"):
//   1. THE ACCEPTANCE TEST. A run is set up and driven by hand on the page (presets added to
//      the plan, a disc brushed on the tiling, play at three speeds, pauses, single sweeps, run
//      to the end). tools/l4_scripted.py makes the same run with M6's functions only (it does
//      not import the console). Every reading, the healing time, the energy at the end of every
//      stage and the final state (hash of all arrays and random streams) must be identical;
//      the final energy and healing time are also read from the screen;
//   2. steering: a painted brush and a plan change while the run goes on; the saved run is made
//      again by the engine (button "Check replay") and by the M6-only script of the console;
//   3. two runs side by side: the same settings give no differing tile after the shift is
//      removed, another seed gives some; both runs are drawn on the curves;
//   4. paint checks at 1440x900 and 1366x768: red edges, tile colours (type and phason field,
//      one scale for A and B), the zone rings, the outside count of the inset;
//   5. a saved run shows without Python (static server only), and a run holding a kind that
//      this reader does not know is refused;
//   6. touch: a tap with the brush makes a zone, two fingers zoom;
//   7. lab leftovers for L4: peak heights over ideal heights against |Q_perp|^2 drawn where the
//      engine puts them; a click on a peak maps its local phase, tile colours = engine phases;
//      the phason field (part 4).
// Needs Node with Playwright and Python 3 with numpy and a C compiler. From the repository:
//   node lab-studio/tools/check-l4.cjs [--port 8798] [--shots DIR] [--only 123456]
const {chromium} = require("playwright");
const {spawn, spawnSync} = require("child_process");
const {postJSON} = require("./http-json.cjs");
const path = require("path");
const fs = require("fs");
const os = require("os");

const LAB = path.resolve(__dirname, "..");
const ROOT = path.resolve(LAB, "..");
const arg = (name, dflt) => { const k = process.argv.indexOf(name); return k > 0 ? process.argv[k + 1] : dflt; };
const port = Number(arg("--port", 8798));
const shots = arg("--shots", null);
const only = arg("--only", "1234567");
const base = `http://127.0.0.1:${port}/`;
let failures = 0;
const ok = (cond, text) => { console.log((cond ? "PASS " : "FAIL ") + text); if (!cond) failures++; };
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const close = (got, want, tol) => want.every((v, k) => Math.abs(got[k] - v) <= tol);

async function openConsole(page) {
  await page.goto(base + "anneal.html");
  await page.waitForFunction(() => window.l4ready === true, null, {timeout: 30000});
  await page.waitForFunction(() => window.L4.S.runs.A && window.L4.S.runs.A.frame, null, {timeout: 30000});
}
async function setPlan(page, presets) {
  await page.click("#plan-clear");
  for (const [kind, fields] of presets) {
    await page.selectOption("#preset-kind", kind);
    for (const [k, v] of Object.entries(fields)) await page.fill(`#preset-fields input[data-k="${k}"]`, String(v));
    const n0 = await page.$$eval("#plan tbody tr", (t) => t.length);
    await page.click("#preset-add");
    await page.waitForFunction((n) => document.querySelectorAll("#plan tbody tr").length > n, n0);
  }
}
async function startRun(page, label, {cell = 199, seed = 1, start = "ideal", hot = 20, read = 1} = {}) {
  await page.click(`#tab-${label}`);
  await page.selectOption("#cell", String(cell)); await page.fill("#seed", String(seed));
  await page.selectOption("#start", start); if (start === "hot") await page.fill("#hot-sweeps", String(hot));
  await page.fill("#read-every", String(read));
  const before = await page.evaluate(() => window.L4.S.started || 0);
  await page.click("#new-run");
  await page.waitForFunction((n) => (window.L4.S.started || 0) > n, before);
  await page.evaluate(() => window.L4.render());
}
// Vertex slots of a run nearest the middle of its map (clear of the perpendicular-space inset)
const centralSlots = (page, label, k) => page.evaluate(([l, k]) => {
  window.scrollTo(0, 0);
  const L = window.L4, run = L.S.runs[l], c = document.getElementById("map-" + l).getBoundingClientRect();
  return run.frame.vertices.map((v, s) => { const [x, y] = L.screenOf(l, v[0], v[1]); return [Math.hypot(x - c.left - c.width * 0.42, y - c.top - c.height * 0.45), s]; })
    .sort((a, b) => a[0] - b[0]).slice(0, k).map((p) => p[1]);
}, [label, k]);
const runState = (page, label) => page.evaluate((l) => { const r = window.L4.S.runs[l]; return {status: r.status, n: r.info.n_vertices, frame: r.frame}; }, label);
async function playFor(page, speed, ms) {
  await page.selectOption("#speed", speed);
  await page.click("#play"); await page.waitForTimeout(ms); await page.click("#play");
  await page.waitForFunction(() => !window.L4.S.busy);
}
async function runToEnd(page) {
  await page.click("#to-end");
  await page.waitForFunction(() => ["A", "B"].every((l) => !window.L4.S.runs[l] || window.L4.S.runs[l].replay || window.L4.S.runs[l].status.finished), null, {timeout: 120000});
}
function py(code) {
  const out = spawnSync("python3", ["-c", code], {cwd: ROOT, encoding: "utf8", maxBuffer: 1 << 28});
  if (out.status) throw new Error(out.stderr);
  return JSON.parse(out.stdout);
}

(async () => {
  spawnSync("pkill", ["-f", `serve_lab.py --no-open --port ${port}`]);
  const server = spawn("python3", [path.join(LAB, "tools", "serve_lab.py"), "--no-open", "--port", String(port)], {stdio: ["ignore", "pipe", "inherit"]});
  await new Promise((res) => server.stdout.once("data", res));
  const browser = await chromium.launch();
  const errors = [];
  // A page served without the engine (part 5) asks /api/sources once to find out; the 404 the
// browser logs for it is expected there and only there.
const watch = (page, noEngine = false) => { page.on("pageerror", (e) => errors.push(String(e))); page.on("console", (m) => { if (m.type() === "error" && !(noEngine && /404/.test(m.text()))) errors.push(m.text()); }); };
  let staticServer = null;
  try {
    const ctx = await browser.newContext({viewport: {width: 1440, height: 900}, acceptDownloads: true});
    const page = await ctx.newPage(); watch(page);
    await openConsole(page);

    if (only.includes("1")) {
      console.log("— 1. Scripted run = the same run driven from the lab (same seed)");
      await setPlan(page, [["linear_beta", {beta_start: 1, beta_end: 4, steps: 7, sweeps: 700}], ["quench", {sweeps: 100}]]);
      const rows = await page.$$eval("#plan tbody tr", (trs) => trs.length);
      ok(rows === 8, `plan built from two M6 presets on the page: ${rows} stages`);
      await startRun(page, "A", {cell: 199, seed: 11});
      // brush a disc: share 0.3, infinite T, rest at T = 0.25 (beta 4), 20 sweeps
      await page.selectOption("#brush-mode", "disc"); await page.fill("#brush-fraction", "0.3");
      await page.fill("#brush-T", "1000"); await page.fill("#brush-sweeps", "20"); await page.fill("#brush-rest", "0.25");
      await page.click("#brush-on");
      const st0 = await runState(page, "A");
      const [slot] = await centralSlots(page, "A", 1);
      const v = st0.frame.vertices[slot];
      const [sx, sy] = await page.evaluate(([x, y]) => window.L4.screenOf("A", x, y), v);
      await page.mouse.click(sx, sy);
      await page.waitForFunction(() => window.L4.S.zone.A && window.L4.S.zone.A.slots.length > 0);
      const zone = await page.evaluate(() => window.L4.S.zone.A);
      const note = await page.textContent("#brush-note");
      const centre = Number((note.match(/vertex slot (\d+)/) || [])[1]);
      ok(centre === slot && zone.slots.length === 60, `a click on vertex slot ${slot} makes M6's disc round it: "${note.trim()}"`);
      await page.click("#brush-apply");
      await page.waitForFunction(() => window.L4.S.zone.A.applied);
      await page.click("#brush-on");
      // drive it as a person would
      await playFor(page, "10", 1500);
      for (let k = 0; k < 3; k++) { await page.click("#step"); await page.waitForTimeout(150); }
      await playFor(page, "100", 1200);
      await playFor(page, "max", 1000);
      await runToEnd(page);
      const rec = await postJSON(base + "api/anneal/record", {label: "A"});
      const sc = spawnSync("python3", [path.join(LAB, "tools", "l4_scripted.py"), "--cell", "199", "--seed", "11", "--centre-slot", String(centre)], {cwd: ROOT, encoding: "utf8", maxBuffer: 1 << 28});
      ok(sc.status === 0, "the M6-only script ran" + (sc.status ? ": " + sc.stderr : ""));
      const script = JSON.parse(sc.stdout);
      const lab = rec.readings.map((r) => [r[0], r[2], r[3], r[4], r[5], r[6]]);
      ok(lab.length === script.readings.length && same(lab, script.readings), `every reading identical: ${lab.length} lab readings, ${script.readings.length} scripted (attempt, energy, W², outside, mean index, accepted moves)`);
      ok(script.zone_size === zone.slots.length, `the same zone: ${script.zone_size} vertices`);
      const pass = rec.passages[rec.passages.length - 1];
      ok(same({from: pass.from, at: pass.at, moves: pass.moves}, script.passage), `the same healing time: from attempt ${pass.from} to ${pass.at}, ${pass.moves} accepted moves (script ${JSON.stringify(script.passage)})`);
      ok(same(rec.stage_log.map((s) => s.energy), script.stage_energies), `the same energy at the end of each of the ${rec.stage_log.length} stages`);
      ok(rec.final.hash === script.final.hash && rec.final.attempt === script.final.attempt, `the same final state: hash ${rec.final.hash} = ${script.final.hash}, attempt ${rec.final.attempt}`);
      const steering = rec.events.map((e) => `${e.kind}@${e.attempt}`).join(", ");
      ok(rec.events.length === 2, `the record holds the plan and the brush, both at attempt 0 (${steering}); playing, pausing and stepping changed nothing`);
      const shown = await page.textContent("#stat-A");
      const healed = ((pass.at - pass.from) / 199).toFixed(1);
      ok(shown.includes(`E = ${script.final.energy} `) && shown.includes(`E = 2 reached ${healed} sweeps after the damage (E was 2 before the damage: a repair)`), `the screen shows the scripted final energy ${script.final.energy} and healing time ${healed} sweeps after damage that began at E = 2: "${shown}"`);
      if (shots) await page.screenshot({path: path.join(shots, "l4-01-acceptance-run.png")});
    }

    if (only.includes("2")) {
      console.log("— 2. Steering while the run goes on, then replay");
      await setPlan(page, [["linear_temperature", {t_start: 2, t_end: 0.3, steps: 6, sweeps: 600}]]);
      await startRun(page, "A", {cell: 199, seed: 5, start: "hot", hot: 10});
      await playFor(page, "max", 800);
      await page.selectOption("#brush-mode", "paint"); await page.fill("#brush-radius", "2");
      await page.fill("#brush-T", "2"); await page.fill("#brush-sweeps", "15"); await page.fill("#brush-rest", "");
      await page.click("#brush-on");
      const fr = (await runState(page, "A")).frame;
      const cs = await centralSlots(page, "A", 20);
      const pts = [fr.vertices[cs[0]], fr.vertices[cs[7]], fr.vertices[cs[19]]];
      const scr = [];
      for (const p of pts) scr.push(await page.evaluate(([x, y]) => window.L4.screenOf("A", x, y), p));
      await page.mouse.move(scr[0][0], scr[0][1]); await page.mouse.down();
      for (const [x, y] of scr) await page.mouse.move(x, y, {steps: 6});
      await page.mouse.up();
      await page.waitForFunction(() => window.L4.S.zone.A && window.L4.S.zone.A.how.mode === "paint");
      await page.click("#brush-apply");
      await page.waitForFunction(() => window.L4.S.zone.A.applied);
      await page.click("#brush-on");
      await playFor(page, "100", 1000);
      // change the plan: the table edited, then "Use this plan now"
      await page.click("#tab-A");
      const before = await page.$$eval("#plan tbody tr", (t) => t.length);
      await page.click("#row-add");
      await page.fill(`#plan tbody tr:nth-child(${before + 1}) input[data-f="T"]`, "0");
      await page.dispatchEvent(`#plan tbody tr:nth-child(${before + 1}) input[data-f="T"]`, "change");
      await page.fill(`#plan tbody tr:nth-child(${before + 1}) input[data-f="sweeps"]`, "50");
      await page.dispatchEvent(`#plan tbody tr:nth-child(${before + 1}) input[data-f="sweeps"]`, "change");
      await page.click("#plan-apply");
      await runToEnd(page);
      const rec = await postJSON(base + "api/anneal/record", {label: "A"});
      const kinds = rec.events.map((e) => `${e.kind}@${e.attempt / 199}`);
      ok(rec.events.length === 3 && rec.events[1].kind === "brush" && rec.events[2].kind === "plan", `three changes recorded with their sweep: ${kinds.join(", ")}`);
      await page.click("#check-replay");
      await page.waitForFunction(() => /Replay of A/.test(document.getElementById("run-note").textContent));
      const msg = await page.textContent("#run-note");
      ok(/agree exactly/.test(msg), `engine replay from the record: "${msg.slice(0, 150)}…"`);
      const tmp = path.join(os.tmpdir(), "l4-steered.json");
      fs.writeFileSync(tmp, JSON.stringify(rec));
      const sc = py(`import json, sys; sys.path.insert(0, ".")
from src.lab.console import scripted
rec = json.load(open(${JSON.stringify(tmp)}))
out = scripted(rec)
print(json.dumps({"readings": out["readings"] == rec["readings"], "passages": out["passages"] == rec["passages"], "hash": out["hash"] == rec["final"]["hash"]}))`);
      ok(sc.readings && sc.passages && sc.hash, `M6-only script of the steered run: readings ${sc.readings}, passages ${sc.passages}, final state ${sc.hash}`);
      if (shots) await page.screenshot({path: path.join(shots, "l4-02-steered-run.png")});
    }

    if (only.includes("3")) {
      console.log("— 3. Two runs side by side");
      await setPlan(page, [["linear_beta", {beta_start: 0, beta_end: 4, steps: 5, sweeps: 300}], ["quench", {sweeps: 50}]]);
      await startRun(page, "A", {cell: 76, seed: 3});
      await page.click("#copy-run");
      await startRun(page, "B", {cell: 76, seed: 3});
      await runToEnd(page);
      await page.selectOption("#layer", "diff");
      await page.waitForFunction(() => window.L4.S.diff);
      let d = await page.evaluate(() => window.L4.S.diff);
      ok(d.different === 0 && d.only_b.length === 0, `same settings and seed: ${d.different} of ${d.n_tiles} tiles differ after the shift is removed`);
      await startRun(page, "B", {cell: 76, seed: 4});
      await runToEnd(page);
      await page.selectOption("#layer", "type"); await page.selectOption("#layer", "diff");
      await page.waitForFunction(() => window.L4.S.diff);
      d = await page.evaluate(() => window.L4.S.diff);
      const eng = await postJSON(base + "api/anneal/compare", {});
      ok(d.different > 0 && same(d, eng), `another seed: ${d.different} tiles of A and ${d.only_b.length} of B differ (shift ${d.shift.join(",")}), as the engine says`);
      const legend = await page.textContent("#legend4");
      ok(legend.includes(`${d.different} of ${d.n_tiles} in A`), "the legend shows the engine's count");
      const colours = await page.evaluate(() => {
        const c = document.getElementById("ts"), x = c.getContext("2d").getImageData(0, 0, c.width, c.height).data;
        let a = 0, b = 0;
        for (let k = 0; k < x.length; k += 4) {
          if (Math.abs(x[k] - 108) < 12 && Math.abs(x[k + 1] - 196) < 12 && Math.abs(x[k + 2] - 255) < 12) a++;
          if (Math.abs(x[k] - 255) < 12 && Math.abs(x[k + 1] - 173) < 12 && Math.abs(x[k + 2] - 92) < 12) b++;
        }
        return {a, b};
      });
      ok(colours.a > 50 && colours.b > 50, `both runs drawn on the curve against sweeps (${colours.a} blue and ${colours.b} orange pixels)`);
      const marks = await page.evaluate(() => ["A", "B"].map((l) => window.L4.S.runs[l].status.stage_log.filter((s) => s.late_mean_energy !== null).length));
      ok(marks[0] >= 5 && marks[1] >= 5, `stage means from the engine for the energy-temperature plot: ${marks.join(" and ")}`);
      await page.selectOption("#layer", "type");
      if (shots) await page.screenshot({path: path.join(shots, "l4-03-two-runs.png")});
    }

    if (only.includes("4")) {
      console.log("— 4. Paint checks at two screen sizes");
      for (const [w, h] of [[1440, 900], [1366, 768]]) {
        await page.setViewportSize({width: w, height: h});
        await page.waitForTimeout(300);
        await page.evaluate(() => { const S = window.L4.S; for (const l of ["A", "B"]) if (S.runs[l]) S.runs[l].cam = null; S.zone.A = S.zone.B = null; return window.L4.render(); });
        await page.selectOption("#layer", "type");
        await page.waitForTimeout(200);
        const res = await page.evaluate(() => {
          const L = window.L4, run = L.S.runs.A, f = run.frame, e = run.info.basis;
          const red = f.mismatches.map(([x, y, k]) => L.mapPixel("A", x + e[k][0] / 2, y + e[k][1] / 2));
          const far = (x, y) => f.mismatches.every(([mx, my]) => Math.hypot(mx - x, my - y) > 1.6);
          const tiles = [];
          for (const [x, y, i, j] of f.tiles) {
            const cx = x + (e[i][0] + e[j][0]) / 2, cy = y + (e[i][1] + e[j][1]) / 2;
            if (!far(cx, cy)) continue;
            const thick = ((j - i + 5) % 5 === 1) || ((j - i + 5) % 5 === 4);
            tiles.push({want: thick ? [66, 122, 130] : [147, 178, 151], got: L.mapPixel("A", cx, cy)});
            if (tiles.length >= 12) break;
          }
          return {red, tiles};
        });
        const redOk = res.red.filter((p) => p[0] > 200 && p[1] < 120 && p[2] < 120).length;
        ok(res.red.length > 0 && redOk === res.red.length, `${w}x${h}: every red edge of A drawn red at its midpoint (${redOk} of ${res.red.length})`);
        const tileOk = res.tiles.filter((t) => close(t.got, t.want, 3)).length;
        ok(tileOk === res.tiles.length && tileOk >= 8, `${w}x${h}: tile centres in their type colour (${tileOk} of ${res.tiles.length})${tileOk < res.tiles.length ? " e.g. " + JSON.stringify(res.tiles[0]) : ""}`);
        await page.selectOption("#layer", "phason");
        await page.waitForTimeout(200);
        const ph = await page.evaluate(() => {
          const L = window.L4, f = L.S.runs.A.frame, e = L.S.runs.A.info.basis, m = L.phasonMax(), out = [];
          const far = (x, y) => f.mismatches.every(([mx, my]) => Math.hypot(mx - x, my - y) > 1.6);
          f.tiles.forEach(([x, y, i, j], k) => {
            const cx = x + (e[i][0] + e[j][0]) / 2, cy = y + (e[i][1] + e[j][1]) / 2;
            if (out.length < 12 && far(cx, cy)) out.push({v: f.phason[k] / m, got: L.mapPixel("A", cx, cy)});
          });
          const maxes = ["A", "B"].map((l) => Math.max(...L.S.runs[l].frame.phason));
          return {out, m, maxes};
        });
        // viridis anchors, written here again: the check does not use the page's function
        const anchors = [[68, 1, 84], [59, 82, 139], [33, 145, 140], [94, 201, 98], [253, 231, 37]];
        const vir = (t) => { t = Math.max(0, Math.min(1, t)) * 4; const k = Math.min(3, Math.floor(t)), f = t - k; return anchors[k].map((v, i) => Math.round(v + (anchors[k + 1][i] - v) * f)); };
        const phOk = ph.out.filter((p) => close(p.got, vir(p.v), 3)).length;
        ok(phOk === ph.out.length && phOk >= 8 && ph.m === Math.max(...ph.maxes), `${w}x${h}: phason field colours on one scale for A and B (max ${ph.m.toFixed(3)} = max of both runs), ${phOk} of ${ph.out.length} tiles${phOk < ph.out.length ? " e.g. " + JSON.stringify(ph.out[0]) + " want " + JSON.stringify(vir(ph.out[0].v)) : ""}`);
        await page.selectOption("#layer", "type");
        const inset = await page.textContent("#stat-A");
        const fr = await postJSON(base + "api/anneal/frame", {label: "A"});
        ok(inset.includes(`outside ${fr.frame.outside}`), `${w}x${h}: the outside count shown is the engine's (${fr.frame.outside})`);
        if (shots) await page.screenshot({path: path.join(shots, `l4-04-paint-${w}x${h}.png`)});
      }
      await page.setViewportSize({width: 1440, height: 900});
      // zone rings drawn where the engine put the zone
      await page.click("#brush-on");
      await page.selectOption("#brush-mode", "disc"); await page.fill("#brush-fraction", "0.2");
      const v0 = (await runState(page, "A")).frame.vertices[(await centralSlots(page, "A", 1))[0]];
      const [zx, zy] = await page.evaluate(([x, y]) => window.L4.screenOf("A", x, y), v0);
      await page.mouse.click(zx, zy);
      await page.waitForFunction(() => window.L4.S.zone.A);
      await page.click("#brush-on");
      const rings = await page.evaluate(() => {
        const L = window.L4, run = L.S.runs.A, z = L.S.zone.A, r = Math.max(3, run.cam.z * 0.18) / run.cam.z;
        // any ring-coloured pixel within 2 px of the point where the ring crosses the right
        return z.slots.slice(0, 10).map((s) => {
          const [x, y] = run.frame.vertices[s], [px, py] = window.AtlasGeometry.project(run.cam, x + r, y);
          let hit = false;
          for (let dx = -2; dx <= 2; dx++) for (let dy = -2; dy <= 2; dy++) { const q = L.pixel("map-A", px + dx, py + dy); if (q[0] > 220 && q[1] > 190 && q[2] < 170) hit = true; }
          return hit;
        });
      });
      const ringOk = rings.filter(Boolean).length;
      ok(ringOk === rings.length, `zone rings drawn round the engine's zone vertices (${ringOk} of ${rings.length} read yellow)`);
      await page.click("#brush-clear");
    }

    if (only.includes("5")) {
      console.log("— 5. Saved runs without Python");
      const rec = await postJSON(base + "api/anneal/record", {label: "A"});
      const dir = fs.mkdtempSync(path.join(os.tmpdir(), "l4-saved-"));
      const good = path.join(dir, "run.json"), bad = path.join(dir, "bad.json");
      fs.writeFileSync(good, JSON.stringify(rec));
      fs.writeFileSync(bad, JSON.stringify({...rec, events: rec.events.concat([{kind: "pore", attempt: 0}])}));
      staticServer = spawn("python3", ["-m", "http.server", String(port + 1), "--bind", "127.0.0.1"], {cwd: LAB, stdio: "ignore"});
      await new Promise((r) => setTimeout(r, 800));
      const p2 = await ctx.newPage(); watch(p2, true);
      await p2.goto(`http://127.0.0.1:${port + 1}/anneal.html`);
      await p2.waitForFunction(() => window.l4ready === true);
      const badge = await p2.textContent("#mode-badge");
      await p2.setInputFiles("#load-run", good);
      await p2.waitForFunction(() => window.L4.S.runs.A && window.L4.S.runs.A.replay);
      const shown = await p2.textContent("#stat-A");
      ok(/No engine/.test(badge) && shown.includes(`E = ${rec.final.energy} `), `without Python the saved run is shown: "${shown.slice(0, 90)}…"`);
      const drawn = await p2.evaluate(() => { const c = document.getElementById("eT"), x = c.getContext("2d").getImageData(0, 0, c.width, c.height).data; let n = 0; for (let k = 0; k < x.length; k += 4) if (Math.abs(x[k] - 108) < 12 && Math.abs(x[k + 1] - 196) < 12 && Math.abs(x[k + 2] - 255) < 12) n++; return n; });
      ok(drawn > 30, `its energy-temperature curve is drawn from the saved readings (${drawn} pixels)`);
      const before = errors.length;
      await p2.setInputFiles("#load-run", bad);
      await p2.waitForFunction(() => /refused/.test(document.getElementById("run-note").textContent));
      ok(/pore/.test(await p2.textContent("#run-note")) && errors.length === before, `a run holding the kind "pore" is refused: "${(await p2.textContent("#run-note")).trim()}"`);
      await p2.close();
    }

    if (only.includes("6")) {
      console.log("— 6. Touch");
      const tctx = await browser.newContext({viewport: {width: 1366, height: 1024}, hasTouch: true, isMobile: false});
      const tp = await tctx.newPage(); watch(tp);
      await openConsole(tp);
      await tp.click("#brush-on");
      const v = await tp.evaluate((s) => window.L4.S.runs.A.frame.vertices[s], (await centralSlots(tp, "A", 1))[0]);
      const [x, y] = await tp.evaluate(([a, b]) => window.L4.screenOf("A", a, b), v);
      await tp.touchscreen.tap(x, y);
      await tp.waitForFunction(() => window.L4.S.zone.A && window.L4.S.zone.A.slots.length > 0, null, {timeout: 10000});
      ok(true, `a tap with the brush on makes a zone (${await tp.evaluate(() => window.L4.S.zone.A.slots.length)} vertices)`);
      await tp.click("#brush-on");
      // the click on the button may scroll the page: find the vertex on the screen again
      const [x2, y2] = await tp.evaluate(([a, b]) => { window.scrollTo(0, 0); return window.L4.screenOf("A", a, b); }, v);
      const z0 = await tp.evaluate(() => window.L4.S.runs.A.cam.z);
      const cdp = await tctx.newCDPSession(tp);
      const touch = (type, pts) => cdp.send("Input.dispatchTouchEvent", {type, touchPoints: pts.map(([px, py], id) => ({x: px, y: py, id}))});
      await touch("touchStart", [[x2 - 30, y2], [x2 + 30, y2]]);
      for (let k = 1; k <= 6; k++) await touch("touchMove", [[x2 - 30 - 10 * k, y2], [x2 + 30 + 10 * k, y2]]);
      await touch("touchEnd", []);
      await tp.waitForTimeout(200);
      const z1 = await tp.evaluate(() => window.L4.S.runs.A.cam.z);
      ok(z1 > z0 * 1.5, `two fingers spread zoom in (${z0.toFixed(1)} → ${z1.toFixed(1)} px per edge)`);
      await tctx.close();
    }
    if (only.includes("7")) {
      console.log("— 7. Peaks against |Q⊥|² and the phase of a chosen spot");
      await page.setViewportSize({width: 1440, height: 900});
      await startRun(page, "A", {cell: 521, seed: 2, start: "hot", hot: 30});
      await page.click("#peaks-now");
      await page.waitForFunction(() => window.L4.S.peaks.A && window.L4.S.peaks.A.attempt === window.L4.S.runs.A.status.attempt);
      const eng = await postJSON(base + "api/anneal/peaks", {label: "A"});
      const shown = await page.evaluate(() => window.L4.S.peaks.A);
      ok(same(eng.peaks, shown.peaks), `${shown.peaks.length} peaks: the page holds the engine's heights`);
      await page.locator("#peaks").scrollIntoViewIfNeeded();
      const drawn = await page.evaluate(() => {
        const L = window.L4, q = L.peakGeom();
        return L.S.peaks.A.peaks.map((p) => { const px = L.pixel("peaks", q.X(p.qperp2) - 4, q.Y(p.ratio)); return Math.abs(px[0] - 108) < 14 && Math.abs(px[1] - 196) < 14 && Math.abs(px[2] - 255) < 14; });
      });
      ok(drawn.every(Boolean), `every peak drawn at its |Q⊥|² and I/I₀ (${drawn.filter(Boolean).length} of ${drawn.length})`);
      const target = await page.evaluate(() => { const L = window.L4, q = L.peakGeom(), p = L.S.peaks.A.peaks[2], r = document.getElementById("peaks").getBoundingClientRect(); return {x: r.left + q.X(p.qperp2) - 4, y: r.top + q.Y(p.ratio), m: p.m}; });
      await page.mouse.click(target.x, target.y);
      await page.waitForFunction((m) => window.L4.S.phase.A && window.L4.S.phase.A.m.join() === m.join() && document.getElementById("layer").value === "phase", target.m);
      const ph = await postJSON(base + "api/anneal/phase", {label: "A", m: target.m, radius: 2.5});
      const held = await page.evaluate(() => window.L4.S.phase.A);
      ok(same(ph.tiles, held.tiles), `a click on peak (${target.m.join(",")}) maps its phase: the page holds the engine's ${ph.tiles.length} tile phases`);
      await page.evaluate(() => window.scrollTo(0, 0));
      const hues = await page.evaluate(() => {
        const L = window.L4, run = L.S.runs.A, f = run.frame, e = run.info.basis, out = [];
        const far = (x, y) => f.mismatches.every(([mx, my]) => Math.hypot(mx - x, my - y) > 1.6);
        f.tiles.forEach(([x, y, i, j], k) => {
          const cx = x + (e[i][0] + e[j][0]) / 2, cy = y + (e[i][1] + e[j][1]) / 2, [phi, amp] = L.S.phase.A.tiles[k];
          if (out.length < 12 && amp > 0.3 && far(cx, cy)) out.push({phi, got: L.mapPixel("A", cx, cy)});
        });
        return out;
      });
      const hueOf = ([r, g, b]) => { r /= 255; g /= 255; b /= 255; const mx = Math.max(r, g, b), mn = Math.min(r, g, b), d = mx - mn; if (!d) return null; let h = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4; h *= 60; return h < 0 ? h + 360 : h; };
      const hueOk = hues.filter(({phi, got}) => { const want = (phi + Math.PI) / (2 * Math.PI) * 360, h = hueOf(got); const d = Math.abs(h - want); return h !== null && Math.min(d, 360 - d) < 4; }).length;
      ok(hues.length >= 8 && hueOk === hues.length, `tile colours carry the engine's phase as hue (${hueOk} of ${hues.length} within 4°)`);
      if (shots) await page.screenshot({path: path.join(shots, "l4-07-spot-phase.png"), fullPage: true});
    }
    ok(errors.length === 0, `no page errors (${errors.length})`);
    if (errors.length) console.log(errors.slice(0, 5));
  } finally {
    await browser.close();
    server.kill();
    if (staticServer) staticServer.kill();
  }
  console.log(failures ? `${failures} check(s) FAILED` : "All L4 acceptance checks passed.");
  process.exit(failures ? 1 : 0);
})();
