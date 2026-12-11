"""Helpers shared by the M3 tests and the M3 exit test: a second, drawn count of the arrows,
state preparation, and the name of a periodic state up to a shift."""
import json
import random
import sys
from math import atan2, pi
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.lattice.json_io import from_legacy  # noqa: E402
from src.lattice.state import FlipStatus, project, step  # noqa: E402

REFERENCE = ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json"
PORE_FILE = ROOT / "data/sample_example/obstacles/pores_density_0.1.json"
DONE = FlipStatus.DONE


def load_reference(pins=False, path=REFERENCE):
    state = from_legacy(json.loads(Path(path).read_text(encoding="utf-8")))
    if not pins:
        for serial in range(len(state.tile_base)):
            state.pin(serial, False)
    return state


def cut_round_pore(state, radius, centre=None):
    """Remove every tile whose centre lies within ``radius`` of ``centre`` (default: middle)."""
    if centre is None:
        points = [project(v) for v in state.slot_vert]
        centre = (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))
    removed = []
    for serial in range(len(state.tile_base)):
        if not state.tile_present[serial]:
            continue
        polygon = state.tile_polygon(serial)
        x = sum(p[0] for p in polygon) / 4 - centre[0]
        y = sum(p[1] for p in polygon) / 4 - centre[1]
        if x * x + y * y < radius * radius:
            state.remove_tile(serial)
            removed.append(serial)
    return removed


def random_flips(state, attempts, rng):
    """Uniform picks among all vertices; every allowed flip is carried out. Returns the number done."""
    done = 0
    for _ in range(attempts):
        status, _ = state.flip(state.slot_vert[rng.randrange(len(state.slot_vert))])
        done += status is DONE
    return done


def _angle_at(p, q, r):
    """Interior angle at q between the directions to p and to r, in degrees."""
    a = atan2(p[1] - q[1], p[0] - q[0]) - atan2(r[1] - q[1], r[0] - q[0])
    a = abs(a) % (2 * pi)
    return min(a, 2 * pi - a) * 180 / pi


def drawn_arrows(state):
    """Draw the arrows of the four-level model on every tile, from the papers' words alone.

    For each present tile and each of its four edges: an edge with an end of index 1 or 4 is
    a double arrow pointing to that end (Tang and Jaric Sec. III A); an edge between index 2
    and 3 is a single arrow pointing to the end where this tile has an obtuse angle (their
    Fig. 1a), the angle being measured on the projected picture. Returns
    {edge key: [(serial, kind, (dx, dy))]} with the arrow as a rounded unit vector in the
    plane. No tile bit, no corner numbering and no edge-family logic of the energy module is
    used; tiles are taken at their own stored place, so across the seam of a periodic cell
    the two tiles of an edge are drawn one period apart and still compared.
    """
    reduce = state._reduce
    out = {}
    for serial in range(len(state.tile_base)):
        if not state.tile_present[serial]:
            continue
        base, i, j = state.face(serial)
        ring = [base, step(base, i, 1), step(step(base, i, 1), j, 1), step(base, j, 1)]
        points = [project(v) for v in ring]
        index = [state.index(v) for v in ring]
        for k in range(4):
            a, b = k, (k + 1) % 4
            ends = {index[a], index[b]}
            if ends == {2, 3}:
                kind = "S"
                obtuse_a = _angle_at(points[a - 1], points[a], points[b]) > 90
                head, tail = (a, b) if obtuse_a else (b, a)
            elif ends == {1, 2}:
                kind = "D"
                head, tail = (a, b) if index[a] == 1 else (b, a)
            elif ends == {3, 4}:
                kind = "D"
                head, tail = (a, b) if index[a] == 4 else (b, a)
            else:
                raise ValueError(f"Tile {serial} has an edge between indices {sorted(ends)}.")
            vector = (round(points[head][0] - points[tail][0], 9), round(points[head][1] - points[tail][1], 9))
            family = next(f for f in range(5) if ring[a][f] != ring[b][f])
            low = ring[a] if ring[b][family] > ring[a][family] else ring[b]
            key = ((reduce(low) if reduce else low), family)
            out.setdefault(key, []).append((serial, kind, vector))
    return out


def drawn_census(state):
    """Bad shared edges by kind from ``drawn_arrows``."""
    out = {"single": [], "double": [], "mixed": []}
    for edge, arrows in drawn_arrows(state).items():
        if len(arrows) != 2:
            continue
        (_, kind_a, vec_a), (_, kind_b, vec_b) = arrows
        if kind_a != kind_b:
            out["mixed"].append(edge)
        elif vec_a != vec_b:
            out["single" if kind_a == "S" else "double"].append(edge)
    return out


def shift_class_key(state):
    """Name of a periodic state up to shifts that keep the index (zero-sum shifts).

    Every vertex in turn is moved to (its index, 0, 0, 0, 0); the smallest sorted face list is
    the name (the rule of the model choice pilot, ``small_cells.key_of``). One index level
    cannot serve as anchor: the 11-tile cell has states with only three levels.
    """
    reduce = state._reduce
    faces = [state.face(t) for t in range(len(state.tile_base))]
    best = None
    for vertex in state.slot_vert:
        d = (sum(vertex) - vertex[0], -vertex[1], -vertex[2], -vertex[3], -vertex[4])
        moved = sorted((reduce(tuple(a + b for a, b in zip(base, d))), i, j) for base, i, j in faces)
        if best is None or moved < best:
            best = moved
    return tuple(best)


def list_states(state, energy, stats=None):
    """All states reachable by allowed flips, up to shifts: {key: energy}. Small cells only.

    Energies are carried along by the local change of each flip. Whenever a flip leads to a
    state already listed, the carried energy is compared with the listed one; ``stats``
    (a dict) receives the number of flips followed, the steps seen and the disagreements.
    """
    from collections import Counter

    from src.energy.matching_rules import four_level_delta

    start = shift_class_key(state)
    found = {start: energy.total(state)}
    paths = {start: ()}
    frontier = [start]
    flips, steps, clashes = 0, Counter(), 0
    while frontier:
        key = frontier.pop()
        work = state.copy()
        for vertex in paths[key]:
            work.flip(vertex)
        here = found[key]
        for vertex in list(work.slot_vert):
            status, plan = work.flip_plan(vertex)
            if status is not DONE:
                continue
            delta = four_level_delta(energy, work, plan)
            _, new_centre = work.flip(vertex)
            new_key = shift_class_key(work)
            flips += 1
            steps[delta] += 1
            if new_key not in found:
                found[new_key] = here + delta
                paths[new_key] = paths[key] + (vertex,)
                frontier.append(new_key)
            elif found[new_key] != here + delta:
                clashes += 1
            work.flip(new_centre)
    if stats is not None:
        stats.update(flips=flips, steps=dict(steps), clashes=clashes)
    return found
