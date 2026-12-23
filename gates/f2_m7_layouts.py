"""F2, production on the M7 layouts: does the tiling's position relative to an obstacle spoil M7's
equilibrium numbers? (gates/protocols/stage4.md, F2; follow-up of G21, finding 2)

x = the mean perpendicular coordinate of the vertices (`perp_width(state)["mean"]`, no reduction by
shifts: the obstacle fixes the frame). M7 read its equilibrium numbers after 2,000 sweeps, over
4,000 sweeps, without watching x.

Layouts of M7 part 3 (`EQ_LAYOUTS`); beta 2, 3, 4; 16 chains from the hot start and 16 from the
ideal start as M7 made them, each 120,000 sweeps, a reading every 20 sweeps: E, the mismatch
density in M7's wall zone, x1, x2.
- A. tau_int of x1, x2 and x1 x2 in sweeps, per layout and beta, with the trusted flag; the mean
  of x per start. Record only.
- B. For each layout and beta: the long-run mean of the energy and of the wall density (32 chains,
  first 20% dropped) against M7's recorded value (docs/m7/logs/results.json), z line.
- C. Windows of 4,000 sweeps: regress the window means of the wall density and of E on the window
  means of x1, x2 and x1 x2 (errors by the scatter over chains): the slopes are zero, z lines.
- D. Hot and ideal starts give the same distribution of x in the last half of the runs (two-sample
  test on chain means, p > 0.001). If not, x has not settled there and B is not judged.
- E (record). Hot minus ideal start, last half of the runs: z of the energy and of the wall density.
Amendment 1 (gates thread, 22 December, after reading this script and before production): C is judged
at every beta, also where D fails. Where x has not settled the chains differ most in x, so the
regression is strongest there; C asks whether the numbers depend on x, not whether x is in
equilibrium. Where D fails: C passes and E is within 3.29: M7's numbers stand (S3); C fails: they are
averages over starts, not equilibrium values (S1).
A failed B or C makes M7's number at that beta class S1; the gates thread decides.

Choices of the runner where the text leaves one open (22 December 2026, fixed before the run):
- Hot start: M7's hot sweeps at beta 0, then its 100 sweeps at every step of 0.25 in beta. The
  120,000 sweeps begin when the final beta is set. Fresh seeds ("f2/...").
- |z| < 3.29 for every line of B and C. The error of a long-run mean is the scatter of the 32
  chain means; M7's value is the mean of its 16 hot and 16 ideal runs with their recorded errors.
- C: windows after the first 20%; one linear regression with a constant on all chains; x1 x2 is the
  product of the deviations from the grand mean of x, taken at every reading and then averaged.
  Error of a slope: jackknife over the 32 chains.
- D: exact two-sample Kolmogorov-Smirnov test, 16 against 16 chain means, for x1 and for x2.
- A: `errors.mean_with_error` on each chain after the first 20%; the median tau, the largest tau and
  the number of trusted chains are printed.
- "clean" and "patch" have no obstacle. There M7's wall zone is the ring round the place where an
  obstacle would stand. In "clean" nothing holds x: D, and C on x there, are record only.
- A failed line is not repeated by itself. `repeat LAYOUT BETA` runs 128 fresh chains for one
  condition (limit p > 0.01, |z| < 2.58), if the gates thread asks for it.

  python gates/f2_m7_layouts.py [smoke | repeat LAYOUT BETA]
"""
import json
import math
import os
import sys
from multiprocessing import Pool
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"      # one thread per worker

import numpy as np
from scipy.stats import ks_2samp

from common import P_LINE, P_REPEAT, RECORDS, ROOT, Gate
from scripts.m7 import common as C
from scripts.m7 import parts as P
from src.measures.perp import perp_map, resolve_strain
from src.sampler import errors
from src.sampler.fast.open import OpenSampler

SWEEPS, EVERY, WINDOW, DROP = 120_000, 20, 4_000, 0.2
STORE = ROOT / "data" / "gates" / "f2"


def chain(job):
    layout, beta, start, k, sweeps, tag = job
    path = STORE / f"{tag}_{layout}_{beta}_{start}_{k}_{sweeps}.npz"
    if path.exists():
        with np.load(path) as data:
            return job, data["rows"]
    lay = C.layout(layout)
    s = OpenSampler(lay.state, 0.0, seed=f"{tag}/{layout}/{beta}/{start}/{k}")
    if start == "hot":
        s.advance(C.hot_sweeps(lay) * s.n)
        for step in range(int(round(beta / 0.25))):
            s.set_beta(0.25 * step)
            s.advance(100 * s.n)
    s.set_beta(beta)
    columns = np.array(perp_map(resolve_strain(lay.state)))
    rows = np.empty((sweeps // EVERY, 4))
    for i in range(len(rows)):
        s.advance(EVERY * s.n)
        dw, _ = lay.distances(s.bad_edge_points())
        rows[i] = (s.energy, (dw < C.NEAR).sum() / lay.edges_by_zone[0], *(s.coord.mean(axis=0) @ columns))
    if s.verify() != s.energy:
        raise AssertionError("energy recount failed")
    STORE.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp.npz")
    np.savez(temp, rows=rows)
    temp.replace(path)
    return job, rows


def slopes(y, terms):
    """Slopes of y (chains x windows) on the terms, with jackknife errors over the chains."""
    def fit(keep):
        a = np.column_stack([np.ones(y[keep].size)] + [t[keep].ravel() for t in terms])
        return np.linalg.lstsq(a, y[keep].ravel(), rcond=None)[0][1:]
    n = len(y)
    full = fit(np.arange(n))
    out = np.array([fit(np.delete(np.arange(n), k)) for k in range(n)])
    return full, np.sqrt((n - 1) / n * ((out - out.mean(axis=0)) ** 2).sum(axis=0))


def study(gate, layout, beta, data, limit, recorded):
    """All lines of one condition. ``data`` maps (start, k) to the readings of a chain."""
    z_max = 3.29 if limit == P_LINE else 2.58
    name = f"{layout} beta {beta}"
    keys = sorted(data)
    x = np.array([data[k] for k in keys])                       # chains x readings x 4
    hot = np.array([k[0] == "hot" for k in keys])
    cut = int(DROP * x.shape[1])
    late, half = x[:, cut:], x[:, x.shape[1] // 2:]
    centre = late[..., 2:].mean(axis=(0, 1))
    product = (late[..., 2] - centre[0]) * (late[..., 3] - centre[1])
    rec = {"layout": layout, "beta": beta, "chains": len(keys)}

    # A
    for label, series in (("x1", late[..., 2]), ("x2", late[..., 3]), ("x1x2", product), ("E", late[..., 0]), ("wall", late[..., 1])):
        r = [errors.mean_with_error(list(c)) for c in series]
        tau = [EVERY * v["tau_int"] for v in r]
        rec["tau_" + label] = {"median": float(np.median(tau)), "largest": max(tau), "trusted": sum(v["trusted"] for v in r)}
    for start, pick in (("hot", hot), ("ideal", ~hot)):
        m = late[pick][..., 2:].mean(axis=1)
        rec["x_" + start] = [m.mean(axis=0).tolist(), (m.std(axis=0, ddof=1) / math.sqrt(len(m))).tolist()]
    print(f"\n{name}: tau in sweeps (median, largest, trusted chains): " + "; ".join(
        f"{k} {rec['tau_' + k]['median']:.0f}, {rec['tau_' + k]['largest']:.0f}, {rec['tau_' + k]['trusted']}/{len(keys)}"
        for k in ("x1", "x2", "x1x2", "E", "wall")))
    print("    mean x: " + "; ".join(f"{s} ({v[0][0]:+.4f} +- {v[1][0]:.4f}, {v[0][1]:+.4f} +- {v[1][1]:.4f})"
                                     for s, v in (("hot", rec["x_hot"]), ("ideal", rec["x_ideal"]))))

    # D first: it decides whether B and C are judged
    p = [float(ks_2samp(half[hot][..., 2 + a].mean(axis=1), half[~hot][..., 2 + a].mean(axis=1), method="exact").pvalue) for a in (0, 1)]
    rec["p_D"] = p
    settled = min(p) > limit
    text = f"p {p[0]:.3g} (x1), {p[1]:.3g} (x2)"
    if layout == "clean":
        print(f"[ -- ] D {name} (record only, nothing holds x): {text}")
    else:
        gate.line(f"D {name}: hot and ideal starts give the same x", settled, text)

    # E
    rec["E"] = {}
    for q, col in (("energy", 0), ("wall density", 1)):
        a, b = half[hot][..., col].mean(axis=1), half[~hot][..., col].mean(axis=1)
        rec["E"][q] = float((a.mean() - b.mean()) / math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))
    print(f"        E {name}: hot minus ideal start, last half: z {rec['E']['energy']:+.2f} (energy), {rec['E']['wall density']:+.2f} (wall density)")

    def line(text, z, detail):
        ok = abs(z) < z_max
        judged = settled if text[0] == "B" else layout != "clean"
        if judged or layout == "clean" and text[0] == "B":
            gate.line(text, ok, detail)
            if not ok:
                gate.finding("S1", f"F2 {text}: {detail} (for the gates thread to weigh)")
        else:
            print(f"[ -- ] {text} (not judged): {detail}")

    # B
    rec["B"], rec["C"] = {}, {}
    for q, col, old in (("energy", 0, recorded["E"]), ("wall density", 1, recorded["wall"])):
        m = late[..., col].mean(axis=1)
        new = (float(m.mean()), float(m.std(ddof=1) / math.sqrt(len(m))))
        z = (new[0] - old[0]) / math.hypot(new[1], old[1])
        rec["B"][q] = {"long": new, "m7": old, "z": z}
        line(f"B {name}: {q} equals M7's", z, f"long runs {new[0]:.6g} +- {new[1]:.2g}, M7 {old[0]:.6g} +- {old[1]:.2g}, z {z:+.2f}")

    # C
    w = WINDOW // EVERY
    m = late.shape[1] // w
    windows = [a[:, :m * w].reshape(len(keys), m, w).mean(axis=2) for a in (late[..., 0], late[..., 1], late[..., 2], late[..., 3], product)]
    for q, y in (("energy", windows[0]), ("wall density", windows[1])):
        b, e = slopes(y, windows[2:])
        for term, value, err in zip(("x1", "x2", "x1 x2"), b, e):
            z = float(value / err) if err else math.inf
            rec["C"][f"{q} on {term}"] = {"slope": float(value), "error": float(err), "z": z}
            line(f"C {name}: {q} does not depend on {term}", z, f"slope {value:.4g} +- {err:.2g}, z {z:+.2f}")
    return rec


def m7_values(layout, beta):
    entry = json.loads((ROOT / "docs/m7/logs/results.json").read_text())["p4"][layout]
    entry = entry[str(beta)] if str(beta) in entry else entry[beta]
    (a, ea), (b, eb) = entry["E_hot"], entry["E_ideal"]
    return {"E": ((a + b) / 2, math.hypot(ea, eb) / 2), "wall": tuple(entry["density"][0])}


def main(argv):
    sweeps, each, tag, limit = SWEEPS, 16, "f2", P_LINE
    wanted = [(lay, b) for lay in P.EQ_LAYOUTS for b in P.EQ_BETAS]
    gate_id = "F2_M7"
    if argv[:1] == ["smoke"]:
        sweeps, each, tag, gate_id = 12_000, 2, "f2/smoke", None
        wanted = [("pore_s", 4.0), ("patch", 3.0)]
    elif argv[:1] == ["repeat"]:
        wanted, each, tag, limit = [(argv[1], float(argv[2]))], 64, "f2/repeat", P_REPEAT
        gate_id = f"F2_M7_repeat_{argv[1]}_{argv[2]}"
    gate = Gate(gate_id or "F2_M7_smoke", "M7's equilibrium numbers against the tiling's position x")
    jobs = [(lay, b, start, k, sweeps, tag.replace("/", "-")) for b in sorted({b for _, b in wanted}) for lay, bb in wanted if bb == b
            for start in ("hot", "ideal") for k in range(each)]
    got = {}
    with Pool(4) as pool:
        for n, (job, rows) in enumerate(pool.imap_unordered(chain, jobs, chunksize=1), 1):
            got.setdefault(job[:2], {})[job[2:4]] = rows
            if n % 32 == 0:
                print(f"  {n} of {len(jobs)} chains", flush=True)
    table = [study(gate, lay, b, got[(lay, b)], limit, m7_values(lay, b)) for lay, b in wanted]
    if gate_id is None:
        return
    gate.close()
    rec = json.loads((RECORDS / f"{gate_id}.json").read_text())
    rec["table"] = table
    (RECORDS / f"{gate_id}.json").write_text(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
