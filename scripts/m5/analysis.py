"""M5 analysis: from the stored chains of one point to numbers with error bars.

Rules (docs/m5/exit-test.md, Sec. 2):
* one point = one cell at one temperature = eight independent chains;
* the value is the mean of the eight chain means; its error is the larger of (a) the scatter
  of the chain means / sqrt(8) and (b) the error from the chains' own blocking errors;
* a chain's own error comes from ``mean_with_error`` (blocking with plateau, windowed sum);
  the point is "trusted" only if at least six of its eight series have a plateau and a closed
  window; a point that is not trusted is listed and not quoted;
* Q is the chi-square probability that the eight chains agree within their own errors.
"""
import math

import numpy as np

from scripts.m5.common import run_chain
from src.measures.perp import strain_from_periods, strain_norm
from src.lattice.approximant import period_vectors
from scripts.m5.common import CELLS
from src.sampler.errors import chi2_probability, combine_runs, mean_with_error, specific_heat

MIN_TRUSTED = 6


def combine(series_list):
    """Combine the same quantity from several chains. Returns a dict (see module text)."""
    parts = [mean_with_error(x) for x in series_list]
    means = [p["mean"] for p in parts]
    errors = [p["error"] for p in parts]
    if min(errors) <= 0:                     # a quantity that never changed (frozen run)
        spread = max(means) - min(means)
        return {"mean": float(np.mean(means)), "error": spread, "Q": 1.0 if spread == 0 else 0.0,
                "trusted": False, "n_trusted": sum(p["trusted"] for p in parts), "tau": 0.5, "n_eff": 0.0,
                "chain_means": means, "chain_errors": errors, "scatter_error": spread, "internal_error": 0.0}
    c = combine_runs(means, errors)
    trusted = sum(p["trusted"] for p in parts)
    return {"mean": c["mean"], "error": max(c["error"], c["error_internal"] * 1.0),
            "scatter_error": c["error"], "internal_error": c["error_internal"], "Q": c["Q"],
            "trusted": trusted >= min(MIN_TRUSTED, len(parts)), "n_trusted": trusted,
            "tau": float(np.mean([p["tau_int"] for p in parts])),
            "n_eff": float(sum(p["n_eff"] for p in parts)),
            "chain_means": means, "chain_errors": errors}


def point(settings_list):
    """All quantities of one point from its chain settings (the chains must be in the store
    or are run now)."""
    chains = [run_chain(**s) for s in settings_list]
    tiles, beta = settings_list[0]["tiles"], settings_list[0]["beta"]
    every = settings_list[0]["every"]
    out = {"tiles": tiles, "beta": beta, "every": every, "chains": len(chains),
           "samples": settings_list[0]["samples"],
           "min_energy": float(min(c["E"].min() for c in chains)),
           "accept": float(np.mean([c["counts"][0] / c["counts"].sum() for c in chains]))}
    out["e"] = scaled(combine([c["E"] for c in chains]), 1.0 / tiles)
    cs = [specific_heat(list(c["E"]), beta, tiles) for c in chains]
    cc = combine_runs([v for v, _ in cs], [max(e or 0.0, 1e-12) for _, e in cs])    # exact zeros at beta 0; None: frozen
    out["c"] = {"mean": cc["mean"], "error": max(cc["error"], cc["error_internal"]), "Q": cc["Q"],
                "scatter_error": cc["error"], "internal_error": cc["error_internal"],
                "trusted": all(e is not None for _, e in cs)}
    if settings_list[0].get("phason", True):
        out["W2"] = combine([c["W2"] for c in chains])
        out["index"] = combine([c["index"] for c in chains])
        out["flippable"] = scaled(combine([c["flippable"] for c in chains]), 1.0 / tiles)
        q2, area = chains[0]["q2"], float(chains[0]["area"])
        out["modes"] = []
        for k in range(len(q2)):
            p = combine([c["power"][:, k] for c in chains])
            stiffness = 2 * area / (q2[k] * p["mean"])
            out["modes"].append({"q2": float(q2[k]), "power": p, "K": stiffness,
                                 "K_error": stiffness * p["error"] / p["mean"]})
    for key in ("e", "W2", "index"):
        if key in out:
            out[key]["groups"] = groups(out[key], settings_list)
    return out


def scaled(result, factor):
    out = dict(result)
    for key in ("mean", "error", "scatter_error", "internal_error"):
        out[key] = result[key] * factor
    out["chain_means"] = [m * factor for m in result["chain_means"]]
    out["chain_errors"] = [e * factor for e in result["chain_errors"]]
    return out


def groups(result, settings_list):
    """Weighted means of the chains by kind of start: ideal, half-turn image (both from the
    lowest energy: "heating"), random ("cooling")."""
    out = {}
    kinds = ["turned" if s["turned"] else ("random" if s["hot_start"] else "ideal") for s in settings_list]
    for name, members in (("ideal", ("ideal",)), ("turned", ("turned",)), ("cold", ("ideal", "turned")),
                          ("random", ("random",))):
        pairs = [(m, e) for m, e, k in zip(result["chain_means"], result["chain_errors"], kinds) if k in members]
        if not pairs or min(e for _, e in pairs) <= 0:
            continue
        w = [1 / (e * e) for _, e in pairs]
        out[name] = (sum(a * m for a, (m, _) in zip(w, pairs)) / sum(w), 1 / math.sqrt(sum(w)))
    return out


def wls(x, y, sigma, powers=(0, 1)):
    """Weighted least squares of y on the given powers of x. Returns (parameters, their
    errors, chi2, degrees of freedom, chi-square probability)."""
    x, y, sigma = np.asarray(x, float), np.asarray(y, float), np.asarray(sigma, float)
    a = np.stack([x ** p for p in powers], axis=1) / sigma[:, None]
    b = y / sigma
    cov = np.linalg.inv(a.T @ a)
    params = cov @ a.T @ b
    chi2 = float(((a @ params - b) ** 2).sum())
    dof = len(x) - len(powers)
    return params, np.sqrt(np.diag(cov)), chi2, dof, (chi2_probability(chi2, dof) if dof > 0 else float("nan"))


def stiffness_and_slope(value):
    """Stiffness K from the slope of the width against ln N, or that slope from K: the width of a rough
    tiling grows as ln N / (2 pi K), so each is 1 / (2 pi times the other)."""
    return 1 / (2 * math.pi * value)


def zero_width(cold):
    """(W0, its error) from the ``point`` of cold chains that wander over all lowest states: the average
    of the width over that set, not the width of the ideal tiling."""
    return cold["W2"]["mean"], cold["W2"]["error"]


def thermal_width(width, zero):
    """(W2 - W0, its error) from two (value, error) pairs that are independent of each other."""
    return width[0] - zero[0], math.hypot(width[1], zero[1])


def cell_strain(tiles):
    """Frobenius norm of the exact phason strain of the cell."""
    return strain_norm(strain_from_periods(period_vectors(*CELLS[tiles])))


def simpson(y, h):
    """Composite Simpson rule on an even number of equal intervals; 3/8 rule on three."""
    n = len(y) - 1
    if n == 3:
        return 3 * h / 8 * (y[0] + 3 * y[1] + 3 * y[2] + y[3])
    if n % 2:
        raise ValueError("Simpson's rule needs an even number of intervals.")
    return h / 3 * (y[0] + y[-1] + 4 * sum(y[1:-1:2]) + 2 * sum(y[2:-1:2]))


def simpson_weights(n, h):
    """Weights w with integral = sum w_k y_k, for the propagation of errors."""
    w = np.zeros(n + 1)
    for k in range(n + 1):
        unit = [0.0] * (n + 1)
        unit[k] = 1.0
        w[k] = simpson(unit, h)
    return w
