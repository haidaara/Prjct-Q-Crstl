"""G16. Symmetries: the energy and the measures do not see how a state is turned, mirrored,
shifted, stored or numbered.

States: 40 random states on each Fibonacci cell of 11 to 521 tiles and 6 on the 1,364-tile cell,
taken from the compiled sampler at random beta in 0..4 (and 5 lowest-energy states per cell).
Transformations (5D labels n, families 0..4):
  rot72    n'[k+1 mod 5] = n[k]; tile (i, j) -> (i+1, j+1); periods turned the same way
  mirror   n'[-k mod 5] = n[k]; tiles and periods likewise
  half     src/lattice/shift.half_turn (index k -> 5 - k)
  shift    every vertex moved by the zero-sum vector (1, -1, 0, 0, 0): another state of the cell
  image    each tile stored at a random other periodic image (base + a u + b v, |a|, |b| <= 3)
  renumber tiles given in a random order
Pass lines (fixed before the run):
  1. energy (M3 recount and compiled sampler), number of flippable places, hexagons and the
     index histogram are equal (for the half turn: index k compared with 5 - k);
  2. every real scalar of measures.summary.measure_all except the drift perp_mean_x/y and the
     direction-bound peak heights (which a turn moves onto other peaks) is equal to 1e-9; the
     compiled sampler's width also; for the half turn index shares are compared crossed;
  3. the mean vertex index is 2.5: exactly (1e-12) on the 11- and 29-tile tables at beta
     0, 0.5, 1, 2, 4, and on the 76- and 199-tile cells in runs at beta 0, 1, 2, 3 (mean with
     error from M4's error tool; |z| test at p > 0.001 under rule 4, one repeat allowed).
  Source: five-fold and mirror symmetry of the model; M4 half-turn result.
"""
import math
import random

import numpy as np

from common import Gate, P_LINE
from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.approximant import make_approximant
from src.lattice.checks import index_histogram, full_check
from src.lattice.shift import half_turn
from src.lattice.state import TilingState
from src.measures.summary import measure_all
from src.sampler import errors
from src.sampler.exact import list_states
from src.sampler.fast import FastSampler

FOUR = MatchingRuleEnergy.four_level()
rng = random.Random("G16")


def relabel(state, perm):
    def m(n):
        out = [0] * 5
        for k in range(5):
            out[perm[k]] = n[k]
        return tuple(out)
    faces = []
    for t in range(len(state.tile_base)):
        b, i, j = state.face(t)
        i2, j2 = sorted((perm[i], perm[j]))
        faces.append((m(b), i2, j2))
    periods = (m(state.periods[0]), m(state.periods[1]))
    new = TilingState(faces, periods=periods, index_offset=state.index_offset, four_level=True)
    return new


def transforms(state):
    rot = [(k + 1) % 5 for k in range(5)]
    mir = [(-k) % 5 for k in range(5)]
    out = {"rot72": relabel(state, rot), "mirror": relabel(state, mir), "half": half_turn(state)}
    faces = [state.face(t) for t in range(len(state.tile_base))]
    d = (1, -1, 0, 0, 0)
    out["shift"] = TilingState([(tuple(x + y for x, y in zip(b, d)), i, j) for b, i, j in faces],
                               periods=state.periods, index_offset=state.index_offset, four_level=True)
    u, v = state.periods
    img = []
    for b, i, j in faces:
        a, c = rng.randint(-3, 3), rng.randint(-3, 3)
        img.append((tuple(x + a * y + c * z for x, y, z in zip(b, u, v)), i, j))
    out["image"] = TilingState(img, periods=state.periods, index_offset=state.index_offset, four_level=True)
    order = list(range(len(faces)))
    rng.shuffle(order)
    out["renumber"] = TilingState([faces[k] for k in order], periods=state.periods,
                                  index_offset=state.index_offset, four_level=True)
    return out


def integers(state, turned=False):
    h = index_histogram(state)
    if turned:
        h = {5 - k: v for k, v in h.items()}
    return (FOUR.total(state), state.count_flippable(), dict(sorted(h.items())))


def reals(state, turned=False):
    m = measure_all(state)
    out = {k: v for k, v in m.items() if not k.startswith("peak_") and k not in ("perp_mean_x", "perp_mean_y")}
    if turned:
        for k in range(1, 5):
            out[f"index_share_{k}"] = m[f"index_share_{5 - k}"]
    out["fast_width"] = FastSampler(state, 1.0, seed=0).width()
    out["fast_energy"] = FastSampler(state, 1.0, seed=0).energy
    return out


def random_states(pq, count):
    base = make_approximant(*pq)
    out = []
    s = FastSampler(base.copy(), 0.0, seed=("G16", pq))
    for k in range(count):
        s.set_beta(rng.uniform(0, 4))
        s.run(rng.randint(1, 30))
        out.append(s.to_state())
    s.set_beta(math.inf)
    for k in range(5):
        s.set_beta(8.0)
        s.run(200)
        out.append(s.to_state())
    return out


def part_transforms(gate):
    bad_i, bad_r, checked = [], [], 0
    for pq, count in (((1, 1), 40), ((2, 1), 40), ((3, 2), 40), ((5, 3), 40), ((8, 5), 40), ((13, 8), 6)):
        for st in random_states(pq, count):
            i0, r0 = integers(st), reals(st)
            for name, t in transforms(st).items():
                try:
                    full_check(t)
                except AssertionError as error:
                    bad_i.append(f"{pq} {name}: transformed tiling invalid: {str(error)[:60]}")
                    continue
                turned = name == "half"
                i1, r1 = integers(t, turned), reals(t, turned)
                if i1 != i0:
                    bad_i.append(f"{pq} {name}: {i0[:2]} -> {i1[:2]}")
                diff = {k: (r0[k], r1.get(k)) for k in r0
                        if r1.get(k) is None or not abs(float(r0[k]) - float(r1[k])) <= 1e-9}
                if diff:
                    bad_r.append(f"{pq} {name}: {dict(list(diff.items())[:3])}")
                checked += 1
    gate.line("1. integer measures equal under every transformation", not bad_i,
              f"{checked} transformed states; differ {len(bad_i)}: {bad_i[:4]}")
    gate.line("2. real measures equal to 1e-9 (drift and peak heights excluded)", not bad_r,
              f"differ {len(bad_r)}: {bad_r[:4]}")
    return bad_i, bad_r


def part_mean_index(gate):
    bad = []
    for pq in ((1, 1), (2, 1)):
        listing = list_states(make_approximant(*pq), FOUR)
        index = [sum(sum(v) for v in listing.state(i).slot_vert) / listing.n_vertices for i in range(len(listing))]
        for beta in (0.0, 0.5, 1.0, 2.0, 4.0):
            m = listing.mean(index, beta)
            if abs(m - 2.5) > 1e-12:
                bad.append(f"exact {pq} beta {beta}: {m!r}")
    gate.line("3a. exact mean index 2.5 on the 11- and 29-tile tables", not bad, f"{bad}")
    results, worst = [], 1.0
    for pq in ((3, 2), (5, 3)):
        for beta in (0.0, 1.0, 2.0, 3.0):
            def run(seed, samples):
                s = FastSampler(make_approximant(*pq), beta, seed=seed)
                s.run(200)
                series = np.empty(samples)
                for k in range(samples):
                    s.run(2)
                    series[k] = s.mean_index()
                return errors.mean_with_error(series)
            r = run(("G16 index", pq, beta), 100_000)
            z = (r["mean"] - 2.5) / r["error"]
            p = math.erfc(abs(z) / math.sqrt(2))
            note = ""
            if p <= P_LINE:
                r2 = run(("G16 index repeat", pq, beta), 400_000)
                z2 = (r2["mean"] - 2.5) / r2["error"]
                p2 = math.erfc(abs(z2) / math.sqrt(2))
                note = f" repeat p {p2:.3g}"
                p = p2 if p2 > 1e-2 else 0.0
            worst = min(worst, p)
            results.append(f"{pq} b{beta}: {r['mean']:.5f}({r['error']:.5f}) p {p:.3g} trusted {r['trusted']}{note}")
    gate.line("3b. sampled mean index 2.5 on 76 and 199 tiles at beta 0, 1, 2, 3 (rule 4)", worst > P_LINE,
              "; ".join(results))


if __name__ == "__main__":
    gate = Gate("G16", "Symmetries: turn, mirror, half turn, shift, stored image, numbering")
    bad_i, bad_r = part_transforms(gate)
    part_mean_index(gate)
    for v in (bad_i + bad_r)[:4]:
        gate.finding("S2", v)
    gate.close()
