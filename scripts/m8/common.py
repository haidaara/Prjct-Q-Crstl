"""Helpers shared by the M8 scripts: cells, hot starts, one run from a plain description, store.

A run starts from a *hot start*: the ideal tiling of a long cell with a pinned strip of half
width ``STRIP`` round the seed line, after ``HOT[cell]`` sweeps at infinite temperature. Hot
start number k of a cell is the same for every condition, so conditions are compared on the
same starts. Then one of three histories follows:

  front     two mirror fronts of speed v and ramp width w run outward from the seed strip and
            meet at half the height of the cell (kernel_front.c);
  uniform   the matched control: the whole cell cooled over theta = w / v sweeps;
  quench    the whole cell cold at once (theta = 0).

Fronts and controls end at the same total time, are held for ``HOLD`` sweeps at the cold
temperature and then settle for ``SETTLE`` sweeps at zero temperature.

*Distance behind the front* is D = Y - y with Y the cold end of the ramp and y the distance
from the seed line; *time since the front passed* is D / v. For the two controls the time is
counted from the end of the cooling. Mismatches are read in bins of D one edge length wide,
the first ``MARGIN`` edge lengths next to the pinned strip left out.

A run is described by a dict of plain values (``spec``). Finished runs are kept in
``data/m8/runs/<condition>.jsonl`` (not in git), one line per run, so that a script stopped by
a restart goes on where it was. Seeds: "m8/<part>/<condition>/<number>" for the run and
"m8/hot/<cell>/<number>" for the hot start; pilot runs carry "pilot" in place of the part.
"""
import json
import math
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.lattice.long_cells import long_cell  # noqa: E402
from src.lattice.state import E_PAR  # noqa: E402
from src.measures import ribbons as R  # noqa: E402
from src.sampler.fast.front import FrontSampler, flat, moving_front, uniform_ramp  # noqa: E402

DATA = ROOT / "data" / "m8"
RUNS = DATA / "runs"
STARTS = DATA / "hot"
LOGS = ROOT / "docs" / "m8" / "logs"
STORE_PREFIX = ""

CELLS = {"w34": ((13, 8), (55, 34)), "w55": ((21, 13), (55, 34)),
         "w89": ((34, 21), (55, 34)), "w145": ((55, 34), (55, 34))}
STRIP = 4.0               # half width of the pinned strip
MARGIN = 3.0              # mismatches closer than this to the strip are left out
HOT = 72000               # sweeps at infinite temperature: five times the slowest time (exit test, Sec. 1)
HOLD = 1000               # sweeps at the cold temperature after the fronts have met
SETTLE = 300              # sweeps at zero temperature after that
ROW = 5.0                 # width of the rows of the drift profile
HALFWAY = 36              # edge lengths from the strip at which the charges are read
WAVES = ((1, 0), (2, 0), (3, 0), (0, 1), (0, 2), (0, 3), (0, 4))

_BUILT = {}


def _steps():
    """Drift along e_a of a walk that crosses the tile (a, b) from its back rung to its front rung."""
    e = np.array(E_PAR)
    ahead = e[:, None, 0] * e[None, :, 1] - e[:, None, 1] * e[None, :, 0] > 0
    return np.where(ahead, 1.0, -1.0) * (e @ e.T)


_STEP = _steps()


class Cell:
    """The ideal tiling of a long cell with its pinned strip, and what never changes in it."""

    def __init__(self, name):
        self.name = name
        self.state = long_cell(*CELLS[name])
        probe = FrontSampler(self.state, 0.0, seed="probe", seed_strip=STRIP)
        self.n, self.height, self.breadth = probe.n, probe.height, probe.breadth
        self.travel = int(math.floor(self.height / 2 - STRIP))     # whole edge lengths a front runs
        self.energy = probe.energy
        self.held = probe.coord[probe.frozen == 1].copy()
        self.density = probe.n_tiles / probe.area                  # tiles per unit area
        table = R.ribbons(probe.faces(), probe.periods, probe.index_offset)
        self.invariants = R.invariants(table)
        self.bound = R.lower_bound(table)
        self.nets = sorted(r.net for r in table)
        self.rows = int(math.floor((self.height / 2 - STRIP) / ROW))
        self.reference = self.row_means(probe)

    def row_means(self, f):
        """Mean of h~ (perpendicular place, strain of the cell taken out) over rows of width
        ROW, on both sides of the strip, minus its mean over the pinned strip. Shape (2, rows, 2)."""
        h = f.perp()
        s = f.signed_across()
        h = h - h[f.frozen == 1].mean(axis=0)
        out = np.zeros((2, self.rows, 2))
        for side, y in enumerate((s, -s)):
            k = np.floor((y - STRIP) / ROW).astype(int)
            for r in range(self.rows):
                out[side, r] = h[k == r].mean(axis=0)
        return out

    def drift(self, f):
        """The same minus its value in the ideal tiling: how far each row has moved, in
        perpendicular space, from the place the seed asks for."""
        return self.row_means(f) - self.reference


def cell(name):
    if name not in _BUILT:
        _BUILT[name] = Cell(name)
    return _BUILT[name]


def hot_seed(name, k):
    return f"m8/hot/{name}/{k}"


def make_hot_start(job):
    """Hot start k of a cell, kept in data/m8/hot. ``k`` may be a text for pilot runs."""
    name, k = job
    path = STARTS / f"{name}-{str(k).replace('/', '_')}.npz"
    if not path.exists():
        STARTS.mkdir(parents=True, exist_ok=True)
        c = cell(name)
        f = FrontSampler(c.state, 0.0, seed=hot_seed(name, k), seed_strip=STRIP)
        f.run(HOT)
        f.verify()
        temp = path.with_suffix(f".{os.getpid()}.tmp.npz")
        np.savez_compressed(temp, nb=f.nb, idx=f.idx, coord=f.coord)
        os.replace(temp, path)
    return path


def hot_starts(jobs, workers=4):
    with Pool(workers) as pool:
        pool.map(make_hot_start, jobs, chunksize=1)


def load_hot(name, k, seed, rule="metropolis"):
    """A sampler standing in hot start k, with streams of its own."""
    f = FrontSampler(cell(name).state, 0.0, seed=seed, seed_strip=STRIP, rule=rule)
    with np.load(make_hot_start((name, k))) as z:
        f.nb[:], f.idx[:], f.coord[:] = z["nb"], z["idx"], z["coord"]
    f.energy = int(f._lib.qc_total_energy(f.n, f.nb, f.idx))
    return f


def one_run(spec):
    """Carry out one run. spec keys: cell, hot (number of the hot start), seed (text), kind,
    v, w, cold (beta of the cold side), rule. The controls take v and w of the front they are
    matched to: theta = w / v, and v turns times into distances."""
    t0 = time.time()
    c = cell(spec["cell"])
    f = load_hot(spec["cell"], spec["hot"], spec["seed"], spec.get("rule", "metropolis"))
    v, w, cold, kind = float(spec["v"]), float(spec["w"]), float(spec["cold"]), spec["kind"]
    out = {"seed": spec["seed"], "hot": spec["hot"], "hot_energy": f.energy}
    edge = STRIP + MARGIN
    f.begin()
    if kind == "front":
        # at time 0 the hot end of the ramp touches the strip; the cold end is at Y
        profile = moving_front(cold, v, w, start=STRIP - w)
        at = lambda y_front: (y_front - (STRIP - w)) / v      # noqa: E731
        behind = []
        for j in range(1, c.travel + 1):
            y_front = STRIP + j
            f.run_to(at(y_front), profile)
            y = f.mismatches_across()
            d = y_front - y[y > edge]
            behind.append(np.bincount(np.floor(d[d >= 0]).astype(int), minlength=1).tolist())
            if j == HALFWAY:
                out["charges"] = charges(f)
        out["behind"] = behind          # behind[j-1][k]: mismatches with k <= D < k+1 at Y = STRIP + j
        end = at(c.height / 2)
    else:
        theta = w / v if kind == "uniform" else 0.0
        profile = uniform_ramp(cold, theta)
        inside = []
        for j in range(c.travel):
            f.run_to(theta + (j + 0.5) / v, profile)
            y = f.mismatches_across()
            inside.append(int((y > edge).sum()))
            if j == HALFWAY // 2:
                out["charges"] = charges(f)
        out["inside"] = inside          # inside[k]: mismatches in the whole free part at time (k + 1/2) / v
        end = theta + (c.height / 2 - STRIP) / v
    f.run_to(end, profile)
    out["end"] = reading(c, f)
    f.run_profile(HOLD * f.n, flat(cold))
    out["held"] = reading(c, f)
    f.run_profile(SETTLE * f.n, flat(math.inf))
    out["settled"] = reading(c, f)
    table = R.ribbons(f.faces(), f.periods, f.index_offset)
    out["checks"] = {"recount": f.verify() == f.energy,
                     "ribbon_count": sum(r.plus + r.minus for r in table) == f.energy,
                     "invariants": R.invariants(table) == c.invariants,
                     "nets": sorted(r.net for r in table) == c.nets,
                     "strip": bool(np.array_equal(f.coord[f.frozen == 1], c.held)),
                     "bound": f.energy >= c.bound,
                     "tiles": len(f.tiles()) == f.n_tiles}
    out["pairs"] = int(sum(min(r.plus, r.minus) for r in table))
    out["singles"] = int(sum(abs(r.net) for r in table))
    out["sweeps"] = f.sweeps
    out["seconds"] = round(time.time() - t0, 2)
    return out


def charges(f):
    """Mismatches as charges of their ribbons (M7: side +1 or -1, conserved per ribbon), in the
    region between the strip and HALFWAY edge lengths from it. Every ribbon is cut where it
    leaves the region; a piece with sides that do not cancel has its partners outside. Per
    family: mismatches in the region, and the sum over pieces of |sum of sides| (unpaired).

    ``pieces`` compares each cut piece with its drift x along its own edges between the two
    cut rungs (research note, Section 6): number of pieces, sum of x^2, sum of net^2, sum of
    net * x, the mismatches that the drift makes unavoidable (the least whole number not below
    2 |x| / sqrt 5 - 1), and the largest |net + 2 x / sqrt 5|, which cannot pass 1."""
    count, unpaired = [0] * 5, [0] * 5
    nets, drifts = [], []
    faces = f.faces()
    for r in R.ribbons(faces, f.periods, f.index_offset):
        a = r.family
        y = f.across(np.array([low for low, _ in r.rungs], dtype=float) + 0.5 * np.eye(5)[a])
        side = np.zeros(len(y), dtype=int)
        for k, q in r.mismatches:
            side[k] = q
        inside = y <= STRIP + HALFWAY
        step = np.array([_STEP[a][j if i == a else i] for _, i, j in (faces[t] for t in r.tiles)])
        whole = bool(inside.all())
        if not whole:                             # start the walk where the ribbon is outside
            turn = -int(np.argmin(inside))
            inside, side, step = np.roll(inside, turn), np.roll(side, turn), np.roll(step, turn)
        count[a] += int(np.abs(side[inside]).sum())
        if whole:
            unpaired[a] += abs(int(side.sum()))
            continue
        # rung k stands behind tile k; a piece lies between the outside rungs p and q
        x = np.concatenate([[0.0], np.cumsum(step[1:]), [step[1:].sum() + step[0]]])
        charge = np.concatenate([[0], np.cumsum(side[1:]), [side[1:].sum()]])
        outside = np.append(np.flatnonzero(~inside), len(inside))
        for p, q in zip(outside[:-1], outside[1:]):
            if q - p > 1:
                nets.append(int(charge[q - 1] - charge[p]))
                drifts.append(float(x[q] - x[p]))
                unpaired[a] += abs(nets[-1])
    net, x = np.array(nets), np.array(drifts)
    forced = np.maximum(0, np.ceil(2 / math.sqrt(5) * np.abs(x) - 1 - 1e-9))
    return {"count": count, "unpaired": unpaired,
            "pieces": {"n": len(net), "x2": float(x @ x), "net2": int(net @ net), "net_x": float(net @ x),
                       "forced": int(forced.sum()), "worst": float(np.abs(net + 2 / math.sqrt(5) * x).max())}}


def reading(c, f):
    """Energy, mismatches by distance from the seed line (unit bins), drift of the rows and
    the long waves of the whole cell."""
    y = f.mismatches_across()
    qs = [m1 * f._recip[0] + m2 * f._recip[1] for m1, m2 in WAVES]
    return {"E": f.energy,
            "by_y": np.bincount(np.floor(y).astype(int), minlength=int(c.height / 2) + 1).tolist(),
            "drift": np.round(c.drift(f), 5).tolist(),
            "waves": [float(p) for p in f.surface_powers(qs)]}


def run_condition(condition, specs, workers=4, runner=one_run):
    RUNS.mkdir(parents=True, exist_ok=True)
    path = RUNS / f"{STORE_PREFIX}{condition}.jsonl"
    done = {}
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                r = json.loads(line)
                done[r["seed"]] = r
            except json.JSONDecodeError:
                pass
    todo = [s for s in specs if s["seed"] not in done]
    if todo:
        hot_starts(sorted({(s["cell"], s["hot"]) for s in todo}, key=str), workers)
        with open(path, "a") as out, Pool(workers) as pool:
            for r in pool.imap_unordered(runner, todo, chunksize=1):
                done[r["seed"]] = r
                out.write(json.dumps(r) + "\n")
                out.flush()
    return [done[s["seed"]] for s in specs]


def e_inf(beta):
    """Equilibrium mismatches per tile (Tang and Jaric Eq. 6.11, met by M5)."""
    return (2 * beta - 1.3838) * math.exp(-2 * beta) + (2 * beta + 2.1820) * math.exp(-4 * beta)
