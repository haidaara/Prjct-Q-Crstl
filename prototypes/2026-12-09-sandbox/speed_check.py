import sys, time, random, math
sys.path.insert(0, "/tmp/qc/scratch")
from proto import Model
m = Model("/tmp/qc/desktop/data/sample_example/processed/penrose_tiling_energy_initialized.json")
def timed(T, sweeps, rng):
    n = len(m.verts); real = 0; acc = 0; t0 = time.time()
    for _ in range(sweeps * n):
        v = m.verts[rng.randrange(n)]
        h = m.hexagon(v)
        if h is None: continue
        real += 1
        v2, dE = m.flip(v, h)
        if dE > 0 and (rng.random() >= math.exp(-dE / T)): m.flip(v2)
        else: acc += 1
    dt = time.time() - t0
    return dt / sweeps, real / (sweeps * n), dt / real * 1e6, acc / real
rng = random.Random(5)
print("perfect, T=1.0 :  s/sweep %.3f  frac of picks that can flip %.3f  microsec per real proposal %.0f  acc per real %.4f" % timed(1.0, 6, rng))
print("perfect, T=1e9 :  s/sweep %.3f  frac %.3f  us/real %.0f  acc %.4f" % timed(1e9, 20, rng))
print("scrambled, T=1e9: s/sweep %.3f  frac %.3f  us/real %.0f  acc %.4f" % timed(1e9, 6, rng))
print("scrambled, T=2.0: s/sweep %.3f  frac %.3f  us/real %.0f  acc %.4f" % timed(2.0, 6, rng))
print("then T=1.0:       s/sweep %.3f  frac %.3f  us/real %.0f  acc %.4f" % timed(1.0, 6, rng))
