# Door fixes: the batch of misuse fixes in core

Written by the gates thread (Fable 5.2), 22 December 2026. For the Opus 5.6 runner.
All of these are class S2 (a wrong call is accepted in silence) or S3. None changes what a
correct call does, and the batch must prove that: after it, the G08 state hashes and the G38
reruns are equal to the bit, and all unit tests pass. One commit per numbered item, authored
haidaara, with a unit test in the same commit that fails without the fix. Refusals are
`ValueError` (wrong value) or `TypeError` (wrong type) with a sentence that names the argument.
Send the diff to the gates thread before the reruns.

1. `make_approximant`, `approximant_faces`: run the edge-to-edge check on the result and refuse
   a cell whose tiles overlap (G04: every P < Q and negative entries). Refuse non-integers.
2. Samplers at the door (`MetropolisSampler`, `RejectionFreeSampler`, the flippable-pick variant,
   `FastSampler`): refuse a state that fails `full_check`, an empty state, and two tiles in one
   corner sector (G05). `OpenSampler` already does.
3. `validate_import`: refuse tiles that overlap at a shared corner without a shared edge
   (Independent review M1 F1), and `from_native`: refuse vertex indices outside 1..4 when the
   four-level rule is on (G09). Missing keys in a state file or a checkpoint give a `ValueError`
   that names the key, never a bare `KeyError`; a Metropolis checkpoint without counts or the
   thermal block is refused at restore.
4. Arguments (G06): beta must be a real number (int or float, not bool, str, bytes or array),
   finite or +inf where the sampler allows it, and not negative. Attempt, sweep and step counts
   must be integers (an integer-valued float is refused too), not bool, >= 0 and below 2^62.
   Slots in `flip` must be integers. Zone numbers in `run_general` and `OpenSampler` must be
   integers. `schedules.Stage` and `linear_beta` refuse fractional sweep counts (10.7 is not cut
   to 10) and sizes above 2^62.
5. Seeds: `stream_seed` and `streams._seed_integer` accept `str`, `int`, and tuples built from
   `str`, `int` and `float` (M5 seeds are tuples that hold beta as a float; their hash must not
   change, so every stored run keeps its stream). Refused: `bool`, a bare `float`, and NumPy
   scalars anywhere, also inside a tuple, because their `repr` differs between NumPy 1 and 2
   (`1` against `np.int64(1)`), which would change the stream with the NumPy version. Before
   the fix, list every seed expression in `scripts/` that can carry a NumPy scalar; if a
   production run has one, stop and send it to the gates thread (class S1 for reproduction).
6. Error tools: every public function of `src/sampler/errors.py` and `src/annealing/survival.py`
   refuses NaN and infinite input (today `kaplan_meier` and `quantile_time` hang on a NaN).
   `combine_runs` refuses an error <= 0. `wilson` refuses a non-integer or negative count and
   k > n. The survival tools refuse unequal lengths, empty input and negative times.
7. Chi-square tools: in `_pool`, a count > 0 in a cell of zero expectation is never merged into
   another cell: `pooled_chi2` and `grouped_chi2` return (inf, dof, 0.0). (Audit by the gates
   thread: every exit-test call has strictly positive expectations except possibly the law after
   the first stretch in M4's schedule test, so no recorded line changes; the rerun of the exit
   tests in G39 is the proof.)
8. Kernel build: the temporary file name must be unique per process and call (`tempfile.mkstemp`
   in the build folder, then `os.replace`), in `src/sampler/fast/__init__.py` and `open.py`.
   Today it uses `id(code)`, which is equal in forked workers (Opus runner, 22 Dec).
9. `OpenSampler.to_state` keeps pore tiles out in a way `full_check` accepts, or documents and
   tests the refusal; `OpenSampler` with two zones must not raise (G42 notes). The M5 chain
   store refuses or escapes a "/" in a seed (G10).
10. Rejection-free restore (G15): a restored run must follow the same path as the uninterrupted
    one. Store the class order in the checkpoint instead of rebuilding it. Old checkpoints
    without it restore as today, with a warning.
11. `window_outside_minimax` (G16): make the origin unique (the least in a fixed order among the
    minimax origins), so the measure is a function of the state. If any recorded number moves,
    stop and send it to the gates thread before going on: that would be class S1.
12. Unit tests for the three broken copies that survived G44: rejection-free wait one short,
    a tile in two obstacle shapes, the weaker lower bound.

Not in this batch: `Listing.probabilities` without 1/k on supercells (decision of the gates
thread pending), and the removal of the dead February engine (haidar's decision).
