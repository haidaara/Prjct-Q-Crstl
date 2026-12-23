"""Stage L4 of the lab studio: the annealing console.

What it is. One annealing run of M6, driven from the lab: a periodic cell, a start (ideal, its
half-turn image, or hot), a seed, an acceptance rule, and a plan of stages, each a temperature
held for a whole number of sweeps. The page may change the plan while the run goes on and may
heat a region (the damage brush). Every move is made by M6's own runner
(``src.annealing.runner.anneal`` on M5's compiled sampler); this module only cuts the plan into
the pieces the page asks for, records every change the page makes with the attempt number at
which it takes effect, and reads the measures at attempt numbers fixed when the run starts.

Why this is the same run as a script. M6 tested that a schedule carried out in pieces makes
the same moves as the uncut schedule, and that stopping at the first passage to a target
energy and going on changes nothing (tests/m6). The console only ever runs whole sweeps, so
every change of temperature falls on an attempt number that the run record holds; a run
record is therefore a script. ``replay`` makes it again from the record alone and compares
every reading and the final arrays; ``scripted`` makes the same run with M6's functions only
(``make_sampler``, ``disc_zone``, ``schedules``, ``anneal``), which is the acceptance test of
stage L4: "a scripted run and the same run driven from the lab give identical results for the
same seed".

What the page gets (``frame``): tile positions reduced into the cell, the mismatched edges
(M2's census on the M1 state the sampler hands back), every vertex in perpendicular space with
the mean removed (the run placement of M6, ``WindowCounter``) and whether it lies outside its
window, and the phason field: each tile's distance from the mean in perpendicular space,
the average over its four corners. Nothing here is new physics: each number is an M2 or M6
measure or a plain change of coordinates.

The brush (event kind ``brush``, reserved in L3, its content fixed here): a set of vertex
slots, made either as M6's disc (``disc_zone``: the given share of vertices nearest a vertex)
or painted (vertices within a radius of the drawn points, nearest periodic image), heated at
``hot_beta`` for a number of sweeps while the rest stays at the running temperature (M6's
``damage`` with ``beta_rest``). A vertex keeps its slot when it flips (M6), so the zone is a
list of slots.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

import numpy as np

from ..annealing import schedules as S
from ..annealing.runner import LOWEST_PERIODIC, WindowCounter, anneal, disc_zone, make_sampler
from ..lattice.shift import half_turn
from ..lattice.state import E_PAR
from ..measures.perp import cell_matrix, window_polygons
from ..measures.violations import violation_census
from .session import open_source, same_record

ROOT = Path(__file__).resolve().parents[2]
CONSOLE_FORMAT = "qlab-anneal/1"
CELLS = (11, 29, 76, 199, 521, 1364)
STARTS = ("ideal", "half-turn", "hot")
RULES = ("metropolis", "heat_bath")
KINDS = ("plan", "brush")
MAX_STAGE_SWEEPS = 10_000_000
MAX_READINGS = 200_000
MAX_KEYFRAMES = 80          # light frames kept in a run file (one per finished stage)


# ---------------------------------------------------------------------- beta in JSON
def beta_out(b):
    """JSON form of a beta: a number, or "inf" for zero temperature."""
    return "inf" if b == math.inf else float(b)


def beta_in(x):
    if x is None:
        return None
    if isinstance(x, str):
        if x.strip().lower() in ("inf", "infinity"):
            return math.inf
        x = float(x)
    b = float(x)
    if b != b or b < 0:
        raise ValueError(f"beta = {x!r} is not a temperature.")
    return b


def stage_in(d, zones=()):
    """A stage from the page: {"beta", "sweeps", "hot_beta"?, "zone"?}."""
    sweeps = d.get("sweeps")
    if not isinstance(sweeps, int) or isinstance(sweeps, bool) or not 0 <= sweeps <= MAX_STAGE_SWEEPS:
        raise ValueError(f"A stage lasts a whole number of sweeps from 0 to {MAX_STAGE_SWEEPS:,}: {sweeps!r}.")
    out = {"beta": beta_in(d["beta"]), "sweeps": sweeps, "hot_beta": beta_in(d.get("hot_beta")),
           "zone": d.get("zone")}
    if (out["hot_beta"] is None) != (out["zone"] is None):
        raise ValueError("A stage heats a zone only with both hot_beta and zone.")
    if out["zone"] is not None and out["zone"] not in zones:
        raise ValueError(f"Unknown zone {out['zone']!r}.")
    return out


def stage_out(st):
    d = {"beta": beta_out(st["beta"]), "sweeps": st["sweeps"]}
    if st["zone"] is not None:
        d["hot_beta"] = beta_out(st["hot_beta"])
        d["zone"] = st["zone"]
    return d


def schedule_stages(schedule):
    """The stages of an M6 ``Schedule`` in the console's JSON form."""
    out = []
    for s in schedule.stages:
        if s.hot_beta is not None:
            raise ValueError("A preset heats no zone; the brush does that.")
        out.append({"beta": beta_out(s.beta), "sweeps": int(s.sweeps)})
    return out


def preset(kind, **p):
    """Stages of a schedule built by M6's own functions (``src.annealing.schedules``)."""
    f = {"hold": lambda: S.hold(p["beta"], p["sweeps"]),
         "quench": lambda: S.quench(p["sweeps"]),
         "linear_beta": lambda: S.linear_beta(p["beta_start"], p["beta_end"], int(p["steps"]), p["sweeps"]),
         "linear_temperature": lambda: S.linear_temperature(p["t_start"], p["t_end"], int(p["steps"]), p["sweeps"]),
         "geometric_temperature": lambda: S.geometric_temperature(p["t_start"], p["t_end"], int(p["steps"]), p["sweeps"]),
         "tang_jaric": lambda: S.tang_jaric_cooling(int(p.get("sweeps_per_step", 2000))),
         "tang_jaric_heating": lambda: S.Schedule("Tang-Jaric temperatures, heating", tuple(
             S.Stage(b, int(p.get("sweeps_per_step", 2000))) for b in reversed(S.TANG_JARIC_BETAS)))}
    if kind not in f:
        raise ValueError(f"Unknown preset {kind!r}; choose one of {sorted(f)}.")
    sched = f[kind]()
    return {"name": sched.name, "stages": schedule_stages(sched)}


def array_hash(sampler):
    """SHA-256 (first 16 hex digits) of the sampler's whole state: graph, labels, indices,
    random streams and counters. Two runs with the same hash made the same moves."""
    h = hashlib.sha256()
    for a in (sampler.nb, sampler.coord, sampler.idx, sampler.pick, sampler.accept, sampler._counts):
        h.update(np.ascontiguousarray(a).tobytes())
    h.update(str((sampler.attempts, sampler.energy)).encode())
    return h.hexdigest()[:16]


# ---------------------------------------------------------------------- one run
class AnnealRun:
    """One annealing run of M6, cut into the pieces the page asks for."""

    def __init__(self, cell=199, seed=1, start="ideal", hot_sweeps=0, rule="metropolis",
                 read_every=1, stages=(), label="A", target=LOWEST_PERIODIC):
        if cell not in CELLS:
            raise ValueError(f"The console runs the periodic cells {CELLS}.")
        if start not in STARTS:
            raise ValueError(f"Start must be one of {STARTS}.")
        if rule not in RULES:
            raise ValueError(f"Rule must be one of {RULES}.")
        if not isinstance(read_every, int) or read_every < 1:
            raise ValueError("Readings are taken every whole number of sweeps, 1 or more.")
        hot_sweeps = int(hot_sweeps) if start == "hot" else 0
        if hot_sweeps < 0:
            raise ValueError("hot_sweeps is a number of sweeps.")
        self.config = {"cell": int(cell), "seed": int(seed), "start": start, "hot_sweeps": hot_sweeps,
                       "rule": rule, "read_every": int(read_every), "label": str(label),
                       "target": target}
        state = open_source(f"cell-{cell}", ROOT)
        if start == "half-turn":
            state = half_turn(state)
        self.sampler = make_sampler(state, int(seed), hot_sweeps)          # M6
        self.n = self.sampler.n
        self.counter = WindowCounter(self.sampler)                        # M6: mean placement
        self.rule, self.target, self.label = rule, target, str(label)
        self.read_step = int(read_every) * self.n
        self.zones = {}         # id -> {"slots", "array", "how"}
        self.queue = []         # stages still to run; "done" counts sweeps already run
        self.events = []        # every change the page made, with its attempt number
        self.readings = []      # rows, see READING_FIELDS
        self.passages = []      # [{"from", "at", "moves"}]: first passage to the target
        self.stage_log = []     # [{"stage", "from", "to", "energy"}] for every stage finished
        self.keyframes = []     # light frames at the end of every stage (for replay without Python)
        self._watch = None      # attempt from which a first passage is being watched
        self._watch_moves = 0
        self._watch_e0 = None   # energy when the damage began (for a passage timed after damage)
        self._beta_now = math.inf if not stages else None
        self._read(self._observe(self.sampler))
        if self.target is not None:
            self._open_watch()
        self.set_plan(list(stages))
        self.tiles_order = None

    # ----------------------------------------------------------------- readings
    READING_FIELDS = ("attempt", "beta", "energy", "W2", "outside", "mean_index", "accepted", "zone")

    def _observe(self, s):
        return [int(s.attempts), None, int(s.energy), round(float(s.width()), 12),
                int(self.counter.outside(s)), round(float(s.mean_index()), 12),
                int(s.counts["ACCEPTED"]), None]

    def _read(self, row, beta=None, zone=None):
        row[1] = None if beta is None else beta_out(beta)
        row[7] = zone
        if len(self.readings) >= MAX_READINGS:
            raise ValueError(f"More than {MAX_READINGS:,} readings: start the run with a longer reading step.")
        self.readings.append(row)

    def _open_watch(self, energy_before_damage=None):
        self._watch_e0 = energy_before_damage
        if self.sampler.energy <= self.target:
            self.passages.append({"from": self.sampler.attempts, "at": self.sampler.attempts, "moves": 0,
                                  "energy_before_damage": energy_before_damage})
            self._watch = None
        else:
            self._watch = self.sampler.attempts
            self._watch_moves = self.sampler.counts["ACCEPTED"]

    # ----------------------------------------------------------------- the plan
    @property
    def attempts(self):
        return self.sampler.attempts

    def remaining(self):
        """The stages still to run, the running one cut to what is left of it."""
        out = []
        for st in self.queue:
            d = stage_out(st)
            d["sweeps"] = st["sweeps"] - st["done"]
            out.append(d)
        return out

    def set_plan(self, stages):
        """From now on, run these stages (the rest of the old plan is dropped)."""
        parsed = [stage_in(d, self.zones) for d in stages]
        self.queue = [dict(st, done=0) for st in parsed]
        self.events.append({"kind": "plan", "attempt": self.attempts,
                            "stages": [stage_out(st) for st in parsed]})

    def _nearest_slot(self, x, y):
        pos = self.positions(reduced=False)
        r = np.array(cell_matrix(self.sampler.periods), dtype=float)
        rel = pos - np.array([x, y], dtype=float)
        frac = np.linalg.solve(r, rel.T).T
        frac -= np.round(frac)
        best = None
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                d = np.hypot(*((frac + (a, b)) @ r.T).T)
                best = d if best is None else np.minimum(best, d)
        return int(np.argmin(best)), best

    def zone_slots(self, how):
        """The vertex slots of a brush: {"mode": "disc", "x", "y", "fraction"} (M6's disc
        round the vertex nearest to x, y) or {"mode": "paint", "points": [[x, y], ...],
        "radius"} (every vertex within the radius of a drawn point, nearest periodic image)."""
        mode = how.get("mode")
        if mode == "disc":
            centre, _ = self._nearest_slot(float(how["x"]), float(how["y"]))
            fraction = float(how["fraction"])
            if not 0 < fraction <= 1:
                raise ValueError("The disc holds a share of the vertices above 0 and at most 1.")
            zone = disc_zone(self.sampler, fraction, centre_slot=centre)
            return sorted(int(k) for k in np.flatnonzero(zone)), {"mode": "disc", "fraction": fraction,
                                                                   "centre_slot": centre}
        if mode == "paint":
            radius = float(how["radius"])
            points = [(float(x), float(y)) for x, y in how["points"]]
            if not points or not 0 < radius <= 50:
                raise ValueError("Paint needs at least one point and a radius above 0 (at most 50).")
            inside = np.zeros(self.n, dtype=bool)
            for x, y in points:
                _, dist = self._nearest_slot(x, y)
                inside |= dist <= radius
            return sorted(int(k) for k in np.flatnonzero(inside)), {"mode": "paint", "radius": radius,
                                                                    "points": [list(p) for p in points]}
        raise ValueError("A brush is a 'disc' or a 'paint'.")

    def is_zone(self, how, slots, tol=1e-9):
        """Whether these slots are a zone of the brush ``how``. Vertices at the same distance from
        the centre are common, and which of them enter a disc last is decided by rounding, which
        differs between Linux and Windows: any choice among them (within ``tol``) is right."""
        inside = np.zeros(self.n, dtype=bool)
        inside[slots] = True
        if how["mode"] == "disc":
            _, dist = self._nearest_slot(float(how["x"]), float(how["y"]))
            if len(slots) != int(round(how["fraction"] * self.n)) or inside.sum() != len(slots):
                return False
            return bool(inside.all() or dist[inside].max() <= dist[~inside].min() + tol)
        dist = np.min([self._nearest_slot(x, y)[1] for x, y in how["points"]], axis=0)
        return bool((dist[inside] <= how["radius"] + tol).all() and (dist[~inside] >= how["radius"] - tol).all())

    def brush(self, how, hot_beta, sweeps, rest_beta=None, slots=None):
        """Heat a zone now: a stage at ``hot_beta`` for the zone and ``rest_beta`` (default:
        the running stage's beta) for the rest, put before what is left of the plan. ``slots``:
        the zone as a record holds it, used if it is a zone of this brush (``is_zone``)."""
        recorded = slots
        slots, made = self.zone_slots(how)
        if recorded is not None and self.is_zone(how, recorded):
            slots = list(recorded)
        if not slots:
            raise ValueError("The brush touched no vertex.")
        if rest_beta is None:
            if self.queue:
                rest_beta = self.queue[0]["beta"]
            else:   # plan finished: the beta it ended on (0 stays 0); inf before any stage ran
                rest_beta = math.inf if self._beta_now is None else self._beta_now
        zid = f"z{len(self.zones) + 1}"
        array = np.zeros(self.n, dtype=np.int32)
        array[slots] = 1
        self.zones[zid] = {"slots": slots, "array": array, "how": made}
        stage = stage_in({"beta": beta_out(beta_in(rest_beta)), "sweeps": int(sweeps),
                          "hot_beta": beta_out(beta_in(hot_beta)), "zone": zid}, self.zones)
        self.queue.insert(0, dict(stage, done=0))
        self.events.append({"kind": "brush", "attempt": self.attempts, "zone": zid, "slots": slots,
                            "how": made, "stage": stage_out(stage)})
        return zid, slots

    # ----------------------------------------------------------------- running
    def advance(self, sweeps):
        """Run up to ``sweeps`` whole sweeps of the plan. Returns the new readings."""
        sweeps = int(sweeps)
        if sweeps < 0:
            raise ValueError("A run goes forward only.")
        first_new = len(self.readings)
        s = self.sampler
        left = sweeps
        while left > 0 and self.queue:
            st = self.queue[0]
            k = min(left, st["sweeps"] - st["done"])
            if k > 0:
                start = s.attempts
                if st["done"] == 0:     # the stage's own record: first attempt, energy then, readings
                    st["first"], st["energy0"], st["own"] = start, int(s.energy), []
                end = start + k * self.n
                first_grid = (start // self.read_step + 1) * self.read_step
                grid = list(range(first_grid, end + 1, self.read_step))
                watching = self._watch is not None
                moves_before = s.counts["ACCEPTED"]
                piece = S.Schedule("piece", (S.Stage(st["beta"], k, st["hot_beta"]),))
                zone = self.zones[st["zone"]]["array"] if st["zone"] is not None else None
                res = anneal(s, piece, target=self.target if watching and st["zone"] is None else None,
                             rule=self.rule, zone=zone, readings=[g - start for g in grid],
                             observe=self._observe)
                for row in res["observed"]:
                    self._read(row, st["beta"], st["zone"])
                    st["own"].append((st["done"] * self.n + row[0] - start, row[2]))
                if watching and st["zone"] is None and res["first_passage"] is not None:
                    self.passages.append({"from": self._watch, "at": start + res["first_passage"],
                                          "moves": moves_before - self._watch_moves + res["first_passage_moves"],
                                          "energy_before_damage": self._watch_e0})
                    self._watch = None
                st["done"] += k
                left -= k
                self._beta_now = st["beta"]
            if st["done"] >= st["sweeps"]:
                self.queue.pop(0)
                # A stage may be cut by a brush: its late half is counted in its OWN attempts,
                # from its own readings only (never the brush's), and "from" is where it began.
                half = (st["sweeps"] * self.n) // 2
                late = [e for off, e in st.get("own", ()) if off > half]
                self.stage_log.append({"stage": stage_out(st), "from": st.get("first", s.attempts),
                                       "to": s.attempts, "own_attempts": st["sweeps"] * self.n,
                                       "energy": int(s.energy), "late_readings": len(late),
                                       "late_mean_energy": (sum(late) / len(late)) if late else None})
                if len(self.keyframes) < MAX_KEYFRAMES:
                    self.keyframes.append(self.light_frame())
                if st["zone"] is not None and self.target is not None:
                    self._open_watch(st.get("energy0"))   # healing is timed from the end of the damage
        return self.readings[first_new:]

    @property
    def finished(self):
        return not self.queue

    # ----------------------------------------------------------------- what the page draws
    def positions(self, reduced=True):
        pos = self.sampler.coord.astype(float) @ np.array(E_PAR)
        return self._reduce(pos) if reduced else pos

    def _reduce(self, pts):
        """Plane points moved by whole periods into the cell (the parallelogram spanned by the
        two periods from the origin)."""
        r = np.array(cell_matrix(self.sampler.periods), dtype=float)
        frac = np.linalg.solve(r, np.asarray(pts, dtype=float).T).T
        return (frac - np.floor(frac)) @ r.T

    def perp_points(self):
        """h~ - mean of every vertex (M6's run placement) and whether it is outside its window."""
        s = self.sampler
        h = s.perp()
        h = h - h.mean(axis=0)
        outside = np.zeros(self.n, dtype=bool)
        for k, planes in self.counter.planes.items():
            sel = s.idx == k
            if sel.any():
                outside[sel] = (h[sel] @ planes[:, :2].T - planes[:, 2]).max(axis=1) > 1e-9
        return h, outside

    def frame(self):
        """Everything the page needs to draw the run now."""
        s = self.sampler
        t = s.tiles()
        coord = s.coord.astype(float)
        epar = np.array(E_PAR)
        base = coord[t[:, 0]] @ epar
        ei, ej = epar[t[:, 1]], epar[t[:, 2]]
        centre = base + (ei + ej) / 2
        shifted = self._reduce(centre) - centre
        base = base + shifted
        h, outside = self.perp_points()
        dist = np.hypot(h[:, 0], h[:, 1])
        d = direction_table()
        a = s.nb[t[:, 0], d[t[:, 1], 0]]
        b = s.nb[t[:, 0], d[t[:, 2], 0]]
        top = s.nb[a, d[t[:, 2], 0]]
        phason = (dist[t[:, 0]] + dist[a] + dist[b] + dist[top]) / 4
        state = s.to_state()
        mis = []
        for low, fam in violation_census(state, "index")["single"]:
            p = np.array(low, dtype=float) @ epar
            mid = p + epar[fam] / 2
            p = p + (self._reduce(mid[None])[0] - mid)
            mis.append([round(float(p[0]), 4), round(float(p[1]), 4), int(fam)])
        if len(mis) != s.energy:
            raise AssertionError(f"M2 counts {len(mis)} mismatches, the sampler {s.energy}.")
        return {
            "label": self.label, "attempt": int(s.attempts), "sweeps": s.attempts / self.n,
            "energy": int(s.energy), "n_tiles": int(s.n_tiles), "n_vertices": int(self.n),
            "tiles": [[round(float(x), 4), round(float(y), 4), int(i), int(j)]
                      for (x, y), (_, i, j) in zip(base, t)],
            "mismatches": mis,
            "perp": [[round(float(x), 4), round(float(y), 4), int(k), int(o)]
                     for (x, y), k, o in zip(h, s.idx, outside)],
            "phason": [round(float(v), 4) for v in phason],
            "vertices": [[round(float(x), 4), round(float(y), 4)] for x, y in self.positions()],
            "outside": int(outside.sum()),
            "W2": float(s.width()),
            "mean_index": float(s.mean_index()),
            "hash": array_hash(s),
        }

    def light_frame(self):
        """The tiles and the red edges only, for a saved run (about a third of a frame)."""
        f = self.frame()
        return {k: f[k] for k in ("attempt", "energy", "tiles", "mismatches", "hash")}

    def info(self):
        """What does not change during the run: cell outline, windows, the configuration."""
        r = np.array(cell_matrix(self.sampler.periods), dtype=float)
        polys = window_polygons([tuple(c) for c in self.sampler._columns])
        return {"format": CONSOLE_FORMAT, "config": dict(self.config), "n_vertices": self.n,
                "n_tiles": int(self.sampler.n_tiles), "cell": [r[:, 0].tolist(), r[:, 1].tolist()],
                "basis": [list(e) for e in E_PAR],
                "windows": {str(k): [[round(x, 6), round(y, 6)] for x, y in p] for k, p in polys.items()},
                "engine": "M6 runner (src/annealing/runner.anneal) on the compiled M5 sampler",
                "published": published_curve(),
                "sampler": self.sampler.name}

    def status(self):
        return {"label": self.label, "attempt": int(self.attempts), "sweeps": self.attempts / self.n,
                "energy": int(self.sampler.energy), "finished": self.finished,
                "remaining": self.remaining(), "passages": list(self.passages),
                "stage_log": list(self.stage_log), "n_readings": len(self.readings),
                "zones": {k: {"slots": z["slots"], "how": z["how"]} for k, z in self.zones.items()},
                "counts": self.sampler.counts}

    def record(self, provenance=None):
        """The run as a file: configuration, every change with its attempt, every reading,
        and the final state's hash. ``replay`` makes it again from this alone."""
        rec = {"format": CONSOLE_FORMAT, "config": dict(self.config), "n_vertices": self.n,
               "info": self.info(), "reading_fields": list(self.READING_FIELDS), "events": [dict(e) for e in self.events],
               "readings": [list(r) for r in self.readings], "passages": list(self.passages),
               "stage_log": list(self.stage_log), "keyframes": list(self.keyframes),
               "final": {"attempt": int(self.attempts), "energy": int(self.sampler.energy),
                         "hash": array_hash(self.sampler), "remaining": self.remaining()}}
        if provenance:
            rec["provenance"] = provenance
        return rec


_DIR = None


def published_curve():
    """Tang and Jaric's fitted energy per tile at infinite size and zero strain, Eqs. 6.12
    (beta < 1) and 6.11 (1 < beta < 4), as M5 checked them (scripts/m5/targets.py). Drawn
    on the console's energy-temperature plot for orientation only: a cooling run of finite
    length on a finite cell is not equilibrium at infinite size (M5, M6)."""
    try:
        from scripts.m5.targets import published_energy
    except ImportError:
        return None
    betas = [0.05 * k for k in range(0, 81)]
    return {"source": "Tang and Jaric 1990, Eqs. 6.11 and 6.12 (fits; infinite size, zero strain)",
            "points": [[round(b, 4), round(published_energy(b), 6)] for b in betas]}


def direction_table():
    """direction_table()[family, 0] = slot of +e_family in the sampler's neighbour table."""
    global _DIR
    if _DIR is None:
        from ..sampler.fast import direction
        _DIR = np.array([[direction(f, 1), direction(f, -1)] for f in range(5)], dtype=np.int64)
    return _DIR


# ---------------------------------------------------------------------- replay and script
def check_events(rec):
    if rec.get("format") != CONSOLE_FORMAT:
        raise ValueError(f"Not a console run ({rec.get('format')!r}; expected {CONSOLE_FORMAT}).")
    for k, ev in enumerate(rec["events"]):
        if ev.get("kind") not in KINDS:
            raise ValueError(f"Event {k} has the kind {ev.get('kind')!r}, which this reader does not know.")


def replay(rec):
    """Make a recorded console run again from its configuration and events alone.

    Returns {"ok", "differences", "run"}. Every reading, every passage, every finished stage
    and the final hash must agree: whole numbers and the hash exactly, widths and positions
    within 1e-9 (``session.same_record``), so a run recorded on Linux replays on Windows."""
    check_events(rec)
    cfg = rec["config"]
    n = rec["n_vertices"]
    events = rec["events"]
    if not events or events[0]["kind"] != "plan" or events[0]["attempt"] != 0:
        raise ValueError("A console run starts with its plan at attempt 0.")
    run = AnnealRun(cell=cfg["cell"], seed=cfg["seed"], start=cfg["start"], hot_sweeps=cfg["hot_sweeps"],
                    rule=cfg["rule"], read_every=cfg["read_every"], stages=events[0]["stages"],
                    label=cfg["label"], target=cfg["target"])
    diffs = []
    for ev in events[1:]:
        gap = ev["attempt"] - run.attempts
        if gap < 0 or gap % n:
            raise ValueError(f"Event at attempt {ev['attempt']} is not on a whole sweep after {run.attempts}.")
        run.advance(gap // n)
        if run.attempts != ev["attempt"]:
            diffs.append(f"the plan ended at attempt {run.attempts} before the event at {ev['attempt']}")
            break
        if ev["kind"] == "plan":
            run.set_plan(ev["stages"])
        else:
            st = ev["stage"]
            zid, slots = run.brush(_how_again(ev["how"], run), st["hot_beta"], st["sweeps"], st["beta"],
                                   slots=ev["slots"])
            if slots != ev["slots"] or zid != ev["zone"]:
                diffs.append(f"brush at {ev['attempt']}: the zone made again differs from the recorded one")
    final = rec["final"]["attempt"]
    gap = final - run.attempts
    if gap < 0 or gap % n:
        raise ValueError("The final attempt is not on a whole sweep.")
    run.advance(gap // n)
    again = run.record()
    for key in ("events", "readings", "passages", "stage_log", "keyframes", "final"):
        if not same_record(again[key], rec[key]):
            diffs.append(_first_difference(key, rec[key], again[key]))
    return {"ok": not diffs, "differences": diffs, "run": run}


def _how_again(how, run):
    """A brush description that makes the same zone again: a disc by its centre slot."""
    if how["mode"] == "disc":
        pos = run.positions(reduced=False)[how["centre_slot"]]
        return {"mode": "disc", "x": float(pos[0]), "y": float(pos[1]), "fraction": how["fraction"]}
    return how


def _first_difference(key, a, b):
    if isinstance(a, list) and isinstance(b, list):
        for k, (x, y) in enumerate(zip(a, b)):
            if not same_record(x, y):
                return f"{key}[{k}]: recorded {x!r}, made again {y!r}"
        return f"{key}: recorded {len(a)} entries, made again {len(b)}"
    return f"{key}: recorded {a!r}, made again {b!r}"


def scripted(rec):
    """The run of a record made with M6's functions only, as a script would: one
    ``make_sampler``, then for each part between two changes one ``anneal`` of an M6
    ``Schedule`` (with ``disc_zone`` for a disc brush), readings at the same attempt numbers.

    It shares no code with ``AnnealRun.advance``. Returns readings, passages and the final hash
    in the record's form, so the acceptance test compares them field by field."""
    check_events(rec)
    cfg = rec["config"]
    if cfg["target"] is not None and cfg["target"] != LOWEST_PERIODIC:
        raise ValueError("The script times passages to M6's target only.")
    state = open_source(f"cell-{cfg['cell']}", ROOT)
    if cfg["start"] == "half-turn":
        state = half_turn(state)
    sampler = make_sampler(state, cfg["seed"], cfg["hot_sweeps"])
    n = sampler.n
    counter = WindowCounter(sampler)
    step = cfg["read_every"] * n

    def observe(s):
        return [int(s.attempts), None, int(s.energy), round(float(s.width()), 12),
                int(counter.outside(s)), round(float(s.mean_index()), 12), int(s.counts["ACCEPTED"]), None]

    readings = [observe(sampler)]
    events = rec["events"]
    final = rec["final"]["attempt"]
    ends = [ev["attempt"] for ev in events[1:]] + [final]
    target = cfg["target"]
    passages, stage_energies, arrays = [], [], {}
    watch = None
    if target is not None:
        if sampler.energy <= target:
            passages.append({"from": 0, "at": 0, "moves": 0, "energy_before_damage": None})
        else:
            watch = (0, 0, None)
    plan = []
    for ev, until in zip(events, ends):
        if ev["kind"] == "plan":
            plan = [dict(st) for st in ev["stages"]]
        else:
            how = ev["how"]
            if how["mode"] == "disc":
                arrays[ev["zone"]] = disc_zone(sampler, how["fraction"], centre_slot=how["centre_slot"])
            else:
                arr = np.zeros(n, dtype=np.int32)
                arr[ev["slots"]] = 1
                arrays[ev["zone"]] = arr
            plan = [dict(ev["stage"])] + plan
        length = (until - ev["attempt"]) // n          # whole sweeps until the next change
        rest = []
        for st in plan:
            k = min(st["sweeps"], length)
            length -= k
            if k:
                st.setdefault("_e0", int(sampler.energy))     # energy when this stage began
                beta, hot = beta_in(st["beta"]), beta_in(st.get("hot_beta"))
                heats = st.get("zone") is not None
                start = sampler.attempts
                grid = list(range((start // step + 1) * step, start + k * n + 1, step))
                moves_before = sampler.counts["ACCEPTED"]
                res = anneal(sampler, S.Schedule("part", (S.Stage(beta, k, hot),)),
                             target=target if (watch and not heats) else None, rule=cfg["rule"],
                             zone=arrays.get(st.get("zone")), readings=[g - start for g in grid],
                             observe=observe)
                for row in res["observed"]:
                    row[1] = beta_out(beta)
                    row[7] = st.get("zone")
                    readings.append(row)
                if watch and not heats and res["first_passage"] is not None:
                    passages.append({"from": watch[0], "at": start + res["first_passage"],
                                     "moves": moves_before - watch[1] + res["first_passage_moves"],
                                     "energy_before_damage": watch[2]})
                    watch = None
            if k == st["sweeps"]:                       # this stage is finished
                stage_energies.append(int(sampler.energy))
                if st.get("zone") is not None and target is not None:
                    if sampler.energy <= target:
                        passages.append({"from": sampler.attempts, "at": sampler.attempts, "moves": 0,
                                         "energy_before_damage": st.get("_e0")})
                        watch = None
                    else:
                        watch = (sampler.attempts, sampler.counts["ACCEPTED"], st.get("_e0"))
            else:
                rest.append(dict(st, sweeps=st["sweeps"] - k))
        plan = rest
    return {"readings": readings, "passages": passages, "hash": array_hash(sampler),
            "energy": int(sampler.energy), "attempt": int(sampler.attempts),
            "stage_energies": stage_energies}


# ---------------------------------------------------------------------- two runs compared
def compare(run_a, run_b):
    """Tiles of A that B does not have, after the shift of the whole tiling that makes them
    agree best (plan, lab leftovers: "two runs are compared after removing a shift of the whole
    tiling, or a shifted copy reads as all different"). Shifts tried: those that keep every
    vertex index (zero-sum integer vectors, M4 ``shift``), taking a vertex of A of the lowest
    index present onto each vertex of B with the same index."""
    if run_a.config["cell"] != run_b.config["cell"]:
        raise ValueError("Two runs are compared on the same cell only.")
    sa, sb = run_a.sampler.to_state(), run_b.sampler.to_state()
    reduce = sa._reduce
    faces_a = {(reduce(tuple(b)), i, j) for b, i, j in sa.faces}
    faces_b = [(tuple(b), i, j) for b, i, j in sb.faces]
    lowest = min(sum(v) for v in sa.slot_vert)
    anchor = next(v for v in sa.slot_vert if sum(v) == lowest)
    best = (-1, None)
    for v in sb.slot_vert:
        if sum(v) != lowest:
            continue
        d = tuple(x - y for x, y in zip(anchor, v))
        same = sum((reduce(tuple(x + y for x, y in zip(b, d))), i, j) in faces_a for b, i, j in faces_b)
        if same > best[0]:
            best = (same, d)
    same, d = best
    if d is None:          # B has no vertex of A's lowest index: nothing matches under a shift
        d = (0, 0, 0, 0, 0)
        same = 0
    shifted_b = {(reduce(tuple(x + y for x, y in zip(b, d))), i, j) for b, i, j in faces_b}
    epar = np.array(E_PAR)
    only_a = []
    for b, i, j in sa.faces:
        if (reduce(tuple(b)), i, j) not in shifted_b:
            p = np.array(b, dtype=float) @ epar
            c = p + (epar[i] + epar[j]) / 2
            p = p + (run_a._reduce(c[None])[0] - c)
            only_a.append([round(float(p[0]), 4), round(float(p[1]), 4), int(i), int(j)])
    only_b = []
    for b, i, j in faces_b:
        if (reduce(tuple(x + y for x, y in zip(b, d))), i, j) not in faces_a:
            p = np.array(b, dtype=float) @ epar
            c = p + (epar[i] + epar[j]) / 2
            p = p + (run_b._reduce(c[None])[0] - c)
            only_b.append([round(float(p[0]), 4), round(float(p[1]), 4), int(i), int(j)])
    return {"shift": list(d), "same": int(same), "n_tiles": len(faces_b), "only_a": only_a,
            "only_b": only_b, "different": len(only_a)}


# ---------------------------------------------------------------------- peaks and spot phases
_PEAKS = {}


def _perp_vector(state, m):
    """The perpendicular wave vector a of the peak m: 2 pi m.n - Q.r(n) = a.h~(n) + b sum(n),
    solved exactly as M2's ``ideal_peak_height`` does (zero strain: a = Q_perp of Tang and
    Jaric Eq. 2.20)."""
    from ..measures.fourier import _EPAR, peak_vector
    from ..measures.perp import perp_map, resolve_strain
    columns = np.array(perp_map(resolve_strain(state, "auto")))
    q = peak_vector(state, m)
    target = 2 * math.pi * np.array(m, dtype=float) - _EPAR @ q
    design = np.column_stack([columns, np.ones(5)])
    sol = np.linalg.lstsq(design, target, rcond=None)[0]
    return np.array(sol[:2])


def peak_list(run, qmax=10.0, i0_min=0.01, span=3):
    """Peaks of the cell for the plot of I/I0 against |Q_perp|^2: every m with entries from
    -span to span (m4 = 0) whose wave vector is not zero and below ``qmax``, whose ideal height
    (M2's ``ideal_peak_height``: vertices filling the windows uniformly) is at least ``i0_min``;
    one m per wave vector, Q and -Q counted once. Cached per cell."""
    from ..measures.fourier import ideal_peak_height, peak_vector
    key = run.config["cell"]
    if key in _PEAKS:
        return _PEAKS[key]
    state = open_source(f"cell-{key}", ROOT)
    seen, out = set(), []
    rng = range(-span, span + 1)
    for m in ((a, b, c, d, 0) for a in rng for b in rng for c in rng for d in rng):
        q = peak_vector(state, m)
        size = float(np.hypot(*q))
        if size < 1e-6 or size > qmax:
            continue
        k1, k2 = tuple(np.round(q, 6)), tuple(np.round(-q, 6))
        if k1 in seen or k2 in seen:
            continue
        i0 = ideal_peak_height(state, m, samples=24)
        seen.add(k1)
        if i0 < i0_min:
            continue
        a = _perp_vector(state, m)
        out.append({"m": list(m), "Q": [float(q[0]), float(q[1])], "q": size,
                    "qperp2": float(a @ a), "I0": i0})
    out.sort(key=lambda p: p["qperp2"])
    _PEAKS[key] = out
    return out


def peaks(run):
    """I/I0 of every listed peak for the run now: I from M2's ``structure_factor`` on the M1
    state of the sampler, I0 the ideal height of the same peak. Shown, not fitted: what the
    fall-off with |Q_perp|^2 measures is a question for M5 (plan, lab leftovers)."""
    from ..measures.fourier import structure_factor
    table = peak_list(run)
    heights = structure_factor(run.sampler.to_state(), [p["Q"] for p in table])
    return {"attempt": int(run.attempts), "peaks": [dict(p, I=float(h), ratio=float(h / p["I0"]))
                                                    for p, h in zip(table, heights)]}


def spot_phase(run, m, radius=2.5):
    """Local phase of the spot m round every tile (geometric phase analysis, Hytch, Snoeck and
    Kilaas 1998, Ultramicroscopy 74, 131): A_t = sum over vertices of w(d) exp(i Q.r), with a
    Gaussian weight w(d) = exp(-d^2 / (2 radius^2)) of the distance d from the tile's centre
    (all periodic images within 3 radii), and the phase of A_t against the whole sample's
    amplitude F. Returns per tile [phase in (-pi, pi], |A_t| / sum w]. The radius is a choice
    of display (how local the phase is), not physics."""
    from ..measures.fourier import peak_vector
    radius = float(radius)
    if not 0.5 <= radius <= 12:
        raise ValueError("The radius lies between 0.5 and 12 edge lengths.")
    s = run.sampler
    state = s.to_state()
    q = np.array(peak_vector(state, m))
    pos = s.coord.astype(float) @ np.array(E_PAR)
    wave = np.exp(1j * (pos @ q))
    total = wave.sum()
    f = run.frame()
    e = np.array(E_PAR)
    centres = np.array([[x, y] for x, y, _, _ in f["tiles"]]) + np.array([(e[i] + e[j]) / 2 for _, _, i, j in f["tiles"]])
    r = np.array(cell_matrix(s.periods), dtype=float)
    vred = run._reduce(pos)
    out = []
    for start in range(0, len(centres), 256):
        c = centres[start:start + 256]
        amp = np.zeros(len(c), dtype=complex)
        wsum = np.zeros(len(c))
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                img = vred + a * r[:, 0] + b * r[:, 1]
                d2 = ((c[:, None, :] - img[None, :, :]) ** 2).sum(axis=2)
                w = np.exp(-d2 / (2 * radius * radius)) * (d2 <= 9 * radius * radius)
                amp += w @ wave
                wsum += w.sum(axis=1)
        rel = amp * np.conj(total) / max(abs(total), 1e-12)
        for z, ws in zip(rel, wsum):
            out.append([round(float(np.angle(z)), 4), round(float(abs(z) / ws) if ws else 0.0, 4)])
    return {"m": list(m), "Q": [float(q[0]), float(q[1])], "radius": radius, "attempt": int(s.attempts),
            "F": float(abs(total) / len(pos)), "tiles": out}


__all__ = ["AnnealRun", "CONSOLE_FORMAT", "CELLS", "compare", "preset", "replay", "scripted",
           "array_hash", "peaks", "peak_list", "spot_phase"]
