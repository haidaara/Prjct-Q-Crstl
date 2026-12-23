"""Keep a local Penrose flip in the same integer lift as its boundary."""

from collections import defaultdict, deque
from numbers import Integral

import numpy as np


_ANGLES = np.arange(5) * (2 * np.pi / 5)
PENROSE_PROJECTION = np.array([np.cos(_ANGLES), -np.sin(_ANGLES)])
# The bundled polygons are saved to six decimal places.
VERTEX_TOLERANCE = 2e-6


def vertex_key(vertex):
    return tuple(round(float(value), 10) for value in vertex)


def lattice_corners(indices, families):
    corners = np.tile(indices, (4, 1))
    corners[[1, 3], families[0]] -= 1
    corners[[2, 3], families[1]] -= 1
    return corners


def lift_face(vertices, corner_map):
    """Read the maximal corner and edge families of a lifted unit face."""
    corners = np.asarray([corner_map[vertex_key(vertex)] for vertex in vertices])
    upper = corners.max(axis=0)
    span = upper - corners.min(axis=0)
    families = tuple(np.flatnonzero(span).tolist())
    if len(families) != 2 or np.any(span > 1):
        raise ValueError("The flipped rhombus is not a unit lattice face.")
    if set(map(tuple, corners)) != set(map(tuple, lattice_corners(upper, families))):
        raise ValueError("The flipped rhombus has inconsistent lattice corners.")
    return upper, families


def _edge_steps(edges, directions):
    errors = np.linalg.norm(edges[:, None, :] - directions, axis=2)
    nearest = np.argmin(errors, axis=1)
    # Both endpoints of a stored edge can be rounded.
    if not np.all(errors[np.arange(len(edges)), nearest] <= 2 * VERTEX_TOLERANCE):
        raise ValueError("An edge does not follow a projected lattice direction.")
    return nearest


def _walk_edges(edges, known, directions):
    graph = defaultdict(list)
    for start, end in edges:
        graph[start].append(end)
        graph[end].append(start)

    pending = deque(vertex for vertex in graph if vertex in known)
    visited = set()
    while pending:
        start = pending.popleft()
        if start in visited:
            continue
        visited.add(start)
        ends = graph[start]
        steps = _edge_steps(np.asarray(ends) - start, directions)
        for end, step in zip(ends, steps):
            corner = known[start].copy()
            corner[step % 5] += 1 if step < 5 else -1
            if end in known:
                if not np.array_equal(known[end], corner):
                    raise ValueError("Edge walks disagree on a shared lattice corner.")
            else:
                known[end] = corner
                pending.append(end)


def _stored_corners(tile, projection, origin, directions):
    """Use a stored anchor only if it projects onto all four current vertices."""
    indices = tile.get("lattice_coords")
    if not isinstance(indices, (tuple, list)) or len(indices) != 5:
        return {}
    if not all(isinstance(index, Integral) and not isinstance(index, bool) for index in indices):
        return {}

    vertices = np.asarray(tile["vertices"], dtype=float)
    try:
        steps = _edge_steps(np.roll(vertices, -1, axis=0) - vertices, directions)
    except ValueError:
        return {}
    families = tuple(sorted(set((steps % 5).tolist())))
    if len(families) != 2:
        return {}
    corners = lattice_corners(indices, families)
    projected = corners @ projection.T + origin
    errors = np.linalg.norm(vertices[:, None, :] - projected, axis=2)
    nearest = np.argmin(errors, axis=1)
    if len(set(nearest)) != 4 or not np.all(errors[np.arange(4), nearest] <= VERTEX_TOLERANCE):
        return {}
    return {vertex_key(vertex): corners[index] for vertex, index in zip(vertices, nearest)}


def _anchor_offset(tiles, adjacency, nearby, relative, projection, origin, directions):
    """Find a shared anchor, expanding across old polygons if local tags are stale."""
    frontier = set(nearby)
    visited = set()
    while frontier:
        offsets = set()
        for tile_id in frontier:
            stored = _stored_corners(tiles[tile_id], projection, origin, directions)
            offsets.update(tuple(corner - relative[v]) for v, corner in stored.items() if v in relative)
        if len(offsets) > 1:
            raise ValueError("Shared boundary vertices disagree on absolute lattice coordinates.")
        if offsets:
            return np.asarray(offsets.pop())

        # Extend the relative lift by one shell for older snapshots with stale labels.
        edges = []
        for tile_id in frontier:
            vertices = [vertex_key(vertex) for vertex in tiles[tile_id]["vertices"]]
            edges.extend(zip(vertices, vertices[1:] + vertices[:1]))
        _walk_edges(edges, relative, directions)
        visited.update(frontier)
        frontier = {
            int(neighbor)
            for tile_id in frontier
            for neighbor in adjacency.get(str(tile_id), adjacency.get(tile_id, ()))
        } - visited
    raise ValueError("No consistent lattice anchor is connected to the flip.")


def lift_hexagon(tiles, adjacency, edges, interior, nearby, projection, origin):
    """Lift the old hexagon and find the new interior corner of its unit cube."""
    if not any(tiles[i].get("lattice_coords") is not None for i in nearby):
        if not any(tile.get("lattice_coords") is not None for tile in tiles):
            return None  # A geometry-only tiling has no absolute coordinate convention.

    directions = np.concatenate((projection.T, -projection.T))
    relative = {vertex_key(interior): np.zeros(5, dtype=int)}
    _walk_edges(edges, relative, directions)
    corners = np.asarray(list(relative.values()))
    lower, upper = corners.min(axis=0), corners.max(axis=0)
    span = upper - lower
    if len(relative) != 7 or len(set(map(tuple, corners))) != 7 or np.count_nonzero(span) != 3 or np.any(span > 1):
        raise ValueError("The hexagon does not lift to seven corners of a unit cube.")
    # The walk starts at the old interior, so it is zero in relative coordinates.
    opposite = lower + upper
    if any(np.array_equal(corner, opposite) for corner in corners):
        raise ValueError("The opposite cube corner is already present.")

    offset = _anchor_offset(tiles, adjacency, nearby, relative.copy(), projection, origin, directions)
    absolute = {vertex: corner + offset for vertex, corner in relative.items()}
    for vertex, corner in absolute.items():
        if np.linalg.norm(projection @ corner + origin - vertex) > VERTEX_TOLERANCE:
            raise ValueError("The anchored lift disagrees with the old polygon.")
    return absolute, opposite + offset
