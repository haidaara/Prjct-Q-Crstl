"""Stage L5 of the lab studio: the obstacle editor and the ribbon view.

What it is. A tiling of M7 with pores and pinned regions placed by hand, its ribbons, and a run
on it: hot start, a plan of temperatures, damage next to the walls. Nothing here is new physics:

* obstacles are cut with M7's own functions (``src.lattice.obstacles``): the tiles of the ideal
  tiling whose centre lies in a shape, tidied, checked by ``check_layout``;
* every move is made by M7's sampler (``src.sampler.fast.open.OpenSampler``);
* every ribbon number is read by M7's measure (``src.measures.ribbons``), which asserts the
  balance 2 net + exit - entry = D for every ribbon each time it is called.

This module names the ribbons, cuts the plan into pieces, records what the page did, and puts
positions into the cell for drawing.

Names. Crossing a ribbon of family a changes the label n_a by one, so a ribbon is the line
between n_a = k and n_a = k + 1 (de Bruijn 1981). On a periodic cell k counts modulo the number
of ribbons of the family, gcd of the two periods' a-components. A flip never moves a wall
vertex and never changes the labels round it, so family and line name a ribbon for the whole
run. A line cut by a pore falls into pieces a, b, c, ...; the two end rungs of a piece never
change, and they tell the pieces apart.

Why the path of a run is fixed. M7's sampler draws a new wait at every call, so the path of a run
depends on where it is cut into calls. The console therefore cuts it only at places the record
holds: one call per ``read_every`` sweeps counted from the start of each stage (``read_every`` =
0: one call per stage, as M7's production runs), one call for the hot start, one for a damage
stage. Playing, pausing and the speed change nothing, and a run with M7's layout, seed and
stages is M7's run (``lab-studio/tools/l5_scripted.py`` makes it with ``scripts/m7`` alone).
"""

from __future__ import annotations

import hashlib
import math
from collections import Counter
from pathlib import Path

import numpy as np

from ..lattice import obstacles as O
from ..lattice.state import E_PAR, PeriodReducer
from ..measures import ribbons as R
from ..sampler.fast.open import OpenSampler
from .console import beta_in, beta_out, stage_in
from .session import open_source, same_record

ROOT = Path(__file__).resolve().parents[2]
OBSTACLE_FORMAT = "qlab-obstacles/1"
KINDS = ("pore", "pin", "plan", "brush")
OBSTACLES = ("pore", "pin")
# name -> (tiles of the cell, radius of the round patch cut from it or None)
BASES = {"cell-76": (76, None), "cell-199": (199, None), "cell-521": (521, None), "cell-1364": (1364, None),
         "patch-1364-12": (1364, 12.0), "patch-3571-20": (3571, 20.0)}
FIBONACCI_K = {3571: 8}         # the parent cell of M7's patch is not one of the lab's own tilings
MIDDLE = (0.5, 0.5)
MAX_OBSTACLES = 12
MAX_OBSTACLE_SHARE = 0.6
MAX_READINGS = 50_000
MAX_KEYFRAMES = 40
MAX_SEED_LENGTH = 80
TIE = 1e-9
_E = np.array(E_PAR)
_PARENT = {}


def parent_cell(tiles):
    """The ideal periodic tiling (kept; callers copy it)."""
    if tiles not in _PARENT:
        if tiles in FIBONACCI_K:
            from ..lattice.approximant import fibonacci_cell, make_approximant
            _PARENT[tiles] = make_approximant(*fibonacci_cell(FIBONACCI_K[tiles]))
        else:
            _PARENT[tiles] = open_source(f"cell-{tiles}", ROOT)
    return _PARENT[tiles]


def m7_layouts():
    """M7's own 16 layouts (``scripts/m7/common.LAYOUTS``) in the form the editor uses."""
    from scripts.m7.common import LAYOUTS
    base = {v: k for k, v in BASES.items()}
    out = []
    for name, (tiles, patch, kind, shapes) in LAYOUTS.items():
        out.append({"name": name, "base": base[(tiles, patch)],
                    "obstacles": [{"kind": kind, "shape": list(s)} for s in shapes] if kind != "none" else []})
    return out


def m7_cooling(tiles, schedule):
    """M7's two cooling schedules for a tiling of ``tiles`` tiles (before any pore was cut):
    "fast" = beta 0 to 4 in 17 steps over N sweeps, "slow" = beta 0 to 8 in 33 steps over 4 N
    sweeps, both ending with 2 N sweeps at zero temperature (``scripts/m7/parts.cooling``)."""
    if schedule not in ("fast", "slow"):
        raise ValueError(f"Unknown schedule {schedule!r}: M7 cooled 'fast' or 'slow'.")
    steps, total = (17, tiles) if schedule == "fast" else (33, 4 * tiles)
    each, extra = divmod(total, steps)
    return ([{"beta": 0.25 * k, "sweeps": each + (k < extra)} for k in range(steps)]
            + [{"beta": "inf", "sweeps": 2 * tiles}])


# ---------------------------------------------------------------------- the layout
def _number(x, what, low, high):
    x = float(x)
    if not low <= x <= high:
        raise ValueError(f"{what} must lie between {low:g} and {high:g}: {x:g}.")
    return x


class Layout:
    """A tiling with its obstacles: the start state and everything about it that never changes."""

    def __init__(self, base, obstacles=(), recorded=None):
        """``obstacles``: [{"kind": "pore" | "pin", "shape": ...}], cut in this order from the
        ideal tiling; a tile inside two shapes belongs to the first. A shape is one of M7's
        tuples ("disc", fx, fy, radius), ("ellipse", fx, fy, a, b, degrees), the same with the
        centre given in the plane {"mode": "disc", "x", "y", "radius"} /
        {"mode": "ellipse", "x", "y", "a", "b", "angle"}, or ("tiles", serial, serial, ...) for
        tiles picked one by one. ``recorded``: the tile lists of a run file, used when they
        differ from the shapes only by tiles exactly on an outline (rounding, Linux/Windows)."""
        if base not in BASES:
            raise ValueError(f"Unknown tiling {base!r}; choose one of {', '.join(BASES)}.")
        if len(obstacles) > MAX_OBSTACLES:
            raise ValueError(f"At most {MAX_OBSTACLES} obstacles.")
        tiles, patch_radius = BASES[base]
        cell = parent_cell(tiles).copy()
        self.base, self.cell_periods = base, cell.periods
        state = cell if patch_radius is None else O.round_patch(cell, MIDDLE, patch_radius)
        self.periods = state.periods
        self.reduce = PeriodReducer(*self.periods) if self.periods else tuple
        self.size = state.n_tiles                                  # N of M7's schedules
        self.ideal = [state.face(t) for t in range(len(state.tile_base))]
        ideal_table = R.ribbons(self.ideal, self.periods, state.index_offset)
        rim = O.rim(state)["edges"]
        # number of lines of each family (periodic), or the smallest label (patch)
        if self.periods:
            self.lines = [math.gcd(self.periods[0][a], self.periods[1][a]) for a in range(5)]
        else:
            self.lines = None
            self.first_line = [min(r.rungs[0][0][a] for r in ideal_table if r.family == a) for a in range(5)]
        centres = O.tile_centres(state)
        self.obstacles, taken = [], set()
        self.owner = [-1] * len(self.ideal)                        # obstacle of each ideal tile
        self.added = set()                                         # tiles added by the tidying
        for k, ob in enumerate(obstacles):
            kind = ob.get("kind")
            if kind not in OBSTACLES:
                raise ValueError(f"An obstacle is a pore or a pin, not {kind!r}.")
            shape = self._shape(ob["shape"])
            hit, margin = self._hit(shape, centres)
            if recorded is not None:
                listed = set(int(t) for t in recorded[k])
                chosen = self._chosen(state, hit, taken)
                if listed != chosen:
                    ties = {t for t in range(len(centres)) if abs(margin[t]) < TIE}
                    core = {t for t in range(len(centres)) if hit[t]} - ties
                    options = [self._chosen(state, self._mask(core | (ties & listed)), taken)]
                    if listed not in options:
                        raise ValueError(f"Obstacle {k + 1}: the recorded tiles are not those of its shape.")
                    hit, chosen = self._mask(core | (ties & listed)), listed
            else:
                chosen = self._chosen(state, hit, taken)
            if not chosen:
                raise ValueError(f"Obstacle {k + 1} holds no tile: no free tile centre lies inside it.")
            self.added |= chosen - {t for t in range(len(hit)) if hit[t]}
            taken |= chosen
            for t in chosen:
                self.owner[t] = k
            self.obstacles.append({"kind": kind, "shape": shape, "tiles": sorted(chosen)})
        if len(taken) > MAX_OBSTACLE_SHARE * len(self.ideal):
            raise ValueError(f"The obstacles hold {len(taken)} of {len(self.ideal)} tiles; at most "
                             f"{MAX_OBSTACLE_SHARE:.0%} are allowed.")
        sets = [ob["tiles"] for ob in self.obstacles]
        walls = O.walls(state, sets)
        mids = [w["midpoints"] for w in walls]
        self.wall_mid = np.concatenate(mids) if mids else np.zeros((0, 2))
        self.wall_edges = [[(self.reduce(low), f) for low, f in w["edges"]] for w in walls]
        for ob in self.obstacles:
            for t in ob["tiles"]:
                if ob["kind"] == "pore":
                    state.remove_tile(t)
                else:
                    state.pin(t)
        try:
            self.counts = O.check_layout(state)
        except ValueError as error:
            raise ValueError(f"This layout is not allowed: {error} Move or remove an obstacle.") from None
        self.state, self.index_offset, self.n = state, state.index_offset, state.n_vertices
        # M7's hot start (scripts/m7/common.hot_sweeps): the tiles of the whole cell, but on a
        # patch the tiles left after the pores were cut
        self.hot_sweeps = max(200, self.size if self.periods else self.counts["tiles"])
        # which obstacle (or the rim) an open rung belongs to
        self.place = {(self.reduce(low), f): "rim" for low, f in rim}
        for k, edges in enumerate(self.wall_edges):
            if self.obstacles[k]["kind"] == "pore":
                self.place.update({e: k for e in edges})
        self.pinned = {(self.reduce(tuple(base)), i, j): self.owner[t] for t, (base, i, j) in enumerate(self.ideal)
                       if self.owner[t] >= 0 and self.obstacles[self.owner[t]]["kind"] == "pin"}
        # the ribbons of the start state and their names
        faces, serials = R.faces_of(state)
        table = R.ribbons(faces, self.periods, self.index_offset)
        self.invariants = R.invariants(table)
        self.bound = R.lower_bound(table)
        self.start_net = {self.key(r): r.net for r in table}
        self.names = self._name(table, faces)
        self._join(ideal_table, table, serials)

    # -- shapes
    def _shape(self, shape):
        if isinstance(shape, dict):
            mode = shape.get("mode")
            a = O.cell_vectors(self.cell_periods)
            fx, fy = np.array([float(shape["x"]), float(shape["y"])]) @ np.linalg.inv(a)
            if self.periods:
                fx, fy = fx % 1.0, fy % 1.0
            at = [round(float(fx), 6), round(float(fy), 6)]
            if mode == "disc":
                shape = ["disc", *at, shape["radius"]]
            elif mode == "ellipse":
                shape = ["ellipse", *at, shape["a"], shape["b"], shape.get("angle", 0)]
            else:
                raise ValueError(f"Unknown shape {mode!r}.")
        shape = list(shape)
        if shape[0] == "disc" and len(shape) == 4:
            return ["disc", _number(shape[1], "The centre", -1, 2), _number(shape[2], "The centre", -1, 2),
                    _number(shape[3], "The radius", 0.1, 20)]
        if shape[0] == "ellipse" and len(shape) == 6:
            a, b = _number(shape[3], "The long half axis", 0.1, 20), _number(shape[4], "The short half axis", 0.1, 20)
            if a < b:
                raise ValueError("An ellipse has its long half axis first (a >= b).")
            return ["ellipse", _number(shape[1], "The centre", -1, 2), _number(shape[2], "The centre", -1, 2),
                    a, b, _number(shape[5], "The angle", -360, 360)]
        if shape[0] == "tiles" and len(shape) > 1:
            serials = sorted({int(t) for t in shape[1:]})
            if not 0 <= serials[0] <= serials[-1] < len(self.ideal):
                raise ValueError("A picked tile does not exist in this tiling.")
            return ["tiles", *serials]
        raise ValueError(f"Unknown shape {shape!r}.")

    def _mask(self, serials):
        out = np.zeros(len(self.ideal), dtype=bool)
        out[list(serials)] = True
        return out

    def _hit(self, shape, centres):
        """Which ideal tiles have their centre in the shape, and how far each is from its outline
        (squared units; only its sign and near-zero values are used). Same rule as M7's layouts."""
        if shape[0] == "tiles":
            return self._mask(shape[1:]), np.full(len(centres), np.inf)
        d = O.wrap(centres - O.shape_centre(shape, self.cell_periods), self.periods)
        if shape[0] == "disc":
            margin = (d * d).sum(axis=1) - shape[3] ** 2
        else:
            _, _, _, a, b, angle = shape
            c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            x, y = d[:, 0] * c + d[:, 1] * s, -d[:, 0] * s + d[:, 1] * c
            margin = (x / a) ** 2 + (y / b) ** 2 - 1.0
        return margin < 0, margin

    @staticmethod
    def _chosen(state, hit, taken):
        hit = [int(t) for t in np.nonzero(hit)[0] if int(t) not in taken]
        return set(O.tidy_tiles(state, hit)) - taken if hit else set()

    # -- ribbons
    def line_of(self, rung):
        """Which line of its family a rung lies on."""
        low, a = rung
        return low[a] % self.lines[a] if self.lines else low[a] - self.first_line[a]

    def key(self, r):
        """What tells a ribbon apart for the whole run."""
        if r.closed:
            return r.family, self.line_of(r.rungs[0]), None, None
        return r.family, self.line_of(r.rungs[0]), r.rungs[0], r.rungs[-1]

    def _name(self, table, faces):
        """The fixed facts of every ribbon, in the order (family, line, piece)."""
        groups = {}
        for r in table:
            if len({self.line_of(rung) for rung in r.rungs}) != 1:
                raise AssertionError("A ribbon lies on two lines.")
            groups.setdefault((r.family, self.line_of(r.rungs[0])), []).append(r)
        self.order, rows = {}, []
        for (family, line), pieces in sorted(groups.items()):
            pieces.sort(key=lambda r: r.rungs[0][0])
            if len(pieces) > 1 and any(r.closed for r in pieces):
                raise AssertionError("A closed ribbon shares its line with another.")
            for q, r in enumerate(pieces):
                through = Counter(self.pinned[k] for k in (self._face_key(faces[t]) for t in r.tiles)
                                  if k in self.pinned)
                letter = piece_letter(q) if len(pieces) > 1 else ""
                self.order[self.key(r)] = len(rows)
                rows.append({"id": len(rows), "name": f"{family}:{line}{letter}", "family": family, "line": line,
                             "piece": letter, "pieces": len(pieces), "closed": r.closed, "tiles": len(r.tiles),
                             "start": None if r.closed else self.place[r.rungs[0]],
                             "end": None if r.closed else self.place[r.rungs[-1]],
                             "through": {str(k): v for k, v in sorted(through.items())},
                             "crossings": list(r.crossings), "D": r.lean_sum, "net_at_start": r.net,
                             "entry_at_start": r.entry, "exit_at_start": r.exit})
        return rows

    def _join(self, ideal_table, table, serials):
        """For every open ribbon: which pieces followed and preceded it in the ideal tiling, and the
        ideal tiles between them that the pores took ("after" and "before": [piece, tile, ...])."""
        for row in self.names:
            row["after"] = row["before"] = None
        piece = {(serials[t], r.family): self.order[self.key(r)] for r in table for t in r.tiles}
        for r in ideal_table:
            chain = list(r.tiles)
            if all((t, r.family) in piece for t in chain):
                continue
            if r.closed:                    # start the walk just behind a gap
                k = next(k for k, t in enumerate(chain) if (t, r.family) in piece
                         and (chain[k - 1], r.family) not in piece) if any((t, r.family) in piece for t in chain) else 0
                chain = chain[k:] + chain[:k] + [chain[k]]
            last, gap = None, []
            for t in chain:
                now = piece.get((t, r.family))
                if now is None:
                    gap.append(t)
                    continue
                if gap and last is not None:
                    self.names[last]["after"] = [now, *gap]
                    self.names[now]["before"] = [last, *gap]
                last, gap = now, []

    def _face_key(self, face):
        base, i, j = face
        return self.reduce(tuple(base)), i, j

    # -- distances (M7's damage zone)
    def wall_distance(self, points):
        """Distance of each point to the nearest wall edge of any obstacle."""
        out = np.full(len(points), np.inf)
        for mid in self.wall_mid:
            d = O.wrap(points - mid, self.periods)
            out = np.minimum(out, np.hypot(d[:, 0], d[:, 1]))
        return out

    # -- drawing
    def into_cell(self, points):
        """Plane points moved by whole periods into the cell; a patch stays where it is."""
        points = np.asarray(points, dtype=float).reshape(-1, 2)
        if self.periods is None:
            return points
        r = O.cell_vectors(self.periods)
        frac = points @ np.linalg.inv(r)
        return (frac - np.floor(frac + 1e-12)) @ r

    def place_tiles(self, faces):
        """Base corner of every tile, moved so that its centre lies in the cell."""
        base = np.array([f[0] for f in faces], dtype=float) @ _E
        i, j = np.array([f[1] for f in faces]), np.array([f[2] for f in faces])
        centre = base + (_E[i] + _E[j]) / 2
        return base + self.into_cell(centre) - centre

    def place_edges(self, edges):
        """Low end of every edge (low vertex, family), moved so that its midpoint lies in the cell."""
        if not edges:
            return np.zeros((0, 2))
        low = np.array([e[0] for e in edges], dtype=float) @ _E
        mid = low + _E[np.array([e[1] for e in edges])] / 2
        return low + self.into_cell(mid) - mid

    def info(self):
        """Everything about the layout that never changes, for the page."""
        ideal = self.place_tiles(self.ideal)
        ends = Counter()
        for row in self.names:
            for where in (row["start"], row["end"]):
                if where is not None:
                    ends[(where, row["family"])] += 1
        obstacles = []
        for k, ob in enumerate(self.obstacles):
            edges = self.wall_edges[k]
            low = self.place_edges(edges)
            centre = None
            if ob["shape"][0] != "tiles":
                c = O.shape_centre(ob["shape"], self.cell_periods)
                centre = [_r(v) for v in self.into_cell(c)[0]]
            obstacles.append({"kind": ob["kind"], "shape": ob["shape"], "tiles": ob["tiles"], "centre": centre,
                              "wall_edges": len(edges), "added": sum(1 for t in ob["tiles"] if t in self.added),
                              "ends_by_family": [ends[(k, a)] for a in range(5)],
                              "wall": [[_r(x), _r(y), f] for (x, y), (_, f) in zip(low, edges)]})
        periods = O.cell_vectors(self.periods).tolist() if self.periods else None
        return {"format": OBSTACLE_FORMAT, "base": self.base, "size": self.size, "n_vertices": self.n,
                "counts": self.counts, "cell": periods, "basis": [list(e) for e in E_PAR], "lines": self.lines,
                "obstacles": obstacles, "ribbons": self.names, "bound": self.bound,
                "ideal": [[_r(x), _r(y), i, j, self.owner[t], self._line_name(t, i), self._line_name(t, j)]
                          for t, ((x, y), (_, i, j)) in enumerate(zip(ideal, self.ideal))],
                "sampler": OpenSampler.name}

    def _line_name(self, t, family):
        return self.line_of((self.reduce(tuple(self.ideal[t][0])), family))


def piece_letter(q):
    """a, b, ..., z, aa, ab, ..."""
    out = ""
    q += 1
    while q:
        q, r = divmod(q - 1, 26)
        out = chr(97 + r) + out
    return out


def _r(x):
    return round(float(x), 4) + 0.0


# ---------------------------------------------------------------------- reading the ribbons
def read_ribbons(layout, sampler):
    """M7's ribbon table of the present tiling, in the order of ``layout.names``, and its totals
    under the names M7 uses (``scripts/m7/common.measure``)."""
    faces = sampler.faces()
    table = R.ribbons(faces, layout.periods, layout.index_offset)       # asserts the balance
    by_id = [None] * len(layout.names)
    for r in table:
        by_id[layout.order[layout.key(r)]] = r
    if len(table) != len(by_id) or any(r is None for r in by_id):
        raise AssertionError("A ribbon was lost, or a new one appeared.")
    totals = {
        "mismatches": sum(r.plus + r.minus for r in table),
        "with_pair": sum(1 for r in table if r.plus and r.minus),
        "pairs": sum(min(r.plus, r.minus) for r in table),
        "unpaired": sum(abs(r.net) for r in table),
        "net_changed": sum(1 for r in table if not r.closed and r.net != layout.start_net[layout.key(r)]),
        "closed_with_net": sum(1 for r in table if r.closed and r.net),
        "open_with_net": sum(1 for r in table if not r.closed and r.net),
        "bound": R.lower_bound(table),
        "open": sum(1 for r in table if not r.closed), "closed": sum(1 for r in table if r.closed),
        "by_family": list(R.summary(table)["by_family"]),
        "invariants_ok": R.invariants(table) == layout.invariants,
        "closed_rule_ok": all(2 * r.net == r.lean_sum for r in table if r.closed),
    }
    if totals["mismatches"] != sampler.energy:
        raise AssertionError(f"The ribbons hold {totals['mismatches']} mismatches, the sampler {sampler.energy}.")
    return faces, by_id, totals


def draw_frame(layout, sampler, read=None):
    """What the page draws: tiles with their two ribbons, mismatches with their side, the arrows
    on the open ends, the moving numbers of every ribbon."""
    faces, table, totals = read or read_ribbons(layout, sampler)
    of_tile = [[-1, -1] for _ in faces]
    marks, mark_rows, ends, end_rows, moving = [], [], [], [], []
    for rid, r in enumerate(table):
        for t in r.tiles:
            of_tile[t][0 if faces[t][1] == r.family else 1] = rid
        for pos, side in r.mismatches:
            marks.append(r.rungs[pos])
            mark_rows.append([r.family, side, rid])
        if not r.closed:
            for which, rung, arrow, t in ((0, r.rungs[0], r.entry, r.tiles[0]), (1, r.rungs[-1], r.exit, r.tiles[-1])):
                ends.append(rung)
                end_rows.append([r.family, arrow, rid, which, t])
        moving.append([r.plus, r.minus, r.net, r.entry, r.exit])
    base = layout.place_tiles(faces)
    return {"energy": int(sampler.energy), "totals": totals,
            "tiles": [[_r(x), _r(y), f[1], f[2], a, b, layout.pinned.get(layout._face_key(f), -1)]
                      for (x, y), f, (a, b) in zip(base, faces, of_tile)],
            "mismatches": [[_r(x), _r(y), *row] for (x, y), row in zip(layout.place_edges(marks), mark_rows)],
            "ends": [[_r(x), _r(y), *row] for (x, y), row in zip(layout.place_edges(ends), end_rows)],
            "ribbons": moving}


def state_hash(sampler):
    """SHA-256 (first 16 hex digits) of the sampler's state: graph, labels, random streams,
    counters, clock and energy. Two runs with the same hash made the same moves."""
    h = hashlib.sha256()
    for a in (sampler.nb, sampler.sect, sampler.coord, sampler.idx, *(sampler.streams[k] for k in sorted(sampler.streams)),
              sampler._counts):
        h.update(np.ascontiguousarray(a).tobytes())
    h.update(str((sampler.time, sampler.energy)).encode())
    return h.hexdigest()[:16]


# ---------------------------------------------------------------------- one run
class ObstacleRun:
    """One run of M7's sampler on a layout, cut into the pieces described at the top."""

    READING_FIELDS = ("attempt", "beta", "energy", "pairs", "unpaired", "net_changed", "moves", "zone")

    def __init__(self, base="cell-521", obstacles=(), seed="lab-1", start="hot", hot_sweeps=None, read_every=10,
                 stages=(), recorded=None):
        if start not in ("hot", "ideal"):
            raise ValueError("A run starts hot or from the ideal tiling.")
        if not isinstance(seed, str) or not 0 < len(seed) <= MAX_SEED_LENGTH:
            raise ValueError(f"The seed is a text of 1 to {MAX_SEED_LENGTH} characters, as in M7.")
        if not isinstance(read_every, int) or isinstance(read_every, bool) or not 0 <= read_every <= 1_000_000:
            raise ValueError("Readings are taken every whole number of sweeps (0: at the end of every stage).")
        self.layout = layout = Layout(base, obstacles, recorded)
        if start == "ideal":
            hot_sweeps = 0
        elif hot_sweeps is None:
            hot_sweeps = layout.hot_sweeps
        if not isinstance(hot_sweeps, int) or not 0 <= hot_sweeps <= 100_000:
            raise ValueError("The hot start lasts a whole number of sweeps, at most 100,000.")
        self.config = {"base": base, "seed": seed, "start": start, "hot_sweeps": hot_sweeps,
                       "read_every": read_every}
        self.sampler = OpenSampler(layout.state, 0.0, seed=seed)
        self.n = self.sampler.n
        self.start_frame = draw_frame(layout, self.sampler)
        self.start_energy = int(self.sampler.energy)
        if hot_sweeps:
            self.sampler.advance(hot_sweeps * self.n)
        self.begin = self.sampler.time
        self.queue, self.readings, self.stage_log, self.keyframes = [], [], [], []
        self.zones, self.keep_every, self.lowest, self.zoned = {}, 1, None, False
        self.events = [{"kind": ob["kind"], "attempt": 0, "shape": ob["shape"], "tiles": ob["tiles"]}
                       for ob in layout.obstacles]
        self._read(None, None)
        self.set_plan(list(stages))

    @property
    def attempts(self):
        return self.sampler.time - self.begin

    # -- plan and damage
    def set_plan(self, stages):
        """From now on, run these stages (the rest of the old plan is dropped)."""
        parsed = [stage_in(d) for d in stages]
        self.queue = [dict(st, done=0) for st in parsed]
        self.events.append({"kind": "plan", "attempt": self.attempts,
                            "stages": [{"beta": beta_out(st["beta"]), "sweeps": st["sweeps"]} for st in parsed]})

    def damage(self, reach, sweeps, rest_beta, slots=None):
        """Heat every vertex within ``reach`` of a wall to infinite temperature for ``sweeps``
        sweeps while the rest is held at ``rest_beta`` (M7's damage), before what is left of the plan."""
        if not self.layout.obstacles:
            raise ValueError("There is no wall: place a pore or a pinned region first.")
        reach = _number(reach, "The reach", 0.1, 50)
        distance = self.layout.wall_distance(self.sampler.positions())
        zone = [int(k) for k in np.flatnonzero(distance < reach)]
        if slots is not None and slots != zone:
            if any(abs(distance[k] - reach) > TIE for k in set(slots) ^ set(zone)):
                raise ValueError("The recorded damage zone is not the zone of its reach.")
            zone = list(slots)
        if not zone:
            raise ValueError("No vertex lies that close to a wall.")
        stage = stage_in({"beta": rest_beta, "sweeps": int(sweeps)})
        name = f"z{len(self.zones) + 1}"
        self.zones[name] = zone
        self.queue.insert(0, dict(stage, hot_beta=0.0, zone=name, done=0))
        self.events.append({"kind": "brush", "attempt": self.attempts, "zone": name, "slots": zone,
                            "how": {"mode": "wall", "reach": reach},
                            "stage": {"beta": beta_out(stage["beta"]), "sweeps": stage["sweeps"], "hot_beta": 0.0,
                                      "zone": name}})
        return name, zone

    # -- running
    def _piece(self, stage):
        """Sweeps of the next call: up to the next reading, never past the end of the stage."""
        left = stage["sweeps"] - stage["done"]
        if stage["zone"] is not None or not self.config["read_every"]:
            return left
        return min(self.config["read_every"], left)

    def advance(self, pieces):
        """Run up to ``pieces`` pieces of the plan. Returns the new readings."""
        first = len(self.readings)
        s = self.sampler
        for _ in range(int(pieces)):
            while self.queue and self.queue[0]["done"] >= self.queue[0]["sweeps"]:
                self._finish(self.queue.pop(0))
            if not self.queue:
                break
            st = self.queue[0]
            k = self._piece(st)
            if st["zone"] is not None:
                array = np.zeros(self.n, dtype=np.int32)
                array[self.zones[st["zone"]]] = 1
                s.set_zones(array, [st["beta"], 0.0])
                self.zoned = True
            else:
                if self.zoned:
                    s.set_zones(np.zeros(self.n, dtype=np.int32), [0.0])
                    self.zoned = False
                s.set_beta(st["beta"])
            if st["done"] == 0:
                st["first"] = self.attempts
            s.advance(k * self.n)
            st["done"] += k
            self._read(st["beta"], st["zone"])
            if st["done"] >= st["sweeps"]:
                self._finish(self.queue.pop(0))
        return self.readings[first:]

    def _finish(self, st):
        self.stage_log.append({"beta": beta_out(st["beta"]), "sweeps": st["sweeps"], "zone": st["zone"],
                               "from": st.get("first", self.attempts), "to": self.attempts,
                               "energy": int(self.sampler.energy)})

    def _read(self, beta, zone):
        if len(self.readings) >= MAX_READINGS:
            raise ValueError(f"More than {MAX_READINGS:,} readings: read less often.")
        s = self.sampler
        self.read = read_ribbons(self.layout, s)
        t = self.read[2]
        if not (t["invariants_ok"] and t["closed_rule_ok"]):
            raise AssertionError("A quantity that no flip can change has changed.")
        self.readings.append([int(self.attempts), None if beta is None else beta_out(beta), int(s.energy), t["pairs"],
                              t["unpaired"], t["net_changed"], int(s.moves), zone])
        if beta is not None and (self.lowest is None or s.energy < self.lowest["energy"]):
            self.lowest = {"energy": int(s.energy), "attempt": int(self.attempts)}
        # Pictures for a saved run: every reading at first, then every 2nd, 4th, ... so that at
        # most MAX_KEYFRAMES are kept; which ones depends on the number of readings only.
        k = len(self.readings) - 1
        if k % self.keep_every == 0:
            self.keyframes.append(dict(draw_frame(self.layout, s, self.read), reading=k))
            if len(self.keyframes) > MAX_KEYFRAMES:
                self.keep_every *= 2
                self.keyframes = [f for f in self.keyframes if f["reading"] % self.keep_every == 0]

    @property
    def finished(self):
        return not self.queue

    # -- what the page gets
    def frame(self):
        return dict(draw_frame(self.layout, self.sampler, self.read), reading=len(self.readings) - 1)

    def remaining(self):
        return [{"beta": beta_out(st["beta"]), "sweeps": st["sweeps"] - st["done"], "zone": st["zone"]}
                for st in self.queue]

    def status(self):
        return {"attempt": int(self.attempts), "sweeps": self.attempts / self.n, "energy": int(self.sampler.energy),
                "moves": int(self.sampler.moves), "finished": self.finished, "remaining": self.remaining(),
                "stage_log": list(self.stage_log), "lowest": self.lowest, "start_energy": self.start_energy,
                "n_readings": len(self.readings), "hash": state_hash(self.sampler)}

    def info(self):
        return dict(self.layout.info(), config=dict(self.config), start_frame=self.start_frame,
                    reading_fields=list(self.READING_FIELDS))

    def record(self, provenance=None):
        """The run as a file: settings, every change with its attempt, the readings, pictures and
        the final state's hash. ``replay`` makes it again from the settings and changes alone."""
        frames = list(self.keyframes)
        if frames[-1]["reading"] != len(self.readings) - 1:
            frames.append(self.frame())
        rec = {"format": OBSTACLE_FORMAT, "config": dict(self.config), "n_vertices": self.n, "info": self.info(),
               "events": [dict(e) for e in self.events], "readings": [list(r) for r in self.readings],
               "stage_log": list(self.stage_log), "keyframes": frames, "final": self.status()}
        if provenance:
            rec["provenance"] = provenance
        return rec


# ---------------------------------------------------------------------- replay
def check_events(rec):
    """Refuse a file that this reader does not know in full."""
    if rec.get("format") != OBSTACLE_FORMAT:
        raise ValueError(f"Not an obstacle run ({rec.get('format')!r}; expected {OBSTACLE_FORMAT}).")
    started = False
    for k, ev in enumerate(rec["events"]):
        kind = ev.get("kind")
        if kind not in KINDS:
            raise ValueError(f"Event {k} has the kind {kind!r}, which this reader does not know.")
        if kind in OBSTACLES and (started or ev["attempt"] != 0):
            raise ValueError(f"Event {k}: an obstacle is placed before the run starts, never during it.")
        if kind == "brush" and ev["how"].get("mode") != "wall":
            raise ValueError(f"Event {k}: this reader knows damage next to the walls only.")
        started = started or kind not in OBSTACLES
    if not started or next(e for e in rec["events"] if e["kind"] not in OBSTACLES)["kind"] != "plan":
        raise ValueError("A run starts with its obstacles and its plan at attempt 0.")


def replay(rec):
    """Make a recorded run again from its settings and events alone, and compare everything:
    {"ok", "differences", "run"}. Whole numbers and the hash exactly, positions within 1e-9."""
    check_events(rec)
    cfg = rec["config"]
    placed = [e for e in rec["events"] if e["kind"] in OBSTACLES]
    rest = rec["events"][len(placed):]
    run = ObstacleRun(cfg["base"], placed, cfg["seed"], cfg["start"], cfg["hot_sweeps"], cfg["read_every"],
                      rest[0]["stages"], recorded=[e["tiles"] for e in placed])

    def go_to(attempt):
        while run.attempts < attempt and not run.finished:
            run.advance(1)
        if run.attempts != attempt:
            raise ValueError(f"Attempt {attempt} is not the end of a piece of this run (it stands at {run.attempts}).")

    for ev in rest[1:]:
        go_to(ev["attempt"])
        if ev["kind"] == "plan":
            run.set_plan(ev["stages"])
        else:
            st = ev["stage"]
            run.damage(ev["how"]["reach"], st["sweeps"], beta_in(st["beta"]), ev["slots"])
    go_to(rec["final"]["attempt"])
    again = run.record()
    diffs = [_first_difference(key, rec[key], again[key])
             for key in ("events", "readings", "stage_log", "keyframes", "final") if not same_record(again[key], rec[key])]
    return {"ok": not diffs, "differences": diffs, "run": run}


def _first_difference(key, a, b):
    if isinstance(a, list) and isinstance(b, list):
        for k, (x, y) in enumerate(zip(a, b)):
            if not same_record(x, y):
                return f"{key}[{k}]: recorded {str(x)[:200]}, made again {str(y)[:200]}"
        return f"{key}: recorded {len(a)} entries, made again {len(b)}"
    return f"{key}: recorded {str(a)[:200]}, made again {str(b)[:200]}"


__all__ = ["BASES", "Layout", "OBSTACLE_FORMAT", "ObstacleRun", "check_events", "draw_frame", "m7_cooling",
           "m7_layouts", "read_ribbons", "replay", "state_hash"]
