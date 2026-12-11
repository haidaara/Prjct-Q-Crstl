"""G13 and G14. Invariants and the energy by four routes, checked after every move of random walks.

200 random walks. Each walk takes a random valid cell (Fibonacci cells, other (P, Q) with
P >= Q >= 0, supercells, random grid shifts; at most 700 tiles; a cell is used only if the
generator's tiling passes the full check and every index is in 1..4), one of seven samplers
(compiled plain Metropolis; compiled general form with heat bath; compiled general form with
two temperature zones; open kernel, attempt by attempt; open kernel, rejection-free; Python
Metropolis; Python rejection-free) and a random temperature path (beta drawn from
0, 0.3, 1, 2, 3, inf, changed every 40 moves). It makes 300 accepted moves (or stops a stretch
after 400 N attempts without one). After EVERY accepted move:

G13 (pass line: 0 violations in all walks)
  1. the full check of src/lattice/checks.py (tables against a rebuild, single lift,
     edge-to-edge contact) on the state as the sampler holds it;
  2. the ten tile counts by orientation equal those at the start;
  3. the total area equals the start's (to 1e-9);
  4. vertices - edges + tiles = 0 (a torus);
  5. every index within 1..4;
  6. the mean tile strain equals the start's (to 1e-12).
  Source: flips keep tile numbers and strain (Henley Sec. 6.5; Ingersent note g).

G14 (pass line: equal at every step, 0 violations)
  1. four energies equal: the sampler's running value, the M3 recount (MatchingRuleEnergy),
     the M2 arrow-free count (violations from the index, single + double + mixed), and the
     Independent review's own tiling code (gates/independent/own_tiling.py, copied unchanged
     from /mnt/project-files/independent-review/m6/, no project code);
  2. the energy is even and at least 2;
  3. single mismatches per edge family keep their parities along the walk, and equal
     (0, 0, 1, 0, 1) on the Fibonacci cells (Tang-Jaric Eq. 3.1; proof in project notes);
  4. two-edge rule: each move changes the energy by -2, 0 or +2, in one family only (M3 proof);
  5. the net mismatch side of every ribbon is unchanged by every move (ribbon balance).
  Sources: Tang-Jaric Eq. 3.1; de Bruijn 1981 Sec. 5; M3 research note Sec. 4.

Run: python gates/g13_g14_walks.py [walks]   (4 worker processes)
"""
import math
import random
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from common import Gate
from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice import checks
from src.lattice.approximant import make_approximant
from src.measures.perp import mean_tile_strain
from src.measures.ribbons import state_ribbons
from src.measures.violations import violation_counts
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler
from src.sampler.metropolis import MetropolisSampler
from src.sampler.rejection_free import RejectionFreeSampler

sys.path.insert(0, str(Path(__file__).resolve().parent / "independent"))
from own_tiling import Cell  # noqa: E402

FOUR = MatchingRuleEnergy.four_level()
FIBONACCI = [(1, 1), (2, 1), (3, 2), (5, 3), (8, 5)]
OTHER = [(1, 0), (2, 0), (3, 1), (4, 1), (4, 3), (5, 2), (5, 4), (7, 4), (3, 3)]
SUPER = [(2, 2), (4, 2), (6, 4)]
KERNELS = ["fast", "fast_heat_bath", "fast_zones", "open_plain", "open_rf", "py_metropolis", "py_rf"]
BETAS = [0.0, 0.3, 1.0, 2.0, 3.0, math.inf]
MOVES, STRETCH = 300, 40


def random_shifts(rng):
    from fractions import Fraction
    return tuple(Fraction(rng.randint(-99, 99), rng.choice((7, 11, 13, 97, 101))) for _ in range(4))


def pick_cell(rng):
    """A random valid cell. Returns (state, (P, Q), label)."""
    while True:
        kind = rng.choice(["fib", "fib", "other", "super"])
        pq = rng.choice({"fib": FIBONACCI, "other": OTHER, "super": SUPER}[kind])
        shifts = None if rng.random() < 0.4 else random_shifts(rng)
        try:
            state = make_approximant(*pq, shifts)
            checks.full_check(state)
        except (ValueError, AssertionError):
            continue
        if state.n_tiles > 700 or checks.outside_four_levels(state) or not state.count_flippable():
            continue      # a cell with no hexagon cannot walk (seen: (2, 0) with some shifts)
        return state, pq, f"{pq} {'default shifts' if shifts is None else 'shifts ' + str([str(s) for s in shifts])}"


class Walker:
    """One sampler, moved one accepted move at a time; ``state()`` gives the present TilingState."""

    def __init__(self, kind, state, seed, rng):
        self.kind = kind
        self.n = state.n_vertices
        if kind.startswith("fast"):
            self.s = FastSampler(state, 0.0, seed=seed)
            self.zone = None
            if kind == "fast_zones":
                self.zone = np.array([rng.randrange(2) for _ in range(self.n)], dtype=np.int32)
        elif kind.startswith("open"):
            self.s = OpenSampler(state, 0.0, seed=seed)
        elif kind == "py_metropolis":
            self.s = MetropolisSampler(state, FOUR, 0.0, seed=seed)
        else:
            self.s = RejectionFreeSampler(state, FOUR, 0.0, seed=seed)
        self.set_beta(0.0, rng)

    def set_beta(self, beta, rng):
        self.beta = beta
        if self.kind == "fast_zones":
            self.betas = [beta, rng.choice(BETAS)]
        elif self.kind.startswith("open"):
            self.s.set_beta(beta)
        elif self.kind in ("py_metropolis", "py_rf"):
            if self.kind == "py_rf" and beta == math.inf:
                beta = 50.0      # the rejection-free clock needs a move with nonzero rate
                self.beta = beta
            self.s.set_beta(beta)
        else:
            self.s.set_beta(beta)

    def energy(self):
        return int(self.s.energy)

    def state(self):
        if self.kind.startswith("py"):
            return self.s.state
        return self.s.to_state()

    def move(self):
        """Attempts until one move is accepted. False if none within 400 N attempts."""
        s, cap = self.s, 400 * self.n
        if self.kind == "fast":
            before = s.counts["ACCEPTED"]
            for _ in range(cap):
                s.run_attempts(1)
                if s.counts["ACCEPTED"] != before:
                    return True
        elif self.kind == "fast_heat_bath":
            before = s.counts["ACCEPTED"]
            for _ in range(cap):
                s.run_general(1, betas=[self.beta], rule="heat_bath")
                if s.counts["ACCEPTED"] != before:
                    return True
        elif self.kind == "fast_zones":
            before = s.counts["ACCEPTED"]
            for _ in range(cap):
                s.run_general(1, betas=self.betas, zone=self.zone)
                if s.counts["ACCEPTED"] != before:
                    return True
        elif self.kind == "open_plain":
            before = s.moves
            for _ in range(cap):
                s.run_plain(1)
                if s.moves != before:
                    return True
        elif self.kind == "open_rf":
            before = s.moves
            for _ in range(cap):
                s.advance(1)
                if s.moves != before:
                    return True
        elif self.kind == "py_metropolis":
            for _ in range(cap):
                if s.step() == "ACCEPTED":
                    return True
        else:
            s.step()
            return True
        return False


def ribbon_sides(state):
    return sorted((r.family, r.crossings, r.lean_sum, r.net) for r in state_ribbons(state))


def walk(w):
    rng = random.Random(f"G13/walk/{w}")
    state, pq, label = pick_cell(rng)
    kind = KERNELS[w % len(KERNELS)]
    walker = Walker(kind, state.copy(), seed=f"G13/{w}", rng=rng)
    start = walker.state()
    tiles0 = checks.orientation_counts(start)
    area0 = checks.total_area(start)
    strain0 = np.array(mean_tile_strain(start)[0], dtype=float)
    c0 = FOUR.census(start)
    parity0 = tuple(x % 2 for x in c0["single_by_family"])
    ribbons0 = ribbon_sides(start)
    fib = pq in FIBONACCI
    v13, v14 = [], []
    if fib and parity0 != (0, 0, 1, 0, 1):
        v14.append(f"start: family parities {parity0}, expected (0, 0, 1, 0, 1)")
    e_prev, fam_prev = walker.energy(), c0["single_by_family"]
    moves = stalls = 0
    while moves < MOVES:
        if moves % STRETCH == 0:
            walker.set_beta(rng.choice(BETAS), rng)
        if not walker.move():
            stalls += 1
            walker.set_beta(0.0, rng)
            if stalls > 20:
                break
            continue
        moves += 1
        st = walker.state()
        where = f"walk {w} ({kind}, {label}) move {moves}"
        # G13
        try:
            checks.full_check(st)
        except AssertionError as error:
            v13.append(f"{where}: full check: {str(error)[:80]}")
        if checks.orientation_counts(st) != tiles0:
            v13.append(f"{where}: tile counts changed")
        if abs(checks.total_area(st) - area0) > 1e-9:
            v13.append(f"{where}: area changed")
        euler = st.n_vertices - len(st.edge_tiles) + st.n_tiles
        if euler != 0:
            v13.append(f"{where}: V - E + F = {euler}")
        if checks.outside_four_levels(st):
            v13.append(f"{where}: index outside 1..4")
        if np.abs(np.array(mean_tile_strain(st)[0], dtype=float) - strain0).max() > 1e-12:
            v13.append(f"{where}: mean tile strain changed")
        # G14
        e_run = walker.energy()
        census = FOUR.census(st)
        e_m3 = FOUR.energy_of_counts(census["counts"])
        vc = violation_counts(st)
        e_m2 = vc["single"] + vc["double"] + vc["mixed"]
        own = Cell(pq[0], pq[1], [st.face(t) for t in range(len(st.tile_base)) if st.tile_present[t]])
        e_own = own.recount()
        if not e_run == e_m3 == e_m2 == e_own:
            v14.append(f"{where}: energies running {e_run}, M3 {e_m3}, M2 {e_m2}, own {e_own}")
        if e_m3 % 2 or e_m3 < 2:
            v14.append(f"{where}: energy {e_m3} odd or below 2")
        fam = census["single_by_family"]
        if tuple(x % 2 for x in fam) != parity0:
            v14.append(f"{where}: family parities {tuple(x % 2 for x in fam)} != start {parity0}")
        changed = [f for f in range(5) if fam[f] != fam_prev[f]]
        d = e_m3 - e_prev
        if d not in (-2, 0, 2) or len(changed) > 1 or (changed and abs(fam[changed[0]] - fam_prev[changed[0]]) != 2):
            v14.append(f"{where}: move changed the energy by {d}, families {changed}")
        if ribbon_sides(st) != ribbons0:
            v14.append(f"{where}: net mismatch side of a ribbon changed")
        e_prev, fam_prev = e_m3, fam
    return {"walk": w, "kind": kind, "cell": label, "tiles": state.n_tiles, "moves": moves,
            "stalls": stalls, "v13": v13[:5], "n13": len(v13), "v14": v14[:5], "n14": len(v14)}


if __name__ == "__main__":
    walks = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    with Pool(4) as pool:
        results = pool.map(walk, range(walks), chunksize=1)
    moves = sum(r["moves"] for r in results)
    by_kind = {}
    for r in results:
        by_kind[r["kind"]] = by_kind.get(r["kind"], 0) + r["moves"]
    cells = sorted({r["cell"].split(" ")[0] + r["cell"].split(" ")[1] for r in results})
    short = [f"walk {r['walk']} ({r['kind']}): {r['moves']} moves" for r in results if r["moves"] < MOVES]
    scope = (f"{walks} walks, {moves} checked moves; moves per sampler {by_kind}; tiles "
             f"{min(r['tiles'] for r in results)}..{max(r['tiles'] for r in results)}; "
             f"cells {len(cells)} (P, Q) kinds; walks short of {MOVES} moves: {len(short)} {short[:3]}")
    for gid, title, key in (("G13", "Invariants after every move of 200 random walks", "13"),
                            ("G14", "Energy by four routes after every move; parity, two-edge rule, ribbon sides", "14")):
        gate = Gate(gid, title)
        bad = [r for r in results if r["n" + key]]
        examples = [v for r in bad for v in r["v" + key]][:6]
        gate.line("0 violations after every move", not bad,
                  f"{scope}; walks with violations {len(bad)}, violations {sum(r['n' + key] for r in results)}; e.g. {examples}")
        gate.line("harness: every walk made its moves (no sampler stuck)", not short, f"{len(short)} short walks")
        for v in examples[:3]:
            gate.finding("S1" if key == "14" and "energies" in v else "S2", v)
        gate.close()
