"""Unit tests of the M2 order measures (src/measures). Run: python -m pytest tests/m2 -q"""
import json
import random
import sys
from fractions import Fraction
from math import cos, pi, sin
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.lattice import checks  # noqa: E402
from src.lattice.approximant import make_approximant  # noqa: E402
from src.lattice.json_io import from_legacy  # noqa: E402
from src.lattice.state import E_PAR, E_PERP, FlipStatus, TilingState, is_thick, project  # noqa: E402
from src.measures import clusters, fourier, perp, stars, summary, violations  # noqa: E402

REFERENCE = ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json"
TAU = (1 + 5 ** 0.5) / 2
SMALL_CELLS = ((1, 1), (2, 1), (3, 2), (5, 3), (8, 5))


@pytest.fixture(scope="module")
def reference_data():
    return json.loads(REFERENCE.read_text(encoding="utf-8"))


@pytest.fixture()
def reference(reference_data):
    return from_legacy(reference_data)


def scramble(state, sweeps, seed=1):
    rng = random.Random(seed)
    n = state.n_vertices
    for _ in range(sweeps * n):
        state.flip(state.slot_vert[rng.randrange(n)])
    return state


def shifted_copy(state, d):
    """The same tiling moved as a whole by the integer vector d (and stored afresh)."""
    faces = [(tuple(a + b for a, b in zip(base, d)), i, j)
             for base, i, j in (state.face(t) for t in range(len(state.tile_base)))]
    new = TilingState(faces, periods=state.periods, index_offset=state.index_offset - sum(d),
                      metadata=state.metadata)
    new.index_range = state.index_range
    return new


def star_patch():
    """Five thick rhombi round the origin (the S star): the worked example of docs/m2/exit-test.md."""
    faces = [((0, 0, 0, 0, 0), min(a, (a + 1) % 5), max(a, (a + 1) % 5)) for a in range(5)]
    return TilingState(faces, index_offset=1, four_level=True)


# ------------------------------------------------------------------ strain and h~
@pytest.mark.parametrize("p,q", SMALL_CELLS)
def test_strain_from_periods_equals_tile_average_and_closed_form(p, q):
    state = make_approximant(p, q)
    exact = perp.strain_from_periods(state.periods)
    tiles, area = perp.mean_tile_strain(state)
    assert area == pytest.approx(checks.total_area(state))
    for a in range(2):
        for b in range(2):
            assert tiles[a][b] == pytest.approx(exact[a][b], abs=1e-12)
    # Tang and Jaric Eqs. 6.4-6.5 (not the printed 6.6): E_11 = -(Q^2 + PQ - P^2)/(P tau + Q)^2,
    # E_22 = tau E_11, E_12 = 0; E_21 = -2 sin(72) E_11 in the core's mirrored basis.
    e11 = -(q * q + p * q - p * p) / (p * TAU + q) ** 2
    assert exact[0][0] == pytest.approx(e11, abs=1e-12)
    assert exact[1][1] == pytest.approx(TAU * e11, abs=1e-12)
    assert exact[0][1] == pytest.approx(0, abs=1e-12)
    assert exact[1][0] == pytest.approx(-2 * sin(2 * pi / 5) * e11, abs=1e-12)


def test_strain_of_the_76_cell_matches_the_cross_check_numbers():
    e = perp.strain_from_periods(make_approximant(3, 2).periods)
    assert [round(x, 5) for row in e for x in row] == [-0.02129, 0.0, 0.04049, -0.03444]


@pytest.mark.parametrize("p,q", SMALL_CELLS)
def test_fluctuating_coordinate_is_periodic(p, q):
    state = make_approximant(p, q)
    columns = perp.perp_map(perp.strain_from_periods(state.periods))
    for period in state.periods:
        x, y = project(period, columns)
        assert abs(x) < 1e-12 and abs(y) < 1e-12
    x, y = project((1, 1, 1, 1, 1), columns)
    assert abs(x) < 1e-12 and abs(y) < 1e-12


def test_hand_example_star_of_five_thick_tiles():
    state = star_patch()
    width = perp.perp_width(state)
    # centre at h = 0, five vertices at |h| = 1, five at |e_a + e_(a+1)| = 2 cos 72 = 1/tau
    assert width["n"] == 11
    assert width["W2"] == pytest.approx((5 + 5 / TAU ** 2) / 11)
    assert width["mean"] == pytest.approx((0, 0), abs=1e-12)
    strain, area = perp.mean_tile_strain(state)
    assert area == pytest.approx(5 * sin(2 * pi / 5))
    assert perp.strain_norm(strain) < 1e-12          # five-fold symmetric: no slope
    assert perp.strain_norm(perp.fitted_strain(state)[0]) < 1e-12
    assert violations.violation_counts(state) == {"single": 0, "double": 0, "mixed": 0, "undecorated_edges": 0}
    assert stars.PENROSE_RINGS[stars.ring(state, (0, 0, 0, 0, 0))] == "S"
    assert perp.window_report(state, "minimax")["outside"] == 0
    # diffraction by the slow direct sum
    q = np.array([0.7, -1.3])
    direct = abs(sum(np.exp(1j * (q @ np.array(project(v)))) for v in state.slot_vert)) ** 2 / 121
    assert fourier.structure_factor(state, [q])[0] == pytest.approx(direct)


def test_ideal_width_closed_form():
    pentagon = (2 + cos(2 * pi / 5)) / 6            # mean of |x|^2 over a pentagon of circumradius 1
    expected = pentagon * (1 + TAU ** 4) / (1 + TAU ** 2)
    assert perp.ideal_width() == pytest.approx(expected)
    assert expected == pytest.approx(0.8354, abs=5e-5)


def test_tile_gradient_maps_the_edges():
    for i in range(5):
        for j in range(i + 1, 5):
            g = perp.tile_gradient(i, j)
            for a in (i, j):
                image = (g[0][0] * E_PAR[a][0] + g[0][1] * E_PAR[a][1], g[1][0] * E_PAR[a][0] + g[1][1] * E_PAR[a][1])
                assert image == pytest.approx(E_PERP[a])


# ------------------------------------------------------------------ reference tiling
def test_reference_window_width_and_strain(reference):
    for placement in ("stored", "mean", "minimax"):
        report = perp.window_report(reference, placement)
        assert report["outside"] == 0 and report["excess"] < 0, placement
    assert perp.window_report(reference, (0.0, 0.0))["outside"] == 629      # without the grid shifts
    width = perp.perp_width(reference)
    assert width["W2"] == pytest.approx(perp.ideal_width(), abs=0.01)
    assert perp.strain_norm(perp.fitted_strain(reference)[0]) < 1e-3
    assert perp.strain_norm(perp.mean_tile_strain(reference)[0]) < 0.02


def test_reference_has_exactly_the_eight_penrose_rings(reference):
    census = stars.ring_census(reference)
    assert not census["foreign"]
    old = checks.vertex_type_census(reference)
    assert census["open"] == old.pop("open")
    assert dict(census["names"]) == old
    for (edges, doubles), (name, frequency) in checks.VERTEX_TYPES.items():
        assert census["names"][name] / census["closed"] == pytest.approx(frequency, abs=0.01)
    # the ring carries the number of tiles of the old name
    for r, name in stars.PENROSE_RINGS.items():
        edges = next(e for (e, d), (n, f) in checks.VERTEX_TYPES.items() if n == name)
        assert len(r) == edges and sum(angle for angle, role in r) == 10


def test_reference_violations_and_transported_arrows(reference):
    census = violations.violation_census(reference)
    assert census["counts"] == {"single": 0, "double": 0, "mixed": 0, "undecorated_edges": 0}
    assert census["shared_edges"] == 8637
    assert violations.decorate_from_index(reference) == 0
    assert violations.violation_counts(reference, "stored") == census["counts"]
    # A flip with arrows carried by the tiles costs 8 inside the patch (9 December prototype):
    # 2 reversed pairs and 6 mixed edges.
    rng = random.Random(5)
    for vertex in rng.sample(reference.flippable_vertices(), 60):
        status, centre = reference.flip(vertex)
        assert status is FlipStatus.DONE
        c = violations.violation_counts(reference, "stored")
        assert c["mixed"] == 6 and c["single"] + c["double"] == 2 and 0 in (c["single"], c["double"])
        assert violations.violation_counts(reference)["single"] in (1, 2)     # index arrows: cost 2 (1 at the rim)
        reference.flip(centre)


def test_reference_peaks_match_the_window_transform(reference):
    assert fourier.structure_factor(reference, [(0.0, 0.0)])[0] == pytest.approx(1.0)
    for m in summary.DEFAULT_PEAKS:
        assert fourier.peak_height(reference, m) == pytest.approx(fourier.ideal_peak_height(reference, m), abs=0.01)
    profile = fourier.peak_profile(reference, (2, 1, -1, -2, 0), 0.2, 16)
    assert abs(profile["max_offset"][0]) <= 0.0125 and abs(profile["max_offset"][1]) <= 0.0125
    # width set by the patch size (about 60 edges): 2 pi * 0.89 / 60 = 0.09
    assert 0.05 < profile["fwhm_x"] < 0.15 and 0.05 < profile["fwhm_y"] < 0.15


def test_reference_c_clusters(reference):
    jacks = stars.ring_census(reference)["names"]["J"]
    result = clusters.c_cluster_density(reference)
    assert result["count"] == 938 and result["count"] <= jacks == 995
    assert 0.85 < result["ratio"] < 1.0
    for vertex in clusters.c_cluster_centres(reference)[:50]:
        assert stars.PENROSE_RINGS[stars.ring(reference, vertex)] == "J"


def test_c_cluster_template_shape():
    assert len(clusters.CORE) == 7 and sum(is_thick(i, j) for _, i, j in clusters.CORE) == 5
    assert len(clusters.TEMPLATES) == 10
    for outline in clusters.SIDE_HEXAGONS:
        for filling in clusters.hexagon_fillings(outline):
            assert sum(is_thick(i, j) for _, i, j in filling) == 2 and len(filling) == 3


def test_overlap_needs_an_open_patch(reference, reference_data):
    other = from_legacy(reference_data)
    assert summary.overlap(reference, other) == 1.0
    for tile in range(len(other.tile_base)):
        other.pin(tile, False)
    other.flip(other.flippable_vertices()[0])
    assert summary.overlap(other, reference) == pytest.approx(1 - 3 / 4406)
    with pytest.raises(ValueError):
        summary.overlap(make_approximant(2, 1), make_approximant(2, 1))


# ------------------------------------------------------------------ periodic cells
@pytest.mark.parametrize("p,q", SMALL_CELLS)
def test_ground_state_of_a_cell(p, q):
    state = make_approximant(p, q)
    census = violations.violation_census(state)
    assert census["counts"] == {"single": 2, "double": 0, "mixed": 0, "undecorated_edges": 0}
    assert sum(census["single_by_family"]) == 2 and max(census["single_by_family"]) == 1
    assert perp.window_report(state, "stored")["outside"] == 0
    report = perp.window_report(state, "minimax")
    assert report["outside"] == 0 and report["excess"] < 0
    centres = clusters.c_cluster_centres(state)
    assert clusters.c_cluster_density(state)["ratio"] <= 1.0
    if len(state.faces) < clusters.CLUSTER_TILES:
        assert centres == []            # the 11-tile cell cannot hold a 13-tile cluster


def test_c_clusters_have_thirteen_different_tiles():
    """Independent review of M2, F1: on a small cell the template must not reuse tiles."""
    for p, q in ((1, 1), (2, 1), (3, 2), (5, 3)):
        state = make_approximant(p, q)
        for centre in clusters.c_cluster_centres(state):
            sets = []
            for core, sides in clusters.TEMPLATES:
                keys = clusters._present(state, centre, core)
                if keys is None:
                    continue
                for side in sides:
                    keys = keys + next(k for k in (clusters._present(state, centre, f) for f in side) if k)
                sets.append(set(keys))
            assert any(len(k) == 13 for k in sets)
    assert clusters.c_cluster_centres(make_approximant(1, 1)) == []


def test_single_arrow_points_to_the_obtuse_end(reference):
    """Tang and Jaric 1990 Fig. 1(a), de Bruijn 1981 Fig. 1 (References note 14)."""
    seen = 0
    for edge, tiles in reference.edge_tiles.items():
        low, family = edge
        high = tuple(c + (k == family) for k, c in enumerate(low))
        for serial in tiles:
            kind, head = violations.arrow_on_edge(reference, serial, edge,
                                                  violations.tile_bit(reference, serial))
            if kind != "S":
                continue
            corner = reference.tile_corners[serial].index(low if head == "low" else high)
            thick = is_thick(reference.tile_i[serial], reference.tile_j[serial])
            # thick: 108 degrees at corners 1 and 2; thin: 144 degrees at corners 0 and 3
            assert (corner in (1, 2)) == thick
            seen += 1
    assert seen > 8000


def test_every_shift_set_gives_an_ideal_cut_with_two_mismatches():
    rng = random.Random(2)
    for _ in range(25):
        shifts = [Fraction(rng.randrange(1, d), d) for d in (1009, 1013, 1019, 1021)]
        state = make_approximant(3, 2, shifts)
        assert perp.window_report(state, "stored")["outside"] == 0
        assert perp.window_report(state, "minimax")["excess"] < 0
        assert violations.violation_counts(state)["single"] == 2


def test_measures_do_not_change_under_a_shift_of_the_whole_tiling():
    state = scramble(make_approximant(5, 3), 3, seed=4)
    d = (0, 0, 1, 0, -1)                       # not a period
    moved = shifted_copy(state, d)
    assert moved.face_set() != state.face_set()
    a, b = summary.measure_all(state), summary.measure_all(moved)
    columns = perp.perp_map(perp.strain_from_periods(state.periods))
    jump = project(d, columns)
    assert b["perp_mean_x"] - a["perp_mean_x"] == pytest.approx(jump[0])
    assert b["perp_mean_y"] - a["perp_mean_y"] == pytest.approx(jump[1])
    assert abs(jump[0]) + abs(jump[1]) > 0.1
    for key in a:
        if not key.startswith("perp_mean"):
            assert a[key] == pytest.approx(b[key], abs=1e-9), key
    sa, sb = fourier.phason_spectrum(state), fourier.phason_spectrum(moved)
    for x, y in zip(sa, sb):
        assert x["power"] == pytest.approx(y["power"], rel=1e-9)


def test_measures_do_not_depend_on_the_stored_periodic_image():
    state = scramble(make_approximant(3, 2), 2, seed=6)
    u, v = state.periods
    faces = []
    for t in range(len(state.tile_base)):
        base, i, j = state.face(t)
        k, l = (t % 3) - 1, (t % 5) - 2
        faces.append((tuple(b + k * x + l * y for b, x, y in zip(base, u, v)), i, j))
    other = TilingState(faces, periods=state.periods, index_offset=0, four_level=True, metadata=state.metadata)
    a, b = summary.measure_all(state), summary.measure_all(other)
    for key in a:
        assert a[key] == pytest.approx(b[key], abs=1e-9), key


def test_violation_count_equals_the_m1_counter_on_a_walk():
    state = make_approximant(5, 3)
    rng = random.Random(1)
    seen = set()
    for _ in range(30):
        for _ in range(150):
            state.flip(state.slot_vert[rng.randrange(state.n_vertices)])
        c = violations.violation_counts(state)
        assert c["single"] == len(checks.single_arrow_violations(state))
        assert c["double"] == c["mixed"] == c["undecorated_edges"] == 0
        assert c["single"] % 2 == 0
        seen.add(c["single"])
    assert len(seen) > 5


def test_scrambled_cell_is_worse_on_every_measure():
    ideal = summary.measure_all(make_approximant(8, 5))
    hot = summary.measure_all(scramble(make_approximant(8, 5), 100, seed=3))
    assert hot["violations_single"] > 50 * ideal["violations_single"]
    assert hot["W2"] > ideal["W2"] + 0.4
    assert ideal["window_excess"] < 0 < hot["window_excess"]
    assert ideal["window_outside_minimax"] == 0 and hot["window_outside_mean"] > 0.2
    assert ideal["foreign_star_fraction"] < 0.02 < 0.3 < hot["foreign_star_fraction"]
    assert hot["c_cluster_ratio"] < 0.2 < 0.9 < ideal["c_cluster_ratio"]
    for m in summary.DEFAULT_PEAKS[2:]:
        key = "peak_" + "_".join(str(x) for x in m)
        assert hot[key] < ideal[key] - 0.1
    assert hot["index_values"] == ideal["index_values"] == 4          # says nothing in four-level mode
    assert hot["strain_norm"] == pytest.approx(ideal["strain_norm"])  # flips cannot change it
    assert hot["strain_tiles_norm"] == pytest.approx(ideal["strain_tiles_norm"])


def test_unrestricted_control_spreads_the_index_and_loses_decorations(reference_data):
    state = from_legacy(reference_data, four_level=False)
    state.index_range = None
    scramble(state, 3, seed=8)
    record = summary.measure_all(state, clusters=False)
    assert record["index_values"] > 4 and record["index_outside_1_4"] > 0
    assert record["undecorated_tiles"] > 0 and record["violations_undecorated_edges"] > 0
    with pytest.raises(ValueError):
        violations.weighted_violations(state)
    assert perp.window_report(state, "mean")["no_window"] == record["index_outside_1_4"]


def test_old_census_mislabels_scrambled_stars():
    state = scramble(make_approximant(8, 5), 20, seed=9)
    mislabelled = 0
    for vertex in state.slot_vert:
        r = stars.ring(state, vertex)
        edges = state.edges_at(vertex)
        if state.index(vertex) in (1, 4):
            doubles = len(edges)
        else:
            doubles = sum(1 for family, sign in edges if state.index(vertex) + sign in (1, 4))
        if (len(edges), doubles) in checks.VERTEX_TYPES and r not in stars.PENROSE_RINGS:
            mislabelled += 1
    assert mislabelled > 0


def test_weighted_violations_is_the_bond_sum(reference):
    violations.decorate_from_index(reference)
    reference.flip(next(v for v in reference.flippable_vertices()))
    c = violations.violation_counts(reference, "stored")
    assert violations.weighted_violations(reference, 1.0, 10.0, 100.0, "stored") == \
        c["single"] + 10 * c["double"] + 100 * c["mixed"]


# ------------------------------------------------------------------ strain field
def test_local_strain_whole_patch_and_pore(reference):
    centre = [(sum(project(v)[k] for v in reference.slot_vert) / reference.n_vertices) for k in (0, 1)]
    (c, strain, cover), = perp.local_strain(reference, [centre], 1000.0, min_cover=0.0)
    whole, _ = perp.mean_tile_strain(reference)
    assert [x for row in strain for x in row] == pytest.approx([x for row in whole for x in row])
    (_, inner, cover_before), = perp.local_strain(reference, [centre], 6.0)
    assert 0.9 < cover_before < 1.1 and perp.strain_norm(inner) < 0.1
    # cut a pore round the centre: the mean runs over what is left, and reports its cover
    for t in range(len(reference.tile_base)):
        x, y = perp._tile_centre(reference, t)
        if (x - centre[0]) ** 2 + (y - centre[1]) ** 2 < 16:
            reference.remove_tile(t)
    (_, holed, cover_after), = perp.local_strain(reference, [centre], 6.0)
    assert cover_after < cover_before - 0.3 and holed is not None
    (_, none, tiny), = perp.local_strain(reference, [centre], 4.5)
    assert none is None and tiny < 0.5


def test_strain_field_of_a_cell_averages_to_zero():
    state = scramble(make_approximant(8, 5), 20, seed=2)
    everything, _ = perp.mean_tile_strain(state, range(len(state.tile_base)))
    cell = perp.strain_from_periods(state.periods)
    assert max(abs(everything[a][b] - cell[a][b]) for a in range(2) for b in range(2)) < 1e-12
    field = perp.strain_field(state, radius=4.0)
    assert len(field) > 4 and all(s is not None for _, s, _ in field)
    assert max(perp.strain_norm(s) for _, s, _ in field) > 0.05       # a scrambled cell has local slopes


def test_local_strain_refuses_a_disc_wider_than_half_the_cell():
    """One image per tile is used, so a disc above half the shortest side would miss tiles
    (independent review of M2, F2)."""
    state = make_approximant(3, 2)
    r = perp.cell_matrix(state.periods)
    shortest = min((r[0][k] ** 2 + r[1][k] ** 2) ** 0.5 for k in range(2))
    (_, strain, cover), = perp.local_strain(state, [(0.0, 0.0)], 0.49 * shortest)
    assert strain is not None and 0.9 < cover < 1.1
    with pytest.raises(ValueError):
        perp.local_strain(state, [(0.0, 0.0)], 0.51 * shortest)


# ------------------------------------------------------------------ Fourier
def test_stiffness_normalisation_on_a_synthetic_field():
    """Gaussian field with <|h_j(q)|^2> = A/(K q^2) on a square grid: the estimator returns K."""
    rng = np.random.default_rng(0)
    size, k_true = 24, 0.74
    xs, ys = np.meshgrid(np.arange(size), np.arange(size), indexing="ij")
    r = np.stack([xs.ravel(), ys.ravel()], axis=1).astype(float)
    area = n = size * size
    modes = [(a, b) for a in range(0, 4) for b in range(-3, 4) if (a, b) > (0, 0)]
    estimates = []
    for _ in range(300):
        h = np.zeros((n, 2))
        for a, b in modes:
            q = 2 * pi * np.array([a, b]) / size
            amp = (rng.normal(size=2) + 1j * rng.normal(size=2)) * (area / (k_true * (q @ q)) / 2) ** 0.5
            h += 2 * np.real(amp[None, :] * np.exp(1j * (r @ q))[:, None]) / area
        q = 2 * pi * np.array([1, 0]) / size
        estimates.append(fourier.mode_power(h - h.mean(axis=0), r, q))
    k = fourier.stiffness_from_power(float(q @ q), float(np.mean(estimates)), n, area)
    assert k == pytest.approx(k_true, rel=0.1)


@pytest.mark.parametrize("p,q", ((3, 2), (8, 5)))
def test_cell_peaks_sit_on_reciprocal_vectors_and_match_the_window(p, q):
    state = make_approximant(p, q)
    r = perp.cell_matrix(state.periods)
    for m in summary.DEFAULT_PEAKS:
        qv = fourier.peak_vector(state, m)
        for k, period in enumerate(state.periods):
            phase = qv[0] * r[0][k] + qv[1] * r[1][k]
            assert phase == pytest.approx(2 * pi * sum(a * b for a, b in zip(m, period)), abs=1e-9)
        tolerance = 0.03 if state.n_tiles < 100 else 0.01
        assert fourier.peak_height(state, m) == pytest.approx(fourier.ideal_peak_height(state, m), abs=tolerance)


def test_spectrum_wavevectors_are_reciprocal():
    state = make_approximant(5, 3)
    r = np.array(perp.cell_matrix(state.periods))
    for (m1, m2), q in fourier.small_wavevectors(state, 2):
        assert q @ r[:, 0] == pytest.approx(2 * pi * m1, abs=1e-9)
        assert q @ r[:, 1] == pytest.approx(2 * pi * m2, abs=1e-9)
    assert len(fourier.phason_spectrum(state, 2)) == 12


def test_surface_transform_is_the_integral_over_the_tiles():
    state = scramble(make_approximant(3, 2), 5, seed=3)
    arrays = fourier.surface_arrays(state)
    r0, ei, ej, h0, gi, gj, area = arrays
    assert area.sum() == pytest.approx(fourier.cell_area(state))
    (_, q), = fourier.small_wavevectors(state, 2)[4:5]
    n = 30
    s, t = (x.ravel() for x in np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n, indexing="ij"))
    total = 0
    for k in range(len(r0)):
        pts = r0[k] + np.outer(s, ei[k]) + np.outer(t, ej[k])
        values = h0[k] + np.outer(s, gi[k]) + np.outer(t, gj[k])
        total = total + (values * np.exp(-1j * (pts @ q))[:, None]).sum(axis=0) * area[k] / len(s)
    assert fourier.surface_power(arrays, q, 0.0) == pytest.approx(float((abs(total) ** 2).sum()), rel=1e-3)
    # a constant added to h~ drops out on a reciprocal vector
    shifted = (r0, ei, ej, h0 + np.array([0.7, -0.3]), gi, gj, area)
    assert fourier.surface_power(shifted, q, 0.0) == pytest.approx(fourier.surface_power(arrays, q, 0.0), rel=1e-9)


def test_smoothing_factor_of_the_jeong_steinhardt_kernel():
    assert fourier.smoothing_factor(0.0) == 1.0
    # (1/3) * integral_0^3 J_0 = 1.387567 / 3 (tabulated integral of the Bessel function)
    assert fourier.smoothing_factor(1.5, 2.0) == pytest.approx(1.387567 / 3, abs=1e-5)
    assert fourier.smoothing_factor(1.5, 0.0) == 1.0


def test_surface_spectrum_does_not_change_under_a_shift():
    state = scramble(make_approximant(5, 3), 3, seed=4)
    moved = shifted_copy(state, (0, 0, 1, 0, -1))
    for x, y in zip(fourier.phason_spectrum(state, 2, "surface", 2.0), fourier.phason_spectrum(moved, 2, "surface", 2.0)):
        assert x["power"] == pytest.approx(y["power"], rel=1e-9)
    # long waves: both estimators see the same surface
    a = fourier.phason_spectrum(state, 1)[0]
    b = fourier.phason_spectrum(state, 1, "surface", 0.0)[0]
    assert a["K"] == pytest.approx(b["K"], rel=0.15)


def test_counts_do_not_depend_on_the_single_arrow_direction(reference, monkeypatch):
    """Turning every single arrow round (the acute-end rule used until 10 December 2026)
    leaves the single, double and mixed counts unchanged, for both decoration sources."""
    states = [reference, scramble(reference.copy(), 3, seed=4),
              make_approximant(2, 1), make_approximant(5, 3),
              scramble(make_approximant(3, 2), 20, seed=5),
              scramble(make_approximant(8, 5), 10, seed=6)]
    for state in states:
        violations.decorate_from_index(state)
    scrambled_stored = scramble(reference.copy(), 0, seed=0)
    violations.decorate_from_index(scrambled_stored)
    scramble(scrambled_stored, 3, seed=7)              # arrows travel with the tiles
    states.append(scrambled_stored)
    new = [violations.violation_census(s, source)["counts"] for s in states for source in ("index", "stored")]
    original = violations.arrow_on_edge

    def reversed_single(state, serial, edge, bit):
        kind, head = original(state, serial, edge, bit)
        return (kind, head) if kind == "D" else (kind, "high" if head == "low" else "low")

    monkeypatch.setattr(violations, "arrow_on_edge", reversed_single)
    old = [violations.violation_census(s, source)["counts"] for s in states for source in ("index", "stored")]
    assert new == old
    assert any(c["mixed"] > 0 for c in new) and any(c["single"] > 2 for c in new)
