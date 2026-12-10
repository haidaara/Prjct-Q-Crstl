import sys, time, json, random, math
from copy import deepcopy
from collections import Counter
sys.path.insert(0, "/tmp/qc/desktop")
import numpy as np
from src.utils.script_utils import load_tiling, setup_simulation_components
from src.utils.energy_utils import compute_total_energy_fresh
from src.simulation.mc_engine import MonteCarloEngine
T=float(sys.argv[1]); N=int(sys.argv[2]); every=int(sys.argv[3])
ref = load_tiling("data/sample_example/processed/penrose_tiling_energy_initialized.json")
_, energy, flips = setup_simulation_components()
data = deepcopy(ref)
eng = MonteCarloEngine(T, energy, flips, {"verify_energy": False, "verbosity": 1}, rng=random.Random(2026))
eng.initialize_energy(data)
E0 = eng.current_energy
ref_faces = set()
def face(t): return tuple(sorted((round(v[0],4), round(v[1],4)) for v in t["vertices"]))
ref_faces = {face(t) for t in ref["tiles"]}
calc = energy.phason_calculator
t0=time.time(); acc=0
print("T", T, "E0", E0, flush=True)
for s in range(1, N+1):
    a, dE = eng.run_step(data)
    acc += a
    if s % every == 0:
        missing = len(ref_faces - {face(t) for t in data["tiles"]})
        bad=0; sums=Counter()
        for i,t in enumerate(data["tiles"]):
            lc = t.get("lattice_coords")
            sums[sum(lc)] += 1
            if face(t) not in ref_faces:
                d = calc.diagnostics_for_tile(i, data)
                if list(d["indices"]) != list(lc): bad += 1
        cls = Counter(t["vertex_class"] for t in data["tiles"] if len(t["neighbors"])==4)
        print(f"step {s} acc {acc} E {eng.current_energy:.4f} dE_tot {eng.current_energy-E0:+.4f} missing_faces {missing} scorer_lift_mismatch {bad} sums {dict(sums)} interior_classes {dict(cls)} t/step {(time.time()-t0)/s:.2f}s", flush=True)
json.dump(data, open(f"/tmp/qc/scratch/state_T{T}_N{N}.json","w"))
