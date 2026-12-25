// Acceptance tests of lab stage L5, the obstacle editor and the ribbon view (master plan, lab
// studio table: "The obstacle editor and a ribbon view. Highlight any ribbon and see that it
// cannot cross a pore. Acceptance test: the ribbon counts on screen equal those computed in M7"):
//   1. THE ACCEPTANCE TEST. Obstacles are placed by hand on the page (tap, sliders), the run is
//      driven by hand (play at three speeds, pause, single readings, run to the end) and every
//      count is read from the screen at several moments: the totals and the whole list of
//      ribbons. tools/l5_scripted.py makes the same runs with M7's scripts (Layout, one_run,
//      measure); it does not import the lab's engine. Everything must be equal: two pores, a
//      pinned region, pores and pins together, a round patch with damage at the wall;
//   2. a production run of M7 itself (its layout, seed and schedule, one call per stage);
//   3. the ribbon view: the tiles coloured on the screen are exactly the tiles of the ribbon; no
//      ribbon crosses a pore; every open end is where it was at the start;
//   4. the editor: ellipse, sliders, tile by tile, pore to pin, remove, and what it refuses;
//   5. a saved run: made again by the engine, shown without Python, refused when it holds a
//      kind this reader does not know;
//   6. touch: tap to place and to highlight, two fingers zoom, one finger drags, no tap after;
//   7. what is painted, at 1440x900 and 1366x768: mismatches red, pore dark, pins hatched,
//      nothing cut off or overlapping.
// Needs Node with Playwright and Python 3 with numpy and a C compiler. From the repository:
//   node lab-studio/tools/check-l5.cjs [--port 8796] [--shots DIR] [--only 1234567]
const {chromium} = require("playwright");
const {spawn, spawnSync} = require("child_process");
const {postJSON} = require("./http-json.cjs");
const path = require("path");
const fs = require("fs");
const os = require("os");

const LAB = path.resolve(__dirname, "..");
const ROOT = path.resolve(LAB, "..");
const arg = (name, dflt) => { const k = process.argv.indexOf(name); return k > 0 ? process.argv[k + 1] : dflt; };
const port = Number(arg("--port", 8796));
const shots = arg("--shots", null);
const only = arg("--only", "1234567");
const base = `http://127.0.0.1:${port}/`;
let failures = 0;
const ok = (cond, text) => { console.log((cond ? "PASS " : "FAIL ") + text); if (!cond) failures++; };
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const num = (t) => Number(String(t).replace(/,/g, "").replace("−", "-").match(/[-+]?\d+/)[0]);

async function openPage(page, url = base) {
  await page.goto(url + "obstacles.html");
  await page.waitForFunction(() => window.l5ready === true && window.L5.S.info && window.L5.S.plan.length, null, {timeout: 30000});
}
const layoutCount = (page) => page.evaluate(() => window.L5.S.layouts);
const newLayout = (page, n) => page.waitForFunction((k) => window.L5.S.layouts > k, n, {timeout: 30000});
// Do something that must give a new layout, and wait for it.
async function change(page, act) { const n = await layoutCount(page); await act(); await newLayout(page, n); }
const at = (page, fx, fy) => page.evaluate(([fx, fy]) => { const [a, b] = window.L5.S.info.cell; return window.L5.screenOf(fx * a[0] + fy * b[0], fx * a[1] + fy * b[1]); }, [fx, fy]);
async function slide(page, id, value) { await page.evaluate(([id, v]) => { const el = document.getElementById(id); el.value = v; el.dispatchEvent(new Event("input", {bubbles: true})); }, [id, value]); }
async function clearLayout(page, cell) {
  await change(page, () => page.evaluate((c) => { const el = document.getElementById("base"); el.value = c; el.dispatchEvent(new Event("change")); }, cell));
  await page.waitForFunction(() => window.L5.S.plan.length > 0);
}
async function setPlan(page, stages) {
  await page.click("#plan-clear");
  for (const [kind, T, sweeps] of stages) {
    await page.selectOption("#preset", kind);
    if (kind === "hold") await page.fill("#hold-T", String(T));
    if (kind === "hold" || kind === "quench") await page.fill("#hold-sweeps", String(sweeps));
    const n = await page.evaluate(() => window.L5.S.plan.length);
    await page.click("#preset-add");
    await page.waitForFunction((k) => window.L5.S.plan.length > k, n);
  }
}
async function startRun(page, {seed, start = "hot", hot = "", read = 10}) {
  await page.fill("#seed", seed); await page.selectOption("#start", start);
  await page.fill("#hot-sweeps", String(hot)); await page.fill("#read-every", String(read));
  const n = await page.evaluate(() => window.L5.S.runs);
  await page.click("#start-run");
  await page.waitForFunction((k) => window.L5.S.runs > k, n, {timeout: 60000});
}
async function playFor(page, speed, ms) {
  await page.selectOption("#speed", speed);
  await page.click("#play"); await page.waitForTimeout(ms);
  // A fast machine may reach the end of the plan first: Play is then off already, and disabled.
  await page.evaluate(() => { if (window.L5.S.playing) document.getElementById("play").click(); });
  await page.evaluate(() => window.L5.queued(() => window.L5.render()));
}
// Play until at least k more readings are in, whatever the speed of the machine.
async function playPast(page, speed, k) {
  await page.selectOption("#speed", speed);
  const n = await page.evaluate(() => window.L5.S.readings.length);
  await page.evaluate((q) => new Promise((done) => {
    const look = () => { if (window.L5.S.readings.length >= q) { if (window.L5.S.playing) document.getElementById("play").click(); done(); } else requestAnimationFrame(look); };
    document.getElementById("play").click(); look();
  }), n + k);
  await page.evaluate(() => window.L5.queued(() => window.L5.render()));
}
async function toEnd(page) {
  if (await page.evaluate(() => window.L5.S.status.finished)) return;
  await page.click("#to-end");
  await page.waitForFunction(() => window.L5.S.status.finished && !window.L5.S.playing, null, {timeout: 120000});
}
// Every count as it stands on the screen: text of the page, not the page's variables.
async function screenCounts(page) {
  const t = await page.evaluate(() => {
    const text = (id) => document.getElementById(id).textContent;
    const out = {};
    for (const k of ["mismatches", "pairs", "unpaired", "by_family", "open", "closed", "net_changed", "bound"]) out[k] = text("t-" + k);
    out.check = text("t-check"); out.energy = text("energy"); out.stat = text("stat");
    out.rows = [...document.querySelectorAll("#ribbons tbody tr")].map((tr) => [...tr.cells].map((c) => c.textContent));
    out.reading = window.L5.S.readings.length - 1;
    return out;
  });
  const rows = t.rows.map((r) => [Number(r[0].split(":")[0]), num(r[1]), Number(r[2] === "closed"), num(r[3]), num(r[4]), num(r[5]), num(r[6])]);
  return {reading: t.reading, energy: num(t.energy.split("=")[1]), moves: /flips/.test(t.stat) ? num(t.stat.match(/([\d,]+) flips/)[1]) : 0,
    mismatches: num(t.mismatches), pairs: num(t.pairs), unpaired: num(t.unpaired), net_changed: num(t.net_changed), bound: num(t.bound),
    open: num(t.open), closed: num(t.closed), by_family: t.by_family.split("·").map(num), fixed_ok: /✓/.test(t.check),
    with_pair: rows.filter((r) => r[3] && r[4]).length, closed_with_net: rows.filter((r) => r[2] && r[5]).length,
    open_with_net: rows.filter((r) => !r[2] && r[5]).length, list: rows};
}
const byAll = (a, b) => { for (let k = 0; k < a.length; k++) if (a[k] !== b[k]) return a[k] - b[k]; return 0; };
function m7(spec) {
  const out = spawnSync("python3", [path.join(LAB, "tools", "l5_scripted.py")], {cwd: ROOT, encoding: "utf8", maxBuffer: 1 << 28, input: JSON.stringify(spec)});
  if (out.status) throw new Error(out.stderr);
  return JSON.parse(out.stdout);
}
function compare(name, seen, script) {
  const keys = ["mismatches", "pairs", "unpaired", "net_changed", "bound", "with_pair", "closed_with_net", "open_with_net"];
  let equal = seen.every((s, k) => !k || s.reading > seen[k - 1].reading);      // the moments must differ
  if (!equal) console.log("  the same moment was read twice:", seen.map((s) => s.reading).join(", "));
  seen.forEach((s, k) => {
    const m = script.stops[k], got = {...Object.fromEntries(keys.map((q) => [q, s[q]])), energy: s.energy, moves: s.moves, open: s.open, closed: s.closed, by_family: s.by_family};
    const want = {...Object.fromEntries(keys.map((q) => [q, m.ribbons[q]])), energy: m.energy, moves: m.moves, open: m.open, closed: m.closed, by_family: m.by_family};
    const listed = same([...s.list].sort(byAll), [...m.list].sort(byAll)), good = Object.keys(want).every((q) => same(got[q], want[q])) && listed && s.fixed_ok && Object.values(m.checks).every(Boolean);
    if (!good) { equal = false; console.log("  screen", JSON.stringify(got), "\n  M7    ", JSON.stringify(want), "list equal:", listed); }
  });
  ok(equal, `${name}: at ${seen.length} moments all 13 counts and all ${seen[0].list.length} ribbons (tiles, sides, net, D) on the screen equal M7's ` +
    `(energies ${seen.map((s) => s.energy).join(", ")}; net sides changed ${seen.map((s) => s.net_changed).join(", ")})`);
}

(async () => {
  const server = spawn("python3", [path.join(LAB, "tools", "serve_lab.py"), "--no-open", "--port", String(port)], {stdio: ["ignore", "pipe", "inherit"]});
  const early = await new Promise((res) => { server.stdout.once("data", () => res(null)); server.once("exit", (c) => res(c)); });
  if (early !== null) { console.log(`The lab server did not start (exit ${early}); is port ${port} in use?`); process.exit(1); }
  const browser = await chromium.launch();
  const errors = [];
  // A page served without the engine (part 5) asks for M7's layouts once to find out; the
  // browser logs the server's refusal, which is expected there and only there.
  const watch = (page, noEngine = false) => { page.on("pageerror", (e) => errors.push(String(e))); page.on("console", (m) => { if (m.type() === "error" && !(noEngine && /50[01]|404/.test(m.text()))) errors.push(m.text()); }); };
  let staticServer = null;
  try {
    const ctx = await browser.newContext({viewport: {width: 1440, height: 900}, acceptDownloads: true});
    const page = await ctx.newPage(); watch(page);
    await openPage(page);
    const shot = (name, p = page) => (shots ? p.screenshot({path: path.join(shots, name + ".png")}) : null);

    if (only.includes("1")) {
      console.log("— 1. Counts on the screen = counts computed in M7");
      // two pores placed by hand
      await clearLayout(page, "cell-521");
      await page.click('[data-tool="pore"]'); await page.selectOption("#shape", "disc"); await slide(page, "radius", 3.2);
      await change(page, async () => page.mouse.click(...await at(page, 0.3, 0.3)));
      await page.click('[data-tool="pore"]'); await page.selectOption("#shape", "ellipse"); await slide(page, "ell-a", 4.5); await slide(page, "ell-b", 1.8); await slide(page, "ell-angle", 54);
      await change(page, async () => page.mouse.click(...await at(page, 0.7, 0.72)));
      let shapes = await page.evaluate(() => window.L5.S.obstacles.map((o) => [o.kind, o.shape]));
      ok(shapes.length === 2 && shapes[0][1][3] === 3.2 && shapes[1][1][3] === 4.5 && Math.abs(shapes[0][1][1] - 0.3) < 0.03, `two pores placed by hand: ${JSON.stringify(shapes)}`);
      const plan = [["hold", 0.5, 60], ["hold", 0.3, 90], ["quench", 0, 120]];
      const stages = [[2, 60], [1 / 0.3, 90], ["inf", 120]];
      await setPlan(page, plan);
      await startRun(page, {seed: "check-l5/pores", read: 3});
      let seen = [await screenCounts(page)];
      await playFor(page, "2", 1200); seen.push(await screenCounts(page));
      for (let k = 0; k < 3; k++) { const n = await page.evaluate(() => window.L5.S.readings.length); await page.click("#step"); await page.waitForFunction((q) => window.L5.S.readings.length > q, n); }
      seen.push(await screenCounts(page));
      await playFor(page, "10", 1500); seen.push(await screenCounts(page));
      await toEnd(page); seen.push(await screenCounts(page));
      ok(seen.every((s, k) => !k || s.reading > seen[k - 1].reading) && seen[4].reading === 90, `driven by hand: counts read after readings ${seen.map((s) => s.reading).join(", ")} of 90`);
      await shot("1-pores");
      const spec = {tiles: 521, patch: null, obstacles: shapes, seed: "check-l5/pores", start: "hot", read_every: 3, stages};
      let script = m7({...spec, stops: seen.map((s) => s.reading)});
      compare("two pores, 521 tiles", seen, script);
      const curve = await page.evaluate(() => window.L5.S.readings.slice(1).map((r) => r[2]));
      ok(same(curve, script.stops[4].energies), `all ${curve.length} energies of the curve equal M7's`);

      // a pinned region
      await page.click("#edit-again"); await page.waitForFunction(() => window.L5.S.mode === "edit");
      await clearLayout(page, "cell-521");
      await page.click('[data-tool="pin"]'); await page.selectOption("#shape", "disc"); await slide(page, "radius", 4.1);
      await change(page, async () => page.mouse.click(...await at(page, 0.55, 0.45)));
      shapes = await page.evaluate(() => window.L5.S.obstacles.map((o) => [o.kind, o.shape]));
      await setPlan(page, plan);
      await startRun(page, {seed: "check-l5/pin", read: 5});
      seen = [await screenCounts(page)];
      await playFor(page, "10", 1200); seen.push(await screenCounts(page));
      await playPast(page, "max", 4); seen.push(await screenCounts(page));
      await toEnd(page); seen.push(await screenCounts(page));
      script = m7({...spec, obstacles: shapes, seed: "check-l5/pin", read_every: 5, stops: seen.map((s) => s.reading)});
      compare("pinned region, 521 tiles", seen, script);
      ok(seen.every((s) => s.open === 0 && s.net_changed === 0 && s.closed_with_net === 2 && s.bound === 2), "with pins alone every ribbon stays closed, no net side changes, and two ribbons keep a mismatch");

      // pores and pins together, tile by tile too: M7's state functions are given the tiles
      await page.click("#edit-again"); await page.waitForFunction(() => window.L5.S.mode === "edit");
      await clearLayout(page, "cell-199");
      await page.click('[data-tool="pore"]'); await slide(page, "radius", 2); await change(page, async () => page.mouse.click(...await at(page, 0.3, 0.3)));
      await page.click('[data-tool="pin"]'); await page.selectOption("#shape", "disc"); await slide(page, "radius", 1.8); await change(page, async () => page.mouse.click(...await at(page, 0.75, 0.7)));
      const lists = await page.evaluate(() => window.L5.S.info.obstacles.map((o) => [o.kind, o.tiles]));
      await setPlan(page, plan);
      await startRun(page, {seed: "check-l5/both", read: 0});
      seen = [await screenCounts(page)];
      await page.click("#step"); await page.waitForFunction(() => window.L5.S.readings.length === 2); seen.push(await screenCounts(page));
      await toEnd(page); seen.push(await screenCounts(page));
      script = m7({tiles: 199, patch: null, obstacles: lists, seed: "check-l5/both", start: "hot", read_every: 0, stages, stops: seen.map((s) => s.reading)});
      compare("a pore and a pinned region, 199 tiles, read at the end of stages", seen, script);
      ok(script.kind === "mixed" && script.wall_vertices > 20, `M7's check of the wall labels is on for this layout too (${script.wall_vertices} wall vertices)`);

      // a round patch with a pore, from the ideal tiling, damaged next to the wall
      await page.click("#edit-again"); await page.waitForFunction(() => window.L5.S.mode === "edit");
      await clearLayout(page, "patch-1364-12");
      await page.click('[data-tool="pore"]'); await slide(page, "radius", 3);
      const mid = await page.evaluate(() => { const t = window.L5.S.info.ideal, m = (k) => t.reduce((a, q) => a + q[k], 0) / t.length; return window.L5.screenOf(m(0), m(1)); });
      await change(page, () => page.mouse.click(...mid));
      shapes = await page.evaluate(() => window.L5.S.obstacles.map((o) => [o.kind, o.shape]));
      await setPlan(page, plan);
      await startRun(page, {seed: "check-l5/patch", start: "ideal", read: 10});
      await page.fill("#dmg-reach", "3"); await page.fill("#dmg-sweeps", "25"); await page.fill("#dmg-rest", "0.25");
      await page.click("#damage"); await page.waitForFunction(() => /are heated next/.test(document.getElementById("run-note").textContent));
      const heated = num(await page.textContent("#run-note"));
      await page.click("#step"); await page.waitForFunction(() => window.L5.S.readings.length === 2);
      seen = [await screenCounts(page)];
      await toEnd(page); seen.push(await screenCounts(page));
      script = m7({tiles: 1364, patch: 12, obstacles: shapes, seed: "check-l5/patch", start: "ideal", read_every: 10, stages, damage: {reach: 3, sweeps: 25, rest: 4}, stops: seen.map((s) => s.reading - 1)});
      compare("round patch with a pore, damage at the wall", seen, script);
      ok(script.stops[0].damage_vertices === heated, `the same damage zone: ${heated} vertices within 3 edge lengths of the wall`);
      await shot("1-patch");
      await startRun(page, {seed: "check-l5/patch-hot", read: 10}); await toEnd(page); seen = [await screenCounts(page)];
      script = m7({tiles: 1364, patch: 12, obstacles: shapes, seed: "check-l5/patch-hot", start: "hot", read_every: 10, stages, stops: [seen[0].reading]});
      compare(`the same patch from M7's hot start (${script.hot_sweeps} sweeps)`, seen, script);
      await page.click("#edit-again"); await page.waitForFunction(() => window.L5.S.mode === "edit");
    }

    if (only.includes("2")) {
      console.log("— 2. A production run of M7, made again on the page");
      for (const [name, stops] of [["pore_521", 3], ["pin_521", 2]]) {
        await change(page, () => page.selectOption("#m7", name));
        await page.waitForFunction(() => /M7's layout/.test(document.getElementById("tool-note").textContent));
        const seed = `m7/p2/cool_fast_${name}/0`;
        await startRun(page, {seed, read: 0});
        const seen = [await screenCounts(page)];
        if (stops > 2) { await playFor(page, "10", 700); seen.push(await screenCounts(page)); }
        await toEnd(page); seen.push(await screenCounts(page));
        const stages = await page.evaluate(() => window.L5.S.plan.map((s) => [s.beta, s.sweeps]));
        const prod = JSON.parse(spawnSync("python3", ["-c", `import sys,json; sys.path.insert(0,'.')\nfrom scripts.m7.parts import conditions\nprint(json.dumps(conditions('p2')['cool_fast_${name}'][1][0]))`], {cwd: ROOT, encoding: "utf8"}).stdout);
        ok(prod.seed === seed && same(prod.stages, stages), `${name}: the page's plan is M7's own (${stages.length} stages, seed ${seed})`);
        compare(`M7's production run ${seed}`, seen, m7({layout: name, seed, start: "hot", read_every: 0, stages, stops: seen.map((s) => s.reading)}));
        await page.click("#edit-again"); await page.waitForFunction(() => window.L5.S.mode === "edit");
      }
    }

    if (only.includes("3")) {
      console.log("— 3. The ribbon view: a ribbon cannot cross a pore");
      await page.setViewportSize({width: 2000, height: 1500});
      await change(page, () => page.selectOption("#m7", "pore_521"));
      await page.waitForFunction(() => /M7's layout/.test(document.getElementById("tool-note").textContent));
      await setPlan(page, [["hold", 0.6, 80]]);
      await startRun(page, {seed: "check-l5/view", read: 20});
      await toEnd(page);
      const audit = await page.evaluate(() => {
        const L = window.L5, S = L.S, e = S.info.basis;
        document.getElementById("show-copies").checked = false;
        const gold = (p) => [[219, 166, 58], [255, 223, 143]].some((c) => c.every((v, k) => Math.abs(v - p[k]) < 8));
        // four points of a tile clear of the route line; a mismatch, a wall arrow or a label can hide some
        const lit = (t) => [[0.3, 0.3], [0.7, 0.7], [0.3, 0.7], [0.7, 0.3]].filter(([u, v]) => gold(L.pixel(t[0] + u * e[t[2]][0] + v * e[t[3]][0], t[1] + u * e[t[2]][1] + v * e[t[3]][1]))).length;
        let wrong = 0, tiles = 0, crossed = 0, holes = 0, endTiles = 0, covered = 0; const bad = [];
        for (const r of S.info.ribbons) {
          L.focusRibbon(r.id);
          // the two tiles at the open ends lie under the wall arrow and its label "start" or "end"
          const under = new Set(S.frame.ends.filter((q) => q[4] === r.id).map((q) => q[6]));
          S.frame.tiles.forEach((t, k) => { const mine = t[4] === r.id || t[5] === r.id, n = lit(t); if (mine && under.has(k)) { endTiles++; covered += n === 1; } if (mine ? n < (under.has(k) ? 1 : 2) : n > 0) { wrong++; bad.push([r.name, mine, n, t.slice(0, 4).join()]); } tiles += mine; });
          for (const t of S.info.ideal) if (t[4] >= 0) { holes++; if (lit(t)) crossed++; }
          if (S.frame.tiles.filter((t) => t[4] === r.id || t[5] === r.id).length !== r.tiles) wrong++;
        }
        return {endTiles, covered, ribbons: S.info.ribbons.length, open: S.info.ribbons.filter((r) => !r.closed).length, wrong, bad: bad.slice(0, 5), tiles, crossed, holes, zoom: S.cam.z};
      });
      ok(audit.wrong === 0, `each of the ${audit.ribbons} ribbons highlighted in turn: the coloured pixels are its tiles and no others (${audit.tiles} tiles, ${audit.zoom.toFixed(0)} px per edge; ${audit.covered} of the ${audit.endTiles} end tiles show one of four points, the wall arrow or its label hides the rest)${audit.wrong ? `; ${audit.wrong} wrong: ${JSON.stringify(audit.bad)}` : ""}`);
      ok(audit.crossed === 0 && audit.holes > 0, `no ribbon is coloured inside the pore (${audit.holes} looks at the tiles taken out)`);
      const ends = await page.evaluate(() => {
        const S = window.L5.S, key = (q) => [q[4], q[5], q[2], q[0].toFixed(3), q[1].toFixed(3)].join();
        const now = S.frame.ends.map(key).sort(), then = S.startFrame.ends.map(key).sort();
        const wall = new Set(S.info.obstacles[0].wall.map((w) => [w[2], w[0].toFixed(3), w[1].toFixed(3)].join()));
        // the chain of tiles from end to end: each ribbon is one unbroken piece that never leaves its own tiles
        return {same: JSON.stringify(now) === JSON.stringify(then), n: now.length, onWall: S.frame.ends.filter((q) => wall.has([q[2], q[0].toFixed(3), q[1].toFixed(3)].join())).length, walls: wall.size, moves: S.status.moves, changed: S.frame.tiles.filter((t, k) => S.startFrame.tiles[k].slice(0, 4).join() !== t.slice(0, 4).join()).length};
      });
      ok(ends.same && ends.n === 2 * audit.open && ends.onWall === ends.n && ends.walls === ends.n, `after ${ends.moves} flips all ${ends.n} ribbon ends sit on the same wall edges as at the start, one on each of the ${ends.walls} (${ends.changed} of the tiles have moved)`);
      const words = await page.evaluate(() => { const L = window.L5, r = L.S.info.ribbons.find((q) => !q.closed), c = L.S.info.ribbons.find((q) => q.closed); L.focusRibbon(r.id); const a = document.getElementById("focus-text").textContent + " " + document.getElementById("focus-passes").textContent; const [, , net, entry, exit] = L.S.frame.ribbons[r.id]; L.focusRibbon(c.id); return {a, holds: 2 * net + exit - entry === r.D, c: document.getElementById("focus-text").textContent}; });
      ok(/ends on the wall of pore 1/.test(words.a) && /No flip can carry a ribbon across a pore/.test(words.a) && /closes on itself/.test(words.c) && words.holds, `the card says so in words: "${words.a.slice(0, 120)}…"`);
      // a tap picks the ribbon, a second tap the other one through the tile
      await page.click("#unfocus");
      const spot = await page.evaluate(() => { const L = window.L5, t = L.S.frame.tiles.find((q) => { const o = L.S.info; return o.ribbons[q[4]].closed && !o.ribbons[q[5]].closed; }) || L.S.frame.tiles[0], e = L.S.info.basis; return {at: L.screenOf(t[0] + (e[t[2]][0] + e[t[3]][0]) / 2, t[1] + (e[t[2]][1] + e[t[3]][1]) / 2), pair: [t[4], t[5]]}; });
      await page.mouse.click(...spot.at); const first = await page.evaluate(() => window.L5.S.focus.id);
      await page.mouse.click(...spot.at); const second = await page.evaluate(() => window.L5.S.focus.id);
      ok(first === spot.pair[0] && second === spot.pair[1], `a tap on a tile highlights ribbon ${first}, a second tap the other ribbon through it, ${second}`);
      await page.check("#show-copies"); await page.setViewportSize({width: 1440, height: 900}); await shot("3-ribbon");
      await page.click("#edit-again"); await page.waitForFunction(() => window.L5.S.mode === "edit");
    }

    if (only.includes("4")) {
      console.log("— 4. The editor");
      await clearLayout(page, "cell-521");
      const obs = () => page.evaluate(() => window.L5.S.info.obstacles.map((o) => ({kind: o.kind, shape: o.shape, n: o.tiles.length})));
      await page.click('[data-tool="pore"]'); await page.selectOption("#shape", "tiles");
      const spots = await page.evaluate(() => { // a tile near the middle and a neighbour of it
        const L = window.L5, S = L.S, e = S.info.basis, c = (t) => [t[0] + (e[t[2]][0] + e[t[3]][0]) / 2, t[1] + (e[t[2]][1] + e[t[3]][1]) / 2], [a, b] = S.info.cell, m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
        const near = S.info.ideal.map((t, k) => [Math.hypot(c(t)[0] - m[0], c(t)[1] - m[1]), k]).sort((p, q) => p[0] - q[0]).slice(0, 3).map((p) => p[1]);
        return near.map((k) => ({serial: k, at: L.screenOf(...c(S.info.ideal[k]))}));
      });
      const now = (k) => page.evaluate((s) => { const L = window.L5, t = L.S.info.ideal[s], e = L.S.info.basis; return L.screenOf(t[0] + (e[t[2]][0] + e[t[3]][0]) / 2, t[1] + (e[t[2]][1] + e[t[3]][1]) / 2); }, spots[k].serial);
      const tapTile = async (k) => change(page, async () => page.mouse.click(...await now(k)));
      await tapTile(0); await tapTile(1); await tapTile(2);
      let o = await obs();
      ok(o.length === 1 && same(o[0].shape.slice(1).sort((a, b) => a - b), spots.map((s) => s.serial).sort((a, b) => a - b)), `three taps cut three tiles into one pore: serials ${o[0].shape.slice(1).join(", ")}`);
      await tapTile(2); o = await obs();
      ok(o[0].shape.length === 3, "a second tap puts a tile back");
      await change(page, () => page.click("[data-swap]")); o = await obs();
      const pinned = await page.evaluate(() => window.L5.S.info.counts.pinned);
      ok(o[0].kind === "pin" && pinned === o[0].n, `⇄ turns the pore into a pinned region (${pinned} tiles pinned)`);
      await page.click('[data-tool="pore"]'); await page.selectOption("#shape", "disc"); await slide(page, "radius", 2);
      await change(page, async () => page.mouse.click(...await at(page, 0.2, 0.2)));
      const small = (await obs())[1].n;
      await change(page, () => slide(page, "radius", 3.5)); o = await obs();
      ok(o[1].n > small && o[1].shape[3] === 3.5, `the slider changes the chosen pore: ${small} tiles at radius 2, ${o[1].n} at 3.5`);
      await page.click('[data-tool="erase"]'); await change(page, async () => page.mouse.click(...await at(page, 0.2, 0.2))); o = await obs();
      ok(o.length === 1 && o[0].kind === "pin", "a tap with Remove takes the pore away");
      // refused, and nothing changes
      const before = await page.evaluate(() => JSON.stringify(window.L5.S.obstacles)), told = [];
      for (const [name, body] of [["most of the tiling", [{kind: "pore", shape: ["disc", 0.5, 0.5, 11]}]], ["an unknown kind", [{kind: "front", shape: ["disc", 0.5, 0.5, 3]}]], ["an empty obstacle", [{kind: "pore", shape: ["disc", 0.5, 0.5, 3]}, {kind: "pin", shape: ["disc", 0.5, 0.5, 2]}]]]) {
        const done = await page.evaluate((b) => window.L5.setLayout(b), body), text = await page.textContent("#tool-note");
        told.push(done === false && text.length > 10 && (await page.evaluate(() => JSON.stringify(window.L5.S.obstacles))) === before ? `${name}: "${text.trim()}"` : null);
      }
      const refusals = errors.filter((e) => /400/.test(e)).length;                    // the browser logs each refusal
      errors.splice(0, errors.length, ...errors.filter((e) => !/400/.test(e)));
      ok(told.every(Boolean) && refusals === told.length, `refused with a reason, the layout stays: ${told.join("; ")}`);
      await setPlan(page, [["quench", 0, 20]]); await startRun(page, {seed: "check-l5/edit", read: 5});
      const locked = await page.evaluate(() => [...document.querySelectorAll('[data-tool="pore"],[data-tool="pin"],[data-tool="erase"],#base,#m7')].every((b) => b.disabled));
      ok(locked, "during a run obstacles cannot be placed, moved or removed");
      await page.click("#edit-again"); await page.waitForFunction(() => window.L5.S.mode === "edit");
    }

    if (only.includes("5")) {
      console.log("— 5. Saved runs");
      const dir = fs.mkdtempSync(path.join(os.tmpdir(), "l5-")), good = path.join(dir, "run.json"), bad = path.join(dir, "front.json");
      await clearLayout(page, "cell-199");
      await page.click('[data-tool="pore"]'); await page.selectOption("#shape", "disc"); await slide(page, "radius", 2.4);
      await change(page, async () => page.mouse.click(...await at(page, 0.5, 0.5)));
      await setPlan(page, [["hold", 0.4, 60], ["quench", 0, 60]]);
      await startRun(page, {seed: "check-l5/saved", read: 2});
      await playFor(page, "10", 800);
      await page.fill("#dmg-reach", "2.5"); await page.click("#damage"); await page.waitForFunction(() => /are heated next/.test(document.getElementById("run-note").textContent));
      await page.click("#plan-clear"); await setPlan(page, [["hold", 0.35, 30], ["quench", 0, 30]]); await page.click("#plan-now");
      await page.waitForFunction(() => /now replaces/.test(document.getElementById("run-note").textContent));
      await toEnd(page);
      const live = await screenCounts(page);
      await page.click("#check-replay"); await page.waitForFunction(() => /agree|DIFFERS/.test(document.getElementById("run-note").textContent), null, {timeout: 60000});
      const says = await page.textContent("#run-note");
      ok(/agree/.test(says), `the engine makes the run again from its record: "${says.trim()}"`);
      const [dl] = await Promise.all([page.waitForEvent("download"), page.click("#save-run")]); await dl.saveAs(good);
      const rec = JSON.parse(fs.readFileSync(good, "utf8"));
      const changed = JSON.parse(JSON.stringify(rec)); changed.readings[5][2] += 1;
      const answer = await postJSON(base + "api/obstacle/replay", {record: changed});
      const found = String((answer.differences || [])[0] || answer.error || "nothing found");
      ok(answer.ok === false && /readings\[5\]/.test(found), `one changed number in the file is found: ${found.slice(0, 60)}…`);
      fs.writeFileSync(bad, JSON.stringify({...rec, events: rec.events.concat([{kind: "front", attempt: rec.final.attempt}])}));
      staticServer = spawn("python3", ["-m", "http.server", String(port + 1), "--bind", "127.0.0.1"], {cwd: LAB, stdio: "ignore"});
      await new Promise((r) => setTimeout(r, 800));
      const p2 = await ctx.newPage(); watch(p2, true);
      await p2.goto(`http://127.0.0.1:${port + 1}/obstacles.html`); await p2.waitForFunction(() => window.l5ready === true);
      await p2.setInputFiles("#load-run", good); await p2.waitForFunction(() => window.L5.S.mode === "saved");
      const still = await screenCounts(p2);
      ok(same(still, live), `without Python the saved run shows the same counts and ${still.list.length} ribbons (E = ${still.energy}, ${rec.keyframes.length} pictures, ${(fs.statSync(good).size / 1e6).toFixed(1)} MB)`);
      const steps = await p2.evaluate(() => { const L = window.L5, out = []; L.S.record.keyframes.forEach((f, k) => { L.showPicture(k); out.push(Number(document.getElementById("t-mismatches").textContent) === f.energy && L.S.record.readings[f.reading][2] === f.energy); }); return out; });
      ok(steps.every(Boolean), `each of its ${steps.length} pictures shows the energy of its own reading`);
      await p2.setInputFiles("#load-run", bad); await p2.waitForFunction(() => /refused/.test(document.getElementById("run-note").textContent));
      ok(/front/.test(await p2.textContent("#run-note")), `a run holding the kind "front" is refused: "${(await p2.textContent("#run-note")).trim()}"`);
      await p2.close();
      await page.click("#edit-again"); await page.waitForFunction(() => window.L5.S.mode === "edit");
    }

    if (only.includes("6")) {
      console.log("— 6. Touch");
      const tctx = await browser.newContext({viewport: {width: 1366, height: 1024}, hasTouch: true});
      const tp = await tctx.newPage(); watch(tp); await openPage(tp);
      await tp.tap('[data-tool="pin"]'); await tp.selectOption("#shape", "disc"); await slide(tp, "radius", 2);
      await tp.evaluate(() => window.scrollTo(0, 0));
      const n = await layoutCount(tp); await tp.touchscreen.tap(...await at(tp, 0.2, 0.75)); await newLayout(tp, n);
      ok(await tp.evaluate(() => window.L5.S.obstacles.length === 2 && window.L5.S.obstacles[1].kind === "pin"), "a tap places a pinned region");
      await tp.tap('[data-tool="look"]'); await tp.evaluate(() => window.scrollTo(0, 0));
      const spot = () => tp.evaluate(() => { const L = window.L5, t = L.S.frame.tiles[60], e = L.S.info.basis; return L.screenOf(t[0] + (e[t[2]][0] + e[t[3]][0]) / 2, t[1] + (e[t[2]][1] + e[t[3]][1]) / 2); });
      let [x, y] = await spot(); await tp.touchscreen.tap(x, y);
      ok(await tp.evaluate(() => window.L5.S.focus && window.L5.S.focus.type === "ribbon" && window.L5.S.frame.tiles[60].slice(4, 6).includes(window.L5.S.focus.id)), "a tap highlights a ribbon of the tile under the finger");
      const cdp = await tctx.newCDPSession(tp), touch = (type, pts) => cdp.send("Input.dispatchTouchEvent", {type, touchPoints: pts.map(([px, py], id) => ({x: px, y: py, id}))});
      const state = () => tp.evaluate(() => ({z: window.L5.S.cam.z, x: window.L5.S.cam.x, focus: window.L5.S.focus && window.L5.S.focus.id, n: window.L5.S.obstacles.length}));
      const box = await tp.locator("#map").boundingBox(), cx = box.x + box.width / 2, cy = box.y + box.height / 2, s0 = await state();
      await touch("touchStart", [[cx - 30, cy], [cx + 30, cy]]);
      for (let k = 1; k <= 6; k++) await touch("touchMove", [[cx - 30 - 10 * k, cy], [cx + 30 + 10 * k, cy]]);
      await touch("touchEnd", []); await tp.waitForTimeout(150);
      const s1 = await state();
      ok(s1.z > s0.z * 2 && s1.focus === s0.focus, `two fingers spread zoom in (${s0.z.toFixed(1)} to ${s1.z.toFixed(1)} px per edge) and highlight nothing else`);
      await tp.tap('[data-tool="pore"]'); await tp.evaluate(() => window.scrollTo(0, 0));
      const asked = []; tp.on("request", (q) => { if (q.method() === "POST") asked.push(q.url()); });
      await touch("touchStart", [[cx, cy]]); for (let k = 1; k <= 5; k++) await touch("touchMove", [[cx + 15 * k, cy]]); await touch("touchEnd", []); await tp.waitForTimeout(300);
      const s2 = await state();
      ok(Math.abs(s2.x - s1.x) * s1.z > 40 && s2.n === s0.n && asked.length === 0, `one finger drags the tiling, also with a tool chosen, and places nothing (${asked.length} requests to the engine)`);
      const small = await tp.evaluate(() => [...document.querySelectorAll(".tools button, .run-controls button, .zoom button, #start-run, #damage")].map((b) => [b.textContent, b.getBoundingClientRect().height]).filter((q) => q[1] < 30));
      ok(small.length === 0, `the main buttons are at least 30 px high for a finger${small.length ? ": " + JSON.stringify(small) : ""}`);
      await tctx.close();
    }

    if (only.includes("7")) {
      console.log("— 7. What is painted, at two screen sizes");
      for (const [w, h] of [[1440, 900], [1366, 768]]) {
        await page.setViewportSize({width: w, height: h});
        await clearLayout(page, "cell-521");
        await change(page, () => page.evaluate(() => window.L5.setLayout([{kind: "pore", shape: ["disc", 0.35, 0.35, 3]}, {kind: "pin", shape: ["disc", 0.75, 0.7, 3]}])));
        await setPlan(page, [["hold", 0.5, 30]]); await startRun(page, {seed: "check-l5/paint", read: 10}); await toEnd(page);
        const p = await page.evaluate(() => {
          const L = window.L5, S = L.S, e = S.info.basis, near = (p, c, d = 12) => c.every((v, k) => Math.abs(v - p[k]) < d);
          S.focus = null; L.render();
          const visible = (x, y) => { const c = document.getElementById("map").getBoundingClientRect(), [px, py] = L.screenOf(x, y); return px > c.left + 4 && px < c.right - 4 && py > c.top + 4 && py < c.bottom - 4; };
          const isRed = (p) => p[0] > p[1] + 70 && p[0] > p[2] + 70;     // also at the soft edge of a line; no tile, wall or pin colour is
          let red = 0, marks = 0, other = 0, checked = 0, dark = 0, taken = 0;
          for (const [x, y, f] of S.frame.mismatches) { const u = 0.15; if (!visible(x + e[f][0] * u, y + e[f][1] * u)) continue; marks++; red += isRed(L.pixel(x + e[f][0] * u, y + e[f][1] * u)); }
          // all four edges of every tile, each edge of the tiling once (a tile at the border of the cell
          // may show the periodic copy of an edge: compared after moving it by whole periods)
          const [a, b] = S.info.cell, det = a[0] * b[1] - a[1] * b[0], frac = (x, y) => [(x * b[1] - y * b[0]) / det, (a[0] * y - a[1] * x) / det], off = (v) => Math.abs(v - Math.round(v)) < 1e-3;
          const sameEdge = (p, q) => p[0] === q[0] && off(p[1] - q[1]) && off(p[2] - q[2]), seenEdges = [[], [], [], [], []];
          const hotEdges = S.frame.mismatches.map(([x, y, f]) => [f, ...frac(x, y)]);
          for (const t of S.frame.tiles) {
            const u = e[t[2]], v = e[t[3]];
            for (const [x, y, f] of [[t[0], t[1], t[2]], [t[0], t[1], t[3]], [t[0] + v[0], t[1] + v[1], t[2]], [t[0] + u[0], t[1] + u[1], t[3]]]) {
              const key = [f, ...frac(x, y)];
              if (!visible(x + e[f][0] / 2, y + e[f][1] / 2) || seenEdges[f].some((q) => sameEdge(q, key))) continue;
              seenEdges[f].push(key);
              if (hotEdges.some((q) => sameEdge(q, key))) continue;
              checked++; other += isRed(L.pixel(x + e[f][0] / 2, y + e[f][1] / 2));
            }
          }
          const wallEdges = S.info.obstacles.filter((o) => o.kind === "pore").reduce((n, o) => n + o.wall_edges, 0);
          const edges = (4 * S.frame.tiles.length + wallEdges) / 2;       // a wall edge has one tile, every other two
          // what lies under the name of an obstacle ("pore 1": a box of 18 by about 45 px) cannot be seen; it is counted, not passed over
          const label = S.info.obstacles.map((o) => L.screenOf(...o.centre)), named = (x, y) => { const q = L.screenOf(x, y); return label.some((l) => Math.abs(q[1] - l[1]) < 11 && Math.abs(q[0] - l[0]) < 26); };
          let poreNamed = 0, pinNamed = 0;
          for (const t of S.info.ideal) if (t[4] === 0) {
            const points = [0.3, 0.7].flatMap((u) => [0.3, 0.7].map((v) => [t[0] + u * e[t[2]][0] + v * e[t[3]][0], t[1] + u * e[t[2]][1] + v * e[t[3]][1]])).filter((q) => !named(...q));
            if (!points.length) { poreNamed++; continue; }
            taken++; dark += points.every((q) => near(L.pixel(...q), [7, 18, 20]));
          }
          // hatching: two lines under a pixel wide, looked for within one pixel. A tile is hatched when both
          // are there (one alone may be the border of the pinned region); no free tile may be hatched
          let hatched = 0, held = 0, free = 0, wronglyHatched = 0;
          const purple = (x, y) => { const d = 1 / S.cam.z; return [-1, 0, 1].some((a) => [-1, 0, 1].some((b) => { const c = L.pixel(x + a * d, y + b * d); return c[2] > c[1] + 15 && c[2] > c[0] + 15; })); };
          for (const t of S.frame.tiles) {
            const points = [0.25, 0.75].map((u) => [0.35, 0.5, 0.65].map((v) => [t[0] + u * e[t[2]][0] + v * e[t[3]][0], t[1] + u * e[t[2]][1] + v * e[t[3]][1]]).filter((q) => visible(...q) && !named(...q)));
            const all = points.flat(), shows = all.length > 0 && all.every((q) => purple(...q));
            if (t[6] === 1) { if (all.length) { held++; hatched += shows; } else pinNamed++; } else if (points.every((q) => q.length)) { free++; wronglyHatched += shows; }
          }
          const cards = [...document.querySelectorAll(".card, .map-wrap, .stat, .legend5")].filter((el) => el.offsetParent).map((el) => [el.className, el.getBoundingClientRect()]);
          const overlaps = [];
          cards.forEach(([a, r], i) => cards.slice(i + 1).forEach(([b, q]) => { if (r.left < q.right - 1 && q.left < r.right - 1 && r.top < q.bottom - 1 && q.top < r.bottom - 1 && !(r.width === q.width && r.height === q.height)) overlaps.push(a + " / " + b); }));
          const map = document.getElementById("map").getBoundingClientRect(), seen = ["play", "to-end", "stat", "curve", "focus", "totals", "start-run"].filter((id) => { const r = document.getElementById(id).getBoundingClientRect(); return r.bottom > innerHeight + 1 || r.right > innerWidth + 1; });
          const cut = [...document.querySelectorAll("button, td, th, .stat")].filter((el) => el.offsetParent && el.scrollWidth > el.clientWidth + 2).concat([...document.querySelectorAll("input[type=number], input[type=text], select")].filter((el) => el.offsetParent && el.clientWidth < 44)).map((el) => el.id || el.textContent.slice(0, 20));
          return {marks, red, other, checked, edges, taken, dark, held, hatched, free, wronglyHatched, poreNamed, pinNamed, pinned: S.info.obstacles[1].tiles.length, takenOut: S.info.obstacles[0].tiles.length, overlaps, seen, cut, wide: document.documentElement.scrollWidth - innerWidth, map: [Math.round(map.width), Math.round(map.height)]};
        });
        ok(p.marks > 5 && p.red === p.marks && p.other === 0 && p.checked + p.marks === p.edges, `${w}x${h}: ${p.red} of ${p.marks} mismatches are red, ${p.other} of the ${p.checked} other edges (all ${p.edges} edges of the tiling looked at)`);
        ok(p.dark === p.taken && p.taken > 0 && p.taken + p.poreNamed === p.takenOut, `${w}x${h}: the pore is dark at ${p.dark} of ${p.taken} tiles taken out (${p.poreNamed} more of the ${p.takenOut} lie under its name)`);
        ok(p.hatched === p.held && p.held > 0 && p.held + p.pinNamed === p.pinned && p.wronglyHatched === 0 && p.free > 300, `${w}x${h}: ${p.hatched} of ${p.held} pinned tiles show their hatching (${p.pinNamed} more of the ${p.pinned} lie under the name) and ${p.wronglyHatched} of ${p.free} free tiles`);
        ok(p.wide <= 0 && !p.overlaps.length && !p.seen.length && !p.cut.length, `${w}x${h}: nothing overlaps, is cut or needs sideways scrolling; map ${p.map.join(" × ")}${p.overlaps.concat(p.seen, p.cut).length ? ": " + JSON.stringify([p.overlaps, p.seen, p.cut]) : ""}`);
        await shot(`7-${w}`);
        await page.click("#edit-again"); await page.waitForFunction(() => window.L5.S.mode === "edit");
      }
    }
    ok(errors.length === 0, "no page or console errors" + (errors.length ? ": " + errors.slice(0, 3).join(" | ") : ""));
  } catch (e) { console.log("FAIL the check stopped: " + (e.stack || e)); failures++;
  } finally {
    await browser.close(); server.kill(); if (staticServer) staticServer.kill();
  }
  console.log(failures ? `${failures} check(s) FAILED` : "All L5 acceptance checks passed.");
  process.exit(failures ? 1 : 0);
})();
