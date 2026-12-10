#!/usr/bin/env python3
"""M1 exit test, item 5: time per real flip proposal in the new core.

A "real flip proposal" is a proposal on a vertex that can flip: decide, carry out, and (for
half of them, as a rejected Metropolis move would need) undo. The old engine's figure is
0.54 to 0.64 s per proposal with its energy (measured 9 December, baseline/m0) and the
geometry-only time printed by compare_with_old_engine.py.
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
          f"{per_pick * 1e6:.1f} us per pick ({counts / picks:.2f} of picks flip); "
          f"faster than the old engine by {OLD_SECONDS[0] / best:,.0f} to {OLD_SECONDS[1] / best:,.0f}")
    return best


def main():
    worst = 0.0
    worst = max(worst, bench(from_legacy(json.loads(SOURCE.read_text(encoding='utf-8'))), "reference, 4,406 tiles"))
    worst = max(worst, bench(make_approximant(3, 2), "periodic cell, 76 tiles"))
    worst = max(worst, bench(make_approximant(21, 13), "periodic cell, 3,571 tiles"))
    ratio = OLD_SECONDS[0] / worst
    print(f"RESULT: {'PASS' if ratio >= 1000 else 'FAIL'} (slowest case is {ratio:,.0f} times faster; needed 1,000)")
    return 0 if ratio >= 1000 else 1


if __name__ == "__main__":
    sys.exit(main())
