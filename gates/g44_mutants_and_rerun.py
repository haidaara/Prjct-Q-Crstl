"""G44. Ten broken copies of the open kernel and the obstacle code; a 5% rerun of M7's production.

A. Ten mutants, each one small change made in a fresh copy of the gates branch (git worktree in
   /tmp/g44), fixed before the run:
   K1 edge_bad: a mismatch is counted where the arrows agree ((k1 >= 3) == (k2 >= 3))
   K2 hexagon_at: pins ignored (the frozen check removed)
   K3 hexagon_at: pore walls ignored (the full-sector check removed)
   K4 hexagon_at: the index rule widened to 0..4 (target < 0)
   K5 qc7_run: the rejection-free wait one attempt short (floor without 1 +)
   K6 qc7_run: after a move the classes of the three far corners b[m] are not refreshed
   O1 obstacles.inside: a disc of radius r tests |d|^2 < r (not r^2)
   O2 obstacles.obstacle_tiles: a tile inside two shapes is given to both
   O3 ribbons.lower_bound: (d + 1) // 2 replaced by d // 2
   O4 obstacles.walls: the wall is the set of edges INSIDE the obstacle (== instead of !=)
   Caught = the M7 unit tests (tests/m7) fail; if they pass, the G42/G43 walks (12 walks, the
   smoke size) are run as a second net. Pass line: every mutant caught (which net is recorded).
B. Rerun: the damage-then-anneal conditions of M7 part 4 (100 runs each, 2,400 sweeps after
   damage) for five layouts drawn with random.Random("G44") out of the thirteen DAMAGE_LAYOUTS
   (500 of 9,072 runs, 5.5%), from their own seeds into a temporary store; the exit-test
   numbers of part 5 for those layouts (start, E, back, at_ref, below, below_with_change, damage,
   by_zone) recomputed with the exit-test code's formulas and E_ref read from
   docs/m7/logs/results.json, then compared with results.json p5 EXACTLY (floats to the bit).
   Pass line: all equal.
"""
import json
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from common import ROOT, Gate

sys.path.insert(0, str(ROOT))

MUTANTS = {
    "K1": ("src/sampler/fast/kernel_open.c", "return (k1 >= 3) != (k2 >= 3);", "return (k1 >= 3) == (k2 >= 3);"),
    "K2": ("src/sampler/fast/kernel_open.c", "    if (t->frozen[c]) return 5;\n", ""),
    "K3": ("src/sampler/fast/kernel_open.c", "    if (t->sect[c] != mask) return 4;\n", ""),
    "K4": ("src/sampler/fast/kernel_open.c", "if (target < 1 || target > 4) return 3;", "if (target < 0 || target > 4) return 3;"),
    "K5": ("src/sampler/fast/kernel_open.c", "wait = 1.0 + floor(log(u) / log1p(-q));", "wait = floor(log(u) / log1p(-q));"),
    "K6": ("src/sampler/fast/kernel_open.c", "{ refresh(&t, &k, h.a[m]); refresh(&t, &k, h.b[m]); }", "{ refresh(&t, &k, h.a[m]); }"),
    "O1": ("src/lattice/obstacles.py", "return (d * d).sum(axis=1) < shape[3] ** 2", "return (d * d).sum(axis=1) < shape[3]"),
    "O2": ("src/lattice/obstacles.py", "hit = inside(shape, centres, state.periods) & ~taken", "hit = inside(shape, centres, state.periods) & ~np.array([not p for p in state.tile_present])"),
    "O3": ("src/measures/ribbons.py", "total += (d + 1) // 2", "total += d // 2"),
    "O4": ("src/lattice/obstacles.py", "if len(on_edge) == 2 and (on_edge[0] in members) != (on_edge[1] in members):",
           "if len(on_edge) == 2 and (on_edge[0] in members) == (on_edge[1] in members):"),
}


def mutant_run(name, file, old, new, base):
    tree = base / name
    subprocess.run(["git", "worktree", "add", "-q", "--detach", str(tree), "HEAD"], cwd=ROOT, check=True)
    try:
        path = tree / file
        text = path.read_text()
        if text.count(old) != 1:
            return {"caught": False, "by": f"mutation site found {text.count(old)} times"}
        path.write_text(text.replace(old, new))
        shutil.rmtree(tree / "src/sampler/fast/_build", ignore_errors=True)
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/m7"],
                           cwd=tree, capture_output=True, text=True, timeout=1800)
        tail = (r.stdout.strip().splitlines() or [""])[-1]
        if r.returncode != 0:
            return {"caught": True, "by": f"tests/m7 ({tail})"}
        g = subprocess.run([sys.executable, "gates/g42_g43_obstacle_walks.py", "12"], cwd=tree,
                           capture_output=True, text=True, timeout=3600)
        out = g.stdout.strip().splitlines()
        failed = [l for l in out if l.startswith("[FAIL]")]
        if failed or g.returncode not in (0,) and "Traceback" in g.stderr:
            return {"caught": True, "by": f"tests/m7 pass ({tail}); G42/G43 smoke: " + (failed[0][:200] if failed else g.stderr.strip().splitlines()[-1][:200])}
        return {"caught": False, "by": f"tests/m7 pass ({tail}); G42/G43 smoke pass"}
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(tree)], cwd=ROOT)


def part_b():
    from scripts.m7 import common as C
    from scripts.m7 import parts as P
    from scripts.m7 import exit_test as X
    rng = random.Random("G44")
    chosen = sorted(rng.sample(list(P.DAMAGE_LAYOUTS), 5))
    stored = json.loads((ROOT / "docs/m7/logs/results.json").read_text())
    tmp = Path(tempfile.mkdtemp(prefix="g44_runs_"))
    C.RUNS = tmp
    conds = P.conditions("p4")
    rows = []
    try:
        for name in chosen:
            runner, specs = conds[f"damage_{name}"]
            results = C.run_condition(f"damage_{name}", specs, runner=C.one_run)
            lay = C.layout(name)
            ref = stored["p3"][name]["E_ref"]
            e = np.array([r["final_energy"] for r in results])
            back = int((e <= lay.start_energy).sum())
            below = int((e < lay.start_energy).sum())
            at = int((e == ref).sum())
            rib = [r["final"]["ribbons"] for r in results]
            moved = sum(1 for r, x in zip(results, rib) if r["final_energy"] < lay.start_energy and x["net_changed"])
            mine = {"start": lay.start_energy, "E": list(X.mean_with_error(e)), "back": [back, len(results)],
                    "at_ref": [at, len(results)], "below": below, "below_with_change": moved,
                    "damage": list(X.mean_with_error([r["damage_energy"] for r in results])),
                    "by_zone": np.array([r["final"]["by_zone"] for r in results], dtype=float).mean(axis=0).tolist()}
            mine = json.loads(json.dumps(mine))
            theirs = stored["p5"][name]
            diff = [k for k in theirs if mine.get(k) != theirs[k]]
            rows.append((name, len(results), diff, mine, theirs))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return chosen, rows


if __name__ == "__main__":
    gate = Gate("G44", "Broken copies of the open kernel and obstacle code; 5% rerun of M7 production")
    base = Path(tempfile.mkdtemp(prefix="g44_"))
    caught = {}
    for name, (file, old, new) in MUTANTS.items():
        res = mutant_run(name, file, old, new, base)
        caught[name] = res
        print(f"  {name}: {'caught' if res['caught'] else 'NOT caught'} by {res['by']}", flush=True)
    gate.line("A every broken copy caught", all(r["caught"] for r in caught.values()),
              "; ".join(f"{k}: {'caught' if r['caught'] else 'SURVIVED'} ({r['by']})" for k, r in caught.items()))
    for k, r in caught.items():
        if not r["caught"]:
            gate.finding("S2", f"mutant {k} ({MUTANTS[k][0]}: {MUTANTS[k][1].strip()[:60]} -> {MUTANTS[k][2].strip()[:60]}) "
                               f"passes the M7 unit tests and the G42/G43 smoke walks")
    chosen, rows = part_b()
    for name, n, diff, mine, theirs in rows:
        print(f"  rerun damage_{name}: {n} runs, differing keys {diff}", flush=True)
        if diff:
            print(f"    mine   {[(k, mine.get(k)) for k in diff]}\n    theirs {[(k, theirs[k]) for k in diff]}", flush=True)
    gate.line("B 5% rerun equals the M7 exit-test numbers", all(not d for _, _, d, _, _ in rows),
              f"layouts {chosen}, {sum(n for _, n, _, _, _ in rows)} runs; differing: "
              + (", ".join(f"{n}: {d}" for n, _, d, _, _ in rows if d) or "none"))
    gate.close()
