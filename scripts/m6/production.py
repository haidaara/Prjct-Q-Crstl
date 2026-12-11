"""M6 production runs. ``python scripts/m6/production.py`` runs every part in order;
``python scripts/m6/production.py p3 p4`` only those. Finished runs are kept in
data/m6/runs and are not run again, so after a restart of the machine the same command
goes on where it stopped. About two hours on four cores for everything."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m6.common import lowest_sets, run_condition  # noqa: E402
from scripts.m6.parts import PARTS, conditions  # noqa: E402


def main(argv):
    parts = argv or PARTS
    for tiles in (29, 76, 199, 521, 1364, 3571):       # listed once, before the workers start
        sets = lowest_sets(tiles)
        print(f"lowest states of the {tiles}-tile cell: sets of {len(sets['A'])} and {len(sets['B'])}", flush=True)
    for part in parts:
        for name, specs in conditions(part).items():
            t0 = time.time()
            results = run_condition(name, specs)
            print(f"{name}: {len(results)} runs, {sum(r['final_energy'] == 2 for r in results)} end at energy 2 "
                  f"({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
