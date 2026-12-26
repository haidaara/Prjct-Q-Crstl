"""Shared by the gates of M8 (G51 to G56): densities and errors written from Section 2.1 of docs/m8/exit-test.md, the
production runner of M8 (scripts/m8/common.py) pointed at hot starts and geometries of the gates, and stores.

Densities are mismatches per 1,000 tiles. For a front, bin k holds k <= D < k + 1, D = Y - y; it counts at a reading only
if it lies wholly at y >= ``edge`` (7 = strip 4 + 3). A zone is the mean over its bins of the mean over the readings
(``pooled=True``: all counts of the zone over all its tiles; the two differ only where bins are left out near the strip).
For a control, the whole free part (edge < y <= H / 2) at reading k stands for bin k.
"""
import importlib.util
import json
import math
import sys
from collections import namedtuple
from pathlib import Path

import numpy as np
from scipy import stats

from common import ROOT

STORE = ROOT / "data" / "gates" / "m8"
M8_STORE = Path("/mnt/project-files/m8/store/")
NEAR, MID, FAR = (0, 10), (10, 30), (30, 55)
RUNS = 40

Geometry = namedtuple("Geometry", "height breadth per_area edge")


# --------------------------------------------------------------------------------- the runner of M8
def production(hot=None, strip=None, cells=None):
    """scripts/m8/common.py as a module of its own name (gates/common.py has the short one). ``hot(name, k)`` gives the
    path of a hot start that exists; without it the module makes its own, as in production. ``strip``, ``cells``: another
    half width of the pinned strip, further cells."""
    spec = importlib.util.spec_from_file_location("m8_common", ROOT / "scripts" / "m8" / "common.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["m8_common"] = module
    spec.loader.exec_module(module)
    if strip is not None:
        module.STRIP = float(strip)
    if cells:
        module.CELLS.update(cells)
    if hot is not None:
        def ready(job):
            path = hot(*job)
            if not path.exists():
                raise FileNotFoundError(path)
            return path
        module.make_hot_start = ready
    return module


def geometry(module, name="w55"):
    c = module.cell(name)
    return Geometry(c.height, c.breadth, c.density, module.STRIP + module.MARGIN)


def run_all(work, jobs, path, workers, progress=True):
    """``work(job)`` for every job (a dict with a "seed"), one JSON line each in ``path``; jobs already there are kept."""
    from multiprocessing import Pool
    path.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                r = json.loads(line)
                done[r["seed"]] = r
            except json.JSONDecodeError:
                pass
    todo = [j for j in jobs if j["seed"] not in done]
    if todo:
        with open(path, "a") as out, Pool(workers) as pool:
            for r in pool.imap_unordered(work, todo, chunksize=1):
                done[r["seed"]] = r
                out.write(json.dumps(r) + "\n")
                out.flush()
                if progress:
                    print(r["seed"], r.get("seconds", ""), flush=True)
    return [done[j["seed"]] for j in jobs]


def stored(condition, folder=M8_STORE):
    """The rows of one condition of M8's store, in the order of their hot starts."""
    found = sorted(Path(str(folder) + "/").rglob(f"{condition}.jsonl"))
    if len(found) != 1:
        raise FileNotFoundError(f"{condition}: {found}")
    rows = {}
    for line in found[0].read_text().splitlines():
        r = json.loads(line)
        rows[r["seed"]] = r
    return sorted(rows.values(), key=lambda r: r["hot"])


# --------------------------------------------------------------------------------- densities
def tiles_in(g, width):
    """Thousands of tiles in a band ``width`` wide on both sides of the seed line."""
    return 2 * g.breadth * width * g.per_area / 1000


def front_table(row, g, first=30, last=68, strip=4):
    """Counts and exposure, both (readings, bins), of one front run: readings Y = first .. last, whole numbers."""
    ys = range(first, last + 1)
    counts = np.zeros((len(ys), last + 1))
    for i, y in enumerate(ys):
        b = row["behind"][y - int(strip) - 1]
        counts[i, :len(b)] = b[:last + 1]
    k = np.arange(last + 1)
    use = np.array([y - k - 1 >= g.edge for y in ys])
    return np.where(use, counts, 0.0), use * tiles_in(g, 1.0)


def front_zone(row, g, zone, pooled=False, **readings):
    counts, tiles = front_table(row, g, **readings)
    counts, tiles = counts[:, zone[0]:zone[1]], tiles[:, zone[0]:zone[1]]
    if pooled:
        return counts.sum() / tiles.sum()
    seen = tiles.sum(axis=0) > 0
    return float((counts.sum(axis=0)[seen] / tiles.sum(axis=0)[seen]).mean())


def control_zone(row, g, zone):
    return float(np.mean(row["inside"][zone[0]:zone[1]])) / tiles_in(g, g.height / 2 - g.edge)


def drift2(drift, rows):
    """Mean square drift of some rows, over both sides of the strip."""
    d = np.asarray(drift)[:, rows, :]
    return float((d ** 2).sum(axis=-1).mean())


ROWS_34_49, ROWS_OUTER = slice(6, 9), slice(9, 12)      # rows of 5 edge lengths from the strip (4) on; 12 on w55


# --------------------------------------------------------------------------------- errors
def mean_error(x):
    x = np.asarray(x, float)
    return float(x.mean()), float(x.std(ddof=1) / math.sqrt(len(x)))


def paired_ratio(a, b):
    """mean(a) / mean(b) with its jackknife error over the pairs."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = len(a)
    parts = (a.sum() - a) / (b.sum() - b)
    return float(a.mean() / b.mean()), float(math.sqrt((n - 1) / n * ((parts - parts.mean()) ** 2).sum()))


def free_ratio(a, b):
    """mean(a) / mean(b) of independent samples."""
    (x, dx), (y, dy) = mean_error(a), mean_error(b)
    return x / y, abs(x / y) * math.hypot(dx / x, dy / y)


def within(ratio, error, room):
    """"within room of 1 beyond three standard errors"."""
    return abs(ratio - 1) - 3 * error <= room


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.std() == 0 and b.std() == 0:
        return 1.0 if a.mean() == b.mean() else 0.0
    return float(stats.ttest_ind(a, b, equal_var=False).pvalue)
