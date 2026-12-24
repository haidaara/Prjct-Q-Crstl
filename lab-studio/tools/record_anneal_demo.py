"""Record the two demo runs of the annealing console (stage L4) for the one-file preview.

A: 199-tile cell from a hot start, beta rising linearly from 0 to 4 over 1,600 sweeps, then a disc
of 30 % of the vertices heated to infinite temperature for 20 sweeps, then healing at beta 4 and a
quench. B: the same start and seed, quenched after the hot stage, then the same damage and
healing. Both are made by the console (src/lab/console.py), i.e. by M6's runner.

    python lab-studio/tools/record_anneal_demo.py OUT_DIR
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.lab.console import AnnealRun, preset, replay  # noqa: E402
from src.lab.session import dumps  # noqa: E402
from src.lattice.json_io import provenance  # noqa: E402


def make(label, plan):
    run = AnnealRun(cell=199, seed=21, start="hot", hot_sweeps=20, read_every=2, stages=plan, label=label)
    run.advance(sum(s["sweeps"] for s in plan))
    run.set_plan([{"beta": 4.0, "sweeps": 400}, {"beta": "inf", "sweeps": 100}])
    run.brush({"mode": "disc", "x": 6.0, "y": -6.0, "fraction": 0.3}, hot_beta=0.0, sweeps=20)
    run.advance(10_000)
    rec = run.record(provenance(seeds=[21], model="four-level, M6 runner on the compiled M5 sampler (lab L4)",
                                note="demo run of the annealing console"))
    rec = json.loads(dumps(rec))
    assert replay(rec)["ok"]
    return rec


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    slow = preset("linear_beta", beta_start=0, beta_end=4, steps=9, sweeps=1600)["stages"]
    fast = preset("quench", sweeps=300)["stages"]
    for label, plan in (("A", slow), ("B", fast)):
        rec = make(label, plan)
        path = out / f"anneal-demo-{label}.json"
        path.write_text(dumps(rec), encoding="utf-8")
        print(path, f"{path.stat().st_size / 1e3:.0f} KB", rec["passages"], rec["final"]["energy"])


if __name__ == "__main__":
    main()
