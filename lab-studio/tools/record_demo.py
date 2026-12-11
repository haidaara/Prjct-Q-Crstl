"""Record the demonstration run that the lab preview replays (no Python needed to watch it).

Cell of 199 tiles in its lowest state (2 mismatches, every point inside its window, sharp
diffraction spots). Two moves by hand first:
1. a flip that costs +2 (two new mismatches appear),
2. a flip next to it that costs nothing (one mismatch moves on: the free walk of a defect,
   Janot pp. 312-313). This second flip is CHOSEN to be free: not every neighbouring flip is.
   On the reference tiling, of the long-short neighbours across a single-arrow edge, 1,172 keep
   the energy and 730 cost 2 more (counted on 9 Dec; References, brain map 15);
then Monte Carlo moves by the M4 sampler (stage L3), at both speeds: 300 attempts at T = 2.5
watched one by one in the microscope (the decision bar, the Boltzmann curve, the twelve edges),
a movie stretch of 12,000 attempts at T = 2.5 (the tiling disorders, points leave their windows,
the spots fade), 300 microscope attempts at T = 0.4 and a movie stretch of 12,000 attempts at
T = 0.4 (it partly heals). Every decision is the engine's (src/lab/session.py), and the L2
panels are recorded at 30 moments (src/lab/panels.py).

    python lab-studio/tools/record_demo.py [--out lab-studio/runs/demo-cell-199.json]
"""
import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
sys.path.insert(0, str(ROOT))

from src.lab.session import LabSession, open_source  # noqa: E402
from src.lattice.json_io import provenance  # noqa: E402
from src.lattice.state import FlipStatus  # noqa: E402


def cost_of(lab, v):
    """Energy change of a hand flip at v, found by trying it on a copy of the state."""
    trial = LabSession(lab.state.copy(), seed=0)
    return trial.click(v)["dE"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default=str(LAB / "runs" / "demo-cell-199.json"))
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--keyframes", type=int, default=30)
    args = parser.parse_args()
    lab = LabSession(open_source("cell-199", ROOT), name="cell-199", seed=args.seed, temperature=1.0)
    st = lab.state
    flippable = [v for v in st.slot_vert if st.flip_plan(v)[0] is FlipStatus.DONE]
    far = [v for v in flippable if cost_of(lab, v) == 2]
    # the first +2 flip (from the middle of the list) that has a free neighbour: a hexagon
    # sharing a tile edge with it whose flip then costs nothing
    for v in far[len(far) // 2:] + far[:len(far) // 2]:
        probe = LabSession(st.copy(), seed=0)
        first = probe.click(v)
        near = set(m[0] for m in first["moves"])
        for s in list(near):
            near.update(probe.state.neighbours(s))
        free = [w for w in probe.state.slot_vert
                if probe.state.flip_plan(w)[0] is FlipStatus.DONE and w != tuple(first["new_vertex"])
                and near & set(probe.state.vert_tiles[w]) and cost_of(probe, w) == 0]
        if free:
            lab.click(v)
            lab.click(free[0])
            break
    else:
        raise SystemExit("No +2 flip with a free neighbour found.")
    for T in (2.5, 0.4):
        lab.trials_batch(300, temperature=T)
        lab.movie(12000, temperature=T)
    run = lab.run_record(provenance(seeds=[args.seed], model="four-level, M4 Metropolis sampler (lab L3)",
                                    note="demonstration run for the lab preview (record_demo.py)"),
                         keyframes=args.keyframes)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(run, separators=(",", ":")), encoding="utf-8")
    print(f"{len(run['events'])} events, final energy {lab.energy}, tally {dict(lab.tally)}, "
          f"{len(run['panels'])} panel keyframes -> {args.out}")
    for p in run["panels"]:
        print(f"  move {p['n'] + 1:5d}: outside {p['perp']['outside']:3d}, W2 {p['perp']['W2']:.4f}, "
              f"peak 4 {p['diffraction']['tracked'][3]['height']:.4f}")


if __name__ == "__main__":
    main()
