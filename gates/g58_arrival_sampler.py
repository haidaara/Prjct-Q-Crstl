"""G58. M9's sampler (src/sampler/fast/arrival.py, kernel_arrival.c, src/lattice/arrival.py) through the door gates
(gates/protocols/m9.md; the script of G47 is the model; written by the runner, not by M9).

A. Every file of src that main bf44bc8 has is the same code; kernel.c, kernel_open.c and their two libraries are those of
   c8e80ec byte for byte; kernel_front.c is that of the M8 head 9df7ac1.
B. Bad arguments (g58_child.py, ``doors``), each in a process of its own, because a wrong slot can end the process: each
   must be refused with an exception.
C. Fuzz: 2e8 attempts and 2e7 rejection-free events in four processes; after every piece the energy and the class lists are
   counted again, the four levels, the walls and the pinned vertices are looked at, the counters must add up to the attempts,
   and the energy must have changed by the sum over the counted energy changes.
D. No warning from gcc and clang (-Wall -Wextra -Wshadow); tests/m9 and 3e7 attempts (and 3e6 events) under the address and
   undefined-behaviour sanitizers.
E. Six builds give the same 64 cases: state, all four streams, counters, stopped flips and the door ledger.
F. The run_profile part cut at 200 random moments, and a snapshot put back half way through it or just before ``advance``,
   end in the state and the ledger of the uncut run. (``advance`` itself is not cut: a wait beyond the end of a call is
   dropped and drawn again, as documented, so its path depends on the cuts.)
G. ``advance`` of ArrivalSampler against ``advance`` of OpenSampler: 1,000 random cases (pore, pin, both or neither; one to three
   zones; beta from 0 to infinity; both rules; with and without a target): state, time, energy, counters, streams, class
   lists.
H. The door ledger by another count, in two parts. (1) At the end of every history of C, on every wall end that is not the end of a
   neck: its arrow sign now equals the sign at the start times (-1)^(came in + left); on the two ends of a neck the difference of
   the signs stands and nothing is booked; every end in the ledger is flagged as a door; all that came in (left) are the flips of
   energy change +1 (-1). (2) 60 histories flip by flip on small cells, 15 of them with a neck. A flip turns no end (even change of
   energy), or one end flagged as a door (+1 or -1), or the two ends of one neck (even change), and a ledger filled from the
   second kind alone equals the sampler's name by name. The unnamed counter is 0. (A neck: two tiles between two walls with no
   single-arrow rung between them; found from the tiles alone, g58_child.necks. Both parts as corrected in the protocol at 13:48
   and 13:54 UTC, before the run.)
I. In a clone without a C compiler tests/m9 pass or are skipped. The whole suite on Python 3.11, 3.12 and 3.13 is run beforehand
   (logs P3.11.log ... in the folder given); the Windows workflow on the M9 head is read from GitHub.

First count of line B: record G58a.json (M9 head e3f3d49); the whole gate runs on the head with the repaired doors.

Run:  python gates/g58_arrival_sampler.py FOLDER_WITH_LOGS [HEAD]
      python gates/g58_arrival_sampler.py doors HEAD                 line B alone, record G58a.json
      python gates/g58_arrival_sampler.py again FOLDER HEAD       line I once more (after a fix, or when a suite had not ended); G58.json keeps the first
                                                                  values of line I under "first count of line I"
"""
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from multiprocessing import Pool
from multiprocessing.pool import ThreadPool
from pathlib import Path

import numpy as np

from common import RECORDS, ROOT, Gate
from g47_front_sampler import PY, code_of, git, tree_with
from g48_tree import BUILT, KERNELS, MAIN, REPO, libraries
from src.sampler.fast.arrival import ArrivalSampler, flat, moving_front, uniform_ramp
from src.sampler.fast.open import OpenSampler

import g58_child as X

CHILD = ROOT / "gates" / "g58_child.py"
M8_HEAD = "9df7ac1"


def child(*args, env=None, cwd=None, script=CHILD):
    return subprocess.run([PY, str(script), *map(str, args)], capture_output=True, text=True, cwd=cwd or ROOT,
                          env=dict(os.environ, OMP_NUM_THREADS="1", **(env or {})))


def line_a(gate):
    then = set(git("ls-tree", "-r", "--name-only", MAIN, "src").split())
    now = set(git("ls-tree", "-r", "--name-only", "HEAD", "src").split())
    code, words = [], []
    for name in sorted(then):
        if name not in now:
            code.append(f"{name} (gone)")
            continue
        old, new = git("show", f"{MAIN}:{name}"), git("show", f"HEAD:{name}")
        if old != new:
            (words if name.endswith(".py") and code_of(old) == code_of(new) else code).append(name)
    front = git("rev-parse", "HEAD:src/sampler/fast/kernel_front.c") == git("rev-parse", f"{M8_HEAD}:src/sampler/fast/kernel_front.c")
    kernels = all(git("rev-parse", f"HEAD:{k}") == git("rev-parse", f"{BUILT}:{k}") for k in KERNELS)
    mine, theirs = libraries("HEAD"), libraries(BUILT)
    gate.line("A nothing older has changed", not code and front and kernels and mine == theirs and len(mine) == 2,
              f"{len(then)} files of main {MAIN}: code changed in {code or 'none'}, words only in {words or 'none'}; kernel.c, kernel_open.c and both libraries those of {BUILT}: "
              f"{kernels and mine == theirs}; kernel_front.c that of {M8_HEAD}: {front}; new files {sorted(now - then)}")


def line_b(gate):
    names = [a or b for a, b in re.findall(r'^        "([^"]+)": lambda|, "([^"]+)": lambda', CHILD.read_text(), re.M)]

    def one(name):
        r = child("doors", name)
        if r.returncode:
            return name, f"ends the process (signal {-r.returncode})" if r.returncode < 0 else "fails: " + r.stderr[-120:]
        out = json.loads(r.stdout)
        return name, "accepted" if out["accepted"] else ("refused by " + out["other errors"][0].split(": ")[1] if out["other errors"] else None)
    with ThreadPool(4) as pool:
        got = [x for x in pool.imap(one, names) if x[1]]
    wrong = [f"{n}: {w}" for n, w in got if not w.startswith("refused")]
    gate.line("B doors", len(names) >= 40 and not wrong, f"{len(names)} bad arguments; not refused: {wrong or 'none'}" +
              "".join(f"; {n} {w}" for n, w in got if w.startswith("refused")))
    if wrong:
        gate.finding("S2", f"M9's sampler takes {len(wrong)} bad arguments without an exception: {'; '.join(wrong)}")


def line_c_h(gate):
    with ThreadPool(4) as pool:
        runs = pool.map(lambda k: child("fuzz", 5e7, 5e6, k), range(4))
    good = all(r.returncode == 0 for r in runs)
    rows = [json.loads(r.stdout) for r in runs if r.returncode == 0]
    total = {k: sum(r[k] for r in rows) for k in rows[0]} if rows else {}
    errors = " ".join(r.stderr[-300:] for r in runs if r.returncode)
    gate.line("C fuzz", good and total["attempts"] >= 2e8 and total["events"] >= 2e7,
              f"{total.get('histories', 0)} histories, {total.get('pieces', 0)} pieces, {total.get('attempts', 0):,} attempts, {total.get('events', 0):,} rejection-free events, nothing broken: {good} {errors}")
    r = child("ledger")
    flips = json.loads(r.stdout) if r.returncode == 0 else {}
    gate.line("H door ledger, second count", good and r.returncode == 0,
              f"parity on {total.get('wall ends', 0):,} wall ends with {total.get('passages', 0):,} passages and {total.get('necks', 0):,} necks; flip by flip {flips.get('histories')} histories, "
              f"{flips.get('flips')} flips, {flips.get('passages')} passages, {flips.get('neck flips')} turns of a neck, ledgers equal: {r.returncode == 0} {r.stderr[-300:]}")


def line_d(gate):
    counts = {}
    for source in ("src/sampler/fast/kernel_arrival.c", "scripts/m9/walk_model.c"):
        for compiler in ("gcc", "clang"):
            r = subprocess.run([compiler, "-O2", "-Wall", "-Wextra", "-Wshadow", "-fsyntax-only", str(ROOT / source)], capture_output=True, text=True)
            counts[f"{Path(source).name} {compiler}"] = r.stderr.count("warning") + r.stderr.count("error")
    work = Path(tempfile.mkdtemp(prefix="g58_san_"))
    env = tree_with('#!/bin/sh\nexec /usr/bin/gcc -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer "$@"\n', work)
    shutil.rmtree(work / "scripts/m9/_build", ignore_errors=True)
    asan = subprocess.run(["gcc", "-print-file-name=libasan.so"], capture_output=True, text=True).stdout.strip()
    env |= {"LD_PRELOAD": asan, "ASAN_OPTIONS": "detect_leaks=0:abort_on_error=1", "UBSAN_OPTIONS": "halt_on_error=1:print_stacktrace=1"}
    with ThreadPool(2) as pool:
        a = pool.apply_async(child, ("fuzz", 3e7, 3e6, "sanitizer"), dict(env=env, cwd=work, script=work / "gates" / "g58_child.py"))
        b = pool.apply_async(subprocess.run, ([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/m9"],),
                             dict(cwd=work, capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS="1", **env)))
        fuzz, tests = a.get(), b.get()
    built = [p.name for p in work.rglob("_build/*.so") if p.name.startswith(("kernel_arrival", "walk_model"))]
    shutil.rmtree(work, ignore_errors=True)
    gate.line("D warnings and sanitizers", not any(counts.values()) and fuzz.returncode == 0 and tests.returncode == 0 and len(built) == 2,
              f"warnings {counts}; {fuzz.stdout.strip()}{fuzz.stderr.strip()[-300:]}; tests: {tests.stdout.strip().splitlines()[-1:]}")


def line_e(gate):
    def one(build):
        compiler, level = build
        work = Path(tempfile.mkdtemp(prefix=f"g58_{compiler}{level}_"))
        env = tree_with("#!/bin/sh\nargs=\nfor a in \"$@\"; do case \"$a\" in -O*) ;; *) args=\"$args $a\";; esac; done\n"
                        f"exec /usr/bin/{compiler} {level} $args\n", work)
        r = child("digest", env=env, cwd=work, script=work / "gates" / "g58_child.py")
        shutil.rmtree(work, ignore_errors=True)
        return r.stdout.strip().splitlines() if r.returncode == 0 else [r.stderr[-300:]]
    builds = [(c, o) for c in ("gcc", "clang") for o in ("-O0", "-O2", "-O3")]
    with ThreadPool(3) as pool:
        got = pool.map(one, builds)
    differing = [f"{c}{o}" for (c, o), lines in zip(builds, got) if lines != got[0]]
    gate.line("E six builds", len(got[0]) == 64 and not differing, f"{len(got[0])} cases; differing from gcc -O0: {differing or 'none'}")


def lists(s):
    """The class lists that count: place in its list for every vertex that is in one, and the members of every list."""
    return np.where(s._cls >= 0, s._pos, -1), np.concatenate([s._members[c * s.n:c * s.n + k] for c, k in enumerate(s._count)])


def same(a, b):
    arrays = all(np.array_equal(getattr(a, k), getattr(b, k)) for k in ("nb", "sect", "idx", "coord", "_counts", "_cls", "_count"))
    return arrays and all(np.array_equal(x, y) for x, y in zip(lists(a), lists(b))) and all(np.array_equal(a.streams[k], b.streams[k]) for k in a.streams) and (a.time, a.energy) == (b.time, b.energy)


def line_f(gate):
    rng, broken, cases = random.Random("G58/cuts"), [], 0
    for kind in X.KINDS:
        for label, profile, freeze in (("front", moving_front(4.0, 0.1, 8.0, -6.0), None), ("stopped front", moving_front(4.0, 0.1, 8.0, -6.0), 3.0),
                                       ("ramp", uniform_ramp(4.0, 300.0), None)):
            runs = {}
            for way in ("uncut", "cut", "restored in the profile", "restored before advance"):
                s = ArrivalSampler(X.layout("long", kind)[0], 0.0, seed="G58/cut", arrival=X.maps("long", kind, True))
                s.run_profile(20 * s.n, flat(0.0))
                s.begin()
                total = 400 * s.n

                def away():
                    s.run_profile(54321, flat(0.0))
                    s.set_beta(1.0)
                    s.advance(9999)
                    s.begin()
                if way == "cut":
                    marks = sorted(rng.randrange(total + 1) for _ in range(200))
                    for a, b in zip([0, *marks], [*marks, total]):
                        s.run_profile(b - a, profile, freeze=freeze)
                elif way == "restored in the profile":
                    s.run_profile(total // 2, profile, freeze=freeze)
                    snap = s.snapshot()
                    away()
                    s.restore(snap)
                    s.run_profile(total - total // 2, profile, freeze=freeze)
                else:
                    s.run_profile(total, profile, freeze=freeze)
                s.set_beta(2.5)
                if way == "restored before advance":
                    snap = s.snapshot()
                    away()
                    s.restore(snap)
                s.advance(500 * s.n)
                s.run_profile(1000, profile, freeze=freeze)
                runs[way] = s
            for way, s in runs.items():
                cases += 1
                if not same(s, runs["uncut"]) or not np.array_equal(s._doors, runs["uncut"]._doors) or s._stopped != runs["uncut"]._stopped or s._begin != runs["uncut"]._begin:
                    broken.append(f"{kind} {label} {way}")
    gate.line("F cuts and snapshots", not broken, f"{cases} runs; different from the uncut run: {broken or 'none'}")


def _case(case):
    """(broken, accepted flips, target reached) of one random case of line G."""
    rng = random.Random(f"G58/advance/{case}")
    cell, kind, rule = rng.choice(("long", "square")), rng.choice(X.KINDS), rng.choice(("metropolis", "heat_bath"))
    state, zones = X.layout(cell, kind)[0], rng.randint(1, 3)
    zone = np.random.default_rng(case).integers(0, zones, state.n_vertices).astype(np.int32)
    zone[0] = zones - 1
    betas = [rng.choice([0.0, 0.3, 1.0, 2.0, 4.0, 9.0, 60.0, math.inf]) for _ in range(zones)]
    warm, length = rng.choice([0, 5, 60]), rng.choice([0, 1, 50, 3 * state.n_vertices, 80 * state.n_vertices, 1500 * state.n_vertices])
    target = rng.choice([None, None, 0, 20, 60])
    pair = []
    for make in (ArrivalSampler, OpenSampler):
        s = make(state, 0.0, seed=f"G58/advance/{case}", rule=rule)
        s.run_plain(warm * s.n)
        s.set_zones(zone, betas)
        pair.append((s, s.advance(length) if target is None else s.run_until(target, length)))
    (a, x), (b, y) = pair
    return not same(a, b) or x != y, a.moves, bool(x)


def line_g(gate):
    for cell in ("long", "square"):
        for kind in X.KINDS:
            X.layout(cell, kind)
    with Pool(4) as pool:
        rows = pool.map(_case, range(1000), chunksize=10)
    broken = [k for k, r in enumerate(rows) if r[0]]
    gate.line("G rejection-free loop against M7's", not broken, f"1,000 cases, {sum(r[1] for r in rows):,} accepted flips, target reached in {sum(r[2] for r in rows)}; different: {broken[:10] or 'none'}")


def line_i(gate, folder, head):
    work = Path(tempfile.mkdtemp(prefix="g58_nocc_"))
    env = tree_with('#!/bin/sh\necho "no compiler in this test" >&2\nexit 127\n', work)
    shutil.rmtree(work / "scripts/m9/_build", ignore_errors=True)
    r = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/m9"], cwd=work, capture_output=True, text=True,
                       env=dict(os.environ, OMP_NUM_THREADS="1", **env))
    shutil.rmtree(work, ignore_errors=True)
    last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]
    gate.line("I tests/m9 without a compiler", r.returncode in (0, 5) and "failed" not in last and "error" not in last, last)
    for name in ("P3.11", "P3.12", "P3.13"):
        text = (folder / f"{name}.log").read_text() if (folder / f"{name}.log").exists() else "not run"
        last = text.strip().splitlines()[-1]
        if last != "not run" and " in " not in last:
            raise SystemExit(f"{name}.log has not ended yet")
        gate.line(f"I whole suite, Python {name[1:]}", " passed" in last and "failed" not in last and "error" not in last, last)
    full = git("rev-parse", head).strip()
    runs = json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/actions/runs?head_sha={full}&per_page=50"], capture_output=True, text=True, check=True).stdout)
    found, good = [], False
    for run in runs["workflow_runs"]:
        if "indows" in run["name"] or "indows" in run["path"]:
            jobs = json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/actions/runs/{run['id']}/jobs"], capture_output=True, text=True, check=True).stdout)["jobs"]
            found.append(f"run {run['id']}: " + ", ".join(f"{j['name']} {j['conclusion']}" for j in jobs))
            good |= len(jobs) >= 2 and all(j["conclusion"] == "success" for j in jobs)
    gate.line(f"I Windows workflow on {head}", good, "; ".join(found) or "no run of the workflow on this commit")


def failed_suite():
    """The whole suite on 804c395, Python 3.12: kept on the word of the gates thread, 25 December, with the repeats of the test that failed in it."""
    logs = RECORDS / "logs/m9"
    text, alone = (logs / "P3.12_804c395.log").read_text(), (logs / "build10_alone.log").read_text()
    return {"log": "logs/m9/P3.12_804c395.log", "last line": text.strip().splitlines()[-1], "failed": re.findall(r"^FAILED (.*)$", text, re.M),
            "its file alone, one run after another, logs/m9/build10_alone.log": f"{len(re.findall('^4 passed', alone, re.M))} runs passed, {len(re.findall('failed', alone))} failed",
            "remark": "the test starts processes that build the kernel at the same time and waits 120 s for them; the machine had other programs on every core. The test was not changed"}


if __name__ == "__main__":
    if sys.argv[1] == "again":
        path = RECORDS / "G58.json"
        old = json.loads(path.read_text())
        g = Gate("G58", old["title"] + f"; line I on {sys.argv[3]}")
        g.lines = [x for x in old["lines"] if not x["name"].startswith("I ")]
        first = old.get("first count of line I", []) + [x | {"commit": old["commit"]} for x in old["lines"] if x["name"].startswith("I ")]
        line_i(g, Path(sys.argv[2]), sys.argv[3])
        g.findings = old["findings"]
        lost = [x for x in first if "without a compiler" in x["name"] and not x["passed"]]
        if lost and not g.findings:
            g.finding("S3", f"without a compiler tests/m9 did not skip (first count: {lost[0]['detail']}): scripts/m9/walk_model.py calls cc itself and the 14 tests that "
                            "use it had no skip mark, on fb09a80 as on a033aec; names in logs/m9/G58_without_compiler_a033aec.log. M9 added the marks in 29fd8c4 "
                            "(14 lines in two test files, nothing taken out)")
        ok = g.close()
        path.write_text(json.dumps(json.loads(path.read_text()) | {"commit of the other lines": old.get("commit of the other lines", old["commit"]),
                                                                   "first count of line I": first,
                                                                   "a suite that failed, on 804c395": failed_suite()}, indent=1))
        sys.exit(0 if ok else 1)
    if sys.argv[1] == "doors":
        g = Gate("G58a", f"Doors of M9's sampler, first count, M9 head {sys.argv[2]}")
        line_b(g)
        sys.exit(0 if g.close() else 1)
    logs, m9 = Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "e3f3d49"
    g = Gate("G58", f"M9's sampler by another hand, M9 head {m9}")
    for step in (line_a, line_b, line_c_h, line_d, line_e, line_f, line_g):
        step(g)
    line_i(g, logs, m9)
    sys.exit(0 if g.close() else 1)
