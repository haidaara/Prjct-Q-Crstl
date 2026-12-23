"""The states of energy 0 that can be reached from the perfect patch through energy 1, and
whether each is a piece of a grid (Penrose) tiling: the M2 window excess (minimax placement) is
negative exactly when one window position holds every vertex strictly inside.

Asked by the References cross-check of M3 (brain-map/16): "all shared edges matched" alone
does not show that a state is a legal Penrose patch.

Run: python scripts/m3/zero_energy_states.py > docs/m3/logs/zero_energy_states.log
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import cut_round_pore, load_reference  # noqa: E402
from exit_test import FOUR, low_states  # noqa: E402
from src.measures.perp import window_report  # noqa: E402


def main():
    for radius in (0.0, 8.0):
        state = load_reference()
        removed = cut_round_pore(state, radius) if radius else []
        found = low_states(state, 1, 4000)
        print(f"pore of {len(removed)} tiles: {len(found)} states with energy <= 1")
        for key, (energy, moved, path) in sorted(found.items(), key=lambda kv: kv[1][1]):
            if energy:
                continue
            work = state.copy()
            for vertex in path:
                work.flip(vertex)
            report = window_report(work, "minimax")
            assert FOUR.total(work) == 0
            verdict = ("piece of a grid tiling" if report["excess"] < -1e-9 else
                       "on the window edge" if report["excess"] <= 1e-9 else "NOT inside one window")
            print(f"  energy 0, {moved} tiles moved, {len(path)} flips: window excess {report['excess']:+.6f}, "
                  f"outside {report['outside']}: {verdict}")


if __name__ == "__main__":
    main()
