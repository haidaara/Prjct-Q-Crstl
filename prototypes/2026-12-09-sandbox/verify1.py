import sys, time, json, random, math
from copy import deepcopy
from collections import Counter
sys.path.insert(0, "/tmp/qc/desktop")
import numpy as np
from src.utils.script_utils import load_tiling, setup_simulation_components
from src.utils.energy_utils import compute_total_energy_fresh
from src.simulation.mc_engine import MonteCarloEngine

ref = load_tiling("data/sample_example/processed/penrose_tiling_energy_initialized.json")
_, energy, flips = setup_simulation_components()
print("params:", energy.params)
data = deepcopy(ref)
E0 = compute_total_energy_fresh(energy, data)
print("E0 =", E0, "tiles", len(data["tiles"]))
print("types", Counter(t["type"] for t in data["tiles"]))
print("vertex_class", Counter(t["vertex_class"] for t in data["tiles"]))
print("energy_class", Counter(t["energy_class"] for t in data["tiles"]))
print("n_neighbors", Counter(len(t["neighbors"]) for t in data["tiles"]))
# per-term sums
def terms(d):
    s = Counter()
    for t in d["tiles"]:
        if t.get("removed"): continue
        cls = {"LOW_ENERGY":0.0,"MEDIUM_ENERGY":1.0,"HIGH_ENERGY":2.0}.get(t["vertex_class"],0.0)
        s["class"] += cls
        s["surface"] += t.get("surface_contribution",0.0)
        s["phason_w"] += 0.5*t.get("phason_energy",0.0)
        s["total"] += t["local_energy"]
    s["continuous_w"] = s["total"]-s["class"]-s["surface"]-s["phason_w"]
    return dict(s)
print("terms ref:", terms(data))
inter = [t for t in data["tiles"] if len(t["neighbors"])==4]
pe = np.array([t["phason_energy"] for t in inter])
print("interior phason_energy min/mean/max", pe.min(), pe.mean(), pe.max())
cl = flips.find_flippable_hexagons(data)
print("flippable clusters on ref:", len(cl))
