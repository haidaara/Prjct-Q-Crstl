"""C clusters of Jeong and Steinhardt (PRB 55, 3520 (1997), Sec. III and Fig. 3).

"A C cluster is composed of five fat and two thin rhombi plus two side hexagons composed of
two fat and one thin rhombus each", each side hexagon filled either way: nine fat and four
thin tiles. Their proposition: among all tilings by the two rhombi, with no matching rule,
the Penrose tiling alone has the largest density of C clusters, 1/(3 tau + 1) per area of one
thin rhombus, up to patches of zero density. So the density needs neither arrows nor the
vertex index nor a reference tiling.

The paper gives the cluster as a drawing. The template below was obtained from the reference
tiling by ``scripts/m2/derive_c_cluster.py`` and compared with their Fig. 3(a): 1/(3 tau + 1)
is exactly the density of J vertices (tau^-3 per vertex), so in a Penrose tiling every J vertex
is the centre of one C cluster; the seven central tiles are the tiles found round every J
vertex that make up the drawing's "Jack configuration", and the two side hexagons are the two
mirror-image long hexagons that touch it. Coordinates are lattice steps from the J vertex.
"""

from math import pi, sin

from ..lattice.state import is_thick

TAU = (1 + 5 ** 0.5) / 2
IDEAL_DENSITY = 1 / (3 * TAU + 1)       # per area of a thin rhombus (Jeong and Steinhardt)

SYMMETRIES = [(r, sign, mirror) for r in range(5) for sign in (1, -1) for mirror in (False, True)]

# Seven central tiles (five thick, two thin), relative to the J vertex at the origin.
CORE = (
    ((-1, 0, 0, 0, 0), 0, 1), ((-1, 0, 0, 0, 0), 0, 3), ((-1, 0, 0, 1, 0), 0, 4),
    ((0, 0, -1, 0, 0), 1, 2), ((0, 0, -1, 0, 1), 2, 3), ((0, 0, -1, 0, 0), 2, 4),
    ((0, 0, 0, 0, 0), 3, 4),
)
# Outlines (six vertices each) of the two side hexagons.
SIDE_HEXAGONS = (
    ((-1, 0, 0, 0, 0), (-1, 0, 0, 1, 0), (-1, 0, 1, 1, 0), (-1, 1, 0, 0, 0), (-1, 1, 1, 0, 0), (-1, 1, 1, 1, 0)),
    ((0, 0, -1, 0, 0), (0, 0, -1, 0, 1), (0, 1, -1, 0, 0), (1, 0, -1, 0, 1), (1, 1, -1, 0, 0), (1, 1, -1, 0, 1)),
)


def transform_vector(n, g):
    """Image of a lattice vector under a symmetry of the five-fold star: an optional mirror
    (family a -> -a), a rotation by r families, and an optional point inversion."""
    r, sign, mirror = g
    out = [0] * 5
    for a, value in enumerate(n):
        b = (-a) % 5 if mirror else a
        out[(b + r) % 5] = sign * value
    return tuple(out)


def transform_face(face, g):
    """Image of a face (base, i, j) given relative to some vertex."""
    base, i, j = face
    r, sign, mirror = g
    i2 = (-i) % 5 if mirror else i
    j2 = (-j) % 5 if mirror else j
    i2, j2 = (i2 + r) % 5, (j2 + r) % 5
    new = list(transform_vector(base, g))
    if sign < 0:
        new[i2] -= 1
        new[j2] -= 1
    return tuple(new), min(i2, j2), max(i2, j2)


def hexagon_fillings(outline):
    """The two ways of filling a hexagon given by its six outline vertices: two triples of
    faces, one for each of the two corners of the unit cube that are not on the outline."""
    low = tuple(min(p[a] for p in outline) for a in range(5))
    families = [a for a in range(5) if any(p[a] != low[a] for p in outline)]
    if len(families) != 3:
        raise ValueError("Not the outline of a hexagon.")
    present = set(tuple(p) for p in outline)
    fillings = []
    for bits in ((b0, b1, b2) for b0 in (0, 1) for b1 in (0, 1) for b2 in (0, 1)):
        centre = list(low)
        for family, bit in zip(families, bits):
            centre[family] += bit
        if tuple(centre) in present:
            continue
        faces = []
        for k in range(3):                  # the face at the centre that is normal to k
            i, j = sorted(f for f in families if f != families[k])
            base = list(low)
            base[families[k]] = centre[families[k]]
            faces.append((tuple(base), i, j))
        fillings.append(tuple(faces))
    if len(fillings) != 2:
        raise ValueError("Not the outline of a hexagon.")
    return tuple(fillings)


def _templates():
    seen, out = set(), []
    for g in SYMMETRIES:
        core = frozenset(transform_face(f, g) for f in CORE)
        if core in seen:
            continue
        seen.add(core)
        sides = tuple(hexagon_fillings([transform_vector(p, g) for p in outline])
                      for outline in SIDE_HEXAGONS)
        out.append((tuple(core), sides))
    return out


TEMPLATES = _templates()
CLUSTER_TILES = 13


def _key(state, centre, face):
    base = tuple(a + b for a, b in zip(face[0], centre))
    if state._reduce:
        base = state._reduce(base)
    return (base, face[1], face[2])


def _present(state, centre, faces):
    """The reduced keys of ``faces`` placed at ``centre`` if all are tiles of the state, else
    None."""
    keys = [_key(state, centre, f) for f in faces]
    return keys if all(k in state.faces for k in keys) else None


def c_cluster_centres(state):
    """Vertices that are the centre of a complete C cluster: all thirteen tiles present and
    all thirteen different. On a periodic cell smaller than the cluster the template wraps
    onto the same tiles twice (the 11-tile cell); that is not a cluster and is not counted."""
    out = []
    for vertex in state.slot_vert:
        if len(state.vert_tiles[vertex]) != 5:
            continue
        for core, sides in TEMPLATES:
            found = _present(state, vertex, core)
            if found is None:
                continue
            for side in sides:
                filling = next((keys for keys in (_present(state, vertex, f) for f in side)
                                if keys is not None), None)
                if filling is None:
                    found = None
                    break
                found = found + filling
            if found is not None and len(set(found)) == CLUSTER_TILES:
                out.append(vertex)
                break
    return out


def c_cluster_density(state):
    """{"count", "density", "ratio"}: density per area of one thin rhombus, and its ratio to
    the Penrose value 1/(3 tau + 1). On an open patch the clusters cut by the rim are missing,
    so the ratio of a perfect patch is a little below 1."""
    count = len(c_cluster_centres(state))
    thick = sum(1 for (_, i, j) in state.faces if is_thick(i, j))
    area = thick * sin(2 * pi / 5) / sin(pi / 5) + (state.n_tiles - thick)
    density = count / area
    return {"count": count, "density": density, "ratio": density / IDEAL_DENSITY}
