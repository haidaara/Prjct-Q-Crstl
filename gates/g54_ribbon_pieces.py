"""G54. The ribbon statement of M8's research note, Section 6 (gates/protocols/m8.md), checked by code written from
src/measures/ribbons.py and the lattice labels alone (neither scripts/m8/common.py nor tests/m8 were read for it).

A piece of a ribbon of family a lies between two of its rungs. In walking order let tiles t_1 .. t_L stand between the cut
rungs r_0 and r_L.
  net    sum of the sides of the mismatches on the rungs strictly between them (ribbons.Ribbon.mismatches)
  s_in   the arrow sign (ribbons.sigma) that t_1 puts on r_0, s_out the one that t_L puts on r_L; 0 if the rung carries a
         double arrow
  d      the lattice displacement from r_0 to r_L: a tile (a, b) carries the walk from the rung at its base to the one at
         base + e_b, or back, whichever lies ahead (its sign comes from the rung list of the ribbon, compared with the
         labels of the tile)
Statement:  2 net + s_out - s_in = -(2 / sqrt 5) (d_par . e_a - d_perp . e_a^perp).
Bound:      |net + (2 / sqrt 5) x| <= 1 with x = d_par . e_a.
Every ordered pair of different rungs of a closed ribbon is a piece (both ways round).

  A   every state of the 29-tile cell in M4's listing (exact.list_states: 13,888). The two lines to 1e-9. Reported: the
      largest value of the bound, and the largest in each case of the proof (lower index 2 at both cut rungs, one, none).
  B   the same on 60 states of w55: hot starts 0 to 19 of G53, and the states in which its fronts and uniform coolings 0
      to 19 at v = 0.01 end (when the fronts meet; kept by g53_long_hot.py). Beside: the same runs after settling.
  C   the stiffness from the charges. Cells of 3,571 and 9,349 tiles, FastSampler, 8 chains each at beta 0 and 1 (seeds
      gates/m8/G54/<tiles>/<beta>/<chain>), 200 states per chain. The slowest time of the longest wave: M5's pilot for
      3,571 tiles (290 and 121 sweeps), times the ratio of the areas for 9,349 (a wave relaxes at the rate D q^2). Chains
      start from the ideal tiling, drop 5 slowest times, and are read one slowest time apart.
      Pieces with 5 <= |r| <= a quarter of the shorter period, r = d_par. For every chain the mean of net^2 and the mean
      of G(r) in bins of |r| one edge length wide; G(r) = (1 / A) sum over q != 0 of (1 - cos q.r) / q^2, computed by
      Ewald's sum up to a constant that does not depend on r (it goes into the fitted constant). Straight line net^2 =
      s G + constant by least squares with the number of pieces in a bin as its weight, K = 8 / (5 s), from the mean of the
      eight chains; error by the jackknife over the chains.
      Lines: K within 5% of 0.766 at beta 0 and within 8% of 2.57 at beta 1, beyond three standard errors, on each cell.
      Reported beside: the residuals of the line, K from the nearer half of the bins, K after the mean strain of the cell
      is taken out (mean of net at r = (2 / sqrt 5) (S r) . e_a^perp, S r = perpendicular part of a period for r = its
      parallel part), and the integrated time of the energy between readings.

  D   added after C had failed, reported and not judged (protocol, "Amendments and outcomes"): the chains of C with fresh seeds
      (gates/m8/G54/again/...). w = d_perp . e_a^perp. Along the ribbon every step +-e_b has b other than a, so
      d_par . e_a + d_perp . e_a^perp = -(1/2) (sum of the steps' signs), which the four levels bound, and with the statement
      net = +(2 / sqrt 5) w + b, b bounded. (The gates thread wrote -(2 / sqrt 5) w; the sign is + in the convention of the statement.)
      Per bin of |r| and per kind of the cut rungs (lower index 2 at both, at one, at none): number of pieces, sums of net^2,
      (4/5) w^2, the cross term (4 / sqrt 5) w b, b^2 and G. Fits on the range of C: K from (4/5) <w^2> alone (one constant), and K
      from <net^2> with one constant for each kind and a common slope. Beside: <net^2> with one constant, as in C.

Run:  python gates/g54_ribbon_pieces.py a | b | c | d | close [WORKERS]       (parts kept in data/gates/m8/G54/<part>.json)
"""
import json
import math
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from scipy.interpolate import RectBivariateSpline
from scipy.special import exp1

from common import ROOT, Gate

import m8_hot_starts as H
from src.lattice.approximant import make_approximant
from src.lattice.state import E_PAR, PeriodReducer
from src.measures import ribbons as R
from src.sampler import errors, exact
from src.sampler.fast import FastSampler
from src.sampler.fast.front import FrontSampler

STORE = H.STORE / "G54"
ROOT5 = math.sqrt(5.0)
E = np.array(E_PAR)
E_PERP = np.array([[math.cos(4 * math.pi * b / 5), math.sin(4 * math.pi * b / 5)] for b in range(5)])
PAR = np.array([[math.cos(2 * math.pi * (a - b) / 5) for b in range(5)] for a in range(5)])     # e_a . e_b
PERP = np.array([[math.cos(4 * math.pi * (a - b) / 5) for b in range(5)] for a in range(5)])    # e_a^perp . e_b^perp
CASES = ("index 2 at both cut rungs", "at one", "at none")
SLOWEST = {(3571, 0.0): 290.0, (3571, 1.0): 120.9, (9349, 0.0): 290.0 * 9349 / 3571, (9349, 1.0): 120.9 * 9349 / 3571}
CELLS = {3571: (21, 13), 9349: (34, 21)}
K_M5, WITHIN = {0.0: 0.766, 1.0: 2.57}, {0.0: 0.05, 1.0: 0.08}
CHAINS, STATES = 8, 200


# ------------------------------------------------------------------------------------------- pieces
class Walk:
    """One closed ribbon, seen from its rung list: per tile the step of the walk, the signs it puts on its back and its
    front rung (0 for a double arrow) and per rung the side of the mismatch on it (0 if matched) and its lower index."""

    def __init__(self, ribbon, faces, offset, reduce):
        if not ribbon.closed:
            raise ValueError("Only closed ribbons here (periodic cell).")
        a, m = ribbon.family, len(ribbon.tiles)
        self.family, self.length = a, m
        self.other, self.sign = np.zeros(m, int), np.zeros(m)
        self.back, self.front = np.zeros(m, int), np.zeros(m, int)
        self.low = np.zeros(m, int)                    # lower index of the rung in front of tile k
        for k, t in enumerate(ribbon.tiles):
            base, i, j = faces[t]
            b = j if i == a else i
            far = list(base)
            far[b] += 1
            ends = (reduce(tuple(base)), reduce(tuple(far)))
            before, ahead = ribbon.rungs[k - 1][0], ribbon.rungs[k][0]      # k = 0: the ribbon is closed
            if (before, ahead) == ends:
                step, at_base_behind = 1, True
            elif (ahead, before) == ends:
                step, at_base_behind = -1, False
            else:
                raise AssertionError("A tile does not join the two rungs beside it in the list.")
            self.other[k], self.sign[k] = b, step
            index = sum(base) + offset                  # index of the base vertex; the rung at base goes from it to + 1
            single_at_base, single_at_far = index == 2, index + 1 == 2
            s_base = R.sigma(a, b, rung_at_base=True) if single_at_base else 0
            s_far = R.sigma(a, b, rung_at_base=False) if single_at_far else 0
            self.back[k], self.front[k] = (s_base, s_far) if at_base_behind else (s_far, s_base)
            self.low[k] = index + 1 if at_base_behind else index
        self.side = np.zeros(m, int)
        for position, side in ribbon.mismatches:
            self.side[position] = side

    def pieces(self, longest=None):
        """Arrays over all pieces: (net, s_in, s_out, projection of d on e_a, on e_a^perp, d_par (two columns), low
        index at both cuts). Piece (i, L): cut rungs i and i + L in the rung list, L = 1 .. m - 1. With ``longest``
        only pieces of that many tiles or fewer."""
        m, a = self.length, self.family
        most = m if longest is None else min(m, longest + 1)
        i, span = (x.ravel() for x in np.meshgrid(np.arange(m), np.arange(1, most), indexing="ij"))
        last = i + span                                 # tile last (mod m) lies behind the second cut rung
        twice = lambda x: np.concatenate([np.zeros((1, *x.shape[1:])), np.cumsum(np.concatenate([x, x]), axis=0)])   # noqa: E731
        sides, steps = twice(self.side.astype(float)), twice(self.sign * PAR[a][self.other])
        perps = twice(self.sign * PERP[a][self.other])
        plane = twice(self.sign[:, None] * E[self.other])
        between = lambda c, lo, hi: c[hi] - c[lo]       # noqa: E731   sum over lo .. hi - 1
        return (between(sides, i + 1, last), self.back[(i + 1) % m], self.front[last % m],
                between(steps, i + 1, last + 1), between(perps, i + 1, last + 1), between(plane, i + 1, last + 1),
                self.low[i], self.low[last % m])


def walks(faces, periods, offset):
    reduce = PeriodReducer(*periods)
    return [Walk(r, faces, offset, reduce) for r in R.ribbons(faces, periods, offset)]


def check(faces, periods, offset):
    """Worst defect of the statement, largest bound per case, number of pieces and of ribbons."""
    worst, top, count = 0.0, [0.0, 0.0, 0.0], 0
    ws = walks(faces, periods, offset)
    for w in ws:
        net, s_in, s_out, par, perp, _, low0, low1 = w.pieces()
        worst = max(worst, float(np.abs(2 * net + s_out - s_in + 2 / ROOT5 * (par - perp)).max(initial=0.0)))
        value, twos = np.abs(net + 2 / ROOT5 * par), (low0 == 2).astype(int) + (low1 == 2)
        for case in range(3):
            top[case] = max(top[case], float(value[twos == 2 - case].max(initial=0.0)))
        count += len(net)
    return worst, top, count, len(ws)


def merged(rows):
    return {"defect": max(r[0] for r in rows), "bound": [max(r[1][c] for r in rows) for c in range(3)],
            "pieces": sum(r[2] for r in rows), "ribbons": sum(r[3] for r in rows), "states": len(rows)}


# ------------------------------------------------------------------------------------------- A and B
_LISTING = None


def _state_a(k):
    return check(list(_LISTING.faces[k]), _LISTING._periods, _LISTING._offset)


def part_a(workers):
    global _LISTING
    from src.energy.matching_rules import MatchingRuleEnergy
    _LISTING = exact.list_states(make_approximant(2, 1), MatchingRuleEnergy.four_level())
    with Pool(workers) as pool:
        return merged(pool.map(_state_a, range(len(_LISTING)), chunksize=100))


def _state_b(path):
    f = FrontSampler(H.long_cell(*H.W55), 0.0, seed="read", seed_strip=4.0)
    with np.load(path) as z:
        f.nb[:], f.idx[:], f.coord[:] = z["nb"], z["idx"], z["coord"]
    return check(f.faces(), f.periods, f.index_offset)


def part_b(workers):
    ends = H.STORE / "G53" / "ends"
    sets = {"hot": [H.path("g53", k) for k in range(20)]}
    for when in ("end", "settled"):
        for kind in ("front", "uniform"):
            sets[f"{kind} {when}"] = [ends / f"{kind}_v0.01_{when}_{k}.npz" for k in range(20)]
    with Pool(workers) as pool:
        return {name: merged(pool.map(_state_b, paths, chunksize=1)) for name, paths in sets.items()}


# ------------------------------------------------------------------------------------------- C
def green(points, periods_plane):
    """(1 / A) sum over q != 0 of (1 - cos q.r) / q^2 up to a constant, by Ewald's sum: the part below the split in q,
    the part above it as a sum over the lattice of exponential integrals."""
    u, v = np.array(periods_plane, float)
    area = abs(u[0] * v[1] - u[1] * v[0])
    recip = 2 * math.pi * np.linalg.inv(np.array([u, v])).T
    s = area / (4 * math.pi)                            # both sums fall off at the same rate
    n = range(-8, 9)
    q = np.array([i * recip[0] + j * recip[1] for i in n for j in n if (i, j) != (0, 0)])
    q2 = (q ** 2).sum(axis=1)
    keep = q2 * s < 45
    long = np.cos(points @ q[keep].T) @ (np.exp(-q2[keep] * s) / q2[keep]) / area
    short = np.zeros(len(points))
    for i in n:
        for j in n:
            d2 = ((points + i * u + j * v) ** 2).sum(axis=1)
            short += exp1(np.maximum(d2, 1e-300) / (4 * s)) / (4 * math.pi)
    return -(long + short)


def chain_by_kind(job):
    """Part D of one chain: (kind, bin, [pieces, net^2, (4/5) w^2, cross, b^2, G]) summed over 200 states, and the largest |b|."""
    return chain(job, by_kind=True)


def chain(job, by_kind=False):
    """Per bin of |r|: number of pieces, sums of net^2, squared mean strain part, G over 200 states of one chain; and the energies."""
    tiles, beta, k = job
    t0 = time.time()
    s = FastSampler(make_approximant(*CELLS[tiles]), beta, seed=f"gates/m8/G54/{'again/' if by_kind else ''}{tiles}/{beta:g}/{k}")
    plane = [np.array(p, float) @ E for p in s.periods]
    limit = min(np.hypot(*p) for p in plane) / 4
    strain = np.linalg.solve(np.array(plane), np.array(s.periods, float) @ E_PERP)          # r @ strain = S r
    longest = math.ceil(limit / math.sin(math.pi / 5))  # every tile carries the walk on by sin 36 or more across e_a
    grid = np.linspace(-limit - 1, limit + 1, 2 * round(10 * (limit + 1)) + 1)
    xy = np.stack(np.meshgrid(grid, grid, indexing="ij"), axis=-1).reshape(-1, 2)
    wave = RectBivariateSpline(grid, grid, green(xy, plane).reshape(len(grid), -1))         # exact to 1e-6 beyond |r| = 5
    apart = SLOWEST[(tiles, beta)]
    s.run(math.ceil(5 * apart))
    bins = int(limit) - 5 + 1                           # bins 5 <= |r| < 6, ...; the last one is cut at the limit
    total, energy, most = np.zeros((bins, 4)), [], 0.0
    kinds = np.zeros((3 * bins, 6))
    for _ in range(STATES):
        s.run(math.ceil(apart))
        energy.append(s.energy)
        ws = walks(s.faces(), s.periods, s.index_offset)
        for w in ws:
            net, _, _, _, wp, r, low0, low1 = w.pieces(longest)
            size = np.hypot(r[:, 0], r[:, 1])
            use = (size >= 5) & (size <= limit)
            net, r, size = net[use], r[use], size[use]
            place = np.minimum(np.floor(size).astype(int) - 5, bins - 1)
            if by_kind:
                wp, twos = 2 / ROOT5 * wp[use], (low0[use] == 2).astype(int) + (low1[use] == 2)
                b = net - wp
                most = max(most, float(np.abs(b).max(initial=0.0)))
                for column, x in enumerate((np.ones(len(net)), net ** 2, wp ** 2, 2 * wp * b, b ** 2, wave(r[:, 0], r[:, 1], grid=False))):
                    kinds[:, column] += np.bincount((2 - twos) * bins + place, weights=x, minlength=3 * bins)
                continue
            tilt = 2 / ROOT5 * (r @ strain @ E_PERP[w.family])
            for column, x in enumerate((np.ones(len(net)), net ** 2, tilt ** 2, wave(r[:, 0], r[:, 1], grid=False))):
                total[:, column] += np.bincount(place, weights=x, minlength=bins)
    s.verify()
    if by_kind:
        return {"job": [tiles, beta, k], "kinds": kinds.reshape(3, bins, 6).tolist(), "largest b": most, "energy": energy, "limit": limit,
                "seconds": round(time.time() - t0)}
    return {"job": [tiles, beta, k], "bins": total.tolist(), "energy": energy, "limit": limit, "seconds": round(time.time() - t0)}


def stiffness(tables, upto=None, strain=False):
    """K = 8 / (5 slope) from the mean of some chains' tables, and the residuals of the line."""
    t = np.sum(tables, axis=0)[:upto]
    n, y, g = t[:, 0], t[:, 1] / t[:, 0], t[:, 3] / t[:, 0]
    if strain:
        y = y - t[:, 2] / n
    gm, ym = np.average(g, weights=n), np.average(y, weights=n)
    slope = np.sum(n * (g - gm) * (y - ym)) / np.sum(n * (g - gm) ** 2)
    return 8 / (5 * slope), y - ym - slope * (g - gm)


def jackknife(tables, **how):
    m = len(tables)
    whole = stiffness(tables, **how)[0]
    parts = np.array([stiffness(np.delete(tables, k, axis=0), **how)[0] for k in range(m)])
    return whole, math.sqrt((m - 1) / m * np.sum((parts - parts.mean()) ** 2))


def slopes(tables):
    """K from (4/5) <w^2>, from <net^2> with a constant for each kind, from <net^2> with one constant. tables: chains x kinds x bins x 6."""
    t = tables.sum(axis=0)
    n = t[..., 0]
    out = []
    for column, joined in ((2, True), (1, False), (1, True)):
        if joined:
            m, y, g = n.sum(axis=0), t[..., column].sum(axis=0), t[..., 5].sum(axis=0)
            y, g = y / m, g / m
            gm, ym = np.average(g, weights=m), np.average(y, weights=m)
            top, low = np.sum(m * (g - gm) * (y - ym)), np.sum(m * (g - gm) ** 2)
        else:
            top = low = 0.0
            for m, row in zip(n, t):
                has = m > 0
                m, y, g = m[has], row[has, column] / m[has], row[has, 5] / m[has]
                gm, ym = np.average(g, weights=m), np.average(y, weights=m)
                top, low = top + np.sum(m * (g - gm) * (y - ym)), low + np.sum(m * (g - gm) ** 2)
        out.append(8 / (5 * top / low))
    return np.array(out)


def part_d(workers):
    done = chains(workers, chain_by_kind, "chains_by_kind.jsonl")
    result = {}
    for tiles in CELLS:
        for beta in (0.0, 1.0):
            rows = [done[(tiles, beta, k)] for k in range(CHAINS)]
            tables = np.array([r["kinds"] for r in rows])
            parts = np.array([slopes(np.delete(tables, k, axis=0)) for k in range(CHAINS)])
            t = tables.sum(axis=0)
            whole = t.sum(axis=0)
            with np.errstate(invalid="ignore"):
                by_kind = np.nan_to_num(t[..., 1:] / t[..., :1])
            result[f"{tiles}/{beta:g}"] = {
                "K": slopes(tables).tolist(), "errors": np.sqrt((CHAINS - 1) / CHAINS * ((parts - parts.mean(axis=0)) ** 2).sum(axis=0)).tolist(),
                "largest b": max(r["largest b"] for r in rows), "share of kinds by bin": (t[..., 0] / whole[:, 0]).tolist(),
                "columns": ["net^2", "(4/5) w^2", "cross", "b^2", "G"], "all kinds": (whole[:, 1:] / whole[:, :1]).tolist(), "by kind": by_kind.tolist()}
            k, e = result[f"{tiles}/{beta:g}"]["K"], result[f"{tiles}/{beta:g}"]["errors"]
            print(f"{tiles:,} tiles, beta {beta:g}, M5's K {K_M5[beta]}: from (4/5) <w^2> {k[0]:.4f}({e[0]:.4f}); from <net^2>, a constant per kind "
                  f"{k[1]:.4f}({e[1]:.4f}); one constant {k[2]:.4f}({e[2]:.4f}); largest |b| {result[f'{tiles}/{beta:g}']['largest b']:.4f}")
    return result


def chains(workers, work, name):
    STORE.mkdir(parents=True, exist_ok=True)
    jobs = [(t, b, k) for t in (9349, 3571) for b in (0.0, 1.0) for k in range(CHAINS)]
    path, done = STORE / name, {}
    if path.exists():
        done = {tuple(r["job"]): r for r in map(json.loads, path.read_text().splitlines())}
    with Pool(workers) as pool, open(path, "a") as out:
        for r in pool.imap_unordered(work, [j for j in jobs if j not in done], chunksize=1):
            done[tuple(r["job"])] = r
            out.write(json.dumps(r) + "\n")
            out.flush()
            print(r["job"], r["seconds"], "s", flush=True)
    return done


def part_c(workers):
    done, result = chains(workers, chain, "chains.jsonl"), {}
    for tiles in CELLS:
        for beta in (0.0, 1.0):
            rows = [done[(tiles, beta, k)] for k in range(CHAINS)]
            tables = np.array([r["bins"] for r in rows])
            k, err = jackknife(tables)
            half = len(tables[0]) // 2
            own = np.array([stiffness(tables[[c]])[1] for c in range(CHAINS)])
            result[f"{tiles}/{beta:g}"] = {
                "K": k, "error": err, "limit": rows[0]["limit"], "pieces": float(tables[:, :, 0].sum()),
                "K_half": jackknife(tables, upto=half), "K_strain_out": jackknife(tables, strain=True),
                "residuals": stiffness(tables)[1].tolist(), "residual_scatter": (own.std(axis=0, ddof=1) / math.sqrt(CHAINS)).tolist(),
                "tau_int_energy_in_readings": float(np.mean([errors.tau_int(r["energy"])["tau_int"] for r in rows])),
                "net2": (tables[:, :, 1].sum(axis=0) / tables[:, :, 0].sum(axis=0)).tolist(),
                "G": (tables[:, :, 3].sum(axis=0) / tables[:, :, 0].sum(axis=0)).tolist()}
    return result


# ------------------------------------------------------------------------------------------- record
def close():
    a, b, c = (json.loads((STORE / f"{p}.json").read_text()) if (STORE / f"{p}.json").exists() else None for p in "abc")
    g = Gate("G54", "The ribbon statement of the research note, Section 6, and the stiffness from the charges")

    def two(name, m):
        what = f"{m['states']:,} states, {m['ribbons']:,} ribbons, {m['pieces']:,} pieces"
        top = max(m["bound"])
        g.line(f"{name}: the statement holds to 1e-9", m["defect"] <= 1e-9, f"{what}; worst defect {m['defect']:.1e}")
        g.line(f"{name}: the bound holds", top <= 1 + 1e-9, f"largest |net + (2 / sqrt 5) x| {top:.9f}; lower index 2 " +
               ", ".join(f"{case[8:] if case.startswith('index') else case}: {v:.6f}" for case, v in zip(CASES, m["bound"])))

    if a:
        two("A 29 tiles", a)
    if b:
        lines = [b[n] for n in ("hot", "front end", "uniform end")]
        two("B w55", {"defect": max(m["defect"] for m in lines), "bound": [max(m["bound"][k] for m in lines) for k in range(3)],
                      **{key: sum(m[key] for m in lines) for key in ("states", "ribbons", "pieces")}})
        print("beside, settled:", {n: (m["defect"], max(m["bound"])) for n, m in b.items() if "settled" in n})
    else:
        g.unjudged("B w55: the statement and its bound", "waits for the hot starts and runs of G53")
    if c:
        for name, m in c.items():
            beta = float(name.split("/")[1])
            ref, room = K_M5[beta], WITHIN[beta]
            off = abs(m["K"] - ref) / ref
            g.line(f"C {int(name.split('/')[0]):,} tiles, beta {beta:g}: K within {room:.0%} of {ref}", abs(m["K"] - ref) - 3 * m["error"] <= room * ref,
                   f"K = {m['K']:.4f}({m['error']:.4f}), off by {off:.1%}; |r| from 5 to {m['limit']:.1f}; up to half of it {m['K_half'][0]:.4f}({m['K_half'][1]:.4f}); "
                   f"strain taken out {m['K_strain_out'][0]:.4f}({m['K_strain_out'][1]:.4f}); integrated time of the energy {m['tau_int_energy_in_readings']:.2f} readings")
            print(f"  residuals of net^2 by |r| from 5 on, over their scatter between the chains: "
                  + " ".join(f"{x:+.4f}/{y:.4f}" for x, y in zip(m["residuals"], m["residual_scatter"])))
    g.close()
    if (STORE / "d.json").exists():                                          # part D has no pass line: reported beside the lines
        d, path = json.loads((STORE / "d.json").read_text()), ROOT / "gates/records/G54.json"
        table = {name: {"M5's K": K_M5[float(name.split("/")[1])], **{what: [m["K"][k], m["errors"][k]] for k, what in enumerate(
            ("from (4/5) <w^2>", "from <net^2>, one constant per kind of cut rungs", "from <net^2>, one constant"))}, "largest |b|": m["largest b"]} for name, m in d.items()}
        path.write_text(json.dumps(json.loads(path.read_text()) | {"part D, reported": table}, indent=1))
        for name, m in table.items():
            print(f"  D {name}: " + "; ".join(f"{k} {v[0]:.4f}({v[1]:.4f})" if isinstance(v, list) else f"{k} {v:.4g}" for k, v in m.items()))


if __name__ == "__main__":
    part, workers = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4
    if part == "close":
        close()
    else:
        out = {"a": part_a, "b": part_b, "c": part_c, "d": part_d}[part](workers)
        STORE.mkdir(parents=True, exist_ok=True)
        (STORE / f"{part}.json").write_text(json.dumps(out, indent=1))
        print(json.dumps(out)[:3000])
