"""Helpers shared by the M4 tests and the M4 exit test: the small systems used as fixtures."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.m3.common import load_reference  # noqa: E402
from src.lattice.state import TilingState, project  # noqa: E402

_REFERENCE = None


def reference():
    global _REFERENCE
    if _REFERENCE is None:
        _REFERENCE = load_reference()
    return _REFERENCE


def reference_centre():
    points = [project(v) for v in reference().slot_vert]
    return (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))


def tile_centre(state, serial):
    polygon = state.tile_polygon(serial)
    return (sum(p[0] for p in polygon) / 4, sum(p[1] for p in polygon) / 4)


def reference_patch(radius, shift=(0.0, 0.0)):
    """A patch with a fixed outline: the tiles of the 4,406-tile reference tiling whose centre
    lies within ``radius`` of the middle of the tiling moved by ``shift``. Energy 0, four index
    levels, no pins. radius 2.2: 19 tiles; 2.6: 27; 3.0: 36 (the fixture "patch36")."""
    ref = reference()
    cx, cy = reference_centre()
    cx, cy = cx + shift[0], cy + shift[1]
    faces = []
    for serial in range(len(ref.tile_base)):
        x, y = tile_centre(ref, serial)
        if (x - cx) ** 2 + (y - cy) ** 2 < radius * radius:
            faces.append(ref.face(serial))
    return TilingState(faces, index_offset=ref.index_offset, four_level=True,
                       metadata={"source": "reference tiling", "radius": radius, "shift": list(shift)})


def with_pore(state, radius, shift=(0.0, 0.0)):
    """Remove the tiles whose centre lies within ``radius`` of the middle of the patch."""
    cx, cy = reference_centre()
    removed = []
    for serial in range(len(state.tile_base)):
        x, y = tile_centre(state, serial)
        if (x - cx - shift[0]) ** 2 + (y - cy - shift[1]) ** 2 < radius * radius:
            state.remove_tile(serial)
            removed.append(serial)
    return removed


def with_pins(state, radius, shift=(0.0, 0.0)):
    """Pin the tiles whose centre lies within ``radius`` of the middle of the patch."""
    cx, cy = reference_centre()
    pinned = []
    for serial in range(len(state.tile_base)):
        x, y = tile_centre(state, serial)
        if (x - cx - shift[0]) ** 2 + (y - cy - shift[1]) ** 2 < radius * radius:
            state.pin(serial)
            pinned.append(serial)
    return pinned
