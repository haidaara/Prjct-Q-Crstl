# M4 research note: the Monte Carlo sampler (11 December 2026)

Method: brain map first (`/mnt/project-files/brain-map`, notes 01, 02, 05, 06, 12, 17), pages reopened or newly
read only where the notes did not settle a point. Marks: [R] read for this note, [B] taken from a brain-map
note (read there by the References thread), [C] computed or proven here, [I] my inference or choice.

Newly read for M4 [R], both through a web reader that returns the text of the PDF (equation numbers and
quotations are from that text; the page images were not seen, so each formula is to be confirmed on the page
before it goes into the paper):

- U. Wolff, "Monte Carlo errors with less errors", Comput. Phys. Commun. 156, 143 (2004), arXiv hep-lat/0306017:
  Sec. 2.2, 3.2, 3.3 and Appendix C.1 (error of a mean from the autocorrelation function, automatic window,
  comparison with binning, agreement of independent runs).
- A. F. Voter, "Introduction to the kinetic Monte Carlo method", in Radiation Effects in Solids (Springer 2007),
  Sec. 4, 5, 7.2 and 14 (escape-time statistics, the residence-time algorithm, detailed balance of a rate table).

Listed in the plan and NOT read: Metropolis et al. (1953) and Hastings (1970) in the original (their content is
used as stated by Newman and Barkema, Sec. 2.3 and 3.1 [B]); Sokal's lecture notes (not reachable from here;
Wolff 2004 covers the same estimator and cites the windowing of Madras and Sokal); Elnitsky (1997). Kenyon
(1993) and Bortz, Kalos and Lebowitz (1975) were read for notes 02 [B] and not reopened.

Sections 1 to 6 are written so that they can become the thesis section "The sampling method".

## 1. What the sampler must do, and what the benchmark paper does

- [B] Tang and Jaric, Sec. VI A (pp. 4536-4537): pick one vertex uniformly among all N vertices of the cell; if
  it is the centre of a hexagon, flip it with probability min(1, exp(-beta dE)) (their Eq. 6.1); otherwise
  nothing happens. One sweep is N such picks. Runs: 2,000 sweeps discarded, 20,000 to 50,000 measured.
- [B] Newman and Barkema, Sec. 2.2-2.3: a Markov chain samples the Boltzmann distribution if it can reach every
  state (ergodicity) and if, for every pair of states, p_mu P(mu -> nu) = p_nu P(nu -> mu) (detailed balance,
  their Eq. 2.12). With P = g A (selection times acceptance, Eq. 2.16) the condition is on the product
  (Eq. 2.17).
- [I] For the uniform pick the selection is symmetric: the flip at c in state mu is undone by the flip at the
  new centre c' in state nu, and both are picked with probability 1/N, N being the same in both states (a
  flip replaces one vertex by one vertex). So the Metropolis acceptance alone gives detailed balance. A pick
  that is not a hexagon, is pinned, or would leave the four index levels changes nothing in either direction.
- [B] The old engine picks among the F vertices that can flip. F changes from state to state, so the selection
  is not symmetric. Three correct ways out are in the books: (a) the uniform pick above; (b) keep the pick
  among F and multiply the acceptance ratio by F_old/F_new (Newman and Barkema Eq. 2.17; Hastings 1970; used
  by Bodini, Fernique and Regnault for exactly this case, note 17); (c) keep the pick among F and the plain
  acceptance, and weight every step by 1/F in the clock and in all averages (Newman and Barkema Sec. 10.3.1).
- [C] Without any of the three, the chain is still reversible, but with respect to the weights
  F exp(-beta E): p_mu P(mu -> nu) = F_mu exp(-beta E_mu) (1/F_mu) A = exp(-beta E_mu) A(mu -> nu), which is
  symmetric in mu and nu for the Metropolis A. This is the bias the plan predicts, and it is exact.

## 2. States, and why the tests need a name that ignores shifts

- [B] On a periodic cell a state is a tiling with its index values, up to shifts whose five components add to
  zero (memory note periodic-cells; plan, M4 exit test). Flips can carry a tiling into a shifted copy of itself
  (six flips on the 11-tile cell), so raw positions never repeat.
- [C] The name used here: move a vertex of the lowest index present to (index, 0, 0, 0, 0), reduce by the
  periods, sort the faces; try every vertex of that lowest index and keep the smallest list. The lowest index
  present is unchanged by a zero-sum shift, so the candidates are the same for a tiling and its shifted copy.
  The earlier helpers (the pilot's and M3's) tried every vertex; this one tries about a quarter of them and
  names the same classes (tested). It now lives in the geometry core, as the plan asks.
- [B] No state of the seven basic cells is its own shifted copy (the ten orientation counts have no common
  factor), so every class has weight exp(-beta E). On cells built from copies (304, 684, 796 tiles) a symmetric
  tiling has weight exp(-beta E)/k; this matters for M5, not for the cells of M4.

## 3. Reaching every state

- [B] Kenyon (1993), Theorem 5: any two rhombus tilings of a region without holes are joined by flips; false
  with a hole (his Fig. 8). It covers neither a periodic cell nor the four-level restriction.
- [B] Periodic cells of 11 and 29 tiles: a census made without flips (Independent review of M2) finds exactly the
  20 and 13,888 states that flips reach. M4 keeps this census as its own test.
- [C] New here: the same kind of census for a region with a fixed outline, with or without a hole and with or
  without pinned tiles (`scripts/m4/region_census.py`), compared with the group that flips reach from the
  reference tiling. Results in `exit-test.md`.
- [B] Newman and Barkema, footnote 5 p. 38: if the states fall into groups that the moves do not join, there is
  one stationary distribution per group. Every "exact" number of M4 is therefore exact within the group that
  flips reach, and the census says whether that group is everything.

## 4. Rejection-free sampling and its clock

- [B] Bortz, Kalos and Lebowitz (1975): sort the sites into classes of equal flip probability; every step flips
  one site, chosen with probability proportional to its flip probability; time advances by -(tau/Q) ln R, Q the
  summed flip probability (their Eq. 5).
- [R] Voter, Sec. 4 and 5: the escape from a state with total rate k_tot is a first-order process, with
  p(t) = k_tot exp(-k_tot t); the time is drawn as -(1/k_tot) ln r (his Eq. 6). Sec. 7.2: a table of rates must
  obey detailed balance, otherwise "the dynamical evolution will not correspond to a physical system".
- [B] Newman and Barkema, Sec. 2.4 and 10.3.2: lists by energy change; the list is chosen with probability
  proportional to (members) x (acceptance), then a member uniformly; averages weight each state by the time
  spent in it. It "only really pays ... at very low temperatures".
- [C] The exact discrete form for our move. In a state mu let n_d be the number of vertices whose flip is
  allowed and costs d. One Metropolis attempt moves the state with probability
  Q = (1/N) sum_d n_d min(1, exp(-beta d)). The number m of attempts up to and including the first one that
  moves is geometric, P(m) = (1 - Q)^(m-1) Q for m = 1, 2, ..., mean 1/Q; the move it makes is the flip of
  class d with probability n_d min(1, exp(-beta d))/(N Q), uniform inside the class. A chain run this way has,
  at every attempt number, exactly the law of the plain Metropolis chain. The state is recorded m times (the
  arrival and the m - 1 attempts that changed nothing).
- [I] Clocks (the plan's choice of 10 December is kept): the **geometric count** wherever a time is measured or
  a state is read at a given attempt number; the **mean 1/Q** as the weight in equilibrium averages, which has
  the same expectation and less noise. The continuous exponential time is not used: neither clock is physical
  time (Voter Sec. 14; Newman and Barkema Sec. 9.1.1 [B]), and the discrete one can be compared with a plain run
  attempt for attempt.
- [C] A change of temperature cuts the wait. The geometric count has no memory, so drawing a new count from
  the moment of the change, with the new Q, is exact.
- [C] Which lists change after a flip. Whether a vertex can flip, and at what cost, depends on its own three
  tiles and on the tiles across the six outline edges of its hexagon. A flip moves three tiles. So the answer
  can change only at the corners of the three moved tiles (before and after the move) and at the corners of the
  tiles that share an edge with them: about twenty vertices. The class lists are updated there and nowhere
  else, and a test compares them with a full rescan after every flip.
- [C] Expected gain: plain Metropolis accepts a fraction of roughly exp(-2 beta) of its uphill picks; at
  beta = 1 the pilot measured 19% accepted picks, so nothing is gained there (the books say the same). The
  gain is measured in the exit test at beta = 1, 2, 3 and 4.

## 5. Error bars from correlated samples

- [B] Flyvbjerg and Petersen (1989), Sec. IV: average neighbours in pairs again and again; the estimate
  sqrt(c0/(n'-1)) rises to a plateau, which is the error of the mean; its own relative uncertainty is
  1/sqrt(2(n'-1)) (their Eq. 28); no plateau, no error bar. Sec. IX: for a quantity that is not a plain average,
  block first and use the jackknife.
- [R] Wolff, Eq. 23 and 25: the error of the mean of N correlated values is sigma^2 = (2 tau_int/N) v, with v the
  plain variance and tau_int = 1/2 + sum over t >= 1 of rho(t), rho the normalised autocorrelation; N/(2 tau_int)
  values are "effectively independent". Sec. 3.3, Eqs. 50-52: sum rho(t) up to a window W chosen by the data:
  with tau(W) defined by S/tau = ln((2 tau_int(W) + 1)/(2 tau_int(W) - 1)), take the first W at which
  g(W) = exp(-W/tau) - tau/sqrt(W N) is negative; S = 1.5 by default. Eq. 42: the squared statistical error of
  tau_int is about (4/N)(W + 1/2 - tau_int) tau_int^2. Sec. 3.2: the bias of binning falls as tau/B with the
  bin length B, that of the summed autocorrelation exponentially in W.
- [R] Wolff, Eqs. 27-28: independent runs are compared by a chi-square over the runs and its probability Q;
  values far below 0.1 are unlikely if the runs sample one distribution.
- [B] Newman and Barkema Eq. 3.19 and 3.38; Landau and Binder Eq. 4.47: the same statement, n = t/(2 tau).
  Landau and Binder Sec. 4.2.4.2: a fluctuation quantity from n independent samples reads low by 1 - 1/n;
  Sec. 5.9.6: "when jackknife, bootstrap, or simple error estimates disagree, choose the least optimistic one".
- [I] M4 therefore gives every mean two error bars by two routes (blocking with a two-sided plateau rule; the
  windowed autocorrelation sum) and reports the larger; the specific heat gets a jackknife over blocks; runs
  from independent starts are compared by Wolff's Q.
- [C] An exact check of these tools, new here. On a small cell the full table of transition probabilities is
  known, so the integrated autocorrelation time of the energy in the plain Metropolis chain is known exactly:
  with f = E - <E> and the stationary weights p, tau_int = 1/2 + (sum over t >= 1 of <f P^t f>)/<f f>, and the
  sum is obtained from one linear solve, (1 - P) g = P f on the functions of zero mean. The error tools must
  recover this number from a simulated series.

## 6. Testing a sampler without being fooled by correlations

- [B] Independent review of the pilot: samples every 10 sweeps at beta = 1 gave a chi-square of 3.4 per degree
  of freedom for the histogram of energy levels although the sampler was right; the samples were correlated.
- [C] Three tests that do not have this fault, all used in the exit test:
  1. **The table, by arithmetic.** Build the table of transition probabilities between all states of the small
     cell from the move rule and check detailed balance and the row sums exactly, in rational arithmetic (with
     exp(-beta) replaced by a rational number x, detailed balance is an identity in x). No sampling.
  2. **The kernel, by counting.** Given that the chain is in state mu, its next step goes to nu with probability
     P(mu -> nu) whatever happened before. So the counts of what followed each visit to mu are multinomial
     with independent trials, however correlated the visits are, and a chi-square of observed against exact
     next-step counts is valid as it stands. This checks that the program realises the table.
  3. **The histogram, with honest counts.** Frequencies of states and of energy levels against the exact
     weights, either from samples spaced by many correlation times, or from several independent runs whose
     scatter gives the error.
  Test 1 says the rule is right, test 2 says the program follows the rule, test 3 says the outcome is the
  Boltzmann distribution. The flow test of the plan (equal numbers of steps mu -> nu and nu -> mu) is also
  run; by itself it shows only that the chain is reversible, which the old rule is too (Section 1).

## 7. Limits and open points

- Single flips stay slow at low temperature: rejection-free sampling removes wasted picks, not energy barriers.
- Monte Carlo time is not physical time; M6 to M9 use the attempt clock of the benchmark paper.
- Connectivity is shown only where states can be listed (cells of 11 and 29 tiles, small patches). On larger
  cells it rests on runs from independent starts agreeing (M5).
- The error tools have measured limits (docs/m4/exit-test.md): the plateau rule misses a plateau that is there
  in about 2 runs of 100, and the windowed correlation time reads 3 to 4 per cent low where a quantity has a
  small share of a mode much slower than its own correlation time (the energy on the fixed-outline patch).
- Sokal's notes and the originals of Metropolis and Hastings remain to be read on the page before the paper
  cites them.
