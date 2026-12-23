"""G32. Low-temperature law with a counted coefficient (gates/protocols/stage4.md)

Law: for large beta, <E> - E0 = 2 (Omega_1 / Omega_0) x + (4 Omega_2 / Omega_0 - 2 (Omega_1 / Omega_0)^2)
x^2 + ..., x = exp(-2 beta), Omega_k = number of states of energy E0 + 2k (Tang and Jaric Eq. 6.11).

Counting, separate from all sampling: search by flips from the generator's tiling and its half-turn
image through all states of energy <= E0 + 4 with hashed names (gates/g32_count.c). Omega_2 is a lower
bound (states of that level reached only through higher ones are missed). 29 tiles: must equal the
exact table (32, 356, 1,478). Cells 76 and 199; a count that passes 20 million states is stopped.
Outside target: ChatGPT enumerated WITHOUT flips 98, 5,754, 149,136 (76 tiles) and 288, 69,812,
7,936,896 (199 tiles).
- 0. Omega_0 and Omega_1 equal ChatGPT's counts, Omega_2 is not above. A flip count below the flip-free
  one is a finding for the gates thread.
Sampling: rejection-free sampler at beta = 4, 4.5, 5, 5.5, 6; 32 chains each.
- A. 29 tiles: (<E> - E0) / x at each beta against the exact value from the table, z lines.
- B. 76 and 199 tiles: measured (<E> - E0) / x at beta 5, 5.5 and 6 against 2 Omega_1 / Omega_0 plus
  the x^2 term, z lines. Above the counted value: first-level states that the closure missed.
- C. The share of time in the lowest level, p0, against 1 / (1 + (Omega_1 / Omega_0) x + ...).

Choices of the runner where the text leaves one open (22 December 2026, fixed before the sampling):
- NOT blind for line 0: the counting program was tried while it was written, and the counts of the 29-
  and the 76-tile cell and the first two levels of 199 tiles were seen then. No sampling was seen.
- The count is repeated with the limit E0 + 2. The states of the first level that are missing there are
  reached only through E0 + 4 (traps, two units deep). At beta 6 no run visits them often enough, so a
  measured coefficient may be low by up to their share of Omega_1, which is printed.
- Sampler: the compiled rejection-free one (`OpenSampler`). Half of the chains start from the
  generator's tiling, half from its half-turn image; 100,000 sweeps are dropped; then 2^20 readings of
  E, 4 sweeps apart. A chain is stored as 1,024 bin means of E and of the indicator E = E0.
- Error: scatter of the 32 chain means. Trust is asked of each chain's bin series
  (`errors.mean_with_error`). A line with fewer than 24 trusted chains is "not judged" and is run
  longer. Lines with |z| >= 3.29 are repeated with fresh seeds and four times the readings, |z| < 2.58.
- C is judged at every beta on 29 tiles (exact table) and at beta 5, 5.5, 6 on the others, with the
  Omega_2 term; the size of the first neglected term is printed as (Omega_2 / Omega_0) (Omega_1 /
  Omega_0) x^3.
- 521 tiles are not counted (its second level would pass 20 million states by far).

Amendment (gates thread, 23 December 2026, 11:40 UTC; stage4.md; line 0 had been seen, the sampling not): a judged
line with fewer than 24 trusted chains is UNJUDGED and the gate INCOMPLETE. Line 0 also records the count of 76
tiles with the limit E0 + 6 (on 199 tiles that limit passes 20 million states). Counts are kept in the store.

  python gates/g32_low_temperature.py [count]
"""
import ctypes
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from multiprocessing import Pool
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"      # one thread per worker

import numpy as np

from common import RECORDS, ROOT, Gate
from scripts.m5.common import start_state
from src.energy.matching_rules import MatchingRuleEnergy
from src.sampler import errors, exact
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler

BETAS = (4.0, 4.5, 5.0, 5.5, 6.0)
CELLS = (29, 76, 199)
WITHOUT_FLIPS = {29: (32, 356, 1478), 76: (98, 5754, 149136), 199: (288, 69812, 7936896)}
E0, LIMIT = 2, 20_000_000
READINGS, SPACING, BINS, DISCARD, CHAINS = 1 << 20, 4, 1024, 100_000, 32
STORE = ROOT / "data" / "gates" / "g32"


def counter():
    out = Path(tempfile.mkdtemp(prefix="g32_")) / "count.so"
    subprocess.run(["cc", "-O3", "-shared", "-fPIC", "-o", str(out), str(ROOT / "gates" / "g32_count.c")], check=True)
    lib = ctypes.CDLL(str(out))
    p = np.ctypeslib.ndpointer(dtype=np.int32, flags="C_CONTIGUOUS")
    q = np.ctypeslib.ndpointer(dtype=np.int64, flags="C_CONTIGUOUS")
    lib.g32_count.argtypes = [ctypes.c_int, ctypes.c_int, p, p, p, ctypes.c_int, ctypes.c_longlong, q, q]
    return lib


def count(job):
    """({energy: states} and more) of one cell up to energy ``top``, kept in the store."""
    path = STORE / "count_{}_{}.json".format(*job)
    if not path.exists():
        STORE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(count_anew(job)))
    r = json.loads(path.read_text())
    return job, r | {"levels": {int(e): k for e, k in r["levels"].items()}}


def count_anew(job):
    tiles, top = job
    t0 = time.time()
    starts = [FastSampler(start_state(tiles, turned), 1.0, seed="g32") for turned in (False, True)]
    nb, idx, coord = (np.ascontiguousarray(np.stack([getattr(s, a) for s in starts]), dtype=np.int32) for a in ("nb", "idx", "coord"))
    found, fresh = np.zeros(top + 1, dtype=np.int64), np.zeros(2, dtype=np.int64)
    complete = counter().g32_count(starts[0].n, 2, nb, idx, coord, top, LIMIT, found, fresh)
    return {"levels": {int(e): int(k) for e, k in enumerate(found) if k}, "from_each_start": fresh.tolist(),
            "complete": bool(complete), "seconds": round(time.time() - t0, 1)}


def chain(job):
    tiles, beta, k, readings, tag = job
    path = STORE / f"{tag}_{tiles}_{beta}_{k}_{readings}.npy"
    if path.exists():
        return job, np.load(path)
    s = OpenSampler(start_state(tiles, bool(k % 2)), beta, seed=f"{tag}/{tiles}/{beta}/{k}")
    s.advance(DISCARD * s.n)
    step, per = SPACING * s.n, readings // BINS
    out = np.empty((2, BINS))
    for b in range(BINS):
        total = low = 0
        for _ in range(per):
            s.advance(step)
            total += s.energy - E0
            low += s.energy == E0
        out[:, b] = total / per, low / per
    if s.verify() != s.energy:
        raise AssertionError("energy recount failed")
    STORE.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp.npy")
    np.save(temp, out)
    temp.replace(path)
    return job, out


def measure(pool, wanted, readings, tag):
    """{(tiles, beta): {"E": (mean, error, trusted chains), "p0": the same}}"""
    jobs = [(t, b, k, readings, tag) for t, b in wanted for k in range(CHAINS)]
    got = {}
    for job, out in pool.imap_unordered(chain, sorted(jobs, key=lambda j: (-j[0], j[1])), chunksize=1):
        got.setdefault(job[:2], []).append(out)
    result = {}
    for key, rows in got.items():
        a = np.array(rows)
        result[key] = {}
        for i, name in enumerate(("E", "p0")):
            m = a[:, i].mean(axis=1)
            trusted = sum(errors.mean_with_error(list(r))["trusted"] for r in a[:, i])
            result[key][name] = (float(m.mean()), float(m.std(ddof=1) / math.sqrt(len(m))), trusted)
    return result


def exact_29(beta):
    """(<E> - E0, p0) from the exact table of the 29-tile cell."""
    if not hasattr(exact_29, "energies"):
        exact_29.energies = np.array(exact.list_states(start_state(29), MatchingRuleEnergy.four_level()).energies)
    w = np.exp(-beta * (exact_29.energies - E0))
    return float((w * (exact_29.energies - E0)).sum() / w.sum()), float((exact_29.energies == E0).sum() / w.sum())


def predictions(levels, tiles, beta):
    """((<E> - E0) / x, p0, size of the first term left out of p0)."""
    x = math.exp(-2 * beta)
    if tiles == 29:
        e, p0 = exact_29(beta)
        return e / x, p0, 0.0
    r1, r2 = levels[E0 + 2] / levels[E0], levels[E0 + 4] / levels[E0]
    return 2 * r1 + (4 * r2 - 2 * r1 * r1) * x, 1 / (1 + r1 * x + r2 * x * x), r1 * r2 * x ** 3


def main(argv):
    gate = Gate("G32", "Low-temperature law with a counted coefficient")
    with Pool(4) as pool:
        counts = {}
        for (tiles, top), r in pool.imap_unordered(count, [(199, 6), (76, 8), (76, 6), (29, 6), (199, 4), (76, 4), (29, 4)], chunksize=1):
            counts[(tiles, top)] = r
        for tiles in CELLS:
            r, low = counts[(tiles, 6)], counts[(tiles, 4)]
            have, want = tuple(r["levels"].get(E0 + 2 * k, 0) for k in range(3)), WITHOUT_FLIPS[tiles]
            ok = r["complete"] and have[:2] == want[:2] and (have[2] == want[2] if tiles == 29 else have[2] <= want[2])
            deep = have[1] - low["levels"].get(E0 + 2, 0)
            gate.line(f"0 {tiles} tiles: the counts by flips equal the counts without flips", ok,
                      f"by flips {have}, without {want}; {r['seconds']} s, complete {r['complete']}; first-level states reached "
                      f"only through energy {E0 + 4}: {deep} ({deep / have[1]:.2%})")
            if (tiles, 8) in counts:
                r = counts[(tiles, 8)]
                print(f"  record: {tiles} tiles with the limit {E0 + 6}: {r['levels']}, complete {r['complete']}, {r['seconds']} s", flush=True)
            if not ok:
                gate.finding("S1", f"G32 0 {tiles} tiles: by flips {have}, without flips {want} (for the gates thread to weigh)")
        rows = {}
        if argv != ["count"]:
            wanted = [(t, b) for t in CELLS for b in BETAS]
            first = measure(pool, wanted, READINGS, "G32")

            def lines(key, got):
                """[(line name, z, trusted, detail)] of one condition"""
                tiles, beta = key
                x = math.exp(-2 * beta)
                slope, p0, left = predictions(counts[(tiles, 6)]["levels"], tiles, beta)
                e, de, te = got["E"]
                p, dp, tp = got["p0"]
                out = [(f"{'A' if tiles == 29 else 'B'} {tiles} tiles, beta {beta}: (<E> - E0) / x", (e / x - slope) / (de / x), te,
                        f"measured {e / x:.4f} +- {de / x:.4f}, law {slope:.4f}"),
                       (f"C {tiles} tiles, beta {beta}: share of time in the lowest level", (p - p0) / dp, tp,
                        f"measured {p:.7f} +- {dp:.1e}, law {p0:.7f} (next term {left:.1e})")]
                return out
            redo = [k for k in wanted if (k[0] == 29 or k[1] >= 5) and any(abs(z) >= 3.29 or t < 24 for _, z, t, _ in lines(k, first[k]))]
            second = measure(pool, redo, 4 * READINGS, "G32/repeat".replace("/", "-")) if redo else {}
            for key in wanted:
                judged = key[0] == 29 or key[1] >= 5
                again = lines(key, second[key]) if key in second else [None, None]
                for (name, z, trusted, detail), b in zip(lines(key, first[key]), again):
                    text = f"{detail}; z {z:+.2f}; {trusted}/{CHAINS} chains trusted"
                    ok, known = abs(z) < 3.29, trusted >= 24
                    if b and (not ok or not known):
                        text += f"; REPEAT {b[3]}; z {b[1]:+.2f}; {b[2]}/{CHAINS} trusted"
                        ok, known = abs(b[1]) < 2.58, b[2] >= 24
                    if not judged:
                        print(f"[ -- ] {name} (record only): {text}", flush=True)
                        continue
                    if not known:
                        gate.unjudged(name, "fewer than 24 trusted chains", text)
                        continue
                    gate.line(name, ok, text)
                    if not ok:
                        gate.finding("S1", f"G32 {name}: {text} (for the gates thread to weigh)")
                rows[f"{key[0]} {key[1]}"] = {"first": first[key], "repeat": second.get(key),
                                              "law": predictions(counts[(key[0], 6)]["levels"], *key)}
    gate.close()
    rec = json.loads((RECORDS / "G32.json").read_text())
    rec.update(counts={f"{t} up to {top}": r for (t, top), r in counts.items()}, table=rows)
    (RECORDS / "G32.json").write_text(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
