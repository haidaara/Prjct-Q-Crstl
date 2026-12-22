"""G20. Supercells with symmetric tilings: census without flips, class weights, samplers.

Fixtures (periods are integer combinations of the 11-tile cell's u = (1,0,-1,-1,1), v = (0,1,1,-1,-1)):
  s2u    periods 2u, v       22 tiles
  suv    periods u+v, u-v    22 tiles (a sublattice of index 2 that is not a product)
  s3u    periods 3u, v       33 tiles
A tiling of a supercell can be mapped onto itself by a zero-sum shift that is not a period
(the lift of an 11-tile tiling, for instance). Naming states up to zero-sum shifts (state_key),
one class then stands for fewer distinct tilings, and the chain on classes has the stationary
weight exp(-beta E) / k, k = number of zero-sum shifts (mod the periods) mapping the tiling onto
itself. Listing.probabilities does not divide by k (k = 1 on the seven Tang-Jaric cells: the
tile counts per orientation have gcd 1, project memory "periodic cells").

AMENDMENT 1 (before any run): the plan names the 2 x 2 supercell of the 11-tile cell (44 tiles),
falling back to a 22-tile cell only above 5 million states. The 44-tile flip listing passed
about 1 million states and 2.4 GB in 12 minutes without ending (container: 16 GB, shared with
the other gates), so it cannot be listed here. Used instead: the two 22-tile cells and the
33-tile cell above (each lists in under a minute), which have tilings with k = 2 and k = 3.

Lines (fixed before the run):
  C  census without flips (gates/independent/census_general.py, angle-sector backtracking, no
     core code) equals the flip listing, state for state (listing states put in the census's
     canonical form), on each fixture.
     Where they differ, the missed census states are checked with the core full_check and
     grouped into their own flip components (reported, not judged here: whether the ensemble
     should hold them is a physics question for the Fable gates thread).
  K  k per state (on the listed states): census (anchors giving the canonical image) equals a second route on the core
     state (zero-sum shifts between lowest-index vertices that map the face set onto itself).
  B  exact: the Metropolis class table (exact.metropolis_table, x = 1/3 as a Fraction) satisfies
     detailed balance and stationarity EXACTLY with weights x**E / k, on each fixture.
     Power: with weights x**E (no 1/k) the same check must FAIL on every fixture that has k > 1.
  S  samplers fast (compiled plain), fast_general, py_metropolis at beta 0, 0.5, 1, 2: samples
     spaced by max(N, 5 tau) attempts (tau from the exact class chain), 1,500 samples (Python
     400, at most 4e7 attempts per line, at least 60); pooled chi-square of the counts per
     (energy, k) group against exp(-beta E)/k; rule 4 (p > 0.001, else one repeat with fresh
     seeds and four times the data at p > 0.01). Any sampled state not in the list fails.
  P  power of S: on s2u at beta 0, the fast sampler's counts against the weights WITHOUT 1/k
     give p < 0.001 (the k = 2 classes carry 10/408 of the weight with 1/k, 20/418 without).
AMENDMENT 2 (22 December 2026, gates/protocols/stage3.md): line P uses beta 1 instead of beta 0,
     where 1,500 samples cannot see the difference. Rerun with fresh seeds ("P2").
Sources: Newman-Barkema Sec. 1.3 (test against exact enumeration); project memory
periodic-cells.md (weights exp(-beta E)/k for supercells).
"""
import math
import sys
from collections import Counter
from fractions import Fraction
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "gates"))
sys.path.insert(0, str(ROOT / "gates" / "independent"))

from common import Gate  # noqa: E402
import census_general as census  # noqa: E402
from src.lattice.approximant import approximant_faces  # noqa: E402
from src.lattice.state import TilingState  # noqa: E402
from src.lattice.checks import full_check  # noqa: E402
from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.sampler import exact, errors  # noqa: E402
from src.sampler.fast import FastSampler  # noqa: E402
from src.sampler.metropolis import MetropolisSampler  # noqa: E402

FOUR = MatchingRuleEnergy.four_level()
P_LINE, P_REPEAT = 1e-3, 1e-2
u, v = (1, 0, -1, -1, 1), (0, 1, 1, -1, -1)


def comb(a, x, b, y):
    return tuple(a * p + b * q for p, q in zip(x, y))


FIXTURES = {"s2u": (comb(2, u, 0, u), v), "suv": (comb(1, u, 1, v), comb(1, u, -1, v)),
            "s3u": (comb(3, u, 0, u), v)}
KINDS = ["fast", "fast_general", "py_metropolis"]
BETAS = [0.0, 0.5, 1.0, 2.0]


def build(name):
    U, V = FIXTURES[name]
    return TilingState(approximant_faces(U, V), periods=(U, V), index_offset=0, four_level=True)


_CACHE = {}


def fixture(name):
    """(listing, k per listing state)."""
    if name not in _CACHE:
        lst = exact.list_states(build(name), FOUR)
        ks = [k_core(lst.state(i)) for i in range(len(lst))]
        _CACHE[name] = (lst, ks)
    return _CACHE[name]


def k_core(st):
    """Second route to k, on the core state."""
    faces = set(st.faces)
    red = st._reduce
    lo = min(sum(x) for x in st.slot_vert)
    v0 = next(x for x in st.slot_vert if sum(x) == lo)
    n = 0
    for w in st.slot_vert:
        if sum(w) != lo:
            continue
        d = [a - b for a, b in zip(w, v0)]
        if {(red(tuple(a + b for a, b in zip(f[0], d))), f[1], f[2]) for f in faces} == faces:
            n += 1
    return n


def census_key(faces):
    """Listing state (core faces) in the census's canonical form."""
    fs = frozenset((census.red(b), i, j) for b, i, j in faces)
    return census.canonical(fs)


def weights(lst, ks, beta, with_k=True):
    e0 = min(lst.energies)
    w = [math.exp(-beta * (e - e0)) / (k if with_k else 1) for e, k in zip(lst.energies, ks)]
    z = math.fsum(w)
    return [x / z for x in w]


def tau_attempts(lst, ks, beta):
    import scipy.sparse as sp
    import scipy.sparse.linalg as spl
    rows = exact.metropolis_table(lst, math.exp(-beta))
    p = np.array(weights(lst, ks, beta))
    s = np.sqrt(p)
    i_, j_, v_ = [], [], []
    for i, row in enumerate(rows):
        for j, q in row.items():
            i_.append(i)
            j_.append(j)
            v_.append(s[i] * q / s[j])
    m = sp.csr_matrix((v_, (i_, j_)), shape=(len(rows), len(rows)))
    m = (m + m.T) / 2
    if len(rows) < 1000:
        w = np.linalg.eigvalsh(m.toarray())
    else:
        w = np.concatenate([spl.eigsh(m, k=3, which="LA", return_eigenvectors=False, tol=1e-10),
                            spl.eigsh(m, k=2, which="SA", return_eigenvectors=False, tol=1e-10)])
    w = sorted(abs(x) for x in w)
    lam = w[-2]
    return -1.0 / math.log(lam) if 0 < lam < 1 else 1.0


def task(args):
    name, kind, beta, seed, scale = args
    lst, ks = fixture(name)
    st = build(name)
    seed_text = "G20-" + "-".join(map(str, seed))
    if kind == "py_metropolis":
        s = MetropolisSampler(st, FOUR, beta, seed=seed_text)
    else:
        s = FastSampler(st, beta, seed=seed_text)

    def advance(n):
        if kind == "fast":
            s.run_attempts(n)
        elif kind == "fast_general":
            s.run_general(n)
        else:
            for _ in range(n):
                s.step()

    def name_now():
        return exact.state_key(s.state if kind == "py_metropolis" else s.to_state())

    tau = tau_attempts(lst, ks, beta)
    spacing = max(st.n_vertices, int(math.ceil(5 * tau)))
    samples = 1500
    if kind == "py_metropolis":
        samples = max(60, min(400, int(4e7 / spacing)))
    samples = int(samples * scale)
    advance(20 * spacing)
    counts, unknown = Counter(), 0
    for _ in range(samples):
        advance(spacing)
        i = lst.index.get(name_now())
        if i is None:
            unknown += 1
            break
        counts[(lst.energies[i], ks[i])] += 1
    out = {"unknown": unknown, "spacing": spacing, "samples": samples}
    for label, with_k in (("p", True), ("p_naive", False)):
        w = weights(lst, ks, beta, with_k)
        group = Counter()
        for e, k, x in zip(lst.energies, ks, w):
            group[(e, k)] += x
        keys = sorted(group)
        chi2, dof, p = errors.pooled_chi2([counts.get(g, 0) for g in keys], [samples * group[g] for g in keys])
        out[label] = p
        out[label + "_detail"] = f"chi2 {chi2:.1f}/{dof}"
    return out


def power_line(gate):
    power = task(("s2u", "fast", 1.0, ("s2u", "fast", 1.0, "P2"), 1))
    gate.line("P power: s2u fast beta 1 rejects weights without 1/k", power["p_naive"] < P_LINE,
              f"p without 1/k {power['p_naive']:.3g} ({power['p_naive_detail']}); with 1/k {power['p']:.3g} (amendment 2)")


if __name__ == "__main__":
    gate = Gate("G20", "Supercells with symmetric tilings: census, class weights, samplers")
    for name, (U, V) in FIXTURES.items():
        lst, ks = fixture(name)
        cen = census.run(U, V)
        listed = {}
        for i in range(len(lst)):
            key, k = census_key(lst.faces[i])
            listed[key] = (i, k)
        same = set(listed) == set(cen)
        detail = (f"{len(cen)} census states, {len(lst)} listed, {len(set(listed) ^ set(cen))} differ; "
                  f"levels {lst.levels()}")
        left = set(cen) - set(listed)
        comps = []
        while left and len(comps) < 20:       # flip components of the states the listing missed
            key0 = min(left)
            st = TilingState([tuple(f) for f in key0], periods=(U, V), index_offset=0, four_level=True)
            try:
                full_check(st)
                valid = "valid"
            except Exception as e:      # noqa: BLE001
                valid = "INVALID " + repr(e)[:80]
            other = exact.list_states(st, FOUR)
            names = {census_key(other.faces[i])[0] for i in range(len(other))}
            comps.append(f"{len(other)} states ({valid}, levels {other.levels()}, "
                         f"{len(names & set(listed))} shared with the listing)")
            left -= names
        if comps:
            detail += "; missed states form flip components: " + "; ".join(comps)
        gate.line(f"C {name}: census without flips = flip listing", same, detail)
        k_ok = set(listed) <= set(cen) and all(cen[key] == ks[i] == k for key, (i, k) in listed.items())
        gate.line(f"K {name}: k by census = k by core route", k_ok,
                  f"(energy, k) counts {dict(sorted(Counter(zip(lst.energies, ks)).items()))}")
        x = Fraction(1, 3)
        rows = exact.metropolis_table(lst, x)
        e0 = min(lst.energies)
        wk = [x ** (e - e0) / k for e, k in zip(lst.energies, ks)]
        wn = [x ** (e - e0) for e in lst.energies]
        bad_k = exact.detailed_balance_violations(rows, wk)
        stat_k = exact.stationarity_defect(rows, wk)
        bad_n = exact.detailed_balance_violations(rows, wn)
        has_k = max(ks) > 1
        gate.line(f"B {name}: exact balance with x**E/k, broken without 1/k", not bad_k and stat_k == 0
                  and (bool(bad_n) or not has_k),
                  f"violations with 1/k {len(bad_k)}, stationarity defect {stat_k}; without 1/k {len(bad_n)} pairs")
    jobs = [(f, k, b, (f, k, b), 1) for f in FIXTURES for k in KINDS for b in BETAS]
    with Pool(4) as pool:
        first = pool.map(task, jobs, chunksize=1)
        redo = [i for i, r in enumerate(first) if r["p"] <= P_LINE]
        second = pool.map(task, [jobs[i][:3] + ((jobs[i][3], "repeat"), 4) for i in redo], chunksize=1) if redo else []
    again = dict(zip(redo, second))
    for i, (job, r) in enumerate(zip(jobs, first)):
        f, k, b = job[:3]
        ok = not r["unknown"] and r["p"] > P_LINE
        detail = f"p {r['p']:.3g} ({r['p_detail']}), spacing {r['spacing']}, samples {r['samples']}; without 1/k p {r['p_naive']:.3g}"
        if i in again:
            r2 = again[i]
            ok = not r["unknown"] and not r2["unknown"] and r2["p"] > P_REPEAT
            detail += f"; repeat p {r2['p']:.3g} ({r2['p_detail']})"
        if r["unknown"]:
            detail += "; a sampled state is not in the list"
        gate.line(f"S {f} {k} beta {b}", ok, detail)
    power_line(gate)
    if any(max(fixture(f)[1]) > 1 for f in FIXTURES):
        gate.finding("S3", "Listing.probabilities / level_probabilities weigh a class exp(-beta E) without "
                     "1/k; right on the seven Tang-Jaric cells (k = 1), wrong on a supercell. No "
                     "milestone uses Listing on a supercell (M5's supercells use samplers only).")
    gate.close()
