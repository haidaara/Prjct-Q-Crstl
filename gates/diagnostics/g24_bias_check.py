"""Is the mean energy of the compiled sampler biased at beta 3? Many chains, energy only."""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
import sys
sys.path[:0] = [str(ROOT), str(ROOT / 'gates')]
OUT = ROOT / 'data' / 'gates' / 'g24_study'
OUT.mkdir(parents=True, exist_ok=True)
import sys, math, os
os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np, multiprocessing as mp
import stage3_chains as S, g24_error_coverage as C
def one(job):
    fixture, beta, k, samples, discard, tag = job
    ser = S.chain(fixture, beta, f"{tag}/{fixture}/{beta}/{k}", samples, 1, discard, "fast", energy_only=True)
    e = ser["energy"]
    return e.mean(), e.var(), (e[:len(e)//2]).mean(), (e[len(e)//2:]).mean()
if __name__ == "__main__":
    fixture, beta, R, tag = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    x, samples, discard = C.settings(fixture, beta, "fast", 4000)
    S.start(fixture)
    with mp.get_context("fork").Pool(4) as pool:
        out = np.array(pool.map(one, [(fixture, beta, k, samples, discard, tag) for k in range(R)], chunksize=10))
    m = out[:, 0] / x["tiles"]; truth = x["energy"]
    z = (m.mean() - truth) / (m.std(ddof=1) / math.sqrt(R))
    h1, h2 = out[:, 2] / x["tiles"], out[:, 3] / x["tiles"]
    print(f"{fixture} beta {beta} {R} chains of {samples} (discard {discard}), seeds {tag}: mean {m.mean():.7f} exact {truth:.7f} z {z:+.2f}; "
          f"first half z {(h1.mean()-truth)/(h1.std(ddof=1)/math.sqrt(R)):+.2f}, second half z {(h2.mean()-truth)/(h2.std(ddof=1)/math.sqrt(R)):+.2f}; relative bias {(m.mean()-truth)/(truth-2/x['tiles']) if truth>2/x['tiles'] else float('nan'):+.4f} of the excess over E0")
