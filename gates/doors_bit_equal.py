"""Do the door fixes leave every production run on its path?

For every condition of the M5, M6 and M7 production lists the first and the last specification are
run by the real run function of the tree this script stands in, with every length cut (hot start 3
sweeps, each stage at most 3 sweeps, 3 readings), and everything the run returns is hashed except
its wall time. Run it in a tree before and in a tree after the fixes and compare the two files:

  python gates/doors_bit_equal.py out.json
"""
import copy
import hashlib
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from scripts.m5 import common as C5, production as P5  # noqa: E402
from scripts.m6 import common as C6, parts as P6  # noqa: E402
from scripts.m7 import common as C7, parts as P7  # noqa: E402

CUT = 3
C6.hot_sweeps = C7.hot_sweeps = lambda *_: CUT


def shorten(spec):
    spec = copy.deepcopy(spec)
    for key in ("stages", "damage"):
        if isinstance(spec.get(key), list):
            spec[key] = [[s[0], min(CUT, s[1]), *s[2:]] for s in spec[key]]
    if isinstance(spec.get("damage"), dict):
        spec["damage"]["sweeps"] = CUT
    if isinstance(spec.get("readings"), dict):
        spec["readings"] = {"after": 1, "every": 1, "count": 2}
    elif spec.get("readings"):
        spec["readings"] = [1, 7, 20]
    return spec


def text(x):
    if isinstance(x, dict):
        return {str(k): text(v) for k, v in sorted(x.items(), key=lambda p: str(p[0])) if k != "seconds"}
    if isinstance(x, (list, tuple)):
        return [text(v) for v in x]
    if isinstance(x, np.ndarray):
        return [str(x.dtype), x.tolist()]
    return x.item() if isinstance(x, np.generic) else x


def one(job):
    kind, name, spec = job
    try:
        if kind == "m5":
            out = C5.run_chain(**{**spec, "samples": CUT, "discard": CUT, "hot_start": min(CUT, spec["hot_start"])}, store=False)
        else:
            out = {"m6": C6.one_run, "m7": C7.one_run, "run_m6": C7.run_m6}[kind](shorten(spec))
        return f"{kind} {name}", hashlib.sha256(json.dumps(text(out), sort_keys=True).encode()).hexdigest()
    except Exception as err:
        return f"{kind} {name}", f"{type(err).__name__}: {err}"


def jobs():
    five = {}
    for s in P5.all_chain_settings() + P5.small_settings():
        five.setdefault((s["tiles"], s["beta"]), []).append(s)
    for key, specs in five.items():
        for s in (specs[0], specs[-1]):
            yield "m5", f"{key} seed {s['seed']}", s
    for part in P6.PARTS:
        for name, specs in P6.conditions(part).items():
            for s in {json.dumps(x): x for x in (specs[0], specs[-1])}.values():
                yield "m6", f"{part} {name} {s['seed']}", s
    for part in P7.PARTS:
        for name, (runner, specs) in P7.conditions(part).items():
            for s in {json.dumps(x): x for x in (specs[0], specs[-1])}.values():
                yield ("run_m6" if runner == "m6" else "m7"), f"{part} {name} {s['seed']}", s


if __name__ == "__main__":
    with Pool(4) as pool:
        out = dict(pool.imap_unordered(one, list(jobs()), chunksize=1))
    Path(sys.argv[1]).write_text(json.dumps(out, indent=0, sort_keys=True))
    bad = {k: v for k, v in out.items() if ":" in v}
    print(f"{len(out)} runs, {len(bad)} errors {dict(list(bad.items())[:5])}")
