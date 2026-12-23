"""Diagnostic of the gates thread for the revision of the error tool (22 December 2026);
see gates/protocols/error-tool-revision.md. Not a gate."""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
import sys
sys.path[:0] = [str(ROOT), str(ROOT / 'gates')]
OUT = ROOT / 'data' / 'gates' / 'g24_study'
OUT.mkdir(parents=True, exist_ok=True)
import sys, math
import numpy as np
from scipy.signal import lfilter
from src.sampler import errors
rng = np.random.default_rng(7)
def ar(tau, n):
    a = math.exp(-1 / tau); z = rng.standard_normal(n) * math.sqrt(1 - a * a); z[0] = rng.standard_normal()
    return lfilter([1.0], [1.0, -a], z)
for tau, mult in ((3, 2000),):      # longer decay times take hours with list input; not run
    n = tau * mult; t = np.arange(1, n)
    true = math.sqrt((1 + 2 * ((1 - t / n) * np.exp(-t / tau)).sum()) / n)
    rows = []
    for _ in range(300):
        x = ar(tau, n); xl = list(x)
        a, b = errors.tau_int(xl, tail=True), errors.tau_int(xl, tail=False)
        rows.append((x.mean(), a["error"], b["error"], a["tail_time"] is not None, a["window"], b["window"]))
    r = np.array(rows, float)
    print(f"tau {tau} n {n}: tail step moved the window in {r[:,3].mean():.2f} of series; rms error/true with tail {math.sqrt((r[:,1]**2).mean())/true:.3f} without {math.sqrt((r[:,2]**2).mean())/true:.3f}; "
          f"pull width with {math.sqrt(((r[:,0]/r[:,1])**2).mean()):.3f} without {math.sqrt(((r[:,0]/r[:,2])**2).mean()):.3f}; median window {np.median(r[:,4]):.0f} vs {np.median(r[:,5]):.0f}")
