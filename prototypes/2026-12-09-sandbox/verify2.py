import sys, time, json, random, math
from copy import deepcopy
from collections import Counter
sys.path.insert(0, "/tmp/qc/desktop")
import numpy as np
from src.utils.script_utils import load_tiling, setup_simulation_components
from src.utils.energy_utils import compute_total_energy_fresh

ref = load_tiling("data/sample_example/processed/penrose_tiling_energy_initialized.json")
_, energy, flips = setup_simulation_components()
base = deepcopy(ref)
E0 = compute_total_energy_fresh(energy, base)
def terms(d):
    s = Counter()
    for t in d["tiles"]:
        cls = {"LOW_ENERGY":0.0,"MEDIUM_ENERGY":1.0,"HIGH_ENERGY":2.0}.get(t["vertex_class"],0.0)
        s["class"] += cls; s["surface"] += t.get("surface_contribution",0.0)
        s["phason"] += 0.5*t.get("phason_energy",0.0); s["total"] += t["local_energy"]
    s["cont"] = s["total"]-s["class"]-s["surface"]-s["phason"]
    return s
T0 = terms(base)
cl = flips.find_flippable_hexagons(base)
rng = random.Random(7)
# only clusters fully interior (all tiles 4 neighbours and their neighbours too)
def interior(c):
    return all(len(base["tiles"][i]["neighbors"])==4 and all(len(base["tiles"][j]["neighbors"])==4 for j in base["tiles"][i]["neighbors"]) for i in c)
icl = [c for c in cl if interior(c)]
print("clusters", len(cl), "interior", len(icl))
sample = rng.sample(icl, int(sys.argv[1]))
rows=[]; t0=time.time(); typechg=0; liftbad=0; classchg=Counter()
calc = energy.phason_calculator
for c in sample:
    d = deepcopy(ref)
    before_types = [d["tiles"][i]["type"] for i in c]
    ok = flips.apply_flip(c, d)
    if not ok:
        rows.append(None); continue
    E1 = compute_total_energy_fresh(energy, d)
    T1 = terms(d)
    after_types = [d["tiles"][i]["type"] for i in c]
    if before_types != after_types: typechg += 1
    # scorer lift vs saved lift
    bad = 0
    for i in c:
        diag = calc.diagnostics_for_tile(i, d)
        if list(diag["indices"]) != list(d["tiles"][i]["lattice_coords"]): bad += 1
    liftbad += (bad>0)
    for t in d["tiles"]:
        if len(t["neighbors"])==4 and t["vertex_class"]!="LOW_ENERGY": classchg[t["vertex_class"]]+=1
    rows.append((E1-E0, T1["class"]-T0["class"], T1["surface"]-T0["surface"], T1["phason"]-T0["phason"], T1["cont"]-T0["cont"], sorted(before_types), bad, [sum(d["tiles"][i]["lattice_coords"]) for i in c]))
print("time per flip+rescore", (time.time()-t0)/len(sample))
good=[r for r in rows if r]
dE=np.array([r[0] for r in good])
print("n ok", len(good), "failed", len(rows)-len(good))
print("dE: min %.5f max %.5f mean %.5f ; negative: %d zero: %d positive: %d"%(dE.min(), dE.max(), dE.mean(), (dE<-1e-9).sum(), (abs(dE)<=1e-9).sum(), (dE>1e-9).sum()))
print("distinct dE values:", Counter(np.round(dE,5)).most_common(12))
for k,name in [(1,"class"),(2,"surface"),(3,"phason"),(4,"cont")]:
    a=np.array([r[k] for r in good]); print(name, "min %.5f max %.5f mean %.5f"%(a.min(),a.max(),a.mean()))
print("flips where an ID changed tile type:", typechg, "of", len(good))
print("flips where scorer lift != saved lift on a flipped tile:", liftbad)
print("interior tiles not LOW after one flip (summed over flips):", dict(classchg))
print("by hexagon composition:", Counter((tuple(r[5]), round(r[0],5), r[6]) for r in good).most_common(12))
print("saved lift sums after flip:", Counter(s for r in good for s in r[7]))
