"""G48c. M8's head joined with main, in a scratch tree that is never pushed (gates thread, 25 December 2026, 18:18 UTC): is the merge safe?
It is no part of the verdict on M8's head.

1. The merge has no conflict; its tree is named by its git object.
2. Every file of the merge is that of M8's head or that of main where only one of them changed it since they parted; files changed by both are listed.
3. The compiled samplers of M5, M7 and M8, built from the merge and from M8's head (and those of M5 and M7 also from main), are byte for byte equal.
4. The whole suite on the merge, one Python: no test fails; every test file of either side is in it.

Run:  python gates/g48c_merge.py M8_HEAD MAIN PYTHON
"""
import re
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

from common import ROOT, Gate


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def unpack(tree, folder):
    subprocess.run(f'git archive {tree} | tar -x -C "{folder}"', shell=True, cwd=ROOT, check=True)
    return folder


def libraries(tree, python):
    with tempfile.TemporaryDirectory(prefix="g48c_") as base:
        unpack(tree, base)
        names = [m for m in ("src.sampler.fast", "src.sampler.fast.open", "src.sampler.fast.front") if Path(base, *m.split(".")).with_suffix(".py").exists()
                 or Path(base, *m.split("."), "__init__.py").exists()]
        subprocess.run([python, "-c", "\n".join(f"from {m} import library as f; f()" for m in names)], cwd=base, check=True)
        return {re.sub(r"-[0-9a-f]+\.so$", "", p.name): sha256(p.read_bytes()).hexdigest()[:12] for p in Path(base).rglob("_build/*.so")}


def main(m8, trunk, python):
    g = Gate("G48c", f"M8's head {m8} joined with main {trunk}, in a scratch tree")
    out = subprocess.run(["git", "merge-tree", "--write-tree", m8, trunk], cwd=ROOT, capture_output=True, text=True)
    tree, base = out.stdout.split()[0], git("merge-base", m8, trunk)
    g.line("1 no conflict", out.returncode == 0, f"tree {tree}; parted at {base[:7]}")
    ours, theirs = (set(git("diff", "--name-only", base, c).splitlines()) for c in (m8, trunk))
    blob = lambda c: {x.split("\t")[1]: x.split()[2] for x in git("ls-tree", "-r", c).splitlines()}                                                   # noqa: E731
    a, b, both = blob(m8), blob(trunk), blob(tree)
    wrong = [f for f in both if f not in ours & theirs and both[f] != (a if f in ours else b).get(f)]
    code = sorted(f for f in theirs if f.startswith(("src/", "scripts/", "tests/")))
    g.line("2 every file is that of one side", not wrong, f"{len(ours)} files changed by M8, {len(theirs)} by main, by both: {sorted(ours & theirs) or 'none'}; of neither side: {wrong or 'none'}; "
           f"main's changes in src, scripts and tests: {', '.join(code)}")
    built = {name: libraries(c, python) for name, c in (("merge", tree), (m8, m8), (trunk, trunk))}
    g.line("3 the same compiled samplers", built["merge"] == built[m8] and len(built[m8]) == 3 and all(built[m8].get(k) == v for k, v in built[trunk].items()), f"{built}")
    with tempfile.TemporaryDirectory(prefix="g48c_suite_") as folder:
        unpack(tree, folder)
        r = subprocess.run([python, "-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider"], cwd=folder, capture_output=True, text=True)
        (ROOT / "gates/records/logs/m8/G48c_suite.log").write_text(r.stdout + r.stderr)
        count = subprocess.run([python, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"], cwd=folder, capture_output=True, text=True).stdout.strip().splitlines()[-1]
    version = subprocess.run([python, "-c", "import sys; print(sys.version.split()[0])"], capture_output=True, text=True).stdout.strip()
    tests = {f for c in (a, b) for f in c if re.match(r"tests/.*test_\w+\.py$", f)}
    g.line("4 the whole suite", r.returncode == 0 and tests <= both.keys(), f"Python {version}: {r.stdout.strip().splitlines()[-1]}; {count}; {len(tests)} test files of both sides, "
           f"missing in the merge: {sorted(tests - both.keys()) or 'none'}")
    return g.close()


if __name__ == "__main__":
    sys.exit(0 if main(*sys.argv[1:4]) else 1)
