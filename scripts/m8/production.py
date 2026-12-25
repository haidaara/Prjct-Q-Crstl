"""M8 production runs. ``python scripts/m8/production.py`` runs every part in order;
``python scripts/m8/production.py p1 p3`` only those; ``--dry`` a tenth of the runs on pilot
seeds. Finished runs are kept in data/m8/runs and are not run again, so after a restart of the
machine the same command goes on where it stopped."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m8 import common as C  # noqa: E402
from scripts.m8 import parts as P  # noqa: E402


def main(argv):
    if "--dry" in argv:
        P.DRY = True
        C.STORE_PREFIX = "dry_"
        argv = [a for a in argv if a != "--dry"]
    for part in argv or P.PARTS:
        for name, specs in P.conditions(part).items():
            t0 = time.time()
            results = C.run_condition(name, specs)
            held = sum(r["held"]["E"] for r in results) / len(results)
            settled = sum(r["settled"]["E"] for r in results) / len(results)
            print(f"{part} {name}: {len(results)} runs, mean energy {sum(r['end']['E'] for r in results) / len(results):.1f}, "
                  f"held {held:.1f}, settled {settled:.1f}, all checks {all(all(r['checks'].values()) for r in results)} "
                  f"({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
