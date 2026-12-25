"""Helpers shared by the M9 scripts: hot starts, layouts with an obstacle, one run, store.

Cell, pinned seed strip, ramp and hot start are those of M8 (``scripts/m8/common.py``): 9,349 tiles,
55.2 edge lengths along the front and 137.5 across, 72,000 sweeps at infinite temperature. The
obstacle has its centre ``DISTANCE`` edge lengths from the seed line, at a place along the front
that is drawn anew for every hot start.

  wall "cut"   the obstacle is cut out of the hot tiling: its wall is as disordered as the tiling;
  wall "fit"   it is cut out of the ideal tiling and stays in place during the hot start;
  kind "pore"  its tiles are taken away; "pin": they stay and cannot move; "ghost": nothing is
               done, but the front goes round the place as if it were there.

Histories: "front" (bent round the obstacle, or straight), "uniform" (the whole cell cooled in w / v
sweeps, then the same time as the front), "none" (straight to the relaxation).

A run is a dict of plain values; finished runs are kept in ``data/m9/runs/<condition>.jsonl``. The tiling at the
start and at the end of each run and the book of its doors are kept in ``data/m9/states`` (``keep_states``), so that
another program can count everything again. Seeds:
"m9/<part>/<condition>/<number>", hot starts "m9/hot/...", dry runs carry "pilot/dry".
"""
import hashlib
import json
import math
import os
import sys
import time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.m8.common import CELLS, HOT, STRIP  # noqa: E402
from scripts.m9 import walk_model  # noqa: E402
from src.lattice import arrival as A  # noqa: E402
from src.lattice import obstacles as O  # noqa: E402
from src.lattice.long_cells import long_cell  # noqa: E402
from src.sampler.fast.arrival import ArrivalSampler, moving_front, uniform_ramp  # noqa: E402

DATA = ROOT / "data" / "m9"
RUNS, STARTS, STATES = DATA / "runs", DATA / "hot", DATA / "states"
LOGS = ROOT / "docs" / "m9" / "logs"
STORE_PREFIX = ""

DISTANCE = 30.0                                   # centre of the obstacle from the seed line
RAMP = 10.0
SETTLE = 300                                      # sweeps at zero temperature of the copies
HOLD = (0, 100, 300, 1000, 3000, 10000, 30000)    # sweeps after the front, cold side as before
COLD_TIMES = (0, 1, 10, 100, 1000, 5000)          # sweeps after the front, at zero temperature
WALL_TIME = 4000                                  # sweeps in which a wall of part a is cooled
CLASSES = "MZF"

BASE = long_cell(*CELLS["w55"])
E_ALONG, E_ACROSS, BREADTH, HEIGHT = A.frame(BASE.periods)
_INVERSE = np.linalg.inv(O.cell_vectors(BASE.periods))


def pin_strip(state):
    s = O.tile_centres(state) @ E_ACROSS
    s -= HEIGHT * np.floor(s / HEIGHT + 0.5)
    for t in np.flatnonzero(np.abs(s) <= STRIP):
        state.pin(int(t))
    return state


def shape_at(form, along, across=DISTANCE):
    """form: ("disc", R) or ("ellipse", a, b, angle), its centre at the given place."""
    f = (across * E_ACROSS + along * E_ALONG) @ _INVERSE
    return (form[0], float(f[0]), float(f[1]), *(float(x) for x in form[1:]))


def perimeter(form):
    if form[0] == "disc":
        return 2 * math.pi * form[1]
    a, b = form[1:3]
    h = ((a - b) / (a + b)) ** 2
    return math.pi * (a + b) * (1 + 3 * h / (10 + math.sqrt(4 - 3 * h)))


def place_obstacle(base, form, kind, rng, across=DISTANCE):
    """(state with strip and obstacle, shape). A place where the obstacle would leave tiles that
    hang together in no valid layout is drawn again."""
    for _ in range(50):
        shape = shape_at(form, rng.uniform(0, BREADTH), across)
        state = pin_strip(base.copy())
        tiles = O.tidy_tiles(state, O.obstacle_tiles(state, [shape])[0])
        for t in tiles:
            state.pin(t) if kind == "pin" else state.remove_tile(t)
        try:
            O.check_layout(state)                  # the ghost stands where the pore would
            if kind == "ghost":
                state = pin_strip(base.copy())
            return state, shape
        except ValueError:
            continue
    raise RuntimeError("No valid place in 50 draws.")


def number(text):
    """A generator from a seed text."""
    return np.random.default_rng([ord(c) for c in text])


# ---- hot starts
def _save(path, s):
    STARTS.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(f".{os.getpid()}.tmp.npz")
    np.savez_compressed(temp, nb=s.nb, sect=s.sect, idx=s.idx, coord=s.coord)
    os.replace(temp, path)


def _load(path, s):
    with np.load(path) as z:
        for name in ("nb", "sect", "idx", "coord"):
            getattr(s, name)[:] = z[name]
    s.energy = int(s._lib.qc7_total_energy(s.n, s.nb, s.sect, s.idx))
    s.set_zones(s.zone, s.beta)                   # builds the class lists again
    return s


def hot_path(k, fit=None):
    tag = "clean" if fit is None else "_".join(str(x) for x in fit)
    return STARTS / f"{tag}-{str(k).replace('/', '_')}.npz"


def fit_layout(k, kind, form):
    return place_obstacle(BASE, form, kind, number(f"m9/place/{k}"))


def make_hot(job):
    """Hot start k: of the cell with its strip alone (fit None) or with a fitting obstacle in place."""
    k, fit = job
    path = hot_path(k, fit)
    if not path.exists():
        state = pin_strip(BASE.copy()) if fit is None else fit_layout(k, fit[0], tuple(fit[1:]))[0]
        s = ArrivalSampler(state, 0.0, seed=f"m9/hot/{'clean' if fit is None else fit}/{k}")
        s.run_plain(HOT * s.n)
        s.verify()
        _save(path, s)
    return path


def hot_clean(k):
    """The clean hot start k as a state, its strip not yet pinned."""
    return _load(make_hot((k, None)), ArrivalSampler(pin_strip(BASE.copy()), 0.0, seed="load")).to_state()


# ---- readings
def class_of(piece):
    """M: no end at a pore wall (closed, or between pinned tiles). Z: ends at a wall, without a door.
    F: has at least one door."""
    if any(piece.free):
        return "F"
    return "Z" if "wall" in (piece.start, piece.end) else "M"


class Reader:
    """What is read in one run, relative to a layout. ``names`` maps the pieces of a pin layout to
    the class the same piece has when the obstacle is a pore."""

    def __init__(self, s, shape, names=None):
        self.shape, self.names = shape, names
        self.centre = O.shape_centre(shape, BASE.periods)
        self.wall = {}
        first = s.pieces()
        self.first = {(p.family, p.ends): p for p in first if p.ends is not None}
        self.closed = self._closed(first)
        self.doors = {r for p in first if p.ends for r, f in zip(p.ends, p.free) if f}
        self.frozen_edges = s.energy - sum(sum(map(abs, p.sides)) for p in first)
        self.still = s.coord[self._still(s)].copy()

    @staticmethod
    def _closed(pieces):
        """The ribbons without an end: what no flip can change of them, and how many are alike."""
        return Counter((p.family, p.lean_sum, p.net, len(p.tiles)) for p in pieces if p.ends is None)

    @staticmethod
    def _still(s):
        rim = np.array([bin(int(m)).count("1") for m in s.sect]) != (s.nb >= 0).sum(axis=1)
        return rim | (s.frozen == 1)

    def name(self, p):
        return class_of(p) if self.names is None else self.names.get((p.family, p.ends), "M")

    def classes(self, s):
        """Per class: pieces, mismatches a flip can change, least number of them, sum of |net|."""
        out = {c: [0, 0, 0, 0] for c in CLASSES}
        pieces = s.pieces()
        for p in pieces:
            for i, x in enumerate((1, sum(map(abs, p.sides)), p.least, abs(p.net))):
                out[self.name(p)][i] += x
        return out, pieces

    def points(self, s):
        """Mismatches within 45 edge lengths of the centre of the obstacle: (away from the seed,
        along the front), relative to the centre."""
        x = O.wrap(s.bad_edge_points() - self.centre, BASE.periods)
        x = x[np.hypot(*x.T) < 45]
        return np.round(np.stack([x @ E_ACROSS, x @ E_ALONG], axis=1), 1).tolist()

    def position(self, s):
        """Mean perpendicular place of the tiling within 6 edge lengths outside the obstacle, minus that of
        the strip: where the tiling stands relative to the wall."""
        h, x = perp_seen_from(s, self.centre)
        d = np.hypot(*x.T) - self.shape[3]
        near = (d > 0) & (d < 6)
        g, y = perp_seen_from(s, self.centre - DISTANCE * E_ACROSS)
        return np.round(h[near].mean(axis=0) - g[np.abs(y @ E_ACROSS) < STRIP].mean(axis=0), 4).tolist()

    def evidence(self, s):
        """The numbers behind the checks: everything that no flip can change, and the door rules. ``judge`` turns
        them into yes or no; both are stored, so that a reader can judge again."""
        table, pieces = s.moves_by_delta, s.pieces()
        used, here = s.doors(), s.coord[self._still(s)]
        moved = int((here != self.still).any(axis=1).sum()) if here.shape == self.still.shape else -1
        changed, beyond, below, largest = 0, 0, 0, 0
        tested = [p for p in pieces if p.ends is not None]
        for p in tested:
            q = self.first.get((p.family, p.ends))
            changed += q is None or (q.lean_sum, q.least, q.free, len(q.tiles)) != (p.lean_sum, p.least, p.free, len(p.tiles))
            beyond += q is None or abs(p.net - q.net) > sum(p.free)
            largest = max(largest, 0 if q is None else abs(p.net - q.net))
            below += abs(p.net) < p.least and sum(p.free) == 0 and "pin" not in (p.start, p.end)
        changed += len(set(self.first) - {(p.family, p.ends) for p in tested})          # pieces that are gone
        closed = self._closed(pieces)
        return {"recount": [int(s.verify()), int(s.energy)],
                "tiles": [len(s.tiles()), int(s.n_tiles)],
                "still": [moved, len(self.still)],
                "doors_free": [len(set(used) - self.doors), len(used), len(self.doors)],
                "doors_sum": [int(sum(a for a, _ in used.values())), int(table.get(1, 0)),
                              int(sum(b for _, b in used.values())), int(table.get(-1, 0))],
                "count": [int(sum(sum(map(abs, p.sides)) for p in pieces) + self.frozen_edges), int(s.energy)],
                "pieces": [int(changed), len(tested), len(self.first)],
                "closed": [sum((self.closed - closed).values()), sum(closed.values()), sum(self.closed.values())],
                "turnstile": [int(beyond), len(tested), int(largest)],
                "floor": [int(below), len(tested)]}

    def checks(self, s):
        return judge(self.evidence(s))


def judge(evidence):
    """{check: passed}. Two counts of one thing must agree (recount, tiles, doors_sum, count); of violations
    (first number of the others) there must be none, and pieces and closed ribbons must be as many as at the start."""
    pairs, lasting = ("recount", "tiles", "doors_sum", "count"), ("pieces", "closed")
    return {k: v[::2] == v[1::2] if k in pairs else v[0] == 0 and (k not in lasting or v[1] == v[2])
            for k, v in evidence.items()}


_K = 4 * math.pi / 5 * np.arange(5)
PERP = np.stack([np.cos(_K), np.sin(_K)], axis=1)      # e_a at angle 72 a goes to 144 a


def perp_seen_from(s, centre):
    """Perpendicular place of every vertex and its place in the plane relative to ``centre``, both for the
    image of the vertex that is nearest to it."""
    raw = s.positions() - centre
    x = O.wrap(raw, BASE.periods)
    turns = np.rint((x - raw) @ _INVERSE)
    return s.coord @ PERP + turns @ (np.array(BASE.periods, dtype=float) @ PERP), x


# ---- states, for a recount by another program
def state_of(s):
    """The tiling as plain arrays, one row per vertex: ``coord`` its five integers; ``edges`` bit d set: an edge leaves in
    direction d (36 d degrees); ``sect`` bit d set: a tile lies between that edge and the next one counterclockwise, else
    the angle is open; ``idx`` its index 1 to 4; ``frozen`` 1 if a pinned tile touches it."""
    return {"coord": s.coord.astype(np.int16), "sect": s.sect.astype(np.int16), "idx": s.idx.astype(np.int8), "frozen": s.frozen.astype(np.int8),
            "edges": ((s.nb >= 0) << np.arange(10)).sum(axis=1).astype(np.int16)}


def keep_states(seed, start, s, doors=()):
    """Write ``states/<seed>.npz``: the arrays of ``state_of`` as start_... and end_..., ``doors`` (the ends called doors at the
    start) and ``used`` (rows: end, mismatches that came in, that went out). An end is six numbers: the place of the lower vertex of its open
    edge (five integers, reduced by the periods as in ``Piece.ends``) and the family of the edge. Returns the name of the file and the SHA-256 of the two states, which go into the run."""
    end = state_of(s)
    STATES.mkdir(parents=True, exist_ok=True)
    path = STATES / f"{seed.replace('/', '_')}.npz"
    temp = path.with_suffix(f".{os.getpid()}.tmp.npz")
    used = np.array([(*place, family, *passed) for (place, family), passed in sorted(s.doors().items())], dtype=np.int64).reshape(-1, 8)
    np.savez_compressed(temp, **{f"start_{k}": v for k, v in start.items()}, **{f"end_{k}": v for k, v in end.items()},
                        doors=np.array([(*place, family) for place, family in sorted(doors)], dtype=np.int64).reshape(-1, 6), used=used)
    os.replace(temp, path)
    return {"file": path.name, **{name: hashlib.sha256(b"".join(v.tobytes() for v in x.values())).hexdigest()
                                  for name, x in (("start", start), ("end", end))}}


# ---- one run
def layout(spec):
    """(sampler at the hot start with its obstacle, shape, class names from the pore layout or None)."""
    form, kind, k, place = tuple(spec["form"]), spec["kind"], spec["hot"], spec["place"]
    if spec["wall"] == "fit" and place != k:
        raise ValueError("A fitting obstacle stands where its hot start had it.")
    rule, seed = spec.get("rule", "metropolis"), spec["seed"]
    names = None
    if spec["wall"] == "fit":
        state, shape = fit_layout(k, kind, form)
        s = _load(make_hot((k, (kind, *form))), ArrivalSampler(state, 0.0, seed=seed, rule=rule))
    else:
        base = hot_clean(k)
        state, shape = place_obstacle(base, form, kind, number(f"m9/place/{place}"))
        s = ArrivalSampler(state, 0.0, seed=seed, rule=rule)
        if kind == "pin":
            pore, same = place_obstacle(base, form, "pore", number(f"m9/place/{place}"))
            if same != shape:
                raise AssertionError("Pore and pin of one start stand at different places.")
            names = {(p.family, p.ends): class_of(p) for p in ArrivalSampler(pore, 0.0, seed="names").pieces()}
    s.arrival = A.arrival_map(BASE.periods, spec["path"], shape) if spec["path"] == "bent" else A.arrival_map(BASE.periods)
    s._arrival = np.ascontiguousarray(s.arrival.table, dtype=np.float64).ravel()
    s._table_shape = s.arrival.table.shape
    return s, shape, names


def cool(s, spec):
    """The cooling history. A front ends when its cold end has passed every place of the cell."""
    v, cold = spec["v"], spec["cold"]
    last = float(s.arrival.table.max())
    s.begin()
    if spec["history"] == "front":
        s.run_to((last - STRIP + RAMP) / v, moving_front(cold, v, RAMP, start=STRIP - RAMP),
                 freeze=0.0 if spec.get("freeze") else None)
    elif spec["history"] == "uniform":
        s.run_to((last - STRIP + RAMP) / v, uniform_ramp(cold, RAMP / v))
    elif spec["history"] != "none":
        raise ValueError(spec["history"])


def one_run(spec):
    t0 = time.time()
    s, shape, names = layout(spec)
    reader = Reader(s, shape, names)
    out = {"seed": spec["seed"], "hot": spec["hot"], "place": spec["place"], "centre": list(shape[1:3]), "hot_energy": s.energy,
           "tiles": s.n_tiles, "doors": len(reader.doors), "position_hot": reader.position(s),
           "orientations": len({(i, j) for _, i, j in s.faces()})}
    start = state_of(s)
    cool(s, spec)
    if spec["then"] == "cold":
        relax_cold(s, spec, reader, out)
    else:
        hold(s, spec, reader, out)
    out["evidence"] = reader.evidence(s)
    out["checks"] = judge(out["evidence"])
    out["states"] = keep_states(spec["seed"], start, s, reader.doors)
    out["seconds"] = round(time.time() - t0, 2)
    return out


def out_through_doors(moves):
    """Mismatches that left alone minus those that came in alone, from the flips counted by energy change."""
    return moves.get(-1, 0) - moves.get(1, 0)


def relax_cold(s, spec, reader, out):
    """Zero temperature after the front: every loss is final, so every loss has its door. Beside it the
    walk model from the same mismatches (F pieces: gone through doors and in pairs)."""
    table, pieces = reader.classes(s)
    start = out_through_doors(s.moves_by_delta)
    out["cold"] = [{"t": 0, "classes": table, "door": 0}]
    times = (0.3, 1, 3, 10, 30, 100, 300, 1000, 3000, 10000)
    model = np.zeros((len(times), 2))
    for i, p in enumerate(pieces):
        if class_of(p) == "F":
            model += walk_model.walk(p, times, f"{spec['seed']}/walk/{i}", copies=50)
    out["walk"] = np.round(model, 3).tolist()
    s.set_beta(math.inf)
    for a, b in zip(COLD_TIMES, COLD_TIMES[1:]):
        s.advance((b - a) * s.n)
        out["cold"].append({"t": b, "classes": reader.classes(s)[0], "door": out_through_doors(s.moves_by_delta) - start})
    out["points"] = reader.points(s)


def hold(s, spec, reader, out):
    """The cold side goes on; at each reading a copy settles at zero temperature."""
    s.set_beta(spec["cold"])
    out["hold"] = []
    for a, b in zip((0, *HOLD), HOLD):
        s.advance((b - a) * s.n)
        snap = s.snapshot()
        now = {"t": b, "E": s.energy, "position": reader.position(s)}
        s.set_beta(math.inf)
        s.advance(SETTLE * s.n)
        now.update(settled=s.energy - reader.frozen_edges, classes=reader.classes(s)[0], points=reader.points(s))
        out["hold"].append(now)
        s.restore(snap)


# ---- part a: walls alone
def wall_scan(spec):
    """Forced mismatches of obstacles cut from one hot tiling after ``wall`` was reached in WALL_TIME
    sweeps. No front and no relaxation: the number is fixed the moment the wall is made."""
    t0 = time.time()
    s = _load(make_hot((spec["hot"], None)), ArrivalSampler(pin_strip(BASE.copy()), 0.0, seed=spec["seed"]))
    start = state_of(s)
    if spec["wall_beta"]:
        s.run_profile(WALL_TIME * s.n, uniform_ramp(spec["wall_beta"], WALL_TIME / 2))
    base, rng, out = s.to_state(), number(spec["seed"]), []
    for form in spec["forms"]:
        form = tuple(form)
        state, shape = place_obstacle(base, form, "pore", rng, across=rng.uniform(25, 45))
        got = {c: [0, 0] for c in CLASSES}
        for p in ArrivalSampler(state, 0.0, seed="wall").pieces():
            got[class_of(p)][0] += p.least
            got[class_of(p)][1] += (p.start == "wall") + (p.end == "wall")
        out.append({"form": form, "centre": list(shape[1:3]), "classes": got})
    evidence = {"recount": [int(s.verify()), int(s.energy)]}
    return {"seed": spec["seed"], "hot": spec["hot"], "energy": s.energy, "walls": out, "states": keep_states(spec["seed"], start, s),
            "evidence": evidence, "checks": judge(evidence), "seconds": round(time.time() - t0, 2)}


# ---- part d: long anneals without a front
def anneal(spec):
    """beta from 1 to 5 in ``sweeps``, then settled: the lowest energy known for the layout."""
    t0 = time.time()
    s, shape, names = layout(spec)
    reader, start = Reader(s, shape, names), state_of(s)
    steps = np.linspace(1.0, 5.0, 81)
    for b in steps:
        s.set_beta(float(b))
        s.advance(int(spec["sweeps"] * s.n / len(steps)))
    s.set_beta(math.inf)
    s.advance(SETTLE * s.n)
    evidence = reader.evidence(s)
    return {"seed": spec["seed"], "hot": spec["hot"], "states": keep_states(spec["seed"], start, s, reader.doors), "settled": s.energy - reader.frozen_edges,
            "classes": reader.classes(s)[0], "evidence": evidence, "checks": judge(evidence), "seconds": round(time.time() - t0, 2)}


RUNNERS = {"run": one_run, "walls": wall_scan, "anneal": anneal}


def carry_out(spec):
    return RUNNERS[spec["what"]](spec)


def hot_jobs(specs):
    return sorted({(s["hot"], (s["kind"], *s["form"]) if s.get("wall") == "fit" else None) for s in specs}, key=str)


def stored(condition):
    path = RUNS / f"{STORE_PREFIX}{condition}.jsonl"
    done = {}
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                r = json.loads(line)
                done[r["seed"]] = r
            except json.JSONDecodeError:              # a line cut by a restart
                pass
    return path, done


def run_all(conditions, workers=4):
    """{condition: specs}: everything not in the store yet, hot starts first."""
    RUNS.mkdir(parents=True, exist_ok=True)
    todo = [(name, s) for name, specs in conditions.items() for s in specs if s["seed"] not in stored(name)[1]]
    with Pool(workers) as pool:
        for _ in pool.imap_unordered(make_hot, hot_jobs([s for _, s in todo])):
            pass
        names = {s["seed"]: name for name, s in todo}
        for r in pool.imap_unordered(carry_out, [s for _, s in todo]):
            with open(stored(names[r["seed"]])[0], "a") as out:
                out.write(json.dumps(r) + "\n")
            yield names[r["seed"]], r


def results(condition, specs):
    done = stored(condition)[1]
    return [done[s["seed"]] for s in specs]
