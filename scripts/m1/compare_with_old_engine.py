#!/usr/bin/env python3
"""M1 exit test, item 2: the same flip sequence in the old engine and in the new core.

The old FlipEngine (src/simulation/flip_engine.py) is the referee. It is driven without an
energy model (a stub), because only its geometry is compared. At every step one of the
three-tile clusters the old engine offers is chosen at random and flipped in both engines.
The two tilings are compared as sets of integer faces (lowest corner, two families).

Usage: python scripts/m1/compare_with_old_engine.py [--flips 3000] [--seed 20261210]

The old engine was removed from main on 25 December 2026. The script is kept as the record of
the comparison (docs/m1/logs/compare_with_old_engine*.log). It runs on commit 181eaa0, the last
one that holds both engines:  git worktree add ../qcrstl-181eaa0 181eaa0
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.lattice import checks  # noqa: E402
from src.lattice.json_io import from_legacy, legacy_face  # noqa: E402
from src.lattice.state import FlipStatus  # noqa: E402
try:
    from src.simulation.flip_engine import FlipEngine  # noqa: E402
except ModuleNotFoundError:
    sys.exit("The old engine is not in this tree. Run this script on commit 181eaa0 (see its docstring).")

SOURCE = ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json"


class NoEnergy:
    """Stands in for the old energy model: the geometry of a flip does not need it."""

    def compute_local_energy(self, tile_id, tiling_data):
        return 0.0


def old_faces(data):
    return {legacy_face(tile) for tile in data["tiles"] if not tile.get("removed", False)}


def centre_of(state_like_faces):
    """Common corner of three faces given as (base, i, j)."""
    common = None
    for base, i, j in state_like_faces:
        corners = set()
        for di in (0, 1):
            for dj in (0, 1):
                corner = list(base)
                corner[i] += di
                corner[j] += dj
                corners.add(tuple(corner))
        common = corners if common is None else common & corners
    if len(common) != 1:
        raise RuntimeError(f"Cluster has {len(common)} common corners.")
    return next(iter(common))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--flips", type=int, default=3000)
    parser.add_argument("--seed", type=int, default=20261210)
    parser.add_argument("--compare-every", type=int, default=1)
    args = parser.parse_args()

    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    # The old engine has no index rule: it lets a flip leave the four levels. Switch the
    # rule off here so that both engines accept the same moves; the count is reported.
    new = from_legacy(data, four_level=False)
    old = FlipEngine(None, NoEnergy())
    rng = random.Random(args.seed)

    assert old_faces(data) == new.face_set(), "the two engines do not start from the same tiling"
    clusters = old.find_flippable_hexagons(data)
    print(f"start: {len(data['tiles'])} tiles, old engine offers {len(clusters)} clusters, "
          f"new core {len(new.flippable_vertices())} flippable vertices", flush=True)
    assert len(clusters) == len(new.flippable_vertices())

    done = refused_old = 0
    pool_checks = 0
    old_seconds = new_seconds = 0.0
    start = time.time()
    while done < args.flips:
        cluster = clusters[rng.randrange(len(clusters))]
        centre = centre_of([legacy_face(data["tiles"][t]) for t in cluster])
        t0 = time.perf_counter()
        ok = old.apply_flip(list(cluster), data)
        t1 = time.perf_counter()
        if not ok:
            refused_old += 1
            raise RuntimeError(f"old engine refused its own cluster {cluster}")
        status, _ = new.flip(centre)
        t2 = time.perf_counter()
        old_seconds += t1 - t0
        new_seconds += t2 - t1
        assert status is FlipStatus.DONE, f"new core answered {status.name} at {centre}"
        done += 1
        if done % args.compare_every == 0:
            assert old_faces(data) == new.face_set(), f"tilings differ after {done} flips"
        clusters = old.find_flippable_hexagons(data)
        if done % 250 == 0:
            flippable = new.flippable_vertices()
            assert len(flippable) == len(clusters), f"pool sizes differ after {done} flips"
            old_centres = {centre_of([legacy_face(data["tiles"][t]) for t in c]) for c in clusters}
            assert old_centres == set(flippable), f"flippable sets differ after {done} flips"
            pool_checks += 1
            print(f"{done} flips: identical face sets, identical pools of {len(clusters)} "
                  f"({time.time() - start:.0f} s)", flush=True)

    checks.full_check(new)
    # Old polygons against the projection of the new integers (files are rounded to 6 places).
    worst = 0.0
    by_face = {legacy_face(tile): tile for tile in data["tiles"]}
    for serial in range(len(new.tile_base)):
        polygon = new.tile_polygon(serial)
        stored = by_face[new.face(serial)]["vertices"]
        for x, y in stored:
            worst = max(worst, min(((x - px) ** 2 + (y - py) ** 2) ** 0.5 for px, py in polygon))
    assert worst <= 2e-6, f"corner positions differ by {worst}"
    print(f"RESULT: PASS. {done} flips, compared every {args.compare_every}; pools compared {pool_checks} times; "
          f"largest corner difference {worst:.2e}; index histogram {checks.index_histogram(new)}; "
          f"vertices outside four levels {checks.outside_four_levels(new)}")
    print(f"time per flip, geometry only: old {old_seconds / done * 1e3:.1f} ms, "
          f"new {new_seconds / done * 1e6:.1f} us, ratio {old_seconds / new_seconds:.0f}")


if __name__ == "__main__":
    main()
