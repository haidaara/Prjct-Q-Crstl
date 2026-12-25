"""G62. The way of the front round a pore or a pinned region (gates/protocols/m9.md).

The runner's own shortest ways, not M9's construction. Cell: M9's strip cell w55 (9,349 tiles; breadth 55.2, height 137.5), centre of
the obstacle 30 edge lengths from the seed line, at three places along it.

A. Discs of radius 3, 6, 10, 14 against the closed formula at every point of M9's table: within 0.01 edge lengths.
      outside the shadow            A = s (or height - s beyond the middle)
      in the shadow, |x| < R        A = s_c + R theta + sqrt(d^2 - R^2),  theta = phi - acos(R / d),
   (d, phi) polar place of the point seen from the centre, the seed line at phi = -90 degrees, x folded to the right side.
   Table points inside the disc: no way leads there. The documentation gives them the value of the nearest outline point, because the
   centres of a few hexagons at a pore wall lie just inside. So the formula is read at the radial projection, and points up to 1.2
   edge lengths deep are judged (DEEP; F prints how deep a flip ever reads). Deeper ones are printed: near the centre of a polygon of
   720 corners the nearest outline point is off by up to half a side, and nothing reads them.
B. Ellipses (12, 4, 0 and 90 degrees): 2,000 outline points and the seed line are the nodes; two outline points see each other when they
   are neighbours (convex outline), the seed line sees an outline point when the straight line down does not cross the ellipse; a point
   sees an outline point when it lies on the outer side of an edge that ends there. Dijkstra from the seed line, then the best outline
   point in sight. 5,000 random table points of the shadow, and all table points up to 1.2 inside (value of the
   nearest outline point; the two sides of the ellipse are never equally near there): within 0.02. Beside it, not judged: 5,000 points off the table, read by
   bilinear interpolation (the kink on the axis, where the two arms meet, is rounded by the table).
C. For every shape of parts.WALL_FORMS at every table point outside the obstacle: straight <= A <= straight + half the perimeter.
D. 1e6 random pairs per shape outside the obstacle, at most one edge apart, anywhere in the plane (fractions from -1 to 2):
   |A(p) - A(q)| <= 1.02 |p - q| + 0.01, both read by the runner's bilinear interpolation of the table.
E. ArrivalSampler.arrival_of equals that interpolation at 1e5 points to 1e-9, a tenth of them at fractions exactly 0 or 1 or whole
   numbers, the rest from -3 to 4.
F. 10,000 random pairs (vertex with an allowed flip, time) on the cell with a pore of radius 6, five fronts: the inverse temperature that
   the move reads equals cold clip((t - t_0) v / w, 0, 1), t_0 = (A(hexagon centre) - start - w) / v, to 1e-9; with freeze = 0 the
   sampler stops the flip exactly when t >= t_0 + w / v (a third of the times are drawn within 1e-3 of the ramp's length from there).
   Printed: how many hexagon centres of allowed flips lie inside the shape, and the deepest, over all slots of the state.

A, B and C are judged twice: as the protocol first had them (every table point; any point of the shadow), and as amended after a trial of this script had
shown that the first form fails. The first form decides.

Run:  python gates/g62_front_way.py
"""
import math

import numpy as np

import m8_tools  # noqa: F401 (sets the paths)
from common import Gate

from scripts.m9 import common as C
from scripts.m9.parts import WALL_FORMS
from src.lattice.arrival import arrival_map
from src.lattice.state import E_PAR
from src.sampler.fast.arrival import ArrivalSampler
from src.sampler.fast.front import moving_front

E = np.array(E_PAR)
CELL = np.array(C.BASE.periods, dtype=float) @ E
BREADTH = float(np.hypot(*CELL[0]))
ALONG = CELL[0] / BREADTH
NORMAL = np.array([-ALONG[1], ALONG[0]])
HEIGHT = abs(float(CELL[1] @ NORMAL))
AWAY, PLACES, DEEP = 30.0, (0.0, 17.3, 41.9), 1.2


def shape_at(form, along):
    """M9's shape tuple with its centre AWAY from the seed line."""
    f = np.linalg.solve(CELL.T, AWAY * NORMAL + along * ALONG)
    return (form[0], float(f[0]), float(f[1]), *form[1:])


def seen_from(points, along):
    """(x, y, s) of points in the frame of the obstacle's nearest image: x along the seed line, y away from it, s = distance above
    the seed line below the point, 0 <= s < HEIGHT."""
    s = points @ NORMAL
    k = np.floor(s / HEIGHT)
    back = points - np.outer(k * np.sign(CELL[1] @ NORMAL), CELL[1])
    s = back @ NORMAL
    x = back @ ALONG - along
    return x - BREADTH * np.round(x / BREADTH), s - AWAY, s


def table_points(table):
    g1, g2 = table.shape
    f = np.stack(np.meshgrid(np.arange(g1) / g1, np.arange(g2) / g2, indexing="ij"), -1).reshape(-1, 2)
    return f @ CELL


def bilinear(table, f):
    """The table read between its points; f: fractions along the two periods, any real number."""
    g = f * np.array(table.shape)
    low = np.floor(g).astype(int)
    a, b = (g - low).T
    i, j = low.T
    n1, n2 = table.shape
    at = lambda p, q: table[(i + p) % n1, (j + q) % n2]                                        # noqa: E731
    return (1 - a) * (1 - b) * at(0, 0) + a * (1 - b) * at(1, 0) + (1 - a) * b * at(0, 1) + a * b * at(1, 1)


# ---- the disc
def disc(x, y, s, r):
    """(arrival length, inside) by the closed formula."""
    x, d = np.abs(x), np.hypot(x, y)
    inside = d < r
    phi = np.arctan2(y, x)
    shadow = (x < r) & (y > 0) & ~inside
    way = s.copy()
    dd, pp = d[shadow], phi[shadow]
    way[shadow] = AWAY + r * (pp - np.arccos(r / dd)) + np.sqrt(dd ** 2 - r ** 2)
    way[inside] = AWAY + np.where(phi[inside] > 0, r * phi[inside], r * np.sin(phi[inside]))
    return np.minimum(way, np.where(inside, np.inf, HEIGHT - s)), inside


# ---- the ellipse
class Ellipse:
    def __init__(self, a, b, angle, n=2000):
        """a along the direction ``angle`` (degrees) of the plane, as in src/lattice/obstacles.py; outline in the frame (along, normal)."""
        self.a, self.b, self.n = a, b, n
        t = math.radians(angle)
        turn = np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]])            # rows: the two axes in the plane
        self.axes = turn @ np.stack([ALONG, NORMAL], axis=1)                                    # the two axes in the frame
        w = 2 * math.pi * np.arange(n) / n
        self.outline = np.stack([a * np.cos(w), b * np.sin(w)], axis=1) @ self.axes
        step = np.roll(self.outline, -1, axis=0) - self.outline
        self.out = np.stack([step[:, 1], -step[:, 0]], axis=1)                                  # outward normal of edge k (k to k + 1)
        if (self.out * (self.outline + step / 2)).sum(1).min() <= 0:
            raise AssertionError("The outline does not run counterclockwise.")
        self.length = np.hypot(*step.T)
        self.from_seed = self.dijkstra()

    def perimeter(self):
        return float(self.length.sum())

    def value(self, x, y):
        """Below 1 inside."""
        p = np.stack([x, y], axis=-1) @ self.axes.T
        return (p[..., 0] / self.a) ** 2 + (p[..., 1] / self.b) ** 2

    def lower(self, x):
        """Lowest y of the ellipse at this x, inf where the line does not meet it."""
        m = self.axes.T @ np.diag([1 / self.a ** 2, 1 / self.b ** 2]) @ self.axes               # (x, y) m (x, y) = 1
        disc_ = (m[0, 1] * x) ** 2 - m[1, 1] * (m[0, 0] * x ** 2 - 1)
        return np.where(disc_ > 0, (-m[0, 1] * x - np.sqrt(np.maximum(disc_, 0))) / m[1, 1], np.inf)

    def dijkstra(self):
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import dijkstra
        n, k = self.n, np.arange(self.n)
        nxt = (k + 1) % n
        free = (self.out[:, 1] < 0) | (self.out[(k - 1) % n][:, 1] < 0)                         # the way straight down is outside
        rows = np.concatenate([k, nxt, np.full(free.sum(), n)])
        cols = np.concatenate([nxt, k, k[free]])
        cost = np.concatenate([self.length, self.length, AWAY + self.outline[free, 1]])
        return dijkstra(coo_matrix((cost, (rows, cols)), shape=(n + 1, n + 1)).tocsr(), indices=n)[:n]

    def arrival(self, x, y):
        """Shortest way for points outside the ellipse."""
        out = np.empty(len(x))
        blocked = y > self.lower(x)
        out[~blocked] = AWAY + y[~blocked]
        q = np.stack([x, y], axis=1)[blocked]
        best = np.empty(len(q))
        for part in np.array_split(np.arange(len(q)), 1 + len(q) // 500):
            rel = q[part][:, None, :] - self.outline[None]
            outer = (rel * self.out[None]).sum(-1) >= 0                                         # on the outer side of the edge from k on
            sees = outer | ((rel * np.roll(self.out, 1, axis=0)[None]).sum(-1) >= 0)            # or of the edge that ends at k
            best[part] = np.where(sees, self.from_seed[None] + np.hypot(rel[..., 0], rel[..., 1]), np.inf).min(1)
        out[blocked] = best
        return np.minimum(out, HEIGHT - AWAY - y)

    def nearest(self, x, y):
        """(distance to the outline, arrival length there) of points inside."""
        from scipy.spatial import cKDTree
        far, k = cKDTree(self.outline).query(np.stack([x, y], axis=1))
        return far, self.from_seed[k]


ELLIPSES = {form: Ellipse(*form[1:]) for form in WALL_FORMS if form[0] == "ellipse"}


def inside(form, x, y):
    return np.hypot(x, y) < form[1] if form[0] == "disc" else ELLIPSES[form].value(x, y) < 1


def line_a():
    out = []
    for r in (3.0, 6.0, 10.0, 14.0):
        for along in PLACES:
            table = arrival_map(C.BASE.periods, "bent", shape_at(("disc", r), along)).table
            x, y, s = seen_from(table_points(table), along)
            own, within = disc(x, y, s, r)
            off, depth = np.abs(table.ravel() - own), r - np.hypot(x, y)
            shadow, skin, core = ~within & (np.abs(x) < r) & (y > 0) & (s < HEIGHT / 2), within & (depth <= DEEP), within & (depth > DEEP)
            out.append((r, along, float(off[~within].max()), float(off[shadow].max()), float(off[skin].max()), int(shadow.sum()), int(skin.sum()),
                        float(off[core].max())))
            print("A", out[-1], flush=True)
    return out


def line_b():
    rng, out = np.random.default_rng(np.random.SeedSequence([62, 2])), []
    for form, e in ELLIPSES.items():
        for along in PLACES:
            table = arrival_map(C.BASE.periods, "bent", shape_at(form, along)).table
            x, y, s = seen_from(table_points(table), along)
            shadow = np.nonzero((e.value(x, y) > 1) & (y > e.lower(x)) & (s < HEIGHT / 2))[0]
            pick = rng.choice(shadow, min(5000, len(shadow)), replace=False)
            off = np.abs(table.ravel()[pick] - e.arrival(x[pick], y[pick]))
            within = np.nonzero(e.value(x, y) < 1)[0]
            far, there = Ellipse(*form[1:], n=20_000).nearest(x[within], y[within])
            skin = np.abs(table.ravel()[within] - there)[far <= DEEP]
            points = rng.uniform(0, 1, (400_000, 2))
            xx, yy, ss = seen_from(points @ CELL, along)
            keep = np.nonzero((e.value(xx, yy) > 1) & (yy > e.lower(xx)) & (ss < HEIGHT / 2))[0][:5000]
            between = np.abs(bilinear(table, points[keep]) - e.arrival(xx[keep], yy[keep]))
            out.append((form[3], along, len(pick), float(off.max()), float(off.mean()), len(keep), float(between.max()), float(np.mean(between > 0.02)),
                        len(skin), float(skin.max())))
            print("B", out[-1], flush=True)
    return out


def lines_cd():
    rng, c, d = np.random.default_rng(np.random.SeedSequence([62, 4])), [], []
    for form in WALL_FORMS:
        for along in PLACES:
            table = arrival_map(C.BASE.periods, "bent", shape_at(form, along)).table
            x, y, s = seen_from(table_points(table), along)
            half = math.pi * form[1] if form[0] == "disc" else ELLIPSES[form].perimeter() / 2
            every, out = table.ravel() - np.minimum(s, HEIGHT - s), ~inside(form, x, y)
            more = every[out]
            c.append((form, along, float(more.min()), float(more.max()), half, float(every.min()), int((every < -1e-9).sum())))
            print("C", c[-1], flush=True)
            if along != PLACES[1]:
                continue
            pairs, worst, broken = 0, -np.inf, 0
            while pairs < 1_000_000:
                f = rng.uniform(-1, 2, (400_000, 2))
                p = f @ CELL
                r, w = np.sqrt(rng.uniform(0, 1, len(p))), rng.uniform(0, 2 * math.pi, len(p))
                q = p + (r * np.array([np.cos(w), np.sin(w)])).T
                ok = ~inside(form, *seen_from(p, along)[:2]) & ~inside(form, *seen_from(q, along)[:2])
                ok &= np.cumsum(ok) <= 1_000_000 - pairs
                g = np.linalg.solve(CELL.T, q[ok].T).T
                jump = np.abs(bilinear(table, f[ok]) - bilinear(table, g)) - 1.02 * r[ok] - 0.01
                worst, broken, pairs = max(worst, float(jump.max())), broken + int((jump > 0).sum()), pairs + int(ok.sum())
            d.append((form, pairs, broken, worst))
            print("D", d[-1], flush=True)
    return c, d


def lines_ef():
    rng = np.random.default_rng(np.random.SeedSequence([62, 5]))
    form = ("disc", 6.0)
    state, shape = C.place_obstacle(C.BASE, form, "pore", rng)
    table = arrival_map(state.periods, "bent", shape)
    s = ArrivalSampler(state, 0.0, seed="gates/m9/G62/state", arrival=table)
    s.run(300)
    f = rng.uniform(-3, 4, (100_000, 2))
    whole = rng.integers(-3, 5, (10_000, 2)).astype(float)
    f[:5000], f[5000:7500, 0], f[7500:10_000, 1] = whole[:5000] % 2, whole[5000:7500, 0], whole[7500:, 1]
    labels = f @ np.array(state.periods, dtype=float)
    e = np.abs(s.arrival_of(labels) - bilinear(table.table, f))
    print("E", e.max(), e[:10_000].max(), flush=True)

    unit = [np.eye(5)[d // 2] if d % 2 == 0 else -np.eye(5)[((d + 5) % 10) // 2] for d in range(10)]
    any_front, centres = moving_front(4.0, 0.3, 10.0, start=C.STRIP - 10.0), []
    for slot in range(s.n):
        if not s.frozen[slot] and s.flip_reads(slot, any_front, 0.0) is not None:
            centres.append(np.array(s.coord[slot], float) + sum(unit[d] for d in np.nonzero(s.nb[slot] >= 0)[0]) / 2)
    middle = np.array(shape[1:3]) @ CELL @ ALONG
    depth = form[1] - np.hypot(*seen_from(np.array(centres) @ E, middle)[:2])
    print("F depth", len(centres), int((depth > 0).sum()), float(depth.max()), flush=True)
    got, worst, wrong, stopped, inside_ramp, worst_a = 0, 0.0, 0, 0, 0, 0.0
    fronts = ((4.0, 0.03, 10.0), (4.0, 0.3, 10.0), (4.0, 1.0, 10.0), (3.0, 0.3, 10.0), (5.0, 0.3, 3.0))
    while got < 10_000:
        slot = int(rng.integers(s.n))
        cold, v, w = fronts[got % 5]
        start = C.STRIP - w
        front = moving_front(cold, v, w, start=start)
        if s.flip_reads(slot, front, 0.0) is None:
            continue
        dirs = np.nonzero(s.nb[slot] >= 0)[0]
        centre = np.array(s.coord[slot], float) + sum(unit[d] for d in dirs) / 2
        way = float(bilinear(table.table, np.linalg.solve(CELL.T, centre @ E)[None])[0])
        t0 = (way - start - w) / v
        t = (rng.uniform(0, (table.table.max() - start) / v), t0 + rng.uniform(0, w / v), t0 + w / v * (1 + rng.uniform(-1e-3, 1e-3)))[got % 3]
        if t < 0:
            t = 0.0
        a, beta = s.flip_reads(slot, front, t)
        own = cold * min(max((t - t0) * v / w, 0.0), 1.0)
        worst, worst_a = max(worst, abs(beta - own)), max(worst_a, abs(a - way))
        inside_ramp += 0 < own < cold
        frozen = s.flip_reads(slot, front, t, freeze=0.0)[1]
        late = t >= t0 + w / v
        wrong += (frozen == -1.0) != late or (not late and abs(frozen - own) > 1e-9)
        stopped += late
        got += 1
    print("F", worst, worst_a, wrong, stopped, inside_ramp, flush=True)
    return e, (got, worst, worst_a, wrong, stopped, inside_ramp, len(centres), int((depth > 0).sum()), float(depth.max()))


def main():
    g = Gate("G62", "The way of the front round an obstacle")
    a, b = line_a(), line_b()
    c, d = lines_cd()
    e, f = lines_ef()
    # The three lines as first written, before the runner's trial had shown that they cannot hold (protocol, 14:32 UTC): the first form decides.
    g.line("A as first written, every table point", max(max(r[2], r[4], r[7]) for r in a) <= 0.01,
           f"largest difference {max(r[7] for r in a):.3f}, deeper than {DEEP} inside the disc, where no way leads and no flip reads")
    g.line("B as first written, random points of the shadow", max(r[6] for r in b) <= 0.02,
           f"5,000 points a shape and place, read by bilinear interpolation: largest difference {max(r[6] for r in b):.3f}, beyond 0.02 in up to {100 * max(r[7] for r in b):.2g}%: the kink "
           "on the axis where the two arms meet is rounded by the table's spacing of 0.25")
    g.line("C as first written, every table point", all(r[5] >= -1e-9 and r[3] <= r[4] for r in c),
           f"way minus straight way down to {min(r[5] for r in c):.2f}, all inside the obstacle, where a point takes the value of the nearest outline point")
    # The amended lines and the three that never changed.
    outside, shade, skin, core = (max(r[k] for r in a) for k in (2, 3, 4, 7))
    g.line("A disc against the closed formula", max(outside, skin) <= 0.01,
           f"radius 3, 6, 10, 14 at 3 places, every table point: largest difference outside the disc {outside:.2g} (in the shadow {shade:.2g}, "
           f"{sum(r[5] for r in a):,} points), up to {DEEP} inside {skin:.2g} ({sum(r[6] for r in a):,} points); deeper, not judged: {core:.2g}")
    worst, mean, between, share, skin = (max(r[k] for r in b) for k in (3, 4, 6, 7, 9))
    g.line("B ellipse against Dijkstra", max(worst, skin) <= 0.02 and min(r[2] for r in b) == 5000,
           f"0 and 90 degrees at 3 places, 5,000 table points of the shadow each: largest difference {worst:.2g}, mean {mean:.2g}; "
           f"{sum(r[8] for r in b):,} points up to {DEEP} inside: {skin:.2g}. Between the table points: largest {between:.2g}, "
           f"beyond 0.02 in up to {100 * share:.2g}%")
    g.line("C straight <= way <= straight + half the perimeter", all(r[2] >= -1e-9 and r[3] <= r[4] for r in c),
           f"7 shapes at 3 places; way minus straight: smallest {min(r[2] for r in c):.2g}, largest over half the perimeter: "
           + ", ".join(f"{r[3] / r[4]:.2f}" for r in c[1::3]))
    g.line("D the front never jumps", all(r[2] == 0 for r in d),
           f"1e6 pairs for each of {len(d)} shapes, broken {[r[2] for r in d]}; largest excess {max(r[3] for r in d):.3g}")
    g.line("E the kernel reads the table bilinearly", e.max() <= 1e-9,
           f"100,000 points, largest difference {e.max():.2g}; at whole fractions {e[:10_000].max():.2g}")
    pairs, beta, way, wrong, stopped, ramp, slots, within, deepest = f
    g.line("F one history at every place", beta <= 1e-9 and wrong == 0,
           f"{pairs:,} pairs, {ramp:,} inside the ramp: beta differs by at most {beta:.2g}, the arrival length by {way:.2g}; stopped {stopped:,}, wrongly "
           f"stopped or let go: {wrong}. {within} of {slots:,} hexagon centres of allowed flips lie inside the shape (deepest {deepest:.2f})")
    g.close()


if __name__ == "__main__":
    main()
