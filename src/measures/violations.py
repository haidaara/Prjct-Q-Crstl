"""Matching-rule violations in three kinds, with their places (Tang and Jaric 1990, Eq. 2.1).

Every rhombus carries two double arrows and two single arrows (their Fig. 1a). On a shared
edge the two tiles each put one arrow, and the pair is

    matched       (SS)+ or (DD)+ : same kind, same direction
    "single"      (SS)-          : two single arrows, opposite
    "double"      (DD)-          : two double arrows, opposite
    "mixed"       (SD)+ or (SD)- : one single and one double, either way

The decoration of one tile is one bit: at which of its two like corners the double arrows meet
(the *apex*).

* A tile with corners base, base + e_i, base + e_j, base + e_i + e_j has corner indices
  s, s + 1, s + 1, s + 2. Double arrows sit on the edges that end at a vertex of index 1 or 4
  and point to it (de Bruijn 1981, Sec. 5). So s = 1 puts the apex at the base (bit 0) and
  s = 2 puts it at the top corner (bit 1). For a thick tile these are its two 72-degree
  corners, for a thin tile its two 144-degree corners.
* The two single arrows are the edges at the opposite corner O. A single arrow points to the
  end of its edge where its own tile has an obtuse angle, as drawn in Tang and Jaric's
  Fig. 1(a) and de Bruijn's Fig. 1: away from O in a thick tile, to O in a thin one. Two
  single arrows agree exactly when the two tiles are both acute or both obtuse at the same
  end, which is de Bruijn's condition (lemma before his Theorem 5.1) and the rule
  ``checks.single_arrow_violations`` of M1 uses. (Until 10 December 2026 this module pointed
  the single arrow to the acute end; reversing every single arrow changes no count, because
  a mixed pair is a violation either way.)

``source="index"`` reads the bit from the vertex index, as the four-level model does. There a
double or mixed violation cannot occur, and the single count is the energy of Tang and Jaric's
four-level model. A tile with s outside {1, 2} (possible only with the index rule off) has no
decoration and is reported as undecorated; so are the shared edges it touches.
``source="stored"`` reads the bit kept with the tile (``state.tile_arrow``: 0 or 1), which
travels with the tile through a flip (the "transported arrows" of the 9 December prototype).
"""

from ..lattice.state import is_thick


def tile_bit(state, serial, source="index"):
    """0 (apex at the base), 1 (apex at the top corner) or None (no decoration)."""
    if source == "stored":
        bit = state.tile_arrow[serial]
        return bit if bit in (0, 1) else None
    if source != "index":
        raise ValueError(f"Unknown decoration source {source!r}.")
    s = state.index(state.tile_base[serial])
    return 0 if s == 1 else 1 if s == 2 else None


def decorate_from_index(state):
    """Write the index-derived bit into ``tile_arrow`` of every tile. Returns the number of
    tiles left without one."""
    missing = 0
    for serial in range(len(state.tile_base)):
        bit = tile_bit(state, serial, "index")
        state.tile_arrow[serial] = bit
        missing += bit is None
    return missing


def arrow_on_edge(state, serial, edge, bit):
    """(kind, head) the tile puts on the edge (low endpoint, family): kind 'S' or 'D', head
    'low' or 'high' (the end of the edge the arrow points to)."""
    low, family = edge
    corner = state.tile_corners[serial].index(low)      # 0 base, 1 +e_i, 2 +e_j, 3 top
    i = state.tile_i[serial]
    # The edge leaves ``low`` along +family, so ``low`` is the base, or the corner one step
    # along the other family.
    at_base = corner == 0
    if not at_base and corner != (2 if family == i else 1):
        raise ValueError(f"Tile {serial} does not lie on edge {edge}.")
    if (bit == 0) == at_base:
        # the edge touches the apex: a double arrow pointing to the apex
        return "D", ("low" if at_base else "high")
    # the edge touches the opposite corner O: low end when the apex is the top corner
    o_end = "low" if at_base else "high"
    # single arrow: to the obtuse end, which is O in a thin tile and the other end in a thick one
    if is_thick(i, state.tile_j[serial]):
        return "S", ("high" if o_end == "low" else "low")
    return "S", o_end


def violation_census(state, source="index"):
    """Count and locate the three kinds of violation on the shared edges.

    Returns {"single": [...], "double": [...], "mixed": [...], "undecorated_edges": [...],
    "undecorated_tiles": n, "shared_edges": n, "counts": {...}}. Edges are (low endpoint,
    family) keys of ``state.edge_tiles``. Open edges (rim, pore) carry one arrow and are not
    counted: what they cost is a choice of the energy model (M3).
    """
    bits = {}
    out = {"single": [], "double": [], "mixed": [], "undecorated_edges": []}
    shared = 0
    for edge, tiles in state.edge_tiles.items():
        if len(tiles) != 2:
            continue
        shared += 1
        arrows = []
        for serial in tiles:
            if serial not in bits:
                bits[serial] = tile_bit(state, serial, source)
            if bits[serial] is None:
                arrows = None
                break
            arrows.append(arrow_on_edge(state, serial, edge, bits[serial]))
        if arrows is None:
            out["undecorated_edges"].append(edge)
        elif arrows[0][0] != arrows[1][0]:
            out["mixed"].append(edge)
        elif arrows[0][1] != arrows[1][1]:
            out["single" if arrows[0][0] == "S" else "double"].append(edge)
    undecorated = sum(1 for t in range(len(state.tile_base))
                      if state.tile_present[t] and tile_bit(state, t, source) is None)
    out["undecorated_tiles"] = undecorated
    out["shared_edges"] = shared
    out["counts"] = {k: len(out[k]) for k in ("single", "double", "mixed", "undecorated_edges")}
    # Reversed single pairs on the edges of each of the five directions. On a periodic cell
    # each of the five numbers keeps its parity under allowed flips (counted on 10 December
    # by the References thread, not proved): a test for M3 and M4.
    by_family = [0] * 5
    for _, family in out["single"]:
        by_family[family] += 1
    out["single_by_family"] = tuple(by_family)
    return out


def violation_counts(state, source="index"):
    return violation_census(state, source)["counts"]


def weighted_violations(state, e_single=1.0, e_double=1.0, e_mixed=1.0, source="index"):
    """Eq. 2.2 of Tang and Jaric with the three bond energies of Eq. 2.1. Raises when a tile
    has no decoration: such a state is outside the model (infinite energy in the four-level
    reading), not a state of energy zero."""
    census = violation_census(state, source)
    if census["undecorated_tiles"]:
        raise ValueError(f"{census['undecorated_tiles']} tiles have no decoration.")
    c = census["counts"]
    return e_single * c["single"] + e_double * c["double"] + e_mixed * c["mixed"]
