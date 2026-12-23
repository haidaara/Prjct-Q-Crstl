# M7's equilibrium numbers near obstacles, from the long runs

Made by `gates/requote_m7.py` from the chains of F2 (32 chains of 96,000 kept sweeps per row; M7 had 32 runs of 4,000).

## Energy and wall density

| Quantity | M7 (error) | Long runs (error) | Change | z | dof | Time of x, sweeps | Chain in times of x | M7's window in times of x | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| clean, beta 2.0: energy | 66.7181 (0.17) | 66.5949 (0.031) | -0.2% | -0.72 | 31 | 10014 (no chain trusted) | 10 | 0.4 after 0.2 | short, below 20 times of x |
| clean, beta 2.0: wall density | 0.0242733 (0.00012) | 0.0243588 (2.9e-05) | +0.4% | +0.67 | 31 | 10014 (no chain trusted) | 10 | 0.4 after 0.2 | short, below 20 times of x |
| clean, beta 3.0: energy | 15.0331 (0.098) | 15.0148 (0.019) | -0.1% | -0.18 | 31 | 9543 (no chain trusted) | 10 | 0.4 after 0.2 | short, below 20 times of x |
| clean, beta 3.0: wall density | 0.00534116 (7.8e-05) | 0.00548406 (2.1e-05) | +2.7% | +1.77 | 31 | 9543 (no chain trusted) | 10 | 0.4 after 0.2 | short, disagree, below 20 times of x |
| clean, beta 4.0: energy | 3.89313 (0.036) | 3.95404 (0.0085) | +1.6% | +1.65 | 31 | 9245 (no chain trusted) | 10 | 0.4 after 0.2 | short, below 20 times of x |
| clean, beta 4.0: wall density | 0.00145022 (5e-05) | 0.00137304 (1.8e-05) | -5.3% | -1.45 | 31 | 9245 (no chain trusted) | 10 | 0.4 after 0.2 | short, no plateau, disagree, below 20 times of x |
| pore_s, beta 2.0: energy | 64.9152 (0.18) | 64.976 (0.032) | +0.1% | +0.34 | 31 | 897 (no chain trusted) | 107 | 4.5 after 2.2 | short |
| pore_s, beta 2.0: wall density | 0.0240953 (0.00036) | 0.0240378 (5e-05) | -0.2% | -0.16 | 31 | 897 (no chain trusted) | 107 | 4.5 after 2.2 | short, no plateau |
| pore_s, beta 3.0: energy | 15.3073 (0.12) | 15.1268 (0.03) | -1.2% | -1.49 | 31 | 3057 (no chain trusted) | 31 | 1.3 after 0.7 | short, no plateau |
| pore_s, beta 3.0: wall density | 0.00720588 (0.00015) | 0.00709006 (4.8e-05) | -1.6% | -0.74 | 31 | 3057 (no chain trusted) | 31 | 1.3 after 0.7 | short, no plateau, disagree |
| pore_s, beta 4.0: energy | 4.16031 (0.34) | 3.57964 (0.047) | -14.0% | -1.67 | 31 | 6559 (no chain trusted) | 15 | 0.6 after 0.3 | short, no plateau, disagree, below 20 times of x |
| pore_s, beta 4.0: wall density | 0.00448661 (0.0015) | 0.00236487 (0.00012) | -47.3% | -1.43 | 31 | 6559 (no chain trusted) | 15 | 0.6 after 0.3 | short, no plateau, disagree, below 20 times of x |
| pore_m, beta 2.0: energy | 58.6581 (0.12) | 58.8937 (0.034) | +0.4% | +1.86 | 31 | 326 | 294 | 12.3 after 6.1 | short |
| pore_m, beta 2.0: wall density | 0.0216677 (0.00014) | 0.0219512 (4.7e-05) | +1.3% | +1.97 | 31 | 326 | 294 | 12.3 after 6.1 | short |
| pore_m, beta 3.0: energy | 14.1572 (0.092) | 14.228 (0.027) | +0.5% | +0.74 | 31 | 559 (no chain trusted) | 172 | 7.2 after 3.6 | short |
| pore_m, beta 3.0: wall density | 0.00590701 (9.7e-05) | 0.00587182 (2.4e-05) | -0.6% | -0.35 | 31 | 559 (no chain trusted) | 172 | 7.2 after 3.6 | short, no plateau |
| pore_m, beta 4.0: energy | 3.89203 (0.085) | 3.95085 (0.025) | +1.5% | +0.67 | 31 | 2649 (no chain trusted) | 36 | 1.5 after 0.8 | short, no plateau, disagree |
| pore_m, beta 4.0: wall density | 0.00178887 (7.2e-05) | 0.00189231 (1.9e-05) | +5.8% | +1.38 | 31 | 2649 (no chain trusted) | 36 | 1.5 after 0.8 | short, no plateau, disagree |
| pore_l, beta 2.0: energy | 46.1583 (0.11) | 46.1722 (0.024) | +0.0% | +0.12 | 31 | 156 | 616 | 25.7 after 12.8 | short |
| pore_l, beta 2.0: wall density | 0.0245044 (0.00013) | 0.0243292 (2.5e-05) | -0.7% | -1.36 | 31 | 156 | 616 | 25.7 after 12.8 | short |
| pore_l, beta 3.0: energy | 11.4219 (0.074) | 11.4036 (0.021) | -0.2% | -0.24 | 31 | 356 | 270 | 11.2 after 5.6 | short |
| pore_l, beta 3.0: wall density | 0.00659863 (5e-05) | 0.00658606 (1.8e-05) | -0.2% | -0.23 | 31 | 356 | 270 | 11.2 after 5.6 | short |
| pore_l, beta 4.0: energy | 2.94937 (0.078) | 2.88539 (0.016) | -2.2% | -0.80 | 31 | 932 (no chain trusted) | 103 | 4.3 after 2.1 | short, no plateau |
| pore_l, beta 4.0: wall density | 0.00197949 (6.9e-05) | 0.00185984 (1.2e-05) | -6.0% | -1.70 | 31 | 932 (no chain trusted) | 103 | 4.3 after 2.1 | short, no plateau |
| pin_m, beta 2.0: energy | 57.7144 (0.15) | 58.017 (0.031) | +0.5% | +1.95 | 31 | 213 | 450 | 18.8 after 9.4 | short |
| pin_m, beta 2.0: wall density | 0.011941 (0.00012) | 0.0119503 (2.2e-05) | +0.1% | +0.08 | 31 | 213 | 450 | 18.8 after 9.4 | short |
| pin_m, beta 3.0: energy | 12.7481 (0.11) | 12.8957 (0.028) | +1.2% | +1.31 | 31 | 326 | 295 | 12.3 after 6.1 | short |
| pin_m, beta 3.0: wall density | 0.00244661 (5.8e-05) | 0.00243143 (1.3e-05) | -0.6% | -0.25 | 31 | 326 | 295 | 12.3 after 6.1 | short |
| pin_m, beta 4.0: energy | 3.56062 (0.039) | 3.57954 (0.0087) | +0.5% | +0.47 | 31 | 1613 (no chain trusted) | 60 | 2.5 after 1.2 | short |
| pin_m, beta 4.0: wall density | 0.000589667 (3.1e-05) | 0.000647083 (8.5e-06) | +9.7% | +1.77 | 31 | 1613 (no chain trusted) | 60 | 2.5 after 1.2 | short, no plateau |
| patch, beta 2.0: energy | 72.7891 (0.14) | 72.6508 (0.031) | -0.2% | -0.97 | 31 | 174 | 551 | 23.0 after 11.5 | short |
| patch, beta 2.0: wall density | 0.0245182 (0.00011) | 0.0245178 (2.7e-05) | -0.0% | -0.00 | 31 | 174 | 551 | 23.0 after 11.5 | short |
| patch, beta 3.0: energy | 18.9486 (0.1) | 18.8795 (0.022) | -0.4% | -0.65 | 31 | 279 | 344 | 14.3 after 7.2 | short |
| patch, beta 3.0: wall density | 0.00552327 (7.2e-05) | 0.00550866 (1.5e-05) | -0.3% | -0.20 | 31 | 279 | 344 | 14.3 after 7.2 | short |
| patch, beta 4.0: energy | 5.12969 (0.077) | 5.11912 (0.014) | -0.2% | -0.13 | 31 | 727 (no chain trusted) | 132 | 5.5 after 2.7 | short, no plateau |
| patch, beta 4.0: wall density | 0.00118042 (3.7e-05) | 0.00120851 (8.3e-06) | +2.4% | +0.75 | 31 | 727 (no chain trusted) | 132 | 5.5 after 2.7 | short |
| patch_pore, beta 2.0: energy | 63.8072 (0.13) | 63.8628 (0.029) | +0.1% | +0.41 | 31 | 82 | 1177 | 49.0 after 24.5 |  |
| patch_pore, beta 2.0: wall density | 0.0221307 (0.00015) | 0.0220821 (3.1e-05) | -0.2% | -0.31 | 31 | 82 | 1177 | 49.0 after 24.5 |  |
| patch_pore, beta 3.0: energy | 17.2339 (0.098) | 17.3022 (0.02) | +0.4% | +0.68 | 31 | 167 | 574 | 23.9 after 12.0 | short |
| patch_pore, beta 3.0: wall density | 0.00560843 (6.9e-05) | 0.00563391 (1.7e-05) | +0.5% | +0.36 | 31 | 167 | 574 | 23.9 after 12.0 | short |
| patch_pore, beta 4.0: energy | 5.08047 (0.066) | 5.04143 (0.013) | -0.8% | -0.58 | 31 | 461 (no chain trusted) | 208 | 8.7 after 4.3 | short, no plateau |
| patch_pore, beta 4.0: wall density | 0.00163116 (3.6e-05) | 0.00165697 (8.1e-06) | +1.6% | +0.70 | 31 | 461 (no chain trusted) | 208 | 8.7 after 4.3 | short |

## Derived numbers of part 4, by M7's own code

| Quantity | M7 (error) | Long runs (error) | z |
| --- | --- | --- | --- |
| clean, beta 2.0: wall over bulk | 0.99127 (0.0048) | 0.99748 (0.0014) | +1.25 |
| clean, beta 2.0: bulk density | 0.024488 (6.1e-05) | 0.024421 (1.4e-05) | -1.08 |
| clean, beta 3.0: wall over bulk | 0.9664 (0.017) | 0.99591 (0.0045) | +1.70 |
| clean, beta 3.0: bulk density | 0.0055396 (4.3e-05) | 0.0055073 (8.3e-06) | -0.75 |
| clean, beta 4.0: wall over bulk | 1.027 (0.041) | 0.9397 (0.014) | -2.02 |
| clean, beta 4.0: bulk density | 0.0014231 (1.6e-05) | 0.0014625 (4.3e-06) | +2.43 |
| pore_s, beta 2.0: wall over bulk | 0.98062 (0.014) | 0.97714 (0.0018) | -0.24 |
| pore_s, beta 2.0: bulk density | 0.024573 (6.6e-05) | 0.0246 (1.2e-05) | +0.40 |
| pore_s, beta 3.0: wall over bulk | 1.2616 (0.028) | 1.2533 (0.0077) | -0.28 |
| pore_s, beta 3.0: bulk density | 0.0057227 (4.5e-05) | 0.0056567 (1e-05) | -1.42 |
| pore_s, beta 4.0: wall over bulk | 2.5233 (0.46) | 1.8005 (0.079) | -1.56 |
| pore_s, beta 4.0: bulk density | 0.0014362 (7.3e-05) | 0.0013062 (1.5e-05) | -1.75 |
| pore_m, beta 2.0: wall over bulk | 0.88413 (0.0058) | 0.89267 (0.0018) | +1.41 |
| pore_m, beta 2.0: like for like | 0.89192 (0.0072) | 0.89493 (0.0022) | +0.40 |
| pore_m, beta 2.0: bulk density | 0.02451 (5.2e-05) | 0.02459 (1.3e-05) | +1.50 |
| pore_m, beta 3.0: wall over bulk | 1.0099 (0.016) | 0.99723 (0.0034) | -0.76 |
| pore_m, beta 3.0: like for like | 1.045 (0.025) | 1.0013 (0.0057) | -1.72 |
| pore_m, beta 3.0: bulk density | 0.0058527 (3.9e-05) | 0.005888 (1.1e-05) | +0.88 |
| pore_m, beta 4.0: wall over bulk | 1.1273 (0.041) | 1.1755 (0.012) | +1.14 |
| pore_m, beta 4.0: like for like | 1.0977 (0.059) | 1.2509 (0.022) | +2.43 |
| pore_m, beta 4.0: bulk density | 0.0015937 (3.6e-05) | 0.0016107 (1.1e-05) | +0.46 |
| pore_l, beta 2.0: wall over bulk | 1.0163 (0.0053) | 1.0071 (0.001) | -1.72 |
| pore_l, beta 2.0: bulk density | 0.024114 (6.3e-05) | 0.024158 (1.1e-05) | +0.69 |
| pore_l, beta 3.0: wall over bulk | 1.1279 (0.011) | 1.1258 (0.0029) | -0.18 |
| pore_l, beta 3.0: bulk density | 0.0058592 (4.6e-05) | 0.0058503 (1.1e-05) | -0.19 |
| pore_l, beta 4.0: wall over bulk | 1.3563 (0.028) | 1.2904 (0.0057) | -2.32 |
| pore_l, beta 4.0: bulk density | 0.0014575 (3.8e-05) | 0.0014413 (6.8e-06) | -0.42 |
| pin_m, beta 2.0: wall over bulk | 0.52537 (0.005) | 0.52279 (0.00095) | -0.50 |
| pin_m, beta 2.0: like for like | 0.53 (0.0057) | 0.52411 (0.0012) | -1.01 |
| pin_m, beta 2.0: bulk density | 0.02273 (5.8e-05) | 0.022859 (9e-06) | +2.17 |
| pin_m, beta 3.0: wall over bulk | 0.48378 (0.01) | 0.4749 (0.0021) | -0.83 |
| pin_m, beta 3.0: like for like | 0.5006 (0.014) | 0.47685 (0.003) | -1.67 |
| pin_m, beta 3.0: bulk density | 0.0050534 (4.1e-05) | 0.0051193 (1e-05) | +1.56 |
| pin_m, beta 4.0: wall over bulk | 0.41416 (0.023) | 0.45386 (0.0058) | +1.68 |
| pin_m, beta 4.0: like for like | 0.40329 (0.027) | 0.48298 (0.0094) | +2.75 |
| pin_m, beta 4.0: bulk density | 0.0014274 (1.5e-05) | 0.0014258 (3.2e-06) | -0.11 |
| patch, beta 2.0: wall over bulk | 1.0004 (0.005) | 1.0015 (0.0012) | +0.21 |
| patch, beta 2.0: rim over bulk | 0.92684 (0.0031) | 0.92212 (0.00081) | -1.48 |
| patch, beta 2.0: rim density | 0.022718 (8.6e-05) | 0.022575 (1.6e-05) | -1.64 |
| patch, beta 2.0: bulk density | 0.024512 (5e-05) | 0.024482 (1e-05) | -0.59 |
| patch, beta 3.0: wall over bulk | 0.87655 (0.011) | 0.87679 (0.0023) | +0.02 |
| patch, beta 3.0: rim over bulk | 1.0879 (0.011) | 1.0839 (0.0017) | -0.35 |
| patch, beta 3.0: rim density | 0.0068489 (5.5e-05) | 0.0068102 (1.2e-05) | -0.69 |
| patch, beta 3.0: bulk density | 0.0063034 (4.1e-05) | 0.0062829 (7.7e-06) | -0.50 |
| patch, beta 4.0: wall over bulk | 0.70495 (0.022) | 0.7238 (0.0048) | +0.84 |
| patch, beta 4.0: rim over bulk | 1.3046 (0.018) | 1.3098 (0.0047) | +0.28 |
| patch, beta 4.0: rim density | 0.0021833 (3e-05) | 0.0021872 (6.8e-06) | +0.13 |
| patch, beta 4.0: bulk density | 0.0016813 (2.9e-05) | 0.0016702 (5.3e-06) | -0.38 |
| patch_pore, beta 2.0: wall over bulk | 0.92031 (0.0058) | 0.91757 (0.0013) | -0.46 |
| patch_pore, beta 2.0: rim over bulk | 0.92849 (0.0043) | 0.92975 (0.00064) | +0.29 |
| patch_pore, beta 2.0: rim density | 0.022323 (9.2e-05) | 0.022375 (1.4e-05) | +0.56 |
| patch_pore, beta 2.0: bulk density | 0.024047 (6.1e-05) | 0.024066 (1.2e-05) | +0.30 |
| patch_pore, beta 3.0: wall over bulk | 0.88406 (0.011) | 0.88687 (0.0027) | +0.25 |
| patch_pore, beta 3.0: rim over bulk | 1.0601 (0.0092) | 1.074 (0.002) | +1.47 |
| patch_pore, beta 3.0: rim density | 0.0067214 (4.5e-05) | 0.0068225 (1.2e-05) | +2.15 |
| patch_pore, beta 3.0: bulk density | 0.0063478 (4.3e-05) | 0.0063528 (8.3e-06) | +0.12 |
| patch_pore, beta 4.0: wall over bulk | 0.90137 (0.025) | 0.92575 (0.0047) | +0.95 |
| patch_pore, beta 4.0: rim over bulk | 1.1911 (0.02) | 1.2352 (0.0037) | +2.19 |
| patch_pore, beta 4.0: rim density | 0.002162 (2.8e-05) | 0.002211 (6.5e-06) | +1.72 |
| patch_pore, beta 4.0: bulk density | 0.0018255 (2.9e-05) | 0.0017902 (4.9e-06) | -1.19 |

## Like for like, with the measured and with the pooled clean value

Clean cell, wall over bulk, pooled over beta 2 and 3: 0.99734 (0.00138).

| Layout | M7 (error) | Long runs, clean value of the same beta (error) | Clean value of the same beta | Long runs, pooled clean value (error) |
| --- | --- | --- | --- | --- |
| pin_m, beta 2.0 | 0.5300 (0.0057) | 0.5241 (0.0012) | 0.9975 (0.0014) | 0.5242 (0.0012) |
| pin_m, beta 3.0 | 0.5006 (0.014) | 0.4769 (0.003) | 0.9959 (0.0045) | 0.4762 (0.0022) |
| pin_m, beta 4.0 | 0.4033 (0.027) | 0.4830 (0.0094) | 0.9397 (0.014) | 0.4551 (0.0059) |
| pore_m, beta 2.0 | 0.8919 (0.0072) | 0.8949 (0.0022) | 0.9975 (0.0014) | 0.8951 (0.0022) |
| pore_m, beta 3.0 | 1.0450 (0.025) | 1.0013 (0.0057) | 0.9959 (0.0045) | 0.9999 (0.0037) |
| pore_m, beta 4.0 | 1.0977 (0.059) | 1.2509 (0.022) | 0.9397 (0.014) | 1.1786 (0.012) |

## Changeable edges next to the pins, like for like

Edges of pin_m by class: {'frozen': 257, 'wall': 54, 'near': 205, 'bulk': 2212}.

| beta | Edges | pin_m over clean of the same beta (error) | pin_m over clean pooled over beta 2 and 3 (error) | Clean over bulk, same beta | Clean over bulk, pooled |
| --- | --- | --- | --- | --- | --- |
| 2.0 | changeable (wall and near) | 0.772 (0.002) | 0.772 (0.002) | 0.9850 (0.0026) | 0.9841 (0.0024) |
| 2.0 | wall edges | 0.608 (0.006) | 0.616 (0.005) | 1.0039 (0.0101) | 0.9912 (0.0081) |
| 2.0 | near edges | 0.816 (0.003) | 0.816 (0.003) | 0.9801 (0.0029) | 0.9799 (0.0027) |
| 3.0 | changeable (wall and near) | 0.709 (0.006) | 0.704 (0.004) | 0.9769 (0.0070) | 0.9841 (0.0024) |
| 3.0 | wall edges | 0.597 (0.010) | 0.583 (0.007) | 0.9684 (0.0136) | 0.9912 (0.0081) |
| 3.0 | near edges | 0.738 (0.006) | 0.737 (0.004) | 0.9791 (0.0069) | 0.9799 (0.0027) |
| 4.0 | changeable (wall and near) | 0.743 (0.021) | 0.673 (0.009) | 0.8913 (0.0223) | 0.9841 (0.0024) |
| 4.0 | wall edges | 0.714 (0.032) | 0.570 (0.015) | 0.7911 (0.0286) | 0.9912 (0.0081) |
| 4.0 | near edges | 0.749 (0.021) | 0.702 (0.009) | 0.9177 (0.0238) | 0.9799 (0.0027) |

## Criteria of part 4

Verdict changed: none.

| M7 | Long runs |
| --- | --- |
| clean, beta 2.0: hot and ideal starts give the same mean energy (z = +1.01): pass | clean, beta 2.0: hot and ideal starts give the same mean energy (z = +0.06): pass |
| clean, beta 3.0: hot and ideal starts give the same mean energy (z = +1.28): pass | clean, beta 3.0: hot and ideal starts give the same mean energy (z = +0.46): pass |
| pore_s, beta 2.0: hot and ideal starts give the same mean energy (z = -0.41): pass | pore_s, beta 2.0: hot and ideal starts give the same mean energy (z = -0.69): pass |
| pore_s, beta 3.0: hot and ideal starts give the same mean energy (z = +0.25): pass | pore_s, beta 3.0: hot and ideal starts give the same mean energy (z = -0.49): pass |
| pore_m, beta 2.0: hot and ideal starts give the same mean energy (z = +0.13): pass | pore_m, beta 2.0: hot and ideal starts give the same mean energy (z = -0.53): pass |
| pore_m, beta 3.0: hot and ideal starts give the same mean energy (z = +0.88): pass | pore_m, beta 3.0: hot and ideal starts give the same mean energy (z = +1.17): pass |
| pore_l, beta 2.0: hot and ideal starts give the same mean energy (z = +1.80): pass | pore_l, beta 2.0: hot and ideal starts give the same mean energy (z = -1.68): pass |
| pore_l, beta 3.0: hot and ideal starts give the same mean energy (z = +1.97): pass | pore_l, beta 3.0: hot and ideal starts give the same mean energy (z = -0.81): pass |
| pin_m, beta 2.0: hot and ideal starts give the same mean energy (z = -0.42): pass | pin_m, beta 2.0: hot and ideal starts give the same mean energy (z = +0.59): pass |
| pin_m, beta 3.0: hot and ideal starts give the same mean energy (z = +0.79): pass | pin_m, beta 3.0: hot and ideal starts give the same mean energy (z = +0.28): pass |
| patch, beta 2.0: hot and ideal starts give the same mean energy (z = -0.41): pass | patch, beta 2.0: hot and ideal starts give the same mean energy (z = +1.46): pass |
| patch, beta 3.0: hot and ideal starts give the same mean energy (z = +0.31): pass | patch, beta 3.0: hot and ideal starts give the same mean energy (z = +0.15): pass |
| patch_pore, beta 2.0: hot and ideal starts give the same mean energy (z = +2.97): pass | patch_pore, beta 2.0: hot and ideal starts give the same mean energy (z = -0.27): pass |
| patch_pore, beta 3.0: hot and ideal starts give the same mean energy (z = -0.37): pass | patch_pore, beta 3.0: hot and ideal starts give the same mean energy (z = -1.39): pass |
| pinned region, beta 2.0: fewer mismatches next to the pinned tiles than in the same zone without them (ratio 0.530(0.006)): pass | pinned region, beta 2.0: fewer mismatches next to the pinned tiles than in the same zone without them (ratio 0.524(0.001)): pass |
| pinned region, beta 3.0: fewer mismatches next to the pinned tiles than in the same zone without them (ratio 0.501(0.014)): pass | pinned region, beta 3.0: fewer mismatches next to the pinned tiles than in the same zone without them (ratio 0.477(0.003)): pass |
