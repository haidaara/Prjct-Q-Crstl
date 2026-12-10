#!/usr/bin/env python3
"""M0 baseline: fresh reference energy of the stored tiling, with stored energy fields cleared first.

Run from the repository root:  python -B baseline/m0/reference_energy.py
Writes nothing. Exit code 0 only if (a) the input's SHA-256, with line endings normalised to LF, equals the
expected hash and (b) the fresh energy is within 1e-8 of the M0 reference value.
For another input given with --tiling, --expected-sha256 is required.
Uses only existing project functions; changes no project code.
"""
import argparse, hashlib, json, sys
from collections import Counter
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.utils.script_utils import load_tiling, setup_simulation_components  # noqa: E402
from src.utils.energy_utils import wipe_all_energy_fields, compute_total_energy_fresh  # noqa: E402

REFERENCE = 705.187278569786
TOL = 1e-8
DEFAULT = ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json"
DEFAULT_SHA256_LF = "149327ef97f5cb1d05114293869c34a7adda325073fe0ac2012893737e460256"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tiling", type=Path, default=DEFAULT)
    p.add_argument("--expected-sha256", default=None,
                   help="SHA-256 of the input with LF line endings (required when --tiling is not the default)")
    a = p.parse_args()
    if a.expected_sha256 is None:
        if a.tiling.resolve() != DEFAULT.resolve():
            p.error("--expected-sha256 is required for a non-default --tiling")
        a.expected_sha256 = DEFAULT_SHA256_LF
    raw = a.tiling.read_bytes()
    print("input:", a.tiling.relative_to(ROOT) if a.tiling.is_relative_to(ROOT) else a.tiling)
    print("input sha256 (bytes as checked out):", hashlib.sha256(raw).hexdigest())
    lf_hash = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    print("input sha256 (LF line endings):     ", lf_hash)
    if lf_hash != a.expected_sha256.lower():
        print(f"FAIL: input hash differs from the expected {a.expected_sha256.lower()}")
        return 2
    data = load_tiling(str(a.tiling))
    tiles = data["tiles"]
    print("tiles:", len(tiles), dict(Counter(t["type"] for t in tiles)))
    stored = sum(t.get("local_energy", 0.0) for t in tiles if not t.get("removed"))
    print(f"sum of stored local_energy: {stored!r}")

    work = deepcopy(data)
    wipe_all_energy_fields(work)
    left = sorted({k for t in work["tiles"] for k in ("local_energy", "surface_energy", "phason_energy") if k in t})
    assert not left, f"stored energy fields survived the wipe: {left}"
    _, model, _ = setup_simulation_components()
    fresh = compute_total_energy_fresh(model, work)
    print(f"fresh total energy:         {fresh!r}")
    print(f"fresh - stored:             {fresh - stored:.3e}")

    s = Counter()
    for t in work["tiles"]:
        if t.get("removed"):
            continue
        s["class penalty"] += model.energy_map[t["vertex_class"]]
        s["surface"] += t.get("surface_contribution", 0.0)
        s["phason (weighted)"] += model.params.phason_weight * t.get("phason_energy", 0.0)
        s["total"] += t["local_energy"]
    s["neighbour and angle (weighted)"] = s["total"] - s["class penalty"] - s["surface"] - s["phason (weighted)"]
    for k in ("surface", "class penalty", "phason (weighted)", "neighbour and angle (weighted)", "total"):
        print(f"  {k:32s} {s[k]:.6f}")

    print("input hash check: PASS")
    ok = abs(fresh - REFERENCE) <= TOL
    print(f"|fresh - {REFERENCE}| = {abs(fresh - REFERENCE):.3e}  ->", "PASS" if ok else "FAIL", f"(tol {TOL})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
