"""Runs made on another machine (G56 tall, G51 finer staircase, G54 part D): two of each condition made again here and compared field by field, every row recounted
(gates/protocols/m8.md, 17:15 UTC, 25 December 2026). The program and the seeds are the runner's, committed before the runs.

Before a row is used: 1. the file has every seed of the condition once and no other, and its checksum stands in the sender's list; 2. two seeds per condition, drawn by the system's
random numbers after the file has arrived, are run here and must give every field but ``seconds``; a condition of which runs were already made here is compared in these
too; 3. every row is counted again as far as a row allows. States are not stored in a row, so the energy of the end state cannot be taken from the tiles again. Counted:
  G56   the hot energy against the energy of the hot start file, read here; the mismatches binned by y add up to the energy, at the end, held and settled, and none of them lies
        inside the strip (bins below its half width); energies even, not rising from held to settled; readings and sweeps the same in all rows; all seven checks of the run true (tiles,
        strip, recount and more; made on the other machine).
  G51   sweeps equal those of the runs made here with the same way of cooling; the mismatches behind the edge at no reading more than the energy of the hot start allows, at the last
        reading not more than the energy; energy even.
  G54   200 energies, all even; net^2 = (4/5) w^2 + cross + b^2 in the sum over every kind and distance; as many ribbon pieces in every chain of a cell as the sums say, whole
        numbers in the columns of the pieces and of net^2; the largest |b| not above the bound of the statement, 1.
One difference stops the gate: nothing is taken over and the runs have to be made here. Record: gates/records/logs/m8/runs_<name>.json.

Run:  python gates/m8_runs_compare.py g56|g51|g54 FOLDER [WORKERS]           FOLDER holds SHA256SUMS and, in it or below, the .jsonl files
"""
import hashlib
import json
import random
import re
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import g51_second_front as S
import g54_ribbon_pieces as P
import g56_geometry as G
import m8_hot_starts as H
import m8_tools as T

LOG = H.ROOT / "gates" / "records" / "logs" / "m8"


def conditions(name):
    """{file: (jobs, work)}."""
    if name == "g56":
        G.one.module = G.module("tall")
        G.one.module.cell("tall")
        return {f"tall_{kind}.jsonl": (G.jobs("tall", kind), G.one, G.OUT) for kind in G.KINDS}
    if name == "g54":
        jobs = [(t, b, k) for t in P.CELLS for b in (0.0, 1.0) for k in range(P.CHAINS)]
        return {"chains_by_kind.jsonl": ([{"seed": named({"job": j})["seed"], "job": j} for j in jobs], chain, P.STORE)}
    return {f"more_{how}_0.3.jsonl": ([{"seed": f"gates/m8/G51/{how}/0.3/{k}/{r}", "hot": k, "how": how, "v": 0.3} for r in range(1, 21) for k in range(T.RUNS)], S.one_a, S.OUT)
            for how in ("stair", "fine")}


def named(row):
    """The chains of G54 carry their job in place of a seed."""
    return row if "seed" in row else {"seed": "{}/{:g}/{}".format(*row["job"])} | row


def chain(job):
    return named(P.chain_by_kind(job["job"]))


def recount(name, rows):
    """Names of what is wrong in the rows, with their seeds."""
    if name == "g54":
        bad = []
        for r in rows:
            t = np.array(r["kinds"])
            wrong = {"energies": len(r["energy"]) != P.STATES or any(e % 2 for e in r["energy"]), "whole numbers": (t[..., :2] != np.rint(t[..., :2])).any(),
                     "net^2 is not the sum of its parts": np.abs(t[..., 1] - t[..., 2:5].sum(axis=-1)).max() > 1e-6 * t[..., 1].max(), "largest b": r["largest b"] > 1 + 1e-9}
            bad += [f"{r['seed']}: {k}" for k, x in wrong.items() if x]
        return bad
    bad, sweeps = [], {json.dumps(r["sweeps"]) for r in rows}
    if name == "g56":
        energies = {k: hot_energy(k) for k in range(T.RUNS)}
        for r in rows:
            wrong = {"hot energy": r["hot_energy"] != energies[r["hot"]], "checks": not all(r["checks"].values()) or len(r["checks"]) != 7,
                     "bins": any(sum(r[at]["by_y"]) != r[at]["E"] or r[at]["E"] % 2 for at in ("end", "held", "settled")),
                     "strip": any(sum(r[at]["by_y"][:4]) for at in ("end", "held", "settled")), "settling": r["settled"]["E"] > r["held"]["E"]}
            bad += [f"{r['seed']}: {k}" for k, x in wrong.items() if x]
        return bad + (["sweeps differ between the kinds"] if len(sweeps) != 1 else [])
    for r in rows:
        if r["energy"] % 2 or sum(r["behind"][-1]) > r["energy"]:
            bad.append(f"{r['seed']}: counts")
    own = {json.dumps(json.loads(x)["sweeps"]) for x in (S.OUT / "stair_0.3.jsonl").read_text().splitlines()}
    return bad + ([f"sweeps {sweeps}, here {own}"] if sweeps != own else [])


def hot_energy(k):
    from src.lattice.long_cells import long_cell
    from src.sampler.fast.front import FrontSampler
    f = FrontSampler(hot_energy.state, 0.0, seed="read", seed_strip=4.0) if hasattr(hot_energy, "state") else None
    if f is None:
        hot_energy.state = long_cell(*H.TALL)
        return hot_energy(k)
    with np.load(H.path("tall", k)) as z:
        f.nb[:], f.idx[:], f.coord[:] = z["nb"], z["idx"], z["coord"]
    return int(f._lib.qc_total_energy(f.n, f.nb, f.idx))


def same(a, b):
    return [k for k in sorted(set(a) | set(b)) if k != "seconds" and a.get(k) != b.get(k)]


if __name__ == "__main__":
    name, folder, workers = sys.argv[1], Path(sys.argv[2] + "/"), int(sys.argv[3]) if len(sys.argv) > 3 else 2
    listed = re.findall(r"^([0-9a-f]{64}) ", (folder / "SHA256SUMS").read_text(), re.M)
    record, stop = {}, []
    for file, (jobs, work, out) in conditions(name).items():
        text = next(folder.rglob(file)).read_bytes()
        rows, seeds, digest = [named(json.loads(x)) for x in text.splitlines()], [j["seed"] for j in jobs], hashlib.sha256(text).hexdigest()
        theirs = {r["seed"]: r for r in rows}
        here = {named(r)["seed"]: named(r) for r in map(json.loads, (out / file).read_text().splitlines())} if (out / file).exists() else {}
        faults = [] if digest in listed else ["checksum not in the sender's list"]
        faults += [] if sorted(theirs) == sorted(seeds) and len(rows) == len(seeds) else [f"{len(rows)} rows, {len(theirs)} seeds, {len(seeds)} asked for"]
        chosen = random.SystemRandom().sample([j for j in jobs if j["seed"] not in here] or jobs, 2)
        print(f"{file}: {len(rows)} rows from the other machine, {len(here)} made here before; drawn now: {[j['seed'] for j in chosen]}", flush=True)
        with Pool(workers) as pool:
            again = {r["seed"]: json.loads(json.dumps(r)) for r in pool.imap_unordered(work, chosen, chunksize=1)}
        differ = {s: same(r, theirs.get(s, {})) for s, r in (here | again).items()}
        faults += [f"{s}: {d}" for s, d in differ.items() if d] + recount(name, rows)
        record[file] = {"rows": len(rows), "sha256": digest, "machine": "M8 thread's", "drawn after arrival": [j["seed"] for j in chosen], "made on both": sorted(differ),
                        "fields compared": len(next(iter(again.values()))) - 1, "faults": faults}
        stop += faults
        print(f"  {len(differ)} rows made on both machines, all fields but the seconds; rows counted again: {len(rows)}; faults: {faults[:5] or 'none'}", flush=True)
    LOG.mkdir(parents=True, exist_ok=True)
    (LOG / f"runs_{name}.json").write_text(json.dumps(record, indent=1))
    if stop:
        raise SystemExit("STOP: these runs are to be made here")
    for file, (_, _, out) in conditions(name).items():
        (out / file).write_bytes(next(folder.rglob(file)).read_bytes())
    print("in the store now")
