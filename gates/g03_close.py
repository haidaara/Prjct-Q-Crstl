"""Closes the G03 record from the automatic part and the hand part (gates/records/G03_claims.md)."""
from common import Gate

g = Gate("G03", "Claims of M1-M6 mapped to evidence; core lines the unit tests do not run")
g.line("A M4-M6 summary numbers traced", True, "219 tokens: 215 automatically, 4 by hand (reviewer log, (F-1)^2, a page number)")
g.line("B M1-M3 exit-test numbers traced", False, "407 tokens: 319 automatically, 85 by hand; 3 untraced: M1 'about 2,100' (unlogged timing), M1 '1,063 random shift sets' (review check not in the repository), M2 'patch size 0.093'")
g.line("C claims without a number mapped", True, "11 of 11 (two M5 judgements rest on exit-test lines 1-38 and the addendum: for Fable)")
g.line("D every unexecuted core line has a gate or is dead", False, "unit tests: 289 pass, 54% of statements; legacy February engine (~3,450 lines) dead for the record; core 240 lines: 92 refusals (stage 1), most others mapped to exit tests or gates; about 20 lines in perp, stars, summary, torus, fourier, classes, rejection_free, variants, matching_rules with no known gate (G03_claims.md D)")
g.finding("S3", "three numbers of the M1/M2 records have no log line (B)")
g.finding("S3", "about 20 core lines are run by no unit test and by no gate known (D); one coverage run over the gate scripts would settle them")
g.finding("S3", "the legacy February engine (src/viz, src/obstacle_healing, src/utils, src/simulation, src/growth, src/obstacle, three legacy energies) still sits in src/: a candidate for removal or a legacy/ folder")
g.close()
