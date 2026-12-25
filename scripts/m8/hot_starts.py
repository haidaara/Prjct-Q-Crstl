"""Makes the hot starts of the M8 runs (kept in data/m8/hot): ``--dry`` those of the dry run.
They are the common beginning of all conditions; no result and no criterion comes from them."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m8 import common as C  # noqa: E402
from scripts.m8 import parts as P  # noqa: E402

if __name__ == "__main__":
    P.DRY = "--dry" in sys.argv
    jobs = {(s["cell"], s["hot"]) for specs in P.all_conditions().values() for s in specs}
    for name in ("w55", "w34", "w89", "w145"):
        t0 = time.time()
        mine = sorted((j for j in jobs if j[0] == name), key=str)
        C.hot_starts(mine)
        print(f"{name}: {len(mine)} hot starts ({time.time() - t0:.0f} s)", flush=True)
