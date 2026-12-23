// G45. The lab page's own model (lab-studio/app/lab.js) against the Python engine (src/lab, on the
// M1 core with the M3 energy) over 50,000 Monte Carlo flips per source at the head of the gates branch.
// Sources: cell-199 at T = 2.0 and the reference patch (4,406 tiles) at T = 1.0; seed 11.
// The page applies only the engine's events; after every 1,000 flips the screen is compared with a
// full state from the engine (faces, checksum, every vertex status, red edges, energy). At the end the
// saved run (every event) replays on a page with no engine to the recorded final checksum.
// Pass lines (fixed before the run): every comparison equal; replay equal; no page errors.
// Amendment 1 (after the first run, before the second): the saved run is loaded through the page's
// own Load run file input; first run log: gates/records/first-runs/G45-run1.log.
// Run from the repository folder: node gates/g45_lab.cjs [--port 8797]
const {chromium} = require("playwright");
const {spawn} = require("child_process");
const path = require("path");
const fs = require("fs");
const LAB = path.resolve(__dirname, "..", "lab-studio");
const {getJSON, postJSON} = require(path.join(LAB, "tools", "http-json.cjs"));
const port = Number(process.argv[process.argv.indexOf("--port") + 1]) || 8797;
const base = `http://127.0.0.1:${port}/`;
let failures = 0;
const ok = (cond, text) => { console.log((cond ? "PASS " : "FAIL ") + text); if (!cond) failures++; };
const faceTextOf = snap => snap.tiles.map((r, s) => snap.present[s] ? r.join(",") + ";" : "-;").join("");

async function compare(page) {
  const screen = await page.evaluate(() => {
    const m = window.qlab.model;
    return {faces: m.faceText(), checksum: m.checksum(), energy: m.energy, red: [...m.mis.keys()].sort(),
      verts: [...m.vertices.values()].map(v => v.v.join(",") + ":" + v.st + ":" + v.n).sort()};
  });
  const snap = await getJSON(base + "api/state");
  const red = snap.mismatches.map(e => e[0].join(",") + "|" + e[1]).sort();
  const verts = snap.vertices.map(([v, st, n]) => v.join(",") + ":" + st + ":" + n).sort();
  const bad = [];
  if (screen.faces !== faceTextOf(snap)) bad.push("faces");
  if (screen.checksum !== snap.checksum) bad.push("checksum");
  if (JSON.stringify(screen.verts) !== JSON.stringify(verts)) bad.push("vertex statuses");
  if (JSON.stringify(screen.red) !== JSON.stringify(red)) bad.push("red edges");
  if (screen.energy !== snap.energy) bad.push(`energy ${screen.energy} vs ${snap.energy}`);
  return bad;
}

(async () => {
  const server = spawn("python3", [path.join(LAB, "tools", "serve_lab.py"), "--no-open", "--port", String(port)], {stdio: ["ignore", "pipe", "inherit"]});
  await new Promise(res => server.stdout.once("data", res));
  const browser = await chromium.launch();
  const errors = [];
  try {
    for (const [source, T] of [["cell-199", 2.0], ["reference-4406", 1.0]]) {
      const page = await browser.newPage({viewport: {width: 1300, height: 850}});
      page.on("pageerror", e => errors.push(String(e)));
      await postJSON(base + "api/open", {source, seed: 11, temperature: T});
      await page.goto(base);
      await page.evaluate(() => window.qlab.ready);
      let flips = 0, checks = 0;
      const wrong = [];
      for (let k = 0; k < 50; k++) {
        const res = await page.evaluate(([n, T]) => window.qlab.runUntilFlips(n, T), [1000, T]);
        flips += res.flips;
        const bad = await compare(page);
        checks++;
        if (bad.length) wrong.push(`after ${flips} flips: ${bad.join(", ")}`);
      }
      ok(wrong.length === 0, `${source}: ${flips} Monte Carlo flips at T = ${T}; screen = engine at ${checks - wrong.length} of ${checks} checks ${wrong.slice(0, 3).join("; ")}`);
      // Amendment 1: the saved run goes in through the page's own "Load run" file input (a 50,000-flip
      // run is about 130 MB of JSON, more than a page.evaluate argument carries: first run crashed).
      const runText = await (await fetch(base + "api/run")).text();
      const runFile = path.join(require("os").tmpdir(), `g45-${source}.json`);
      fs.writeFileSync(runFile, runText);
      const runData = JSON.parse(runText);
      const offline = await browser.newPage();
      offline.on("pageerror", e => errors.push(String(e)));
      offline.on("crash", () => errors.push("offline page crashed"));
      await offline.goto("file://" + path.join(LAB, "index.html"));
      await offline.evaluate(() => window.qlab.ready);
      await offline.setInputFiles("#load-run", runFile);
      await offline.waitForFunction(n => Number(document.getElementById("scrub").max) === n, runData.events.length, {timeout: 600000});
      const end = await offline.evaluate(() => window.qlab.playToEnd());
      fs.unlinkSync(runFile);
      ok(end.checksum === runData.final_checksum, `${source}: saved run of ${runData.events.length} events replays without the engine to the recorded final state`);
      await offline.close();
      await page.close();
    }
    ok(errors.length === 0, `no page errors (${errors.length}) ${errors.slice(0, 2)}`);
  } finally {
    await browser.close();
    server.kill();
  }
  console.log(failures ? `${failures} check(s) FAILED` : "G45 all checks passed.");
  process.exit(failures ? 1 : 0);
})();
