"""Own diagnostic runs for the revision of the error tool: per chain, everything a rule could use."""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
import sys
sys.path[:0] = [str(ROOT), str(ROOT / 'gates')]
OUT = ROOT / 'data' / 'gates' / 'g24_study'
OUT.mkdir(parents=True, exist_ok=True)
import sys, math, pickle, os
os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
import multiprocessing as mp
import stage3_chains as S, g24_error_coverage as C
from src.sampler import errors

def block_means(x, g):
    size = len(x) // g
    return x[:size * g].reshape(g, size).mean(axis=1)

def skew(b):
    d = b - b.mean(); s2 = (d ** 2).mean()
    return 0.0 if s2 <= 0 else float((d ** 3).mean() / s2 ** 1.5)

def one(job):
    fixture, beta, times, k, mult = job
    x, samples, discard = C.settings(fixture, beta, "fast", times)
    samples *= mult
    ser = S.chain(fixture, beta, f"study/{fixture}/{beta}/{times}/{mult}/{k}", samples, 1, discard, "fast")
    out = {}
    for name in ("energy", "flippable"):
        d = ser[name] / x["tiles"] if name == "energy" else ser[name]
        r = errors.mean_with_error(list(d))
        out[name] = dict(mean=r["mean"], error=r["error"], eb=r["error_blocking"], ew=r["error_window"], trusted=bool(r["trusted"]),
                         plateau=bool(r["plateau"]), ok=bool(r["window_found"]), tau=r["tau_int"], n=len(d),
                         sk32=skew(block_means(d, 32)), sk64=skew(block_means(d, 64)), sd=float(d.std()),
                         b32=float(block_means(d, 32).std(ddof=1) / math.sqrt(32)), b64=float(block_means(d, 64).std(ddof=1) / 8))
    e = ser["energy"]
    cs = {}
    for g in (32, 64):
        cs[g] = errors.specific_heat(list(e), beta, x["tiles"], n_blocks=g)
    y = (e - e.mean()) ** 2
    ty = errors.tau_int(list(y))
    out["c"] = dict(c32=cs[32], c64=cs[64], tau_y=ty["tau_int"], sk32=skew(block_means(y, 32)), n=len(e))
    return out

if __name__ == "__main__":
    fixture, beta, times, R = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    mult = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    x, samples, discard = C.settings(fixture, beta, "fast", times)
    S.start(fixture)
    with mp.get_context("fork").Pool(4) as pool:
        rows = pool.map(one, [(fixture, beta, times, k, mult) for k in range(R)], chunksize=5)
    pickle.dump({"x": x, "rows": rows, "samples": samples * mult}, open(f"{OUT}/study_{fixture}_{beta}_{times}_{mult}.pkl", "wb"))
    print("done", fixture, beta, times, mult, samples * mult)
