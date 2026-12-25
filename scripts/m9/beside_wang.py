"""M9 beside Wang et al., Phys. Rev. Lett. 135, 166203 (2025): the two measures of the master plan that the exit test does not take.
Looked at after the exit test; decides nothing.

  python scripts/m9/beside_wang.py       log docs/m9/logs/beside_wang.log, numbers beside_wang.json

*Order*: the map of local positional order of M7 (``src/measures/local_order.py``, after their supplement 2.6): ten Bragg peaks, transformed back on the
vertices with a Gaussian window of 3 edge lengths; 1 is perfect. *Strain*: mean gradient of the perpendicular coordinate over the tiles within 5 edge lengths
of a place (M2), minus that of the cell, as a norm. Both are read on circles round the obstacle, in bins of 4 degrees as theirs; angle 0 points away from the
seed, where the arms of the front meet.

Production stored the first and the last tiling of a run only. To follow both in time, the runs of ``pore`` and ``ghost`` are carried out again from their own seeds
up to the same end. No new random numbers: the energy at every reading and the SHA-256 of the last tiling must be those of the store, else the script stops.
For the other sizes, speeds and histories the stored last tilings are read.
"""
import hashlib
import json
import math
import os
import sys
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")            # four processes already use the four cores
import numpy as np  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.m9 import common as C  # noqa: E402
from scripts.m9 import exit_test as X  # noqa: E402
from scripts.m9 import parts as P  # noqa: E402
from src.lattice import obstacles as O  # noqa: E402
from src.measures import perp  # noqa: E402
from src.measures.local_order import penrose_peaks  # noqa: E402

ANGLES = np.arange(-180, 180, 4) + 2.0                        # middles of the bins, degrees from the meeting line
OFF = (4.0, 8.0, 12.0, 16.0, 20.0)                            # distances from the wall
WIDTH, DISC = 3.0, 5.0
PEAKS = penrose_peaks(C.BASE)
CELL_STRAIN = np.array(perp.strain_from_periods(C.BASE.periods))
FAMILY = [d // 2 if d % 2 == 0 else (d - 5) % 10 // 2 for d in range(10)]
STEP = np.array([(1 if d % 2 == 0 else -1) * O._E[FAMILY[d]] for d in range(10)])      # the edge that leaves in direction d


def places(shape):
    """Points (angle, distance) round the obstacle, in the plane."""
    a = np.radians(ANGLES)[:, None]
    r = shape[3] + np.array(OFF)
    middle = np.array(O.shape_centre(shape, C.BASE.periods))
    return middle + (r * np.cos(a))[..., None] * C.E_ACROSS + (r * np.sin(a))[..., None] * C.E_ALONG


def within(points, at, radius):
    """For each place the points nearer than ``radius`` in the periodic cell. The cell is oblique, so the neighbouring images are laid out."""
    periods, middle = np.array(C.BASE.periods, float) @ O._E, at.mean(axis=0)
    first = O.wrap(points - middle, C.BASE.periods)
    images = np.concatenate([first + a * periods[0] + b * periods[1] for a in (-1, 0, 1) for b in (-1, 0, 1)])
    name = np.tile(np.arange(len(points)), 9)
    reach = np.hypot(*(at - middle).T).max() + radius
    keep = np.hypot(*images.T) <= reach + 1e-9
    images, name = images[keep], name[keep]
    return [name[k] for k in cKDTree(images).query_ball_point(at - middle, radius)]


def order(tiling, at):
    pos = tiling["coord"].astype(float) @ O._E
    phase = np.exp(1j * (pos @ PEAKS.T))
    out = np.empty(len(at))
    for k, (x, near) in enumerate(zip(at, within(pos, at, 5 * WIDTH))):
        d = O.wrap(pos[near] - x, C.BASE.periods)
        g = np.exp(-(d * d).sum(axis=1) / (2 * WIDTH ** 2))
        out[k] = np.abs(g @ phase[near]).mean() / g.sum()
    return out


def corners(tiling):
    """Every corner of every tile: (centre of the tile, its gradient, a quarter of its area)."""
    pos = tiling["coord"].astype(float) @ O._E
    centre, slope, area = [], [], []
    for d in range(10):
        for turn in range(1, 5):                              # the next edge, 36 to 144 degrees on
            e = (d + turn) % 10
            between = sum(1 << ((d + k) % 10) for k in range(1, turn))
            here = ((tiling["sect"] >> d) & 1 == 1) & ((tiling["edges"] >> e) & 1 == 1) & (tiling["edges"] & between == 0)
            if here.any():
                i, j = sorted((FAMILY[d], FAMILY[e]))
                centre.append(pos[here] + (STEP[d] + STEP[e]) / 2)
                slope.append(np.tile(np.array(perp.tile_gradient(i, j)), (here.sum(), 1, 1)))
                area.append(np.full(here.sum(), perp.tile_area(i, j) / 4))
    return np.concatenate(centre), np.concatenate(slope), np.concatenate(area)


def strain(tiling, at):
    centre, slope, area = corners(tiling)
    out = np.empty(len(at))
    for k, near in enumerate(within(centre, at, DISC)):
        out[k] = np.linalg.norm((slope[near] * area[near, None, None]).sum(axis=0) / area[near].sum() - CELL_STRAIN)
    return out


def read(tiling, shape):
    at = places(shape)
    flat = at.reshape(-1, 2)
    return np.stack([order(tiling, flat).reshape(at.shape[:2]), strain(tiling, flat).reshape(at.shape[:2])])


def replay(job):
    """The run once more, with a reading of the whole tiling at each time of the hold."""
    spec, stored = job
    s, shape, names = C.layout(spec)
    out = [read(C.state_of(s), shape)]
    C.cool(s, spec)
    s.set_beta(spec["cold"])
    reader = C.Reader(s, shape, names)
    for a, b, want in zip((0, *C.HOLD), C.HOLD, stored["hold"]):
        s.advance((b - a) * s.n)
        if s.energy != want["E"]:
            raise AssertionError(f"{spec['seed']} at {b}: {s.energy} instead of {want['E']}.")
        out.append(read(C.state_of(s), shape))
        snap = s.snapshot()                                   # the copy that settles uses random numbers, as in production
        s.set_beta(math.inf)
        s.advance(C.SETTLE * s.n)
        if s.energy - reader.frozen_edges != want["settled"]:
            raise AssertionError(f"{spec['seed']} at {b}, settled.")
        s.restore(snap)
    if hashlib.sha256(b"".join(v.tobytes() for v in C.state_of(s).values())).hexdigest() != stored["states"]["end"]:
        raise AssertionError(f"{spec['seed']}: another last tiling.")
    return np.stack(out)                                      # times x (order, strain) x angles x distances


def last(job):
    spec, stored = job
    with np.load(C.STATES / stored["states"]["file"]) as z:
        tiling = {k: z[f"end_{k}"] for k in ("coord", "sect", "edges")}
    return read(tiling, (spec["form"][0], *stored["centre"], *spec["form"][1:]))


def beside(job):
    """The ghost's last tiling read on the circles of another radius."""
    spec, stored, radius = job
    return last(({**spec, "form": ("disc", radius)}, stored))


SECTORS = {"meeting line, within 14 degrees": np.abs(ANGLES) <= 14, "sides, 60 to 120 degrees": (np.abs(ANGLES) >= 60) & (np.abs(ANGLES) <= 120),
           "towards the seed, within 14 degrees": np.abs(ANGLES) >= 166, "all round": np.abs(ANGLES) <= 180}
RINGS = {"4 from the wall": [0], "8 to 20 from the wall": [1, 2, 3, 4]}


def pick(x, what, sector, ring):
    return x[..., what, :, :][..., SECTORS[sector], :][..., RINGS[ring]].mean(axis=(-1, -2))


def main():
    c = X.load("c")
    specs = P.conditions("c")
    out = {}
    base = C.state_of(C.ArrivalSampler(C.BASE.copy(), 0.0, seed="ideal"))
    shape = C.shape_at(("disc", 6.0), 20.0)
    ideal = read(base, shape)
    print(f"ideal tiling: order {ideal[0].mean():.4f} (from {ideal[0].min():.3f} to {ideal[0].max():.3f}), strain {ideal[1].mean():.4f} (from {ideal[1].min():.3f} to {ideal[1].max():.3f})")
    centre, slope, area = corners(base)
    print(f"check: area {area.sum():.4f}, cell {C.BREADTH * C.HEIGHT:.4f}; mean gradient against the strain of the cell, largest difference {np.abs((slope * area[:, None, None]).sum(axis=0) / area.sum() - CELL_STRAIN).max():.1e}")
    with Pool(4) as pool:
        x = {n: np.stack(pool.map(replay, list(zip(specs[n], c[n])), chunksize=1)) for n in ("pore", "ghost")}
        np.savez_compressed(C.DATA / "beside_wang.npz", **x)
        print("160 runs carried out again: every energy, every settled count and every last tiling as in the store", flush=True)
        more = {n: np.stack(pool.map(last, list(zip(specs[n], c[n])))) for n in ("pin", "pore_fit", "pore_v0.03", "pore_v1", "pore_uniform", "pore_r3", "pore_r10")}
        for r in (3.0, 10.0):
            more[f"ghost_r{r:g}"] = np.stack(pool.map(beside, [(*j, r) for j in zip(specs["ghost"][:40], c["ghost"][:40])]))
    np.savez_compressed(C.DATA / "beside_wang.npz", **x, **more)
    times = ("hot", *(str(t) for t in C.HOLD))
    for what, word in enumerate(("order", "strain")):
        for ring in RINGS:
            for sector in SECTORS:
                print(f"\n{word}, {ring}, {sector}, at the cold side: " + ", ".join(times) + " sweeps")
                rows = {n: pick(x[n], what, sector, ring) for n in x}
                for n, v in rows.items():
                    m = np.array([X.jack(np.mean, v[:, i]) for i in range(v.shape[1])])
                    out[f"{word}/{ring}/{sector}/{n}"] = m.tolist()
                    print(f"   {n:14s}" + " ".join(f"{a:.4f}({b:.4f})" for a, b in m))
                m = np.array([X.jack(lambda p, q: p.mean() - q.mean(), rows["pore"][:, i], rows["ghost"][:, i]) for i in range(len(times))])
                out[f"{word}/{ring}/{sector}/pore minus ghost"] = m.tolist()
                print(f"   {'pore - ghost':14s}" + " ".join(f"{a:+.4f}({b:.4f})" for a, b in m))
    print("\nmeeting line minus sides, 8 to 20 from the wall, order")
    for n in x:
        d = pick(x[n], 0, "meeting line, within 14 degrees", "8 to 20 from the wall") - pick(x[n], 0, "sides, 60 to 120 degrees", "8 to 20 from the wall")
        m = np.array([X.jack(np.mean, d[:, i]) for i in range(len(times))])
        out[f"dip/{n}"] = m.tolist()
        print(f"   {n:14s}" + " ".join(f"{a:+.4f}({b:.4f})" for a, b in m))
    print("\nend of the hold, all round, against the ghost on the same circles and at the same places: order and strain, 4 from the wall and 8 to 20")
    for n in ("pore", *more):
        if n.startswith("ghost"):
            continue
        v = x[n][:, -1] if n in x else more[n]
        g = more.get({"pore_r3": "ghost_r3", "pore_r10": "ghost_r10"}.get(n), x["ghost"][:, -1])[:len(v)]
        text = []
        for what in (0, 1):
            for ring in RINGS:
                a, b = X.jack(lambda p, q: p.mean() - q.mean(), pick(v, what, "all round", ring), pick(g, what, "all round", ring))
                out[f"end/{n}/{('order', 'strain')[what]}/{ring}"] = [a, b]
                text.append(f"{a:+.4f}({b:.4f})")
        print(f"   {n:14s}" + "  ".join(text))
    print("\nmismatches of the whole cell, settled: loss between readings, 300 to 1,000, 1,000 to 3,000, 3,000 to 10,000, 10,000 to 30,000 sweeps")
    for n in ("pore", "ghost"):
        e = np.array([[h["settled"] for h in r["hold"]] for r in c[n]], float)
        m = [X.jack(np.mean, e[:, i] - e[:, i + 1]) for i in range(2, 6)]
        out[f"loss/{n}"] = m
        print(f"   {n:14s}" + " ".join(f"{a:.1f}({b:.1f})" for a, b in m))
    (C.LOGS / "beside_wang.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
