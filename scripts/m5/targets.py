"""Published numbers that M5 is compared with, and the criteria, fixed before any production run.

Source: Tang and Jaric, PRB 41, 4524 (1990). Everything marked "figure" was read off the page
image at 500 dpi with the plot frame located in pixels (M5 research note, Sec. 2); the reading
error is given beside it. Nothing in this file may change after the first production chain.
"""
import math

BETAS = (0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 3.0, 3.5, 4.0)   # their grid, Sec. VI D

# Fig. 17 (p. 4540): energy per tile at beta = 1. Their error bars are about 0.001 (half
# height), the reading error 0.0005 (brain-map/01, 600 dpi).
FIG17 = {76: 0.1462, 304: 0.1600, 684: 0.1630, 199: 0.1542, 796: 0.1596, 521: 0.1574,
         1364: 0.1590, 3571: 0.1597}
FIG17_ERROR, FIG17_READING = 0.001, 0.0005
FIG17_SLOPE = -1.45          # e against 1/N along equal strain, both families (reading, +-0.1)


def eq_6_11(beta):
    """Energy per tile, infinite size, zero strain, 1 < beta < 4."""
    return (2 * beta - 1.3838) * math.exp(-2 * beta) + (2 * beta + 2.1820) * math.exp(-4 * beta)


def eq_6_12(beta):
    """The same for beta < 1."""
    return 0.3841 - 0.279 * beta + 0.0436 * beta ** 2 + 0.0164 * beta ** 3 - 0.0051 * beta ** 4


def published_energy(beta):
    return eq_6_12(beta) if beta < 1 else eq_6_11(beta)


def published_specific_heat(beta):
    """-beta^2 de/dbeta of the two fits (the curves of their Fig. 19)."""
    if beta < 1:
        d = -0.279 + 2 * 0.0436 * beta + 3 * 0.0164 * beta ** 2 - 4 * 0.0051 * beta ** 3
    else:
        d = ((2 - 2 * (2 * beta - 1.3838)) * math.exp(-2 * beta)
             + (2 - 4 * (2 * beta + 2.1820)) * math.exp(-4 * beta))
    return -beta * beta * d


ENERGY_ERROR = 0.0005        # "the error bar on all data points is about 0.5e-3" (p. 4540)

# Fig. 19 (p. 4540): specific heat, points with their error bars (reading error 0.003; no bar
# drawn where the symbol hides it: 0.005 taken).
FIG19 = {0.25: (0.015, 0.005), 0.5: (0.055, 0.005), 0.75: (0.109, 0.005), 1.0: (0.162, 0.005),
         1.25: (0.210, 0.008), 1.5: (0.244, 0.010), 1.75: (0.260, 0.012), 2.0: (0.272, 0.016),
         2.25: (0.263, 0.020), 2.5: (0.234, 0.012), 3.0: (0.157, 0.013), 3.5: (0.112, 0.012),
         4.0: (0.057, 0.005)}
FIG19_READING = 0.003

# Fig. 22 (p. 4541): slope of the phason fluctuation against ln N, times exp(2 beta), with the
# error bars drawn (reading error 0.01; bars below the symbol size: 0.015 taken).
FIG22 = {0.0: (0.220, 0.015), 0.25: (0.279, 0.015), 0.5: (0.330, 0.015), 0.75: (0.400, 0.015),
         1.0: (0.476, 0.015), 1.25: (0.562, 0.020), 1.5: (0.647, 0.025), 1.75: (0.737, 0.035),
         2.0: (0.802, 0.050), 2.25: (0.930, 0.070), 2.5: (1.002, 0.090), 3.0: (1.10, 0.30),
         3.5: (1.10, 0.40)}
FIG22_READING = 0.01

K_INFINITE, K_INFINITE_ERROR = 0.740, 0.032          # Table I
ENTROPY, ENTROPY_ERROR = 0.393, 0.002                # Eq. 6.14

# Exact values on the 29-tile cell (listing of 10 December; recomputed in the exit test).
CELL29_ENERGY_BETA1 = 0.146506
CELL29_SPECIFIC_HEAT_BETA1 = 0.11989
CELL29_ENTROPY_DIFFERENCE = math.log(13888 / 32) / 29
