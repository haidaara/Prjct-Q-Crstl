"""The retired December energy behind the interface of the M3 energy.

Kept for one purpose: to reproduce the numbers of the Zenodo v1 record and to compare old and
new runs on the M2 measures. It is not a matching-rule energy and is not used by any new run.

The old model (``widom_inspired_energy.WidomInspiredEnergy``) works on the legacy dictionary.
``LegacyEnergy.total`` converts the state with ``json_io.to_legacy`` and calls it. With the
parameters of the stored reference (phason term on, everything else default; see
data/sample_example/energy/energy_model_parameters.json) the 4,406-tile reference gives
705.18727857, the value recorded in M0.
"""

from ..lattice.json_io import to_legacy
from ..lattice.state import FlipStatus


class LegacyEnergy:
    name = "legacy (Widom-inspired, December 2026 baseline; retired)"
    convention = "per-tile energies of the old model, pore tiles left out"

    def __init__(self, parameters=None):
        from .widom_inspired_energy import EnergyParameters, WidomInspiredEnergy

        self.model = WidomInspiredEnergy(parameters or EnergyParameters(phason_enabled=True))

    def total(self, state):
        return self.model.compute_total_energy(to_legacy(state))

    def flip_delta(self, state, c):
        """Difference of two full recounts on a copy (slow: seconds on the reference).

        Returns None when the flip is not carried out.
        """
        trial = state.copy()
        status, _ = trial.flip(c)
        if status is not FlipStatus.DONE:
            return None
        return self.total(trial) - self.total(state)
