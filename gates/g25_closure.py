"""G25. Does each analysis return the answer that was put in?

Source: the closure test of data analysis (feed the analysis data made from a known truth).

Step 1, inventory (commit it as `gates/records/G25_inventory.md` before step 2): every function
in `scripts/m2` to `scripts/m7`, `src/annealing/survival.py` and `src/measures` that fits,
extrapolates, subtracts a constant, or quotes an interval, and the published number each one
feeds. It must hold at least: the stiffness from the width against ln N (M2, M5); the
infinite-size energy per strain family in 1/N (M5); the zero-temperature width W0 and its
subtraction, and the slope x exp(2 beta) of Fig. 22 (M5); `tau_int` and `blocking`; the
Kaplan-Meier curve, `quantile_time` and `wilson` (M6, M7); the holding-time and odd-time
estimates (M6); the like-for-like mismatch density ratio near a wall (M7).

Step 2, per entry: 1,000 synthetic data sets drawn from the model the analysis itself assumes,
with the truth set to the published value and the noise to the published errors (survival data:
exponential times with the published median, censored at the run length used).
- A. |mean pull| x sqrt(1000) < 3.29.
- B. The quoted interval (one sigma, or 95% where the tool quotes that) covers the truth at
  least as often as it says, one-sided binomial at p > 0.001.
- C (record only, no pass line). The same with the model broken in the way the data could be
  broken: a 1/N^2 term as large as the last point's error in the size fits; a second slow mode
  of 5% weight and ten times the time for `tau_int`; Weibull shape 0.7 and 1.5 for the survival
  tools. Report the bias in units of the quoted error. These numbers become the systematic
  errors of the thesis's validation chapter.

Choices of the runner where the text leaves one open (22 December 2026, fixed before the run):
- Inventory and the reason for every entry without a closure: gates/records/G25_inventory.md.
- Each closure draws from the model the analysis assumes. Where parts of the M5 exit test assume
  different models, each gets its own truth. Published noise: the errors in the committed logs.
- Pull of a 95% interval: distance over (half width / 1.96). Sets where the upper end is "not
  reached" have no pull and count in line B.
- The error-bar tools run on Gaussian series of M5's length; blocking is judged where it reports
  a plateau (G24 tests the tools on real chains).
- C, size fits: "as large as the last point's error" is run both ways, equal at the largest cell
  ("C-large", then huge at the smallest) and equal at the smallest cell ("C-small").
- C, survival: Weibull times with the same median (trap time: same median as the exponential).
- A failed line is repeated on 4,000 fresh sets, p > 0.01.

  python gates/g25_closure.py
"""
import contextlib
import hashlib
import io
import json
import math
import os
import sys
import tempfile
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"      # one thread per worker

import numpy as np
from scipy.signal import lfilter
from scipy.stats import binom

from common import P_LINE, P_REPEAT, RECORDS, ROOT, Gate
import scripts.m2.infinite_temperature_width as m2
import scripts.m5.addendum as m5add
import scripts.m5.analysis as m5an
import scripts.m5.exit_test as m5
import scripts.m6.exit_test as m6
from scripts.m5 import targets as T
from scripts.m5.common import BASIC
from src.annealing import survival
from src.sampler import errors

SETS = 1000
ONE_SIGMA, Z95 = 0.683, 1.959963984540054
_read = lambda p: json.loads((ROOT / p).read_text().replace("Infinity", "1e999"))  # noqa: E731
J2, J5 = _read("docs/m2/logs/infinite_temperature_width.json"), _read("docs/m5/logs/exit_test.json")
J6, J7 = _read("docs/m6/logs/results.json"), _read("docs/m7/logs/results.json")
W0 = m5add.small_w0()
P5, P6 = {r["beta"]: r for r in J5["part5"]["rows"]}, {r["beta"]: r for r in J5["part6"]["rows"]}


class Quiet(m5.Log):
    def say(self, text=""):
        pass


def one_sigma(estimate, truth, error):
    """(pull, covered) for a number quoted with one standard error."""
    return ((estimate - truth) / error if error > 0 else (0.0 if estimate == truth else math.inf),
            abs(estimate - truth) <= error)


def interval(estimate, truth, low, high):
    """The same for a 95% interval; the pull uses a quarter-width of about one sigma."""
    half = (high - low) / 2 / Z95
    return ((estimate - truth) / half if 0 < half < math.inf else None, low <= truth <= high)


# ---------------------------------------------------------------- entries: rng -> {name: (pull, covered)}
def e_m2(rng, broken):
    """main() of the M2 script on 4 synthetic chains per cell."""
    slope = 1 / (2 * math.pi * 0.740)
    cells = sorted(J2["cells"], key=lambda c: c["N"])
    base = cells[-1]["W2"] - slope * math.log(cells[-1]["N"])
    by_n = {c["N"]: c for c in cells}
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "docs/m2/logs/chains"
        folder.mkdir(parents=True)
        for c in J2["chains"]:
            n, row = c["N"], by_n[c["N"]]
            extra = size_term(broken, n, [x["N"] for x in cells], [x["W2_error"] for x in cells])
            modes = {}
            for m, v in row["K_by_mode"].items():
                old = c["modes"][m]
                rel = 2 * v["error"] / v["K"]                    # scatter of one chain
                # the power whose stiffness is 0.740 (stiffness is inverse to the power)
                power = old[1] * m2.stiffness_from_power(old[0], old[1], n, c["area"]) / 0.740
                modes[m] = [old[0], power * (1 + rel * rng.normal())]
            w = base + slope * math.log(n) + extra + 2 * row["W2_error"] * rng.normal()
            out = dict(c, W2=w, W2_first_half=w, W2_second_half=w, modes=modes)
            (folder / f"P{c['P']}_Q{c['Q']}_seed{c['seed']}_sweeps{c['sweeps']}.json").write_text(json.dumps(out))

        class NoPool:
            def __init__(self, *_): pass
            def __enter__(self): return self
            def __exit__(self, *_): pass
            def imap_unordered(self, f, todo, chunksize=1):
                assert not todo, "a chain file is missing"
                return []
        sizes = {(c["P"], c["Q"]): c["N"] for c in J2["chains"]}
        saved = m2.ROOT, m2.Pool, m2.make_approximant, sys.argv
        m2.ROOT, m2.Pool = Path(tmp), NoPool
        m2.make_approximant = lambda p, q: type("N", (), {"n_vertices": sizes[(p, q)]})
        sys.argv = ["x", "--large"]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                m2.main()
        finally:
            m2.ROOT, m2.Pool, m2.make_approximant, sys.argv = saved
        got = json.loads((Path(tmp) / "docs/m2/logs/infinite_temperature_width.json").read_text())
    k = got["K_from_slope"]
    wave = min(got["cells"][-1]["K_by_mode"].values(), key=lambda v: v["q2"])
    out = {"m2 slope": one_sigma(got["slope"], slope, got["slope_error"]),
           "m2 K": one_sigma(k, 0.740, k * got["slope_error"] / got["slope"])}
    if not broken:
        out["m2 K of one wave"] = one_sigma(wave["K"], 0.740, wave["error"])
    return out


def size_term(broken, n, cells, errs):
    """C: a / N^2 as large as the error of the largest ("C-large") or smallest cell ("C-small")."""
    if not broken:
        return 0.0
    pairs = sorted(zip(cells, errs))
    at, err = pairs[-1] if broken == "C-large" else pairs[0]
    return err * (at / n) ** 2


def fake_scan(truth_e, truth_w, rng, broken):
    scan = {}
    for beta in T.BETAS:
        cells5 = {int(n): v for n, v in P5[beta]["e_cells"].items()}
        cells = dict(cells5)
        if beta == 1.0:
            cells.update({int(n): v for n, v in J5["part4"]["e"].items()})
        fit_cells = [n for n in cells5 if n != 76]
        for n, (_, err) in cells.items():
            e = truth_e(beta, n) + size_term(broken, n, fit_cells, [cells5[k][1] for k in fit_cells]) + err * rng.normal()
            row = {"e": {"mean": e, "error": err, "trusted": True, "n_trusted": 8, "Q": 0.5}, "min_energy": 2.0,
                   "c": {"mean": P5[beta]["c"], "error": P5[beta]["c_err"]}}
            if n in BASIC:
                w = P6[beta]["W2"]
                werr = w[str(n)][1]
                extra = size_term(broken, n, [int(k) for k in w], [v[1] for v in w.values()])
                row["W2"] = {"mean": truth_w(beta, n) + extra + werr * rng.normal(), "error": werr, "trusted": True}
                row["modes"] = [{"q2": 1.0, "K": 1.0, "K_error": 0.1}]
            scan[(n, beta)] = row
    return scan


IDEAL = {int(n): v for n, v in J5["part6"]["ideal_width"].items()}


def slope_truth(beta):
    return T.FIG22[beta][0] * math.exp(-2 * beta) if beta in T.FIG22 else P6[beta]["slope"]


def e_m5_scan(rng, broken):
    """Parts 4, 5 and 6 of the M5 exit test on a synthetic scan. Two truths, because the parts
    assume different models: "strain" (e0 + k strain^2 + b/N, part 4) and "line" (e0 + b/N)."""
    m5.ideal_width = lambda tiles: IDEAL[tiles]
    log, out = Quiet(), {}
    width = lambda beta, n: IDEAL[n] + slope_truth(beta) * math.log(n / 50)  # noqa: E731
    par, strain = J5["part4"]["common"][0], {int(n): s for n, s in J5["part4"]["strain"].items()}
    strain.update({304: strain[76], 684: strain[76], 796: strain[199]})
    k = (par[0] - 0.1600) / strain[76] ** 2

    if not broken:
        m5._SCAN = fake_scan(lambda beta, n: 0.1600 + k * strain[n] ** 2 + par[2] / n, width, rng, broken)
        m5.part4(log, None)
        r = m5.RESULTS["part4"]
        out["m5 common slope"] = one_sigma(r["common"][0][2], par[2], r["common"][1][2])
        out["m5 zero strain"] = one_sigma(r["zero_strain"]["quadratic"][0], 0.1600, r["zero_strain"]["quadratic"][1])

    m5._SCAN = fake_scan(lambda beta, n: T.published_energy(beta) + P5[beta]["slope"] / n, width, rng, broken)
    m5.part4(log, None)
    out["m5 three cells"] = one_sigma(m5.RESULTS["part4"]["direct"][0], T.published_energy(1.0), m5.RESULTS["part4"]["direct"][1])
    m5.part5(log, None)
    r = m5.RESULTS["part5"]
    for row in r["rows"]:
        out[f"m5 e(inf) beta {row['beta']}"] = one_sigma(row["e_inf"], T.published_energy(row["beta"]), row["e_err"])
    exact = m5.entropy_integral({b: (T.published_energy(b), 0.0) for b in T.BETAS}, tail="fit")[0]
    out["m5 entropy"] = one_sigma(r["entropy"][0], exact, r["entropy"][1])
    m5.part6(log, None)
    for row in m5.RESULTS["part6"]["rows"]:
        out[f"m5 slope ideal beta {row['beta']}"] = one_sigma(row["slope"], slope_truth(row["beta"]), row["slope_err"])
    zero = m5.RESULTS["part6"]["rows"][0]
    k0 = 1 / (2 * math.pi * zero["slope"])
    out["m5 K at beta 0"] = one_sigma(k0, 1 / (2 * math.pi * slope_truth(0.0)), k0 * zero["slope_err"] / zero["slope"])
    return out


def e_m5_w0(rng, broken):
    out = {}
    for beta in T.FIG22:
        w = {int(n): v for n, v in P6[beta]["W2"].items()}
        cells = sorted(w)
        w0 = {n: (W0[n][0] + W0[n][1] * rng.normal(), W0[n][1]) for n in cells}
        got = {n: (W0[n][0] + slope_truth(beta) * math.log(n / 50) + size_term(broken, n, cells, [w[c][1] for c in cells])
                   + w[n][1] * rng.normal(), w[n][1]) for n in cells}
        s = m5add.slope(cells, got, w0, beta)
        truth = slope_truth(beta) * math.exp(2 * beta)
        out[f"m5 slope W0 beta {beta}"] = one_sigma(s[0], truth, s[1])
        if beta >= 2.5:
            s = m5add.slope(cells[-3:], got, w0, beta)
            out[f"m5 slope W0 three largest beta {beta}"] = one_sigma(s[0], truth, s[1])
    if broken:
        return out
    rows = {r["beta"]: r for r in J5["part3"]["rows"]}
    truth = {b: (r["e_exact"] - 2 / 29, 0.0) for b, r in rows.items()}
    drawn = {b: (r["e_exact"] - 2 / 29 + r["e_error"] * rng.normal(), r["e_error"]) for b, r in rows.items()}
    s, err, _ = m5.entropy_integral(drawn, tail="gap")
    out["m5 entropy 29"] = one_sigma(s, m5.entropy_integral(truth, tail="gap")[0], err)
    # K of the longest wave of 3,571 tiles with the zero-temperature power taken out
    # (scripts/m5/addendum.py, "vals"; K and its share from docs/m5/logs/zero_temperature.log)
    for beta, k_true, share in ((2.0, 0.218, 0.045), (3.0, 0.179, 0.24), (3.5, 0.182, 0.47)):
        _, k_raw, k_err = P6[beta]["K_modes"]["3571"][0]
        k_true *= math.exp(2 * beta)
        cold = share / (1 - share)                          # powers in units of the true thermal part
        pe = (1 + cold) * k_err / k_raw
        p = 1 + cold + pe * rng.normal()
        excess = p - cold
        out[f"m5 K thermal beta {beta}"] = one_sigma(k_true / excess, k_true, k_true / excess * pe / excess)
    inner = [(0.161, 0.0004), (0.161, 0.0006), (0.161, 0.0010)]     # scripts/m5/ring_profile.py, "bulk"
    v = [(m + e * rng.normal(), e) for m, e in inner]
    ww = [1 / e ** 2 for _, e in v]
    out["m5 inner rings"] = one_sigma(sum(a * m for a, (m, _) in zip(ww, v)) / sum(ww), 0.161, 1 / math.sqrt(sum(ww)))
    return out


def ar1(rng, n, tau, shape=()):
    """Gaussian series of unit variance with integrated time ``tau`` (in readings)."""
    phi = (2 * tau - 1) / (2 * tau + 1)
    e = rng.normal(size=(*shape, n)) * math.sqrt(1 - phi * phi)
    e[..., 0] /= math.sqrt(1 - phi * phi)
    return lfilter([1.0], [1.0, -phi], e, axis=-1)


def e_tools(rng, broken):
    """tau_int and blocking on series of M5's length (10,000 readings, 4 per slowest time)."""
    out, n = {}, 10_000
    for tau in (4.0, 20.0):
        x, truth = ar1(rng, n, tau), tau
        if broken:                                   # 5% of the variance in a mode ten times slower
            x = math.sqrt(0.95) * x + math.sqrt(0.05) * ar1(rng, n, 10 * tau)
            truth = 0.95 * tau + 0.05 * 10 * tau
        t, b = errors.tau_int(list(x)), errors.blocking(list(x))
        out[f"tau_int, tau {tau:g}"] = one_sigma(t["tau_int"], truth, t["tau_error"])
        if b["plateau"]:
            out[f"blocking, tau {tau:g}"] = one_sigma(b["mean"], 0.0, b["error"])
        if broken:
            out[f"windowed error, tau {tau:g}"] = one_sigma(t["mean"], 0.0, t["error"])
    return out


def e_point(rng, _):
    """analysis.point on eight synthetic chains: 521 tiles at beta 2."""
    n, tiles, beta, row = 10_000, 521, 2.0, P6[2.0]
    e_true, c_true = P5[2.0]["e_cells"]["521"][0], P5[2.0]["c"]
    sd = math.sqrt(c_true * tiles) / beta
    q2, area = row["K_modes"]["521"][0][0], 480.0
    p_true = 2 * area / (q2 * row["K_modes"]["521"][0][1])
    chains = []
    for _ in range(8):
        re_, im = ar1(rng, n, 7.98), ar1(rng, n, 7.98)       # |h|^2 of these has time 4
        chains.append({"E": e_true * tiles + sd * ar1(rng, n, 2.0), "W2": 0.877 + 0.02 * ar1(rng, n, 3.0),
                       "index": 2.5 + 0.01 * ar1(rng, n, 10.0), "flippable": 230 + 5 * ar1(rng, n, 1.0),
                       "power": (p_true * (re_ ** 2 + im ** 2) / 2)[:, None], "q2": np.array([q2]), "area": np.array(area),
                       "counts": np.array([1, 1, 1, 1])})
    todo = iter(chains)
    saved, m5an.run_chain = m5an.run_chain, lambda **_: next(todo)
    try:
        p = m5an.point([dict(tiles=tiles, beta=beta, every=5, samples=n, turned=k in (2, 3), hot_start=int(k >= 4)) for k in range(8)])
    finally:
        m5an.run_chain = saved
    k = p["modes"][0]
    k_true = 2 * area / (q2 * p_true)
    out = {"m5 point c": one_sigma(p["c"]["mean"], c_true, p["c"]["error"]), "m5 point K of a wave": one_sigma(k["K"], k_true, k["K_error"])}
    for name, truth in (("e", e_true), ("W2", 0.877), ("index", 2.5)):
        if p[name]["trusted"]:
            out[f"m5 point {name}"] = one_sigma(p[name]["mean"], truth, p[name]["error"])
    return out


def e_odd(rng, _):
    """M6 part 2, the set indicator: chains that jump between the two sets at a constant rate,
    and stand in neither at a reading with the measured share."""
    out = {}
    for beta, span in m6.P.ODD_RANGE.items():
        tau, _, amplitude = J6["p2"][str(beta)]["set"][:3]
        times = [int(round(span * k / m6.P.ODD_POINTS)) for k in range(m6.P.ODD_POINTS + 1)]
        stay = np.exp(-np.diff(times) / tau)
        groups_ = []
        for start in (1.0, -1.0):
            flips = rng.random((2000, len(stay))) < (1 - stay) / 2
            s = start * np.hstack([np.ones((2000, 1)), np.cumprod(np.where(flips, -1.0, 1.0), axis=1)])
            groups_.append(s * (rng.random(s.shape) < amplitude))
        a, b = groups_
        fit = m6.decay_time(times, a, b)
        jack = []                                   # the loop of scripts/m6/exit_test.py, part2
        for g in range(20):
            keep = np.arange(len(a)) % 20 != g
            f = m6.decay_time(times, a[keep], b[keep])
            if f:
                jack.append(f[0])
        err = math.sqrt((len(jack) - 1) / len(jack) * sum((x - np.mean(jack)) ** 2 for x in jack))
        out[f"m6 odd time beta {beta}"] = one_sigma(fit[0], tau, err)
    return out


def e_m6_fits(rng, broken):
    out = {}
    sizes = list(m6.SIZES)
    for name, key, col in (("sweeps", "exponent_sweeps", "mean_sweeps"), ("moves", "exponent_moves", "mean_moves")):
        z = J6["p1"][key][0]
        rows = [J6["p1"][str(n)][col] for n in sizes]
        top = rows[-1][0] / sizes[-1] ** z
        got = [top * n ** z + size_term(broken, n, sizes, [r[1] for r in rows]) + r[1] * rng.normal() for n, r in zip(sizes, rows)]
        f = m6.power_law(sizes, got, [r[1] for r in rows])
        out[f"m6 exponent of {name}"] = one_sigma(f[0], z, f[1])
    if broken:
        return out
    betas = [3.0, 3.5, 4.0]
    slope = J6["p2"]["slope"][0] if "slope" in J6["p2"] else 1.869
    rows = [J6["p2"][str(b)]["set"][:2] for b in betas]
    truth = [rows[0][0] * math.exp(slope * (b - 3.0)) for b in betas]
    got = [t + r[1] * rng.normal() for t, r in zip(truth, rows)]
    f = m6.power_law([math.exp(b) for b in betas], got, [r[1] for r in rows])
    out["m6 slope of ln(odd time)"] = one_sigma(f[0], slope, f[1])
    return out


SHAPES = {"": 1.0, "C-0.7": 0.7, "C-1.5": 1.5}


def draw_times(rng, median, count, shape):
    return median * (rng.weibull(shape, count) / math.log(2) ** (1 / shape))


def e_survival(rng, broken):
    """Times with the published median (Weibull; shape 1 is the exponential of the protocol)."""
    out, shape = {}, SHAPES[broken]
    p3 = J6["p3"]
    cases = [(f"quantile M6 {n} tiles beta {b}", p3[n][b]["median"][0], p3[n][b]["runs"], 8 * int(n), qs)
             for n, b, qs in (("76", "3.0", (0.5, 0.9)), ("521", "3.5", (0.5, 0.9)), ("3571", "4.0", (0.5, 0.9)), ("3571", "3.5", (0.5,)))]
    cases.append(("quantile M7 clean", J7["p6"]["clean"]["2"]["median"][0], J7["p6"]["clean"]["2"]["reached"][1], 8 * 1364, (0.5,)))
    # a median close to the end of the runs: half as long again as the median is the run length
    cases.append(("quantile, runs cut at 1.5 medians", 100.0, 100, 150.0, (0.5,)))
    for name, median, runs, cap, qs in cases:
        t = draw_times(rng, median, runs, shape)
        done = t <= cap
        t = np.minimum(t, cap)
        for q in qs:
            truth = median * (math.log(1 - q) / math.log(0.5)) ** (1 / shape)
            v, lo, hi = survival.quantile_time(t, done, q, resamples=1000, seed=1)
            out[f"{name}, q {q}"] = interval(v, truth, lo, hi)
    t = draw_times(rng, 100.0, 200, shape)
    done = t <= 150
    x, s = survival.kaplan_meier(np.minimum(t, 150), done)
    share = float(s[np.nonzero(x <= 100)[0][-1]])
    out["kaplan_meier at the median"] = ((share - 0.5) / math.sqrt(0.25 / 200), None)
    # scripts/m6/after_the_fact.py: exposure / events after a cut
    for tiles, beta, risk, cap, cut, tau in ((76, 4.0, 30, 608, 60, 891), (199, 4.0, 37, 1592, 150, 502), (199, 5.0, 39, 1592, 150, 4297)):
        wait = draw_times(rng, tau * math.log(2), risk, shape)
        events = int((wait <= cap - cut).sum())
        if events:
            got = float(np.minimum(wait, cap - cut).sum()) / events
            out[f"m6 trap time {tiles} tiles beta {beta}"] = one_sigma(got, tau, got / math.sqrt(events))
    return out


def e_rates(rng, _):
    out = {}
    for name, p, n in (("76 tiles beta 4", 184 / 200, 200), ("521 tiles fast cooling", 153 / 200, 200),
                       ("3,571 tiles fast cooling", 4 / 100, 100), ("199 tiles stuck", 89 / 400, 400), ("M7 damage pore_m", 0.94, 100)):
        r, lo, hi = survival.wilson(int(rng.binomial(n, p)), n)
        half = (hi - lo) / 2 / Z95
        out[f"wilson {name}"] = ((r - p) / half, lo <= p <= hi)
    m, e = survival.mean_with_error(rng.exponential(10.7, 352))
    out["run mean, healing sweeps of 76 tiles"] = one_sigma(m, 10.7, e)
    for name, mean, runs in (("199 tiles fast cooling", 0.08, 200), ("521 tiles fast cooling", 0.54, 200), ("M7 damage pin_m", 0.08, 100)):
        m, e = survival.mean_with_error(2.0 * rng.poisson(mean / 2, runs))
        out[f"run mean, mismatches left {name}"] = one_sigma(m, mean, e) if e > 0 else (None, False)
    # scripts/m7/exit_test.py, part 4, "like for like": 32 runs each
    p4 = J7["p4"]
    for layout in ("pin_m", "pore_m"):
        for beta in ("2.0", "3.0", "4.0"):
            parts, truth = [], []
            for name in (layout, "clean"):
                (w, we), _, (b, be) = p4[name][beta]["density"]
                wall = w + we * math.sqrt(32) * rng.normal(size=32)
                bulk = b + be * math.sqrt(32) * rng.normal(size=32)
                parts.append(survival.mean_with_error(wall / bulk))
                truth.append(w / b)
            (m, err), (m0, err0) = parts
            ratio = m / m0
            out[f"m7 like for like {layout} beta {beta}"] = one_sigma(ratio, truth[0] / truth[1], abs(ratio) * math.hypot(err / m, err0 / m0))
    return out


ENTRIES = {"m2": e_m2, "m5 scan": e_m5_scan, "m5 W0": e_m5_w0, "tools": e_tools, "m5 point": e_point, "odd": e_odd,
           "m6 fits": e_m6_fits, "survival": e_survival, "rates": e_rates}
BROKEN = {"m2": ("C-large", "C-small"), "m5 scan": ("C-large", "C-small"), "m5 W0": ("C-large", "C-small"),
          "m6 fits": ("C-large", "C-small"), "tools": ("C-second mode",), "survival": ("C-0.7", "C-1.5")}
NINETY_FIVE = ("quantile", "wilson")


def task(job):
    entry, broken, tag, first, count = job
    rows = []
    for k in range(first, first + count):
        seed = int.from_bytes(hashlib.sha256(f"{tag}/{entry}/{broken}/{k}".encode()).digest()[:8], "big")
        rows.append(ENTRIES[entry](np.random.default_rng(seed), broken))
    return job, rows


def gather(pool, wanted, tag, scale):
    """{(broken, name): [(pull, covered), ...]}"""
    jobs = [(e, b, tag, k, 25) for e, b in wanted for k in range(0, SETS * scale, 25)]
    heavy = ("survival", "m5 point", "odd")
    got = defaultdict(list)
    for (entry, broken, *_), rows in pool.imap_unordered(task, sorted(jobs, key=lambda j: j[0] not in heavy), chunksize=1):
        for row in rows:
            for name, value in row.items():
                got[(entry, broken, name)].append(value)
    return got


def judge(name, values):
    pulls = [p for p, _ in values if p is not None]
    known = [c for _, c in values if c is not None]
    asked = 0.95 if name.startswith(NINETY_FIVE) else ONE_SIGMA
    mean = sum(pulls) / len(pulls)
    z = mean * math.sqrt(len(pulls))
    out = {"sets": len(values), "pulls": len(pulls), "mean_pull": mean, "z": z, "pull_width": float(np.std(pulls)),
           "A": math.erfc(abs(z) / math.sqrt(2))}
    if known:
        out.update(covered=sum(known) / len(known), asked=asked, B=float(binom.cdf(sum(known), len(known), asked)))
    return out


def text(r):
    s = f"{r['sets']} sets: mean pull {r['mean_pull']:+.3f} (z {r['z']:+.2f}), pull width {r['pull_width']:.3f}"
    return s + (f"; covers {r['covered']:.3f} of {r['asked']} (p {r['B']:.3g})" if "B" in r else "")


if __name__ == "__main__":
    gate = Gate("G25", "Does each analysis return the answer that was put in?")
    with Pool(4) as pool:
        first = gather(pool, [(e, "") for e in ENTRIES], "G25", 1)
        rows = {key: judge(key[2], v) for key, v in first.items()}
        # line A's limit is |z| < 3.29, which is p > 0.001 two-sided
        redo = sorted({key[0] for key, r in rows.items() if r["A"] <= P_LINE or r.get("B", 1) <= P_LINE})
        print(f"entries repeated with four times the sets: {redo}", flush=True)
        again = {key: judge(key[2], v) for key, v in gather(pool, [(e, "") for e in redo], "G25/repeat", 4).items()} if redo else {}
        broken = {key: judge(key[2], v) for key, v in gather(pool, [(e, b) for e, bs in BROKEN.items() for b in bs], "G25C", 1).items()}
    for key, r in sorted(rows.items()):
        name = key[2]
        for line in "AB":
            if line not in r:
                continue
            ok, detail = r[line] > P_LINE, text(r)
            if not ok:
                ok = again[key][line] > P_REPEAT
                detail += f"; REPEAT {text(again[key])}"
            gate.line(f"{line} {name}", ok, detail)
            if not ok:
                gate.finding("S1", f"G25 {line} {name}: {text(again[key])} (for the gates thread to weigh)")
    print("\nC (record only): bias in units of the quoted error when the model is broken")
    for key, r in sorted(broken.items()):
        plain = rows.get((key[0], "", key[2]))
        print(f"  {key[1]:14s} {key[2]}: {r['mean_pull']:+.2f}" + (f" (unbroken {plain['mean_pull']:+.2f})" if plain else "")
              + (f"; covers {r['covered']:.3f} of {r['asked']}" if "covered" in r else ""))
    gate.close()
    rec = json.loads((RECORDS / "G25.json").read_text())
    rec["table"] = [{"entry": k[2], "first": r, "repeat": again.get(k)} for k, r in sorted(rows.items())]
    rec["broken_models"] = [{"entry": k[2], "break": k[1], **r} for k, r in sorted(broken.items())]
    (RECORDS / "G25.json").write_text(json.dumps(rec, indent=1))
