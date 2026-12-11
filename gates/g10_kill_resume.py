"""G10. Kill and resume.

A. Eight processes build and load both C kernels at the same moment from an empty build
   folder, 20 rounds. Pass line: every process loads working kernels and prints the same
   energies as a reference; no process fails.
B. A small M6 condition (160 runs on 76 tiles, 4 workers) is run without interruption, and
   again while being killed (SIGKILL of the whole process group) at 50 random moments, then
   left to finish. Pass line: every seed is in the store once it finishes and each result
   equals the uninterrupted one (all fields but the run time).
C. Eight small M5 chains are written while being killed at 30 random moments. Pass line:
   every chain file in the store loads, and equals the uninterrupted chain.

Amendment 1 (11 Dec, after the first run, Opus gates thread): in the first run part C compared
0 chains and still failed only on the exit code: the child's seeds "G10/k" hold a slash, which
the M5 store puts into the file name, so np.savez raised FileNotFoundError and no chain was
stored (recorded as finding S3: the M5 chain store cannot take a seed with "/"; loud, not
silent; no M5 seed has one). Seeds are now "G10-k", and line C also requires all eight
reference chains to exist. Parts A and B are unchanged and run again with C.
"""
import json
import os
import random
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np

from common import ROOT, Gate

HERE = Path(__file__).resolve().parent
rng = random.Random("G10")
ENV = dict(os.environ, OMP_NUM_THREADS="1")


def child(mode, where, **kw):
    return subprocess.Popen(["python", str(HERE / "g10_child.py"), mode, str(where)], env=ENV,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                            start_new_session=True, **kw)


def killed_until_done(mode, where, kills, low, high):
    for _ in range(kills):
        p = child(mode, where)
        time.sleep(rng.uniform(low, high))
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGKILL)
        p.wait()
    p = child(mode, where)
    out, err = p.communicate()
    return p.returncode, out, err


def m6_results(folder):
    out, bad = {}, 0
    for line in (folder / "g10.jsonl").read_text().splitlines():
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            bad += 1
            continue
        r.pop("seconds", None)
        if r["seed"] in out and out[r["seed"]] != r:
            raise AssertionError(f"seed {r['seed']} stored twice with different results")
        out[r["seed"]] = r
    return out, bad


if __name__ == "__main__":
    gate = Gate("G10", "Kill and resume; concurrent kernel builds")

    # A
    failures, energies = [], set()
    for round_ in range(20):
        tree = Path(tempfile.mkdtemp(prefix="g10_build_"))
        shutil.copytree(ROOT / "src", tree / "src", ignore=shutil.ignore_patterns("_build", "__pycache__"))
        procs = [child("build", tree) for _ in range(8)]
        for p in procs:
            out, err = p.communicate()
            if p.returncode:
                failures.append(err.strip().splitlines()[-1][:120] if err.strip() else f"exit {p.returncode}")
            else:
                energies.add(out.strip())
        leftovers = [f.name for f in (tree / "src/sampler/fast/_build").iterdir() if f.suffix != ".so" or ".tmp" in f.name]
        if leftovers:
            failures.append(f"round {round_}: left in _build: {leftovers}")
        shutil.rmtree(tree, ignore_errors=True)
    gate.line("A. eight simultaneous builds, 20 rounds", not failures and len(energies) == 1,
              f"{160 - len([f for f in failures if not f.startswith('round')])} of 160 processes fine; energies seen {energies}; "
              f"problems {len(failures)}: {sorted(set(failures))[:3]}")
    if failures:
        gate.finding("S2", "Kernel build is not safe when several processes build at once (the temporary file name "
                           f"can be shared): {sorted(set(failures))[:2]}")

    # B
    ref_dir, test_dir = Path(tempfile.mkdtemp(prefix="g10_ref_")), Path(tempfile.mkdtemp(prefix="g10_kill_"))
    p = child("m6", ref_dir)
    out, err = p.communicate()
    if p.returncode:
        gate.line("B. M6 store: reference run", False, err[-300:])
    else:
        code, out, err = killed_until_done("m6", test_dir, 50, 0.5, 4.0)
        ref, _ = m6_results(ref_dir)
        try:
            got, broken = m6_results(test_dir)
            differing = [s for s in ref if s in got and got[s] != ref[s]]
            missing = [s for s in ref if s not in got]
            ok = code == 0 and not differing and not missing
            detail = f"{len(got)} of {len(ref)} seeds stored, {len(differing)} differ, {broken} broken lines kept in the file"
        except AssertionError as e:
            ok, detail = False, str(e)
        gate.line("B. M6 store killed 50 times, then finished", ok, detail)

    # C
    ref_dir, test_dir = Path(tempfile.mkdtemp(prefix="g10_m5ref_")), Path(tempfile.mkdtemp(prefix="g10_m5kill_"))
    p = child("m5", ref_dir)
    p.communicate()
    code, out, err = killed_until_done("m5", test_dir, 30, 0.3, 2.5)
    problems = []
    for f in sorted(ref_dir.glob("*.npz")):
        g = test_dir / f.name
        try:
            with np.load(f) as a, np.load(g) as b:
                for k in a.files:
                    if k != "seconds" and not np.array_equal(a[k], b[k]):
                        problems.append(f"{f.name}: {k} differs")
        except Exception as e:
            problems.append(f"{f.name}: {type(e).__name__}")
    left = [x.name for x in test_dir.iterdir() if ".tmp" in x.name]
    n_ref = len(list(ref_dir.glob("*.npz")))
    gate.line("C. M5 chain store killed 30 times, then finished", code == 0 and not problems and n_ref == 8,
              f"{len(list(ref_dir.glob('*.npz')))} chains compared, problems {problems[:3]}; temporary files left {left}")
    gate.finding("S3", "First run: the M5 chain store (scripts/m5/common.py run_chain) raises FileNotFoundError "
                       "for a seed holding '/', because the seed goes into the file name; no M5 seed has one.")
    if left:
        gate.finding("S3", f"A killed M5 chain write leaves a temporary file behind ({len(left)}); harmless, it is overwritten.")
    gate.close()
