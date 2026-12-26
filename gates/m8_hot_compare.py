"""Hot starts made on another machine: two of a set made again here and compared byte for byte before any is used (gates/protocols/m8.md, 15:47 UTC, 25 December 2026).

Compared are the bytes of the three arrays of a start (labels of the vertices, neighbours, coordinates; with their types and shapes); the bytes of the packed file
also depend on the zlib of the machine, so its checksum is only listed. The two are drawn by the system's random numbers after the files have arrived. The checksum of every file is compared with the sender's list. One differing byte
stops the gate: nothing is taken over and the whole set has to be made here. Otherwise the files that are missing here are copied to the store; those that
were made here as well are compared too. Record: gates/records/logs/m8/hot_<set>.json (checksum and machine of every file of the set).

Run:  python gates/m8_hot_compare.py SET FOLDER [WORKERS]           FOLDER holds G53/hot or G56/hot/... and SHA256SUMS, as m8_hot_starts.py writes them
"""
import hashlib
import json
import random
import re
import shutil
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import m8_hot_starts as H

LOG = H.ROOT / "gates" / "records" / "logs" / "m8"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def content(path):
    h = hashlib.sha256()
    with np.load(path) as z:
        for key in sorted(z.files):
            h.update(f"{key} {z[key].dtype.str} {z[key].shape};".encode() + z[key].tobytes())
    return h.hexdigest()


def again(job):
    name, k, folder = job
    H.STORE = Path(folder)
    H.make((name, k))
    return k, content(H.path(name, k))


if __name__ == "__main__":
    name, folder, workers = sys.argv[1], Path(sys.argv[2] + "/"), int(sys.argv[3]) if len(sys.argv) > 3 else 2
    sub = H.SETS[name][4]
    theirs = {int(p.stem): digest(p) for p in (folder / sub).glob("*.npz")}
    listed = {m[1]: m[0] for m in re.findall(r"^([0-9a-f]{64}) [ *](\S+)$", next(folder.rglob("SHA256SUMS")).read_text(), re.M)}
    wrong = [k for k, d in theirs.items() if d not in listed.values()]
    inside = {k: content(folder / sub / f"{k}.npz") for k in theirs}
    mine = {k: content(H.path(name, k)) for k in range(H.STARTS) if H.path(name, k).exists()}
    draw, new = random.SystemRandom(), sorted(set(theirs) - set(mine))           # first those not made here yet
    chosen = sorted(draw.sample(new, min(2, len(new))) + draw.sample(sorted(set(theirs) & set(mine)), max(0, 2 - len(new))))
    print(f"{name}: {len(theirs)} files from the other machine, {len(wrong)} not in its list; {len(mine)} made here; chosen now: {chosen}", flush=True)
    with tempfile.TemporaryDirectory(prefix="hot_") as temp, Pool(workers) as pool:
        made = dict(pool.map(again, [(name, k, temp) for k in chosen], chunksize=1))
    both = {k: (inside[k], (mine | made)[k]) for k in theirs if k in mine or k in made}
    differ = [k for k, (a, b) in both.items() if a != b]
    print(f"  made on both machines: {sorted(both)}; differ: {differ}", flush=True)
    here = {k: digest(H.path(name, k)) for k in mine}
    record = {"set": name, "seeds": H.SETS[name][3], "sweeps": H.SETS[name][2], "chosen after arrival": chosen, "made on both": {k: list(v) for k, v in both.items()},
              "differ": differ, "not in the sender's list": wrong,
              "files": {k: {"sha256 of the file": (theirs | here)[k], "sha256 of the arrays": (inside | mine)[k], "machine": "runner's" if k in mine else "M8 thread's"}
                        for k in sorted(theirs | here)}}
    LOG.mkdir(parents=True, exist_ok=True)
    (LOG / f"hot_{name}.json").write_text(json.dumps(record, indent=1))
    if differ or wrong:
        raise SystemExit("STOP: the whole set is to be made here")
    for k in theirs:
        target = H.path(name, k)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            temp = target.with_name(f"{k}.tmp")
            shutil.copyfile(folder / sub / f"{k}.npz", temp)
            temp.replace(target)
    have = [k for k in range(H.STARTS) if H.path(name, k).exists()]
    print(f"  in the store now: {len(have)} of {H.STARTS}")
