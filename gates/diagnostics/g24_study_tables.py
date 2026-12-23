"""Diagnostic of the gates thread for the revision of the error tool (22 December 2026);
see gates/protocols/error-tool-revision.md. Not a gate."""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
import sys
sys.path[:0] = [str(ROOT), str(ROOT / 'gates')]
OUT = ROOT / 'data' / 'gates' / 'g24_study'
OUT.mkdir(parents=True, exist_ok=True)
import pickle, sys, math, glob
import numpy as np
from scipy.stats import t as tlaw
def rep(tag, v, e, truth, sel=None, dof=None):
    v, e = np.asarray(v), np.asarray(e)
    scatter = v.std(ddof=1); bias_all = (v.mean() - truth) / (scatter / math.sqrt(len(v)))
    if sel is None: sel = np.ones(len(v), bool)
    vs, es = v[sel], e[sel]; n = len(vs)
    if n < 30: print(f"  {tag}: kept {n} of {len(v)}"); return
    with np.errstate(divide="ignore"): pull = (vs - truth) / es
    fin = np.isfinite(pull)
    q1, q2 = (1.0, 2.0) if dof is None else (tlaw.ppf(0.5 + 0.6827/2, dof), tlaw.ppf(0.5 + 0.9545/2, dof))
    bias_sel = (vs.mean() - truth) / (vs.std(ddof=1) / math.sqrt(n))
    print(f"  {tag}: kept {n:4d} | bias of estimate z all {bias_all:+.1f} kept {bias_sel:+.1f} | mean pull {pull[fin].mean():+.3f} width {math.sqrt((pull[fin]**2).mean()):.3f} inf {(~fin).sum()} "
          f"in1 {(abs(pull)<q1).mean():.3f} in2 {(abs(pull)<q2).mean():.3f} | rms e/s {math.sqrt((es**2).mean())/scatter:.3f} med {np.median(es)/scatter:.3f}")
for path in sorted(glob.glob(str(OUT / "study_*.pkl"))):
    d = pickle.load(open(path, "rb")); x, rows = d["x"], d["rows"]
    print(path.split("study_")[1][:-4], "readings", d["samples"], "tauE %.2f slow %.1f" % (x["tau"]["energy"], x["tau_slow"]))
    for name in ("energy", "flippable"):
        r = rows; g = lambda k: np.array([q[name][k] for q in r])
        v, e, tr = g("mean"), g("error"), g("trusted")
        rep(f"{name} tool, trusted", v, e, x[name], tr)
        rep(f"{name} tool, all    ", v, e, x[name])
        rep(f"{name} 32 blocks t31 ", v, g("b32"), x[name], None, 31)
        rep(f"{name} 64 blocks t63 ", v, g("b64"), x[name], None, 63)
        skm = g("sk64") / 8
        for thr in (0.1, 0.2):
            rep(f"{name} trusted & |skew of mean|<{thr}", v, e, x[name], tr & (abs(skm) < thr))
        print(f"     median tau_int est {np.median(g('tau')):.2f}, n/tau {d['samples']/np.median(g('tau')):.0f}, median |skew of mean| {np.median(abs(skm)):.3f}, plateau {g('plateau').mean():.2f} window {g('ok').mean():.2f}")
    c32 = np.array([q["c"]["c32"] for q in rows]); c64 = np.array([q["c"]["c64"] for q in rows])
    rep("c 32 blocks, normal", c32[:,0], c32[:,1], x["c"]); rep("c 32 blocks, t31   ", c32[:,0], c32[:,1], x["c"], None, 31)
    rep("c 64 blocks, t63   ", c64[:,0], c64[:,1], x["c"], None, 63)
    ty = np.array([q["c"]["tau_y"] for q in rows]); sk = np.array([q["c"]["sk32"] for q in rows]) / math.sqrt(32)
    print(f"     tau of (E-m)^2 median {np.median(ty):.2f}; block length / tau_y (32 blocks) {d['samples']/32/np.median(ty):.0f}; median skew of mean {np.median(sk):.3f}")
    for thr in (0.15, 0.25):
        rep(f"c 32 t31 & skew of mean<{thr}", c32[:,0], c32[:,1], x["c"], abs(sk) < thr, 31)
