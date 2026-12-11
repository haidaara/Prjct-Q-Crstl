"""The L3 histogram: tilings visited by the M4 sampler against the exact Boltzmann weights.

Stage L3 of the lab studio: "On a small patch, a histogram of visited tilings grows toward the
exact Boltzmann weights", and from the lab reviews: "The histogram test of L3 allows for
correlated samples, as in M4. Otherwise it flags a correct sampler."

The exact side is M4's (``src.sampler.exact.list_states``): every state that flips reach from
the start, with its energy, named up to a shift of the whole tiling (``state_key``). On the
11-tile cell that is 20 tilings, shown one bar each; on the 29-tile cell 13,888, shown as
energy levels. The probabilities are ``Listing.probabilities(beta)``.

The sampled side is the state after every sweep (N attempts), recorded by the lab session from
the moment of the last restart (open, a temperature change, a flip by hand, or the Restart
button): a chain started away from equilibrium needs a while to forget its start, so the
count shows how many sweeps it holds.

Correlated samples. Successive sweeps are not independent, so the plain Pearson chi-square of
the counts is too large by about the statistical inefficiency s = 2 tau_int (Newman and
Barkema Sec. 3.3; Landau and Binder Sec. 4.2.2). For every bar with an expected count of at
least 5 the inefficiency of its indicator series is measured with M4's blocking tool
(``errors.mean_with_error``: error from blocking over the naive error, squared), and the
chi-square is divided by the largest of them (never by less than 1). That is conservative
(the slowest bar sets it). The tool's "trusted" flag says whether the blocking plateau was
found; the record is called trusted when it was found for every bar with at least 100
expected sweeps (rare bars seldom show a clean plateau, and their s is still used). When it
is not, the panel says the correction is not yet reliable.
"""

from __future__ import annotations

import math

from ..lattice.shift import state_key
from ..sampler import errors
from ..sampler.exact import list_states

PER_STATE_LIMIT = 64          # up to this many states: one bar per tiling; above: per energy level


class StateHistogram:
    def __init__(self, listing):
        self.listing = listing
        self.per_state = len(listing) <= PER_STATE_LIMIT
        self.series = []          # listing index after every sweep since the restart
        self.unknown = 0          # sweeps that ended in a state not in the listing (never expected)
        self.since = 0            # attempt number of the restart
        self.reason = "opened"
        self.temperature = None

    @classmethod
    def for_state(cls, state, energy):
        return cls(list_states(state, energy))

    def restart(self, session, reason):
        self.series = []
        self.unknown = 0
        self.since = session.trials
        self.reason = reason
        self.temperature = session.temperature

    def record(self, state):
        i = self.listing.index.get(state_key(state))
        if i is None:
            self.unknown += 1
        else:
            self.series.append(i)

    def report(self, temperature):
        """Bars, exact weights and the chi-square, corrected for correlation."""
        L = self.listing
        beta = math.inf if temperature == 0 else 1.0 / temperature
        if beta == math.inf:
            e0 = min(L.energies)
            ground = [e == e0 for e in L.energies]
            k = sum(ground)
            p = [1.0 / k if g else 0.0 for g in ground]
        else:
            p = L.probabilities(beta)
        n = len(self.series)
        if self.per_state:
            labels = list(range(len(L)))
            cell_of = list(range(len(L)))
            expected_p = p
            energies = list(L.energies)
        else:
            levels = sorted(set(L.energies))
            where = {e: k for k, e in enumerate(levels)}
            labels = levels
            cell_of = [where[e] for e in L.energies]
            expected_p = [0.0] * len(levels)
            for i, v in enumerate(p):
                expected_p[cell_of[i]] += v
            energies = levels
        counts = [0] * len(labels)
        for i in self.series:
            counts[cell_of[i]] += 1
        bars = [{"label": labels[k], "E": energies[k], "count": counts[k], "p": expected_p[k]}
                for k in range(len(labels))]
        order = sorted(range(len(bars)), key=lambda k: (bars[k]["E"], -bars[k]["p"], k))
        out = {"per": "tiling" if self.per_state else "energy level", "states": len(L),
               "sweeps": n, "unknown": self.unknown, "since_attempt": self.since, "reason": self.reason,
               "T": temperature, "bars": [bars[k] for k in order]}
        if n < 2:
            return out
        chi2, dof, prob = errors.pooled_chi2(counts, [n * q for q in expected_p])
        worst, trusted, used, missing = 1.0, True, 0, 0
        for k in range(len(labels)):
            if n * expected_p[k] < 5 or not 0 < counts[k] < n:
                continue
            series = [1.0 if cell_of[i] == k else 0.0 for i in self.series]
            r = errors.mean_with_error(series)
            if r["naive"] > 0:
                worst = max(worst, (r["error"] / r["naive"]) ** 2)
                used += 1
            if n * expected_p[k] >= 100 and not r["trusted"]:
                trusted = False
            missing += not r["trusted"]
        corrected = chi2 / worst
        out.update({"chi2": chi2, "dof": dof, "p_value": prob, "inefficiency": worst,
                    "inefficiency_from": used, "trusted": trusted and used > 0, "no_plateau": missing,
                    "chi2_corrected": corrected,
                    "p_corrected": errors.chi2_probability(corrected, dof) if dof > 0 else None})
        return out


__all__ = ["PER_STATE_LIMIT", "StateHistogram"]
