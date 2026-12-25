// G45P, part page: the lab page's own model (lab-studio/app/lab.js) against the engine after every single flip (see gates/g45p_events.py).
// Sources, temperatures and seed of G45. One flip at a time through the page's own runUntilFlips(1, T). After each: the checksum the page computes from its
// tiles, its energy and its red edges (as a running text hash) against the checksum and energy the engine sent and the red edges followed from the engine's
// events (mismatch_before out, mismatch_after in). At every 100th flip the engine's whole state is fetched: faces, vertex statuses, red edges, energy.
// Run from the repository folder: node gates/g45p_page.cjs OUT.json [FLIPS] [--port 8798]
const {chromium} = require("playwright");
const {spawn} = require("child_process");
const path = require("path");
const fs = require("fs");
const LAB = path.resolve(__dirname, "..", "lab-studio");
const {getJSON, postJSON} = require(path.join(LAB, "tools", "http-json.cjs"));
const FLIPS = Number(process.argv[3]) || 50000, SEED = FLIPS === 50000 ? 11 : 99;
const port = Number(process.argv[process.argv.indexOf("--port") + 1]) || 8798;
const base = `http://127.0.0.1:${port}/`;
const faceTextOf = snap => snap.tiles.map((r, s) => snap.present[s] ? r.join(",") + ";" : "-;").join("");

(async () => {
  const server = spawn("python3", [path.join(LAB, "tools", "serve_lab.py"), "--no-open", "--port", String(port)], {stdio: ["ignore", "pipe", "inherit"]});
  await new Promise(res => server.stdout.once("data", res));
  const browser = await chromium.launch(), out = [], errors = [];
  try {
    for (const [source, T] of [["cell-199", 2.0], ["reference-4406", 1.0]]) {
      const t0 = Date.now(), page = await browser.newPage({viewport: {width: 1300, height: 850}});
      page.on("pageerror", e => errors.push(String(e)));
      const opened = await postJSON(base + "api/open", {source, seed: SEED, temperature: T});
      await page.goto(base);
      await page.evaluate(() => window.qlab.ready);
      await page.evaluate(red => {                                   // what the engine sends, kept apart from the page's model
        window.told = {red: new Set(red), checksum: null, energy: null, requests: 0};
        const ask = window.fetch.bind(window);
        window.fetch = async (...a) => {
          const r = await ask(...a);
          if (String(a[0]).includes("api/trials")) {
            const j = await r.clone().json(), t = window.told;
            t.requests++; t.checksum = j.checksum;
            for (const e of j.events) {
              t.energy = e.E;
              if (e.changed) {
                for (const x of e.mismatch_before) t.red.delete(x[0].join(",") + "|" + x[1]);
                for (const x of e.mismatch_after) t.red.add(x[0].join(",") + "|" + x[1]);
              }
            }
          }
          return r;
        };
      }, (await getJSON(base + "api/state")).mismatches.map(e => e[0].join(",") + "|" + e[1]));
      let flips = 0, differ = 0, whole = 0, wholeDiffer = 0;
      const first = [];
      while (flips < FLIPS) {
        const res = await page.evaluate(async T => {
          const bad = [], m = window.qlab.model;
          for (let k = 1; k <= 100; k++) {
            const r = await window.qlab.runUntilFlips(1, T), t = window.told, what = [];
            if (r.flips !== 1) what.push(`flips ${r.flips}`);
            if (m.checksum() !== t.checksum) what.push("checksum");
            if (m.energy !== t.energy) what.push("energy");
            if (m.mis.size !== t.red.size || [...m.mis.keys()].some(x => !t.red.has(x))) what.push("red edges");
            if (what.length) bad.push([k, what.join(", ")]);
          }
          return {bad, faces: m.faceText(), checksum: m.checksum(), energy: m.energy, red: [...m.mis.keys()].sort(),
            verts: [...m.vertices.values()].map(v => v.v.join(",") + ":" + v.st + ":" + v.n).sort(), requests: window.told.requests};
        }, T);
        const snap = await getJSON(base + "api/state"), what = [];
        if (res.faces !== faceTextOf(snap)) what.push("faces");
        if (res.checksum !== snap.checksum) what.push("checksum");
        if (res.energy !== snap.energy) what.push("energy");
        if (JSON.stringify(res.red) !== JSON.stringify(snap.mismatches.map(e => e[0].join(",") + "|" + e[1]).sort())) what.push("red edges");
        if (JSON.stringify(res.verts) !== JSON.stringify(snap.vertices.map(([v, st, n]) => v.join(",") + ":" + st + ":" + n).sort())) what.push("vertex statuses");
        for (const [k, w] of res.bad) { differ++; if (first.length < 10) first.push([flips + k, w]); }
        flips += 100; whole++;
        if (what.length) { wholeDiffer++; differ++; if (first.length < 10) first.push([flips, "whole state: " + what.join(", ")]); }
        if (flips % 5000 === 0 || FLIPS < 5000) console.log(`  ${source}: ${flips} flips, ${differ} differ, whole state ${whole} times, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
      }
      out.push({source, temperature: T, seed: SEED, flips, differ, first, whole_states: whole, whole_states_differ: wholeDiffer, page_errors: errors.length, seconds: (Date.now() - t0) / 1000});
      await page.close();
    }
    fs.writeFileSync(process.argv[2], JSON.stringify(out, null, 1));
  } finally {
    await browser.close();
    server.kill();
  }
  if (errors.length) { console.log(`page errors: ${errors.slice(0, 3)}`); process.exit(1); }
})();
