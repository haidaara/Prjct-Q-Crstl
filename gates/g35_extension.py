"""G35x, a direct test of the plain kernel's correlation time (gates/protocols/stage4.md, last section; fixed by the
gates thread on 23 December 2026 after G35 had passed and before this run)

In G35 the compiled plain sampler had a slightly shorter energy correlation time than the three other compiled ones on 521
tiles, at beta 2 (z 2.0 against them pooled) and beta 3 (z 2.1). No line failed and six cells together are p 0.13. Here
the plain sampler against the general one: 521 tiles, beta 2 and 3, 64 chains each, new seed names, the reading interval,
the number of readings, the starts and the sweeps to drop of G35. tau_E as in G35; Student's law with Welch's degrees of
freedom, p > 0.001 each. Prediction: equal. A record beside it: the mean energies.

  python gates/g35_extension.py        after gates/g35_seven_samplers.py
"""
import json
from multiprocessing import Pool

from stage4_tools import RECORDS, Sum, mean_of, readings, run_jobs, verdict

import g35_seven_samplers as g
from common import Gate

TILES, BETAS, CHAINS, KINDS = 521, (2.0, 3.0), 64, ("plain", "general")

if __name__ == "__main__":
    gate = Gate("G35x", "Extension of G35: energy correlation time of the plain and the general kernel on 521 tiles")
    jobs = [dict(kind=k, tiles=TILES, beta=b, seed=s, samples=readings(TILES, b), part="x/") for b in BETAS for k in KINDS for s in range(CHAINS)]
    with Pool(4) as pool:
        got = run_jobs(pool, "g35x", g.chain, jobs)
    rows = {}
    for b in BETAS:
        runs = {k: [r for j, r in zip(jobs, got) if (j["beta"], j["kind"]) == (b, k)] for k in KINDS}
        count, every = len(runs["plain"][0]["x"]), int(runs["plain"][0]["every"])
        tau = {k: g.tau_of(r, count, f"G35x {k}, beta {b}") for k, r in runs.items()}
        energy = {k: mean_of([x["x"][:, 0] for x in r], f"G35x {k}, beta {b}: energy").times(1 / TILES) for k, r in runs.items()}
        d, e = (Sum([(1, m["general"]), (-1, m["plain"])]) for m in (tau, energy))
        verdict(gate, f"{TILES} tiles, beta {b}: energy correlation time, general against plain", d.p,
                f"tau_E {tau['general'].value:.3f} +- {tau['general'].error:.3f} against {tau['plain'].value:.3f} +- {tau['plain'].error:.3f} sweeps, {d}; "
                f"{count} readings every {every} sweeps", d.why)
        print(f"  record: energy per tile {energy['general'].value:.6f}({energy['general'].error:.6f}) against "
              f"{energy['plain'].value:.6f}({energy['plain'].error:.6f}), {e}", flush=True)
        rows[str(b)] = {k: {"tau_E": tau[k][:2], "energy": energy[k][:2]} for k in KINDS} | {"z": d.z, "p": d.p, "dof": d.dof, "z_energy": e.z}
    gate.close()
    own, path = RECORDS / "G35x.json", RECORDS / "G35.json"
    path.write_text(json.dumps(json.loads(path.read_text()) | {"extension": json.loads(own.read_text()) | {"rows": rows}}, indent=1, default=float))
    own.unlink()
