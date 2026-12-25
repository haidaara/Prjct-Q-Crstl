"""The M7 side of the L5 acceptance test: runs made and measured with M7's own scripts.

Stage L5's acceptance test (master plan, lab stages table): "The ribbon counts on screen equal
those computed in M7". ``check-l5.cjs`` places obstacles by hand on the page, drives the run and
reads the counts from the screen; this script makes the same runs with ``scripts/m7/common.py``
(``Layout``, ``one_run``, ``measure``), the code of M7's production, and does not import the
lab's engine (src/lab/obstacle_lab.py).

    python lab-studio/tools/l5_scripted.py < spec.json > out.json

spec: {"layout": name of an M7 layout} or {"tiles": of the cell, "patch": radius or null,
"obstacles": [[kind, shape or tile serials], ...]}, with "seed", "start", "read_every", "stages"
([[beta, sweeps], ...]), "damage" (M7's, or absent) and "stops": the numbers of readings after
which the counts are wanted (0 = after the hot start and damage). M7 draws a new wait at every
call of its sampler, so the lab's readings every k sweeps are M7 stages of k sweeps each.
Each stop is one call of M7's ``one_run`` from the start.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.m7 import common as M7  # noqa: E402

CAUGHT = {}


def register(spec):
    """The name of the layout in M7's list; one placed by hand is entered there as "lab"."""
    if "layout" in spec:
        return spec["layout"]
    obstacles = spec["obstacles"]
    kinds = {kind for kind, _ in obstacles}
    by_shape = all(isinstance(shape[0], str) for _, shape in obstacles)
    if len(kinds) == 1 and by_shape:            # all pores or all pins: M7 builds it whole
        M7.LAYOUTS["lab"] = (spec["tiles"], spec["patch"], kinds.pop(), tuple(tuple(s) for _, s in obstacles))
        return "lab"
    # M7 has no layout with pores and pins together: start from its tiling without obstacles and
    # cut or pin the listed tiles, then set the same fields as M7.Layout does.
    M7.LAYOUTS["lab"] = (spec["tiles"], spec["patch"], "none", (M7.disc(3.0),))
    lay = M7.layout("lab")
    state, O, R = lay.state, M7.O, M7.R
    walls = O.walls(state, [t for _, t in obstacles])
    lay.wall_mid = M7.np.concatenate([w["midpoints"] for w in walls])
    # M7's measure checks the labels of the wall vertices for every kind but "none"
    lay.kind, lay.wall_vertices = "mixed", sorted({low for w in walls for low, _ in w["edges"]})
    lay.obstacle_tiles = sum(len(t) for _, t in obstacles)
    for kind, serials in obstacles:
        for t in serials:
            state.remove_tile(t) if kind == "pore" else state.pin(t)
    lay.counts = O.check_layout(state)
    probe = M7.OpenSampler(state, 0.0, seed="probe")
    lay.start_energy = probe.energy
    table = R.ribbons(probe.faces(), lay.periods, state.index_offset)
    lay.closed_ribbons = sum(1 for r in table if r.closed)
    lay.open_ribbons = len(table) - lay.closed_ribbons
    lay.n, lay.invariants, lay.bound, lay.start_net = (state.n_vertices, R.invariants(table), R.lower_bound(table),
                                                       lay.net_by_end(table))
    return "lab"


def measure(lay, sampler, what=()):
    """M7's measure; the ribbon table it was made from is kept as well."""
    out = M7_MEASURE(lay, sampler, what)
    if "ribbons" in what:
        CAUGHT["table"] = M7.R.ribbons(sampler.faces(), lay.periods, lay.state.index_offset)
        CAUGHT["moves"] = int(sampler.moves)
        CAUGHT["sweeps"] = sampler.time / sampler.n
    return out


M7_MEASURE, M7.measure = M7.measure, measure


def walls(state, tile_sets):
    """M7's walls; the edges of every obstacle are kept, to say on which one a ribbon ends."""
    out = M7_WALLS(state, tile_sets)
    CAUGHT["on_wall"] = {edge: k for k, w in enumerate(out) for edge in w["edges"]}
    return out


M7_WALLS, M7.O.walls = M7.O.walls, walls


def where(r):
    """Where a ribbon starts and ends, in the words of the page's list."""
    if r.closed:
        return "closed"
    return " → ".join("rim" if edge not in CAUGHT["on_wall"] else f"pore {CAUGHT['on_wall'][edge] + 1}"
                      for edge in (r.rungs[0], r.rungs[-1]))


def cards(lay, table):
    """What the page's card says of every ribbon: also the arrows on its ends, what they were on
    the ideal tiling, and the net side there."""
    ideal = M7.R.ribbons(M7.OpenSampler(lay.state, 0.0, seed="probe").faces(), lay.periods, lay.state.index_offset)
    first = {(r.family, r.rungs[0], r.rungs[-1]): r for r in ideal if not r.closed}
    out = []
    for r in table:
        was = r if r.closed else first[r.family, r.rungs[0], r.rungs[-1]]
        out.append([r.family, len(r.tiles), where(r), r.plus, r.minus, r.net, r.lean_sum, r.entry, r.exit, was.net,
                    int(was.entry != r.entry), int(was.exit != r.exit)])
    return sorted(out)


def main():
    spec = json.load(sys.stdin)
    name, k = register(spec), spec["read_every"]
    pieces = []
    for beta, sweeps in spec["stages"]:
        while sweeps:
            now = min(k, sweeps) if k else sweeps
            pieces.append([beta, now])
            sweeps -= now
    lay = M7.layout(name)
    out = {"n": lay.n, "counts": lay.counts, "bound": lay.bound, "kind": lay.kind,
           "wall_vertices": len(lay.wall_vertices), "pieces": len(pieces),
           "hot_sweeps": M7.hot_sweeps(lay), "stops": []}
    for stop in spec["stops"]:
        run = {"layout": name, "seed": spec["seed"], "start": spec["start"], "stages": pieces[:stop]}
        if spec.get("damage"):
            run["damage"] = spec["damage"]
        got = M7.one_run(run)
        table = CAUGHT["table"]
        before = M7.hot_sweeps(lay) if spec["start"] == "hot" else 0
        read = got["stage_energy"] + ([got["damage_energy"]] if spec.get("damage") else [])
        out["stops"].append({
            "reading": stop, "energy": got["final_energy"], "energies": got["stage_energy"], "moves": CAUGHT["moves"],
            "sweeps": CAUGHT["sweeps"] - before, "lowest": min(read, default=None),
            "next": pieces[stop][0] if stop < len(pieces) else None, "left": sum(q[1] for q in pieces[stop:]),
            "hot_energy": got["hot_energy"], "damage_vertices": got.get("damage_vertices"),
            "ribbons": got["final"]["ribbons"], "checks": got["checks"],
            "open": sum(1 for r in table if not r.closed), "closed": sum(1 for r in table if r.closed),
            "by_family": list(M7.R.summary(table)["by_family"]),
            "list": sorted([r.family, len(r.tiles), int(r.closed), r.plus, r.minus, r.net, r.lean_sum, where(r)]
                           for r in table),
            "cards": cards(lay, table)})
    json.dump(out, sys.stdout)


if __name__ == "__main__":
    main()
