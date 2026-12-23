"""Short beta = 1 replay on 76 and 199 tiles, compared sweep by sweep with the stored production series.

Run: python scripts/model_choice/recheck.py
"""
import sys, json; sys.path.insert(0,'.')
import numpy as np
from multiprocessing import Pool
from scripts.model_choice.pilot import *
from src.lattice.approximant import make_approximant
d=np.load('docs/model-choice/logs/pilot_cells_series.npz')
def job(a):
    name,pq,seed=a
    st=make_approximant(*pq); n=st.n_tiles
    s=FourLevelSampler(st,1.0,seed); s.run(2000); ser=s.run(8192)
    same = ser==list(d[f'{name}_seed{seed}'][:8192]) if seed<=4 else None
    m,e,pl,_=blocking([x/n for x in ser])
    return dict(cell=name,seed=seed,sweeps=8192,e=round(m,5),error=round(e,5),plateau=pl,identical_to_stored_series=same,energy_equals_recount=s.energy==total_energy(st))
if __name__=="__main__":
    jobs=[('cell_76',(3,2),1),('cell_76',(3,2),2),('cell_199',(5,3),1),('cell_199',(5,3),2)]
    with Pool(4) as p: out=p.map(job,jobs)
    json.dump(out,open('docs/model-choice/logs/recheck_final_m1.json','w'),indent=1)
    for o in out: print(o)
