"""G59. Twenty-eight planted faults in M9's sampler, arrival map, floor, walk model and run script (gates/protocols/m9.md;
the faults were chosen by the gates thread). Each fault is one edit in a scratch copy of the committed tree; it is caught
if ``python -m pytest tests/m9`` fails there. Pass: the copy without a fault passes and 28 of 28 are caught by the tests as they
stand at the M9 head named below. The line was written for baf1549; the run is on e3f3d49, which differs from it by a comment and by new
tests, so the count for baf1549 (the gate) takes only the failing tests that stand word for word in baf1549.

Second count (record G59b, "again"): on the head on which production runs, with e1 at its new place and one more fault, d5. M9 wrote
tests of the walk model and the run script after it had seen the list, so this count is no blind test of w1 to w3 and e1 to e3.

The run of the first count was made by the version of this program that counted every failing test (record logs/m9/G59_on_e3f3d49.json); ``recount``
makes the record of the gate, G59.json, from it: a fault is caught if one of the failing tests it names stands word for word in baf1549.

Run:  python gates/g59_planted_faults.py [WORKERS] [again]  |  recount
"""
import ast
import json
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


def copy(base, name):
    tree = base / name
    data = subprocess.run(["git", "archive", "HEAD", "src", "scripts", "tests", "pytest.ini", "requirements.txt"], cwd=ROOT,
                          capture_output=True, check=True).stdout
    with tarfile.open(fileobj=BytesIO(data)) as tar:
        tar.extractall(tree, filter="data")
    if name in FAULTS:
        file, old, new, _ = FAULTS[name]
        path = tree / file
        text = path.read_text()
        if text.count(old) != 1:
            raise SystemExit(f"{name}: the place of the fault is found {text.count(old)} times in {file}.")
        path.write_text(text.replace(old, new))
    return tree


def with_tests(job):
    base, name = job
    tree, t0 = copy(base, name), time.time()
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "tests/m9", "-q", "-p", "no:cacheprovider"], cwd=tree,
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
        for name, r in pool.imap_unordered(with_tests, [(base, n) for n in ("clean", *FAULTS)]):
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


if __name__ == "__main__":
    recount() if "recount" in sys.argv else main(int(sys.argv[1]) if len(sys.argv) > 1 else 4, "again" in sys.argv)
