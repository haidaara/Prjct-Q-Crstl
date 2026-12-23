#!/usr/bin/env python3
"""Validate the declared pore and pinned-tile layouts."""
import argparse
import json
import sys
from pathlib import Path


SAMPLES = Path(__file__).resolve().parents[2] / "data/sample_example/obstacles"


def check_layout(path: Path, kind: str) -> bool:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        metadata = data["obstacle_metadata"]
        tiles = data["tiles"]
        removed = sum(bool(tile.get("removed")) for tile in tiles)
        immobile = sum(bool(tile.get("immobile")) for tile in tiles)
        treated = [tile for tile in tiles if tile.get("obstacle_type") == (
            "pore" if kind == "pores" else "fixed_defect"
        )]
        if kind == "pores":
            semantic_ok = removed == len(treated) and all(tile.get("removed") for tile in treated)
        else:
            semantic_ok = removed == 0 and all(tile.get("immobile") and not tile.get("flippable", True)
                                                for tile in treated)
        if (not tiles or metadata["type"] != kind or not semantic_ok
                or metadata["removed_count"] != removed or metadata["immobile_count"] != immobile):
            print(f"FAIL {path}: layout type, tile flags, or metadata counts disagree.")
            return False
        print(f"PASS {path.name}: {len(treated)} treatment tiles, {removed} removed, {immobile} immobile.")
        return True
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"FAIL {path}: {error}")
        return False


def check_obstacles(pores=SAMPLES / "pores_density_0.1.json",
                    pins=SAMPLES / "fixed_defects_density_0.1.json") -> bool:
    return all([check_layout(Path(pores),"pores"),check_layout(Path(pins),"fixed_defects")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pores", type=Path, default=SAMPLES / "pores_density_0.1.json")
    parser.add_argument("--pins", type=Path, default=SAMPLES / "fixed_defects_density_0.1.json")
    args = parser.parse_args()
    sys.exit(0 if check_obstacles(args.pores,args.pins) else 1)
