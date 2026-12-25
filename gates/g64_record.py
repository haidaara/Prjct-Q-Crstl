"""G64. M9's record counted again (gates/protocols/m9.md). The numbers are made from the store by this program, written from the text of
docs/m9/exit-test.md (db9bd1a) and from what scripts/m9/common.py stores in a run; scripts/m9/exit_test.py had not been opened when it was committed.

What a run stores: ``classes`` {M, Z, F: [pieces, mismatches a flip can change, their least number, sum of |net|]}, ``settled`` (mismatches after 300 sweeps
at zero temperature), ``points`` (mismatches near the obstacle, away from the seed line and along the front, from its centre), ``cold`` (classes and net number
gone alone through doors at 0 .. 5,000 sweeps at zero temperature), ``walk`` (walk model: gone through doors, in pairs, at 0.3 .. 10,000).
Every mean is over runs; every error a jackknife over hot starts (all runs of one hot start left out together, in all conditions that share it); conditions
with hot starts of their own (fitting walls): errors added in squares. Two errors were traced on the dry store (25 December, 16:21 UTC): in 2.5 M9's program
leaves out the k-th hot starts of both conditions together although they are different starts, and in 4.2 it adds squares although the speeds share their starts. With M9's
two recipes this program gives its errors to all digits; both are printed, and the verdict of the line with both.

Readings of the text where it leaves a choice:
  forced per edge length  (sum of least over the classes - 4) / perimeter; "the mean" = mean of the six forms' values.
  excess                  mismatches minus least; unpaired = sum of |net| over the classes; floor = sum of least.
  3.2, 7.1, 7.2           ratio of the means over the runs whose obstacles stand at places both conditions have (run k: place k, hot start k mod 40).
  3.3                     the 20 layouts of part d; mean of the three long anneals of a layout; the normal case's runs at the same places.
  4.1                     (net number gone alone through doors by 5,000 sweeps) / (class F mismatches lost by then), sums over runs, the two radii added after
                          dividing by their numbers of runs.
  4.3                     the model's numbers averaged over the runs, share read at the tiling's mean loss, linear between the model's readings.
  5.1, 5.3                [excess on F pieces at t / at the first reading] of the pore over the same of the pin, F as named by the pore layout.
  6.1                     (mismatches within 8 of the wall, pore - ghost at the same places) / (all settled mismatches, pore - ghost). The points of a
                          run reach 45 from the centre; "6.1 in 45" takes those in place of all, and is printed beside.

A. For every equality of the text (2.1, 2.2, 2.3, 2.5, 3.2, 3.3, 4.3, 7.1, 7.2): three errors within the band. A line that fails here is "passed without strength".
B. 6.1 as v - 3 errors >= 0.6; both forms printed.
C. 3.2, 4.1, 5.1 against M9's results (docs/m9/logs/results.json, full digits): means within 1e-9 relative, errors within 1%, same verdicts. The other lines are
   compared in the same way and printed beside. (The comparison was written after the first commit of this program, when the form of M9's file was known.)
D. pore, pin, doors_r6_v0.3 made again from their seeds and hot starts on this machine; every stored field but ``seconds`` equal.
E. Seeds: all different; run k starts from hot start k mod 40 and stands at place k; pore, pin and ghost of one k stand at one place.
F. The ten checks (nine up to M9's head e333931) judged again from the stored numbers in every run. The numbers of pieces and of closed ribbons at the start and at the end are
   stored, and must be equal; written on 25 December, 17:27 UTC, when M9's own judge did not yet ask for it (it does since 20214ce).
G. The lines as they first stood (baf1549): 2.3 at 0.55 +- 0.11, 3.1 at 15%, 6.1 at 60%, 5.1 between 1 / 1.5 and 1.5 at 1,000 and 10,000 sweeps, 7.1 with heat bath;
   three errors within the band for equalities, three errors taken off for the others.
H. The ten checks of every run made again in D, by gates/g64_checks.py from the bare state of the runner's sampler at the start and at the end: all hold, and every number equals the
   one that M9's reader stored (line fixed by the gates thread on 25 December, 18:02 UTC, before production). Also (18:18 UTC) of two runs on walls alone and two long anneals, drawn when
   the store is there. A run on walls alone stores one check, the energy; beside it the least numbers and the wall ends of every wall are counted here again.

Run:  python gates/g64_record.py own FOLDER [PREFIX]                 every number of lines 2.x to 7.x with its error (PREFIX "dry_" for a trial)
      python gates/g64_record.py remake FOLDER HOT_FOLDER [WORKERS] [PREFIX]      (with a prefix, for a trial, missing hot starts are made)
      python gates/g64_record.py states FOLDER [PREFIX] [FOLDER_BEFORE]        after remake: M9's state files
      python gates/g64_record.py close FOLDER [PREFIX]
"""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

import m8_tools as T
from common import Gate

OUT = T.ROOT / "data" / "gates" / "m9" / "G64"
DISCS = [("disc", 2.0), ("disc", 3.0), ("disc", 6.0), ("disc", 10.0), ("disc", 14.0)]
ELLIPSES = [("ellipse", 12.0, 4.0, 0.0), ("ellipse", 12.0, 4.0, 90.0)]
FRONTS = ("pore", "pore_v0.03", "pore_v1", "pore_straight", "pore_uniform")
WALK_TIMES = (0.3, 1, 3, 10, 30, 100, 300, 1000, 3000, 10000)
SPEEDS = ("quench", "v0.3", "v0.03")


def perimeter(form):
    if form[0] == "disc":
        return 2 * math.pi * form[1]
    t = 2 * math.pi * np.arange(200_000) / 200_000
    p = np.stack([form[1] * np.cos(t), form[2] * np.sin(t)], axis=1)
    return float(np.hypot(*(np.roll(p, -1, axis=0) - p).T).sum())


class Store:
    """The runs of a folder: {condition: {hot start: [runs]}}."""

    def __init__(self, folder, prefix=""):
        self.runs = {}
        for path in sorted(Path(folder).glob(f"{prefix}*.jsonl")):
            rows = [json.loads(x) for x in path.read_text().splitlines()]
            by = self.runs.setdefault(path.stem[len(prefix):], {})
            for r in rows:
                r.setdefault("place", r["hot"])                     # long anneals: layout k = hot start k at place k
                by.setdefault(r["hot"], []).append(r)

    def places(self, *conditions):
        """Places at which all these conditions have runs."""
        return set.intersection(*({r["place"] for rows in self.runs[c].values() for r in rows} for c in conditions))

    def value(self, statistic, out=None):
        """statistic(mean), mean(condition, number of a run, only=places) = mean over the runs of all hot starts but ``out``."""
        def mean(condition, number, only=None):
            x = [number(r) for h, rows in self.runs[condition].items() if h != out for r in rows if only is None or r["place"] in only]
            return np.mean(np.array(x, dtype=float), axis=0)
        return np.asarray(statistic(mean), dtype=float)

    def __call__(self, statistic, over):
        """(value, error) with the jackknife over the hot starts of the condition ``over``."""
        whole, hots = self.value(statistic), sorted(self.runs[over], key=str)
        parts = np.array([self.value(statistic, h) for h in hots])
        m = len(hots)
        return whole, np.sqrt((m - 1) / m * ((parts - parts.mean(axis=0)) ** 2).sum(axis=0))


# ---- numbers of one run
def classes(column, names="MZF"):
    return lambda table: sum(table[c][column] for c in names)


least, unpaired, mismatches = classes(2), classes(3), classes(1)


def last(read):
    return lambda r: read(r["hold"][-1]["classes"])


def settled(r):
    return r["hold"][-1]["settled"]


def reading(r, t):
    return next(x for x in r["hold"] if x["t"] == t)


def excess(names, t=None):
    a, b = classes(1, names), classes(2, names)
    return lambda r: (lambda c: a(c) - b(c))((r["hold"][-1] if t is None else reading(r, t))["classes"])


def near(radius, reach=8.0):
    """Settled mismatches at the end within ``reach`` of the wall of a disc."""
    return lambda r: sum(math.hypot(*p) <= radius + reach for p in r["hold"][-1]["points"])


# ---- the lines
def own(store):
    """{line: {part: (value, error)}}."""
    s, out = store, {}
    six = [f for f in DISCS + ELLIPSES if perimeter(f) > 18]

    def forced(beta):
        def of(r):
            by = {tuple(w["form"]): sum(c[0] for c in w["classes"].values()) for w in r["walls"]}
            return [(by[f] - 4) / perimeter(f) for f in six]
        return lambda mean: mean(f"walls_b{beta:g}", of)

    value, error = s(lambda m: (lambda x: x / x.mean())(forced(0)(m)), "walls_b0")
    for line, forms in (("2.1", DISCS), ("2.2", ELLIPSES)):
        out[line] = {str(f): (value[six.index(f)], error[six.index(f)]) for f in forms if f in six}
    out["forms"] = {str(f): (v, e) for f, v, e in zip(six, *s(forced(0), "walls_b0"))}
    out["2.3"] = {"mean": s(lambda m: forced(0)(m).mean(), "walls_b0")}
    out["2.4"] = {"beta 0 / beta 2": s(lambda m: forced(0)(m).mean() / forced(2)(m).mean(), "walls_b0")}
    ghost = s(lambda m: m("ghost", settled), "ghost")
    out["2.5"] = {}
    for kind in ("pore", "pin"):
        a = s(lambda m: m(f"{kind}_fit", settled), f"{kind}_fit")
        out["2.5"][kind] = (a[0] - ghost[0], math.hypot(a[1], ghost[1]))
        fit, free = s.runs[f"{kind}_fit"], s.runs["ghost"]             # M9's recipe: the k-th hot starts of the two conditions left out together
        gone = np.array([s.value(lambda m: m(f"{kind}_fit", settled), h) - s.value(lambda m: m("ghost", settled), i)
                         for h, i in zip(sorted(fit, key=str), sorted(free, key=str), strict=True)])
        out.setdefault("2.5 M9's recipe", {})[kind] = (a[0] - ghost[0], math.sqrt((len(gone) - 1) / len(gone) * ((gone - gone.mean()) ** 2).sum()))
    out["2.6"] = {"class M, pore - ghost": s(lambda m: m("pore", excess("M")) - m("ghost", excess("M")), "pore")}

    out["3.1"] = {f: s(lambda m: m(f, last(unpaired)) / m(f, last(least)) - 1, f) for f in FRONTS}

    def ratio(a, number, b="pore"):
        places = s.places(a, b)
        return s(lambda m: m(a, number, places) / m(b, number, places), a)
    out["3.2"] = {f: ratio(f, last(unpaired)) for f in FRONTS[1:]}
    if "anneal_30000" in s.runs:
        places = s.places("pore", "anneal_30000")
        out["3.3"] = {"pore / long anneal": s(lambda m: m("pore", last(unpaired), places) / m("anneal_30000", lambda r: unpaired(r["classes"])), "anneal_30000")}

    door, lost = (lambda r: r["cold"][-1]["door"]), (lambda r: r["cold"][0]["classes"]["F"][1] - r["cold"][-1]["classes"]["F"][1])

    def share(speed, radii=(6, 10)):
        return lambda m: sum(m(f"doors_r{r}_{speed}", door) for r in radii) / sum(m(f"doors_r{r}_{speed}", lost) for r in radii)

    def model(speed, radii=(6, 10)):
        def of(m):
            walk = np.vstack([np.zeros((1, 2)), sum(m(f"doors_r{r}_{speed}", lambda x: x["walk"]) for r in radii)])
            total = sum(m(f"doors_r{r}_{speed}", lost) for r in radii)
            return np.interp(total, walk.sum(axis=1), walk[:, 0]) / total - share(speed, radii)(m)
        return of
    out["4.1"] = {v: s(share(v), f"doors_r6_{v}") for v in SPEEDS}
    out["4.2"] = {f"{b} - {a}": s(lambda m: share(b)(m) - share(a)(m), "doors_r6_quench") for a, b in zip(SPEEDS, SPEEDS[1:])}
    out["4.2 M9's recipe"] = {k: (out["4.2"][k][0], math.hypot(out["4.1"][a][1], out["4.1"][b][1])) for k, a, b in zip(out["4.2"], SPEEDS, SPEEDS[1:])}
    out["4.3"] = {f"{v}, {'both' if len(rr) > 1 else rr[0]}": s(model(v, rr), f"doors_r6_{v}") for v in SPEEDS for rr in ((6,), (10,), (6, 10))}

    def left(kind, t):
        return lambda m: m(kind, excess("F", t)) / m(kind, excess("F", 0))
    out["5.1"] = {str(t): s(lambda m: left("pore", t)(m) / left("pin", t)(m), "pore") for t in (100, 300, 1000, 3000, 10000, 30000)}

    out["6.1"], out["6.1 in 45"] = {}, {}
    for radius, name in ((3, "pore_r3"), (6, "pore"), (10, "pore_r10")):
        both = s.places(name, "ghost")
        for line, whole in (("6.1", settled), ("6.1 in 45", lambda r: len(r["hold"][-1]["points"]))):
            out[line][str(radius)] = s(lambda m: (m(name, near(radius), both) - m("ghost", near(radius), both)) / (m(name, whole, both) - m("ghost", whole, both)), name)
    out["7.1"] = {f: ratio(f, settled) for f in ("pore_straight", "pore_uniform", "pore_heatbath")}
    out["7.2"] = {"heat bath": ratio("pore_heatbath", last(unpaired))}
    return {line: {k: [float(v), float(e)] for k, (v, e) in parts.items()} for line, parts in out.items()}


def equal(pair, target, band):
    return abs(pair[0] - target) <= band and 3 * pair[1] <= band


BANDS = {"2.1": (1, 0.25), "2.2": (1, 0.25), "2.3": (0.60, 0.12), "2.5": (0, 3), "3.2": (1, 0.10), "3.3": (1, 0.10), "4.3": (0.05, 0.10), "7.1": (1, 0.20), "7.2": (1, 0.10)}


def verdicts(n):
    """The runner's verdict of each line in its present form."""
    out = {line: all(equal(p, *BANDS[line]) for p in n[line].values()) for line in BANDS if line in n}
    above = lambda line, limit: all(v - 3 * e > limit for v, e in n[line].values())            # noqa: E731
    out["2.4"], out["2.6"], out["4.2"], out["6.1"] = above("2.4", 1.5), above("2.6", 0), above("4.2", 0), above("6.1", 0.5)
    out["3.1"] = all(v + 3 * e < 0.20 for v, e in n["3.1"].values())
    out["4.1"] = all(n["4.1"][s][0] + 3 * n["4.1"][s][1] < limit for s, limit in zip(SPEEDS, (0.10, 0.25, 0.50)))
    at = [n["5.1"][t] for t in ("1000", "3000", "10000")]
    out["5.1"] = all(v - 3 * e > 0.67 for v, e in at)
    out["5.3"] = all(v <= 1.5 and 3 * e <= 0.5 for v, e in at)
    return out


def first_forms(n):
    """Line G: {line: (holds, text)} in the form of baf1549, with the three-error rule of the committed text."""
    say = lambda parts: "; ".join(f"{k} {v:.3f}({e:.3f})" for k, (v, e) in parts.items())       # noqa: E731
    early = {t: n["5.1"][t] for t in ("1000", "10000")}
    return {"2.3 at 0.55 +- 0.11": (all(equal(p, 0.55, 0.11) for p in n["2.3"].values()), say(n["2.3"])),
            "3.1 at 15%": (all(v + 3 * e < 0.15 for v, e in n["3.1"].values()), say(n["3.1"])),
            "5.1 between 1 / 1.5 and 1.5 at 1,000 and 10,000": (all(v - 3 * e >= 1 / 1.5 and v + 3 * e <= 1.5 for v, e in early.values()), say(early)),
            "6.1 at 60%": (all(v - 3 * e >= 0.6 for v, e in n["6.1"].values()), say(n["6.1"])),
            "7.1 with heat bath": (all(equal(p, 1, 0.20) for p in n["7.1"].values()), say(n["7.1"]))}


# ---- seeds and checks
def seeds(store, production=True):
    """Line E: what is wrong."""
    wrong, seen = [], set()
    for name, by in store.runs.items():
        for h, rows in by.items():
            for r in rows:
                if r["seed"] in seen:
                    wrong.append(f"seed twice: {r['seed']}")
                seen.add(r["seed"])
                part = r["seed"].split("/")
                if production and (part[0] != "m9" or (not name.startswith("anneal") and (int(part[3]) % 40 != h or r["place"] != int(part[3])))):
                    wrong.append(f"{r['seed']} starts from {h} at place {r['place']}")
    stand = {}
    for kind in ("pore", "pin", "ghost"):
        for r in (x for rows in store.runs[kind].values() for x in rows):
            stand.setdefault(r["place"], set()).add(tuple(np.round(r["centre"], 12)))
    wrong += [f"pore, pin and ghost of {k} stand at {len(v)} places" for k, v in stand.items() if len(v) != 1]
    return len(seen), wrong


PAIRS = ("recount", "tiles", "doors_sum", "count")                 # two countings of one thing, side by side; of the others the first number counts violations


def checks(store):
    """Line F: (runs, checks judged, failures)."""
    runs, count, bad = 0, 0, []
    for name, by in store.runs.items():
        for r in (x for rows in by.values() for x in rows):
            runs += 1
            for check, v in r["evidence"].items():
                good = all(a == b for a, b in zip(v[::2], v[1::2])) and len(v) % 2 == 0 if check in PAIRS else v[0] == 0
                count += 1
                if check in ("pieces", "closed") and v[1] != v[2] or check == "doors_free" and "doors" in r and v[2] != r["doors"]:
                    good = False                                                     # a piece of the first layout is gone; other doors than at the start
                if not good or r["checks"].get(check) is not True:
                    bad.append(f"{r['seed']} {check} {v}")
            wanted = 1 if name.startswith("walls") else 10                      # nine up to e333931; "closed" came with 20214ce
            if len(r["evidence"]) != wanted or set(r["evidence"]) != set(r["checks"]):
                bad.append(f"{r['seed']} has {len(r['evidence'])} checks")
    return runs, count, bad


# ---- M9's state files
def states(folder, prefix="", before=None, workers=4):
    """M9 keeps from 76d3c58 on, for every run, the tiling at the start and at the end, its doors and the ledger. Three comparisons:
    1. (trial only) the runs of ``before``, made by the head before that, equal these in every field but ``states`` and ``seconds``;
    2. the state files of the runs made again in D and H against the states of the runner's own sampler, array by array, and the checksums that stand in the runs;
    3. beside line H, for every run of the store: the checks counted by g64_checks.py from the file alone, against the numbers that M9's reader stored;
    4. the layout of every run from its file: every tile with its centre within 4 of the seed line is pinned at the start; pinned tiles outside it only in a run with a pin, all of
       them at the obstacle; tiles are missing only in a run with a pore. (Written after two faults of group y, a strip of half the width and a ghost without strip, had passed M9's tests.)"""
    from multiprocessing import Pool
    store, out = Store(folder, prefix), {}
    runs = {r["seed"]: (name, r) for name, by in store.runs.items() for rows in by.values() for r in rows}
    if before:
        old = {r["seed"]: r for by in Store(before, prefix).runs.values() for rows in by.values() for r in rows}
        differ = [f"{seed} {k}" for seed, (_, r) in runs.items() for k in set(r) | set(old.get(seed, {})) if k not in ("seconds", "states") and r.get(k) != old.get(seed, {}).get(k)]
        out["against the head before"] = {"runs": len(runs), "runs there": len(old), "same seeds": runs.keys() == old.keys(), "fields that differ": len(differ), "first": differ[:10]}
        print(out["against the head before"], flush=True)
    folder = Path(folder) / "states"
    with Pool(workers) as pool:
        rows = pool.map(_one_file, [(str(folder / r["states"]["file"]), str(OUT / "states" / f"{seed.replace('/', '_')}.npz"), name, r) for seed, (name, r) in sorted(runs.items())], chunksize=4)
    files, own = {p.name for p in folder.glob("*.npz")}, [r for r in rows if r["own"] is not None]
    out["files"] = {"runs": len(runs), "files": len(files), "without a run": len(files - {r["states"]["file"] for _, r in runs.values()}), "checksum wrong": [r["seed"] for r in rows if r["checksum"]][:10]}
    out["own states"] = {"runs": len(own), "arrays compared": sum(r["arrays"] for r in own), "that differ": sum(len(r["own"]) for r in own), "first": [r["own"] for r in own if r["own"]][:5]}
    bad = [f"{r['seed']} {x}" for r in rows for x in r["numbers that differ"]]
    fail = [f"{r['seed']} {x}" for r in rows for x in r["fail"]]
    out["every run from its file"] = {"runs": len(rows), "checks": sum(r["checks"] for r in rows), "numbers": sum(r["numbers"] for r in rows), "that differ from M9's": len(bad), "checks that fail": len(fail),
                                      "first": (bad + fail)[:10], "pieces": sum(r["pieces"] for r in rows), "largest move of net": max(r["move"] for r in rows)}
    kinds = {}
    for r, (name, _) in ((r, runs[r["seed"]]) for r in rows):
        k = kinds.setdefault("pin" if name.startswith("pin") else "ghost" if name == "ghost" else "walls" if name.startswith("walls") else "pore", {"runs": 0, "strip": [], "outside": [], "missing": []})
        k["runs"] += 1
        for x, y in (("strip", "pinned in the strip"), ("outside", "pinned outside"), ("missing", "missing tiles")):
            k[x] = [min([*k[x], r[y]]), max([*k[x], r[y]])]
    out["strip and obstacle"] = {"runs": len(rows), "wrong": [f"{r['seed']} {x}" for r in rows for x in r["strip"]][:10], "tiles, least and most": kinds}
    for k in ("files", "own states", "every run from its file", "strip and obstacle"):
        print(k, out[k], flush=True)
    return out


def _periods():
    from scripts.m8.common import CELLS
    from src.lattice.long_cells import long_cell
    if not hasattr(_periods, "of"):
        _periods.of = long_cell(*CELLS["w55"]).periods
    return _periods.of


def _one_file(job):
    import g64_checks as H
    path, mine, name, run = job
    start, end, sums = H.from_file(path, run)
    out = {"seed": run["seed"], "checksum": sums != (run["states"]["start"], run["states"]["end"]), "own": None, "arrays": 0}
    if Path(mine).exists():
        out["own"], out["arrays"] = H.same_states(mine, path)
    near, pinned, outside, plane = H.strip(start, _periods())
    out["strip"], pin = [], name.startswith("pin")
    if near - pinned or (len(near) == 0) or bool(len(outside)) != pin:
        out["strip"].append(f"{len(near)} tiles in the strip, {len(near - pinned)} of them not pinned, {len(outside)} pinned outside")
    if pin:                                                        # the obstacle: radius 6, a tile reaches at most one edge length from its centre
        x = outside - np.array(run["centre"]) @ plane
        far = float(np.hypot(*(x - np.round(x @ np.linalg.inv(plane)) @ plane).T).max())
        out["strip"] += [f"pinned tiles {far:.2f} from the centre of the obstacle"] if far > 7 else []
    whole = 9349 - start["n_tiles"]
    if (whole > 0) != (name.startswith(("pore", "doors", "anneal"))):
        out["strip"].append(f"{whole} tiles are missing")
    out |= {"pinned in the strip": len(near), "pinned outside": len(outside), "missing tiles": whole}
    e = H.evidence(start, end)
    if name.startswith("walls"):
        e = {"recount": e["recount"]}
    out["numbers that differ"] = [f"{k}: {e.get(k)} here, {run['evidence'].get(k)} stored" for k in sorted(set(e) | set(run["evidence"])) if e.get(k) != run["evidence"].get(k)]
    out["fail"] = [k for k, good in H.hold(e).items() if not good]
    return out | {"checks": len(e), "numbers": sum(map(len, e.values())), "pieces": e["pieces"][2] if "pieces" in e else 0, "move": e["turnstile"][2] if "turnstile" in e else 0}


# ---- made again
def _again(job):
    """One run of M9's program on this machine; its sampler is looked at from outside when the layout has been made and when the run has ended. A run on walls alone has
    no layout of its own: there the sampler is met when its hot start is read, and every state with a wall when the wall has been cut."""
    import g64_checks as H
    from scripts.m9 import common as C
    from src.sampler.fast.arrival import ArrivalSampler
    C.STARTS = Path(job["hot folder"])
    if hasattr(C, "STATES"):
        C.STATES = OUT / "written_by_m9_here"                         # its own state files of these runs: not used
    spec, layout, load, place = job["spec"], C.layout, C._load, C.place_obstacle
    seen, walls = [], []
    if not C.hot_path(spec["hot"]).exists() and not job["make hot"]:
        raise FileNotFoundError(C.hot_path(spec["hot"]))

    def looked_at(spec):
        got = layout(spec)
        seen[:] = [got[0], H.capture(got[0])]
        return got

    def met(path, s):
        load(path, s)
        seen[:] = [s, H.capture(s)]
        return s

    def cut(*args, **more):
        walls.append(place(*args, **more))
        return walls[-1]
    if spec["what"] == "walls":
        C._load, C.place_obstacle = met, cut
    else:
        C.layout = looked_at
    try:
        run = json.loads(json.dumps(C.carry_out(spec)))
    finally:
        C.layout, C._load, C.place_obstacle = layout, load, place
    sampler, start = seen
    end = H.capture(sampler)
    H.keep(OUT / "states" / f"{spec['seed'].replace('/', '_')}.npz", start, end)
    if spec["what"] != "walls":
        return run | {"by another hand": H.evidence(start, end)}
    return run | {"by another hand": {"recount": H.evidence(end, end)["recount"]}, "walls by another hand": [H.classes(H.capture(ArrivalSampler(state, 0.0, seed="H"))) for state, _ in walls]}


def drawn(folder, hot, prefix, P):
    """Two runs on walls alone and two long anneals, of different conditions, drawn by the system's random numbers when M9's store is there, and kept."""
    path = OUT / f"{prefix}drawn.json"
    if not path.exists():
        pick, out = random.SystemRandom(), []
        for part, kind in (("a", "walls"), ("d", "anneal")):
            of = P.conditions(part)
            out += [(part, name, pick.choice(of[name])["seed"]) for name in sorted(pick.sample(sorted(of), 2))]
        path.write_text(json.dumps(out))
    return json.loads(path.read_text())


def remake(folder, hot, workers, prefix=""):
    """Line D: every stored field equal. Line H: the ten checks counted by g64_checks.py from the states of these runs hold, and their numbers are those that M9 stored."""
    import g64_checks as H
    from scripts.m9 import parts as P
    P.DRY = bool(prefix)
    store, out = Store(folder, prefix), {}
    jobs = {name: P.conditions(part)[name] for part, name in (("c", "pore"), ("c", "pin"), ("b", "doors_r6_v0.3"))}
    jobs |= {name: [s for s in P.conditions(part)[name] if s["seed"] == seed] for part, name, seed in drawn(folder, hot, prefix, P)}
    for name, specs in jobs.items():
        theirs = {r["seed"]: r for rows in store.runs[name].values() for r in rows}
        rows = T.run_all(_again, [{"seed": s["seed"], "spec": s, "hot folder": str(hot), "make hot": bool(prefix)} for s in specs], OUT / f"{prefix}{name}.jsonl", workers)
        own, walls = {r["seed"]: r.pop("by another hand") for r in rows}, {r["seed"]: r.pop("walls by another hand", None) for r in rows}
        differ = [f"{r['seed']} {k}" for r in rows for k in set(r) | set(theirs[r["seed"]]) if k != "seconds" and (k in r or k != "place") and r.get(k) != theirs[r["seed"]].get(k)]
        broken = [f"{seed} {k} {e[k]}" for seed, e in own.items() for k, good in H.hold(e).items() if not good]
        others = [f"{seed} {k}: {e.get(k)} here, {theirs[seed]['evidence'].get(k)} stored" for seed, e in own.items() for k in sorted(set(e) | set(theirs[seed]["evidence"]))
                  if e.get(k) != theirs[seed]["evidence"].get(k)]
        others += [f"{seed} wall {k}: {w} here, {t['classes']} stored" for seed, ws in walls.items() if ws is not None
                   for k, (w, t) in enumerate(zip(ws, theirs[seed]["walls"], strict=True)) if w != t["classes"]]
        largest = {k: max(e[k][0] if k in ("still", "doors_free", "pieces", "closed", "floor") else e[k][-1] for e in own.values() if k in e) for k in next(iter(own.values()))}
        out[name] = {"runs": len(rows), "of": sum(len(x) for x in store.runs[name].values()), "count": len(differ), "differences": differ[:20], "checks": sum(map(len, own.values())),
                     "numbers": sum(len(v) for e in own.values() for v in e.values()), "checks that fail": broken[:20], "failing": len(broken),
                     "numbers that differ from M9's": others[:20], "differing": len(others), "largest": largest, "walls": sum(len(w or ()) for w in walls.values()),
                     "passages at doors": sum(e["doors_sum"][0] + e["doors_sum"][2] for e in own.values() if "doors_sum" in e), "pieces": sum(e["pieces"][2] for e in own.values() if "pieces" in e)}
        print(name, out[name], flush=True)
    return out


def compare(n, theirs, v):
    """{line: (largest relative difference of the values, of the errors, both verdicts)} against M9's file."""
    same_name = lambda k: k.replace(" - ", " minus ").replace("(\'", "('")                       # noqa: E731
    out = {}
    for line, parts in n.items():
        if line not in theirs or line == "forms":
            continue
        other, rel = theirs[line], (lambda a, b: 0.0 if a == b else abs(a - b) / max(abs(a), abs(b)))
        names = {"2.4": {"beta 0 / beta 2": "beta 0 over beta 2"}, "2.5": {"pore": "pore_fit", "pin": "pin_fit"}, "2.6": {"class M, pore - ghost": "pore minus ghost"},
                 "3.3": {"pore / long anneal": "pore over anneal_30000"}, "6.1": {"3": "pore_r3", "6": "pore", "10": "pore_r10"}, "7.2": {"heat bath": "pore_heatbath"},
                 "4.3": {f"{s}, {r}": (s if r == "both" else f"doors_r{r}_{s}") for s in SPEEDS for r in ("6", "10", "both")}}.get(line, {})
        mine = {names.get(k, same_name(k)): x for k, x in parts.items()}
        shared = [k for k in other if k in mine]
        if len(shared) != len(other):
            raise SystemExit(f"{line}: M9's file has {list(other)}, the runner's {list(mine)}")
        out[line] = (max(rel(mine[k][0], other[k][0]) for k in shared), max(rel(mine[k][1], other[k][1]) for k in shared), v[line], all(theirs["verdicts"][line].values()))
    return out


def table(n):
    for line, parts in n.items():
        for k, (v, e) in parts.items():
            print(f"  {line:10s} {k:28s} {v:9.4f} ({e:.4f})")


def close(folder, prefix=""):
    g, store = Gate("G64" + ("_dry" if prefix else ""), "M9's record counted again: strength, another program, another machine, seeds, checks, first forms"), Store(folder, prefix)
    n, theirs = own(store), T.ROOT / "docs" / "m9" / "logs" / f"results{'_dry' if prefix else ''}.json"
    v = verdicts(n)
    table(n)
    for line, (target, band) in BANDS.items():
        parts = n[line]
        g.line(f"A {line}: three errors within {band}", all(3 * e <= band for _, e in parts.values()),
               f"target {target}: " + "; ".join(f"{k} {x:.3f}, three errors {3 * e:.3f}" for k, (x, e) in parts.items()) + f"; the whole line {'holds' if v[line] else 'FAILS'} by the runner's program")
    g.line("B 6.1 above 0.6 with three errors taken off", all(x - 3 * e >= 0.6 for x, e in n["6.1"].values()),
           "; ".join(f"radius {k}: {x:.3f}({e:.3f}), less three errors {x - 3 * e:.3f}" for k, (x, e) in n["6.1"].items()) + f"; M9's own form (above 0.5) {'holds' if v['6.1'] else 'FAILS'}")
    if not theirs.exists():
        g.unjudged("C 3.2, 4.1, 5.1 against M9's numbers", f"no {theirs.name}; the runner's verdicts: " + ", ".join(f"{k} {'pass' if v[k] else 'fail'}" for k in ("3.2", "4.1", "5.1")))
    else:
        c = compare(n, json.loads(theirs.read_text()), v)
        say = lambda k: f"{k}: values {c[k][0]:.1e}, errors {c[k][1]:.1e}, verdicts {'pass' if c[k][2] else 'fail'} and {'pass' if c[k][3] else 'fail'}"   # noqa: E731
        good = lambda k: c[k][0] <= 1e-9 and c[k][1] <= 0.01 and c[k][2] == c[k][3]                                                                      # noqa: E731
        g.line("C 3.2, 4.1, 5.1 against M9's numbers", all(good(k) for k in ("3.2", "4.1", "5.1")), "largest relative differences; " + "; ".join(say(k) for k in ("3.2", "4.1", "5.1")))
        for k in c:
            print("  beside", say(k), "" if good(k) else "   DIFFERENT")
        for k in ("2.5", "4.2"):
            again = compare({k: n[f"{k} M9's recipe"]}, json.loads(theirs.read_text()), verdicts(n | {k: n[f"{k} M9's recipe"]}))[k]
            print(f"  beside {k} with M9's recipe for the error: values {again[0]:.1e}, errors {again[1]:.1e}, verdicts {'pass' if again[2] else 'fail'} and {'pass' if again[3] else 'fail'}")
    made = OUT / f"{prefix}remake.json"
    if made.exists():
        d = json.loads(made.read_text())
        kinds = {k: ("walls" if k.startswith("walls") else "anneal" if k.startswith("anneal") else "whole") for k in d}
        whole = [k for k in d if kinds[k] == "whole"]
        g.line("D three conditions made again", len(whole) == 3 and all(d[k]["count"] == 0 and d[k]["runs"] == d[k]["of"] for k in whole),
               f"{sum(d[k]['runs'] for k in whole)} runs, {sum(d[k]['count'] for k in whole)} fields differ")
        fine = all(x["failing"] == x["differing"] == x["count"] == 0 and x["checks"] == (1 if kinds[k] == "walls" else 10) * x["runs"] for k, x in d.items())
        g.line("H the checks of these runs, of two runs on walls alone and of two long anneals by another hand", fine and sorted(kinds.values()) == ["anneal"] * 2 + ["walls"] * 2 + ["whole"] * 3,
               "; ".join(f"{k}: {x['runs']} runs, {x['checks']} checks, {x['failing']} fail, {x['numbers']} numbers, {x['differing']} differ from M9's"
                         + (f", {x['walls']} walls with their least numbers and ends" if x["walls"] else f", {x['pieces']} pieces, {x['passages at doors']} passages at doors, largest move of net "
                            f"{x['largest']['turnstile']}") for k, x in d.items())
               + "".join(f"; {x[w][:3]}" for x in d.values() for w in ("checks that fail", "numbers that differ from M9's") if x[w]))
    else:
        g.unjudged("D three conditions made again", "not run yet")
        g.unjudged("H the checks of these runs, of two runs on walls alone and of two long anneals by another hand", "not run yet")
    total, wrong = seeds(store, not prefix)
    g.line("E seeds, hot starts, places", not wrong, f"{total} run seeds, all different; wrong: {wrong[:5] or 'none'}")
    runs, count, bad = checks(store)
    g.line("F the ten checks", not bad, f"{runs} runs, {count} checks judged from their numbers, failures: {bad[:5] or 'none'}")
    for name, (good, text) in first_forms(n).items():
        g.line(f"G {name}", good, text)
    g.close()


if __name__ == "__main__":
    what, place = sys.argv[1], Path(sys.argv[2])
    OUT.mkdir(parents=True, exist_ok=True)
    if what == "own":
        prefix = sys.argv[3] if len(sys.argv) > 3 else ""
        s = Store(place, prefix)
        numbers = own(s)
        table(numbers)
        print(verdicts(numbers))
        print({k: a for k, (a, _) in first_forms(numbers).items()})
        print("seeds", seeds(s, not prefix), "checks", checks(s))
        (OUT / f"{prefix}own.json").write_text(json.dumps(numbers, indent=1))
    elif what == "remake":
        prefix = sys.argv[5] if len(sys.argv) > 5 else ""
        (OUT / f"{prefix}remake.json").write_text(json.dumps(remake(place, Path(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 4, prefix), indent=1))
    elif what == "states":
        prefix = sys.argv[3] if len(sys.argv) > 3 else ""
        (OUT / f"{prefix}states.json").write_text(json.dumps(states(place, prefix, *sys.argv[4:5]), indent=1))
    else:
        close(place, *sys.argv[3:4])
