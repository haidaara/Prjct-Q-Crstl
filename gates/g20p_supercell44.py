"""G20P. The supercell of 44 tiles that the plan of 11 December named for G20 (gates/protocols/plan-gaps.md, 25 December 2026, 20:32 UTC)

Fixture s2u2v: periods 2u, 2v of the 11-tile cell, 44 tiles. Lines: those of G20 (gates/g20_supercells.py, whose functions run here) as first written at 297b252, with line P at beta 0 as
first written and at beta 1 beside it.
  C  census without flips = flip listing, state for state; where they differ, the missed states are checked by the core and grouped into flip components (reported)
  K  k per state by the census = k by the core's route
  B  the exact Metropolis table balances with x^E / k (x = 1/3, fractions), and does not without 1/k
  S  three samplers at beta 0, 0.5, 1, 2: counts per (energy, k) against exp(-beta E) / k; p > 0.001, one repeat with four times the data at p > 0.01; no sampled state outside the list
  P  the fast sampler's counts are refused by the weights without 1/k, p < 0.001: at beta 0 (first form) and at beta 1

Known before the run (counted on 25 December, 20:35 and 20:40 UTC, to answer whether the listing is within reach): flips reach 200,358 states, the census without flips finds 226,740, of
which 1,290 have k = 2 and 20 have k = 4. So line C is expected to fail as written, as it did on suv, and line P has little to see: without 1/k the states with k > 1 weigh about twice
their 0.3% share at beta 0, some 9 samples of 1,500 instead of 4.
Choices of the runner: the census is the C program gates/independent/census_general.c (the Python one would take hours and hold ten million finds in memory); before it is used it must equal
the Python census state for state on the three supercells of 22 tiles. The slowest time is computed once per temperature and shared by the samplers.

Run:  python gates/g20p_supercell44.py [WORKERS]
"""
import ctypes
import gc
import subprocess
import sys
import tempfile
import time
from collections import Counter
from fractions import Fraction
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import g20_supercells as g
from common import ROOT, Gate
from g20_supercells import census, exact

NAME, P_LINE, P_REPEAT = "s2u2v", 1e-3, 1e-2
g.FIXTURES[NAME] = (g.comb(2, g.u, 0, g.u), g.comb(2, g.v, 0, g.v))


def pack(state):
    """A canonical state of the Python census (sorted faces) as the bytes the C census writes."""
    out = np.empty(len(state), dtype=np.int64)
    for n, (base, i, j) in enumerate(state):
        x = 0
        for c in base:
            x = x << 7 | c + 64
        out[n] = x << 6 | i << 3 | j
    return out.tobytes()


def unpack(key):
    return [(tuple((int(x) >> 6 + 7 * (4 - c) & 127) - 64 for c in range(5)), int(x) >> 3 & 7, int(x) & 7) for x in np.frombuffer(key, dtype=np.int64)]


def compiled_census(U, V, most=2_000_000):
    """({packed canonical state: k}, finds over all roots)"""
    out = Path(tempfile.mkdtemp(prefix="g20p_")) / "census.so"
    subprocess.run(["cc", "-O3", "-shared", "-fPIC", "-o", str(out), str(ROOT / "gates" / "independent" / "census_general.c")], check=True)
    lib = ctypes.CDLL(str(out))
    p, q = (np.ctypeslib.ndpointer(dtype=t, flags="C_CONTIGUOUS") for t in (np.int32, np.int64))
    lib.census.argtypes, lib.census.restype = [p, p, p, ctypes.c_int, ctypes.c_longlong, q, p, ctypes.POINTER(ctypes.c_longlong)], ctypes.c_longlong
    census.setup(U, V)
    types = np.zeros((5, 5), dtype=np.int32)
    for pair, n in census.TYPES.items():
        types[pair] = n
    faces, k, finds = np.empty(most * census.NT, dtype=np.int64), np.empty(most, dtype=np.int32), ctypes.c_longlong()
    n = lib.census(np.array(census.W1, dtype=np.int32), np.array(census.W2, dtype=np.int32), types.reshape(-1).copy(), census.NT, most, faces, k, ctypes.byref(finds))
    if n < 0:
        raise SystemExit(f"More than {most} states.")
    faces = faces[:n * census.NT].reshape(n, census.NT)
    return {row.tobytes(): int(x) for row, x in zip(faces, k)}, finds.value


def same_census():
    """The C census against the Python one on the supercells of 22 tiles."""
    for name, periods in {**{k: g.FIXTURES[k] for k in ("s2u", "suv")}, "su2v": (g.u, g.comb(2, g.v, 0, g.v))}.items():
        fast = compiled_census(*periods)[0]
        slow = {pack(s): k for s, k in census.run(*periods).items()}
        if fast != slow:
            raise SystemExit(f"{name}: the two censuses differ.")
        print(f"  census in C = census in Python on {name}: {len(slow)} states, k {dict(Counter(slow.values()))}", flush=True)


def packed_key(faces):
    key, k = g.census_key(faces)
    return pack(key), k


def missed(left, listed):
    """Flip components of the states that the listing missed."""
    U, V = g.FIXTURES[NAME]
    out = []
    while left and len(out) < 40:
        st = g.TilingState(unpack(min(left)), periods=(U, V), index_offset=0, four_level=True)
        g.full_check(st)
        other = exact.list_states(st, g.FOUR)
        names = {packed_key(f)[0] for f in other.faces}
        out.append(f"{len(other)} states (valid, levels {other.levels()}, {len(names & listed)} shared with the listing)")
        print("  component:", out[-1], flush=True)
        left -= names
    return out + ([f"{len(left)} states not looked at"] if left else [])


if __name__ == "__main__":
    workers, t0 = int(sys.argv[1]) if len(sys.argv) > 1 else 2, time.time()
    gate = Gate("G20P", "The supercell of 44 tiles: census, class weights, samplers")
    same_census()
    cen, finds = compiled_census(*g.FIXTURES[NAME])
    print(f"  census without flips: {len(cen)} states, k {dict(Counter(cen.values()))}, {finds} finds over all roots, {time.time() - t0:.0f} s", flush=True)
    lst, ks = g.fixture(NAME)
    print(f"  listing by flips: {len(lst)} states, {time.time() - t0:.0f} s", flush=True)
    listed = {}
    for i, faces in enumerate(lst.faces):
        key, k = packed_key(faces)
        listed[key] = (i, k)
    left = set(cen) - set(listed)
    print(f"  names: {len(listed)}, missed {len(left)}, {time.time() - t0:.0f} s", flush=True)
    parts = missed(set(left), set(listed)) if left else []
    gate.line(f"C {NAME}: census without flips = flip listing", set(listed) == set(cen), f"{len(cen)} census states, {len(lst)} listed, {len(set(listed) ^ set(cen))} differ; levels {lst.levels()}"
              + ("; missed states form flip components: " + "; ".join(parts) if parts else ""))
    gate.line(f"K {NAME}: k by census = k by core route", set(listed) <= set(cen) and all(cen[key] == ks[i] == k for key, (i, k) in listed.items()),
              f"(energy, k) counts {dict(sorted(Counter(zip(lst.energies, ks)).items()))}")
    del listed, cen, left
    x, e0 = Fraction(1, 3), min(lst.energies)
    rows = exact.metropolis_table(lst, x)
    wk, wn = [x ** (e - e0) / k for e, k in zip(lst.energies, ks)], [x ** (e - e0) for e in lst.energies]
    bad_k, stat_k, bad_n = exact.detailed_balance_violations(rows, wk), exact.stationarity_defect(rows, wk), exact.detailed_balance_violations(rows, wn)
    gate.line(f"B {NAME}: exact balance with x**E/k, broken without 1/k", not bad_k and stat_k == 0 and bool(bad_n),
              f"violations with 1/k {len(bad_k)}, stationarity defect {stat_k}; without 1/k {len(bad_n)} pairs")
    del rows, wk, wn
    slow = {b: g.tau_attempts(lst, ks, b) for b in g.BETAS}
    print(f"  slowest times in attempts {({b: round(t, 1) for b, t in slow.items()})}, {time.time() - t0:.0f} s", flush=True)
    g.tau_attempts = lambda lst, ks, beta: slow[beta]
    share = {b: [sum(w for w, k in zip(g.weights(lst, ks, b, with_k), ks) if k > 1) for with_k in (True, False)] for b in (0.0, 1.0)}
    gc.collect()
    gc.freeze()
    jobs = [(NAME, k, b, (NAME, k, b), 1) for k in g.KINDS for b in g.BETAS]
    with Pool(workers) as pool:
        first = pool.map(g.task, jobs, chunksize=1)
        redo = [i for i, r in enumerate(first) if r["p"] <= P_LINE]
        again = dict(zip(redo, pool.map(g.task, [jobs[i][:3] + ((jobs[i][3], "repeat"), 4) for i in redo], chunksize=1))) if redo else {}
        warm = pool.map(g.task, [(NAME, "fast", 1.0, (NAME, "fast", 1.0, "P2"), 1)])[0]
    for i, ((f, k, b, *_), r) in enumerate(zip(jobs, first)):
        ok = not r["unknown"] and r["p"] > P_LINE
        detail = f"p {r['p']:.3g} ({r['p_detail']}), spacing {r['spacing']}, samples {r['samples']}; without 1/k p {r['p_naive']:.3g}"
        if i in again:
            r2 = again[i]
            ok = not r["unknown"] and not r2["unknown"] and r2["p"] > P_REPEAT
            detail += f"; repeat p {r2['p']:.3g} ({r2['p_detail']})"
        gate.line(f"S {f} {k} beta {b}", ok, detail + ("; a sampled state is not in the list" if r["unknown"] else ""))
    for b, r, form in ((0.0, first[0], "first form"), (1.0, warm, "beside it")):
        gate.line(f"P power, {form}: {NAME} fast beta {b} rejects weights without 1/k", r["p_naive"] < P_LINE,
                  f"p without 1/k {r['p_naive']:.3g} ({r['p_naive_detail']}); with 1/k {r['p']:.3g}; share of states with k > 1: {100 * share[b][0]:.3f}% with 1/k, {100 * share[b][1]:.3f}% without")
    gate.close()
