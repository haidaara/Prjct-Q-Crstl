# Note on the four Monte Carlo replays (added in M0, 10 December 2026)

`mc-replay.js`, `mc-cooling.js`, `mc-pores.js` and `mc-pins.js` are **recordings of the old model**:
the energy is the project's "Widom-inspired" Hamiltonian (class penalty, surface, neighbour/angle terms and
the discrete phason term of `src/energy/`), recorded on 24 November 2026 with `tools/record_mc.py`
(24 iterations each, seed 123, T = 0.8 unless the cooling schedule is used).

That energy has no matching rules, so the perfect Penrose tiling is not its ground state (see the master plan,
milestones M3 and M5). The replays show how the old engine proposes, scores and accepts flips; they are not
evidence about the physics of the matching-rule model that the plan builds next.

`learning-studio/library/simulation-audit.html` also records that after the November lattice-label repair the
first decision of each replay changes (for example +3.028616, rejected, becomes +0.058541, accepted), so the
replays document the engine *before* that repair. The studio files themselves were committed unchanged.

The old engine was removed from `main` on 25 December 2026. The replays play as before; to record them again use
the tag `m0-december-baseline` (see `tools/README.md`).
