"""G38 follow-up: the three M4 big runs again, with src/sampler/errors.py as it stood at the M4 head (71d9a5f)
loaded over the current one, to test whether the differences come from the M5 change of the error tool."""
import json, sys
sys.argv=[sys.argv[0]]
import common as G
mine = sys.modules.pop("common")
import scripts.m4.exit_test as X
sys.modules["common"] = mine
import src.sampler.errors as E
exec(compile(open('/tmp/errors_m4.py').read(), 'errors_m4', 'exec'), E.__dict__)
log = json.loads((G.ROOT / "docs/m4/logs/exit_test.json").read_text())
big = {r["seed"]: r for r in log["big"]}
jobs = []
for system in ((3, 2), (5, 3)):
    for kind in ("metropolis", "rejection_free"):
        for k in range(8):
            jobs.append((kind, system, 1.0, 6000 + len(jobs), 2000, 16384))
for kind in ("metropolis", "rejection_free"):
    for k in range(4):
        jobs.append((kind, (5, 3), 3.0, 6000 + len(jobs), 2000, 16384))
for kind in ("metropolis", "rejection_free"):
    for k in range(4):
        jobs.append((kind, "reference", 1.0, 6000 + len(jobs), 300, 1200))
for seed in (6010, 6029, 6042):
    r = X.task_big(jobs[seed - 6000])
    old = big[seed]
    diff = [(k, r[k], old[k]) for k in old if k in r and r[k] != old[k]]
    print(seed, "differ with M4's errors.py:", diff, flush=True)
