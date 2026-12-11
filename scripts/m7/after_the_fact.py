"""M7, after the fact: one check made after the exit test was seen. Not part of the protocol.

Criterion 1.3 passed on both sizes, but with rank-test p values of 0.062 (521 tiles) and
0.044 (1,364 tiles) and medians that differ in opposite directions (117 against 125 sweeps,
409 against 346). Two such values are not likely by chance, so the comparison is repeated
with 1,000 new runs per sampler and size, seeds "m7/after/...". M6's sampler runs M6's own
function with only the seed changed.

  python scripts/m7/after_the_fact.py     ->  docs/m7/logs/after_the_fact.log
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m6.parts import conditions as m6_conditions  # noqa: E402
from scripts.m7 import common as C  # noqa: E402
from scripts.m7 import parts as P  # noqa: E402
from scripts.m7.exit_test import median_text, rank_p, times_of  # noqa: E402

RUNS = 1000


def main():
    lines = []

    def log(text=""):
        print(text, flush=True)
        lines.append(text)

    log("M7 after the fact: time to energy 2 when holding at beta 3.5, M6's sampler against M7's")
    for tiles, lay in ((521, "clean_521"), (1364, "clean")):
        base = m6_conditions("p3")[f"p3_hold_{tiles}_3.5"][0]
        old_specs = [dict(base, seed=f"m7/after/m6_hold_{tiles}/{k}") for k in range(RUNS)]
        new_specs = [{"layout": lay, "seed": f"m7/after/c_hold_{lay}/{k}",
                      "stages": [[P.HOLD_BETA, P.CAP * P.size(lay)]], "stop": 2} for k in range(RUNS)]
        old = C.run_condition(f"after_m6_hold_{tiles}", old_specs, runner=C.run_m6)
        new = C.run_condition(f"after_c_hold_{lay}", new_specs)
        (t_old, d_old), (t_new, d_new) = times_of(old), times_of(new)
        log(f"  {tiles} tiles, {RUNS} runs each: median M6's sampler {median_text(t_old, d_old)[0]} "
            f"(healed {int(d_old.sum())}), M7's sampler {median_text(t_new, d_new)[0]} (healed {int(d_new.sum())}); "
            f"means {t_old.mean():.1f}({t_old.std(ddof=1) / np.sqrt(RUNS):.1f}) and "
            f"{t_new.mean():.1f}({t_new.std(ddof=1) / np.sqrt(RUNS):.1f}); rank test p = {rank_p(t_old, t_new):.3f}")
    (C.LOGS / "after_the_fact.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
