"""G47. The front sampler of M8 (src/sampler/fast/front.py, kernel_front.c, long_cells.py) through
the gates that apply to a new door, before M8's exit test is read (plan rule: a milestone does
not close while a gate fails).

Pass lines (fixed before the run, 25 December 2026):
A. The core of the last full gate run (tree c8e80ec, G46 on M) is the core used here: every file of
   src that exists in both trees is the same code (Python compared without comments and
   docstrings, C byte for byte); new files are only the three of M8.
B. Doors (as G05): each bad argument in the list is refused with an exception.
C. Fuzz (as G06, G07): 2e8 attempts of random histories (flat, ramp, front; both rules; with and without a
   pinned strip; three cell shapes; pieces of 0, 1, 17 attempts and more). After every piece the recounted
   energy, the list of mismatched edges, the four levels, the pinned labels and the sum of the counters are
   right; after every history the ribbons are the same.
D. No warning from gcc and clang (-Wall -Wextra -Wshadow); tests/m8 and 3e7 attempts of C pass under the address
   and undefined-behaviour sanitizers.
E. Six builds (gcc, clang at -O0, -O2, -O3) give the same state, streams and counters in all 24 cases (as G08).
F. A history cut at 200 random moments, and one put back from a snapshot half way, end in the state of the uncut
   run (as G15), for the front and the ramp.
G. The M8 store, killed 40 times (SIGKILL of the whole group) and left to finish, holds every seed once with the
   numbers of an uninterrupted run (as G10). A store that finishes before the 40 kills are reached is thrown away and
   begun again; every finished store is compared. (The first code asked for one kill or more while this text said 40:
   the runs of 25 December had 20, 40 and 19 kills. Found by the gates thread. The code now does what the text said;
   the pass line is the first text's.)
H. In a fresh clone without a C compiler every test of tests/m8 passes or is skipped; none fails (as G02).

What is tested elsewhere: the law of the moves against an exact calculation, the equality with the kernel of M5
for one temperature, six planted faults (tests/m8, docs/m8/exit-test.md Section 1); the slowest time and the length
of the hot start (as G24c; exit test Section 1 item 3).

First run (25 December 2026, 12:09 UTC): 7 of 8. Line B found that a number given as text ("4" for the width of the
strip) was converted instead of refused; the same helper served speed, width and start of a front and the clock. Fixed
in front.py (no change for a number); three more cases of this kind added to the list; all lines run again.

  python gates/g47_front_sampler.py          about four minutes on four cores
"""
import ast
import json
import math
import os
import random
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from multiprocessing.pool import ThreadPool
from pathlib import Path

from common import ROOT, Gate

import numpy as np

from src.lattice.approximant import make_approximant
from src.lattice.long_cells import long_cell, long_periods
from src.sampler.fast.front import FrontSampler, flat, moving_front, uniform_ramp

GATED = "c8e80ec"
NEW = {"src/lattice/long_cells.py", "src/sampler/fast/front.py", "src/sampler/fast/kernel_front.c"}
CHILD = ROOT / "gates" / "g47_child.py"
PY = sys.executable


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def code_of(text):
    """The syntax tree of a Python file without its docstrings (comments are not in it anyway)."""
    tree = ast.parse(text)
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant):
            node.body = body[1:]
    return ast.dump(tree)


def line_a(gate):
    then = set(git("ls-tree", "-r", "--name-only", GATED, "src").split())
    now = {str(p.relative_to(ROOT)) for p in (ROOT / "src").rglob("*") if p.suffix in (".py", ".c")}
    other, words = [], []
    for name in sorted(then & now):
        old, new = git("show", f"{GATED}:{name}"), (ROOT / name).read_text()
        if old == new:
            continue
        same = name.endswith(".py") and code_of(old) == code_of(new)
        (words if same else other).append(name)
    gate.line("A core is the gated core", not other and now - then == NEW,
              f"{len(then & now)} files in both trees; comments only changed in {words}; code changed in {other or 'none'}; new: {sorted(now - then)}")


def line_b(gate):
    cell = make_approximant(5, 3)
    f = FrontSampler(cell, 0.0, seed="G47/doors", seed_strip=1.0)
    front = moving_front(6.0, 0.1, 10.0, 0.0)
    nan, inf = math.nan, math.inf
    bad = {
        "rule": lambda: FrontSampler(cell, 0.0, rule="glauber"),
        "strip nan": lambda: FrontSampler(cell, 0.0, seed_strip=nan),
        "strip negative": lambda: FrontSampler(cell, 0.0, seed_strip=-1.0),
        "strip fills the cell": lambda: FrontSampler(cell, 0.0, seed_strip=1e6),
        "strip text": lambda: FrontSampler(cell, 0.0, seed_strip="4"),
        "beta nan": lambda: FrontSampler(cell, nan),
        "beta negative": lambda: FrontSampler(cell, -1.0),
        "strip bool": lambda: FrontSampler(cell, 0.0, seed_strip=True), "speed text": lambda: moving_front(6.0, "0.1", 10.0, 0.0),
        "time text": lambda: f.run_to("2", front),
        "flat nan": lambda: flat(nan), "flat negative": lambda: flat(-0.1), "flat text": lambda: flat("6"),
        "ramp cold inf": lambda: uniform_ramp(inf, 10.0), "ramp duration negative": lambda: uniform_ramp(6.0, -1.0),
        "ramp duration nan": lambda: uniform_ramp(6.0, nan), "ramp duration inf": lambda: uniform_ramp(6.0, inf),
        "ramp hot negative": lambda: uniform_ramp(6.0, 1.0, hot=-1.0),
        "front speed negative": lambda: moving_front(6.0, -0.1, 10.0, 0.0),
        "front speed nan": lambda: moving_front(6.0, nan, 10.0, 0.0), "front speed inf": lambda: moving_front(6.0, inf, 10.0, 0.0),
        "front width negative": lambda: moving_front(6.0, 0.1, -1.0, 0.0), "front start nan": lambda: moving_front(6.0, 0.1, 1.0, nan),
        "front cold inf": lambda: moving_front(inf, 0.1, 1.0, 0.0), "front cold nan": lambda: moving_front(nan, 0.1, 1.0, 0.0),
        "attempts negative": lambda: f.run_profile(-1, front), "attempts half": lambda: f.run_profile(1.5, front),
        "attempts nan": lambda: f.run_profile(nan, front), "attempts text": lambda: f.run_profile("9", front),
        "back in time": lambda: (f.begin(), f.run_to(2.0, front), f.run_to(1.0, front)),
        "time nan": lambda: f.run_to(nan, front),
        "slot outside": lambda: f.flip_beta(f.n, front), "slot negative": lambda: f.flip_beta(-1, front),
        "run_general": lambda: f.run_general(10),
        "cell not Fibonacci-like": lambda: long_cell((0, 0), (5, 3)), "cell negative": lambda: long_cell((5, 3), (-5, 3)),
        "cell half": lambda: long_cell((5.5, 3), (5, 3)), "periods short": lambda: long_periods((5,), (5, 3)),
    }
    passed_through = []
    for name, call in bad.items():
        try:
            call()
            passed_through.append(name)
        except (ValueError, TypeError, NotImplementedError, IndexError):
            pass
    f.verify()
    gate.line("B doors", not passed_through, f"{len(bad)} bad arguments, accepted: {passed_through or 'none'}")


def child(*args, env=None, cwd=None, script=CHILD):
    return subprocess.run([PY, str(script), *map(str, args)], capture_output=True, text=True, cwd=cwd or ROOT,
                          env=dict(os.environ, OMP_NUM_THREADS="1", **(env or {})))


def line_c(gate):
    out = child("fuzz", "2e8")
    gate.line("C fuzz", out.returncode == 0, (out.stdout + out.stderr).strip()[-300:])


def tree_with(wrapper, folder):
    """A copy of the tree whose compiler is ``wrapper``."""
    for part in ("src", "tests", "gates", "scripts"):
        shutil.copytree(ROOT / part, folder / part, ignore=shutil.ignore_patterns("_build", "__pycache__", "records"))
    shutil.copy(ROOT / "pytest.ini", folder)
    (folder / "bin").mkdir()
    for name in ("cc", "gcc", "clang") if "exit 127" in wrapper else ("cc",):
        (folder / "bin" / name).write_text(wrapper)
        (folder / "bin" / name).chmod(0o755)
    return {"PATH": f"{folder / 'bin'}:{os.environ['PATH']}"}


def line_d(gate):
    warnings = 0
    for compiler in ("gcc", "clang"):
        r = subprocess.run([compiler, "-O2", "-Wall", "-Wextra", "-Wshadow", "-fsyntax-only", str(ROOT / "src/sampler/fast/kernel_front.c")],
                           capture_output=True, text=True)
        warnings += r.stderr.count("warning") + r.stderr.count("error")
    work = Path(tempfile.mkdtemp(prefix="g47_san_"))
    env = tree_with('#!/bin/sh\nexec /usr/bin/gcc -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer "$@"\n', work)
    asan = subprocess.run(["gcc", "-print-file-name=libasan.so"], capture_output=True, text=True).stdout.strip()
    env |= {"LD_PRELOAD": asan, "ASAN_OPTIONS": "detect_leaks=0:abort_on_error=1", "UBSAN_OPTIONS": "halt_on_error=1:print_stacktrace=1"}
    fuzz = child("fuzz", "3e7", env=env, cwd=work, script=work / "gates" / "g47_child.py")
    tests = subprocess.run([PY, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/m8"], cwd=work, capture_output=True, text=True,
                           env=dict(os.environ, OMP_NUM_THREADS="1", **env))
    built = list((work / "src/sampler/fast/_build").glob("kernel_front*"))
    shutil.rmtree(work, ignore_errors=True)
    gate.line("D warnings and sanitizers", warnings == 0 and fuzz.returncode == 0 and tests.returncode == 0 and bool(built),
              f"{warnings} warnings; {fuzz.stdout.strip()[-80:]}{fuzz.stderr.strip()[-200:]}; tests: {tests.stdout.strip().splitlines()[-1:]}")


def line_e(gate):
    def one(build):
        compiler, level = build
        work = Path(tempfile.mkdtemp(prefix=f"g47_{compiler}{level}_"))
        env = tree_with("#!/bin/sh\nargs=\nfor a in \"$@\"; do case \"$a\" in -O*) ;; *) args=\"$args $a\";; esac; done\n"
                        f"exec /usr/bin/{compiler} {level} $args\n", work)
        r = child("digest", env=env, cwd=work, script=work / "gates" / "g47_child.py")
        shutil.rmtree(work, ignore_errors=True)
        return r.stdout.strip().splitlines() if r.returncode == 0 else [r.stderr[-300:]]
    builds = [(c, o) for c in ("gcc", "clang") for o in ("-O0", "-O2", "-O3")]
    with ThreadPool(2) as pool:
        got = pool.map(one, builds)
    differing = [f"{c}{o}" for (c, o), lines in zip(builds, got) if lines != got[0]]
    gate.line("E six builds", len(got[0]) == 24 and not differing, f"{len(got[0])} cases; differing from gcc -O0: {differing or 'none'}")


def line_f(gate):
    rng, broken = random.Random("G47/cuts"), []
    for label, profile in (("front", moving_front(6.0, 0.05, 10.0, -8.0)), ("ramp", uniform_ramp(6.0, 400.0))):
        runs = []
        for way in ("uncut", "cut", "restored"):
            f = FrontSampler(long_cell((5, 3), (21, 13)), 0.0, seed="G47/cut", seed_strip=2.0)
            f.run(10)
            f.begin()
            total = 600 * f.n
            if way == "cut":
                marks = sorted(rng.randrange(total + 1) for _ in range(200))
                for a, b in zip([0, *marks], [*marks, total]):
                    f.run_profile(b - a, profile)
            elif way == "restored":
                f.run_profile(total // 2, profile)
                snap = f.snapshot()
                f.run_profile(12345, flat(0.0))
                f.restore(snap)
                f.run_profile(total - total // 2, profile)
            else:
                f.run_profile(total, profile)
            runs.append((f.energy, f.nb.tobytes(), f.idx.tobytes(), f.coord.tobytes(), f.pick.tobytes(), f.accept.tobytes()))
        broken += [f"{label} {way}" for way, r in zip(("cut", "restored"), runs[1:]) if r != runs[0]]
    gate.line("F cuts and snapshots", not broken, f"different from the uncut run: {broken or 'none'}")


def line_g(gate):
    base = Path(tempfile.mkdtemp(prefix="g47_store_"))
    env = dict(os.environ, OMP_NUM_THREADS="1")
    subprocess.run([PY, str(CHILD), "store", str(base / "whole")], env=env, check=True, capture_output=True)

    def read(folder):
        rows, torn = {}, 0
        for text in (base / folder / "runs" / "store.jsonl").read_text().splitlines():
            try:
                r = json.loads(text)
            except json.JSONDecodeError:
                torn += 1
                continue
            r.pop("seconds")
            rows.setdefault(r["seed"], []).append(r)
        return rows, torn
    whole, _ = read("whole")
    rng, kills, stores, torn, bad = random.Random("G47/kills"), 0, 0, 0, []
    while kills < 40:
        folder = f"killed{stores}"
        finished = False
        while not finished:
            p = subprocess.Popen([PY, str(CHILD), "store", str(base / folder)], env=env, start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if kills < 40:
                time.sleep(rng.uniform(0.3, 2.0))
                if p.poll() is None:
                    os.killpg(p.pid, signal.SIGKILL)
                    kills += 1
            finished = p.wait() == 0
            if not finished and p.returncode != -signal.SIGKILL:
                bad.append(f"{folder}: exit code {p.returncode}")
                break
        got, t = read(folder)
        torn += t
        stores += 1
        if got.keys() != whole.keys() or any(len(v) != 1 or v[0] != whole[k][0] for k, v in got.items()):
            bad.append(folder)
    shutil.rmtree(base, ignore_errors=True)
    gate.line("G killed store", not bad and kills == 40,
              f"{kills} kills over {stores} stores, {torn} torn lines skipped; stores that differ from the uninterrupted run or hold a seed twice: {bad or 'none'}")


def line_h(gate):
    work = Path(tempfile.mkdtemp(prefix="g47_nocc_"))
    env = tree_with('#!/bin/sh\necho "no compiler in this test" >&2\nexit 127\n', work)
    r = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/m8"], cwd=work, capture_output=True, text=True,
                       env=dict(os.environ, OMP_NUM_THREADS="1", **env))
    shutil.rmtree(work, ignore_errors=True)
    last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]
    gate.line("H no compiler", r.returncode in (0, 5) and "failed" not in last and "error" not in last, last)


if __name__ == "__main__":
    g = Gate("G47", "The front sampler of M8")
    for step in (line_a, line_b, line_c, line_d, line_e, line_f, line_g, line_h):
        step(g)
    sys.exit(0 if g.close() else 1)
