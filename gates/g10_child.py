"""G10 (child). mode build <tree>: load both kernels from <tree> and print an energy.
mode m6 <runs dir>: run a small M6 condition into <runs dir>.
mode m5 <store dir>: run eight small M5 chains into <store dir>."""
import sys
from pathlib import Path

mode, where = sys.argv[1], Path(sys.argv[2])
if mode == "build":
    sys.path.insert(0, str(where))
    from src.lattice.approximant import make_approximant
    from src.sampler.fast import FastSampler
    from src.sampler.fast.open import OpenSampler
    a = FastSampler(make_approximant(3, 2), 1.0, seed="x")
    b = OpenSampler(make_approximant(3, 2), 1.0, seed="x")
    a.run(50)
    b.run_plain(50 * b.n)
    print(a.energy, b.energy)
else:
    ROOT = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(ROOT))
    if mode == "m6":
        import scripts.m6.common as c
        c.RUNS = where
        specs = [{"tiles": 76, "seed": f"G10/{k}", "start": "hot", "stages": [[2.5, 60, None], ["inf", 40, None]],
                  "final": ()} for k in range(160)]
        c.run_condition("g10", specs, workers=4)
    else:
        import scripts.m5.common as c
        c.STORE = where
        for k in range(8):
            c.run_chain(29, 1.0, f"G10/{k}", samples=400, every=2, discard=20)
    print("finished")
