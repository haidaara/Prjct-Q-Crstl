"""Record the two demo runs of the obstacle page (stage L5): two production runs of M7.

"pore": the 521-tile cell with a pore of radius 3.7, M7's fast cooling, M7's seed
"m7/p2/cool_fast_pore_521/0". "pin": the same disc pinned instead of cut out, seed
"m7/p2/cool_fast_pin_521/0". One reading and one picture at the end of every stage, so both are
the runs of M7's table, move by move (tests/lab/test_l5.py compares them with scripts/m7).

    python lab-studio/tools/record_obstacle_demo.py OUT_DIR
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.lab.obstacle_lab import ObstacleRun, m7_cooling, m7_layouts, replay  # noqa: E402
from src.lab.session import dumps  # noqa: E402
from src.lattice.json_io import provenance  # noqa: E402


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for kind in ("pore", "pin"):
        spec = next(l for l in m7_layouts() if l["name"] == f"{kind}_521")
        seed = f"m7/p2/cool_fast_{kind}_521/0"
        run = ObstacleRun(spec["base"], spec["obstacles"], seed, read_every=0, stages=m7_cooling(521, "fast"))
        run.advance(10_000)
        rec = run.record(provenance(seeds=[seed], model="four-level with a pore or a pinned region, M7 sampler (lab L5)",
                                    note="demo run of the obstacle page: a production run of M7"))
        rec = json.loads(dumps(rec))
        assert replay(rec)["ok"]
        path = out / f"obstacle-demo-{kind}.json"
        path.write_text(dumps(rec), encoding="utf-8")
        print(path, f"{path.stat().st_size / 1e3:.0f} KB, {len(rec['keyframes'])} pictures, final energy {rec['final']['energy']}")


if __name__ == "__main__":
    main()
