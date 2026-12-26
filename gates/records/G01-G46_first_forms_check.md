# The table of changed lines of G01 to G46, checked by the gates thread

25 December 2026, 20:32 UTC. The table is `gates/records/G01-G46_first_forms.md` (drafted by the
runner, befst5 62ec73a, 57 rows). Asked for by the audit of past checks, after haidar's two
rules: no check weakened unseen, and evidence attached and checked.

## What I did
- Read all 57 rows and the four closing sections.
- Ran `python gates/diagnostics/first_forms.py check` myself on a tree of 62ec73a (not
  shallow): 85 commit times equal to git, 63 files named and none missing.
- Read `gates/records/logs/first_forms.log`, where the first forms are judged on the numbers
  of the present records.
- Opened the commits behind six rows and compared them with the row: 9 (`0313a6b`, the
  change in `g06_argument_fuzz.py`, and `OpenSampler.set_beta` in `src/sampler/fast/open.py`),
  14 (`ae59a89`), 20 (`297b252`, `4dbc80d`), 30 (`a49284c`, `b362be8`), 31 (`a1a893e`, the first
  record `first-runs/G28-run1.json`, `docs/m6/exit-test.md` lines 409 to 412 and 325, M5's
  `zero_temperature.log`), 53 (`a49284c`). All six say what the row says.
  **Corrected at the audit's check: not so for row 53.** The commit gives the machine's
  arithmetic as the reason, the row said the revised kernel; I had read the commit and not
  compared the reason.
- Not done: the other 51 rows are read, and their commit times and files are checked by
  the program, but I did not open each commit. The audit thread is asked to sample them.

## The two rows that had no word of mine
- **Row 9, G06, a list with one temperature.** Fails as first written (first record, with
  four real faults that door fix 4 removed). The change is looser and was made by the
  runner after the failed run. Accepted now, with the reason checked: the sampler's own
  text reads "One beta for all zones, or one per zone", so `set_beta([1])` on one zone is
  a call inside the domain, and the first form of the gate called a documented call a
  misuse. Class S3. What stays true: the decision was taken without the gates thread.
- **Row 31, G28 line 2, the width at zero temperature.** Fails as first written: the
  allowance `W0_ERROR` is 2, 6, 6, 8 and 16 times the error in M5's log, and the condition
  "below 1.5 times" was dropped by the runner after the failed run. Accepted now as a
  printed number, class S3, on two things I checked: M6's record says in its own text
  that these are not M5's statistical errors but an allowance fixed before production
  for the scatter between independent measurements; and the one judged line that uses
  it, M6 8.1, keeps its verdict with M5's error (width 0.83528(3) against 0.83531(1):
  -0.95 combined errors, formed again by me; -0.35 with the allowance). The ledger
  should keep the ratio in sight; it does (`G28_ledger.md`).

## What the table shows
- Eleven rows were made easier after a failed run of the same line: 7, 8, 9 (G05, G06),
  14, 15 (G12), 16 (G15 C), 20 (G20 P), 30 (G27 B), 31 (G28), 53 (G38), 55 (G42). In each
  the failed first record is kept. **My sentence that none of them turned a failed gate
  into a passed one unsaid was wrong** (audit's check, 25 December): G05, G06, G12, G15, G42
  and G43 pass on fixes and on eased lines, and the final report and STATUS.md credited the
  fixes alone. Both are corrected. G20, G27, G38 and G28 were already said.
- First forms that still fail on today's numbers: G12 line 7 (single ratios up to 1.232
  against 1.2), G27 B in its first run (the audit's longer run passes it), G28 line 2 for
  W0, G31 "step" on 11 tiles (1.12 errors; taken out before any run, with the reason that
  a correct program fails it with probability 0.46), G37 C at beta 2 (z +22; changed
  before the run knowing M5's fit), G37 D at the long reading intervals.
- The wider cut of Student's law (row 34) saved no line: the largest |z| of all passing
  lines of G26 and G29 to G37 is 2.81, below 3.29.
- My list in the request was wrong in two places, by the commits: G31 "step" and G26 B
  were changed before any run, not after a failure; G30 after an open run, G24b's lines
  after a passed one.

## Two gaps the table found
- G20 ran on cells of 22, 22 and 33 tiles where the plan of 11 December asks a 44-tile
  supercell; `plan-gaps.md` did not name it. It now does (G20P).
- The very first run of the Python samplers in G06 (11 December) has no record; only
  the text of commit 346c03c tells of it.

## After the audit thread's check (25 December, evening)
Its findings are in `/mnt/project-files/audit-2025-12-25/gates-first-forms/check.md`; each was
looked up by me (G35.json, `wilson(0, 7)` on today's code, `first-runs/G43-run1.json`, commits
a49284c and c906f62) and holds. Rows 15, 26, 45, 53 and 55 are corrected and a row for G31 is
added by the runner; what follows for the records is in `STATUS.md`, last section. First forms
that fail today, complete list: G05 (three lines), G06 (two arguments), G12 lines 7 and 9, G15 C,
G27 B (first run), G28 line 2 for W0, G31 step on 11 tiles, G37 C at beta 2 and D at the long
intervals, G38 (bit for bit), G42 and G43 (walks without a move); G35 has one line unjudged.
