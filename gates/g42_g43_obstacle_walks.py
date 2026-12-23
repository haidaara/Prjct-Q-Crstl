"""G42 and G43. Stages 1-2 with pores, pins, rims and zones; M7's own laws under random walks.

200 random layouts. Each: a Fibonacci cell of 76, 199 or 521 tiles (periodic) or a round patch
cut from the 521- or 1,364-tile cell (fixed outline, a rim); then one to three discs or
ellipses at random places and sizes (radius 1.2 to 3.5), each a pore (tiles removed) or a pinned
region, made with src/lattice/obstacles (obstacle_tiles, tidy_tiles); a layout is used only if
src/lattice/obstacles.check_layout accepts it. Sampler (by walk number): compiled open kernel
attempt by attempt; open kernel rejection-free with two temperature zones (a random half of
the vertex slots); Python Metropolis; Python rejection-free. Random temperature path (beta in
0, 0.3, 1, 2, 3, changed every 40 moves); 300 accepted moves; after EVERY move:

G42 (pass line: 0 violations; the refusals of stage 1 are G05/G06's lines for OpenSampler)
  1. full check of the state (tables, single lift, edge-to-edge; plane overlap for patches)
     and check_layout accepts it, with the same Euler number as at the start;
  2. tile counts by orientation as at the start; every pinned tile still on its face;
     removed tiles still absent (tile number unchanged);
  3. compiled kernels: running energy = the kernel's recount = the M3 recount with open edges
     counting nothing (MatchingRuleEnergy.total); verify() passes, which checks every vertex's
     class list; the class counts equal those of a NEW sampler built on the present state with
     the same zones (a sampler on the start layout given the present arrays by restore(), which
     rebuilds the lists from scratch);
     Python samplers: running energy = M3 recount; verify() passes.
G43 (pass line: the laws hold at every step)
  1. ribbon balance: src/measures/ribbons.ribbons rebuilds every ribbon and asserts
     2 net + exit - entry = D on each (Kenyon 1993; M7 research note Sec. 2);
  2. what flips cannot change does not change: ribbons.invariants equal those at the start;
  3. the energy is never below ribbons.lower_bound of the present state;
  4. hole height 0: the state is a single lift (checks.check_single_lift) and every index is in
     1..4 (M7: a hole height h would shift the index by 5h).
  The exact part of G43 (both open kernels against the exact tables of a 29-tile cell with a
  3-tile pore and with 3 pinned tiles, 6,624 states each) is G18's pore29 and pin29 lines.
AMENDMENT 1 (after the first run, log gates/records/first-runs/G42-run1.log; before the second):
  a. compiled kernels: the state checked is the kernel's present tiles PLUS the removed tiles of
     the start layout marked absent (OpenSampler.to_state drops them, so on a periodic cell with
     pores full_check refused every state: 35 walks, all compiled kernels on cells with pores;
     recorded as an S3 finding on to_state, not as a geometry fault);
  b. a walk that makes no move is accepted when a fresh OpenSampler on its start layout makes
     no move in 1,000 sweeps at beta 0 (a layout with no allowed flip; 2 walks in the first run).
Run: python gates/g42_g43_obstacle_walks.py   (4 worker processes)
"""
import math
import random
import sys
from multiprocessing import Pool

import numpy as np

from common import Gate
from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice import checks
from src.lattice import obstacles as O
from src.lattice.approximant import make_approximant
from src.lattice.state import TilingState
from src.measures import ribbons as R
from src.sampler.fast.open import OpenSampler
from src.sampler.metropolis import MetropolisSampler
from src.sampler.rejection_free import RejectionFreeSampler

FOUR = MatchingRuleEnergy.four_level()
KINDS = ["open_plain", "open_rf_zones", "py_metropolis", "py_rf"]
BETAS = [0.0, 0.3, 1.0, 2.0, 3.0]
MOVES, STRETCH = 300, 40


def make_layout(rng):
    while True:
        if rng.random() < 0.6:
            pq = rng.choice([(3, 2), (5, 3), (8, 5)])
            state = make_approximant(*pq)
            label = f"cell {state.n_tiles}"
        else:
            pq = rng.choice([(8, 5), (13, 8)])
            cell = make_approximant(*pq)
            radius = rng.uniform(4.0, 7.0 if pq == (8, 5) else 10.0)
            try:
                state = O.round_patch(cell, (rng.random(), rng.random()), radius)
            except ValueError:
                continue
            label = f"patch r {radius:.1f} from {cell.n_tiles}"
        shapes = []
        for _ in range(rng.randint(1, 3)):
            r = rng.uniform(1.2, 3.5)
            if rng.random() < 0.7:
                shapes.append(("disc", rng.random(), rng.random(), r))
            else:
                shapes.append(("ellipse", rng.random(), rng.random(), r, r * rng.uniform(0.4, 0.9), rng.uniform(0, 180)))
        if state.periods is not None:
            sets = O.obstacle_tiles(state, shapes)
        else:
            # a patch has no cell coordinates: place each shape at a random tile centre
            centres = O.tile_centres(state)
            sets = []
            for sh in shapes:
                c = centres[rng.randrange(len(centres))]
                d = centres - c
                sets.append([int(t) for t in np.nonzero((d * d).sum(axis=1) < sh[3] ** 2)[0]])
        work = state.copy()
        kinds = []
        try:
            taken = set()
            for chosen in sets:
                chosen = [t for t in O.tidy_tiles(work, list(chosen)) if t not in taken]
                if not chosen:
                    continue
                taken.update(chosen)
                kind = rng.choice(["pore", "pin"])
                kinds.append(f"{kind} {len(chosen)}")
                for t in chosen:
                    if kind == "pore":
                        work.remove_tile(t)
                    else:
                        work.pin(t)
            if not kinds:
                continue
            counts = O.check_layout(work)
            checks.full_check(work)
            OpenSampler(work.copy(), 0.0, seed="probe")
        except (ValueError, AssertionError, RuntimeError, KeyError, IndexError):
            continue
        return work, f"{label}; {', '.join(kinds)}", counts["euler"]


class Walker:
    def __init__(self, kind, state, seed, rng):
        self.kind = kind
        self.n = state.n_vertices
        self.start = state
        self.absent = [state.face(t) for t in range(len(state.tile_base)) if not state.tile_present[t]]
        if kind == "open_plain":
            self.s = OpenSampler(state.copy(), 0.0, seed=seed)
        elif kind == "open_rf_zones":
            self.s = OpenSampler(state.copy(), 0.0, seed=seed)
            self.zone = np.array([rng.randrange(2) for _ in range(self.s.n)], dtype=np.int32)
            self.s.set_zones(self.zone, [0.0, 0.0])
        elif kind == "py_metropolis":
            self.s = MetropolisSampler(state.copy(), FOUR, 0.0, seed=seed)
        else:
            self.s = RejectionFreeSampler(state.copy(), FOUR, 0.0, seed=seed)

    def set_beta(self, beta, rng):
        if self.kind == "open_rf_zones":
            self.betas = [beta, rng.choice(BETAS)]
            self.s.set_beta(self.betas)
        else:
            self.s.set_beta(beta)

    def move(self):
        s, cap = self.s, 400 * self.n
        if self.kind.startswith("open"):
            before = s.moves
            for _ in range(cap):
                if self.kind == "open_plain":
                    s.run_plain(1)
                else:
                    s.advance(1)
                if s.moves != before:
                    return True
            return False
        if self.kind == "py_metropolis":
            for _ in range(cap):
                if s.step() == "ACCEPTED":
                    return True
            return False
        return s.step() is not None

    def state(self):
        if self.kind.startswith("py"):
            return self.s.state
        faces = list(self.s.faces())          # amendment 1a: removed tiles kept, marked absent
        st = TilingState(faces + self.absent, periods=self.start.periods,
                         index_offset=self.start.index_offset, four_level=True,
                         present=[True] * len(faces) + [False] * len(self.absent))
        return st


def walk(w):
    rng = random.Random(f"G42/walk/{w}")
    start, label, euler0 = make_layout(rng)
    kind = KINDS[w % len(KINDS)]
    walker = Walker(kind, start, f"G42/{w}", rng)
    tiles0 = checks.orientation_counts(start)
    pinned = {start.face(t) for t in range(len(start.tile_base)) if start.tile_present[t] and start.tile_pinned[t]}
    n_tiles0 = start.n_tiles
    inv0 = R.invariants(R.state_ribbons(start))
    v42, v43 = [], []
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
        # G42
        try:
            checks.full_check(st)
            c = O.check_layout(st)
            if c["euler"] != euler0:
                v42.append(f"{where}: Euler {c['euler']} != {euler0}")
        except (AssertionError, ValueError) as error:
            v42.append(f"{where}: check: {str(error)[:80]}")
        if checks.orientation_counts(st) != tiles0 or st.n_tiles != n_tiles0:
            v42.append(f"{where}: tile counts changed")
        faces_now = set(st.face(t) for t in range(len(st.tile_base)) if st.tile_present[t])
        if not pinned <= faces_now:
            v42.append(f"{where}: a pinned tile moved")
        e_m3 = FOUR.total(st)
        try:
            walker.s.verify()
        except AssertionError as error:
            v42.append(f"{where}: verify: {str(error)[:80]}")
        if walker.s.energy != e_m3:
            v42.append(f"{where}: running {walker.s.energy} vs M3 {e_m3}")
        if kind.startswith("open"):
            # a sampler on the start layout (same slots, pins, zones) given the present arrays by
            # restore(), which rebuilds every class list from scratch
            fresh = OpenSampler(start.copy(), 0.0, seed="fresh")
            fresh.set_zones(walker.s.zone, walker.s.betas)    # OpenSampler(zone=two zones) cannot be built: S3
            fresh.restore(walker.s.snapshot())
            if fresh.class_counts() != walker.s.class_counts():
                v42.append(f"{where}: class counts differ from a rebuild")
        # G43
        try:
            table = R.state_ribbons(st)
            if R.invariants(table) != inv0:
                v43.append(f"{where}: ribbon invariants changed")
            if e_m3 < R.lower_bound(table):
                v43.append(f"{where}: energy {e_m3} below the bound {R.lower_bound(table)}")
        except AssertionError as error:
            v43.append(f"{where}: ribbon balance: {str(error)[:80]}")
        try:
            checks.check_single_lift(st)
        except AssertionError as error:
            v43.append(f"{where}: not a single lift: {str(error)[:60]}")
        if checks.outside_four_levels(st):
            v43.append(f"{where}: index outside 1..4")
    frozen = False
    if moves < MOVES:                         # amendment 1b
        probe = OpenSampler(start.copy(), 0.0, seed="G42-probe")
        probe.run_plain(1000 * probe.n)
        frozen = probe.moves == 0
    return {"walk": w, "kind": kind, "layout": label, "tiles": n_tiles0, "moves": moves, "frozen": frozen,
            "v42": v42[:5], "n42": len(v42), "v43": v43[:5], "n43": len(v43)}


if __name__ == "__main__":
    walks = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    with Pool(4) as pool:
        results = pool.map(walk, range(walks), chunksize=1)
    moves = sum(r["moves"] for r in results)
    short = [f"walk {r['walk']} ({r['kind']}, {r['layout']}): {r['moves']}" for r in results
             if r["moves"] < MOVES and not r.get("frozen")]
    frozen = [r["walk"] for r in results if r["moves"] < MOVES and r.get("frozen")]
    kinds = {}
    for r in results:
        k = ("patch" if "patch" in r["layout"] else "cell") + (" pore" if "pore" in r["layout"] else "") + (" pin" if "pin" in r["layout"] else "")
        kinds[k] = kinds.get(k, 0) + 1
    scope = (f"{walks} layouts, {moves} checked moves; tiles {min(r['tiles'] for r in results)}.."
             f"{max(r['tiles'] for r in results)}; layouts by kind {kinds}; short walks {len(short)} {short[:3]}; walks on layouts with no allowed flip {frozen}")
    for gid, title, key in (("G42", "Pores, pins, rims, zones: invariants, class lists, energies after every move", "42"),
                            ("G43", "M7 laws after every move: ribbon balance, invariants, bound, hole height", "43")):
        gate = Gate(gid, title)
        bad = [r for r in results if r["n" + key]]
        examples = [v for r in bad for v in r["v" + key]][:6]
        gate.line("0 violations after every move", not bad,
                  f"{scope}; walks with violations {len(bad)}, violations {sum(r['n' + key] for r in results)}; e.g. {examples}")
        gate.line("harness: every walk made its moves", not short, f"{len(short)} short walks")
        if key == "43":
            gate.findings.append({"severity": "note", "text": "exact part of G43 = G18 lines pore29 and pin29 (open_plain, open_heat_bath, open_rf)"})
        for v in examples[:3]:
            gate.finding("S1" if ("energy" in v or "running" in v) else "S2", v)
        gate.close()
