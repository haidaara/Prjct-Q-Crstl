# L3 acceptance: the decision panel reproduced by hand (check-l3.cjs)

Each row is one Monte Carlo move as the page drew it, read from the screen: the red edges of the
twelve-edge strip before and after, the energy change, p and r as printed, and the outcome. The
checker then works the move out by hand: ΔE = red after − red before, p = exp(−ΔE/T), kept exactly
when r < p (no number is drawn when ΔE ≤ 0); the bar's filled part and the marker are read from
its pixels. Anyone can redo a row with a calculator.

| move | T | red on the strip | ΔE | p shown | exp(−ΔE/T) | r shown | outcome shown | by hand | |
|---|---|---|---|---|---|---|---|---|---|
| 12 | 1.2 | 2 → 0 | -2 | 1.0000 | 1.0000 | not drawn | kept | kept | agrees |
| 16 | 1.2 | 0 → 2 | +2 | 0.1889 | 0.1889 | 0.4790 | undone | undone | agrees |
| 17 | 1.2 | 0 → 2 | +2 | 0.1889 | 0.1889 | 0.7261 | undone | undone | agrees |
| 19 | 1.2 | 2 → 0 | -2 | 1.0000 | 1.0000 | not drawn | kept | kept | agrees |
| 20 | 1.2 | 0 → 2 | +2 | 0.1889 | 0.1889 | 0.2340 | undone | undone | agrees |
| 21 | 1.2 | 2 → 0 | -2 | 1.0000 | 1.0000 | not drawn | kept | kept | agrees |
| 22 | 1.2 | 0 → 2 | +2 | 0.1889 | 0.1889 | 0.6201 | undone | undone | agrees |
| 24 | 1.2 | 0 → 2 | +2 | 0.1889 | 0.1889 | 0.5992 | undone | undone | agrees |
| 25 | 1.2 | 0 → 2 | +2 | 0.1889 | 0.1889 | 0.4342 | undone | undone | agrees |
| 26 | 1.2 | 2 → 0 | -2 | 1.0000 | 1.0000 | not drawn | kept | kept | agrees |
| 27 | 1.2 | 0 → 2 | +2 | 0.1889 | 0.1889 | 0.2026 | undone | undone | agrees |
| 36 | 1.2 | 0 → 2 | +2 | 0.1889 | 0.1889 | 0.0452 | kept | kept | agrees |
| 37 | 1.2 | 1 → 1 | 0 | 1.0000 | 1.0000 | not drawn | kept | kept | agrees |
| 39 | 1.2 | 0 → 2 | +2 | 0.1889 | 0.1889 | 0.1700 | kept | kept | agrees |
| 44 | 1.2 | 0 → 2 | +2 | 0.1889 | 0.1889 | 0.6932 | undone | undone | agrees |
| 45 | 1.2 | 0 → 2 | +2 | 0.1889 | 0.1889 | 0.3075 | undone | undone | agrees |
| 46 | 1.2 | 0 → 2 | +2 | 0.1889 | 0.1889 | 0.6456 | undone | undone | agrees |
| 47 | 1.2 | 0 → 2 | +2 | 0.1889 | 0.1889 | 0.2151 | undone | undone | agrees |
| 48 | 1.2 | 1 → 1 | 0 | 1.0000 | 1.0000 | not drawn | kept | kept | agrees |
| 49 | 1.2 | 0 → 2 | +2 | 0.1889 | 0.1889 | 0.6931 | undone | undone | agrees |
