"""M4: what the slowest mode of a small periodic cell is.

The exit test (part 4) finds that at low temperature the slowest mode of the exact table is odd
under the half turn and slows down as exp(2 beta). This script looks at it on the lowest
energy level: the states of lowest energy fall into sets joined by flips that cost nothing,
the half turn exchanges the sets, and the slowest mode has one sign on each set. Leaving a set
needs a flip that costs 2, which is the exp(2 beta).

Run:  python scripts/m4/slow_mode.py        (about 2 minutes)
Log:  docs/m4/logs/slow_mode.log
"""
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402
from exit_test import overlap, second_eigenvalue  # noqa: E402
from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.shift import half_turn, mean_index, state_key  # noqa: E402
from src.sampler.exact import list_states  # noqa: E402

ENERGY = MatchingRuleEnergy.four_level()
LINES = []


def line(text=""):
    print(text, flush=True)
    LINES.append(text)


def free_sets(listing, level):
    """Sets of the states at one energy level joined by flips that cost nothing."""
    members = [i for i, e in enumerate(listing.energies) if e == level]
    label = {}
    for start in members:
        if start in label:
            continue
        label[start] = start
        stack = [start]
        while stack:
            i = stack.pop()
            for j, delta in listing.moves[i]:
                if delta == 0 and j not in label:
                    label[j] = start
                    stack.append(j)
    sets = {}
    for i, root in label.items():
        sets.setdefault(root, []).append(i)
    return list(sets.values())


def main():
    for p, q in ((1, 1), (2, 1)):
        listing = list_states(make_approximant(p, q), ENERGY)
        states = [listing.state(i) for i in range(len(listing))]
        turned = [listing.index[state_key(half_turn(s))] for s in states]
        index = [mean_index(s) for s in states]
        lowest = min(listing.energies)
        sets = free_sets(listing, lowest)
        line(f"cell ({p},{q}): {listing.n_tiles} tiles, {len(listing)} states; lowest energy {lowest} has "
             f"{sum(len(s) for s in sets)} states in {len(sets)} sets joined by free flips, sizes "
             f"{sorted(len(s) for s in sets)}")
        where = {i: k for k, members in enumerate(sets) for i in members}
        images = {k: sorted({where[turned[i]] for i in members}) for k, members in enumerate(sets)}
        line(f"  the half turn sends set k to set: {images}")
        for beta in (1.0, 2.0, 3.0, 4.0):
            lam, mode = second_eigenvalue(listing, beta)
            relax = -1.0 / math.log(lam) / listing.n_vertices
            signs = [sorted(Counter(1 if mode[i] > 0 else -1 for i in members).items()) for members in sets]
            spread = [max(abs(mode[i]) for i in members) / min(abs(mode[i]) for i in members) for members in sets]
            sign_of_set = [1 if mode[members[0]] > 0 else -1 for members in sets]
            indicator = [0.0] * len(listing)
            for members, sgn in zip(sets, sign_of_set):
                for i in members:
                    indicator[i] = float(sgn)
            line(f"  beta {beta}: slowest mode {relax:9.2f} sweeps, times exp(-2 beta): {relax * math.exp(-2 * beta):.3f}; "
                 f"signs of the mode on the sets {signs}; largest/smallest size of the mode inside a set "
                 f"{max(spread):.3f}; correlation of the mode with the mean index "
                 f"{overlap(listing, beta, index, mode):+.3f}, with the set indicator "
                 f"{overlap(listing, beta, indicator, mode):+.3f}")
        by_set = [sorted(Counter(round(index[i], 4) for i in members).items()) for members in sets]
        line(f"  mean index of the lowest states, by set: {by_set}")
    out = ROOT / "docs/m4/logs/slow_mode.log"
    out.write_text("\n".join(LINES) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
