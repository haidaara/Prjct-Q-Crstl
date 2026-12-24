"""Closes the G03 record from the automatic part and the hand part (gates/records/G03_claims.md)."""
from common import Gate

g = Gate("G03", "Claims of M1-M6 mapped to evidence; core lines the unit tests do not run")
g.line("A M4-M6 summary numbers traced", True, "219 tokens: 215 automatically, 4 by hand (reviewer log, (F-1)^2, a page number)")
g.line("B M1-M3 exit-test numbers traced", True, "434 tokens: 335 automatically, 96 by hand (11 of them new with the M2 amendment, G46), 3 by gates/g03_trace_three.py (logs/G03_trace_three.log, 22 December)")
g.line("C claims without a number mapped", True, "11 of 11 (two M5 judgements rest on exit-test lines 1-38 and the addendum: for Fable)")
g.line("D every unexecuted core line has a gate or is dead", False, "unit tests: 477 pass, 56% of statements; legacy February engine (~3,450 lines) dead for the record; core 219 lines (240 before the door fixes): 96 refusals (stage 1), most others mapped to exit tests or gates; about 20 lines in perp, stars, summary, torus, fourier, classes, rejection_free, variants, matching_rules with no known gate (G03_claims.md D)")
g.finding("S3", "about 20 core lines are run by no unit test and by no gate known (D); one coverage run over the gate scripts would settle them")
g.finding("S3", "the legacy February engine (src/viz, src/obstacle_healing, src/utils, src/simulation, src/growth, src/obstacle, three legacy energies) still sits in src/: a candidate for removal or a legacy/ folder")
g.close()
