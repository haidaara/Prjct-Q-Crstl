import sys, time, random
sys.path.insert(0, "/tmp/qc/scratch")
from proto import Model
for T in (1.0, 1.3, 1.5, 1.7, 2.0, 2.5):
    m = Model("/tmp/qc/desktop/data/sample_example/processed/penrose_tiling_energy_initialized.json")
    rng = random.Random(5)
    out = []
    for block in range(4):
        for s in range(25): m.sweep(T, rng)
        out.append((m.E, m.missing()))
    pv, idx = m.perp_var()
    print(f"heating from perfect at T={T}: (E, missing) after 25/50/75/100 sweeps: {out} perp_var={pv:.3f}", flush=True)
