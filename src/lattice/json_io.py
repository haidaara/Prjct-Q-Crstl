"""Converters: the project's existing tiling JSON <-> TilingState, and the core's own save format.

Existing ("legacy") format, as written by the project's first generator and read by its first
engine (both removed from main; kept under the tag m0-december-baseline): each tile has ``lattice_coords`` = the HIGHEST corner of its lattice face and ``strips`` naming
its two edge families. The corner positions
in those files are decimals rounded to six places; the integers are exact.
"""

import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

from .arguments import need
from .checks import validate_import
from .state import TilingState, is_thick, project, step

LEGACY_TOLERANCE = 2e-6          # the stored corners are rounded to six decimals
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


def legacy_index_offset(metadata):
    """Index offset that follows from how a file was generated, or None when it does not say.

    ``lattice_index_offset`` (written by ``to_legacy``) is taken as it stands. A file made by
    the project's generator (``method == "cut_and_project"``, labels floor(x.e_a - offset_a))
    with offsets adding to an integer S has label sums -S-4 .. -S-1, so the offset is 5 + S.
    """
    if not isinstance(metadata, dict):
        return None
    if type(metadata.get("lattice_index_offset")) is int:
        return metadata["lattice_index_offset"]
    offsets = metadata.get("offsets")
    if metadata.get("method") == "cut_and_project" and isinstance(offsets, list) and len(offsets) == 5:
        total = sum(offsets)
        if abs(total - round(total)) < 1e-9:
            return 5 + round(total)
    return None


def from_legacy(data, four_level=None, index_offset=None):
    """Build a TilingState from a legacy tiling dictionary.

    The stored integer labels are the truth. A file whose labels are missing, disagree with
    its strips, do not lie in one lift or overlap (``checks.validate_import``) is refused
    with ValueError; nothing is rebuilt from positions here.

    The serial number of a tile is its position in ``data["tiles"]``.

    Index offset, fixed here once. It is NOT guessed from the vertices that happen to be
    present (a small cut-out can show fewer than four index values). Order of sources:
    the ``index_offset`` argument; the file's own record (``legacy_index_offset``). The
    vertex sums are then only a check: an offset that leaves vertices outside 1..4 while a
    shifted one would hold them all is refused. With no source, the offset is accepted from
    the sums only when they span exactly four consecutive values; otherwise the file is
    refused until the caller passes ``index_offset``.

    ``four_level=None`` switches the rule on exactly when no vertex lies outside 1..4;
    ``four_level=True`` refuses a file that has vertices outside;
    ``four_level=False`` accepts it (count them with ``checks.outside_four_levels``).

    Tiles marked ``removed`` become pore tiles. Tiles marked ``immobile = true`` or
    ``flippable = false`` become pinned; ``metadata["legacy_pinned_by"]`` records which
    field did it.
    """
    tiles = data["tiles"]
    faces = [legacy_face(tile) for tile in tiles]
    present = [not tile.get("removed", False) for tile in tiles]
    pinned_by = {}
    for serial, tile in enumerate(tiles):
        reasons = [name for name, binding in (("immobile", tile.get("immobile") is True),
                                              ("flippable", tile.get("flippable") is False)) if binding]
        if reasons:
            pinned_by[serial] = reasons
    pinned = [serial in pinned_by for serial in range(len(tiles))]
    state = TilingState(faces, present=present, pinned=pinned)
    validate_import(state)

    sums = Counter(sum(v) for v in state.slot_vert)
    low, high = min(sums), max(sums)
    source = "argument"
    if index_offset is None:
        index_offset = legacy_index_offset(data.get("metadata"))
        source = "file"
    if index_offset is None:
        if high - low != 3:
            raise ValueError(
                f"The file does not say how its labels were made and its vertex sums span "
                f"{high - low + 1} value(s), so the index offset cannot be known. "
                "Pass index_offset.")
        index_offset, source = 1 - low, "four consecutive sums"
    outside = sum(n for value, n in sums.items() if not 1 <= value + index_offset <= 4)
    if outside and high - low <= 3:
        raise ValueError(f"Index offset {index_offset} (from {source}) leaves {outside} vertices "
                         "outside 1..4 although the sums fit in four values: wrong offset.")
    state.index_offset = int(index_offset)
    if four_level and outside:
        raise ValueError(f"{outside} vertices lie outside the four index levels; "
                         "load with four_level=False to accept and count them.")
    state.four_level = (outside == 0) if four_level is None else bool(four_level)
    state.metadata = {
        "legacy_metadata": data.get("metadata", {}),
        "legacy_tile_fields": [
            {k: v for k, v in tile.items() if k not in ("lattice_coords", "strips")} for tile in tiles
        ],
        "legacy_extra": {k: v for k, v in data.items()
                         if k not in ("metadata", "tiles", "adjacency_graph", "lattice_export")},
        "legacy_pinned_by": {str(k): v for k, v in pinned_by.items()},
        "index_offset_source": source,
    }
    return state


def to_legacy(state):
    """Legacy dictionary from a state. Geometry fields are recomputed from the integers.

    ``vertices`` (rounded to six decimals as in the stored files), ``center``, ``type``,
    ``lattice_coords``, ``strips``, ``neighbors`` and the adjacency graph describe the state
    as it is now. Every other field of a loaded file (energies, classes, growth status ...)
    is carried over unchanged: it is a snapshot of the loaded tiling. The top-level entry
    ``lattice_export`` says so: ``derived_fields_stale`` is true as soon as one flip has been
    carried out since loading, and names the fields concerned.

    A legacy file is not a checkpoint. It does not hold the vertex slot order or the tile
    arrow states, so a run reloaded from it will not continue identically under a seeded
    sampler, and transported arrows are lost. Use ``to_native`` to save a run.

    A pin is written back through the field that caused it; a pin set in the core is written
    as ``immobile``. A file that had no ``immobile`` field does not gain one otherwise.
    """
    carried = state.metadata.get("legacy_tile_fields")
    pinned_by = state.metadata.get("legacy_pinned_by", {})
    tiles, adjacency = [], {}
    snapshot_fields = set()
    for serial in range(len(state.tile_base)):
        base, i, j = state.face(serial)
        upper = step(step(base, i, 1), j, 1)
        record = dict(carried[serial]) if carried else {}
        present = state.tile_present[serial]
        polygon = [project(upper), project(step(upper, j, -1)), project(base), project(step(upper, i, -1))]
        neighbours = sorted(set(state.neighbours(serial))) if present else []
        fresh = {
            "id": serial,
            "type": "THICK" if is_thick(i, j) else "THIN",
            "vertices": [[round(x, 6), round(y, 6)] for x, y in polygon],
            "center": [sum(p[0] for p in polygon) / 4, sum(p[1] for p in polygon) / 4],
            "lattice_coords": list(upper),
            "strips": [{"family": i, "multiple": upper[i]}, {"family": j, "multiple": upper[j]}],
            "neighbors": neighbours,
        }
        snapshot_fields.update(k for k in record if k not in fresh
                               and k not in ("immobile", "flippable", "removed"))
        record.update(fresh)
        pinned, reasons = state.tile_pinned[serial], pinned_by.get(str(serial), [])
        if pinned:
            if "flippable" in reasons:
                record["flippable"] = False
            if "immobile" in reasons or "flippable" not in reasons:
                record["immobile"] = True
        else:
            if "immobile" in record:
                record["immobile"] = False
            if record.get("flippable") is False:
                record["flippable"] = True
        if not present:
            record["removed"] = True
        elif "removed" in record:
            record["removed"] = False
        tiles.append(record)
        adjacency[str(serial)] = neighbours
    out = dict(state.metadata.get("legacy_extra", {}))
    metadata = dict(state.metadata.get("legacy_metadata", {}))
    if legacy_index_offset(metadata) != state.index_offset:
        metadata["lattice_index_offset"] = state.index_offset
    out["metadata"] = metadata
    out["tiles"] = tiles
    out["adjacency_graph"] = adjacency
    out["lattice_export"] = {
        "flips_since_load": state.flip_count,
        "derived_fields_stale": bool(snapshot_fields) and state.flip_count > 0,
        "snapshot_fields": sorted(snapshot_fields),
        "note": "snapshot_fields were copied from the loaded file and are not recomputed by the lattice core",
    }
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
    if state.rule is not None:
        raise ValueError("This state has an unnamed rule hook (a Python function). It cannot be "
                         "saved; a checkpoint must be able to restore the rule in force.")
    sig = state.signature()
    return {
        "format": NATIVE_FORMAT,
        "version": NATIVE_VERSION,
        "periods": None if sig["periods"] is None else [list(p) for p in sig["periods"]],
        "index_offset": sig["index_offset"],
        "rule": ({"name": "none"} if sig["index_range"] is None
                 else {"name": "index_range", "range": list(sig["index_range"])}),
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
    if "rule" not in data and "index_range" in data:       # as the first commit of M1 wrote it
        span = data["index_range"]
        data = dict(data, rule={"name": "none"} if span is None else {"name": "index_range", "range": span})
    need(data, ("tiles", "periods", "index_offset", "rule", "present", "pinned", "arrows",
                "vertex_order"), "The state file")
    if any(len(row) != 7 for row in data["tiles"]):
        raise ValueError("A tile of the state file does not have seven numbers.")
    faces = [(tuple(row[:5]), row[5], row[6]) for row in data["tiles"]]
    state = TilingState(faces, periods=data["periods"], index_offset=data["index_offset"],
                        present=data["present"], pinned=data["pinned"],
                        arrows=data["arrows"], vertex_order=data["vertex_order"],
                        metadata=data.get("metadata"))
    rule = data.get("rule") or {}
    if rule.get("name") == "index_range":
        need(rule, ("range",), "The rule of the state file")
        low, high = rule["range"]
        if (low, high) == (1, 4):
            state.four_level = True
        else:
            state.index_range = (int(low), int(high))
    elif rule.get("name") != "none":
        raise ValueError(f"The file names a rule this program does not know: {rule!r}.")
    state.flip_count = data.get("flip_count", 0)
    validate_import(state)
    if state.index_range is not None:
        low, high = state.index_range
        outside = sum(1 for v in state.slot_vert if not low <= state.index(v) <= high)
        if outside:
            raise ValueError(f"The file says that every index is {low} to {high}, but {outside} vertices "
                             "lie outside: the index offset or a tile is wrong.")
    if data.get("provenance") is not None:
        state.metadata = dict(state.metadata, provenance=data["provenance"])
    return state, data.get("rng_state")


def save_native(state, path, rng_state=None, include_metadata=True, provenance=None):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(to_native(state, rng_state, include_metadata, provenance), handle, separators=(",", ":"))


def load_native(path):
    with open(path, encoding="utf-8") as handle:
        return from_native(json.load(handle))
