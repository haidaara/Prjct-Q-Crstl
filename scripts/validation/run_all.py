#!/usr/bin/env python3
"""Run the Desktop simulation checks against explicit clean, pore and pin inputs."""
import argparse
import subprocess
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAMPLES = ROOT / "data/sample_example"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tiling", type=Path, default=SAMPLES / "processed/penrose_tiling_energy_initialized.json")
    parser.add_argument("--pores", type=Path, default=SAMPLES / "obstacles/pores_density_0.1.json")
    parser.add_argument("--pins", type=Path, default=SAMPLES / "obstacles/fixed_defects_density_0.1.json")
    parser.add_argument("--steps", type=int, default=12, help="Steps in the fresh-energy comparison")
    parser.add_argument("--phason-samples", type=int, default=120)
    args = parser.parse_args()
    if args.steps < 1 or args.phason_samples < 1:
        parser.error("Step and sample counts must be positive.")
    inputs = {name: getattr(args,name).resolve() for name in ("tiling","pores","pins")}
    for name,path in inputs.items():
        if not path.is_file():
            parser.error(f"Required {name} input is missing: {path}")

    checks = [
        *((f"{name} topology","validate_tiling.py",["--tiling",str(path)]) for name,path in inputs.items()),
        ("Obstacles","validate_obstacles.py",["--pores",str(inputs["pores"]),"--pins",str(inputs["pins"])]),
        ("Clean phason calibration","validate_phason_strain.py",
         ["--tiling",str(inputs["tiling"]),"--samples",str(args.phason_samples),"--report",""]),
        ("Flip lattice coordinates","validate_flip_lattice.py",["--tiling",str(inputs["tiling"])]),
        ("Monte Carlo rollback and repeatability","validate_mc_transactions.py",
         ["--tiling",str(inputs["tiling"])]),
        ("Fresh energy and drift","validate_energy.py",
         ["--tiling",str(inputs["tiling"]),"--steps",str(args.steps)]),
    ]
    failures = []
    for title,script,flags in checks:
        print(f"\n=== {title} ===",flush=True)
        result = subprocess.run([sys.executable,"-B","-X","utf8",str(HERE / script),*flags],cwd=ROOT)
        if result.returncode:
            failures.append(title)
    if failures:
        print("Failed Desktop checks:",", ".join(failures))
        return 1
    print(f"\nPassed all {len(checks)} Desktop checks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
