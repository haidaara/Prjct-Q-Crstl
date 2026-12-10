"""Derive the C cluster of Jeong and Steinhardt (PRB 55, 3520 (1997), Fig. 3) from the reference tiling.

The paper defines it by a figure: "five fat and two thin rhombi plus two side hexagons composed
of two fat and one thin rhombus each", the central seven tiles being a Jack configuration, with
density 1/(3 tau + 1) per area of a thin rhombus in the Penrose tiling. That density equals the
density of J vertices (tau^-3 per vertex), so every J vertex of a Penrose tiling is the centre
of one C cluster. This script finds, round the J vertices of the reference tiling, the tiles
that are the same round every one of them, and the long hexagons whose outline is the same
round every one of them whichever way they are filled. The result is printed in lattice
coordinates relative to the J vertex and is the template stored in src/measures/clusters.py.

Run: python scripts/m2/derive_c_cluster.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.lattice.json_io import load_legacy  # noqa: E402
from src.lattice.state import is_thick, project  # noqa: E402
from src.measures.clusters import SYMMETRIES, transform_face, transform_vector  # noqa: E402
from src.measures.stars import PENROSE_RINGS, ring  # noqa: E402

REFERENCE = ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json"


def relative_faces(state, centre, tiles):
    out = set()
    for t in tiles:
        base, i, j = state.face(t)
        out.add((tuple(b - c for b, c in zip(base, centre)), i, j))
    return out


def neighbourhood(state, centre, rounds=3):
    tiles = set(state.vert_tiles[centre])
    for _ in range(rounds):
        more = set()
        for t in tiles:
            for v in state.tile_corners[t]:
                more.update(state.vert_tiles[v])
        tiles |= more
    return tiles


def main():
    state = load_legacy(REFERENCE)
    cx = sum(project(v)[0] for v in state.slot_vert) / state.n_vertices
    cy = sum(project(v)[1] for v in state.slot_vert) / state.n_vertices
    jacks = []
    for v in state.slot_vert:
        r = ring(state, v)
        if r is not None and PENROSE_RINGS.get(r) == "J":
            x, y = project(v)
            if abs(x - cx) < 22 and abs(y - cy) < 22:
                jacks.append(v)
    print("J vertices well inside the patch:", len(jacks))
    standard = relative_faces(state, jacks[0], state.vert_tiles[jacks[0]])
    common_faces = None
    common_hexagons = None
    for c in jacks:
        star = relative_faces(state, c, state.vert_tiles[c])
        tiles = neighbourhood(state, c)
        faces = relative_faces(state, c, tiles)
        hexagons = set()
        for t in tiles:
            for v in state.tile_corners[t]:
                status, plan = state.flip_plan(v)
                if plan is None:
                    continue
                if sum(1 for s in plan[0] if is_thick(state.tile_i[s], state.tile_j[s])) != 2:
                    continue
                outline = set()
                for s in plan[0]:
                    outline.update(state.tile_corners[s])
                outline.discard(v)
                hexagons.add(frozenset(tuple(a - b for a, b in zip(p, c)) for p in outline))
        matched = 0
        for g in SYMMETRIES:
            if {transform_face(f, g) for f in star} != standard:
                continue
            matched += 1
            fs = {transform_face(f, g) for f in faces}
            hs = {frozenset(transform_vector(p, g) for p in h) for h in hexagons}
            common_faces = fs if common_faces is None else common_faces & fs
            common_hexagons = hs if common_hexagons is None else common_hexagons & hs
        assert matched == 2, matched      # the J star has one mirror line
    thick = sum(1 for f in common_faces if is_thick(f[1], f[2]))
    print("tiles common to every J neighbourhood:", len(common_faces), "of which thick:", thick)
    for f in sorted(common_faces, key=lambda f: (f[1], f[2], f[0])):
        print("   ", f, "in J star" if f in standard else "")
    print("long hexagon outlines common to every J neighbourhood:", len(common_hexagons))
    for h in sorted(sorted(h) for h in common_hexagons):
        inside = [f for f in common_faces
                  if all(tuple(a + (k == f[1]) * di + (k == f[2]) * dj for k, a in enumerate(f[0])) in h
                         for di in (0, 1) for dj in (0, 1))]
        print("   ", h, "| common tiles inside:", len(inside))


if __name__ == "__main__":
    main()
