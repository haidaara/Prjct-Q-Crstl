"""Regenerate the browser snapshot from the parent project's archived clean JSON."""
import hashlib
import json
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
SOURCE = STUDIO.parent / "data/sample_example/processed/penrose_tiling_energy_initialized.json"


def main():
    raw = SOURCE.read_bytes()
    data = json.loads(raw)
    tiles = data["tiles"]
    ids = {tile["id"] for tile in tiles}
    if len(ids) != len(tiles) or any(len(t["vertices"]) != 4 or not set(t["neighbors"]) <= ids for t in tiles):
        raise ValueError("Invalid tile polygons, IDs or neighbor references")
    digest = hashlib.sha256(raw).hexdigest()
    data_dir = STUDIO / "data"
    data_dir.mkdir(exist_ok=True)
    footprints = {}
    for kind, filename in (("pore","pores_density_0.1.json"), ("pin","fixed_defects_density_0.1.json")):
        archive = (SOURCE.parents[1] / "obstacles" / filename).read_bytes()
        variant = json.loads(archive)["tiles"]
        if len(variant) != len(tiles) or any(a["id"] != b["id"] or a["vertices"] != b["vertices"]
                                             for a,b in zip(tiles,variant)):
            raise ValueError(f"{filename} does not match the clean reference geometry")
        selected = [t["id"] for t in variant if
                    (t.get("removed") if kind == "pore" else t.get("obstacle_type") == "fixed_defect")]
        footprints[kind] = {"file":filename, "sha256":hashlib.sha256(archive).hexdigest(), "ids":selected}
    (data_dir / "footprints.js").write_text(
        "const QC_FOOTPRINTS = "+json.dumps(footprints,separators=(",",":"))+";\n", encoding="utf-8")
    (data_dir / "reference.json").write_bytes(raw)
    js = "const QC_REFERENCE_HASH=" + json.dumps(digest) + ";\nconst QC_REFERENCE=" + json.dumps(data,separators=(",",":")) + ";\n"
    (data_dir / "reference.js").write_text(js, encoding="utf-8")


if __name__ == "__main__":
    main()

