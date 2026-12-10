"""Converters: the project's existing tiling JSON <-> TilingState, and the core's own save format.

Existing ("legacy") format, as written by the generator and read by the old engines:
each tile has ``lattice_coords`` = the HIGHEST corner of its lattice face and ``strips`` naming
its two edge families (src/tilings/penrose_lift.py, ``lattice_corners``). The corner positions
in those files are decimals rounded to six places; the integers are exact.
"""

import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

from .checks import check_single_lift
from .state import TilingState, is_thick, project, step

LEGACY_TOLERANCE = 2e-6          # same value as penrose_lift.VERTEX_TOLERANCE
NATIVE_FORMAT = "qcrstl-lattice-state"
NATIVE_VERSION = 1


def legacy_face(tile):
    """(base, i, j) of a legacy tile record."""
    upper = tile.get("lattice_coords")
    strips = tile.get("strips")
    if (not isinstance(upper, (list, tuple)) or len(upper) != 5
            or not all(type(x) is int for x in upper)):
        raise ValueError(f"Tile {tile.get('id')}: lattice_coords must be five integers. "
                         "Files without integer labels are refused, not repaired.")
    try:
        i, j = sorted(strip["family"] for strip in strips)
        multiples = {strip["family"]: strip["multiple"] for strip in strips}
    except (TypeError, KeyError, ValueError):
        raise ValueError(f"Tile {tile.get('id')}: strips must name two edge families.") from None
    if not 0 <= i < j < 5 or multiples != {i: upper[i], j: upper[j]}:
        raise ValueError(f"Tile {tile.get('id')}: strips disagree with lattice_coords.")
    base = list(upper)
    base[i] -= 1
    base[j] -= 1
    return tuple(base), i, j


def from_legacy(data, four_level=None, index_offset=None):
    """Build a TilingState from a legacy tiling dictionary.

    The stored integer labels are the truth. A file whose labels are missing, disagree with
    its strips, or do not lie in one lift (``checks.check_single_lift``) is refused with
    ValueError; nothing is rebuilt from positions here.

    The serial number of a tile is its position in ``data["tiles"]``. The index offset is
    fixed here, once: the value that puts the most vertices on the indices 1..4 (for a
    tiling within four consecutive sums that is all of them), unless ``index_offset`` is
    given. ``four_level=None`` switches the rule on exactly when no vertex lies outside;
    ``four_level=True`` refuses a file that has vertices of index 0 or 5 or beyond;
    ``four_level=False`` accepts it (count them with ``checks.outside_four_levels``).
    Tiles marked ``removed`` become pore tiles, tiles marked ``immobile`` become pinned.
    """
    tiles = data["tiles"]
    faces = [legacy_face(tile) for tile in tiles]
    present = [not tile.get("removed", False) for tile in tiles]
    pinned = [bool(tile.get("immobile", False)) for tile in tiles]
    state = TilingState(faces, present=present, pinned=pinned)
    check_single_lift(state)
    sums = Counter(sum(v) for v in state.slot_vert)
    if index_offset is None:
        low = max(range(min(sums), max(sums) + 1),
                  key=lambda start: (sum(sums.get(start + d, 0) for d in range(4)), -start))
        index_offset = 1 - low
    state.index_offset = int(index_offset)
    outside = sum(n for value, n in sums.items() if not 1 <= value + state.index_offset <= 4)
    if four_level and outside:
        raise ValueError(f"{outside} vertices lie outside the four index levels; "
                         "load with four_level=False to accept and count them.")
    state.four_level = (outside == 0) if four_level is None else bool(four_level)
    state.metadata = {
        "legacy_metadata": data.get("metadata", {}),
        "legacy_tile_fields": [
            {k: v for k, v in tile.items() if k not in ("lattice_coords", "strips")} for tile in tiles
        ],
        "legacy_extra": {k: v for k, v in data.items() if k not in ("metadata", "tiles", "adjacency_graph")},
    }
    return state


def to_legacy(state):
    """Legacy dictionary from a state. Geometry fields are recomputed from the integers.

    Fields the core does not own (energies, classes, growth status ...) are carried over
    unchanged from the loaded file when the state came from one. ``vertices`` are projected
    and rounded to six decimals as in the stored files, ``neighbors`` and the adjacency graph
    are rebuilt from the edge table, ``type`` follows from the two families.
    """
    carried = state.metadata.get("legacy_tile_fields")
    tiles, adjacency = [], {}
    for serial in range(len(state.tile_base)):
        base, i, j = state.face(serial)
        upper = step(step(base, i, 1), j, 1)
        record = dict(carried[serial]) if carried else {}
        present = state.tile_present[serial]
        polygon = [project(upper), project(step(upper, j, -1)), project(base), project(step(upper, i, -1))]
        neighbours = sorted(set(state.neighbours(serial))) if present else []
        record.update({
            "id": serial,
            "type": "THICK" if is_thick(i, j) else "THIN",
            "vertices": [[round(x, 6), round(y, 6)] for x, y in polygon],
            "center": [sum(p[0] for p in polygon) / 4, sum(p[1] for p in polygon) / 4],
            "lattice_coords": list(upper),
            "strips": [{"family": i, "multiple": upper[i]}, {"family": j, "multiple": upper[j]}],
            "neighbors": neighbours,
            "immobile": state.tile_pinned[serial],
        })
        if not present:
            record["removed"] = True
        elif "removed" in record:
            record["removed"] = False
        tiles.append(record)
        adjacency[str(serial)] = neighbours
    out = dict(state.metadata.get("legacy_extra", {}))
    out["metadata"] = state.metadata.get("legacy_metadata", {})
    out["tiles"] = tiles
    out["adjacency_graph"] = adjacency
    return out


def load_legacy(path, **kwargs):
    with open(path, encoding="utf-8") as handle:
        return from_legacy(json.load(handle), **kwargs)


# ---------------------------------------------------------------------- native format
def provenance(commit=None, inputs=(), seeds=None, model=None, note=None):
    """Record of where a saved state comes from: commit, input hashes, seeds, model name.

    ``inputs`` are file paths; each is stored with its SHA-256. ``commit`` defaults to the
    current git commit of the working directory when it can be read.
    """
    if commit is None:
        try:
            commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                                    check=True, cwd=Path(__file__).resolve().parent).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            commit = "unknown"
    hashes = {}
    for path in inputs:
        hashes[str(path)] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return {"commit": commit, "input_sha256": hashes, "seeds": seeds, "model": model, "note": note}


def to_native(state, rng_state=None, include_metadata=True, provenance=None):
    """Plain dictionary holding the whole state as integers (plus an optional generator state).

    The boundary and model convention travel with the state: format version, period vectors,
    index offset, index rule. ``provenance`` (see the function of that name) adds the commit,
    input hashes and seeds.
    """
    sig = state.signature()
    return {
        "format": NATIVE_FORMAT,
        "version": NATIVE_VERSION,
        "periods": None if sig["periods"] is None else [list(p) for p in sig["periods"]],
        "index_offset": sig["index_offset"],
        "index_range": None if sig["index_range"] is None else list(sig["index_range"]),
        "tiles": [list(base) + [i, j] for base, i, j in sig["faces"]],
        "present": [int(x) for x in sig["present"]],
        "pinned": [int(x) for x in sig["pinned"]],
        "arrows": sig["arrows"],
        "vertex_order": [list(v) for v in sig["vertex_order"]],
        "flip_count": state.flip_count,
        "rng_state": rng_state,
        "provenance": provenance,
        "metadata": state.metadata if include_metadata else {},
    }


def from_native(data):
    """(state, rng_state) from a dictionary written by ``to_native``."""
    if data.get("format") != NATIVE_FORMAT or data.get("version") != NATIVE_VERSION:
        raise ValueError("Not a lattice state of a version this code reads.")
    faces = [(tuple(row[:5]), row[5], row[6]) for row in data["tiles"]]
    state = TilingState(faces, periods=data["periods"], index_offset=data["index_offset"],
                        present=data["present"], pinned=data["pinned"],
                        arrows=data["arrows"], vertex_order=data["vertex_order"],
                        metadata=data.get("metadata"))
    state.index_range = None if data["index_range"] is None else tuple(data["index_range"])
    state.flip_count = data.get("flip_count", 0)
    check_single_lift(state)
    if data.get("provenance") is not None:
        state.metadata = dict(state.metadata, provenance=data["provenance"])
    return state, data.get("rng_state")


def save_native(state, path, rng_state=None, include_metadata=True, provenance=None):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(to_native(state, rng_state, include_metadata, provenance), handle, separators=(",", ":"))


def load_native(path):
    with open(path, encoding="utf-8") as handle:
        return from_native(json.load(handle))
