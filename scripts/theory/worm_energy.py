"""Low-temperature energy from independent worms (docs/theory/worm-energy.md).

A worm is a chain of hexagons along one ribbon in which neighbours share a rung. By the
two-edge rule a flip of one hexagon turns over the two rungs at its ends, so a worm of h
hexagons is a chain of h two-state units with h + 1 links, a wall (mismatch) on a link
costing 1, and an even number of walls. Its mean energy at x = exp(-beta) is

    E_h(x) = x (h + 1) [(1 + x)^h - (1 - x)^h] / [(1 + x)^(h+1) + (1 - x)^(h+1)].

The script lists the worms of the ideal tiling of four cells, adds E_h over them as if they
did not disturb each other, and sets the result beside the Monte Carlo energies of M5 and
the fit of Tang and Jaric (their Eq. 6.11). It also adds the infinite series for the
Penrose tiling: worms of h_k = F_(k+3) - 2 hexagons (1, 3, 6, 11, 19, ...), 2 tau^(-2k-4)
of them per tile.

Run:  python scripts/theory/worm_energy.py     (seconds; log docs/theory/logs/worm_energy.log)
"""
import collections
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.state import FlipStatus  # noqa: E402

ENERGY = MatchingRuleEnergy.four_level()
TAU = (1 + math.sqrt(5)) / 2

# Thermal mismatches N e - 2 measured in M5: docs/m5/logs/low_temperature.log, and for the
# 9,349-tile cell docs/m5/addendum-9349.md (N e - 2 from e = 0.024842, 0.011618, 0.005159).
MEASURED = {
    521: {2.0: 22.6, 2.5: 10.1, 3.0: 4.1, 3.5: 1.6, 4.0: 0.6},
    1364: {2.0: 64.6, 2.5: 30.6, 3.0: 13.0, 3.5: 5.2, 4.0: 2.0},
    3571: {1.0: 568.4, 1.5: 328.4, 2.0: 174.9, 2.5: 85.7, 3.0: 38.5, 3.5: 15.9},
    9349: {2.5: 230.2, 3.0: 106.6, 3.5: 46.2},
}


def worm_lengths(state):
    """Counter {h: number of worms of h hexagons} of a state, from its allowed flips: two
    hexagons belong to one worm when a rung that one flip turns over is turned over by the
    other too."""
    partner = collections.defaultdict(list)
    for vertex in list(state.slot_vert):
        status, _ = state.flip_plan(vertex)
        if status is not FlipStatus.DONE:
            continue
        cost = ENERGY.flip_cost(state, vertex)
        if cost.delta == math.inf:
            continue
        a, b = list(cost.created) + list(cost.healed)
        partner[a].append(b)
        partner[b].append(a)
    seen, lengths = set(), collections.Counter()
    for start in partner:
        if start in seen:
            continue
        stack, ends = [start], 0
        seen.add(start)
        while stack:
            rung = stack.pop()
            ends += len(partner[rung])
            for other in partner[rung]:
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
        lengths[ends // 2] += 1
    return lengths


def chain_energy(h, x):
    ratio = ((1 - x) / (1 + x)) ** h
    return x * (h + 1) * (1 - ratio) / ((1 + x) + (1 - x) * ratio)


def tang_jaric(beta):
    return (2 * beta - 1.3838) * math.exp(-2 * beta) + (2 * beta + 2.1820) * math.exp(-4 * beta)


def infinite_series(beta, levels=60):
    fib = [1, 1]
    while len(fib) < levels + 4:
        fib.append(fib[-1] + fib[-2])
    x = math.exp(-beta)
    return sum(2 * TAU ** (-2 * k - 4) * chain_energy(fib[k + 2] - 2, x) for k in range(1, levels))


def main():
    lines = []

    def log(text=""):
        print(text, flush=True)
        lines.append(text)

    log("Energy from independent worms (scripts/theory/worm_energy.py)")
    for p, q in ((8, 5), (13, 8), (21, 13), (34, 21)):
        state = make_approximant(p, q)
        n = state.n_tiles
        lengths = worm_lengths(state)
        log(f"\n{n} tiles: worms (hexagons: number) {dict(sorted(lengths.items()))}")
        for beta, measured in sorted(MEASURED[n].items()):
            x = math.exp(-beta)
            model = sum(count * chain_energy(h, x) for h, count in lengths.items())
            log(f"   beta {beta}: worms give {model:8.2f} thermal mismatches, Monte Carlo {measured:7.1f}, "
                f"ratio {model / measured:.3f}")
    log("\nInfinite Penrose tiling: sum over worm levels, per tile")
    slope = 2 * TAU ** 2 / (5 * math.log(TAU))
    log(f"   leading term: {slope:.4f} beta exp(-2 beta)   [2 tau^2 / (5 ln tau)]")
    for beta in (2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 8.0, 10.0):
        e = infinite_series(beta)
        log(f"   beta {beta:4.1f}: e = {e:.3e}; e exp(2 beta) = {e * math.exp(2 * beta):7.3f} "
            f"= {slope:.3f} beta {e * math.exp(2 * beta) - slope * beta:+.3f}; "
            f"fit of Tang and Jaric {tang_jaric(beta):.3e}, ratio {e / tang_jaric(beta):.3f}")
    out = ROOT / "docs" / "theory" / "logs"
    out.mkdir(parents=True, exist_ok=True)
    (out / "worm_energy.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
