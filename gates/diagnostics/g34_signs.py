"""Records for G34 (gates thread, 23 December 2026, fixed before the repeat's numbers existed; not judged)

1. Do the signs of the anisotropy a(N) at beta 2 in the first round (-, +, -, open, - on 76, 199, 521, 1,364 and 3,571
   tiles) come again on the fresh seeds of the repeat? Prediction: yes on 76, 199, 521 and 3,571.
2. a on 3,571 tiles against zero, first round and repeat (Student, chains - 1 degrees of freedom).
Both rounds together are printed as the mean weighted by the number of chains.

  python gates/diagnostics/g34_signs.py        from gates/records/G34.json; appended to gates/records/logs/G34.log
"""
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import t as student

if __name__ == "__main__":
    record = json.loads((Path(__file__).resolve().parents[1] / "records" / "G34.json").read_text())
    for name in record["repeats"]:
        # a = [value, error, trusted, chains, flags]
        first, again = (record[part][name]["a"] for part in ("rows", "repeats"))
        both = [first[3] * first[0] + again[3] * again[0], math.hypot(first[3] * first[1], again[3] * again[1])]
        both = [x / (first[3] + again[3]) for x in both]
        text = []
        for value, error, chains in ((*first[:2], first[3]), (*again[:2], again[3]), (*both, first[3] + again[3])):
            z = value / error
            text.append(f"{value:+.5f}({error:.5f}), z {z:+.2f}, p {2 * student.sf(abs(z), chains - 1):.2g}")
        gap = (again[0] - first[0]) / math.hypot(first[1], again[1])
        print(f"{name}: first round {text[0]}; repeat {text[1]}; the sign {'comes again' if np.sign(first[0]) == np.sign(again[0]) else 'CHANGES'}; "
              f"repeat minus first z {gap:+.2f}; both {text[2]}")
