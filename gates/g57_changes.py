"""G57 E and G67 G: every change of a milestone's pass lines and tests since they were fixed, each with its diff (protocols m8.md and m9.md).
haidar's rule of 25 December: checks and tests must not be weakened. This program judges nothing; it lists, so that nothing is left out.

1. Pass lines: every commit after the protocol commit that touches the exit-test document or the exit test (for M9 also common.py, which holds the ten checks of a run and
   their judge, and the walk model that 4.3 compares with; gates thread, 25 December, 17:41 UTC), with the diff; then the diff from
   the protocol commit to the head.
2. Tests: every commit between the base and the head that touches tests/, against its parent (merges against their first parent). For each test function and
   each helper, constant or fixture of a test file: new, removed, renamed (same body under another name) or changed. Changed and removed ones are
   printed with their diff. Marked: a skip or xfail that was not there, and every line in which a number, a string or a comparison changed.

Run:  python gates/g57_changes.py m8 | m9  HEAD  >  gates/records/logs/<m8|m9>/<G57_E|G67_G>.log
"""
import ast
import difflib
import re
import subprocess
import sys

from common import ROOT

CASES = {"m8": {"protocol": "db804d6", "base": "bf44bc8", "lines": ["docs/m8/exit-test.md", "scripts/m8/exit_test.py"]},
         "m9": {"protocol": "a033aec", "base": "bf44bc8", "lines": ["docs/m9/exit-test.md", "scripts/m9/exit_test.py", "scripts/m9/common.py", "scripts/m9/walk_model.py"]}}
MARKS = re.compile(r"skip|xfail|importorskip", re.I)
VALUE = re.compile(r"\d+(?:\.\d+)?(?:e-?\d+)?|[<>=!]=|[<>]|\"[^\"]*\"|'[^']*'")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def show(commit, path):
    r = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def parts(text):
    """{name: source} of the top-level parts of a test file: functions and classes with their decorators, the rest line by line as one part."""
    if not text:
        return {}
    out, lines, taken = {}, text.splitlines(), set()
    for node in ast.parse(text).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            first = min([node.lineno, *(d.lineno for d in node.decorator_list)])
            out[node.name] = "\n".join(lines[first - 1:node.end_lineno])
            taken |= set(range(first - 1, node.end_lineno))
    out["(rest of the file)"] = "\n".join(x for k, x in enumerate(lines) if k not in taken and x.strip())
    return out


def body(source):
    """The source without its name, to see a renamed test."""
    return re.sub(r"def \w+", "def _", source, count=1)


def diff(old, new, context=1):
    return [x for x in difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=context)][2:]


def values_changed(old, new):
    """Lines of the diff that differ from a removed line in numbers, strings or comparisons only, or hold other values."""
    gone, came = ([x[1:] for x in diff(old, new, 0) if x.startswith(s)] for s in "-+")
    return sorted(set(VALUE.findall("\n".join(gone))) ^ set(VALUE.findall("\n".join(came))))


def main(case, head):
    c, count = CASES[case], dict.fromkeys(("new", "removed", "renamed", "changed", "changed values", "new skip or xfail"), 0)
    head = git("rev-parse", "--short", head).strip()
    print(f"Changes of {case.upper()} from the protocol commit {c['protocol']} (pass lines) and from {c['base']} (tests) to {head}\n")
    print("1. PASS LINES")
    commits = git("log", "--reverse", "--format=%h", f"{c['protocol']}..{head}", "--", *c["lines"]).split()
    for commit in commits:
        print("\n" + git("log", "-1", "--format=== %h %cI %s", commit).strip())
        print(git("show", "--format=", "-U1", commit, "--", *c["lines"]).rstrip())
    print(f"\n{len(commits)} commits. Lines changed in all: " + git("diff", "--shortstat", c["protocol"], head, "--", *c["lines"]).strip())

    print("\n2. TESTS")
    for commit in git("log", "--reverse", "--format=%h", f"{c['base']}..{head}", "--", "tests").split():
        title = "\n" + git("log", "-1", "--format=== %h %cI %s", commit).strip()
        for line in git("diff", "--name-status", "--no-renames", f"{commit}^1", commit, "--", "tests").splitlines():
            kind, path = line.split("\t")
            if not path.endswith(".py"):
                print(title + f"\n  {kind} {path}")
                title = ""
                continue
            old, new = parts(show(f"{commit}^1", path)), parts(show(commit, path))
            notes = []
            for name in new.keys() - old.keys():
                before = [n for n in old.keys() - new.keys() if body(old[n]) == body(new[name])]
                if before:
                    notes.append(f"  RENAMED {before[0]} -> {name}")
                    count["renamed"] += 1
                    old.pop(before[0])
                else:
                    count["new"] += 1
                    skip = MARKS.search(new[name])
                    notes.append(f"  new {name}" + (f"   (holds: {skip.group(0)})" if skip else ""))
            for name in old.keys() - new.keys():
                notes.append(f"  REMOVED {name}\n" + "\n".join("    " + x for x in old[name].splitlines()))
                count["removed"] += 1
            for name in sorted(old.keys() & new.keys()):
                if old[name] == new[name]:
                    continue
                count["changed"] += 1
                other, marks = values_changed(old[name], new[name]), len(MARKS.findall(new[name])) > len(MARKS.findall(old[name]))
                count["changed values"] += bool(other)
                count["new skip or xfail"] += marks
                notes.append(f"  CHANGED {name}" + ("   NEW SKIP OR XFAIL" if marks else "") + (f"   values that differ: {', '.join(other)[:300]}" if other else "")
                             + "\n" + "\n".join("    " + x for x in diff(old[name], new[name])))
            if notes:
                print(f"{title}\n {kind} {path}\n" + "\n".join(sorted(notes, key=lambda x: x.startswith("  new"))))
                title = ""
    print("\n3. COUNT  " + ", ".join(f"{k} {v}" for k, v in count.items()))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
