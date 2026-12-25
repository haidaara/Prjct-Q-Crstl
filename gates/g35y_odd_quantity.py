"""G35y. One line of G35 again: "A 199 tiles, beta 3.0: s_b" (gates/protocols/plan-gaps.md, 25 December 2026, 20:38 and 20:39 UTC)

G35 judged this line with chains of 387 to 680 of the quantity's own times and with 0 of 16 trusted heat-bath chains, where its protocol asks 800 or no verdict. Here all eight samplers
of G35 run again with fresh seeds, G35's own ``chain`` and reading interval, 16 chains each (Python samplers 8). Pass line: the eight means of s_b agree, p > 0.001 (as G35 A: resampled
chains, the chi-square law beside it). A sampler enters only if
- at least three in four of its chains are trusted by the tool (12 of 16, 6 of 8), and
- every chain holds at least 800 of the quantity's own times, measured on the new chains;
else its chains are run once more, four times as long, from the same seeds (the first quarter must come out the same, reading by reading: the same chain continued); if it still does not
meet this, the line is UNJUDGED and counted.

Choices of the runner, before the run: compiled chains of 2,500 and Python chains of 1,400 (they cost hours) of the own times that G35 measured (plain 50.1, general 46.3, open plain 50.3, open rejection-free 46.8, heat bath 77.5, Python
Metropolis 69.0, Python rejection-free 44.1, Hastings 78.0 sweeps), so that a chain whose own estimate comes out high still holds 800; the slowest time given to the tool is the larger of
M5's and the new mean own time; own time of one chain = the tool's integrated time of its s_b series. A p between 0 and 0.001 gets the usual repeat (new seeds, four times the chains, p > 0.01).

Run:  python gates/g35y_odd_quantity.py [WORKERS]
"""
import math
import sys
from multiprocessing import Pool

import numpy as np

import g35_seven_samplers as g
from common import Gate
from src.sampler import errors
from stage4_tools import add_to_record, fit_test, fit_text, m5_times, mean_of, rejected, run_jobs, verdict, why_of

TILES, BETA, LEAST = 199, 3.0, 800
WANTED = {k: 1400 if k in g.PYTHON else 2500 for k in g.KINDS[TILES]}
OWN = {"plain": 50.1, "general": 46.3, "open plain": 50.3, "open rejection-free": 46.8, "heat bath": 77.5, "Python Metropolis": 69.0, "Python rejection-free": 44.1, "Python hastings": 78.0}
SLOW, EVERY = m5_times(TILES, BETA)[:2]


def work(**job):
    """The series of s_b alone: the longest chains hold a hundred thousand readings."""
    return {"x": g.chain(**job)["x"][:, 3]}


def group(kind, runs):
    """(`Mean`, least and mean length in own times, own time in sweeps, reason not to let the sampler in)"""
    taus = [errors.tau_int(r["x"].tolist())["tau_int"] for r in runs]
    n, own = len(runs[0]["x"]), float(np.mean(taus))
    m = mean_of([r["x"] for r in runs], f"G35y {kind}: s_b", max(SLOW / EVERY, own))
    held = [n / t for t in taus]
    why = [w for w in (m.why, f"{m.trusted} of {m.chains} chains trusted" if m.trusted < 0.75 * m.chains else "", f"shortest chain {min(held):.0f} own times" if min(held) < LEAST else "") if w]
    return m, min(held), n / own, own * EVERY, ", ".join(why)


def measure(pool, first, scale):
    """{sampler: group} after at most one lengthening, and the printed history."""
    kinds, told, size = g.KINDS[TILES], [], {k: math.ceil(WANTED[k] * OWN[k] / EVERY) for k in g.KINDS[TILES]}

    def run(kinds):
        jobs = [dict(kind=k, tiles=TILES, beta=BETA, seed=s, samples=size[k], part="y/") for k in kinds for s in range(first, first + scale * (8 if k in g.PYTHON else 16))]
        got = run_jobs(pool, "g35y", work, jobs, cost=lambda j: (j["kind"] in g.PYTHON) * 1e6 + j["samples"])
        return {k: [r for j, r in zip(jobs, got) if j["kind"] == k] for k in kinds}

    def tell(kind, r, when):
        told.append(dict(sampler=kind, when=when, readings=size[kind], trusted=r[0].trusted, chains=r[0].chains, shortest_in_own_times=r[1], mean_in_own_times=r[2], own_time_sweeps=r[3], out=r[4]))
        print(f"  {kind}, {when}: {size[kind]} readings every {EVERY} sweeps, trusted {r[0].trusted} of {r[0].chains}, own time {r[3]:.1f} sweeps, chains hold {r[1]:.0f} (shortest), {r[2]:.0f} (mean) "
              f"own times; s_b {r[0].value:+.5f}({r[0].error:.5f}){'; NOT let in: ' + r[4] if r[4] else ''}", flush=True)

    runs = run(kinds)
    out = {k: group(k, runs[k]) for k in kinds}
    for k in kinds:
        tell(k, out[k], "first length")
    short = [k for k in kinds if out[k][4]]
    if short:
        for k in short:
            size[k] *= 4
        longer = run(short)
        for k in short:
            if any(not np.array_equal(a["x"], b["x"][:len(a["x"])]) for a, b in zip(runs[k], longer[k])):
                raise AssertionError(f"{k}: the longer chains do not continue the first ones")
            out[k] = group(k, longer[k])
            tell(k, out[k], "four times as long")
    return out, told


def line(table):
    f = fit_test([[1.0]] * len(table), [r[0] for r in table.values()], "G35y s_b")
    kept_out = "; ".join(f"{k}: {r[4]}" for k, r in table.items() if r[4])
    text = ", ".join(f"{k} {r[0].value:+.5f}({r[0].error:.5f}) [{r[0].trusted}/{r[0].chains}, {r[1]:.0f}]" for k, r in table.items())
    return f["p"], f"mean {f['parameters'][0].value:+.5f}, {fit_text(f)}; per sampler value, trusted chains, shortest chain in own times: {text}", kept_out or why_of([r[0] for r in table.values()])


if __name__ == "__main__":
    gate = Gate("G35y", "The odd quantity of eight samplers, 199 tiles at beta 3, with chains that are long enough")
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as pool:
        table, told = measure(pool, 0, 1)
        first, again = line(table), None
        if rejected(first[0], first[2]):
            more, told_again = measure(pool, 1000, 4)
            again, told = line(more), told + told_again
    verdict(gate, "A 199 tiles, beta 3.0: s_b", *first, again)
    gate.close()
    add_to_record("G35y", history=told, tables={k: list(r[0][:5]) + list(r[1:4]) for k, r in table.items()})
