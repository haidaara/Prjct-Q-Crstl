"""G45P. The lab, event by event (gates/protocols/plan-gaps.md).

The mix of G45: Monte Carlo trials of the lab's engine (src/lab/session.py) on cell-199 at T = 2 and on the reference patch of 4,406 tiles at T = 1, seed 11, without
the drawing details, as the page asks for them in bulk. An event is one trial, kept or refused.

core  50,000 events on each source, compared after every event with a second copy of the tiling that only the Python core touches: when the event says that the
      tiling changed, the copy is flipped at the event's vertex by src/lattice, and its energy and its mismatched edges are counted anew over the whole tiling by
      src/energy (M3) and by src/measures (M2). Compared: the energy (the engine's, the event's, the sampler's), the set of mismatched edges, the hash of the tiling
      (SHA-256 of all faces in their order) and the engine's own checksum. The recount is made whenever the copy has changed; after a refused event the copy is
      the same and so are its numbers.
page  (gates/g45p_page.cjs) what G45 itself compared, the lab page's own model against the engine, after every one of 50,000 flips on each source and not after
      every 1,000th: checksum of the tiling, energy and mismatched edges on the page against the engine's; the engine's whole state (faces, vertex statuses, red
      edges) at every 100th flip.
Lines: equal at every event; equal at every flip.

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

SOURCES, SEED, EVENTS = (("cell-199", 2.0), ("reference-4406", 1.0)), 11, 50_000
OUT = ROOT / "data" / "gates" / "g45p"


def digest(state):
    return hashlib.sha256(repr([state.face(s) for s in range(len(state.tile_base))]).encode()).hexdigest()


def core(source, temperature, events=EVENTS, seed=SEED):
    t0 = time.time()
    s = LabSession(open_source(source, ROOT), name=source, seed=seed, temperature=temperature)
    twin, model = s.state.copy(), MatchingRuleEnergy.four_level()

    def recount():
        c = model.census(twin)
        m2 = violation_census(twin, "index")
        return c["counts"], set(c["single"]), set(m2["single"]), digest(twin), checksum(twin)

    known, wrong, flips, dearest = recount(), [], 0, 0.0
    for k in range(1, events + 1):
        ev = s.trial(detail=False)
        if ev["changed"]:
            flips += 1
            twin.flip(tuple(ev["vertex"]))
            t = time.time()
            known = recount()
            dearest = max(dearest, time.time() - t)
        counts, single, by_m2, name, check = known
        bad = [w for w, ok in (("energy", counts["single"] == s.energy == ev["E"] == s.sampler.energy and not counts["double"] and not counts["mixed"]),
                               ("mismatched edges", single == s.mismatches == by_m2), ("hash", name == digest(s.state)), ("checksum", check == checksum(s.state))) if not ok]
        if bad:
            wrong.append([k, bad])
        if k % 5000 == 0:
            print(f"  {source}: {k} events, {flips} flips, {len(wrong)} differ, {time.time() - t0:.0f} s", flush=True)
    return {"source": source, "temperature": temperature, "events": events, "flips": flips, "differ": len(wrong), "first": wrong[:10], "dearest recount": dearest,
            "energies": s.energy, "last hash": digest(twin), "seconds": round(time.time() - t0, 1)}


def close():
    g = Gate("G45P", "The lab event by event: engine against core, page against engine")
    for part, what in (("core", "engine against core at every event"), ("page", "page against engine at every flip")):
        path = OUT / f"{part}.json"
        if not path.exists():
            g.unjudged(what, "not run yet")
            continue
        for r in json.loads(path.read_text()):
            n = r["events"] if part == "core" else r["flips"]
            g.line(f"{what}, {r['source']}", r["differ"] == 0 and n >= EVENTS, "; ".join(f"{k} {v}" for k, v in r.items() if k != "source"))
    g.close()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "core":
        (OUT / "core.json").write_text(json.dumps([core(*x) for x in SOURCES], indent=1))
    elif sys.argv[1] == "page":
        subprocess.run(["node", str(ROOT / "gates" / "g45p_page.cjs"), str(OUT / "page.json"), *sys.argv[2:]], check=True, cwd=ROOT)
    else:
        close()
