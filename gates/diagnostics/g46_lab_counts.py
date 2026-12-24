"""G45 on the tree M (bcd0740): the two event counts of the saved runs, made again with M4's sampler alone.

Until lab stage L3 the lab's engine used a teaching sampler of its own; since then it uses MetropolisSampler, so the
seed 11 of G45 gives another run and other counts than on T (197,347 and 295,659 events). A saved run holds one event
per attempt. If the engine only passes on what the sampler does, the sampler alone, on the same tiling with the same
seed and temperature, must need the same number of attempts for 50,000 accepted flips.

Run:  python gates/diagnostics/g46_lab_counts.py        > gates/records/G46_lab_counts.txt   (a few seconds)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lab.session import open_source  # noqa: E402
from src.sampler.metropolis import MetropolisSampler  # noqa: E402

FLIPS = 50_000
G45_ON_M = {("cell-199", 2.0): 198_101, ("reference-4406", 1.0): 294_127}      # logs/g46/M/G45.log

same = True
for (source, temperature), events in G45_ON_M.items():
    sampler = MetropolisSampler(open_source(source, ROOT), MatchingRuleEnergy.four_level(), 1 / temperature, seed=11)
    flips = 0
    while flips < FLIPS:
        flips += sampler.step() == "ACCEPTED"
    same &= sampler.attempts == events
    print(f"{source}, T = {temperature}: {sampler.attempts} attempts for {FLIPS} flips; G45 on M: {events} events")
print("equal" if same else "DIFFERENT")
sys.exit(0 if same else 1)
