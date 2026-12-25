"""M9 production runs. ``python scripts/m9/production.py`` runs every part; ``... a c`` only those;
``--dry`` a tenth of the runs on pilot seeds. Finished runs are kept in data/m9/runs, so after a
restart the same command goes on where it stopped."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m9 import common as C  # noqa: E402
from scripts.m9 import parts as P  # noqa: E402


def main(argv):
    if "--dry" in argv:
        P.DRY, C.STORE_PREFIX = True, "dry_"
        argv = [a for a in argv if a != "--dry"]
    t0 = time.time()
    for part in argv or P.PARTS:
        todo = P.conditions(part)
        left = {name: len(specs) for name, specs in todo.items()}
        print(f"part {part}: {sum(left.values())} runs in {len(left)} conditions", flush=True)
        for name, r in C.run_all(todo):
            bad = [k for k, ok in r["checks"].items() if not ok]
            if bad:
                print(f"  FAILED CHECK {bad} in {r['seed']}", flush=True)
            left[name] -= 1
            if not left[name]:
                print(f"  {time.time() - t0:7.0f} s  {name} done", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
