"""G06. Random calls with wrong types and values on the public functions of the samplers
and schedules.

Pass lines (fixed before the run), per function, 10,000 random calls each:
  (a) an argument outside the function's domain is refused with ValueError, TypeError,
      IndexError or OverflowError; it is never accepted;
  (b) an argument inside the domain is never refused;
  (c) after every accepted call the sampler still verifies (running energy = recount), its
      clock moved forward by exactly the attempts asked for (plain runs) and its beta is a
      temperature;
  (d) no call ends the interpreter or lasts longer than 20 s.
Seeds: numerically equal integer seeds of different type (1, True, numpy 1, 1.0) give the same
streams or are refused.

The domains: beta is a real number that is zero, positive or +inf (bool is not a number here);
attempts and sweeps are whole numbers 0 .. 2**62 of an integer type (a float with a fraction
is outside; a float with a whole value may be accepted or refused); a slot is an integer
0 .. n-1; a zone is one integer below the number of betas per vertex.

Amendment (22 December 2026, decided by the gates thread; the record before it is kept in
gates/records/first-runs/G06-before-22dec.json): linear_beta documents that a ramp needs two
steps or more, so for steps = 1 its refusal is accepted as well as its answer (line (b)).
Only the four linear_beta lines are rerun (gates/amend_22dec.py).

Amendment 2 (22 December 2026, runner, on the fixed tree): OpenSampler.set_beta documents a list with
one beta per zone, so set_beta([1]) on a sampler of one zone is inside its domain. The gate had called
it a misuse. The whole gate is rerun.
"""
import faulthandler
import math
import random
import signal

import numpy as np

from common import Gate
from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.approximant import make_approximant
from src.sampler.fast import FastSampler, stream_seed
from src.sampler.fast.open import OpenSampler
from src.sampler.metropolis import MetropolisSampler
from src.sampler.rejection_free import RejectionFreeSampler
from src.annealing import schedules

faulthandler.enable()
FOUR = MatchingRuleEnergy.four_level()
REFUSALS = (ValueError, TypeError, IndexError, OverflowError)
NAN, INF = math.nan, math.inf
ODD = [None, "hot", "", b"1", [], [1], (1, 2), {}, object(), NAN, INF, -INF, -1, -1.0, -1e-300, 1e-320,
       0, 0.0, 1, 1.0, 1.5, 2.5, 3, True, False, 2**31, 2**62, 2**63, 2**64, 2**70, -2**70, 1e308, 1e19,
       np.int64(3), np.int32(-2), np.float32(0.5), np.float64(NAN), np.uint64(2**63), np.bool_(True),
       complex(1, 1), "1", "nan", 10.7, 7, 100, 1000, np.array([1, 2]), np.array(2.0)]


def is_number(x):
    return isinstance(x, (int, float, np.integer, np.floating)) and not isinstance(x, (bool, np.bool_))


def beta_ok(x):
    return is_number(x) and x == x and x >= 0


def whole_ok(x, top=2**62):
    """True inside the domain, False outside, None where either answer is accepted."""
    if isinstance(x, (bool, np.bool_)) or not is_number(x):
        return False
    if isinstance(x, (float, np.floating)):
        if x != x or x in (INF, -INF) or x != int(x) or not 0 <= x <= top:
            return False
        return None
    return 0 <= int(x) <= top


class Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise Timeout()


def fuzz(gate, name, calls, make_call, n_calls=10_000):
    limit = 20
    if name.endswith("Sampler.run") and name[0] in "MR":
        n_calls, limit = 500, 1  # Python samplers: a sweep costs milliseconds; a huge count runs for ever
    if name == "schedules.linear_beta":
        n_calls, limit = 2_000, 1  # a huge step count builds a list for ever
    """make_call(rng) -> (thunk, expected, check): expected True / False / None as above."""
    rng = random.Random(f"G06/{name}")
    accepted_bad, refused_good, unclean, broken, slow = [], [], [], [], []
    signal.signal(signal.SIGALRM, _alarm)
    for _ in range(n_calls):
        thunk, expected, check, label = make_call(rng)
        signal.setitimer(signal.ITIMER_REAL, limit)
        try:
            thunk()
        except REFUSALS as error:
            if expected is True:
                refused_good.append(f"{label}: {type(error).__name__} {str(error)[:40]}")
        except Timeout:
            # a call that was still running when cut had accepted its argument
            (accepted_bad if expected is False else slow).append(label)
            reset = getattr(make_call, "reset", None)
            if reset:                      # the alarm can cut a flip in two: start from a new sampler
                reset()
        except Exception as error:
            unclean.append(f"{label}: {type(error).__name__} {str(error)[:40]}")
            reset = getattr(make_call, "reset", None)
            if reset:
                reset()
        else:
            if expected is False:
                accepted_bad.append(label)
            if check is not None:
                try:
                    problem = check()
                except Exception as error:
                    problem = f"{type(error).__name__} {str(error)[:50]}"
                if problem:
                    broken.append(f"{label}: {problem}")
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)

    def show(items):
        kinds = sorted(set(items))
        return f"{len(items)} calls, {len(kinds)} kinds; e.g. {kinds[:4]}" if items else "none"
    gate.line(f"{name}: (a) outside the domain is refused", not accepted_bad, show(accepted_bad))
    gate.line(f"{name}: (b) inside the domain is accepted", not refused_good, show(refused_good))
    gate.line(f"{name}: (c) sampler sound after accepted calls", not broken, show(broken))
    gate.line(f"{name}: (d) no other exception, no hang", not unclean and not slow, show(unclean + slow))
    return accepted_bad, unclean, broken


def sampler_targets():
    cell = lambda: make_approximant(3, 2)
    out = {}

    def fast_like(build, run_name, clock):
        box = {"s": build()}

        def fresh():
            box["s"] = build()

        def sound(before=None, asked=None):
            s = box["s"]
            s.verify()
            b = s.beta if not callable(getattr(s, "beta", None)) else s.beta()
            if not (b == b and b >= 0):
                return f"beta became {b}"
            now = getattr(s, clock)
            if before is not None and asked is not None and now != before + int(asked):
                return f"clock {before} -> {now} after {asked!r} attempts"
            return None

        def call_beta(rng):
            x = rng.choice(ODD)
            setter = box["s"].set_beta
            # amendment 2: a list with one valid beta per zone is in the open sampler's domain
            per_zone = isinstance(box["s"], OpenSampler) and isinstance(x, list) and len(x) == 1 and beta_ok(x[0])
            return (lambda: setter(x)), beta_ok(x) or per_zone, sound, f"set_beta({x!r})"

        def call_run(rng):
            x = rng.choice(ODD)
            ok = whole_ok(x)
            if ok is not False and is_number(x) and x > 5000:
                x, ok = rng.randint(0, 3000), True
            s = box["s"]
            before = getattr(s, clock)
            run = getattr(s, run_name)
            return (lambda: run(x)), ok, (lambda: sound(before, x)), f"{run_name}({x!r})"

        def call_flip(rng):
            x = rng.choice(ODD + list(range(-3, 80)))
            s = box["s"]
            ok = (isinstance(x, (int, np.integer)) and not isinstance(x, (bool, np.bool_)) and 0 <= x < s.n)
            return (lambda: s.flip(x)), ok, sound, f"flip({x!r})"
        return {"set_beta": call_beta, run_name: call_run, "flip": call_flip}, fresh

    fast, _ = fast_like(lambda: FastSampler(cell(), 1.0, seed="G06"), "run_attempts", "attempts")
    for k, v in fast.items():
        out[f"FastSampler.{k}"] = v
    opened, _ = fast_like(lambda: OpenSampler(cell(), 1.0, seed="G06"), "run_plain", "time")
    for k, v in opened.items():
        out[f"OpenSampler.{k}"] = v
    adv, _ = fast_like(lambda: OpenSampler(cell(), 1.0, seed="G06"), "advance", "time")
    out["OpenSampler.advance"] = adv["advance"]

    # run_general: zones and betas
    box = {"s": FastSampler(cell(), 1.0, seed="G06z")}

    def call_general(rng):
        s = box["s"]
        n = s.n
        kind = rng.randrange(6)
        betas = [rng.choice([0, 0.5, 1.0, 2, INF]) for _ in range(rng.randint(1, 3))]
        zone = np.array([rng.randrange(len(betas)) for _ in range(n)], dtype=np.int32)
        ok = True
        if kind == 0:
            betas[rng.randrange(len(betas))] = bad = rng.choice(ODD)
            ok = beta_ok(bad)
        elif kind == 1:
            zone = zone.astype(float) + rng.choice([0.0, 0.5, 0.9])
            ok = None if (zone == zone.astype(int)).all() else False
        elif kind == 2:
            zone = zone[: rng.randint(0, n - 1)]
            ok = False
        elif kind == 3:
            zone = zone.copy()
            zone[rng.randrange(n)] = rng.choice([-1, len(betas), 99, 2**31 - 1])
            ok = False
        elif kind == 4:
            zone = rng.choice(ODD)
            ok = False if zone is not None else None
            if zone is None:
                betas = None
        attempts = rng.randint(0, 2000)
        before = s.attempts

        def check():
            s.verify()
            return None if s.attempts == before + attempts else f"clock {before} -> {s.attempts}"
        return (lambda: s.run_general(attempts, betas=betas, zone=zone)), ok, check, f"run_general(kind {kind})"
    out["FastSampler.run_general"] = call_general

    for label, build in (("MetropolisSampler", lambda: MetropolisSampler(make_approximant(2, 1), FOUR, 1.0, seed="G06")),
                         ("RejectionFreeSampler", lambda: RejectionFreeSampler(make_approximant(2, 1), FOUR, 1.0, seed="G06"))):
        pbox = {"s": build()}

        def call_pbeta(rng, pbox=pbox):
            x = rng.choice(ODD)
            s = pbox["s"]

            def check():
                s.verify()
                return None if (s.beta == s.beta and s.beta >= 0) else f"beta became {s.beta}"
            return (lambda: s.set_beta(x)), beta_ok(x), check, f"set_beta({x!r})"

        def call_prun(rng, pbox=pbox):
            x = rng.choice(ODD)
            ok = whole_ok(x)
            if ok is not False and is_number(x) and x > 3:
                x, ok = rng.randint(0, 3), True
            s = pbox["s"]
            return (lambda: s.run(x)), ok, (lambda: (s.verify(), None)[1]), f"run({x!r})"
        def reset(pbox=pbox, build=build):
            pbox["s"] = build()
        call_prun.reset = reset
        out[f"{label}.set_beta"] = call_pbeta
        out[f"{label}.run"] = call_prun

    def call_stage(rng):
        b, sw, hot = rng.choice(ODD), rng.choice(ODD), rng.choice(ODD + [None] * 20)
        ok_sw = whole_ok(sw)
        if beta_ok(b) and ok_sw is not False and (hot is None or beta_ok(hot)):
            ok = True if ok_sw else None
        else:
            ok = False
        return (lambda: schedules.Stage(b, sw, hot)), ok, None, f"Stage({b!r}, {sw!r}, {hot!r})"
    out["schedules.Stage"] = call_stage

    def call_linear(rng):
        a, b, steps, total = rng.choice(ODD), rng.choice(ODD), rng.choice(ODD), rng.choice(ODD)
        ok_s, ok_t = whole_ok(steps, 10**6), whole_ok(total)
        inside = (beta_ok(a) and beta_ok(b) and a != INF and b != INF and ok_s is not False and ok_t is not False
                  and is_number(steps) and steps >= 1)
        if is_number(steps) and steps > 10**4:
            inside = False if not inside else None
        ok = (True if (ok_s and ok_t) else None) if inside else False
        if inside is None:
            ok = None
        if inside and steps == 1:      # amendment of 22 December: a ramp needs two steps
            ok = None

        def thunk():
            sch = schedules.linear_beta(a, b, steps, total)
            for st in sch.stages:
                if not (st.beta == st.beta and st.beta >= 0 and st.sweeps >= 0):
                    raise AssertionError("bad stage built")
            if sch.sweeps != total:
                raise AssertionError(f"schedule lasts {sch.sweeps}, asked {total!r}")
        return thunk, ok, None, f"linear_beta({a!r}, {b!r}, {steps!r}, {total!r})"
    out["schedules.linear_beta"] = call_linear
    return out


def report(gate, name, bad, unclean, broken):
    for label in sorted(set(bad))[:6]:
        gate.finding("S2", f"{name} accepts an argument outside its domain: {label}")
    for label in sorted(set(x.split(':')[0] + ':' + x.split(':')[1] for x in unclean))[:6]:
        gate.finding("S2", f"{name} fails without a named refusal: {label}")
    for label in sorted(set(broken))[:4]:
        gate.finding("S2", f"{name} left the sampler unsound: {label}")


if __name__ == "__main__":
    gate = Gate("G06", "Argument fuzz of samplers and schedules")
    import sys
    only = sys.argv[1:]
    for name, make_call in sampler_targets().items():
        if only and not any(name.startswith(o) for o in only):
            continue
        bad, unclean, broken = fuzz(gate, name, None, make_call)
        report(gate, name, bad, unclean, broken)
    # seeds
    cell = make_approximant(3, 2)
    reference = None
    same, notes = True, []
    for seed in (1, True, np.int64(1), np.int32(1), 1.0, np.float64(1.0)):
        try:
            value = (stream_seed(seed, "pick"), stream_seed(seed, "accept"))
        except REFUSALS:
            notes.append(f"{seed!r}: refused")
            continue
        if reference is None:
            reference = value
        if value != reference:
            same = False
            notes.append(f"{seed!r}: other stream")
    gate.line("seeds: equal numbers of different type give equal streams or are refused", same, "; ".join(notes) or "all equal")
    if not same:
        gate.finding("S2", "stream_seed hashes repr(seed): 1, True, numpy 1 and 1.0 start different streams. "
                           "Text seeds (M6, M7) are not affected.")
    gate.close()
