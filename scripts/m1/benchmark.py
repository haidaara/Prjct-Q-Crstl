#!/usr/bin/env python3
"""M1 exit test, item 5: time per real flip proposal in the new core.

Headline: geometry against geometry, both measured here, in this script, on this machine.

* Old side: ``FlipEngine.apply_flip`` on a cluster it offers, with a stub in place of the
  energy model. It includes the lift bookkeeping and the global rebuild of the adjacency
  graph that the old engine performs after every flip. No energy is computed.
* New side: ``TilingState.flip`` on a vertex that can flip: the decision (three-fold, closed,
  pins, index rule) and the local update of the face, vertex and edge tables.

Second line, labelled as such: against the old run with its energy, 0.54 to 0.64 s per
proposal (measured on 9 December, baseline/m0). That figure includes work the new core does
not do yet.
"""
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.json_io import from_legacy  # noqa: E402
from src.lattice.state import FlipStatus  # noqa: E402
from src.simulation.flip_engine import FlipEngine  # noqa: E402

SOURCE = ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json"
OLD_SECONDS = (0.54, 0.64)


class NoEnergy:
    def compute_local_energy(self, tile_id, tiling_data):
        return 0.0


def bench_old(flips=60):
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    engine = FlipEngine(None, NoEnergy())
    rng = random.Random(1)
    clusters = engine.find_flippable_hexagons(data)
    times = []
    for _ in range(flips):
        cluster = clusters[rng.randrange(len(clusters))]
        start = time.perf_counter()
        ok = engine.apply_flip(list(cluster), data)
        times.append(time.perf_counter() - start)
        assert ok
        clusters = engine.find_flippable_hexagons(data)      # not timed
    times.sort()
    median = times[len(times) // 2]
    print(f"old engine, geometry only (apply_flip, stub energy), {flips} flips: median {median * 1e3:.1f} ms, "
          f"fastest {times[0] * 1e3:.1f} ms")
    return median


def bench(state, label, rounds=5, proposals=100000):
    rng = random.Random(1)
    best = float("inf")
    for _ in range(rounds):
        pool = state.flippable_vertices()
        targets = [pool[rng.randrange(len(pool))] for _ in range(proposals // 100)]
        start = time.perf_counter()
        done = 0
        for repeat in range(100):
            for vertex in targets:
                status, centre = state.flip(vertex)       # proposal carried out
                state.flip(centre)                        # and undone: two flips, state restored
                done += 2
        best = min(best, (time.perf_counter() - start) / done)
    slots = state.slot_vert
    start = time.perf_counter()
    counts = 0
    picks = 300000
    for _ in range(picks):
        status, _ = state.flip(slots[rng.randrange(len(slots))])
        counts += status is FlipStatus.DONE
    per_pick = (time.perf_counter() - start) / picks
    print(f"{label}: {best * 1e6:.1f} us per flip carried out; uniform picks over all vertices "
          f"{per_pick * 1e6:.1f} us per pick ({counts / picks:.2f} of picks flip)")
    return best


def main():
    old = bench_old()
    reference = bench(from_legacy(json.loads(SOURCE.read_text(encoding='utf-8'))), "new core, reference, 4,406 tiles")
    cells = [bench(make_approximant(3, 2), "new core, periodic cell, 76 tiles"),
             bench(make_approximant(21, 13), "new core, periodic cell, 3,571 tiles")]
    ratio = old / reference
    print(f"HEADLINE, geometry against geometry on the same 4,406-tile tiling: {ratio:,.0f} times faster "
          f"({old * 1e3:.1f} ms against {reference * 1e6:.1f} us)")
    slowest = max([reference] + cells)
    print(f"Second line, against the old run with its energy (0.54 to 0.64 s per proposal, 9 December): "
          f"{OLD_SECONDS[0] / slowest:,.0f} to {OLD_SECONDS[1] / min([reference] + cells):,.0f} times")
    print(f"RESULT: {'PASS' if ratio >= 1000 else 'FAIL'} (needed 1,000, geometry against geometry)")
    return 0 if ratio >= 1000 else 1


if __name__ == "__main__":
    sys.exit(main())
