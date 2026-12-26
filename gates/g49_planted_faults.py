"""G49. Sixteen planted faults in the front sampler and its run script (gates/protocols/m8.md; the faults were chosen by
the gates thread). Each fault is one edit in a scratch copy of the committed tree. It is caught if
``python -m pytest tests/m8`` fails on the copy. Pass: the copy without a fault passes, and 16 of 16 are caught by the
tests as they stand at the M8 head.

``beside``: the same sixteen against gates/g47_front_sampler.py (reported, not part of the pass line). A fault counts as
seen when that script does not end with 8 passed lines; its line A compares the core with an older tree, so it is read
line by line.

``again``: the same sixteen against the tests of the M8 head 9df7ac1, which added one for the fault that had survived
(record G49b.json; the first count stays in G49.json).

Run:  python gates/g49_planted_faults.py [WORKERS]       tests/m8, record gates/records/G49.json
      python gates/g49_planted_faults.py again [WORKERS] the same with the later tests, record gates/records/G49b.json
      python gates/g49_planted_faults.py beside          the builder's gate, gates/records/logs/G49_beside.json
"""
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

from common import RECORDS, ROOT, Gate

M8_HEAD, LATER_HEAD = "769cff5", "9df7ac1"
KERNEL, FRONT, RUNS = "src/sampler/fast/kernel_front.c", "src/sampler/fast/front.py", "scripts/m8/common.py"
FAULTS = {
    "K1": (KERNEL, "half = after ? -0.5 : 0.5;", "half = after ? 0.5 : 0.5;", "the reverse move reads another place"),
    "K2": (KERNEL, "(double)(before + t) / n", "(double)before / n", "the clock stands still inside a call"),
    "K3": (KERNEL, "(double)(before + t) / n", "(double)t / n", "the clock starts again with every call"),
    "K4": (KERNEL, "floor(s / p->height + 0.5)", "floor(s / p->height)", "one front instead of two mirrors"),
    "K5": (KERNEL, "1.0 + behind / p->ramp", "behind / p->ramp", "profile shifted by one ramp width"),
    "K6": (KERNEL, "if (x >= 1.0) return p->cold;\n    if (x <= 0.0) return p->hot;",
           "if (x >= 1.0) return p->hot;\n    if (x <= 0.0) return p->cold;", "cold and hot exchanged at the clips"),
    "K7": (KERNEL, "time / p->ramp : 1.0", "time / (p->ramp * 2) : 1.0", "uniform cooling half as fast"),
    "K8": (KERNEL, "prob = heat_bath ? 0.5 : 1.0;", "prob = 1.0;", "heat bath always accepts at delta = 0"),
    "K9": (KERNEL, "exp(-b * delta);", "exp(-b * delta / 2);", "Metropolis at twice the temperature"),
    "K10": (KERNEL, "        if (frozen[c]) { counts[29]++; continue; }\n", "", "pinned vertices may flip"),
    "K11": (KERNEL, "d < 10; d += 2", "d < 10; d++", "every edge is looked at from both ends"),
    "F1": (FRONT, "np.array([*self.axis, self.height, *profile[1:]]", "np.array([*self.axis, self.breadth, *profile[1:]]",
           "breadth in place of height in the profile"),
    "F2": (FRONT, "centre = np.abs(self._wrap(np.array(tile_centres(state)) @ normal))",
           "centre = self._wrap(np.array(tile_centres(state)) @ normal)", "the strip pins one side and everything below it"),
    "F3": (FRONT, "target = self._begin + int(", "target = self.attempts + int(", "run_to counts from now, not from the start"),
    "F4": (FRONT, "+ 0.5 * self.axis[e[:, 1]]", "+ 1.0 * self.axis[e[:, 1]]", "a mismatch sits at the end of its edge"),
    "A1": (RUNS, "f.run_to(theta + (j + 0.5) / v, profile)", "f.run_to((j + 0.5) / v, profile)",
           "the control is read one cooling time too early"),
}


def copy(base, name):
    """A copy of the committed tree with one fault (none for ``clean``)."""
    tree = base / name
    data = subprocess.run(["git", "archive", "HEAD", "src", "scripts", "tests", "gates", "docs/m8", "pytest.ini", "requirements.txt"], cwd=ROOT,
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
        r = subprocess.run([sys.executable, "-m", "pytest", "tests/m8", "-q", "-p", "no:cacheprovider"], cwd=tree,
                           capture_output=True, text=True, timeout=3600)
        out = r.stdout
        last = (out.strip().splitlines() or [f"no output; {r.stderr[-200:]}"])[-1]
        failed = sorted(set(re.findall(r"^(?:FAILED|ERROR) tests/m8/(\S+)", out, re.M)))
        return name, {"exit": r.returncode, "last": last, "failed": failed, "seconds": round(time.time() - t0)}
    except subprocess.TimeoutExpired:
        return name, {"exit": None, "last": "did not end within an hour", "failed": [], "seconds": 3600}
    finally:
        shutil.rmtree(tree, ignore_errors=True)


def beside():
    """The builder's gate on every copy, one after another (it uses all cores itself)."""
    out, base = {}, Path(tempfile.mkdtemp(prefix="g49b_"))
    path = RECORDS / "logs" / "G49_beside.json"
    for name in FAULTS:
        tree, t0 = copy(base, name), time.time()
        subprocess.run(["sh", "-c", f'git clone -q "{ROOT}" "{tree}.repo" && mv "{tree}.repo/.git" "{tree}/.git"'], check=True)
        r = subprocess.run([sys.executable, "gates/g47_front_sampler.py"], cwd=tree, capture_output=True, text=True)
        lines = [l for l in r.stdout.splitlines() if l.startswith(("[pass]", "[FAIL]"))]
        out[name] = {"failed_lines": [l[7:120] for l in lines if l.startswith("[FAIL]")], "passed": sum(l.startswith("[pass]") for l in lines),
                     "stderr": r.stderr[-300:], "seconds": round(time.time() - t0)}
        print(name, json.dumps(out[name]), flush=True)
        path.write_text(json.dumps(out, indent=1))
        shutil.rmtree(tree, ignore_errors=True)


def main(workers, gate="G49", head=M8_HEAD):
    g = Gate(gate, "Sixteen planted faults in the front sampler and its run script")
    changed = subprocess.run(["git", "diff", "--name-only", head, "HEAD", "--", "src", "scripts", "tests"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.split()
    if changed:
        raise SystemExit(f"This tree is not that of the M8 head {head}: {changed}")
    base = Path(tempfile.mkdtemp(prefix="g49_"))
    with ThreadPool(workers) as pool:
        results = dict(pool.imap_unordered(with_tests, [(base, n) for n in ("clean", *FAULTS)]))
    clean = results.pop("clean")
    g.line("the copy without a fault passes tests/m8", clean["exit"] == 0, clean["last"])
    for name in FAULTS:
        r = results[name]
        g.line(f"{name} caught: {FAULTS[name][3]}", r["exit"] not in (0, 5), f"{r['last']}; {', '.join(r['failed'][:6])}" + (f" and {len(r['failed']) - 6} more" if len(r["failed"]) > 6 else ""))
        if r["exit"] == 0:
            g.finding("S2", f"{name} ({FAULTS[name][3]}) survives tests/m8")
    g.close()


if __name__ == "__main__":
    if sys.argv[1:2] == ["beside"]:
        beside()
    elif sys.argv[1:2] == ["again"]:
        main(int(sys.argv[2]) if len(sys.argv) > 2 else 4, "G49b", LATER_HEAD)
    else:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
