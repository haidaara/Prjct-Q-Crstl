# The low-temperature energy from the worms

25 December 2026. A try at deriving two laws that the project had only quoted from Tang and
Jaric (1990) or fitted: the energy term beta exp(-2 beta) and the stiffness K ~ exp(2 beta).
The first comes out, as an approximation with a stated error. The second does not come out
quickly and is left as their result.

## 1. The energy

**Model.** A *worm* is a chain of hexagons along one ribbon in which neighbours share a rung
(Tang and Jaric p. 4532). By the two-edge rule (`ribbon-charge.md`, Theorem 3) a flip of one
hexagon turns over the two rungs at its ends and nothing else. A worm of h hexagons is
therefore a chain of h two-state units with h + 1 links; a wall on a link is a mismatch and
costs 1; the number of walls is even. This is the chain of Jeong and Steinhardt (1993), made
exact for one worm. With x = exp(-beta) its partition sum and mean energy are

    Z_h = [(1 + x)^(h+1) + (1 - x)^(h+1)] / 2,
    E_h = x (h + 1) [(1 + x)^h - (1 - x)^h] / [(1 + x)^(h+1) + (1 - x)^(h+1)].

For h x << 1, E_h = h (h + 1) x^2: one pair of walls, in (h + 1) h / 2 places. For h x >> 1,
E_h = (h + 1) x: free walls.

**Approximation.** Worms are treated as if they did not disturb each other. In truth a
flipped hexagon takes a tile from the hexagons of the worms that cross it and makes new
ones. This is the one uncontrolled step.

**The worms of a Penrose tiling (counted, not proved).** On the ideal cells of 521 to 9,349
tiles the worms have 1, 3, 6, 11, 19, 32, 53, 87 hexagons, that is h_k = F_(k+3) - 2 with
F the Fibonacci numbers, and their numbers fall by tau^2 from one level to the next: 1,042,
397, 152, 58, 22, 8, 3 on 9,349 tiles. Per tile there are n_k = 2 tau^(-2k-4) worms of level
k (1,042 / 9,349 = 0.11146 = 2 tau^(-6)).

**Result.** The energy per tile of the infinite tiling is the sum over levels of n_k E_(h_k).
Each level with h_k x << 1 gives n_k h_k^2 x^2 = (2 tau^2 / 5) x^2, the same for every level,
and the levels stop counting in this way at h_k of about 1 / x, that is after beta / ln tau
levels. So

    e(beta) = (c beta + d) exp(-2 beta),   c = 2 tau^2 / (5 ln tau) = 2.176,   d = -2.53,

with d from the numerical sum (it settles for beta above 6). The factor beta is the number
of levels of the worm hierarchy that are short enough to hold a single pair.

**Against the fit of Tang and Jaric** (their Eq. 6.11, (2 beta - 1.3838) exp(-2 beta) + ...,
a fit for 1 < beta < 4, error of their data 0.0005): the worm sum is 0.90, 0.92, 0.95, 0.97,
0.99 of the fit at beta = 2, 3, 4, 5, 6.

**Against our Monte Carlo runs** (thermal mismatches N e - 2, M5):

| Cell | beta 2.5 | beta 3 | beta 3.5 |
|---|---|---|---|
| 9,349 tiles, worms / measured | 209.3 / 230.2 | 98.8 / 106.6 | 44.8 / 46.2 |
| 3,571 tiles | 80.1 / 85.7 | 37.8 / 38.5 | 16.9 / 15.9 |
| 1,364 tiles | 30.4 / 30.6 | 14.1 / 13.0 | 6.0 / 5.2 |

On the largest cell the worms give 91, 93 and 97 per cent of the measured value. This does
not show that the error falls with the temperature: the ratio rises with beta on every cell
and passes through 1 (0.93, 0.98, 1.06 on 3,571 tiles; 0.99, 1.08, 1.16 on 1,364), so the
rise on 9,349 tiles can be the same drift. On a finite cell at low temperature the count is
too high, because the two forced mismatches, which it leaves out, sit in the longest worms.
The exact limit is known on 199 tiles: the worms give sum of h (h + 1) = 748 where the
counted states give 2 Omega_1 / Omega_0 = 484.8 (gate G32), a factor 1.54 (found by the
thesis thread, which counted the worms with separate code and got the same lengths, slope
and constant). The error of the worm sum in the infinite tiling at low temperature is not
known from these data.

**What this is.** A derivation of the form of the low-temperature energy with no fitted
number, 3 to 9 per cent below the runs on the largest cell, with an error in the infinite tiling
that is not known. The mechanism is in Tang and Jaric: their inflation argument (Eqs. 5.13 to 5.17) gives the
factor beta as the number beta / ln tau of inflation steps and leaves a constant open, and they
fitted the numbers. What is added here is the number without a fit (in the thesis thread's
reading of their equations, their constant is tau^4 / 5 = 1.37; I have not checked that).
The slope 2.176 here against their fitted 2 is inside what a fit over 1 < beta < 4 can tell
apart. It is not a theorem: the worm lengths are counted, and the crossing of worms is
neglected.

## 2. The stiffness

Not derived. The law K = K_inf exp(2 beta) is Eq. 5.18 of Tang and Jaric, from their
inflation argument. The worm picture gives the factor at once in words (the fluctuation of
the surface is carried by pairs of walls, whose density is exp(-2 beta)), but the growth of
the width with ln N needs the long waves, which independent worms of bounded length do not
have. A derivation would have to treat crossing worms, which is their renormalisation step.
I stopped here.

Script: `scripts/theory/worm_energy.py`; log `docs/theory/logs/worm_energy.log`.
