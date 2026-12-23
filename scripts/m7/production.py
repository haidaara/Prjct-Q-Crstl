"""M7 production runs. ``python scripts/m7/production.py`` runs every part in order;
``python scripts/m7/production.py p2 p3`` only those. Finished runs are kept in
data/m7/runs and are not run again, so after a restart of the machine the same command goes
on where it stopped. About an hour and a half on four cores for everything."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m7 import common as C  # noqa: E402
from scripts.m7 import parts as P  # noqa: E402


def main(argv):
    if "--dry" in argv:
        P.DRY = True
        C.STORE_PREFIX = "dry_"
        argv = [a for a in argv if a != "--dry"]
    for part in argv or P.PARTS:
        for name, (runner, specs) in P.conditions(part).items():
            t0 = time.time()
            results = C.run_condition(name, specs, runner=C.run_m6 if runner == "m6" else C.one_run)
            energies = sorted(r["final_energy"] for r in results)
            print(f"{name}: {len(results)} runs, final energies {energies[0]} to {energies[-1]}, "
                  f"median {energies[len(energies) // 2]} ({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
