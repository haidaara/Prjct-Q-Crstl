"""M9: how far a front has to go to reach each place of a periodic cell.

The front of M8 runs outward from the seed line s = 0 (along the first period, through the
origin) on both sides, and the two mirror fronts meet at half the height. Its cold end reaches a
place at distance y when it has gone y. Here the distance is replaced by an *arrival length* A:

* ``straight``: A = y. The temperature takes no notice of obstacles.
* ``bent``: A = length of the shortest way from the seed line to the place that does not cross the
  obstacle. This is a front that advances everywhere at the same speed along its own normal and
  has to go round the obstacle: behind it two arms meet on the axis.

The obstacle is a convex shape (``shape_outline``) that lies on the side s > 0. Points inside it take
the value of the nearest point of its outline (a few hexagon centres next to a pore wall lie just
inside the shape by which its tiles were chosen).

The table holds A on a grid of the two fractions along the periods; between grid points the
kernel interpolates linearly.
"""

from __future__ import annotations

import math
import numbers
from collections import namedtuple

import numpy as np

from .arguments import whole
from .obstacles import cell_vectors

ArrivalMap = namedtuple("ArrivalMap", "periods table")


def frame(periods):
    """(unit vector along the seed line, normal, breadth, height) of a cell, as in M8."""
    u, v = cell_vectors(periods)
    breadth = float(np.hypot(*u))
    along, normal = u / breadth, np.array([-u[1], u[0]]) / breadth
    height = float(v @ normal)
    return along, normal, breadth, abs(height)


def shape_outline(shape, periods, corners=720):
    """A disc or ellipse of M7 as a polygon, counterclockwise in the frame (along, across), with its
    centre: (centre across, centre along, corners relative to the centre)."""
    along, normal, _, height = frame(periods)
    a = cell_vectors(periods)
    sizes = {"disc": shape[3:4], "ellipse": shape[3:5]}.get(shape[0], ())
    if not all(isinstance(x, numbers.Real) and not isinstance(x, (bool, np.bool_)) and math.isfinite(x) for x in shape[1:]):
        raise ValueError(f"A shape is a name and finite numbers, not {shape!r}.")
    if not all(x > 0 for x in sizes):
        raise ValueError(f"The size of an obstacle must be positive: {shape!r}.")
    centre = shape[1] * a[0] + shape[2] * a[1]
    angle = np.arange(corners) * 2 * math.pi / corners
    if shape[0] == "disc":
        points = shape[3] * np.stack([np.cos(angle), np.sin(angle)], axis=1)
    elif shape[0] == "ellipse":
        _, _, _, p, q, turn = shape
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        flat = np.stack([p * np.cos(angle), q * np.sin(angle)], axis=1)
        points = flat @ np.array([[c, s], [-s, c]])
    else:
        raise ValueError(f"Unknown shape {shape[0]!r}.")
    out = np.stack([points @ along, points @ normal], axis=1)
    x, y = out.T
    if np.sum(x * np.roll(y, -1) - y * np.roll(x, -1)) < 0:
        out = out[::-1]
    across = float(centre @ normal)
    across -= height * math.floor(across / height + 0.5)
    return across, float(centre @ along), out


def _round_one_side(points, targets, base):
    """Length of the way that goes up to the rightmost corner of the polygon, along it, and off on
    the tangent to each target. ``base``: distance of the origin from the seed line."""
    x, y = points.T
    k0 = max(np.flatnonzero(x >= x.max() - 1e-12), key=lambda k: y[k])
    chain = np.roll(points, -k0, axis=0)
    chain = chain[:int(np.argmin(chain[:, 0])) + 1]           # up and over to the leftmost corner
    arc = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(chain, axis=0).T))])
    best = np.full(len(targets), np.inf)
    todo = np.ones(len(targets), dtype=bool)
    for k in range(len(chain)):
        if k + 1 < len(chain):
            edge = chain[k + 1] - chain[k]
            to = targets - chain[k]
            seen = todo & (edge[0] * to[:, 1] - edge[1] * to[:, 0] <= 1e-9)       # outside of this edge, or on it
        else:
            seen = todo
        best[seen] = base + chain[0, 1] + arc[k] + np.hypot(*(targets[seen] - chain[k]).T)
        todo &= ~seen
    return best


def _bent(points, targets, base):
    """Arrival length of targets (in the frame of the obstacle's centre, distances from the seed
    line are base + y)."""
    x, y = targets.T
    out = base + y
    nxt = np.roll(points, -1, axis=0)
    edge = nxt - points
    to = targets[:, None, :] - points[None, :, :]
    inside = (edge[None, :, 0] * to[..., 1] - edge[None, :, 1] * to[..., 0] >= 0).all(axis=1)
    if inside.any():                                          # move to the nearest point of the outline
        t = np.clip((to[inside] * edge).sum(-1) / (edge * edge).sum(-1), 0, 1)
        foot = points + t[..., None] * edge
        d = np.hypot(*np.moveaxis(foot - targets[inside][:, None, :], -1, 0))
        near = foot[np.arange(len(foot)), d.argmin(axis=1)]
        out = out.copy()
        targets = targets.copy()
        targets[inside] = near
        x, y = targets.T
        out[inside] = base + y[inside]
    # height of the lower outline above each x: a target above it is in the shadow
    k_low = np.argsort(points[:, 0], kind="stable")
    lower = points[k_low][points[k_low, 1] <= np.interp(points[k_low, 0], [points[:, 0].min(), points[:, 0].max()],
                                                       [points[points[:, 0].argmin(), 1],
                                                        points[points[:, 0].argmax(), 1]]) + 1e-12]
    shadow = (x > points[:, 0].min()) & (x < points[:, 0].max())
    shadow &= y > np.interp(x, lower[:, 0], lower[:, 1]) + 1e-9
    if shadow.any():
        t = targets[shadow]
        right = _round_one_side(points, t, base)
        left = _round_one_side((points * (-1, 1))[::-1], t * (-1, 1), base)
        out[shadow] = np.minimum(right, left)
    return out


def arrival_map(periods, kind="straight", shape=None, spacing=0.25):
    """The table for a cell. ``kind`` "straight" or "bent" (which needs ``shape``). ``spacing``: largest
    distance of neighbouring grid points along either period, in edge lengths."""
    if kind not in ("straight", "bent"):
        raise ValueError(f"Unknown kind {kind!r}.")
    if (kind == "bent") != (shape is not None):
        raise ValueError("A bent front needs a shape, a straight one takes none.")
    if not 0 < spacing <= 1:
        raise ValueError("spacing must lie between 0 and 1.")
    a = cell_vectors(periods)
    along, normal, breadth, height = frame(periods)
    g1, g2 = (2 * whole(math.ceil(np.hypot(*p) / spacing / 2), "grid points", low=1) for p in a)
    f1, f2 = np.meshgrid(np.arange(g1) / g1, np.arange(g2) / g2, indexing="ij")
    points = np.stack([f1.ravel(), f2.ravel()], axis=1) @ a
    s = points @ normal
    s = s - height * np.floor(s / height)                     # 0 <= s < height: one side, then the other
    table = np.minimum(s, height - s)
    if kind == "bent":
        across, place, outline = shape_outline(shape, periods)
        if not outline[:, 1].min() + across > 0 or not outline[:, 1].max() + across < height / 2:
            raise ValueError("The obstacle must lie between the seed line and half the height, on the side s > 0.")
        if np.ptp(outline[:, 0]) >= breadth:
            raise ValueError("The obstacle closes the cell from side to side.")
        # v leans against the normal, so the place along the line is taken from the nearest image
        x = points @ along - place
        shift = (points @ normal - s) / height                # whole numbers of v taken off
        sign = 1.0 if float(a[1] @ normal) > 0 else -1.0
        x = x - np.rint(shift) * sign * float(a[1] @ along)
        x = x - breadth * np.floor(x / breadth + 0.5)
        near = (np.abs(x) <= np.abs(outline[:, 0]).max()) & (s < height)
        targets = np.stack([x[near], s[near] - across], axis=1)
        up = np.concatenate([_bent(outline, part, across) for part in np.array_split(targets, 1 + len(targets) // 20000)])
        table[near] = np.minimum(up, height - s[near])        # beyond the middle the other front is first
    return ArrivalMap(tuple(tuple(int(c) for c in p) for p in periods), table.reshape(g1, g2))


__all__ = ["ArrivalMap", "arrival_map", "frame", "shape_outline"]
