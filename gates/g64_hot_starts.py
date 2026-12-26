"""G64, beside line D: M9's hot starts made on a third machine (25 December 2026, 20:18 UTC, before any run of the production had been looked at).

M9 makes its hot starts on the two machines of its production and compares them byte for byte. Here the 40 clean ones, from which all runs but those with a fitting wall start, are made once
more by M9's own make_hot on the runner's machine and compared, array by array, with every copy that lies in the folders given. G66 starts from the runner's.
The 80 with a fitting wall (21:25 UTC, when the second machine had made its own): every file of one folder against that of the other, and two of each kind, drawn by the system's random numbers after
the files had arrived, made here as well.

Run:  python gates/g64_hot_starts.py make [WORKERS]          data/gates/m9/G64/hot
      python gates/g64_hot_starts.py fitted FOLDER         draws two of each kind and makes them (kept in data/gates/m9/G64/hot/drawn.json)
      python gates/g64_hot_starts.py compare FOLDER [FOLDER ..]
"""
import hashlib
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import m8_tools as T
from common import Gate
from scripts.m9 import common as C
from scripts.m9 import parts as P

OWN, ARRAYS = T.ROOT / "data" / "gates" / "m9" / "G64" / "hot", ("nb", "sect", "idx", "coord")


def make(k):
    """Hot start k of the cell with its strip alone, or (number, wall) with a wall that fits."""
    C.STARTS = OWN
    t0 = time.time()
    C.make_hot(k if isinstance(k, tuple) else (k, None))
    return k, time.time() - t0


def digest(path):
    with np.load(path) as z:
        return hashlib.sha256(b"".join(z[a].tobytes() + str((z[a].shape, z[a].dtype)).encode() for a in ARRAYS)).hexdigest()


def compare(folders):
    g = Gate("G64_hot", "M9's clean hot starts made on a third machine")
    mine = {p.name: digest(p) for p in sorted(OWN.glob("clean-*.npz"))}
    for folder in folders:
        theirs = {p.name: digest(p) for p in sorted(Path(folder).glob("clean-*.npz")) if p.name[6:-4].isdigit()}
        wrong = [k for k in mine.keys() | theirs.keys() if mine.get(k) != theirs.get(k)]
        g.line(f"{Path(folder).parent.name or folder}: 40 clean hot starts equal the runner's, array by array", len(mine) == 40 and not wrong, f"{len(theirs)} files there, {len(mine)} here; different or missing: {sorted(wrong)[:8] or 'none'}")
    fits = [{p.name: digest(p) for p in sorted(Path(f).glob("p*_*.npz"))} for f in folders]
    drawn = json.loads((OWN / "drawn.json").read_text()) if (OWN / "drawn.json").exists() else []
    if len(folders) == 2:
        wrong = [k for k in fits[0].keys() | fits[1].keys() if fits[0].get(k) != fits[1].get(k)]
        g.line("80 hot starts with a fitting wall: both machines equal, array by array", len(fits[0]) == len(fits[1]) == 80 and not wrong,
               f"{len(fits[0])} and {len(fits[1])} files, {len({k.rsplit('-', 1)[0] for k in fits[0]})} kinds; different or missing: {sorted(wrong)[:8] or 'none'}")
        here = {name: digest(OWN / name) for name in drawn}
        g.line("four of them, drawn after the files had arrived, equal those made here", len(here) == 4 and all(f.get(k) == v for f in fits for k, v in here.items()),
               ", ".join(f"{k} {v[:12]}" for k, v in here.items()))
    print("  SHA-256 of the arrays: " + ", ".join(f"{k[6:-4]} {v[:12]}" for k, v in mine.items()))
    return 0 if g.close() else 1


if __name__ == "__main__":
    if sys.argv[1] == "fitted":
        OWN.mkdir(parents=True, exist_ok=True)
        kinds, C.STARTS = {(s["kind"], *s["form"]) for c in P.conditions("c").values() for s in c if s["wall"] == "fit"}, OWN
        if not (OWN / "drawn.json").exists():
            (OWN / "drawn.json").write_text(json.dumps([C.hot_path(k, f).name for f in sorted(kinds) for k in sorted(random.SystemRandom().sample(range(40), 2))]))
        drawn = json.loads((OWN / "drawn.json").read_text())
        with Pool(4) as pool:
            for k, t in pool.imap_unordered(make, [(k, f) for f in sorted(kinds) for k in range(40) if C.hot_path(k, f).name in drawn], chunksize=1):
                print(f"  hot start {k}: {t:.0f} s", flush=True)
    elif sys.argv[1] == "make":
        with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 2) as pool:
            for k, t in pool.imap_unordered(make, range(40), chunksize=1):
                print(f"  hot start {k}: {t:.0f} s", flush=True)
    else:
        sys.exit(compare(sys.argv[2:]))
