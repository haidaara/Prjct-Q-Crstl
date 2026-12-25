"""G45P. The lab, event by event (gates/protocols/plan-gaps.md).

The mix of G45: Monte Carlo trials of the lab's engine (src/lab/session.py) on cell-199 at T = 2 and on the reference patch of 4,406 tiles at T = 1, seed 11, without
the drawing details, as the page asks for them in bulk. An event is one trial, kept or refused.

core  50,000 events on each source, and on until 10,000 of them have changed the tiling, compared after every event with a second copy of the tiling that only the Python core touches: when the event says that the
      tiling changed, the copy is flipped at the event's vertex by src/lattice, and its energy and its mismatched edges are counted anew over the whole tiling by
      src/energy (M3) and by src/measures (M2). Compared: the energy (the engine's, the event's, the sampler's), the set of mismatched edges, the hash of the tiling
      (SHA-256 of all faces in their order) and the engine's own checksum. The recount is made whenever the copy has changed; after a refused event the copy is
      the same and so are its numbers.
page  (gates/g45p_page.cjs, g45p_server.py) what G45 itself compared, the lab page's own model against the engine, over 50,000 flips on each source, but after
      every event and not after every 1,000th flip: checksum of the tiling, energy and mismatched edges on the page; the engine's whole state (faces, vertex
      statuses, red edges) after every 100th flip.
Lines: equal at every event, each part and source; and in both parts a difference planted on purpose (one mismatched edge taken away) is seen at once.

Run:  python gates/g45p_events.py core | page | close        (needs node and the installed Chromium for page)
"""
import hashlib
import json
import subprocess
import sys
import time

from common import ROOT, Gate
from src.energy.matching_rules import MatchingRuleEnergy
from src.lab.session import LabSession, checksum, open_source
from src.measures.violations import violation_census

SOURCES, SEED, EVENTS, KEPT, PLANT = (("cell-199", 2.0), ("reference-4406", 1.0)), 11, 50_000, 10_000, 150
OUT = ROOT / "data" / "gates" / "g45p"


def digest(state):
    return hashlib.sha256(repr([state.face(s) for s in range(len(state.tile_base))]).encode()).hexdigest()


def core(source, temperature, events=EVENTS, seed=SEED, plant=0, kept=KEPT):
    t0 = time.time()
    s = LabSession(open_source(source, ROOT), name=source, seed=seed, temperature=temperature)
    twin, model = s.state.copy(), MatchingRuleEnergy.four_level()

    def recount():
        c = model.census(twin)
        m2 = violation_census(twin, "index")
        return c["counts"], set(c["single"]), set(m2["single"]), digest(twin), checksum(twin)

    known, wrong, flips, dearest = recount(), [], 0, 0.0
    k = 0
    while k < events or flips < kept:
        k += 1
        ev = s.trial(detail=False)
        if ev["changed"]:
            flips += 1
            twin.flip(tuple(ev["vertex"]))
            t = time.time()
            known = recount()
            dearest = max(dearest, time.time() - t)
        if k == plant:
            s.mismatches.pop()
        counts, single, by_m2, name, check = known
        bad = [w for w, ok in (("energy", counts["single"] == s.energy == ev["E"] == s.sampler.energy and not counts["double"] and not counts["mixed"]),
                               ("mismatched edges", single == s.mismatches == by_m2), ("hash", name == digest(s.state)), ("checksum", check == checksum(s.state))) if not ok]
        if bad:
            wrong.append([k, bad])
        if k % 5000 == 0:
            print(f"  {source}: {k} events, {flips} flips, {len(wrong)} differ, {time.time() - t0:.0f} s", flush=True)
    return {"source": source, "temperature": temperature, "events": k, "flips": flips, "differ": len(wrong), "first": wrong[:10], "dearest recount": dearest,
            "energies": s.energy, "last hash": digest(twin), "seconds": round(time.time() - t0, 1)}


def close():
    g = Gate("G45P", "The lab event by event: engine against core, page against engine")
    for part, what in (("core", "engine against core at every event"), ("page", "page against engine at every event")):
        path = OUT / f"{part}.json"
        if not path.exists():
            g.unjudged(what, "not run yet")
            continue
        rows = json.loads(path.read_text())
        planted = json.loads((OUT / f"{part}_plant.json").read_text())
        g.line(f"{part}: a planted difference is seen at once", all(r["differ"] and r["first"][0][0] == PLANT for r in planted), "; ".join(f"{r['source']}: first at event {(r['first'] or [[None]])[0][0]}" for r in planted))
        for r in rows:
            n = r["events"] if part == "core" else r["flips"]
            g.line(f"{what}, {r['source']}", r["differ"] == 0 and n >= EVENTS and r["flips"] >= KEPT, "; ".join(f"{k} {v}" for k, v in r.items() if k != "source"))
    g.close()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "core":
        (OUT / "core_plant.json").write_text(json.dumps([core(*x, events=200, seed=99, plant=PLANT, kept=0) for x in SOURCES], indent=1))
        (OUT / "core.json").write_text(json.dumps([core(*x) for x in SOURCES], indent=1))
    elif sys.argv[1] == "page":
        for name, more in (("page_plant", ["100", "--plant"]), ("page", [])):
            subprocess.run(["node", str(ROOT / "gates" / "g45p_page.cjs"), str(OUT / f"{name}.json"), *more], check=True, cwd=ROOT)
    else:
        close()
