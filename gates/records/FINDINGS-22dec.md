# The three open findings of the Opus gate run: answers of the gates thread (22 December 2026)

Thread "Design acceptance gates" (Fable 5.2). Each answer says what was checked, what is proven,
what is only counted, and what is still open. Classes: S1 a recorded number may be wrong,
S2 silent misuse possible, S3 record only.

## Finding 1 (G20). Flips do not reach every tiling of one 22-tile supercell

**Answer: understood, and it cannot occur on any cell used in M1 to M7. Class S3.**

Cause. A tiling of a periodic cell is a set of closed ribbons. The number of tiles of the
orientation (a, b) is |u_a v_b - u_b v_a|, fixed by the periods. If it is zero, the ribbons of
the families a and b never cross. A flip turns a hexagon in which three ribbons cross pairwise,
so it cannot carry a ribbon across one it does not cross. Therefore the cyclic order in which
the ribbons of two never-crossing families lie round the cell is the same in every tiling flips
can reach. With two ribbons of each family there are two orders (ABAB, AABB), hence two groups.

Checked (`gates/f1_ribbon_order.py`, protocol and predictions committed before the run, record
`F1.json`, 14 of 14 lines): on seven sublattices of the 11-tile cell the flip groups of the
full census are exactly the order words. Periods u+v, u-v: 514 = 342 (ABAB, lowest energy 4)
+ 172 (AABB, lowest energy 8). Periods 2u,v; u,2v; 3u,v; u,3v; u-v,3v (one ribbon in one of
the two families, one order only): one group each (418, 418, 12,536, 12,536, 7,240 tilings).
Periods u+v, 3v (three ribbons each; predicted blind: at most four groups, one word each):
21,432 tilings in exactly four groups, ABABAB 8,728 (lowest energy 6), AABABB 6,160 (10),
AABBAB 6,160 (10), AAABBB 384 (16).
Independent: ChatGPT (blind check C1) counted 514 = 342 + 172 without flips, level by level
equal to ours, and proved a conserved quantity from the same missing tile orientation.

Reach. Of the eleven (P, Q) in use, only (1,1) lacks an orientation: the missing one has
|P^2 - Q^2| tiles. The M5 supercells (6,4), (9,6), (10,6) have all ten orientations, so no
ribbon order is conserved there. No milestone uses a supercell of the 11-tile cell.

Which ensemble is right. Tang and Jaric and we both sample the tilings reachable by flips
from the generator's tiling: like for like. On a cell with all ten orientations any two
arrangements of the ribbons are joined by flips if all tilings are allowed (the torus form of
Kenyon's theorem; to be confirmed on the page by References: Hass and Scott 1994, de Graaf and
Schrijver 1997). Whether FOUR-LEVEL flips alone join all four-level tilings on a large cell is
not proven by anyone. Evidence so far: census = flip listing on the 11- and 29-tile cells and
on six small supercells. New tests set up: G32 line 0 (flip counts of the two lowest levels on
76 and 199 tiles against ChatGPT's flip-free enumeration) and F1b (different starts on the M5
supercells), both in `gates/protocols/stage4.md`.

Side points: `Listing.probabilities` lacks the factor 1/k on supercells (S3, unused there).
The lowest energy of a k x k supercell is 2 k^2, not 2 (each closed ribbon keeps its net
mismatch); M5's supercell records should say so where they speak of the lowest energy.

## Finding 2 (G21). A slow mode of the pore cell that no monitor follows

**Answer: identified. Whether any M7 number depends on it is open until F2 has run on M7's
own layouts. Class S1 candidate for M7's equilibrium numbers at beta 3 and 4 only.**

What it is. On a clean periodic cell a tiling shifted as a whole is the same state. An obstacle
fixes the frame, so the position of the tiling relative to the obstacle becomes a degree of
freedom: x, the mean perpendicular coordinate of the vertices (the uniform phason shift, now
measured from the obstacle). On the 29-tile cell with a hexagon pore the 64 lowest states form
four groups (24 + 8 + 8 + 24) at different x; the three slow modes (1,428, 364, 287 sweeps at
beta 3, against 125 for the clean cell's one slow mode) are the passages between the groups,
each over a barrier of 2 (times grow 6.8 to 7.3 times per unit of beta).

Checked (`gates/f2_position_monitor.py`, record `F2.json`): x follows the slowest mode at 0.92
(pore) and 0.96 to 0.97 (pin). Blind test, committed before the fixture was listed: one pinned
tile is enough to create the mode (1,814 sweeps at beta 3, fifteen times the clean cell) and x
follows it at 0.95. Second blind fixture, a wide star-shaped pore (lowest energy 0, 202
states): NO slow mode at all (1.7 sweeps), so its line failed as written: an obstacle does not
always create one. The second mode of the pin cell (334 sweeps) is followed by no polynomial of
x up to second order (0.46): not understood yet.

Symmetry. The hexagon pore maps onto itself under the half turn, so there two of the three
modes are odd and cannot enter energy or densities. A pore of general shape has no such
protection: there the position can couple to the energy (M7 itself found that a pore's lowest
energy depends on the exact shape of its wall).

What may be touched in M7. Cooling, holding and healing results are first-passage statements
and stand as measured. The equilibrium numbers of part 3 (energy and mismatch density next to
walls at beta 2, 3, 4) were read over 4,000 sweeps after 2,000, without watching x; on the
29-tile cell the position needs 212, 1,428 and 10,286 sweeps at beta 2, 3, 4. F2 on the M7
layouts (stage 4 protocol) measures the time of x there, reruns the numbers twenty times
longer from both starts, and tests whether the wall density depends on x.

For M8 and M9: growth round an obstacle fixes x from the first tile on. x should be a standard
monitor from M8 on.

## Finding 3 (G38). M4's error bars come from the older tool

**Answer: the present tool is the better one; M4's passes stand; M4's quoted errors are to be
requoted after G24. Class S3, with one new S1 candidate that reaches beyond M4.**

M4's lines compare with exact values, so a larger error can only make a pass easier: none
turns into a fail. ChatGPT's blind check C4 (296,656 synthetic series) agrees that the present
tool is better in general and adds two points we take up:
1. Both tools can call a series "trusted" while a small slow part is unresolved: with 5% of
   the variance in a part 33 times slower, trusted series 16 slow times long report 61% of
   the true error. G24 gained line G (find the length L* from which "trusted" can be believed)
   and line H (list every published error bar whose series is shorter than L* slow times).
   This meets finding 2: in obstacle layouts the slow part is x.
2. In `tau_int` the error is returned with the uncorrected variance while tau uses the
   corrected one, and the noise scale of the tail test ignores the correlation of neighbouring
   lags. Small for long runs; to be confirmed and then decided after G24 (a change of the tool
   changes recorded error bars, so it is not part of the door fixes).

## The chi-square tools (G12)

`pooled_chi2` and `grouped_chi2` merge a count in a cell of zero expectation into a neighbour
(p = 1 for 5 counts in an impossible cell). Audit of every call in the exit tests of M4 and M5:
expectations are Boltzmann weights or possible transitions, all positive; impossible events
are counted apart (the kernel test) or raise an error (unknown state). One call can hold exact
zeros: the law after the first stretch of M4's schedule test, if the stretch is shorter than
the distance between states. No recorded line leans on the flaw. Door fix 7 makes such a count
fail outright; the rerun of the exit tests after the fix is the proof. Class S2.

## How the three findings ended (23 December 2026)

- Finding 1: closed, class S3. The blind fixture gave the four predicted groups (F1, 14 of
  14). On 76 tiles flips join every tiling of the three lowest levels (count with the ceiling
  at energy 8 equals the flip-free count), on 199 tiles of the two lowest. The lowest energy
  of a k x k supercell is 2 k^2 (M5 record, Section 4, item 8).
- Finding 2: confirmed and restated, class S3. F2 on the seven layouts of M7's part 4: the position x is
  the slowest coordinate wherever an obstacle or a fixed edge sets a frame (71 to 6,559
  sweeps), and energy and wall density are associated with x. I first read the failed line C
  as "M7's numbers may be biased" (S1). ChatGPT's review R3 showed, and I confirmed on the
  exact pin29 and pore29 tables, that such a slope exists at exact equilibrium: it is an
  association, not a bias. What remains is a statement about length: M7's window held 0.6 to
  49 times of x, the rule from G24 asks 800. Runs twenty-four times longer agree with M7's
  values (42 of 42 lines; 8 of 102 numbers move by more than two errors, where about 5 are expected by chance, none by three; three of the eight hold the clean cell at beta 4; no
  criterion changes). Added after gate G24c (exact burn-in table on the 29-tile cells with a
  pin or a pore): a group of 32 runs forgets its starts after 5 slowest times; M7's burn-in
  of 2,000 sweeps was 0.3 to 4.3 times of x at beta 4, and the same setting on 29 tiles is
  biased by 1.0 to 1.4 group errors in the wall count there. So M7's beta-4 numbers of part 4
  (no criterion) are superseded by the long-run values, class S1 for those; the numbers at
  beta 2 and 3 stand, class S3. On the
  clean cell x diffuses freely and far more slowly than the runs: chains from the ideal
  start stay near one position, which shows at beta 4 in a zone fixed in space (0.914(23) of
  the bulk for ideal starts, 0.965(13) for hot ones, where symmetry demands the 0.9973(14)
  of beta 2 and 3). From M8 on x is a monitor, and a quantity tied to a place is averaged
  over starts with different positions.
- Finding 3: closed, class S3. The error tool was tested (G24), revised (E1 to E8), tested
  again (G24b, 214 of 214) and every number requoted: no mean and no verdict changes in M4
  or M5. Real consequences elsewhere: M2's error of K doubles (G25), and the errors of
  extrapolated numbers in M5 are formal where the fit is poor (M5 record, item 8).
