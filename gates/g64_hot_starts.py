"""G64, beside line D: M9's hot starts made on a third machine (25 December 2026, 20:18 UTC, before any run of the production had been looked at).

M9 makes its hot starts on the two machines of its production and compares them byte for byte. Here the 40 clean ones, from which all runs but those with a fitting wall start, are made once
more by M9's own make_hot on the runner's machine and compared, array by array, with every copy that lies in the folders given. G66 starts from the runner's.

Run:  python gates/g64_hot_starts.py make [WORKERS]          data/gates/m9/G64/hot
      python gates/g64_hot_starts.py compare FOLDER [FOLDER ..]
"""
import hashlib
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import m8_tools as T
from common import Gate
from scripts.m9 import common as C

OWN, ARRAYS = T.ROOT / "data" / "gates" / "m9" / "G64" / "hot", ("nb", "sect", "idx", "coord")


def make(k):
    C.STARTS = OWN
    t0 = time.time()
    C.make_hot((k, None))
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
    print("  SHA-256 of the arrays: " + ", ".join(f"{k[6:-4]} {v[:12]}" for k, v in mine.items()))
    return 0 if g.close() else 1


if __name__ == "__main__":
    if sys.argv[1] == "make":
        with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 2) as pool:
            for k, t in pool.imap_unordered(make, range(40), chunksize=1):
                print(f"  hot start {k}: {t:.0f} s", flush=True)
    else:
        sys.exit(compare(sys.argv[2:]))
