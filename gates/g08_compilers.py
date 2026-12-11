"""G08. Two compilers at three optimisation levels.

Pass line (fixed before the run): for the plain kernels (periodic plain, general with zones
and heat bath, open plain) the state, the generator words and the counters after the work of
g08_child.py are the same bit for bit in all six builds. For the rejection-free kernel (it
uses log and log1p of the C library and floating-point sums) the same is asked; a difference
there fails the line unless it is traced to a named floating-point cause, which is then
recorded as S3.
"""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from common import ROOT, Gate

BUILDS = [(c, o) for c in ("gcc", "clang") for o in ("-O0", "-O2", "-O3")]


def run(build):
    compiler, level = build
    work = Path(tempfile.mkdtemp(prefix=f"g08_{compiler}{level}_"))
    shutil.copytree(ROOT / "src", work / "src", ignore=shutil.ignore_patterns("_build", "__pycache__"))
    shutil.copy(ROOT / "gates" / "g08_child.py", work / "child.py")
    (work / "bin").mkdir()
    wrapper = work / "bin" / "cc"
    wrapper.write_text("#!/bin/sh\nargs=\nfor a in \"$@\"; do case \"$a\" in -O*) ;; *) args=\"$args $a\";; esac; done\n"
                       f"exec {compiler} {level} -ffp-contract=off $args\n")
    wrapper.chmod(0o755)
    env = dict(os.environ, PATH=f"{work / 'bin'}:{os.environ['PATH']}", OMP_NUM_THREADS="1")
    out = subprocess.run(["python", "child.py"], cwd=work, env=env, capture_output=True, text=True)
    shutil.rmtree(work, ignore_errors=True)
    if out.returncode:
        raise RuntimeError(out.stderr[-400:])
    return out.stdout.strip().splitlines()


if __name__ == "__main__":
    from multiprocessing.pool import ThreadPool
    gate = Gate("G08", "Compiler independence of the kernels")
    with ThreadPool(3) as pool:
        results = pool.map(run, BUILDS)
    reference = results[0]
    for kind in ("plain", "general", "open plain", "open rejection-free"):
        rows = [i for i, line in enumerate(reference) if line.startswith(kind + " (")]
        differing = [f"{c}{o}" for (c, o), lines in zip(BUILDS, results)
                     if any(lines[i] != reference[i] for i in rows)]
        gate.line(f"{kind}: six builds give the same state", not differing,
                  f"{len(rows)} runs; differing from gcc -O0: {differing or 'none'}")
    gate.close()
