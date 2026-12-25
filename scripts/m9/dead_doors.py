"""M9: do doors that never turn explain why the walk model lies above the tilings (exit test, 4.3)? Asked by the References cross-check. Looked at
after the exit test; decides nothing.

  python scripts/m9/dead_doors.py       log docs/m9/logs/dead_doors.log, numbers dead_doors.json

The walk model lets every door turn that the wall angle allows. A door whose last tile can never flip is shut all the same.
1. Such doors are looked for in all runs that start from one layout together (the SHA-256 of the first tiling is the same): a door that turned in any of them is
   alive. A door that no mismatch reached in one short run would else be taken for a dead one.
2. The runs of part b are carried out again from their own seeds up to the end of the front, where the walk model starts. The class table must be the
   stored one, and the walk model with all doors must give the stored numbers, else the script stops.
3. The walk model once more with the doors of 1 shut, and with every door shut that did not turn in the run itself (this takes away doors that
   merely had no visitor, so it goes too far).
"""
import json
import sys
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.m9 import common as C  # noqa: E402
from scripts.m9 import exit_test as X  # noqa: E402
from scripts.m9 import parts as P  # noqa: E402
from scripts.m9 import walk_model  # noqa: E402

TIMES = (0.3, 1, 3, 10, 30, 100, 300, 1000, 3000, 10000)     # as in relax_cold
TAGS = ("quench", "v0.3", "v0.03")


def ends(rows):
    return {(tuple(int(v) for v in x[:5]), int(x[5])) for x in rows}


def never_turned():
    """{first tiling: doors that no run from it turned}, {file of a run: doors that this run did not turn}, and the counts."""
    layouts, own = defaultdict(list), {}
    for part in P.PARTS[1:]:
        for name, runs in X.load(part).items():
            for r in runs:
                z = np.load(C.STATES / r["states"]["file"])
                doors, used = ends(z["doors"]), ends(z["used"])
                own[r["states"]["file"]] = doors - used
                if doors:
                    layouts[r["states"]["start"]].append((name, doors, used))
    dead, table = {}, defaultdict(lambda: [0, 0, 0, 0])
    for sha, runs in layouts.items():
        doors = runs[0][1]
        if any(x[1] != doors for x in runs):
            raise AssertionError("Two runs from one tiling name different doors.")
        dead[sha] = doors - set().union(*(x[2] for x in runs))
        for key in {n for n, _, _ in runs if n.startswith("doors_")} or {runs[0][0]}:
            for i, x in enumerate((1, len(doors), len(dead[sha]), len(runs))):
                table[key][i] += x
    return dead, own, table


def shut(piece, doors):
    return piece._replace(free=tuple(bool(f) and e not in doors for f, e in zip(piece.free, piece.ends)))


def again(job):
    spec, stored, dead, own = job
    s, shape, names = C.layout(spec)
    reader = C.Reader(s, shape, names)
    C.cool(s, spec)
    table, pieces = reader.classes(s)
    if table != stored["cold"][0]["classes"]:
        raise AssertionError(f"{spec['seed']}: not the stored run")
    out = np.zeros((3, len(TIMES), 2))
    for i, p in enumerate(pieces):
        if C.class_of(p) == "F":
            for k, q in enumerate((p, shut(p, dead), shut(p, own))):
                out[k] += walk_model.walk(q, TIMES, f"{spec['seed']}/walk/{i}", copies=50)
    if np.round(out[0], 3).tolist() != stored["walk"]:
        raise AssertionError(f"{spec['seed']}: not the stored walk model")
    return out


def main():
    dead, own, table = never_turned()
    print("1. Doors that turned in no run from the same tiling (layouts, doors, never turned, runs looked at)")
    numbers = {}
    for name, (n, doors, never, runs) in sorted(table.items()):
        print(f"   {name:14s} {n:4d} {doors:6d} {never:5d} {runs:5d}   share {never / doors:.4f}")
        numbers[f"never/{name}"] = [n, doors, never, runs]
    print("2. Share alone through a door at the loss of the tilings: tilings; walk model with all doors, with the doors of 1 shut, with every door shut "
          "that did not turn in the run itself; the same minus tilings", flush=True)
    specs, runs = P.conditions(P.PARTS[1]), X.load(P.PARTS[1])
    parts = {}
    with Pool(4) as pool:
        for tag in TAGS:
            for r in ("r6", "r10"):
                name = f"doors_{r}_{tag}"
                jobs = [(sp, x, dead.get(x["states"]["start"], set()), own[x["states"]["file"]]) for sp, x in zip(specs[name], runs[name])]
                walk = np.array(pool.map(again, jobs, chunksize=1))
                lost, door, _ = X.losses(runs[name])
                parts[r, tag] = [lost, door] + [np.concatenate([np.zeros((len(walk), 1, 2)), walk[:, k]], axis=1) for k in range(3)]
            for word, x in ((f"{r}, {tag}", parts[r, tag]) for r in ("r6", "r10")):
                report(word, x, numbers)
            report(f"both, {tag}", [np.array(a) + np.array(b) for a, b in zip(parts["r6", tag], parts["r10", tag])], numbers)
    print("   Every run had the stored class table at the end of its front and the stored walk model with all doors.")
    (C.LOGS / "dead_doors.json").write_text(json.dumps(numbers, indent=1) + "\n")


def report(word, x, numbers):
    lost, door, *walks = x
    v, e = X.jack(X.share, lost, door)
    row = [v, e]
    text = f"   {word:12s} {v:.3f}({e:.3f});"
    for w in walks:
        m = X.model_share(lost, w)
        d, u = X.jack(lambda a, b, c: X.model_share(a, c) - X.share(a, b), lost, door, w)
        row += [m, d, u]
        text += f"  {m:.3f}, {d:+.3f}({u:.3f});"
    row += list(X.jack(lambda a, p, q: X.model_share(a, q) - X.model_share(a, p), lost, walks[0], walks[1]))
    numbers[f"share/{word}"] = [float(a) for a in row]
    print(text + f"  dead doors change it by {row[-2]:+.4f}({row[-1]:.4f})", flush=True)


if __name__ == "__main__":
    main()
