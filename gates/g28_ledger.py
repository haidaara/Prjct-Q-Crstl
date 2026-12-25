"""G28, step 1. Ledger of the constants and formulas that come from outside the code.

Protocol: gates/protocols/g23_g28.md. Writes gates/records/G28_ledger.md and G28.json. The rows
were chosen by reading every numeric literal in the scope (lattice, matching rules, measures,
sampler, annealing, scripts/m2 to m7, kernels, lab pages); pure bookkeeping numbers (array
sizes, indices, figure layout, seeds) are left out. The line numbers are looked up at run time by
the text of the line, so a row whose line has gone is an error. A row holds an independent
expression where one exists; the gate fails if it disagrees or if a constant stands elsewhere
with another value. The physical correctness of a row is judged by the gates thread and ChatGPT.

  python gates/g28_ledger.py

Amendment, gates thread, 24 December 2026 (found by G46 part B, which ran this file on the fixed tree
and got 1 of 3): two rows had fallen behind the error tool revision of 22 December (E1 and E4). "Error
of a mean" now quotes the line with the corrected variance, sqrt(2 tau (Gamma(0) + C/n) / n); the
"plateau rule" row looks for the signature of mean_with_error up to its first default, since the
function gained the argument slow_time. No value in the code is touched; the first G46 result is kept.

Amendment, 25 December 2026: the February engine was removed from main. Two rows named its files: the
tolerance of json_io now names its own reason, and the February energy is read from the M0 record.
Amendment 2, 25 December 2026 (audit of past checks, fix 7): the tolerance row is checked by this script again
(`legacy_tolerance`): between 25 December and this amendment it only pointed to a unit test.
"""
import json
import math
import re
from fractions import Fraction

import numpy as np
from scipy.integrate import quad
from scipy.stats import norm

from common import RECORDS, ROOT, Gate
import scripts.m5.common as m5common
import scripts.m5.production as m5prod
import scripts.m6.parts as p6
import scripts.m7.parts as p7
from scripts.m5 import targets as T
from src.annealing import schedules, survival
from src.lattice import approximant, checks, state
from src.measures import clusters, perp, ribbons, stars, summary
from src.sampler import errors, fast

TJ = "Tang and Jaric 1990"
DB = "de Bruijn 1981"
NB = "Newman and Barkema"
OURS = "this project"
TAU = 2 * math.cos(math.pi / 5)                      # the golden ratio, from the angle
LEVELS = {2: 32, 4: 356, 6: 1478, 8: 3038, 10: 3706, 12: 2916, 14: 1626, 16: 618, 18: 110, 20: 8}
LEVELS11 = {2: 8, 4: 10, 6: 2}


def text_of(path):
    return (ROOT / path).read_text().splitlines()


def boltzmann(levels, beta, power=1):
    z = math.fsum(g * math.exp(-beta * e) for e, g in levels.items())
    return math.fsum(g * e ** power * math.exp(-beta * e) for e, g in levels.items()) / z


def close(a, b, digits=15):
    """Two numbers agree to about ``digits`` digits (or absolute, near zero)."""
    return abs(a - b) <= 4 * 10.0 ** -digits * max(1.0, abs(a))


def vectors(mult):
    """Unit vectors at angle -2 pi mult a / 5 by repeated multiplication of complex numbers."""
    c = (TAU - 1) / 2 if mult == 1 else -TAU / 2                       # cos 72, cos 144
    w, out = complex(c, -math.sqrt(1 - c * c)), [complex(1, 0)]
    for _ in range(4):
        out.append(out[-1] * w)
    return [(z.real, z.imag) for z in out]


def same_vectors(have, mult):
    want = vectors(mult)
    d = max(abs(a - b) for x, y in zip(have, want) for a, b in zip(x, y))
    return d < 2e-15, f"cos 72 = (tau - 1)/2, cos 144 = -tau/2 and powers: largest difference {d:.1e}"


def legacy_tolerance():
    """The row of the tolerance for the February files, checked here and not only by a unit test (asked for by the
    audit of 25 December 2026: since the old engine left main the row had no check of its own). The stored corners
    carry six decimals. Compared: every stored corner with the exact one, projected from the tile's lattice point
    without rounding. The worst distance must be below the tolerance, and above a hundredth of it, or the tolerance
    would say nothing about these files. (The unit test test_legacy_round_trip compares the stored corners with
    corners rounded again, which agree to 1e-14: that line of the test cannot see the tolerance.)"""
    from src.lattice import json_io
    from src.lattice.state import project, step
    data = json.loads((ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json").read_text(encoding="utf-8"))
    state = json_io.from_legacy(data)
    worst, decimals = 0.0, 0
    for serial, old in enumerate(data["tiles"]):
        base, i, j = state.face(serial)
        upper = step(step(base, i, 1), j, 1)
        exact = np.array([project(upper), project(step(upper, j, -1)), project(base), project(step(upper, i, -1))])
        stored = np.array(old["vertices"])
        worst = max(worst, float(np.linalg.norm(stored[:, None] - exact[None], axis=2).min(axis=1).max()))
        decimals = max(decimals, max(len(repr(float(x)).partition(".")[2]) for x in stored.ravel()))
    ok = json_io.LEGACY_TOLERANCE == 2e-6 and len(data["tiles"]) == 4406 and decimals <= 6 and 2e-8 < worst <= json_io.LEGACY_TOLERANCE
    return ok, f"4,406 tiles, corners stored with {decimals} decimals; worst stored corner {worst:.2e} from the exact one (rounding allows 7.1e-07), below 2e-6"


def check(value, want, how, digits=15):
    return close(value, want, digits), f"{how} = {want:.15g}"


def derivative(f, b, h=1e-5):
    return (f(b + h) - f(b - h)) / (2 * h)


def star_table():
    f = {name: v for name, v in checks.VERTEX_TYPES.values()}
    total = sum(f.values())
    edges = sum(k[0] * v for k, (_, v) in checks.VERTEX_TYPES.items())
    ok = close(total, 1, 14) and close(edges, 4, 14)
    return ok, f"frequencies add up to {total:.15g}; mean number of edges {edges:.15g} (4 by Euler)"


def ring_angles():
    ok = all(sum(a for a, _ in r) == 10 for r in stars.PENROSE_RINGS) and \
        {(len(r), n) for r, n in stars.PENROSE_RINGS.items()} == {(k[0], n) for k, (n, _) in checks.VERTEX_TYPES.items()}
    return ok, "every ring closes (angles add up to 10 x 36 degrees); edge counts equal those of VERTEX_TYPES"


def c_density():
    per_vertex = TAU ** -3                                             # J vertices per vertex = per tile
    area = (TAU * TAU + 1) / (TAU + 1)                                 # mean tile area over the thin tile's
    return check(clusters.IDEAL_DENSITY, per_vertex / area, "tau^-3 / ((tau^2 + 1)/(tau + 1))", 14)


def ideal_width():
    v = (2 + math.cos(2 * math.pi / 5)) / 6 * (1 + TAU ** 4) / (1 + TAU ** 2)
    ok, how = check(perp.ideal_width(), v, "(2 + cos 72)/6 (1 + tau^4)/(1 + tau^2)", 13)
    return ok and abs(v - 0.8354) < 5e-5, how


def cells():
    ok = all(approximant.expected_tile_count(*approximant.period_vectors(*pq)) == n for n, pq in m5common.CELLS.items())
    lucas = [1, 3]
    while len(lucas) < 24:
        lucas.append(lucas[-1] + lucas[-2])
    fib = {approximant.fibonacci_cell(k): lucas[2 * k] for k in range(2, 9)}      # L_(2k+1)
    ok2 = all(m5common.CELLS.get(n) == pq for pq, n in fib.items() if n in m5common.CELLS)
    return ok and ok2, "sum of |u_a v_b - u_b v_a|; the Fibonacci cells hold L_(2k+1) tiles (Lucas numbers: 11, 29, 76, ...)"


def strain_families():
    s = {n: perp.strain_norm(perp.strain_from_periods(approximant.period_vectors(*pq))) for n, pq in m5common.CELLS.items()}
    ok = all(close(s[n], s[m], 12) for n, m in m5common.STRAIN_FAMILY.items())
    return ok, "strain computed from the periods is equal inside each family"


def entropy():
    s = quad(T.eq_6_12, 0, 1)[0] + quad(T.eq_6_11, 1, 40)[0]
    return abs(s - T.ENTROPY) < T.ENTROPY_ERROR, f"integral of Eqs. 6.12 and 6.11 from 0 to infinity = {s:.4f}"


def fits_meet():
    a, b = T.eq_6_11(1.0), T.eq_6_12(1.0)
    return abs(a - b) < 5e-4 and abs(a - 0.1600) < 5e-4, f"Eq. 6.11 at beta 1 = {a:.5f}, Eq. 6.12 = {b:.5f}"


def heat():
    d = max(abs(T.published_specific_heat(b) + b * b * derivative(T.published_energy, b)) for b in (0.3, 0.7, 1.2, 2.0, 3.0))
    return d < 1e-8, f"-beta^2 de/dbeta by finite differences: largest difference {d:.0e}"


def fig19():
    d = {b: abs(v - T.published_specific_heat(b)) / e for b, (v, e) in T.FIG19.items()}
    b = max(d, key=d.get)
    return max(d.values()) < 3.5, f"against their own fit's derivative: largest distance {d[b]:.1f} bars (beta {b})"


def fig22():
    v, e = T.FIG22[0.0]
    w = 1 / (2 * math.pi * T.K_INFINITE)
    return abs(v - w) < 2 * math.hypot(e, w * T.K_INFINITE_ERROR / T.K_INFINITE), f"at beta 0 it should be 1/(2 pi K) = {w:.4f}"


def fig17():
    a = [(1 / n, T.FIG17[n]) for n in (76, 304, 684)]
    s = np.polyfit(*zip(*a), 1)[0]
    b = (T.FIG17[199] - T.FIG17[796]) / (1 / 199 - 1 / 796)
    return abs(s - T.FIG17_SLOPE) < 0.1 and abs(b - T.FIG17_SLOPE) < 0.1, f"slopes of the values read: {s:.2f} (76 family), {b:.2f} (199 family)"


def cell29():
    e, c = boltzmann(LEVELS, 1) / 29, (boltzmann(LEVELS, 1, 2) - boltzmann(LEVELS, 1) ** 2) / 29
    ok = abs(e - T.CELL29_ENERGY_BETA1) < 5e-7 and abs(c - T.CELL29_SPECIFIC_HEAT_BETA1) < 5e-6
    return ok, f"from the ten level counts: {e:.7f}, {c:.6f}"


def m4_energies():
    want = {("cell11", 0.5): 2.706330, ("cell11", 1.0): 2.303859, ("cell11", 2.0): 2.045088,
            ("cell29", 0.5): 6.561196, ("cell29", 1.0): 4.248673, ("cell29", 2.0): 2.387839}
    d = max(abs(boltzmann(LEVELS11 if n == "cell11" else LEVELS, b) - v) for (n, b), v in want.items())
    return d < 5e-7, f"from the level counts: largest difference {d:.1e}"


def w0_table():
    from scripts.m5.addendum import small_w0
    log = small_w0()
    same = all(abs(log[n][0] - p6.W0[n]) < 6e-6 for n in p6.W0)
    ratio = {n: round(p6.W0_ERROR[n] / log[n][1], 1) for n in p6.W0}
    return same, (f"widths equal to docs/m5/logs/zero_temperature.log: {same}. W0_ERROR is not M5's error but M6's allowance, set "
                  f"before production for the scatter between independent measurements (docs/m6/exit-test.md, line 409); it is "
                  f"M5's error times {ratio}. M6 line 8.1 with M5's error 0.00001: hold -0.94 (judged), cool -0.17, quench -2.51")


def grid():
    return tuple(schedules.TANG_JARIC_BETAS) == tuple(T.BETAS), "0 to 2.5 in steps of 0.25, then 3, 3.5, 4; equal to targets.BETAS"


def shifts():
    s = approximant.full_shifts()
    return sum(s) == 0 and len(set(s)) == 5, f"exact fractions, sum {sum(s)}, fifth shift {s[4]}"


def splitmix():
    want = int(Fraction(1 << 64) * (Fraction(math.isqrt(5 * 10 ** 60), 10 ** 30) - 1) / 2)
    found = {int(m, 16) for f in ("kernel.c", "kernel_open.c") for l in text_of("src/sampler/fast/" + f)
             for m in re.findall(r"0x9e37[0-9a-f]+", l)}
    return found == {want | 1}, f"2^64 / tau made odd = {want | 1:#x}; the same in both kernels"


def multipliers():
    found = [sorted({m for l in text_of("src/sampler/fast/" + f) for m in re.findall(r"0x(?:bf58|94d0)[0-9a-f]+", l)})
             for f in ("kernel.c", "kernel_open.c")]
    rng = []
    for f in ("kernel.c", "kernel_open.c"):
        body = "".join(text_of("src/sampler/fast/" + f))
        rng.append(re.findall(r"rotl\(s\[1\] \* 5, 7\) \* 9|<< 17|rotl\(s\[3\], 45\)|z >> \d\d", body))
    return found[0] == found[1] and rng[0] == rng[1], "both kernels hold the same numbers"


def dmax():
    c = [int(m) for l in text_of("src/sampler/fast/kernel_open.c") for m in re.findall(r"#define (?:NDELTA|DMAX) (\d+)", l)]
    return c == [2 * fast.MAX_DELTA + 1, fast.MAX_DELTA], "12 edges in the energy of a hexagon and its outline: |dE| <= 12; 25 = 2 x 12 + 1; Python and C agree"


def two_heats():
    """The tail constant 1.3838 of entropy_integral is the one of Eq. 6.11."""
    f = lambda b: (2 * b - 1.3838) * math.exp(-2 * b)  # noqa: E731
    v = quad(f, 4, 60)[0] / f(4)
    w = (4 + 0.5 - 1.3838 / 2) / (2 * 4 - 1.3838)
    return close(v, w, 9), f"integral of (2b - 1.3838) exp(-2b) from 4, over its value there = {v:.9f}"


def adjustable(value):
    return None, f"{value}: a choice, nothing to recompute"


def js_vectors():
    src = "".join(text_of("learning-studio/app/generation-geometry.js"))
    return "angle = 2 * Math.PI * i / 5" in src and "-Math.sin(angle)" in src, "same formula and same mirror as E_PAR"


# (file, text that finds the line, what it is, value or formula as coded, source named there, check)
ROWS = [
    ("Geometry", [
        ("src/lattice/state.py", "E_PAR = tuple", "edge vectors in the plane", "(cos 2 pi a/5, -sin 2 pi a/5)", f"{TJ} Eqs. 2.3, 2.8 (mirrored in y)", lambda: same_vectors(state.E_PAR, 1)),
        ("src/lattice/state.py", "E_PERP = tuple", "edge vectors in perpendicular space", "(cos 4 pi a/5, -sin 4 pi a/5)", f"{TJ} Eqs. 2.9, 2.10 (mirrored in y)", lambda: same_vectors(state.E_PERP, 2)),
        ("src/measures/ribbons.py", "_E = tuple", "the same edge vectors, second copy on purpose", "(cos 2 pi a/5, -sin 2 pi a/5)", f"as state.E_PAR ({TJ} Eq. 2.3)", lambda: same_vectors(ribbons._E, 1)),
        ("scripts/m4/census.py", "E_PAR = tuple", "the same edge vectors, third copy on purpose", "(cos 2 pi a/5, -sin 2 pi a/5)", f"as state.E_PAR ({TJ} Eq. 2.3)", lambda: ("cos(2 * pi * a / 5), -sin(2 * pi * a / 5)" in "".join(text_of("scripts/m4/census.py")), "same formula as state.py")),
        ("learning-studio/app/generation-geometry.js", "const angle = 2 * Math.PI", "the same edge vectors in the learning page", "[cos(2 pi i/5), -sin(2 pi i/5)]", f"as state.E_PAR ({TJ} Eq. 2.3)", js_vectors),
        ("src/lattice/state.py", "return (j - i) % 5 in (1, 4)", "thick tile: neighbouring families (72 degrees)", "(j - i) mod 5 in {1, 4}", f"{TJ} Fig. 1a; {DB} Fig. 1", lambda: (all((abs(state.E_PAR[i][0] * state.E_PAR[j][1] - state.E_PAR[i][1] * state.E_PAR[j][0]) > 0.9) == state.is_thick(i, j) for i in range(5) for j in range(i + 1, 5)), "area sin 72 = 0.951 against sin 36 = 0.588, from the vectors")),
        ("src/lattice/approximant.py", "return (p, 0, -p, -q, q)", "period vectors of the (P, Q) cell", "u = (P, 0, -P, -Q, Q), v = (0, P, Q, -Q, -P)", f"{TJ} Eq. 6.3", lambda: (None, "components add up to 0, as de Bruijn's index rule needs; tile counts below")),
        ("scripts/m5/common.py", "CELLS = {", "tile counts of the cells", "11, 29, 76, 199, 521, 1364, 3571, 9349, 304, 684, 796", f"{TJ} Fig. 17 and Eq. 6.7", cells),
        ("scripts/m5/common.py", "STRAIN_FAMILY", "cells of equal phason strain", "{76, 304, 684}, {199, 796}", f"{TJ} p. 4540, Eq. 6.6", strain_families),
        ("src/lattice/approximant.py", "DEFAULT_SHIFTS =", "grid shifts of the generator", "3/37, 7/41, -11/43, 13/47, minus their sum", f"{OURS}: any regular choice ({DB} Sec. 5)", shifts),
        ("src/lattice/checks.py", "TAU = (1", "golden ratio", "(1 + 5^0.5)/2", "definition", lambda: check(checks.TAU, TAU, "2 cos 36")),
        ("src/measures/perp.py", "TAU = (1", "golden ratio, second place", "(1 + 5^0.5)/2", "definition", lambda: check(perp.TAU, TAU, "2 cos 36")),
        ("src/measures/clusters.py", "TAU = (1", "golden ratio, third place", "(1 + 5^0.5)/2", "definition", lambda: check(clusters.TAU, TAU, "2 cos 36")),
        ("src/lattice/checks.py", "VERTEX_TYPES = {", "frequencies of the eight vertex stars", "tau^-2, tau^-3, tau^-4, tau^-5, tau^-5/sqrt 5, tau^-6, tau^-7, tau^-7/sqrt 5", f"Steurer and Deloudi Fig. 1.7; {DB} Fig. 7", star_table),
        ("src/measures/stars.py", "PENROSE_RINGS = {", "atlas of the eight stars as rings", "eight rings", f"{DB} Fig. 7; read off the reference tiling (scripts/m2/exit_test.py)", ring_angles),
        ("src/lattice/state.py", "self.index_range = (1, 4) if value", "four index levels", "1 <= index <= 4", f"{DB} Sec. 5; {TJ} Sec. III A", lambda: (all(any("target < 1 || target > 4" in l for l in text_of("src/sampler/fast/" + f)) for f in ("kernel.c", "kernel_open.c")), "both kernels refuse target < 1 or > 4")),
        ("src/lattice/json_io.py", "LEGACY_TOLERANCE", "tolerance for the February files", "2e-6", f"{OURS}: the files round corners to six decimals", legacy_tolerance),
    ]),
    ("Energy", [
        ("src/energy/matching_rules.py", "KINDS = (", "kinds of bad edges and their weights", "E = e_s n_s + e_d n_d + e_m n_m", f"{TJ} Eqs. 2.1, 2.2", lambda: (None, "the four-level model has e_s = 1 only")),
        ("src/sampler/fast/kernel.c", "return (k1 >= 3) != (k2 >= 3);", "single-arrow edge is bad when the two tiles show an acute and an obtuse corner", "corner of 3 or 4 x 36 degrees = obtuse", f"{DB}, lemma before Theorem 5.1; {TJ} Sec. III A", lambda: (any("return (k1 >= 3) != (k2 >= 3);" in l for l in text_of("src/sampler/fast/kernel_open.c")) and any("acute.append(angle < 2.5)" in l for l in text_of("src/lattice/checks.py")), "same rule in kernel_open.c and in checks.single_arrow_violations (2.5 separates 2 from 3)")),
        ("src/sampler/fast/__init__.py", "MAX_DELTA = 12", "largest energy change of a flip in the tables", "12", "edges of a hexagon: 6 outline + 6 inner (3 before, 3 after)", dmax),
        ("baseline/m0/reference_energy.py", "REFERENCE = 705.187278569786", "energy of the reference in the February engine", "705.187278569786", "M0 baseline record (docs/m0)", lambda: (any("705.18727857" in p.read_text(errors="ignore") for p in (ROOT / "docs").rglob("*.md")), "found in docs/")),
    ]),
    ("Perpendicular space, spectrum, order", [
        ("src/measures/perp.py", "return sin(2 * pi / 5) if is_thick", "tile areas", "sin 72, sin 36", "geometry, edge length 1", lambda: (close(math.sin(2 * math.pi / 5) / math.sin(math.pi / 5), TAU), "ratio = tau")),
        ("src/measures/perp.py", "= 0.8354", "width of an ideal infinite tiling", "0.8354", f"{OURS}: windows of {DB} Theorem 8.1", ideal_width),
        ("scripts/m2/infinite_temperature_width.py", "1 / (2 * pi", "stiffness from the slope of W2 against ln N", "K = 1/(2 pi slope)", f"{TJ} Eq. 2.30", lambda: (None, "same expression in scripts/m5/exit_test.py and zero_temperature.py")),
        ("src/measures/fourier.py", "return 2 * area", "stiffness from one wave", "K = 2 A/(q^2 <|h(q)|^2>)", f"{TJ} Eqs. 2.26-2.30; Jeong and Steinhardt 1993", lambda: (None, "equipartition: K q^2 <|h_j(q)|^2>/(2A) = 1/2 for each of two components")),
        ("src/measures/fourier.py", "def smoothing_factor", "smearing radius", "2", "Jeong and Steinhardt 1993 Eq. 15", lambda: adjustable("used only by scripts/m2/spectrum_methods.py")),
        ("src/measures/clusters.py", "IDEAL_DENSITY", "density of C clusters in a Penrose tiling", "1/(3 tau + 1)", "Jeong and Steinhardt 1997, their proposition", c_density),
        ("src/measures/clusters.py", "CLUSTER_TILES", "tiles of a C cluster", "13", "Jeong and Steinhardt 1997 Sec. III", lambda: (clusters.CLUSTER_TILES == len(clusters.CORE) + 2 * 3, "7 central + 2 hexagons of 3")),
        ("src/measures/summary.py", "DEFAULT_PEAKS", "four peaks that are followed", "(1,1,0,-1,0), (1,1,-1,-1,0), (2,1,-1,-2,0), (3,2,-2,-3,0)", f"{TJ} Eq. 2.16; chosen in M2 as the brightest", lambda: adjustable("a choice of M2")),
        ("src/measures/perp.py", "EPS = 1e-9", "tolerance of the window tests", "1e-9", OURS, lambda: (any("eps=1e-9" in l for l in text_of("src/annealing/runner.py")), "same in annealing/runner.py")),
        ("src/measures/perp.py", "min_cover=0.5", "share of a disc that must be covered for a local strain", "0.5", f"{OURS}: local_strain's docstring", lambda: adjustable(0.5)),
    ]),
    ("Samplers and generators", [
        ("src/sampler/metropolis.py", "return math.exp(-beta * delta)", "Metropolis acceptance", "min(1, exp(-beta dE))", f"{TJ} Eq. 6.1; {NB} Eq. 3.7", lambda: (None, "one time unit (sweep) = N attempts, N vertices (their p. 4538)")),
        ("src/sampler/fast/__init__.py", "out.append(1.0 / (1.0 + math.exp(x))", "heat-bath acceptance", "1/(1 + exp(beta dE))", f"{OURS} (M6 part 7); two-state heat bath, {NB} Sec. 4.2", lambda: (None, "obeys detailed balance: a(d)/a(-d) = exp(-beta d)")),
        ("src/sampler/rejection_free.py", "return 1 + int(math.log(u) / math.log1p(-q))", "waiting time of the rejection-free form", "1 + floor(ln u / ln(1 - q))", f"Bortz, Kalos, Lebowitz 1975 Eq. 5, App. B; {NB} Sec. 2.4", lambda: (any("wait = 1.0 + floor(log(u) / log1p(-q));" in l for l in text_of("src/sampler/fast/kernel_open.c")), "same formula in kernel_open.c")),
        ("src/sampler/variants.py", "f_old / f_new) * math.exp", "cure of the old selection rule", "min(1, F_old/F_new exp(-beta dE))", f"{NB} Eq. 2.17; Hastings 1970", lambda: (None, "")),
        ("src/sampler/fast/kernel.c", "0x9e3779b97f4a7c15", "increment of splitmix64", "0x9e3779b97f4a7c15", "Blackman and Vigna 2018 (reference code); Steele, Lea, Flood 2014", splitmix),
        ("src/sampler/fast/kernel.c", "0xbf58476d1ce4e5b9", "multipliers and shifts of splitmix64; shifts of xoshiro256** (5, 7, 9, 17, 45)", "0xbf58476d1ce4e5b9, 0x94d049bb133111eb; 30, 27, 31", "Blackman and Vigna 2018 (reference code)", multipliers),
        ("src/sampler/streams.py", "BLOCK = 2048", "numbers drawn in advance", "2048", OURS, lambda: adjustable("no effect on the stream (G26)")),
    ]),
    ("Error bars and tests", [
        ("src/sampler/errors.py", "def tau_int(series, s=1.5", "Wolff's window parameter", "S = 1.5", "Wolff 2004 Sec. 3.3 (his default)", lambda: adjustable(1.5)),
        ("src/sampler/errors.py", "math.exp(-w / tau_w) - tau_w / math.sqrt(w * n) < 0", "automatic window", "exp(-W/tau) - tau/sqrt(W n) < 0", "Wolff 2004 Eqs. 51, 52", lambda: (None, "")),
        ("src/sampler/errors.py", "tau_error = math.sqrt", "error of tau_int", "sqrt(4/n (W + 1/2 - tau)) tau", "Wolff 2004 Eq. 42", lambda: (None, "")),
        ("src/sampler/errors.py", "tau = (c + (2 * window + 1) * c / n)", "bias correction of the subtracted mean", "C (1 + (2W + 1)/n)", "Wolff 2004 Eq. 49 (docstring: to be confirmed on the page)", lambda: (None, "")),
        ("src/sampler/errors.py", "if s2 <= 2.0 * math.sqrt", "tail step: a tail counts above two noise widths", "2 sqrt(2 tau h/n), windows in thirds, six rounds, factor 10", f"{OURS}: scripts/m5/error_tools.py", lambda: adjustable("calibrated in M5")),
        ("src/sampler/errors.py", "math.sqrt(2 * tau * (g0 + c / n) / n)", "error of a mean", "sqrt(2 tau_int Gamma(0)/n), Gamma(0) = variance + C/n (corrected for the subtracted mean)", f"Wolff Eq. 23, bias of Gamma Eq. 49; {NB} Eq. 3.40; Landau and Binder Eq. 4.48; {OURS}: gates/protocols/error-tool-revision.md, E1", lambda: (None, "")),
        ("src/sampler/errors.py", "est / math.sqrt(2 * (n - 1))", "relative error of a blocking estimate", "1/sqrt(2(n' - 1))", "Flyvbjerg and Petersen 1989 Eq. 28", lambda: (None, "")),
        ("src/sampler/errors.py", "def blocking(series, min_blocks=32", "plateau rule", "at least 32 blocks, three equal levels", f"{OURS}: scripts/m4/plateau_calibration.py", lambda: (any("def mean_with_error(series, min_blocks=32," in l for l in text_of("src/sampler/errors.py")), "same default in mean_with_error")),
        ("src/sampler/errors.py", "math.sqrt((g - 1) / g *", "jackknife error", "sqrt((g - 1)/g sum (p - mean)^2)", "Landau and Binder Eqs. 5.78, 5.79; Flyvbjerg and Petersen Sec. IX", lambda: (None, "")),
        ("src/sampler/errors.py", "return beta * beta * (m2 - m1 * m1) / n_tiles", "specific heat per tile", "beta^2 (<E^2> - <E>^2)/N", f"{NB} Eq. 1.37; {TJ} Eq. 6.13", lambda: (None, "against the exact tables: G18, G27")),
        ("src/sampler/errors.py", "def specific_heat(energies, beta, n_tiles, n_blocks=32", "number of jackknife blocks", "32", f"{OURS}: specific_heat's docstring (error uncertain by 13%)", lambda: (any("def weighted_mean(values, weights, n_blocks=32)" in l for l in text_of("src/sampler/errors.py")), "same default in weighted_mean; M4 part 6 calls it with 40")),
        ("src/sampler/errors.py", "def pooled_chi2(observed, expected, min_expected=5.0)", "smallest expectation of a chi-square cell", "5", "Cochran 1954; Numerical Recipes Sec. 14.3", lambda: (any("def grouped_chi2(groups, min_expected=5.0)" in l for l in text_of("src/sampler/errors.py")), "same in grouped_chi2")),
        ("src/annealing/survival.py", "Z95 =", "95% point of the normal law", "1.959963984540054", "definition", lambda: check(survival.Z95, float(norm.ppf(0.975)), "inverse of the normal law at 0.975")),
        ("src/annealing/survival.py", "centre = (p + z * z / (2 * n)) / denom", "Wilson interval", "(p + z^2/2n +- z sqrt(p(1-p)/n + z^2/4n^2))/(1 + z^2/n)", "Wilson 1927 (docstring: Wilson's score interval)", lambda: (all(any("1.959963984540054" in l for l in text_of(f)) for f in ("scripts/m6/figures.py", "scripts/m7/figures.py")), "two more copies, scripts/m6/figures.py and scripts/m7/figures.py, same z")),
        ("src/annealing/survival.py", "s *= 1.0 - events / (n - i)", "survival curve", "product of (1 - d/n at risk)", "Kaplan and Meier 1958", lambda: (None, "")),
        ("src/annealing/survival.py", "resamples=2000", "resamplings of the bootstrap", "2000; M6 and M7 call it with 1000", f"{OURS}", lambda: (all(any("resamples=1000" in l for l in text_of(f)) for f in ("scripts/m6/exit_test.py", "scripts/m7/exit_test.py")), "1000 in both exit tests")),
    ]),
    ("Published targets", [
        ("scripts/m5/targets.py", "BETAS = (0.0", "temperatures of their runs", "14 values, 0 to 4", f"{TJ} Sec. VI D, p. 4539", grid),
        ("scripts/m5/targets.py", "FIG17 = {", "energy per tile at beta 1", "eight cells", f"{TJ} Fig. 17", fig17),
        ("scripts/m5/targets.py", "return (2 * beta - 1.3838)", "energy per tile, 1 < beta < 4", "(2b - 1.3838) e^-2b + (2b + 2.1820) e^-4b", f"{TJ} Eq. 6.11", fits_meet),
        ("scripts/m5/targets.py", "return 0.3841", "energy per tile, beta < 1", "0.3841 - 0.279b + 0.0436b^2 + 0.0164b^3 - 0.0051b^4", f"{TJ} Eq. 6.12", fits_meet),
        ("scripts/m5/targets.py", "d = -0.279 + 2 * 0.0436", "specific heat from the fits", "-b^2 de/db", f"{TJ} Eq. 6.13, Fig. 19", heat),
        ("scripts/m5/targets.py", "FIG19 = {", "specific heat read off the figure", "13 points", f"{TJ} Fig. 19", fig19),
        ("scripts/m5/targets.py", "FIG22 = {", "slope of the width times exp(2 beta)", "13 points", f"{TJ} Fig. 22", fig22),
        ("scripts/m5/targets.py", "K_INFINITE, K_INFINITE_ERROR", "stiffness at infinite temperature", "0.740(32)", f"{TJ} Table I", lambda: (all("0.740" in "".join(text_of(f)) for f in ("scripts/m2/infinite_temperature_width.py", "src/measures/fourier.py")), "same number quoted in scripts/m2 and fourier.py")),
        ("scripts/m5/targets.py", "ENTROPY, ENTROPY_ERROR", "entropy per tile", "0.393(2)", f"{TJ} Eq. 6.14", entropy),
        ("scripts/m5/exit_test.py", "weights[last] +=", "tail of the entropy integral", "1.3838 of Eq. 6.11", f"{TJ} Eq. 6.11", two_heats),
        ("scripts/m4/exit_test.py", "published = {", "energies of 76 and 199 tiles at beta 1 (figure; pilot)", "0.1462, 0.1542; 0.14645(13), 0.15361(10)", f"{TJ} Fig. 17; docs of the pilot", lambda: (T.FIG17[76] == 0.1462 and T.FIG17[199] == 0.1542, "equal to targets.FIG17")),
    ]),
    ("Our own exact and measured fixtures", [
        ("scripts/m4/exit_test.py", '"cell29": (13888', "level counts of the 11- and 29-tile cells", "20 and 13,888 states", "listing of 10 December; census without flips (scripts/m4/census.py)", lambda: (sum(LEVELS.values()) == 13888 and sum(LEVELS11.values()) == 20 and all(str(LEVELS)[1:40] in "".join(text_of(f)) for f in ("scripts/m4/exit_test.py", "scripts/m3/exit_test.py")), "counts add up; same table in scripts/m3/exit_test.py; ChatGPT and G18 count them again")),
        ("scripts/m4/exit_test.py", "exact_e = {", "mean energies of the two cells", "2.706330 ... 2.387839", "exact listing", m4_energies),
        ("scripts/m5/targets.py", "CELL29_ENERGY_BETA1", "29 tiles at beta 1", "0.146506, 0.11989", "exact listing", cell29),
        ("scripts/m5/exit_test.py", "RELAXATION = {", "slowest relaxation times", "2.18 ... 202.05 sweeps", "M4 exit test, part 4 (exact table)", lambda: (None, "recomputed by G19 and by gates/stage3_chains.py: 124.6 at beta 3 on 29 tiles")),
        ("scripts/m6/parts.py", "W0 = {", "width at zero temperature", "0.83088 ... 0.83538", "docs/m5/logs/zero_temperature.log", w0_table),
        ("scripts/m6/exit_test.py", "REFERENCES_ODD", "odd-mode times of the References thread", "95, 241, 744 sweeps", "brain-map note 19", lambda: adjustable("a measured comparison value")),
        ("scripts/m6/exit_test.py", "M5_STUCK", "stuck quenches of M5", "3 of 20", "docs/m5 exit test part 2", lambda: adjustable("a count")),
        ("scripts/m5/ring_profile.py", "pilot's 0.1469(4)", "energy per tile of the patch", "0.1469(4)", "model-choice pilot", lambda: adjustable("a measured value")),
        ("scripts/m5/production.py", "GUESS = {", "first guess of correlation times", "0.035 to 0.95 sweeps per tile", "docs/m5/research-note.md Sec. 4", lambda: adjustable("used for the pilot chains only")),
    ]),
    ("Thresholds and lengths of the exit tests", [
        ("scripts/m4/exit_test.py", "P_MIN, Z_MAX", "pass limits of M4", "p > 0.001, |z| < 3.5", "docstring of the exit test, fixed before the run", lambda: check(0.001, 2 * norm.sf(3.2905267314919255), "two-sided 3.29 sigma; |z| < 3.5 is p > 0.00047", 9)),
        ("scripts/m7/exit_test.py", "LIMIT = 3.0", "pass limits of M7", "|z| < 3; p > 0.0027", "docstring of the exit test, fixed before the run", lambda: (abs(2 * norm.sf(3.0) - 0.0027) < 1e-5, f"two-sided 3 sigma = {2 * norm.sf(3.0):.7f}")),
        ("scripts/m5/analysis.py", "MIN_TRUSTED", "chains that must have a plateau", "6 of 8", "docs/m5 design, fixed before production", lambda: adjustable("a choice")),
        ("scripts/m5/production.py", "SAMPLES, SAMPLES_REDUCED", "readings per chain", "10,000 (4,000), four per slowest time, 8 chains", "docs/m5 design, fixed before production", lambda: adjustable("a choice")),
        ("scripts/m5/addendum.py", "SYSTEMATIC = 0.03", "systematic allowance of the 9,349-tile addendum", "0.03", "addendum protocol", lambda: adjustable("a choice")),
        ("scripts/m6/parts.py", "HEAL_BETA = {", "holding temperatures", "2.5 to 4", "M6 pilot (docs/m6/exit-test.md Sec. 1)", lambda: (p7.HOLD_BETA == p6.HEAL_BETA[521] == p6.HEAL_BETA[1364], "M7's HOLD_BETA = 3.5 is the same")),
        ("scripts/m6/parts.py", "CAP = 8", "lengths in units of N sweeps", "quench 8, settle 2, cap 8", "M6 pilot", lambda: ((p6.CAP, p6.QUENCH, p6.SETTLE) == (p7.CAP, p7.QUENCH, p7.SETTLE), "same three numbers in scripts/m7/parts.py")),
        ("scripts/m6/parts.py", "ODD_RANGE = {", "range of the odd-mode readings", "300, 750, 2400 sweeps", "M6 pilot, about three decay times", lambda: adjustable("ratio to the measured times 102, 254, 663: 2.9, 3.0, 3.6")),
        ("src/annealing/schedules.py", "def tang_jaric_cooling(sweeps_per_step=2000)", "their waiting time", "2,000 sweeps", f"{TJ} p. 4539", lambda: adjustable("quoted")),
        ("scripts/m7/parts.py", "EQ_BETAS", "temperatures of the equilibrium runs", "2, 3, 4", "M7 design", lambda: (any("BETAS = (2.0, 3.0, 4.0)" in l for l in text_of("scripts/m7/exact_small.py")), "same in scripts/m7/exact_small.py")),
    ]),
]


def locate(path, needle):
    hits = [k for k, l in enumerate(text_of(path), 1) if needle in l]
    return hits


if __name__ == "__main__":
    gate = Gate("G28", "Ledger of constants, step 1: extraction")
    out = ["# G28 ledger of constants and formulas (step 1, extraction)", "",
           "Made by `gates/g28_ledger.py`; do not edit by hand. \"Agrees\" is the result of the independent",
           "expression or of the comparison with the other places named; \"-\" means that there is nothing to",
           "recompute (a choice, a measured value or a formula to be read against its source). Whether a row",
           "is right is judged in step 2 by the gates thread and by ChatGPT.", ""]
    lost, wrong, sourceless, count = [], [], [], 0
    for title, rows in ROWS:
        out += [f"## {title}", "", "| Line | What | As coded | Source named | Independent value, other places | Agrees |", "| --- | --- | --- | --- | --- | --- |"]
        for path, needle, what, value, source, test in rows:
            count += 1
            hits = locate(path, needle)
            if not hits:
                lost.append(f"{path}: {needle}")
            ok, how = test()
            if ok is not None and not ok:
                wrong.append(f"{what}: {how}")
            if not source:
                sourceless.append(f"{path}:{hits[0] if hits else '?'} {what} ({value})")
            mark = "-" if ok is None or not how else "yes" if ok else "**NO**"
            out.append(f"| `{path}:{hits[0] if hits else '?'}` | {what} | {value} | {source or '**none**'} | {how} | {mark} |".replace("|dE|", "abs(dE)").replace("|z|", "abs(z)").replace("<|h(q)|^2>", "<abs(h(q))^2>").replace("<|h_j(q)|^2>", "<abs(h_j(q))^2>").replace("|u_a v_b - u_b v_a|", "abs(u_a v_b - u_b v_a)"))
        out.append("")
    (RECORDS / "G28_ledger.md").write_text("\n".join(out))
    gate.line("every row stands in the code where the ledger says", not lost, f"{count} rows; lost: {lost}")
    gate.line("no constant appears with two different values, and every independent value agrees", not wrong, f"wrong: {wrong}")
    gate.line("no row without a source", not sourceless, f"{len(sourceless)}: {sourceless}")
    for s in sourceless:
        gate.finding("S3", "constant without a named source: " + s)
    gate.close()
