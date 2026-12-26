"""G64 H. The ten checks of a run by another hand (gates/protocols/m9.md, 25 December 2026, 18:02 UTC).

Written from the definitions in the docstrings of src/measures/forced.py and in the protocol; nothing of scripts/m9, of src/measures or of the
sampler's own readers is imported or called. What is read of the sampler are its bare arrays: for every vertex its neighbour in each of ten
directions (36 degrees apart, even ones along +e_a), one bit per corner filled by a tile, its five integer coordinates and its index; the energy
it carries, the number of its tiles, the flips counted by energy change, the ledger of the wall ends; and which tiles are pinned.

From them, for the start and for the end of a run:

  tiles     every corner between two edges +e_i, +e_j that is filled; each has four corners, and all filled corners must belong to one of them.
  signs     a tile puts a sign on its edges from index 2 to index 3: +1 if its angle at the lower end is acute, -1 if it is obtuse. An edge between
            two tiles with different signs is a mismatch.
  pieces    a ribbon of family a is walked across its a-edges towards the left of e_a; pinned tiles and missing tiles cut it. D is the sum over the
            free tiles of (sign on the front edge - sign on the back edge), net the sum over the inner single-arrow edges of (front sign of the tile
            behind - back sign of the tile ahead) / 2, an edge shared with a pinned tile included.
  doors     on a wall end with a single arrow a tile fits if its two angles there are not larger than the free angle that the fixed edges leave at
            the two corners, and its family occurs in the piece. If tiles of both signs fit, and the piece has an inner single-arrow edge, the end is a door.
  least     the smallest |D - exit + entry| / 2 over the end tiles that fit, plus one for each pinned end whose sign differs.

``evidence(start, end)`` gives the ten pieces of evidence with their numbers in the order in which M9 stores them:

  recount      mismatches counted, energy carried            tiles        tiles counted, number carried
  still        vertices on an open edge or on a pinned tile whose coordinates differ from the start (-1: another number of them), their number at the start
  doors_free   ends in the ledger that are no doors of the start, ends in the ledger, doors of the start
  doors_sum    came in by the ledger, flips of +1, left by the ledger, flips of -1
  count        mismatches of the pieces + those between two pinned tiles, energy carried
  pieces       pieces with ends changed (D, least, doors, tiles) or new or gone, their number at the end, at the start
  closed       ribbons without an end that are gone or changed (family, D, net, tiles), their number at the end, at the start
  turnstile    pieces whose net moved by more than their doors, pieces, largest move
  floor        pieces without a door and without a pinned end below their least number, pieces

(src/measures walks every ribbon the other way: its plane is the mirror image of this one. D and net change their sign with it, the ends of a piece their
order, and none of the numbers above.)

Run:  python gates/g64_checks.py test     pieces against src/measures/forced.py on small cells with a pore, a pin or neither, in 160 states; and faults
                                          put into a state, one for every number that can go wrong
"""
import sys
from collections import Counter

import numpy as np

CHECKS = ("recount", "tiles", "still", "doors_free", "doors_sum", "count", "pieces", "closed", "turnstile", "floor")


def capture(s):
    """The bare state of a sampler, copied."""
    return {"nb": s.nb.copy(), "sect": s.sect.copy(), "coord": s.coord.copy(), "idx": s.idx.copy(), "frozen": s.frozen.copy(), "energy": int(s.energy),
            "n_tiles": int(s.n_tiles), "ledger": s._doors.copy(), "moves": {int(k): int(v) for k, v in s.moves_by_delta.items()},
            "pinned": {(*(int(x) for x in base), i, j) for base, i, j in s._pinned}, "reduce": s._reduce}


class Tiling:
    def __init__(self, state):
        nb, sect, self.idx = state["nb"].tolist(), state["sect"].tolist(), state["idx"].tolist()
        self.nb = nb
        self.tiles, self.at = [], {}                                       # (vertex, first direction of the corner): tile
        self.turn = []                                                     # per vertex {direction: next direction to the left}
        filled = 0
        for v, row in enumerate(nb):
            ds = [d for d in range(10) if row[d] >= 0]
            self.turn.append({d: ds[(k + 1) % len(ds)] for k, d in enumerate(ds)})
            filled += bin(sect[v]).count("1")
        for v, m in enumerate(sect):
            for d in range(0, 10, 2):
                if m >> d & 1 and self.turn[v][d] % 2 == 0:                # the lower corner of a tile (d / 2, e / 2)
                    e, t = self.turn[v][d], len(self.tiles)
                    a, b = nb[v][d], nb[v][e]
                    top = nb[a][e]
                    corners = ((v, d), (a, e), (top, (d + 5) % 10), (b, (e + 5) % 10))
                    if top != nb[b][d] or any(not sect[w] >> x & 1 or (w, x) in self.at for w, x in corners):
                        raise AssertionError(f"The corner at vertex {v}, direction {d} belongs to no whole tile.")
                    self.at.update({c: t for c in corners})
                    self.tiles.append((v, a, top, b, d, e))
        if filled != 4 * len(self.tiles):
            raise AssertionError(f"{filled} filled corners, {len(self.tiles)} tiles.")
        names = [(*state["reduce"](tuple(int(x) for x in state["coord"][v])), d // 2, e // 2) for v, _, _, _, d, e in self.tiles]
        # the pair of a tile is named (i, j) in the order of the state; both orders are looked for
        self.pinned = [n in state["pinned"] or (*n[:-2], n[-1], n[-2]) in state["pinned"] for n in names]
        if sum(self.pinned) != len(state["pinned"]):
            raise AssertionError(f"{sum(self.pinned)} pinned tiles found, {len(state['pinned'])} expected.")
        self._rungs()

    def _rungs(self):
        """For every tile and each of its two families (back edge, front edge, sign on the back, sign on the front, other family); an edge is
        (lower vertex, family)."""
        self.cross, self.ahead, self.behind = {}, {}, {}
        for t, (v, a, _, b, d, e) in enumerate(self.tiles):
            acute = (e - d) % 10 <= 2                                      # at the lower corner; the corners at a and b have the other angle
            i, j = d // 2, e // 2
            sign = lambda low, sharp: 0 if self.idx[low] != 2 else 1 if sharp else -1          # noqa: E731
            # e_j lies to the left of e_i: the tile is crossed along +e_j between its i-edges, and along -e_i between its j-edges
            for fam, back, front, other in ((i, (v, acute), (b, not acute), j), (j, (a, not acute), (v, acute), i)):
                self.cross[t, fam] = (back[0], fam), (front[0], fam), sign(*back), sign(*front), other
                self.ahead[back[0], fam] = t
                self.behind[front[0], fam] = t

    def edges(self):
        return self.ahead.keys() | self.behind.keys()

    def mismatches(self):
        """(all, those between two pinned tiles)."""
        total = fixed = 0
        for edge in self.ahead.keys() & self.behind.keys():
            t, u = self.behind[edge], self.ahead[edge]
            if self.cross[t, edge[1]][3] != self.cross[u, edge[1]][2]:
                total += 1
                fixed += self.pinned[t] and self.pinned[u]
        return total, fixed

    def still(self):
        """Vertices on an edge with one tile only, or on a pinned tile."""
        out = set()
        for v, a in self.ahead.keys() ^ self.behind.keys():
            out |= {v, self.nb[v][2 * a]}
        for t, tile in enumerate(self.tiles):
            if self.pinned[t]:
                out |= set(tile[:4])
        return sorted(out)

    def _room(self, vertex, direction, left):
        """Free angle at a vertex from an edge turning to the left or to the right, up to a missing or pinned tile."""
        total, back = 0, {e: d for d, e in self.turn[vertex].items()}
        while True:
            nxt = self.turn[vertex][direction] if left else back[direction]
            t = self.at.get((vertex, direction if left else nxt))
            if t is None or self.pinned[t]:
                return total
            total += (nxt - direction) % 10 if left else (direction - nxt) % 10
            if total >= 10:
                raise AssertionError("A free vertex at the end of a piece.")
            direction = nxt

    def _fits(self, edge, first, crossed, fixed_sign):
        """[(family, sign, cost)] of the tiles that may stand on an end edge; ``first``: at the beginning of the piece, to the left of the edge."""
        low, a = edge
        if self.idx[low] != 2:
            return [(None, 0, 0)]
        d, high = 2 * a, self.nb[low][2 * a]
        room = self._room(low, d, first), self._room(high, (d + 5) % 10, not first)
        out = []
        for k in (1, 2, 3, 4):
            other = (d + k) % 10 if first else (d - k) % 10
            b = other // 2 if other % 2 == 0 else (other + 5) % 10 // 2
            if k <= room[0] and 5 - k <= room[1] and crossed[b]:
                s = 1 if k <= 2 else -1
                out.append((b, s, 0 if fixed_sign is None else int(s != fixed_sign)))
        return out

    def pieces(self):
        """({(first edge, last edge): (D, least, doors, tiles, net, mismatches, pinned ends)}, [(family, D, net, tiles, mismatches) of the closed ribbons])."""
        named, closed, seen = {}, [], set()
        free = lambda t: t is not None and not self.pinned[t]                                    # noqa: E731
        for (t, a), (back, *_) in self.cross.items():
            if self.pinned[t] or free(self.behind.get(back)):
                continue
            chain = [t]
            while free(self.ahead.get(self.cross[chain[-1], a][1])):
                chain.append(self.ahead[self.cross[chain[-1], a][1]])
            seen |= {(u, a) for u in chain}
            row = [self.cross[u, a] for u in chain]
            first, last = row[0][0], row[-1][1]
            before, after = self.behind.get(first), self.ahead.get(last)
            s_in = None if before is None else self.cross[before, a][3]
            s_out = None if after is None else self.cross[after, a][2]
            total = sum(r[3] - r[2] for r in row)
            sides = [(r[3] - q[2]) // 2 for r, q in zip(row, row[1:]) if r[3]]
            sides += [(s_in - row[0][2]) // 2] if s_in else []
            sides += [(row[-1][3] - s_out) // 2] if s_out else []
            crossed = Counter(r[4] for r in row)
            starts, stops = self._fits(first, True, crossed, s_in), self._fits(last, False, crossed, s_out)
            least = min(abs(total - x + e) // 2 + p + q for b, e, p in starts for c, x, q in stops if None in (b, c) or b != c or crossed[b] > 1)
            doors = tuple(bool(sides) and s is None and {x for _, x, _ in fits} == {1, -1} for s, fits in ((s_in, starts), (s_out, stops)))
            if 2 * sum(sides) + (0 if s_out is not None else row[-1][3]) - (0 if s_in is not None else row[0][2]) != total + (
                    (s_in or 0) - (s_out or 0) if s_in is not None or s_out is not None else 0):
                raise AssertionError("The balance of a piece is broken.")
            named[first, last] = total, least, doors, len(chain), sum(sides), sum(map(abs, sides)), (before is not None) + (after is not None)
        for t, a in self.cross.keys() - seen:
            if self.pinned[t] or (t, a) in seen:
                continue
            chain = [t]
            while (u := self.ahead[self.cross[chain[-1], a][1]]) != t:
                chain.append(u)
            seen |= {(u, a) for u in chain}
            row = [self.cross[u, a] for u in chain]
            sides = [(r[3] - q[2]) // 2 for r, q in zip(row, row[1:] + row[:1]) if r[3]]
            closed.append((a, sum(r[3] - r[2] for r in row), sum(sides), len(chain), sum(map(abs, sides))))
        return named, closed


def doors_of(named):
    return {edge for ends, p in named.items() for edge, door in zip(ends, p[2]) if door}


def classes(state):
    """{class: [sum of the least numbers, wall ends]} of a layout; F: a piece with a door, Z: with a wall end but no door, M: no wall end."""
    out = {c: [0, 0] for c in "MZF"}
    named, closed = Tiling(state).pieces()
    for _, least, doors, *_, pins in named.values():
        c = out["F" if any(doors) else "Z" if pins < 2 else "M"]
        c[0] += least
        c[1] += 2 - pins
    out["M"][0] += sum(abs(c[1]) // 2 for c in closed)
    return out


def evidence(start, end):
    a, b = Tiling(start), Tiling(end)
    (first, closed_a), (now, closed_b) = a.pieces(), b.pieces()
    total, fixed = b.mismatches()
    doors, ledger = doors_of(first), end["ledger"][:-1].reshape(len(b.nb), 5, 2)
    used = {(int(v), int(f)) for v, f in np.argwhere(ledger.any(axis=2))}
    still_a, still_b = a.still(), b.still()
    moved = int((start["coord"][still_a] != end["coord"][still_b]).any(axis=1).sum()) if len(still_a) == len(still_b) else -1
    shift = {k: abs(p[4] - first[k][4]) for k, p in now.items() if k in first}
    kinds = Counter(c[:4] for c in closed_a)
    kinds.subtract(c[:4] for c in closed_b)
    return {"recount": [total, end["energy"]],
            "tiles": [len(b.tiles), end["n_tiles"]],
            "still": [moved, len(still_a)],
            "doors_free": [len(used - doors), len(used), len(doors)],
            "doors_sum": [int(ledger[..., 0].sum()), end["moves"].get(1, 0), int(ledger[..., 1].sum()), end["moves"].get(-1, 0)],
            "count": [sum(p[5] for p in now.values()) + sum(c[4] for c in closed_b) + fixed, end["energy"]],
            "pieces": [sum(k not in first or first[k][:4] != p[:4] for k, p in now.items()) + len(first.keys() - now.keys()), len(now), len(first)],
            "closed": [sum(x for x in kinds.values() if x > 0), len(closed_b), len(closed_a)],
            "turnstile": [sum(k not in first or shift[k] > sum(p[2]) for k, p in now.items()), len(now), max(shift.values(), default=0)],
            "floor": [sum(abs(p[4]) < p[1] and not any(p[2]) and not p[6] for p in now.values()), len(now)]}


def keep(path, start, end):
    """The bare states of a run, for the comparison with M9's file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    arrays = {}
    for name, x in (("start", start), ("end", end)):
        arrays |= {f"{name}_{k}": x[k] for k in ("coord", "nb", "sect", "idx", "frozen")}
    names = lambda edges: np.array([(*start["reduce"](tuple(int(c) for c in start["coord"][v])), a) for v, a in edges], dtype=np.int64).reshape(-1, 6)      # noqa: E731
    ledger = end["ledger"][:-1].reshape(len(end["nb"]), 5, 2)
    used = [(int(v), int(a)) for v, a in np.argwhere(ledger.any(axis=2))]
    np.savez_compressed(path, doors=names(sorted(doors_of(Tiling(start).pieces()[0]))), used=np.hstack([names(used), np.array([ledger[v, a] for v, a in used], dtype=np.int64).reshape(-1, 2)]),
                        pinned=np.array(sorted(start["pinned"]), dtype=np.int64).reshape(-1, 7), **arrays)


def same_states(mine, theirs):
    """(names of the arrays that differ, number compared) between the runner's own states of a run and M9's file."""
    rows = lambda x: sorted(map(tuple, x.tolist()))                                          # noqa: E731
    with np.load(mine) as a, np.load(theirs) as b:
        wrong, count = [k for k in ("doors", "used") if k in b.files and rows(a[k]) != rows(b[k])], 2
        for when in ("start", "end"):
            edges = ((a[f"{when}_nb"] >= 0) << np.arange(10)).sum(axis=1)
            for k, x in (("coord", a[f"{when}_coord"]), ("edges", edges), ("sect", a[f"{when}_sect"]), ("idx", a[f"{when}_idx"]), ("frozen", a[f"{when}_frozen"])):
                count += 1
                if x.shape != b[f"{when}_{k}"].shape or (x != b[f"{when}_{k}"]).any():
                    wrong.append(f"{when} {k}")
    return wrong, count


def from_file(path, run):
    """(start, end, checksums) from M9's file alone. The neighbours are found again from the coordinates and the edges, each edge from both of its ends. The file does not
    name the pinned tiles: they are the tiles of which every corner is marked, at the start. Energy, number of tiles and flips by energy change are in no file; the first two
    are counted here from the state, so that they are compared with the numbers that the run stored, the flips are taken from the run."""
    import hashlib
    from src.lattice.long_cells import long_cell
    from src.lattice.state import PeriodReducer
    if not hasattr(from_file, "reduce"):
        from scripts.m8.common import CELLS
        from_file.reduce = PeriodReducer(*long_cell(*CELLS["w55"]).periods)
    reduce, out, sums = from_file.reduce, [], []
    with np.load(path) as z:
        for when in ("start", "end"):
            x = {k: z[f"{when}_{k}"] for k in ("coord", "sect", "idx", "frozen", "edges")}
            sums.append(hashlib.sha256(b"".join(v.tobytes() for v in x.values())).hexdigest())
            places = [reduce(tuple(c)) for c in x["coord"].tolist()]
            slot = {p: v for v, p in enumerate(places)}
            if len(slot) != len(places) or (x["idx"] != x["coord"].sum(axis=1) + (x["idx"][0] - x["coord"][0].sum())).any():
                raise AssertionError(f"{path}: two vertices at one place, or an index that is not the sum of the coordinates.")
            nb = np.full((len(places), 10), -1, dtype=np.int64)
            for v, (c, bits) in enumerate(zip(x["coord"].tolist(), x["edges"].tolist())):
                for d in range(10):
                    if bits >> d & 1:
                        far = list(c)
                        far[d // 2 if d % 2 == 0 else (d + 5) % 10 // 2] += 1 if d % 2 == 0 else -1
                        nb[v, d] = slot[reduce(tuple(far))]
            for d in range(10):
                here = np.flatnonzero(nb[:, d] >= 0)
                if (nb[nb[here, d], (d + 5) % 10] != here).any():
                    raise AssertionError(f"{path}: an edge is known at one end only.")
            out.append({"nb": nb, "sect": x["sect"].astype(int), "idx": x["idx"].astype(int), "coord": x["coord"], "frozen": x["frozen"], "reduce": reduce})
        ledger = np.zeros((len(places), 5, 2), dtype=np.int64)
        for *place, a, came, left in z["used"].tolist():
            ledger[slot[tuple(place)], a] = came, left
    pinned = None
    for x in out:
        x["pinned"] = set()
        if pinned is None:
            bare = Tiling(x)
            pinned = {(*reduce(tuple(int(c) for c in x["coord"][v])), d // 2, e // 2) for v, a, top, b, d, e in bare.tiles if all(x["frozen"][w] for w in (v, a, top, b))}
        x["pinned"] = pinned
        whole = Tiling(x)
        x["energy"], x["n_tiles"], x["ledger"] = whole.mismatches()[0], len(whole.tiles), np.append(ledger.ravel(), 0)
        x["moves"] = {1: run["evidence"]["doors_sum"][1], -1: run["evidence"]["doors_sum"][3]} if "doors_sum" in run["evidence"] else {}
    return out[0], out[1], tuple(sums)


class Geometry:
    """Line I. Which tiles of a tiling belong to the seed strip and which to an obstacle, from their centres (own plane, own neighbours).

    strip      tiles whose centre lies within 4 edge lengths of the seed line, the line through the origin along the shorter period.
    obstacle   tiles whose centre lies within the disc or the ellipse; then, again and again, every tile left that shares fewer than two edges with tiles left, and every tile cut off
               from the largest connected part (docs/m7: no loose tiles at a wall).
    The plane is the mirror image of the one of src/lattice; the ellipses of the protocol lie at 0 and 90 degrees, which the mirror leaves as they are."""

    def __init__(self, periods, reduce):
        self.e = np.stack([np.cos(2 * np.pi * np.arange(5) / 5), np.sin(2 * np.pi * np.arange(5) / 5)], axis=1)
        self.p = np.array(periods, dtype=float) @ self.e
        length = np.hypot(*self.p.T)
        along = self.p[np.argmin(length)] / length.min()
        self.across, self.reduce = np.array([-along[1], along[0]]), reduce
        self.height = np.abs(self.p @ self.across).max()

    def wrap(self, x):
        """Shortest image of each difference."""
        x = x - np.round(x @ np.linalg.inv(self.p)) @ self.p
        near = np.array([[i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)]) @ self.p
        images = x[:, None] + near[None]
        return images[np.arange(len(x)), np.hypot(images[..., 0], images[..., 1]).argmin(axis=1)]

    def read(self, state):
        """(tiling, names of its tiles, their centres)."""
        tiling, coord = Tiling(state), state["coord"]
        d = np.array([[v, d // 2, e // 2] for v, _, _, _, d, e in tiling.tiles])
        names = [(*self.reduce(tuple(int(c) for c in coord[v])), int(i), int(j)) for v, i, j in d]
        return tiling, names, coord[d[:, 0]] @ self.e + (self.e[d[:, 1]] + self.e[d[:, 2]]) / 2

    def strip(self, centres, half=4.0):
        s = centres @ self.across
        return set(np.flatnonzero(np.abs(s - self.height * np.round(s / self.height)) <= half).tolist())

    def obstacle(self, tiling, centres, centre, form):
        x = self.wrap(centres - np.array(centre) @ self.p)
        if form[0] == "disc":
            inside = np.hypot(*x.T) < form[1]
        else:
            t = np.radians(form[3])
            inside = ((x @ [np.cos(t), np.sin(t)]) / form[1]) ** 2 + ((x @ [-np.sin(t), np.cos(t)]) / form[2]) ** 2 < 1
        out = set(np.flatnonzero(inside).tolist())
        beside = [[] for _ in tiling.tiles]
        for (t, _), (back, front, *_) in tiling.cross.items():
            beside[t] += [u for u in (tiling.behind.get(back), tiling.ahead.get(front)) if u is not None]
        while True:
            loose = {t for t in range(len(beside)) if t not in out and sum(u not in out for u in beside[t]) < 2}
            if not loose:
                left, parts = set(range(len(beside))) - out, []
                while left:
                    part = stack = [left.pop()]
                    for t in stack:                                                  # grows while it is read
                        new = [u for u in beside[t] if u in left]
                        left.difference_update(new)
                        stack += new
                    parts.append(part)
                loose = {t for part in sorted(parts, key=len)[:-1] for t in part}
            if not loose:
                return out
            out |= loose

    def without(self, state, tiling, gone):
        """The state with these tiles taken away, as bare arrays: corners emptied, edges without a tile dropped."""
        sect, nb = state["sect"].copy(), state["nb"].copy()
        for (v, d), t in tiling.at.items():
            if t in gone:
                sect[v] &= ~(1 << d)
        for edge in tiling.edges():
            if all(t is None or t in gone for t in (tiling.ahead.get(edge), tiling.behind.get(edge))):
                v, d = edge[0], 2 * edge[1]
                nb[nb[v, d], (d + 5) % 10] = -1
                nb[v, d] = -1
        return state | {"sect": sect, "nb": nb}


def hold(e):
    """{check: does it hold}: two counts of one thing agree; no violation; pieces and closed ribbons are as many as at the start."""
    pairs = {"recount", "tiles", "doors_sum", "count"}
    return {k: v[::2] == v[1::2] if k in pairs else v[0] == 0 and (k not in ("pieces", "closed") or v[1] == v[2]) for k, v in e.items()}


# ---- the program tried
def _against_forced(gate):
    from g58_child import layout
    from src.sampler.fast.arrival import ArrivalSampler
    count, bad, ends, doors, runs = 0, [], 0, 0, 0
    for cell in ("square", "long"):
        for kind in ("pore", "pin", "none"):
            for k in range(20 if kind == "none" else 30):
                s = ArrivalSampler(layout(cell, kind)[0], (0.0, 0.7, 2.0)[k % 3], seed=f"G64/H/{kind}/{k}")
                s.advance((k * 7) * s.n)
                state = capture(s)
                named, closed = Tiling(state).pieces()
                name = lambda edge: (s._reduce(tuple(int(x) for x in state["coord"][edge[0]])), edge[1])              # noqa: E731
                mine = {(name(b), name(a)): (-p[0], p[1], p[2][::-1], p[3], -p[4], p[5]) for (a, b), p in named.items()}
                now = s.pieces()
                theirs = {tuple((tuple(v), a) for v, a in p.ends): (p.lean_sum, p.least, tuple(p.free), len(p.tiles), p.net, sum(map(abs, p.sides))) for p in now if p.ends}
                rings = sorted((p.family, -p.lean_sum, -p.net, len(p.tiles), sum(map(abs, p.sides))) for p in now if not p.ends)
                runs, count, ends, doors = runs + 1, count + len(now), ends + len(theirs), doors + sum(sum(p[2]) for p in named.values())
                if mine != theirs or sorted(closed) != rings:
                    bad.append(f"{cell} {kind} {k}")
    gate.line("pieces, D, net, least, doors against src/measures/forced.py", not bad, f"{runs} states, {count} pieces, {ends} with ends, {doors} doors; states that differ: {bad[:5] or 'none'}")


def _faults(gate):
    """Every number that can go wrong is made wrong once in the end state of a run on the long cell with a pore, and in one with a pin."""
    from g58_child import layout
    from src.sampler.fast.arrival import ArrivalSampler
    missed, seen = [], []
    for kind in ("pore", "pin"):
        s = ArrivalSampler(layout("long", kind)[0], 0.0, seed=f"G64/H/faults/{kind}")
        start = capture(s)
        s.advance(50 * s.n)
        s.set_beta(1.0)
        s.advance(500 * s.n)
        end = capture(s)
        good = hold(evidence(start, end))
        if set(good) != set(CHECKS) or not all(good.values()):
            missed.append(f"{kind}: the good run fails {[k for k, v in good.items() if not v]}")
        a, named = Tiling(start), Tiling(start).pieces()[0]
        doors = sorted(doors_of(named))
        shut = sorted(set(e for ends in named for e in ends) - set(doors))
        wall, spot = a.still()[0], lambda edge: edge[0] * 10 + edge[1] * 2

        def changed(**new):
            return end | {k: v for k, v in new.items()}

        def ledger(edge, side, by):
            out = end["ledger"].copy()
            out[spot(edge) + side] += by
            return out
        coord = end["coord"].copy()
        coord[wall, 0] += 1
        cases = [("recount count", changed(energy=end["energy"] + 1)), ("tiles", changed(n_tiles=end["n_tiles"] + 1)), ("still", changed(coord=coord)),
                 ("doors_free doors_sum", changed(ledger=ledger(shut[0], 0, 1))), ("doors_sum", changed(moves=end["moves"] | {1: end["moves"].get(1, 0) + 1})),
                 ("doors_sum", changed(moves=end["moves"] | {-1: end["moves"].get(-1, 0) + 1}))]
        if doors:
            cases += [("doors_sum", changed(ledger=ledger(doors[0], side, 1))) for side in (0, 1)]
        for wanted, broken in cases:
            fails = {k for k, v in hold(evidence(start, broken)).items() if not v}
            seen.append(f"{kind} {wanted}")
            if fails != set(wanted.split()):
                missed.append(f"{kind} {wanted}: {sorted(fails)}")
        numbers = evidence(start, end)
        for name, place, value in (("pieces", 0, 1), ("pieces", 1, 0), ("closed", 0, 1), ("closed", 1, -1), ("turnstile", 0, 1), ("floor", 0, 1), ("still", 0, -1)):
            wrong = {k: list(v) for k, v in numbers.items()}
            wrong[name][place] = value
            seen.append(f"{kind} {name}[{place}]")
            if {k for k, v in hold(wrong).items() if not v} != {name}:
                missed.append(f"{kind} {name}[{place}] = {value}")
        other = capture(ArrivalSampler(layout("long", "pin" if kind == "pore" else "pore")[0], 0.0, seed="G64/H/other"))
        fails = {k for k, v in hold(evidence(start, other)).items() if not v}
        seen.append(f"{kind} another layout")
        if not {"still", "pieces", "turnstile"} <= fails:
            missed.append(f"{kind}, the end belongs to another layout: only {sorted(fails)} fail")
    gate.line("a fault in the state or in one number fails its check and no other", not missed, f"{len(seen)} faults: {', '.join(seen)}; missed: {missed or 'none'}")


if __name__ == "__main__":
    from common import Gate
    g = Gate("G64H_test", "The ten checks of M9's runs by another hand: the program tried")
    _against_forced(g)
    _faults(g)
    sys.exit(0 if g.close() else 1)
