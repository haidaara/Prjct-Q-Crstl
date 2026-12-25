# M9 result summary for the cross-checks

Milestone M9 of the master plan: a cold front that passes a pore or a pinned region in the four-level Penrose model (route 8a). Branch `claude/project-thread-lzgnc1`, on M8's branch.
Written for the reviews (References, Independent review) in the four parts asked for.

**Exit test: 63 of 63 lines pass on 1,440 production runs. One, 2.3, passes narrowly and holds only in the form set after the pilot** (0.715(0.038) against 0.60 +- 0.12; the first form, 0.55 +- 0.11, fails by the present rule). Log `docs/m9/logs/exit_test.log`.

Where things are: protocol and record `docs/m9/exit-test.md`; note with the lemma `docs/m9/research-note.md`; design `design.md`; plain lesson `lesson.md`; logs `logs/`; figures `figures/`. All runs, their first and last tilings and their checksums: project
folder `m9/store`. To rerun: `python scripts/m9/production.py` (about three hours on four cores, resumable), `exit_test.py`, `figures.py`, `dead_doors.py`, `beside_wang.py`, `after_the_fact.py`.

## Main numbers

One standard error over 40 hot starts in brackets. Cell of 9,349 tiles; densities belong to this cell, ratios may be carried further.

| Question | Answer |
|---|---|
| Mismatches a pore forces, per edge length of a wall cut from a hot tiling | 0.715(0.038), six sizes and shapes lie within 7% of their mean |
| The same, wall made at beta 2 | 5.7(0.5) times less |
| A wall that fits the ideal tiling, against no pore | 1.5(0.9) fewer; more than 1.3 additional ones are excluded |
| Unpaired mismatches at the end, other speeds and histories over the normal case | 0.996(0.003) to 1.002(0.004) |
| The same against long anneals without a front | 1.01(0.01) |
| Losses that go alone through a door, on ribbons that end at the pore: quench, v = 0.3, v = 0.03 | 0.036(0.001), 0.172(0.012), 0.338(0.016) |
| Excess left behind an open door over a shut one, after 1,000, 3,000, 10,000 sweeps | 0.91(0.04), 0.97(0.06), 0.94(0.08) |
| Share of the excess within 8 edge lengths of the wall | 0.64(0.04), 0.64(0.02), 0.64(0.02) for radius 3, 6, 10 |
| Mismatches where the two arms of the front meet, over beside it | 0.93(0.06) |

## 1. Physics

* A pore is not a sink. What an obstacle forces is fixed when its wall is made; neither the speed nor the shape of the front changes it.
* Mismatches near a pore leave mostly in pairs, also where a door is open. An open door makes the repair neither faster nor slower within the limits (0.78 to 1.05 at 1,000 sweeps, with three errors).
* No wake is found behind the pore, compared with the same front without a pore at the same place and time. The smallest that would have been seen is about a third of what is there anyway; with three errors an addition above a half at first, and above a third after 1,000 sweeps, is excluded. Looked at afterwards: at the same distance from the wall, 0 to 8, the scar is as strong ahead of the obstacle as behind it (record, Section 3.7).
* Obstacles that fit have fewer mismatches ahead and more right behind for the first 3,000 sweeps, none after 10,000; looked at afterwards, a lead, since their early readings are not secured.
* Beside Wang et al. (record, Section 3.11; looked at afterwards, decides nothing): the slow rise of order in the whole sample and the raised phason strain at the wall are found here too, the line of lower order where the arms meet is not: a drop of more than 0.8% would have been seen, theirs is about 27%. Grooves, orientational order and bond lengths a tile model cannot say.
* Not explained: pairs that stay. The best state found for a layout is on average 17.6(2.9) above the floor. That mixes pairs that the layout forces, which the floor cannot see, with pairs that no run removed; how much is which is not known. 79% of these pairs are on ribbons that miss the pore (looked at afterwards).

## 2. Computation

* `ArrivalSampler` reads the temperature of a flip from an arrival map of the front bent round the obstacle. Compared with exact probabilities on the 29-tile cell, and move for move with M7's and M8's samplers.
* Ten checks with their numbers and two whole tilings are stored in every run; a second program (gate G64) counts them again.
* Two machines: 120 of 120 hot starts byte for byte equal, 30 of 30 drawn runs equal in every field.
* Weak points: 40 independent hot starts; trial errors from four starts were far too small twice (5.3 and 7.1); the arrival table rounds the meeting line by up to 0.12 edge lengths (0.06 where 6.2 reads it).

## 3. Conclusions drawn from theory

* **Lemma (note, Section 3, with proof):** a ribbon end at a rigid wall has a fixed kind of arrow. At a double arrow nothing ever passes; at a single one mismatches pass one at a time with alternating sides. So the net side of a piece moves by at most the number of its free ends. It held on all 123,668 pieces.
  The Independent review listed the tilings round 113 walls of 3 to 55 tiles, nearly all drawn at random, with its own program and found no exception (for two walls it checked 40,000 of the tilings); other and larger walls rest on the proof and the counts of the runs. The References thread checked the proof (its note 28) and knows no earlier statement (its note 25); that covers its own reading notes only, and three likely sources are unread.
* The walk model has no fitted number and gives the shares to within 0.05, always a little above, as predicted. It is read at the loss of the tilings, which is taken from them; it says by which door, not how many. Why it lies above is open: traps, or a door step slower than others, would both do it.

## 4. Method

* Protocol committed (40c802a) before production; made stricter afterwards, still before production (exit-test.md, Section 1.1). No change after the first production run (Section 4).
* Limits of 2.3, 3.1 and 6.1 were set with trial numbers in view: no predictions that came true.
* 63 of 63 is no proof of good tests by itself. Before production the gate runner and this thread planted faults in the kernel, the run scripts and the analysis; many passed the first tests, all are caught now (gate G59).

## Questions for the reviewers

1. Is there a sharper lower bound that counts the pairs that stay (record, Section 3.10)?
2. Is "no wake" fair with the box used (as wide as the pore, 8 to 24 behind its wall)?
3. Is the walk model really free of a fitted number, and where does its small, steady surplus come from? Doors that never turn explain a tenth to a fifth of it (looked at afterwards, record, Section 3.5).
