// G45P, part page: the lab page's own model (lab-studio/app/lab.js) against the engine after every single event (see gates/g45p_events.py).
// Sources, temperatures and seed of G45; Monte Carlo trials fetched and applied by the page itself (its runUntilFlips). After every event the page applies,
// kept or refused: the checksum the page computes from its tiles against the engine's (the server of gates/g45p_server.py puts it into each event), the
// page's energy against the event's, and its red edges against a set followed from the events alone (mismatch_before out, mismatch_after in). After every
// 100 flips the engine's whole state is fetched and compared as in G45: faces, checksum, vertex statuses, red edges, energy.
// Run from the repository folder: node gates/g45p_page.cjs OUT.json [FLIPS] [--port 8798] [--plant]
// --plant: at event 150 one red edge is taken off the page, to see that the comparison notices it.
const {chromium} = require("playwright");
const {spawn} = require("child_process");
const path = require("path");
const fs = require("fs");
const LAB = path.resolve(__dirname, "..", "lab-studio");
const {getJSON, postJSON} = require(path.join(LAB, "tools", "http-json.cjs"));
const FLIPS = Number(process.argv[3]) || 50000, SEED = FLIPS === 50000 ? 11 : 99;
const PLANT = process.argv.includes("--plant");
const port = Number(process.argv[process.argv.indexOf("--port") + 1]) || 8798;
const base = `http://127.0.0.1:${port}/`;
const faceTextOf = snap => snap.tiles.map((r, s) => snap.present[s] ? r.join(",") + ";" : "-;").join("");

(async () => {
  const server = spawn("python3", [path.join(__dirname, "g45p_server.py"), "--no-open", "--port", String(port)], {stdio: ["ignore", "pipe", "inherit"]});
  await new Promise(res => server.stdout.once("data", res));
  const browser = await chromium.launch(), out = [], errors = [];
  try {
    for (const [source, T] of [["cell-199", 2.0], ["reference-4406", 1.0]]) {
      const t0 = Date.now(), page = await browser.newPage({viewport: {width: 1300, height: 850}});
      page.on("pageerror", e => errors.push(String(e)));
      await postJSON(base + "api/open", {source, seed: SEED, temperature: T});
      await page.goto(base);
      await page.evaluate(() => window.qlab.ready);
      await page.evaluate(([red, plant]) => {
        const told = window.told = {red: new Set(red), events: 0, differ: 0, first: []}, m = window.qlab.model, apply = m.apply.bind(m);
        m.apply = (ev, rows) => {                                    // the page's own step, then the comparison
          const done = apply(ev, rows), what = [];
          if (ev.kind !== "trial") return done;
          told.events++;
          if (plant && told.events === 150) m.mis.delete([...m.mis.keys()][0]);
          if (ev.changed) {
            for (const x of ev.mismatch_before) told.red.delete(x[0].join(",") + "|" + x[1]);
            for (const x of ev.mismatch_after) told.red.add(x[0].join(",") + "|" + x[1]);
          }
          if (m.checksum() !== ev.gate) what.push("checksum");
          if (m.energy !== ev.E) what.push("energy");
          if (m.mis.size !== told.red.size || [...m.mis.keys()].some(x => !told.red.has(x))) what.push("red edges");
          if (what.length) { told.differ++; if (told.first.length < 10) told.first.push([told.events, what.join(", ")]); }
          return done;
        };
      }, [(await getJSON(base + "api/state")).mismatches.map(e => e[0].join(",") + "|" + e[1]), PLANT]);
      let flips = 0, whole = 0, wholeDiffer = 0, last = null;
      const first = [];
      while (flips < FLIPS) {
        const res = await page.evaluate(async T => {
          const r = await window.qlab.runUntilFlips(100, T), m = window.qlab.model, t = window.told;
          return {flips: r.flips, faces: m.faceText(), checksum: m.checksum(), energy: m.energy, red: [...m.mis.keys()].sort(),
            verts: [...m.vertices.values()].map(v => v.v.join(",") + ":" + v.st + ":" + v.n).sort(), events: t.events, differ: t.differ, first: t.first};
        }, T);
        const snap = await getJSON(base + "api/state"), what = [];
        if (res.faces !== faceTextOf(snap)) what.push("faces");
        if (res.checksum !== snap.checksum) what.push("checksum");
        if (res.energy !== snap.energy) what.push("energy");
        if (JSON.stringify(res.red) !== JSON.stringify(snap.mismatches.map(e => e[0].join(",") + "|" + e[1]).sort())) what.push("red edges");
        if (JSON.stringify(res.verts) !== JSON.stringify(snap.vertices.map(([v, st, n]) => v.join(",") + ":" + st + ":" + n).sort())) what.push("vertex statuses");
        flips += res.flips; whole++;
        if (what.length) { wholeDiffer++; if (first.length < 10) first.push([flips, "whole state: " + what.join(", ")]); }
        last = {events: res.events, differ: res.differ + wholeDiffer, first: [...res.first, ...first]};
        if (flips % 5000 === 0 || FLIPS < 5000) console.log(`  ${source}: ${flips} flips, ${res.events} events, ${last.differ} differ, whole state ${whole} times, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
      }
      out.push({source, temperature: T, seed: SEED, events: last.events, flips, differ: last.differ, first: last.first, whole_states: whole, whole_states_differ: wholeDiffer, page_errors: errors.length, seconds: (Date.now() - t0) / 1000});
      await page.close();
    }
    fs.writeFileSync(process.argv[2], JSON.stringify(out, null, 1));
  } finally {
    await browser.close();
    server.kill();
  }
  if (errors.length) { console.log(`page errors: ${errors.slice(0, 3)}`); process.exit(1); }
})();
