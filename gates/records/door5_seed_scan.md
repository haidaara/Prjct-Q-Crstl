# Door fix 5: every seed expression in `scripts/` that reaches a hashed stream

Made on 22 December 2026, before the fix. A hashed stream is one made by
`src.sampler.fast.stream_seed` or `src.sampler.streams.Stream`, that is, every sampler of
`src/sampler`. Question: can the seed be, or contain, a NumPy scalar?

| Where | Seed | Type of the parts | NumPy scalar? |
| --- | --- | --- | --- |
| `scripts/m4/exit_test.py` parts 5, 6, 8, 9 (`make_sampler`, `FlippablePickSampler`) | `SEED5 + 1000 + len(jobs)`, and `k` of `for k in range(...)` plus constants | int | no |
| `scripts/m4/exit_test.py` part 11 (`task_law`) | `seed * 1_000_000 + r`, r of `range(replicas)` | int | no |
| `scripts/m4/exit_test.py` part 10 | `1` | int | no |
| `scripts/m5/common.py` `run_chain`, called by `production.py`, `rerun_untrusted.py`, `addendum.py`, `zero_temperature.py` | `seed` of `range(CHAINS)`, `range(8, 16)`, `range(4)`, or 100 | int | no |
| `scripts/m5/exit_test.py` part 1 | `("m5-exit-1", tiles, beta, seed)`, from literal tuples and `range` | str, int, float, int | no |
| `scripts/m5/exit_test.py` part 2 | `("m5-exit-2", beta)`, `("m5-exit-2-quench", seed)` | str, float; str, int | no |
| `scripts/m5/error_tools.py` | `("m5-error-tools", seed)`, `("m5-error-tools", name, beta, quantity, n, seed)` from the literal list `FIXTURES`, literal lengths and `range` | str, int, float | no |
| `scripts/m5/ring_profile.py` | `("m5-rings", seed)`, seed of `range` | str, int | no |
| `scripts/m6/*` (`common.seeds`, `trap_anatomy.py`) | `f"m6/{part}/{condition}/{k}"` | str | no (a text, whatever went into it) |
| `scripts/m7/*` (`common.seeds`, `after_the_fact.py`, `figures.py`, `"probe"`) | `f"m7/..."` | str | no |

Not hashed, so outside the fix: `random.Random(seed)` in `scripts/m1`, `m2`, `m4/plateau_calibration.py`,
`model_choice`, `validation`, `src/lab/session.py`; `numpy.random.default_rng` in `survival.quantile_time`.

Result: no production run has a NumPy scalar in its seed. The fix moves no stream.
