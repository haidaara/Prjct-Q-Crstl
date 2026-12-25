"""G59. Twenty-eight planted faults in M9's sampler, arrival map, floor, walk model and run script (gates/protocols/m9.md;
the faults were chosen by the gates thread). Each fault is one edit in a scratch copy of the committed tree; it is caught
if ``python -m pytest tests/m9`` fails there. Pass: the copy without a fault passes and 28 of 28 are caught by the tests as they
stand at the M9 head named below. The line was written for baf1549; the run is on e3f3d49, which differs from it by a comment and by new
tests, so the count for baf1549 (the gate) takes only the failing tests that stand word for word in baf1549.

Second count (record G59b, "again"): on the head on which production runs, with e1 at its new place and one more fault, d5. M9 wrote
tests of the walk model and the run script after it had seen the list, so this count is no blind test of w1 to w3 and e1 to e3.

The run of the first count was made by the version of this program that counted every failing test (record logs/m9/G59_on_e3f3d49.json); ``recount``
makes the record of the gate, G59.json, from it: a fault is caught if one of the failing tests it names stands word for word in baf1549.

Group v (asked for by the gates thread, 15:40 UTC; the list was committed before the count, without a look at the six faults the M9 thread had made for itself):
faults in the code behind the nine checks of a run (`Reader`, ``evidence`` and ``judge`` in scripts/m9/common.py) after which a violation is no longer counted. v1 to v11
sit in the five checks named by the gates thread, v12 to v15 in the four that compare two counts. ``v first`` counts them with the tests of a033aec (record
G59v_first; survivors expected), ``v`` with those of 804c395 (record G59v; all must be caught). The fault is in one file, which only tests/m9/test_runs.py imports, itself or
through another script (looked up at the start): those files are run first, and all of tests/m9 if they pass.

A copy is taken from the commit of the count, not from the HEAD of this tree. Up to 15:55 UTC it was HEAD, and the tree went on to 29fd8c4 and 804c395 while the second
count ran: from fault a5 or a6 on its copies hold the skip marks and one more test, test_every_violation_is_counted; src, scripts and all other tests are
those of a033aec. ``again-close`` therefore takes a fault as caught only if another test than that one fails, and says so in the record.

Run:  python gates/g59_planted_faults.py [WORKERS] [again]  |  recount  |  again-close  |  v first|last|HEAD [WORKERS]  |  x|y HEAD LIST.json [WORKERS] [y: NAME,NAME,..]  |  one FAULT COMMIT
"""
import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from io import BytesIO
from multiprocessing.pool import ThreadPool
from pathlib import Path

from common import ROOT, Gate

M9_HEAD, FIRST, PRODUCTION = "e3f3d49", "baf1549", "a033aec"
K, S, L, M = "src/sampler/fast/kernel_arrival.c", "src/sampler/fast/arrival.py", "src/lattice/arrival.py", "src/measures/forced.py"
WC, WP, C = "scripts/m9/walk_model.c", "scripts/m9/walk_model.py", "scripts/m9/common.py"
ROW, ROW1 = "((1 - b) * t[(long long)i * p->g2 + j] + b * t[(long long)i * p->g2 + j1])", "((1 - b) * t[(long long)i1 * p->g2 + j] + b * t[(long long)i1 * p->g2 + j1])"
FAULTS = {
    "a1": (K, f"return (1 - a) * {ROW}\n               + a * {ROW1};", f"return a * {ROW}\n               + (1 - a) * {ROW1};", "interpolation weights exchanged"),
    "a2": (K, "        for (int m = 0; m < 3; m++) f[k] += 0.5 * sign_of(h->dir[m]) * p->frac[5 * k + family_of(h->dir[m])];\n", "", "place read at the vertex"),
    "a3": (K, "        if (behind >= p->freeze) return -1.0;\n", "", "no stop behind the front"),
    "a4": (K, " else if (kind == 2) {\n            arrival = hexagon_arrival(&p, coord, c, &h);\n        }", "", "arrival length stays 0 without freeze"),
    "a5": (K, "            if (delta & 1) book_door(&t, c, &h, delta, doors);\n", "", "run_profile books no door"),
    "a6": (K, "+ (delta < 0)]++", "+ (delta > 0)]++", "in and out exchanged in the ledger"),
    "a7": (K, "    if (d & 1) { u = t->nb[10 * u + d]; d = OPP(d); }\n", "", "edge named by its upper end"),
    "a8": (K, "        if (delta & 1) book_door(&t, v, &h, delta, doors);\n", "", "advance books no door"),
    "a9": (K, "wait = 1.0 + floor(", "wait = floor(", "waiting time one attempt short"),
    "a10": (K, " refresh(&t, &k, h.b[m]); }\n    }\n    *time", " }\n    }\n    *time", "three neighbours not refreshed"),
    "a11": (K, "            if (heat_bath) prob = 0.5;\n", "", "heat bath always accepts at energy change 0"),
    "b1": (S, "        self._lib.qc7_build(self.n, self.nb, self.sect, self.idx, self.coord, self.frozen, self.zone,\n"
              "                            self.zones, self._cls, self._pos, self._members, self._count)\n", "", "class lists not built again after run_profile"),
    "b2": (S, "*self._frac.ravel()", "*self._frac[::-1].ravel()", "the two periods exchanged"),
    "b3": (S, "self.time - self._begin, attempts, self.streams", "self.time, attempts, self.streams", "clock of the profile not set to zero"),
    "b4": (S, '        self._doors[:] = snap["doors"]\n', "", "door ledger not restored"),
    "c1": (L, "table[near] = np.minimum(up, height - s[near])", "table[near] = up", "the other front is left out"),
    "c2": (L, "+ arc[k] + np.hypot", "+ np.hypot", "the way along the outline is left out"),
    "c3": (L, "table = np.minimum(s, height - s)", "table = s", "one front in place of two"),
    "d1": (M, "at_base = 4 if (j - i) % 5 in (2, 3) else 2", "at_base = 4 if (j - i) % 5 in (1, 4) else 2", "angles of the two tiles exchanged"),
    "d2": (M, "abs(d - x + e) // 2", "abs(d + x - e) // 2", "signs of entry and exit in the floor"),
    "d3": (M, "for _, x, _ in options}) == 2", "for _, x, _ in options}) >= 1", "every wall end is a door"),
    "d4": (M, "0 if fixed_sign is None else int(s != fixed_sign)", "0", "a mismatch at a pinned tile costs nothing"),
    "w1": (WC, "door[e] = -door[e]; plus", "plus", "a door that does not turn"),
    "w2": (WC, "} else if (side[j] != side[i]) {", "} else {", "equal sides vanish too"),
    "w3": (WP, "-piece.exit if piece.free[1]", "piece.exit if piece.free[1]", "sign of the exit door"),
    "e1": (C, "return table.get(-1, 0) - table.get(1, 0)", "return table.get(-1, 0)", "those that came in not taken off"),
    "e2": (C, "        s.restore(snap)\n", "", "the run goes on from the settled copy"),
    "e3": (C, "    if any(piece.free):\n", "    if all(piece.free):\n", "class F needs two doors"),
}
AGAIN = {"e1": (C, "return moves.get(-1, 0) - moves.get(1, 0)", "return moves.get(-1, 0)", "those that came in not taken off"),
         "d5": (M, "bool(sides) and sign is None", "sign is None", "the ends of a neck are doors")}
SAME, SELF = "(q.lean_sum, q.least, q.free, len(q.tiles)) != (p.lean_sum, p.least, p.free, len(p.tiles))", "(q.lean_sum, q.least, q.free, len(q.tiles)) != (q.lean_sum, q.least, q.free, len(q.tiles))"
GROUP_V = {
    "v1": (C, SAME, SELF, "pieces: a piece whose shape has changed is compared with itself"),
    "v2": (C, "changed += q is None or (q.lean_sum", "changed += q is not None and (q.lean_sum", "pieces: a piece that was not there at first is not counted"),
    "v3": (C, "beyond += q is None or abs(p.net - q.net) > sum(p.free)", "beyond += q is None", "turnstile: a net number that has moved is not counted"),
    "v4": (C, "> sum(p.free)", "> 2", "turnstile: every piece is given two doors"),
    "v5": (C, "abs(p.net) < p.least and", "abs(p.net) < 0 and", "floor: no net number lies below the floor"),
    "v6": (C, "(here != self.still).any", "(here != here).any", "still: the vertices of the wall are compared with themselves"),
    "v7": (C, "if here.shape == self.still.shape else -1", "if here.shape == self.still.shape else 0", "still: another number of wall vertices passes"),
    "v8": (C, "return rim | (s.frozen == 1)", "return rim & (s.frozen == 1)", "still: a vertex must be both on the rim and pinned to be watched"),
    "v9": (C, "len(set(used) - self.doors)", "len(self.doors - self.doors)", "doors_free: a passage at an end that is no door is not counted"),
    "v10": (C, "for r, f in zip(p.ends, p.free) if f}", "for r, f in zip(p.ends, p.free)}", "doors_free: every end of a piece counts as a door"),
    "v11": (C, "else v[0] == 0 for", "else v[0] < 1 for", "judge: a negative count passes"),
    "v12": (C, 'return {"recount": [int(s.verify()), int(s.energy)]', 'return {"recount": [int(s.energy), int(s.energy)]', "recount: the energy is compared with itself"),
    "v13": (C, "[len(s.tiles()), int(s.n_tiles)]", "[int(s.n_tiles), int(s.n_tiles)]", "tiles: the number is compared with itself"),
    "v14": (C, "int(sum(a for a, _ in used.values())), int(table.get(1, 0)),", "int(table.get(1, 0)), int(table.get(1, 0)),", "doors_sum: what came in is not compared with the doors"),
    "v15": (C, "[int(sum(sum(map(abs, p.sides)) for p in pieces) + self.frozen_edges), int(s.energy)]", "[int(s.energy), int(s.energy)]", "count: the pieces are not counted"),
}
LATEST, ADDED = "804c395", "test_runs.py::test_every_violation_is_counted"


def stood_at(commit):
    """{file::test function: its text} of tests/m9 at a commit."""
    out = {}
    for file in subprocess.run(["git", "ls-tree", "-r", "--name-only", commit, "tests/m9"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split():
        text = subprocess.run(["git", "show", f"{commit}:{file}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        if file.endswith(".py"):
            for node in ast.parse(text).body:
                if isinstance(node, ast.FunctionDef):
                    out[f"{Path(file).name}::{node.name}"] = ast.get_source_segment(text, node)
    return out


def copy(base, name, commit):
    tree = base / name
    data = subprocess.run(["git", "archive", commit, "src", "scripts", "tests", "pytest.ini", "requirements.txt"], cwd=ROOT,
                          capture_output=True, check=True).stdout
    with tarfile.open(fileobj=BytesIO(data)) as tar:
        tar.extractall(tree, filter="data")
    if name in FAULTS:
        file, old, new, _ = FAULTS[name]
        path = tree / file
        text = path.read_text()
        if text.count(old) != 1:
            raise ValueError(f"{name}: the place of the fault is found {text.count(old)} times in {file}.")      # a SystemExit here would end a thread of the pool without a word
        path.write_text(text.replace(old, new))
    return tree


def with_tests(job):
    base, name, commit, what = job
    tree, t0 = copy(base, name, commit), time.time()
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", *what, "-q", "-p", "no:cacheprovider"], cwd=tree,
                           capture_output=True, text=True, timeout=3600)
        out = r.stdout
        last = (out.strip().splitlines() or [f"no output; {r.stderr[-200:]}"])[-1]
        failed = sorted(set(re.findall(r"^(?:FAILED|ERROR) tests/m9/(\S+)", out, re.M)))
        return name, {"exit": r.returncode, "last": last, "failed": failed, "seconds": round(time.time() - t0)}
    except subprocess.TimeoutExpired:
        return name, {"exit": None, "last": "did not end within an hour", "failed": [], "seconds": 3600}
    finally:
        shutil.rmtree(tree, ignore_errors=True)


def main(workers, again=False):
    head = PRODUCTION if again else M9_HEAD
    if again:
        FAULTS.update(AGAIN)
        g = Gate("G59b", f"Planted faults once more, on the head of production {head}, with d5")
    else:
        g = Gate("G59", f"Twenty-eight planted faults in M9's code, tests of the M9 head {FIRST}, run on {head}")
    changed = subprocess.run(["git", "diff", "--name-only", head, "HEAD", "--", "src", "scripts/m9", "tests/m9"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.split()
    if changed or len(FAULTS) != 28 + again:
        raise SystemExit(f"This tree is not that of the M9 head {head}: {changed}")
    base = Path(tempfile.mkdtemp(prefix="g59_"))
    with ThreadPool(workers) as pool:
        results = {}
        for name, r in pool.imap_unordered(with_tests, [(base, n, head, ["tests/m9"]) for n in ("clean", *FAULTS)]):
            results[name] = r
            print(f"  {name}: {r['last']} ({r['seconds']} s)", flush=True)
    clean = results.pop("clean")
    g.line("the copy without a fault passes tests/m9", clean["exit"] == 0, clean["last"])
    old, new = stood_at(FIRST), stood_at(M9_HEAD)
    for name in FAULTS:
        r = results[name]
        failed = r["failed"] if again else [x for x in r["failed"] if old.get(x.split("[")[0], "") == new.get(x.split("[")[0])]
        caught = r["exit"] not in (0, 5) and (again or bool(failed))
        later = "" if caught or not r["failed"] else f"; caught only by tests written after {FIRST}: {', '.join(r['failed'][:3])}"
        g.line(f"{name} caught: {FAULTS[name][3]}", caught, f"{r['last']}; {', '.join(failed[:6])}" + (f" and {len(failed) - 6} more" if len(failed) > 6 else "") + later)
        if not caught:
            g.finding("S2", f"{name} ({FAULTS[name][3]}) survives tests/m9{'' if again else ' of ' + FIRST}{later}")
    g.close()


def recount():
    g, old, new = Gate("G59", f"Twenty-eight planted faults in M9's code, tests of the M9 head {FIRST}, run on {M9_HEAD}"), stood_at(FIRST), stood_at(M9_HEAD)
    run = json.loads((ROOT / "gates/records/logs/m9/G59_on_e3f3d49.json").read_text())
    later = sorted(k for k in new if old.get(k) != new[k])
    print(f"tests of {M9_HEAD} that are new or different against {FIRST}: {', '.join(later)}")
    for r in run["lines"]:
        name, failing = r["name"].split()[0], re.findall(r"(\w+\.py::\w+)", r["detail"])
        if name not in FAULTS:
            g.line(r["name"], r["passed"], r["detail"])
            continue
        stood = sorted({x for x in failing if old.get(x, "") == new.get(x)})
        g.line(r["name"], bool(stood), f"{r['detail'].split(';')[0]}; of these in {FIRST}: {', '.join(stood) or 'none'}" + (f"; written later: {', '.join(sorted(set(failing) - set(stood)))}" if failing and not stood else ""))
        if not stood:
            g.finding("S2", f"{name} ({FAULTS[name][3]}) survives tests/m9 of {FIRST}" + ("; caught by tests written after it" if failing else f" and of {M9_HEAD}"))
    g.close()


def again_close():
    """G59b.json counted by the tests of a033aec: a fault is caught if a test other than the added one fails."""
    path = ROOT / "gates/records/G59b.json"
    run = json.loads(path.read_text())
    if "counted by" in run:
        raise SystemExit("already closed")
    g = Gate("G59b", run["title"])
    for r in run["lines"]:
        names = re.findall(r"test_\w+\.py::\w+", r["detail"])
        name = r["name"].split()[0]
        alone = r["passed"] and name in FAULTS | AGAIN and set(names) == {ADDED}
        total = sum(int(n) for n, _ in re.findall(r"(\d+) (passed|failed|error)", r["detail"].split(" in ")[0]))
        held = {71: f"{PRODUCTION}, or the same with the skip marks of 29fd8c4", 72: f"{LATEST} (marks and one test more)"}.get(total, f"? ({total} tests)")
        g.line(r["name"], r["passed"] and not alone, r["detail"] + f"; the copy held the tests of {held}" + ("; caught only by the test added after a033aec" if alone else ""))
        if name in FAULTS | AGAIN and (alone or not r["passed"]):
            g.finding("S2", f"{r['name']}: survives tests/m9 of {PRODUCTION}" + (f"; caught by {ADDED} of {LATEST}" if alone else ""))
    g.close()
    path.write_text(json.dumps(json.loads(path.read_text()) | {"counted by": f"tests of {PRODUCTION}; {ADDED} not counted", "run": run}, indent=1))


def group_v(head, gate_id, workers, group=GROUP_V, letter="v"):
    """Every fault of group v (or of another list) against the tests of one head."""
    users = [f for f in subprocess.run(["git", "ls-tree", "-r", "--name-only", head, "tests", "scripts/m9", "src"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
             if f.endswith(".py") and re.search(r"scripts\.m9\.common|scripts\.m9 import .*\bcommon\b|scripts/m9/common",
                                               subprocess.run(["git", "show", f"{head}:{f}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout)]
    # from 76d3c58 on the files that import common.py take five minutes: each copy stops at the first test that fails, the shortest file first. A fault is caught or not all the same;
    # the record then names one test and not all of them (18:42 UTC, 25 December, before the first result on that head)
    stop = [] if head in ("e333931", "20214ce", PRODUCTION, LATEST) else ["-x"]
    first = sorted((f for f in users if f.startswith("tests/m9")), key=lambda f: ("test_runs" not in f, "test_exit" not in f, f)) + stop
    print(f"  files that import {C} at {head}: {users}", flush=True)
    judged = subprocess.run(["git", "show", f"{head}:{C}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    if letter == "v" and group["v11"][1] not in judged:                      # since 20214ce the judge goes on with "and" where it ended: the same fault in the new line
        group = group | {"v11": (C, "else v[0] == 0 and (k", "else v[0] < 1 and (k", group["v11"][3])}
    missing = [k for k, (file, old, *_) in group.items() if file == C and judged.count(old) != 1]
    if missing:
        raise SystemExit(f"These faults have no place, or more than one, in {C} of {head}: {missing}")
    FAULTS.update(group)
    g = Gate(gate_id, f"Planted faults, group {letter}: violations that are no longer counted, tests of the M9 head {head}")
    base = Path(tempfile.mkdtemp(prefix=f"g59{letter}_"))

    def one(name):
        r = with_tests((base, name, head, first))[1]
        if name != "clean" and r["exit"] == 0:                       # not seen by the files that import it: all of tests/m9
            r = with_tests((base, name, head, ["tests/m9", *stop]))[1] | {"all": True}
        print(f"  {name}: {r['last']} ({r['seconds']} s)", flush=True)
        return name, r
    with ThreadPool(workers) as pool:
        results = dict(pool.imap_unordered(one, ("clean", *group)))
    g.line(f"the copy without a fault passes {', '.join(f for f in first if f != '-x')}", results["clean"]["exit"] == 0, results["clean"]["last"])
    for name, (*_, text) in group.items():
        r = results[name]
        g.line(f"{name} caught: {text}", r["exit"] not in (0, 5), f"{r['last']}; {', '.join(r['failed'])}" + ("; all of tests/m9 was run" if r.get("all") else ""))
        if r["exit"] in (0, 5):
            g.finding("S2", f"{name} ({text}) survives tests/m9 of {head}")
    g.close()


def one_by_name(name, commit):
    """One copy with every test named as it runs, for a fault whose run ends in a crash and prints no summary (b1)."""
    tree = copy(Path(tempfile.mkdtemp(prefix="g59one_")), name, commit)
    r = subprocess.run([sys.executable, "-m", "pytest", "tests/m9", "-v", "-p", "no:cacheprovider", "--tb=line"], cwd=tree, capture_output=True, text=True,
                       env=os.environ | {"OMP_NUM_THREADS": "1"})
    print(f"fault {name} ({(FAULTS | AGAIN)[name][3]}) in a copy of {commit}, tests/m9, exit code {r.returncode}")
    print((r.stdout + r.stderr[:1500]).replace(str(tree), "TREE"))


if __name__ == "__main__":
    if sys.argv[1:2] == ["one"]:
        one_by_name(*sys.argv[2:4])
        sys.exit()
    if "again-close" in sys.argv:
        again_close()
        sys.exit()
    if sys.argv[1:2] == ["v"]:
        head = sys.argv[2]
        group_v(*{"first": (PRODUCTION, "G59v_first"), "last": (LATEST, "G59v")}.get(head, (head, f"G59v_{head}")), int(sys.argv[3]) if len(sys.argv) > 3 else 2)
        sys.exit()
    if sys.argv[1:2] == ["y"]:
        # group y: 15 faults in the parts of common.py that v and x do not touch (layouts, histories, readings, store), written at 18:02 UTC on 25 December from
        # common.py of 20214ce, before the tests of the next head existed; sealed as group x (gates/records/logs/m9/G59y_list.sha256)
        head, listed = sys.argv[2], Path(sys.argv[3]).read_text()
        print("sha256 of the list", hashlib.sha256(listed.encode()).hexdigest(), flush=True)
        # with names at the end only these are counted: on 54c2970, which adds tests and nothing else to 76d3c58, the three that survived there (gates thread, 19:08 UTC); the
        # twelve others of y, x and v stand from 76d3c58
        only = sys.argv[5].split(",") if len(sys.argv) > 5 else None
        group_v(head, f"G59y_{head}", int(sys.argv[4]) if len(sys.argv) > 4 else 2, {k: tuple(v) for k, v in json.loads(listed).items() if only is None or k in only}, "y")
        sys.exit()
    if sys.argv[1:2] == ["x"]:
        # group x: written on 25 December, 17:24 UTC, after the evidence and the judge of e333931 had been read and before its tests were; the checksum of the list was
        # committed before the count (gates/records/logs/m9/G59x_list.sha256), the list itself with the record, so that the author of the tests had not seen it
        head, listed = sys.argv[2], Path(sys.argv[3]).read_text()
        print("sha256 of the list", hashlib.sha256(listed.encode()).hexdigest(), flush=True)
        # on 20214ce: the same 14 and four new ones, x15 to x18, in the lines that this head adds to common.py; written at about 17:44 UTC, after common.py of 20214ce had
        # been read and before its tests were; sealed in the same way (G59x_20214ce_list.sha256)
        group_v(head, "G59x" if head == "e333931" else f"G59x_{head}", int(sys.argv[4]) if len(sys.argv) > 4 else 2, {k: tuple(v) for k, v in json.loads(listed).items()}, "x")
        sys.exit()
    recount() if "recount" in sys.argv else main(int(sys.argv[1]) if len(sys.argv) > 1 else 4, "again" in sys.argv)
