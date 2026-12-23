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

Amendment 2 (22 December 2026, gates/protocols/stage3.md):
D. Four workers forked from one parent (multiprocessing, start method fork) build the kernel
   into an empty build folder, 20 rounds, for both kernels. Pass line: every worker returns a
   library that loads, and nothing but the library is left. Expected to fail before door fix 8
   (temporary name from id(code), equal in every fork) and to pass after it.
   Run alone with: python gates/g10_kill_resume.py D (merges the line into G10.json).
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


def _forked_build(module):
    import importlib
    m = importlib.import_module(module)
    m._LIB = None
    try:
        m.library()
        return "ok"
    except Exception as error:
        return f"{type(error).__name__}: {str(error)[:60]}"


def line_d(gate):
    import sys
    from collections import Counter
    from multiprocessing import get_context
    tree = Path(tempfile.mkdtemp(prefix="g10_fork_"))
    shutil.copytree(ROOT / "src", tree / "src", ignore=shutil.ignore_patterns("_build", "__pycache__"))
    sys.path.insert(0, str(tree))
    for name in [n for n in sys.modules if n == "src" or n.startswith("src.")]:
        del sys.modules[name]
    import src.sampler.fast
    assert Path(src.__path__[0]).resolve() == (tree / "src").resolve()
    build, detail, fine = tree / "src/sampler/fast/_build", [], True
    for module in ("src.sampler.fast", "src.sampler.fast.open"):
        results, bad_rounds, left = Counter(), 0, set()
        for _ in range(20):
            shutil.rmtree(build, ignore_errors=True)
            with get_context("fork").Pool(4) as pool:
                got = pool.map(_forked_build, [module] * 4, chunksize=1)
            results.update(g.split(":")[0] for g in got)
            extra = {f.suffix for f in build.iterdir() if f.suffix != ".so"}
            left |= extra
            bad_rounds += any(g != "ok" for g in got) or bool(extra)
        fine = fine and bad_rounds == 0
        detail.append(f"{module}: {bad_rounds} of 20 rounds bad, workers {dict(results)}, left over {sorted(left) or 'nothing'}")
    shutil.rmtree(tree, ignore_errors=True)
    gate.line("D. four forked workers build at once, 20 rounds, both kernels", fine, "; ".join(detail))
    if not fine:
        gate.finding("S3", "The kernel build is not safe in forked workers: the temporary file name uses id(code), "
                           "equal in every fork (door fix 8). The failure is loud. " + "; ".join(detail))


def merge_d():
    gate = Gate("G10", "")
    line_d(gate)
    path = ROOT / "gates" / "records" / "G10.json"
    kept = path.parent / "first-runs" / "G10-before-line-D.json"
    if not kept.exists():
        kept.write_text(path.read_text())
    rec = json.loads(path.read_text())
    rec["lines"] = [l for l in rec["lines"] if not l["name"].startswith("D.")] + gate.lines
    rec["findings"] = [f for f in rec["findings"] if "forked workers" not in f["text"]] + gate.findings
    rec["lines_passed"] = sum(l["passed"] for l in rec["lines"])
    rec["passed"] = all(l["passed"] for l in rec["lines"])
    path.write_text(json.dumps(rec, indent=1))


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["D"]:
        merge_d()
        sys.exit()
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
    line_d(gate)
    gate.close()
