"""G05. Every sampler is handed states that are not states of the model.

Pass line (fixed before the run): for each (sampler, bad state) the sampler's constructor
raises ValueError (OutsideModel is one), or the state could not be built at all (the core
refused it first). A sampler that is built on a bad state fails the line, whatever it does
afterwards. States that are valid for a sampler (a pore for the samplers that know pores)
are not in this gate.

Amendment 1 (22 December 2026, decided by the gates thread; the first record is kept in
gates/records/first-runs/G05-run1.json): a tiling without the index rule is a valid state of
the three Python samplers, whose energy forbids the moves out of the four levels. For the
lines "no index rule (unrestricted tiling)" -> MetropolisSampler, RejectionFreeSampler and
FlippablePickSampler the pass line becomes: refused with ValueError, or accepted with a finite
energy that equals its recount. The compiled samplers must still refuse. Only the five
lines of this state are rerun (gates/amend_22dec.py).
"""
import math
from fractions import Fraction

from common import Gate
from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.approximant import make_approximant
from src.lattice.state import TilingState
from src.sampler.fast import FastSampler
from src.sampler.fast.open import OpenSampler
from src.sampler.metropolis import MetropolisSampler
from src.sampler.rejection_free import RejectionFreeSampler
from src.sampler.variants import FlippablePickSampler

FOUR = MatchingRuleEnergy.four_level()
SAMPLERS = {
    "MetropolisSampler": lambda s: MetropolisSampler(s, FOUR, 1.0, seed="G05"),
    "RejectionFreeSampler": lambda s: RejectionFreeSampler(s, FOUR, 1.0, seed="G05"),
    "FlippablePickSampler": lambda s: FlippablePickSampler(s, FOUR, 1.0, seed="G05"),
    "FastSampler": lambda s: FastSampler(s, 1.0, seed="G05"),
    "OpenSampler": lambda s: OpenSampler(s, 1.0, seed="G05"),
}


def rebuilt(faces, like, **changes):
    args = dict(periods=like.periods, index_offset=like.index_offset, four_level=True)
    args.update(changes)
    return TilingState(faces, **args)


UNRESTRICTED = "no index rule (unrestricted tiling)"
VALID_FOR = {(UNRESTRICTED, n) for n in ("MetropolisSampler", "RejectionFreeSampler", "FlippablePickSampler")}


def bad_states():
    good = make_approximant(3, 2)
    faces = [good.face(t) for t in range(good.n_tiles)]
    out = {}
    out["overlapping cell (P < Q)"] = lambda: make_approximant(1, 2)
    out["overlapping cell (Q < 0)"] = lambda: make_approximant(5, -2)
    out["index offset +1 (levels 2..5)"] = lambda: rebuilt(faces, good, index_offset=1)
    out["index offset -1 (levels 0..3)"] = lambda: rebuilt(faces, good, index_offset=-1)
    out["empty periodic state"] = lambda: rebuilt([], good)
    out["empty open state"] = lambda: TilingState([], four_level=True)

    def doubled():
        return rebuilt(faces + [faces[0]], good)
    out["one face used twice"] = doubled

    def lifted():                       # one tile raised by (1,1,1,1,1): same place, other lift
        base, i, j = faces[5]
        return rebuilt(faces[:5] + [(tuple(x + 1 for x in base), i, j)] + faces[6:], good)
    out["one tile on another lift"] = lifted

    def displaced():                    # one tile moved one step: a gap and an overlap
        base, i, j = faces[7]
        k = next(f for f in range(5) if f not in (i, j))
        moved = list(base)
        moved[k] += 1
        return rebuilt(faces[:7] + [(tuple(moved), i, j)] + faces[8:], good)
    out["one tile displaced by a step"] = displaced

    def corner_overlap():               # two open tiles that overlap at a shared corner
        zero = (0, 0, 0, 0, 0)
        return TilingState([(zero, 0, 1), (zero, 0, 2)], index_offset=2, four_level=True)
    out["two tiles overlapping at a corner"] = corner_overlap

    def wrong_periods():                # the faces of the 76-tile cell with the periods of the 29-tile cell
        small = make_approximant(2, 1)
        return rebuilt(faces, small)
    out["faces of one cell with the periods of another"] = wrong_periods

    def not_four_level():
        s = make_approximant(3, 2, four_level=False)
        return s
    out[UNRESTRICTED] = not_four_level
    return out


def judge(gate, kind, make):
    try:
        state = make()
    except ValueError as error:
        gate.line(f"{kind}", True, f"refused by the core: {str(error)[:70]}")
        return
    except Exception as error:
        gate.line(f"{kind}", False, f"core raised {type(error).__name__}: {str(error)[:70]}")
        gate.finding("S2", f"Building '{kind}' raises {type(error).__name__} instead of a named refusal.")
        return
    for name, build in SAMPLERS.items():
        try:
            sampler = build(state)
        except ValueError as error:
            gate.line(f"{kind} -> {name}", True, f"refused: {str(error)[:60]}")
        except Exception as error:
            gate.line(f"{kind} -> {name}", False, f"{type(error).__name__}: {str(error)[:60]}")
            gate.finding("S2", f"{name} on '{kind}' raises {type(error).__name__}, not a named refusal.")
        else:
            if (kind, name) in VALID_FOR:          # amendment 1
                energy = sampler.energy
                try:
                    sampler.verify()
                    sound = "equals its recount"
                except Exception as error:
                    sound = f"verify() raised {type(error).__name__}: {str(error)[:60]}"
                good = math.isfinite(energy) and sound == "equals its recount"
                gate.line(f"{kind} -> {name}", good, f"accepted (valid state), energy {energy}, {sound} (amendment 1)")
                if not good:
                    gate.finding("S2", f"{name} accepts '{kind}' with an unsound energy: {energy}, {sound}")
                continue
            gate.line(f"{kind} -> {name}", False, f"ACCEPTED, energy {getattr(sampler, 'energy', '?')}")
            gate.finding("S2", f"{name} accepts '{kind}' and would run on it.")


if __name__ == "__main__":
    gate = Gate("G05", "Samplers refuse states outside the model")
    for kind, make in bad_states().items():
        judge(gate, kind, make)
    gate.close()
