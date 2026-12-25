"""G37P. Halves and quarters of M5's chains (gates/protocols/plan-gaps.md).

For energy, specific heat and width W2 at every point of M5's scan (five cells of 76 to 3,571 tiles, fourteen temperatures from beta 0 to 4; 3,571 tiles
to 3.5; and the cells of 304, 684 and 796 tiles at beta 1): the value from the first half of every chain against the second half, and from the first quarter against the last quarter.

Lines (per cell). For each quantity, temperature and split: the eight differences, their mean over their scatter, Student's law with 7 degrees of
freedom, p > 0.001 each. "All together": the lines of one cell turned into normal scores of the same p, squares summed, chi-square, p > 0.001; halves and
quarters are two sums, because they use the same readings.

Added after the first run (gates thread, 15:05 UTC): the points of 304, 684 and 796 tiles stood in the table but in no line; now one line per cell and split for their
three quantities. The first record is logs/plan/G37P_first.json and .log; nothing else changed.

Data: M5's own chains, made on 23 December with M5's settings and seeds (their exit test repeats December's digit for digit); no new chain. Specific heat
of a piece: beta^2 times the variance of its energies over the number of tiles; pieces of equal length have the same bias, which leaves the difference.
Not judged, listed: points with a flag in gates/records/requote/m5.json, and the specific heat at beta 0, which is 0 by its factor.
A single line at or below 0.001 is run once more with 32 new chains (seeds gates/G37P/<k>, the same settings) and then needs p > 0.01.
Known before: chains of one seed number share their random numbers at all cells and temperatures (G37 E), so the lines of a cell are not quite
independent and the law of the sum is approximate; the p of the sum by flipping the signs of whole seeds (256 patterns) is printed beside it.

Run:  python gates/g37p_halves.py [WORKERS]         every difference: gates/records/logs/plan/G37P.csv
"""
import itertools
import json
import math
import sys
from multiprocessing import Pool

import numpy as np
from scipy import stats

from common import P_LINE, P_REPEAT, RECORDS, ROOT, Gate
from scripts.m5.common import BASIC, run_chain
from scripts.m5.production import CHAINS, chain_settings, load_times, points

QUANTITIES = {"energy": "energy per tile", "specific heat": "specific heat", "width": "width W2"}
SPLITS = {"halves": 2, "quarters": 4}
TABLE = ROOT / "gates" / "records" / "logs" / "plan" / "G37P.csv"


def pieces(settings):
    """{(quantity, split): (first piece, last piece)} of one chain."""
    x, out = run_chain(**settings), {}
    for split, k in SPLITS.items():
        n = len(x["E"]) // k
        for first, name in ((slice(0, n), 0), (slice(len(x["E"]) - n, None), 1)):
            e = np.asarray(x["E"][first], float)
            values = {"energy": e.mean() / settings["tiles"], "specific heat": settings["beta"] ** 2 * e.var() / settings["tiles"], "width": float(np.mean(x["W2"][first]))}
            for q, v in values.items():
                out.setdefault((q, split), [0.0, 0.0])[name] = float(v)
    return out


def judge(rows):
    """(mean difference, its error, t, p, the differences) of the chains of one line."""
    d = np.array([a - b for a, b in rows])
    error = d.std(ddof=1) / math.sqrt(len(d))
    t = d.mean() / error
    return float(d.mean()), float(error), float(t), float(2 * stats.t.sf(abs(t), len(d) - 1)), d


def main(workers):
    g, times = Gate("G37P", "M5's numbers from halves and quarters of its chains"), load_times()
    flags = {r["name"]: r["flags"] for r in json.loads((RECORDS / "requote" / "m5.json").read_text())["rows"]}
    jobs = [chain_settings(n, b, s, times) for n, b in points() for s in range(CHAINS)]
    with Pool(workers) as pool:
        got = pool.map(pieces, jobs, chunksize=1)
        chains = {p: got[i * CHAINS:(i + 1) * CHAINS] for i, p in enumerate(points())}
        lines, table = {}, ["tiles,beta,quantity,split,judged,mean of the first pieces,mean of the last pieces,difference,error,t,p"]
        for (n, b), rows in chains.items():
            for (q, split) in rows[0]:
                flag = flags[f"M5 scan, {n} tiles, beta {b}: {QUANTITIES[q]}"]
                if q == "specific heat" and b == 0:
                    continue
                r = judge([x[q, split] for x in rows])
                first, last = (np.mean([x[q, split][i] for x in rows]) for i in (0, 1))
                table.append(f"{n},{b},{q},{split},{'no: ' + ' '.join(flag) if flag else 'yes'},{first:.8g},{last:.8g},{r[0]:.4g},{r[1]:.4g},{r[2]:.4f},{r[3]:.5g}")
                if flag:
                    print(f"  not judged, {', '.join(flag)}: {n} tiles, beta {b}, {q}, {split}: difference {r[0]:.3g}({r[1]:.3g}), t {r[2]:+.2f}, p {r[3]:.3g}")
                else:
                    lines[n, b, q, split] = r
        TABLE.parent.mkdir(parents=True, exist_ok=True)
        TABLE.write_text("\n".join(table) + "\n")
        for n in BASIC:
            for q, split in itertools.product(QUANTITIES, SPLITS):
                mine = {k: r for k, r in lines.items() if (k[0], k[2], k[3]) == (n, q, split)}
                bad, text = [k for k, r in mine.items() if r[3] <= P_LINE], ""
                worst = min(mine, key=lambda k: mine[k][3])
                for k in bad:
                    again = [{**chain_settings(n, k[1], s, times), "seed": f"gates/G37P/{s}", "store": False} for s in range(4 * CHAINS)]
                    r = judge([x[q, split] for x in pool.map(pieces, again, chunksize=1)])
                    text += f"; beta {k[1]} again with {4 * CHAINS} new chains: difference {r[0]:.3g}({r[1]:.3g}), p {r[3]:.3g}"
                    bad = bad if r[3] <= P_REPEAT else [x for x in bad if x != k]
                g.line(f"{n} tiles, {q}, {split}", not bad, f"{len(mine)} temperatures; smallest p {mine[worst][3]:.3g} at beta {worst[1]} (difference {mine[worst][0]:.3g}({mine[worst][1]:.3g})){text}")
    for n, split in itertools.product((304, 684, 796), SPLITS):
        mine = {k: r for k, r in lines.items() if (k[0], k[3]) == (n, split)}
        g.line(f"{n} tiles, beta 1, three quantities, {split}", len(mine) == 3 and min(r[3] for r in mine.values()) > P_LINE,
               "; ".join(f"{k[2]} difference {r[0]:.3g}({r[1]:.3g}), p {r[3]:.3g}" for k, r in mine.items()))
    signs = np.array(list(itertools.product((1, -1), repeat=CHAINS)))
    for n, split in itertools.product(BASIC, SPLITS):
        mine = [r for k, r in lines.items() if (k[0], k[3]) == (n, split)]
        chi = sum(stats.norm.isf(r[3] / 2) ** 2 for r in mine)
        d = np.array([r[4] for r in mine])                                            # lines x seeds
        flipped = d @ signs.T
        square = (flipped ** 2 / (CHAINS / (CHAINS - 1) * ((d ** 2).sum(1)[:, None] - flipped ** 2 / CHAINS))).sum(0)
        p = float(stats.chi2.sf(chi, len(mine)))
        g.line(f"{n} tiles, all lines together, {split}", p > P_LINE, f"sum of squares {chi:.1f} on {len(mine)}, p {p:.3g}; by flipping whole seeds {np.mean(square >= square[0] - 1e-9):.3g}")
    g.close()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2)
