"""Overlap with a reference, and all cheap measures of one state as a flat record."""

from ..lattice.checks import hexagon_census, index_histogram, outside_four_levels
from .clusters import c_cluster_density
from .fourier import peak_height
from .perp import (fitted_strain, mean_tile_strain, perp_width, resolve_strain, strain_norm,
                   window_report)
from .stars import ring_census
from .violations import violation_census

# Four peaks of the vertex set (indices m of Tang and Jaric Eq. 2.16), chosen as the brightest
# of the reference tiling at four different |Q|: heights 0.146, 0.214, 0.577, 0.814 of the
# maximum in an ideal tiling (window transform; scripts/m2/exit_test.py prints both).
DEFAULT_PEAKS = ((1, 1, 0, -1, 0), (1, 1, -1, -1, 0), (2, 1, -1, -2, 0), (3, 2, -2, -3, 0))


def overlap(state, reference):
    """Share of the reference's tiles that are in the state at the same place.

    THIS MEASURE NEEDS A REFERENCE. It is meaningful only where the tiling cannot move as a
    whole and has one lowest state: a fixed outline. On a periodic cell it is refused: the
    lowest energy is shared by many tilings (32 on the 29-tile cell) and flips can shift a
    tiling as a whole, so a perfectly healed cell can have overlap near zero.
    """
    if state.periods is not None or reference.periods is not None:
        raise ValueError("Overlap with a reference is not an order measure on a periodic cell.")
    ref = reference.face_set()
    return len(ref & state.face_set()) / len(ref)


def measure_all(state, peaks=DEFAULT_PEAKS, clusters=True, source="index"):
    """Flat dictionary of the order measures of one state, for run records.

    Every entry is unchanged by a shift of the whole tiling except ``perp_mean_x/y`` (the
    drift, reported for that reason) and ``window_outside_stored`` (given only for open
    patches, which cannot shift). Costs a few passes over the tiles; the C-cluster count is
    the slowest part and can be switched off.
    """
    out = {"n_tiles": state.n_tiles, "n_vertices": state.n_vertices}
    census = violation_census(state, source)
    for kind, count in census["counts"].items():
        out[f"violations_{kind}"] = count
    out["undecorated_tiles"] = census["undecorated_tiles"]
    histogram = index_histogram(state)
    out["index_values"] = len(histogram)
    out["index_outside_1_4"] = outside_four_levels(state)
    for k in range(1, 5):
        out[f"index_share_{k}"] = histogram.get(k, 0) / state.n_vertices
    width = perp_width(state)
    out["W2"] = width["W2"]
    out["perp_mean_x"], out["perp_mean_y"] = width["mean"]
    out["strain_norm"] = strain_norm(resolve_strain(state, "auto"))
    if state.periods is None:
        out["strain_fit_norm"] = strain_norm(fitted_strain(state)[0])
    out["strain_tiles_norm"] = strain_norm(mean_tile_strain(state)[0])
    for placement in ("minimax", "mean") + (("stored",) if state.periods is None else ()):
        try:
            report = window_report(state, placement)
        except ValueError:
            continue
        out[f"window_outside_{placement}"] = report["fraction"]
        if placement == "minimax":
            out["window_excess"] = report["excess"]
    rings = ring_census(state, source)
    out["foreign_star_fraction"] = rings["foreign_fraction"]
    hexagons = hexagon_census(state)
    out["hexagons"] = hexagons["hexagons"]
    out["flippable_fraction"] = hexagons["hexagons"] / state.n_vertices
    for m in peaks:
        out["peak_" + "_".join(str(x) for x in m)] = peak_height(state, m)
    if clusters:
        out["c_cluster_ratio"] = c_cluster_density(state)["ratio"]
    return out
