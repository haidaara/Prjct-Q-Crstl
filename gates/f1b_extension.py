"""F1bx. Does a start of F1b that sat high in W2 sit high again? (gates/protocols/stage4.md, last section; fixed by the
gates thread on 24 December 2026, after F1b had passed and before this run)

Four of F1b's nine lines on W2 had p between 0.033 and 0.039: 304 tiles at beta 2, 684 at beta 1, 796 at beta 1 and 2.
These four conditions again: the same starts, new seed names, the same lengths. For every start, the deviation of its
W2 from the mean over the starts of its cell and temperature, in the first run and in the new one.
Judged: the correlation of the two deviations over all starts of the four conditions together, Student's law, p > 0.001.
Prediction: zero. The correlation per condition is a record.

Choices of the runner, before the run: the first run's values come from gates/records/F1b.json (copies of one tiling, grid4
and grid6 on 684 tiles, are one start there and here). The spread of W2 differs between the conditions, so each deviation
is divided by the root mean square of the starts' errors in its condition and run; otherwise beta 1 would decide alone.
Degrees of freedom: number of starts - 1 - 4, because the mean of each condition is taken out (per condition: starts - 2).

  python gates/f1b_extension.py        after gates/f1b_supercell_starts.py; 1,152 chains
"""
import json
import math
from multiprocessing import Pool

from stage4_tools import RECORDS, m5_times, mean_of, p_of_z, readings, run_jobs, verdict

import numpy as np

import f1b_supercell_starts as f
from common import Gate
from src.sampler.fast import FastSampler

CONDITIONS = ((304, 2.0), (684, 1.0), (796, 1.0), (796, 2.0))


def chain(tiles, start_name, beta, seed, samples):
    _, every, discard, _ = m5_times(tiles, beta)
    s = FastSampler(f.start(tiles, start_name), beta, seed=f"F1bx/{tiles}/{start_name}/{beta}/{seed}")
    s.run(discard)
    w2 = np.empty(samples)
    for k in range(samples):
        s.run(every)
        w2[k] = s.width()
    s.verify()
    return {"W2": w2}


def correlation(a, b, means):
    """(r, p by Student's law, degrees of freedom) of deviations from which ``means`` means were taken out."""
    r, dof = float((a * b).sum() / math.sqrt((a * a).sum() * (b * b).sum())), len(a) - 1 - means
    return r, p_of_z(r * math.sqrt(dof / (1 - r * r)), dof), dof


if __name__ == "__main__":
    path = RECORDS / "F1b.json"
    first = json.loads(path.read_text())
    gate = Gate("F1bx", "Extension of F1b: does the width of a start repeat with new seeds?")
    jobs = [dict(tiles=n, start_name=a, beta=b, seed=s, samples=readings(n, b)) for n, b in CONDITIONS for a in f.STARTS for s in range(f.CHAINS)]
    with Pool(4) as pool:
        got = iter(run_jobs(pool, "f1bx", chain, jobs, cost=lambda j: j["tiles"] * m5_times(j["tiles"], j["beta"])[1]))
    old, new, rows = [], [], {}
    for n, b in CONDITIONS:
        table = {a: row["W2"][:2] for a, row in first["tables"][f"{n}/{b}"].items()}
        same = {a: next(m for m in f.STARTS if first["starts"][str(n)][m]["shift_class"] == first["starts"][str(n)][a]["shift_class"]) for a in f.STARTS}
        runs = {}
        for a in f.STARTS:
            runs.setdefault(same[a], []).extend(next(got)["W2"] for _ in range(f.CHAINS))
        slow, every, _, _ = m5_times(n, b)
        again = {a: mean_of(r, f"F1bx {n} tiles, beta {b}, {a}: W2", slow / every)[:2] for a, r in runs.items()}
        if list(again) != list(table):
            raise SystemExit("The starts are not those of the first run.")
        pair = []
        for rows_of in (table, again):
            value, error = np.array(list(rows_of.values())).T
            pair.append((value - value.mean()) / math.sqrt((error ** 2).mean()))
        r, p, dof = correlation(*pair, 1)
        print(f"  record: {n} tiles, beta {b}: correlation {r:+.3f} over {len(table)} starts, p {p:.3g} on {dof}; mean square of the deviations in units of the "
              f"error {(pair[0] ** 2).sum() / (dof + 1):.2f} first, {(pair[1] ** 2).sum() / (dof + 1):.2f} now", flush=True)
        rows[f"{n}/{b}"] = {"first": table, "now": again, "correlation": r, "p": p}
        old.append(pair[0]), new.append(pair[1])
    r, p, dof = correlation(np.concatenate(old), np.concatenate(new), len(CONDITIONS))
    verdict(gate, "W2 of a start, first run against new seeds, four conditions together: no correlation", p,
            f"r {r:+.3f} over {dof + 1 + len(CONDITIONS)} starts (error of zero {1 / math.sqrt(dof + 1):.3f}), p {p:.3g} on {dof}")
    gate.close()
    own = RECORDS / "F1bx.json"
    path.write_text(json.dumps(first | {"extension": json.loads(own.read_text()) | {"rows": rows}}, indent=1, default=float))
    own.unlink()
