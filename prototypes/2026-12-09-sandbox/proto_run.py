import sys, time, random, math, json
sys.path.insert(0, "/tmp/qc/scratch")
from proto import Model
from collections import Counter
m = Model("/tmp/qc/desktop/data/sample_example/processed/penrose_tiling_energy_initialized.json")
# Variant B check: decoration re-derived from the current true index after one flip
base = min(sum(l) for l in m.lo)
def E_derived():
    saved = list(m.K0)
    bad = 0
    for i in range(m.N):
        k = sum(m.lo[i]) - base + 1
        if k not in (1, 2): bad += 1; k = 1 if k < 1 else 2
        m.K0[i] = k
    e = sum(m._mis(ed) for ed in m.edge)
    m.K0[:] = saved
    return e, bad
print("variant B on reference:", E_derived())
dB = Counter()
fl = [v for v in list(m.verts) if m.hexagon(v)]
rng = random.Random(1)
for v in rng.sample(fl, 300):
    v2, dE = m.flip(v); dB[E_derived()] += 1; m.flip(v2)
print("variant B (index-derived arrows) mismatches after one flip:", dict(dB))
# ---- annealing feasibility, variant A
rng = random.Random(int(sys.argv[1]))
hot = int(sys.argv[2]); per = int(sys.argv[3])
t0 = time.time()
for s in range(hot): m.sweep(float("inf"), rng)
pv, idx = m.perp_var()
print(f"after {hot} sweeps at T=inf: E={m.E} missing={m.missing()} perp_var={pv:.3f} index_range={min(idx)}..{max(idx)} ({(time.time()-t0)/hot:.2f}s/sweep)", flush=True)
Ts = [4.0, 3.0, 2.5, 2.0, 1.7, 1.5, 1.3, 1.15, 1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1]
for T in Ts:
    acc = 0
    for s in range(per): acc += m.sweep(T, rng)
    pv, idx = m.perp_var()
    print(f"T={T:<5} sweeps={per} acc_rate={acc/(per*len(m.verts)):.4f} E={m.E:5d} missing={m.missing():5d} perp_var={pv:.3f} idx={min(idx)}..{max(idx)} t={time.time()-t0:.0f}s", flush=True)
print("FINAL E", m.E, "missing", m.missing())
