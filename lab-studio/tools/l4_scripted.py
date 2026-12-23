"""The scripted side of the L4 acceptance test: one annealing run made with M6's functions only.

Stage L4's acceptance test (master plan, lab stages table): "a scripted run and the same run
driven from the lab give identical results for the same seed". This script makes the run
that ``check-l4.cjs`` then drives by hand from the console page (start a run, add presets,
brush a disc, play at changing speeds, pause, step, run to the end). It does not import the
console (src/lab/console.py): only M1 (the cell), M5 (the compiled sampler) and M6
(``make_sampler``, ``disc_zone``, ``schedules``, ``anneal``, ``WindowCounter``).

    python lab-studio/tools/l4_scripted.py --cell 199 --seed 11 --centre-slot 40 > out.json

Run: disc damage (share 0.3 of the vertices round a vertex slot, infinite temperature, rest at
beta 4, 20 sweeps), then beta rising linearly from 1 to 4 in 7 steps over 700 sweeps, then a
quench of 100 sweeps. Readings every sweep. The healing time is M6's first passage to energy
2, counted from the end of the damage.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.annealing import schedules as S  # noqa: E402
from src.annealing.runner import WindowCounter, anneal, disc_zone, make_sampler  # noqa: E402
from src.lattice.approximant import fibonacci_cell, make_approximant  # noqa: E402

K_OF_CELL = {11: 2, 29: 3, 76: 4, 199: 5, 521: 6, 1364: 7}


def state_hash(s):
    h = hashlib.sha256()
    for a in (s.nb, s.coord, s.idx, s.pick, s.accept, s._counts):
        h.update(np.ascontiguousarray(a).tobytes())
    h.update(str((s.attempts, s.energy)).encode())
    return h.hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cell", type=int, default=199)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--centre-slot", type=int, required=True)
    ap.add_argument("--fraction", type=float, default=0.3)
    a = ap.parse_args()
    sampler = make_sampler(make_approximant(*fibonacci_cell(K_OF_CELL[a.cell])), a.seed)
    n = sampler.n
    counter = WindowCounter(sampler)

    def observe(s):
        return [int(s.attempts), int(s.energy), round(float(s.width()), 12), int(counter.outside(s)),
                round(float(s.mean_index()), 12), int(s.counts["ACCEPTED"])]

    zone = disc_zone(sampler, a.fraction, centre_slot=a.centre_slot)
    damage = S.damage(0.0, 20, beta_rest=4.0)
    rest = S.linear_beta(1, 4, 7, 700).then(S.quench(100))
    first = anneal(sampler, damage, target=None, zone=zone,
                   readings=list(range(0, damage.sweeps * n + 1, n)), observe=observe)
    healing_from = sampler.attempts
    second = anneal(sampler, rest, readings=list(range(n, rest.sweeps * n + 1, n)), observe=observe)
    out = {"cell": a.cell, "seed": a.seed, "centre_slot": a.centre_slot, "zone_size": int(zone.sum()),
           "readings": first["observed"] + second["observed"],
           "passage": None if second["first_passage"] is None else
           {"from": healing_from, "at": healing_from + second["first_passage"], "moves": second["first_passage_moves"]},
           "final": {"attempt": int(sampler.attempts), "energy": int(sampler.energy), "hash": state_hash(sampler)},
           "stage_energies": first["stage_energy"] + second["stage_energy"]}
    json.dump(out, sys.stdout)


if __name__ == "__main__":
    main()
