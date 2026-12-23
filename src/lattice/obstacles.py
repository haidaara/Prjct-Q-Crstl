"""M7: pores, pinned regions and fixed outlines cut from an ideal periodic cell.

An obstacle is a set of tiles chosen by a shape in the plane: every tile whose centre lies
inside. The same set makes a *pore* (the tiles are removed; its walls are open edges that
cost nothing, M3) or a *pinned region* (the tiles stay and never flip, so they keep imposing
the matching rule on their neighbours). A *patch* is the set of tiles inside a circle, taken
out of the cell and given a fixed outline with an open rim.

Shapes are plain tuples so that a layout can be written into a record:
    ("disc", fx, fy, radius)                    centre at fx * A1 + fy * A2 (cell fractions)
    ("ellipse", fx, fy, a, b, angle_degrees)    half axes a >= b, long axis turned by the angle

Everything here is checked when it is built (``check_layout``): the start state must be a
state of the model with the obstacle in it, otherwise a sampler would be silently wrong.
"""

from __future__ import annotations

import math

import numpy as np

from .state import E_PAR, TilingState

_E = np.array(E_PAR)


def cell_vectors(periods):
    """The two period vectors in the plane (rows)."""
    return np.array(periods, dtype=float) @ _E


def wrap(delta, periods):
    """Shortest periodic image of displacement(s) ``delta`` (k x 2). No periods: unchanged."""
    delta = np.atleast_2d(np.asarray(delta, dtype=float))
    if periods is None:
        return delta
    a = cell_vectors(periods)
    frac = delta @ np.linalg.inv(a)
    frac -= np.round(frac)
    best = frac @ a
    best_d = (best * best).sum(axis=1)
    for s1 in (-1, 0, 1):               # an oblique cell: the nearest image may be one step off
        for s2 in (-1, 0, 1):
            if s1 or s2:
                trial = (frac + (s1, s2)) @ a
                d = (trial * trial).sum(axis=1)
                better = d < best_d
                best[better], best_d[better] = trial[better], d[better]
    return best


def tile_centres(state):
    """Centre of every tile in the plane (serial order; absent tiles included)."""
    base = np.array(state.tile_base, dtype=float) @ _E
    return base + 0.5 * (_E[np.array(state.tile_i)] + _E[np.array(state.tile_j)])


def shape_centre(shape, periods):
    a = cell_vectors(periods)
    return shape[1] * a[0] + shape[2] * a[1]


def inside(shape, points, periods):
    """Which points lie inside the shape (nearest periodic image)."""
    d = wrap(np.asarray(points) - shape_centre(shape, periods), periods)
    if shape[0] == "disc":
        return (d * d).sum(axis=1) < shape[3] ** 2
    if shape[0] == "ellipse":
        _, _, _, a, b, angle = shape
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        x, y = d[:, 0] * c + d[:, 1] * s, -d[:, 0] * s + d[:, 1] * c
        return (x / a) ** 2 + (y / b) ** 2 < 1.0
    raise ValueError(f"Unknown shape {shape[0]!r}.")


def obstacle_tiles(state, shapes):
    """Serials of the present tiles inside any of the shapes, one list per shape. A tile
    inside two shapes belongs to the first."""
    centres = tile_centres(state)
    taken = np.array([not p for p in state.tile_present])
    out = []
    for shape in shapes:
        hit = inside(shape, centres, state.periods) & ~taken
        taken |= hit
        out.append([int(t) for t in np.nonzero(hit)[0]])
    return out


def walls(state, tile_sets):
    """For each tile set: the edges it shares with tiles outside it, as an array of midpoints
    in the plane (one image each) and the list of edge keys. Computed on the full tiling,
    before any tile is removed; the wall of an obstacle never moves afterwards."""
    out = []
    for tiles in tile_sets:
        members = set(tiles)
        keys = []
        for (low, family), on_edge in state.edge_tiles.items():
            if len(on_edge) == 2 and (on_edge[0] in members) != (on_edge[1] in members):
                keys.append((low, family))
        mids = np.array([np.array(low, dtype=float) @ _E + 0.5 * _E[family] for low, family in keys])
        out.append({"edges": keys, "midpoints": mids.reshape(-1, 2)})
    return out


def rim(state):
    """Open edges of a state as midpoints and keys (for a patch: its outline)."""
    keys = [edge for edge, on_edge in state.edge_tiles.items() if len(on_edge) == 1]
    mids = np.array([np.array(low, dtype=float) @ _E + 0.5 * _E[family] for low, family in keys])
    return {"edges": keys, "midpoints": mids.reshape(-1, 2)}


def round_patch(state, centre_fraction, radius):
    """The tiles of a periodic state whose centre lies within ``radius`` of the point
    fx * A1 + fy * A2, as a new state with a fixed outline (no periods). Each tile is moved
    to its image nearest the centre; tiles left hanging by fewer than two shared edges are
    dropped. The radius must stay below half the smallest width of
    the cell, or a tile would appear twice."""
    periods = state.periods
    a = cell_vectors(periods)
    centre = centre_fraction[0] * a[0] + centre_fraction[1] * a[1]
    area = abs(a[0, 0] * a[1, 1] - a[0, 1] * a[1, 0])
    width = min(area / np.hypot(*a[0]), area / np.hypot(*a[1]))
    if radius >= 0.5 * width - 1.0:
        raise ValueError(f"A patch of radius {radius} does not fit the cell (smallest width {width:.2f}).")
    centres = tile_centres(state)
    d = centres - centre
    near = wrap(d, periods)
    keep = (near * near).sum(axis=1) < radius * radius
    inv = np.linalg.inv(a)
    shift = np.rint((near - d) @ inv).astype(int)            # integer numbers of periods
    u, v = np.array(periods[0]), np.array(periods[1])
    faces = []
    for t in np.nonzero(keep)[0]:
        if not state.tile_present[t]:
            continue
        base = np.array(state.tile_base[t]) + shift[t, 0] * u + shift[t, 1] * v
        faces.append((tuple(int(x) for x in base), state.tile_i[t], state.tile_j[t]))
    while True:      # drop tiles that hang by fewer than two shared edges, until none is left
        patch = TilingState(faces, periods=None, index_offset=state.index_offset, four_level=True)
        keep_faces = [faces[t] for t in range(len(faces)) if len(patch.neighbours(t)) >= 2]
        if len(keep_faces) == len(faces):
            return patch
        faces = keep_faces


def check_layout(state):
    """Checks of a state with obstacles before it is used. Raises ValueError.

    * every vertex index is 1..4 (the model's states);
    * every edge has one or two tiles, every present tile is joined to the rest by shared
      edges (one connected piece), and no present tile is left with fewer than two shared edges
      (a tile hanging by one edge can never flip and only blurs the outline);
    * counts that replace the periodic ones (vertices = tiles, edges = 2 tiles): with open
      edges, 4 * tiles = 2 * shared edges + open edges, and Euler's relation
      vertices - edges + tiles = (pieces) - (holes) on a plane patch, = -(pores) on a torus.
    Returns the counts.
    """
    bad = [v for v in state.slot_vert if not 1 <= state.index(v) <= 4]
    if bad:
        raise ValueError(f"{len(bad)} vertices lie outside the four index levels.")
    present = [t for t in range(len(state.tile_base)) if state.tile_present[t]]
    shared = sum(1 for on_edge in state.edge_tiles.values() if len(on_edge) == 2)
    open_edges = sum(1 for on_edge in state.edge_tiles.values() if len(on_edge) == 1)
    if shared + open_edges != len(state.edge_tiles):
        raise ValueError("An edge with more than two tiles.")
    if 4 * len(present) != 2 * shared + open_edges:
        raise ValueError("Edge count does not match the tiles.")
    seen, stack = {present[0]}, [present[0]]
    while stack:
        for other in state.neighbours(stack.pop()):
            if other not in seen:
                seen.add(other)
                stack.append(other)
    if len(seen) != len(present):
        raise ValueError(f"The tiling falls into pieces: {len(seen)} of {len(present)} tiles joined.")
    hanging = [t for t in present if len(state.neighbours(t)) < 2]
    if hanging:
        raise ValueError(f"{len(hanging)} tiles hang by fewer than two edges.")
    pinned = [t for t in present if state.tile_pinned[t]]
    euler = state.n_vertices - len(state.edge_tiles) + len(present)
    return {"tiles": len(present), "vertices": state.n_vertices, "shared_edges": shared,
            "open_edges": open_edges, "pinned": len(pinned), "euler": euler}


def tidy_tiles(state, tiles):
    """Grow a tile set until removing it leaves no tile hanging by fewer than two shared
    edges and the rest in one piece (small islands are added to the set). Returns the set."""
    tiles = set(tiles)
    present = {t for t in range(len(state.tile_base)) if state.tile_present[t]}
    while True:
        rest = present - tiles
        hanging = {t for t in rest if sum(1 for o in state.neighbours(t) if o in rest) < 2}
        if hanging:
            tiles |= hanging
            continue
        # keep the largest piece
        todo, pieces = set(rest), []
        while todo:
            start = todo.pop()
            piece, stack = {start}, [start]
            while stack:
                for other in state.neighbours(stack.pop()):
                    if other in todo:
                        todo.discard(other)
                        piece.add(other)
                        stack.append(other)
            pieces.append(piece)
        if len(pieces) <= 1:
            return sorted(tiles)
        pieces.sort(key=len)
        for piece in pieces[:-1]:
            tiles |= piece


__all__ = ["cell_vectors", "check_layout", "inside", "obstacle_tiles", "rim", "round_patch",
           "shape_centre", "tidy_tiles", "tile_centres", "walls", "wrap"]
