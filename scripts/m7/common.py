"""Helpers shared by the M7 scripts: the layouts, one run from a plain description, a store.

A *layout* is a system with its obstacle: a periodic cell of Tang and Jaric or a round patch
with an open rim, with a pore (tiles removed), a pinned region (same tiles, frozen) or
nothing. Every layout is built from the ideal tiling of its cell and checked when built.

A run is described by a dict of plain values (``spec``), as in M6. Finished runs are kept in
``data/m7/runs/<condition>.jsonl`` (not in git), one line per run, so that a script stopped
by a restart of the machine goes on where it was. Seeds are the text
"m7/<part>/<condition>/<number>"; pilot runs use the part name "pilot".

Every run ends with the checks the exit test counts (``checks`` in the result): the energy
recounted from nothing, the class lists of the rejection-free sampler recomputed, the
ribbon data that flips cannot change compared with the start, the ribbon balance, and the
labels of the wall vertices.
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

from scripts.m5.common import CELLS, start_state  # noqa: E402
from src.lattice import obstacles as O  # noqa: E402
from src.measures import ribbons as R  # noqa: E402
from src.measures.local_order import local_order, penrose_peaks  # noqa: E402
from src.measures.perp import perp_width, window_report  # noqa: E402
from src.sampler.fast.open import OpenSampler  # noqa: E402

DATA = ROOT / "data" / "m7"
RUNS = DATA / "runs"
LOGS = ROOT / "docs" / "m7" / "logs"
STORE_PREFIX = ""

BINS = 12                 # distance bins of width 1 edge length; the last one takes the rest
NEAR = 2.0                # "near a wall": within two edge lengths of it

MIDDLE = (0.5, 0.5)
FOUR = ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75))


def disc(radius, at=MIDDLE):
    return ("disc", at[0], at[1], radius)


# name: (cell tiles, patch radius or None, kind, shapes). kind "none": the shapes only mark
# where the wall of the matching obstacle would stand (a virtual wall, for like-for-like
# distances in the clean control).
LAYOUTS = {
    "clean":      (1364, None, "none", (disc(6.0),)),
    "pore_s":     (1364, None, "pore", (disc(3.0),)),
    "pore_m":     (1364, None, "pore", (disc(6.0),)),
    "pore_l":     (1364, None, "pore", (disc(10.0),)),
    "pin_s":      (1364, None, "pin", (disc(3.0),)),
    "pin_m":      (1364, None, "pin", (disc(6.0),)),
    "pin_l":      (1364, None, "pin", (disc(10.0),)),
    "pore_4s":    (1364, None, "pore", tuple(disc(3.0, at) for at in FOUR)),
    "pin_4s":     (1364, None, "pin", tuple(disc(3.0, at) for at in FOUR)),
    "pore_ell":   (1364, None, "pore", (("ellipse", 0.5, 0.5, 10.392, 3.464, 30.0),)),
    "clean_521":  (521, None, "none", (disc(3.7),)),
    "pore_521":   (521, None, "pore", (disc(3.7),)),
    "pin_521":    (521, None, "pin", (disc(3.7),)),
    "patch":      (3571, 20.0, "none", (disc(6.0),)),
    "patch_pore": (3571, 20.0, "pore", (disc(6.0),)),
    "patch_pin":  (3571, 20.0, "pin", (disc(6.0),)),
}

_BUILT = {}


class Layout:
    """A built layout: the start state and everything about it that never changes."""

    def __init__(self, name):
        tiles, patch_radius, kind, shapes = LAYOUTS[name]
        self.name, self.cell_tiles, self.kind, self.shapes = name, tiles, kind, shapes
        cell = start_state(tiles).copy()
        periods = cell.periods
        if patch_radius is None:
            state = cell
            self.periods = periods
            shape_periods = periods
        else:
            state = O.round_patch(cell, MIDDLE, patch_radius)
            self.periods = None
            shape_periods = periods           # shapes are placed in the cell's coordinates
        centres = O.tile_centres(state)
        sets, taken = [], np.zeros(len(centres), dtype=bool)
        for shape in shapes:
            centre = O.shape_centre(shape, shape_periods)
            d = O.wrap(centres - centre, self.periods)
            if shape[0] == "disc":
                hit = (d * d).sum(axis=1) < shape[3] ** 2
            else:
                _, _, _, a, b, angle = shape
                c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
                x, y = d[:, 0] * c + d[:, 1] * s, -d[:, 0] * s + d[:, 1] * c
                hit = (x / a) ** 2 + (y / b) ** 2 < 1.0
            hit &= ~taken
            chosen = O.tidy_tiles(state, [int(t) for t in np.nonzero(hit)[0]])
            taken[chosen] = True
            sets.append(chosen)
        rim = O.rim(state) if self.periods is None else None
        walls = O.walls(state, sets)
        self.wall_mid = np.concatenate([w["midpoints"] for w in walls])
        self.wall_vertices = sorted({low for w in walls for low, _ in w["edges"]})
        self.rim_mid = rim["midpoints"] if rim else np.zeros((0, 2))
        self.obstacle_tiles = sum(len(s) for s in sets)
        if kind == "pore":
            for chosen in sets:
                for t in chosen:
                    state.remove_tile(t)
        elif kind == "pin":
            for chosen in sets:
                for t in chosen:
                    state.pin(t)
        self.counts = O.check_layout(state)
        self.state = state
        self.n = state.n_vertices
        probe = OpenSampler(state, 0.0, seed="probe")
        self.start_energy = probe.energy
        table = R.ribbons(probe.faces(), self.periods, state.index_offset)
        self.invariants = R.invariants(table)
        self.bound = R.lower_bound(table)
        self.start_net = self.net_by_end(table)
        self.closed_ribbons = sum(1 for r in table if r.closed)
        self.open_ribbons = len(table) - self.closed_ribbons
        # shared edges of the start state per distance bin and per zone (the normalisers)
        mids = np.array([np.array(low, dtype=float) @ np.array(O.E_PAR) + 0.5 * np.array(O.E_PAR)[f]
                         for (low, f), on in state.edge_tiles.items() if len(on) == 2])
        self.shared_edges = len(mids)
        dw, dr = self.distances(mids)
        self.edges_by_bin = np.bincount(np.minimum(dw.astype(int), BINS), minlength=BINS + 1)
        self.edges_by_zone = self.zone_counts(dw, dr)
        self.peaks = penrose_peaks(state if self.periods is None else cell)
        self.order_at = None

    @staticmethod
    def net_by_end(table):
        """{(family, first rung, last rung): net side} of the open ribbons."""
        return {(r.family, r.rungs[0], r.rungs[-1]): r.net for r in table if not r.closed}

    def distances(self, points):
        """Distance of each point to the nearest wall edge and to the nearest rim edge
        (infinity where there is no rim)."""
        points = np.atleast_2d(points)
        if not len(points):
            return np.zeros(0), np.zeros(0)
        dw = np.full(len(points), np.inf)
        for k in range(0, len(self.wall_mid), 64):
            block = self.wall_mid[k:k + 64]
            d = O.wrap((points[:, None, :] - block[None, :, :]).reshape(-1, 2), self.periods)
            dw = np.minimum(dw, np.hypot(d[:, 0], d[:, 1]).reshape(len(points), -1).min(axis=1))
        dr = np.full(len(points), np.inf)
        if len(self.rim_mid):
            d = points[:, None, :] - self.rim_mid[None, :, :]
            dr = np.hypot(d[..., 0], d[..., 1]).min(axis=1)
        return dw, dr

    @staticmethod
    def zone_counts(dw, dr):
        wall = dw < NEAR
        rim = (dr < NEAR) & ~wall
        return [int(wall.sum()), int(rim.sum()), int(len(dw) - wall.sum() - rim.sum())]

    def damage_zone(self, sampler, reach):
        """Zone 1: vertices within ``reach`` of the wall; zone 0: the rest."""
        dw, _ = self.distances(sampler.positions())
        return (dw < reach).astype(np.int32)


def layout(name):
    if name not in _BUILT:
        _BUILT[name] = Layout(name)
    return _BUILT[name]


def hot_sweeps(lay):
    """As in M6: max(200, tiles of the cell) sweeps at infinite temperature."""
    return max(200, lay.cell_tiles if lay.periods is not None else lay.counts["tiles"])


def beta_of(value):
    return math.inf if value == "inf" else float(value)


def measure(lay, sampler, what=()):
    """The reading taken at the end of a run (and, without ``what``, at every reading)."""
    points = sampler.bad_edge_points()
    dw, dr = lay.distances(points)
    out = {"E": sampler.energy,
           "by_bin": np.bincount(np.minimum(dw.astype(int), BINS), minlength=BINS + 1).tolist(),
           "by_zone": lay.zone_counts(dw, dr)}
    if "ribbons" in what:
        table = R.ribbons(sampler.faces(), lay.periods, lay.state.index_offset)   # checks the balance
        net = lay.net_by_end(table)
        changed = sum(1 for k, v in net.items() if v != lay.start_net[k])
        out["ribbons"] = {
            "invariants_ok": R.invariants(table) == lay.invariants,
            "mismatches": sum(r.plus + r.minus for r in table),
            "with_pair": sum(1 for r in table if r.plus and r.minus),
            "pairs": sum(min(r.plus, r.minus) for r in table),
            "unpaired": sum(abs(r.net) for r in table),
            "net_changed": changed,
            "closed_rule_ok": all(2 * r.net == r.lean_sum for r in table if r.closed),
            "closed_with_net": sum(1 for r in table if r.closed and r.net),
            "open_with_net": sum(1 for r in table if not r.closed and r.net),
            "bound": R.lower_bound(table),
        }
    if "walls" in what:
        # a wall vertex can never flip, so its stored label must be the one of the start
        slot = {tuple(int(x) for x in c) for c in sampler.coord}
        out["wall_labels_ok"] = lay.kind == "none" or all(v in slot for v in lay.wall_vertices)
    if "window" in what:
        state = sampler.to_state()
        rep = window_report(state, "minimax")
        out["window"] = {"excess": rep["excess"], "outside_mean": window_report(state, "mean")["outside"]}
        out["W2"] = perp_width(state)["W2"]
    if "order" in what:
        pos = sampler.positions()
        pick = np.arange(0, len(pos), 3)
        psi = local_order(pos, lay.peaks, at=pos[pick], periods=lay.periods)
        d, _ = lay.distances(pos[pick])
        b = np.minimum(d.astype(int), BINS)
        out["order_sum"] = np.bincount(b, weights=psi, minlength=BINS + 1).tolist()
        out["order_n"] = np.bincount(b, minlength=BINS + 1).tolist()
        out["order_mean"] = float(psi.mean())
    return out


def one_run(spec):
    """Carry out one run. spec keys:

    layout, seed (text), start ("hot" | "ideal"),
    damage ({"reach": r, "sweeps": k, "rest": beta}): vertices within r of the wall are held
      at beta = 0 for k sweeps while the rest is at ``rest``; done before the stages,
    stages ([[beta, sweeps], ...], "inf" for zero temperature),
    stop (a target energy: the run ends at the flip that first reaches it; one stage only),
    ladder (True: one stage; the attempt at which each energy below the starting one is
      first reached is recorded, down to the lowest reached before the stage ends),
    readings ({"after": sweeps, "every": sweeps, "count": k}): readings during the LAST
      stage, summed over the run (mean energy, mismatches per distance bin and per zone),
    final (measures read at the end: "ribbons", "window", "order").
    A sweep is n attempts, n the number of vertices of the layout.
    """
    t0 = time.time()
    lay = layout(spec["layout"])
    sampler = OpenSampler(lay.state, 0.0, seed=spec["seed"])
    n = sampler.n
    out = {"seed": spec["seed"], "n": n}
    if spec.get("start", "hot") == "hot":
        sampler.advance(hot_sweeps(lay) * n)
    out["hot_energy"] = sampler.energy
    if spec.get("damage"):
        d = spec["damage"]
        sampler.set_zones(lay.damage_zone(sampler, d["reach"]), [beta_of(d["rest"]), 0.0])
        out["damage_vertices"] = int(sampler.zone.sum())
        sampler.advance(int(d["sweeps"]) * n)
        out["damage_energy"] = sampler.energy
        sampler.set_zones(np.zeros(n, dtype=np.int32), [0.0])
    begin = sampler.time
    stages = spec["stages"]
    out["stage_energy"] = []
    if spec.get("ladder"):
        if len(stages) != 1:
            raise ValueError("A ladder run has one stage.")
        sampler.set_beta(beta_of(stages[0][0]))
        end = begin + int(stages[0][1]) * n
        passage, target = {}, sampler.energy - 1
        while sampler.time < end and target >= 0:
            if not sampler.run_until(target, end - sampler.time):
                break
            for e in range(sampler.energy, target + 1):
                passage[str(e)] = sampler.time - begin
            target = sampler.energy - 1
        if sampler.time < end and target < 0:
            pass                        # energy 0 reached: nothing lower exists
        out["passage"] = passage
        out["lowest_reached"] = min((int(k) for k in passage), default=None)
        out["attempts"] = int(stages[0][1]) * n
        out["end_time"] = sampler.time - begin
    elif spec.get("stop") is not None:
        if len(stages) != 1:
            raise ValueError("A run that stops at its first passage has one stage.")
        sampler.set_beta(beta_of(stages[0][0]))
        moves = sampler.moves
        hit = sampler.run_until(int(spec["stop"]), int(stages[0][1]) * n)
        out["first_passage"] = sampler.time - begin if hit else None
        out["first_passage_moves"] = sampler.moves - moves if hit else None
        out["attempts"] = int(stages[0][1]) * n
    else:
        for k, (beta, sweeps) in enumerate(stages):
            sampler.set_beta(beta_of(beta))
            last = k == len(stages) - 1
            if last and spec.get("readings"):
                r = spec["readings"]
                sampler.advance(int(r["after"]) * n)
                e_sum, bins, zones = 0.0, np.zeros(BINS + 1), np.zeros(3)
                e_sq, e_half = 0.0, [0.0, 0.0]
                for k_read in range(int(r["count"])):
                    sampler.advance(int(r["every"]) * n)
                    m = measure(lay, sampler)
                    e_sum += m["E"]
                    e_half[2 * k_read // int(r["count"])] += m["E"]
                    e_sq += m["E"] ** 2
                    bins += m["by_bin"]
                    zones += m["by_zone"]
                c = int(r["count"])
                out["readings"] = {"count": c, "E": e_sum / c, "E2": e_sq / c,
                                   "E_halves": [2 * e_half[0] / c, 2 * e_half[1] / c],
                                   "by_bin": (bins / c).tolist(), "by_zone": (zones / c).tolist()}
            else:
                sampler.advance(int(sweeps) * n)
            out["stage_energy"].append(sampler.energy)
    fresh = sampler.verify()
    out["final_energy"] = sampler.energy
    out["final"] = measure(lay, sampler, ("ribbons", "walls") + tuple(spec.get("final", ())))
    rib = out["final"]["ribbons"]
    out["checks"] = {"recount": fresh == sampler.energy,
                     "ribbon_count": rib["mismatches"] == sampler.energy,
                     "invariants": rib["invariants_ok"],
                     "closed_rule": rib["closed_rule_ok"],
                     "walls": out["final"].get("wall_labels_ok", True),
                     "tiles": len(sampler.tiles()) == lay.counts["tiles"]}
    out["moves"] = sampler.moves
    out["by_delta"] = {str(k): v for k, v in sampler.moves_by_delta.items()}
    out["seconds"] = round(time.time() - t0, 3)
    return out


def rebuild(spec):
    """The sampler of a finished run in its final state (runs are deterministic). Not for
    runs with ``stop`` or ``readings``."""
    lay = layout(spec["layout"])
    sampler = OpenSampler(lay.state, 0.0, seed=spec["seed"])
    n = sampler.n
    if spec.get("start", "hot") == "hot":
        sampler.advance(hot_sweeps(lay) * n)
    if spec.get("damage"):
        d = spec["damage"]
        sampler.set_zones(lay.damage_zone(sampler, d["reach"]), [beta_of(d["rest"]), 0.0])
        sampler.advance(int(d["sweeps"]) * n)
        sampler.set_zones(np.zeros(n, dtype=np.int32), [0.0])
    for beta, sweeps in spec["stages"]:
        sampler.set_beta(beta_of(beta))
        sampler.advance(int(sweeps) * n)
    return sampler


def run_m6(spec):
    """One run of M6's own code (the compiled sampler of M5/M6), for the control."""
    from scripts.m6.common import one_run as m6_one_run
    return m6_one_run(spec)


def run_condition(condition, specs, workers=4, log=None, runner=one_run):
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
        t0 = time.time()
        with open(path, "a") as f, Pool(workers) as pool:
            for r in pool.imap_unordered(runner, todo, chunksize=max(1, len(todo) // (workers * 8))):
                done[r["seed"]] = r
                f.write(json.dumps(r) + "\n")
                f.flush()
        if log:
            log(f"    [{condition}: {len(todo)} runs in {time.time() - t0:.0f} s]")
    return [done[s["seed"]] for s in specs]


def seeds(part, condition, count):
    return [f"m7/{part}/{condition}/{k}" for k in range(count)]
