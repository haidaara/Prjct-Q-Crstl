#!/usr/bin/env python3
"""M1 exit test, item 5: time per real flip proposal in the new core.

Headline: geometry against geometry.

* Old side: 135.1 ms per ``FlipEngine.apply_flip`` with a stub in place of the energy model
  (lift bookkeeping and the global rebuild of the adjacency graph, no energy). Measured by
  this script on 10 December 2026 (docs/m1/logs/benchmark.log, where both sides ran on one
  machine). The old engine was removed on 25 December 2026, so this is now a recorded number
  and the ratio printed here compares two machines.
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

SOURCE = ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json"
OLD_SECONDS = (0.54, 0.64)
OLD_FLIP = 0.1351                # seconds, geometry only, docs/m1/logs/benchmark.log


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
    reference = bench(from_legacy(json.loads(SOURCE.read_text(encoding='utf-8'))), "new core, reference, 4,406 tiles")
    cells = [bench(make_approximant(3, 2), "new core, periodic cell, 76 tiles"),
             bench(make_approximant(21, 13), "new core, periodic cell, 3,571 tiles")]
    ratio = OLD_FLIP / reference
    print(f"HEADLINE, geometry against geometry on the same 4,406-tile tiling: {ratio:,.0f} times faster "
          f"({OLD_FLIP * 1e3:.1f} ms recorded on 10 December 2026, against {reference * 1e6:.1f} us now)")
    slowest = max([reference] + cells)
    print(f"Second line, against the old run with its energy (0.54 to 0.64 s per proposal, 9 December): "
          f"{OLD_SECONDS[0] / slowest:,.0f} to {OLD_SECONDS[1] / min([reference] + cells):,.0f} times")
    print(f"RESULT: {'PASS' if ratio >= 1000 else 'FAIL'} (needed 1,000, geometry against geometry)")
    return 0 if ratio >= 1000 else 1


if __name__ == "__main__":
    sys.exit(main())
