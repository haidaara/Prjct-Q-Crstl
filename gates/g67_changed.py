"""G67 G, asked by the gates thread, 25 December, 23:24 UTC: every sentence of Sections 3 to 3.10 of docs/m9/exit-test.md that differs between two heads of M9's record,
with the numbers that went and the numbers that came, and every verdict of both heads side by side. The program lists; it judges only one thing: whether a verdict changed.

A unit is a sentence, a heading or a row of a table. Units of the older head that are not in the newer one are set beside the most similar new unit of the same section.
A number is any digit group (1,440; 0.93; 6), numbers of sections, lines and files included. A number that went is called "more digits" if a number that came in the
same section rounds to it, else CHANGED if the unit has a successor, else "with its sentence".
A verdict is a bold phrase or a row of the tables of 3.5, 3.8 and 3.9 that names a line (2.3) or a prediction (P1) and says pass, fail or hold, and the count "63 of 63".

Since the count on d57bdb5 (gates thread, 23:40 UTC) it also prints which files differ, and lists Sections 3.11 and 4, the summary, the lesson and the note in the same way.
They are listed, not counted: the counts at the end are of Sections 3 to 3.10.

Run:  python gates/g67_changed.py 901c626 7d7a73e > gates/records/logs/m9/G67_record_changes_901c626_7d7a73e.log
      python gates/g67_changed.py 7d7a73e d57bdb5 > gates/records/logs/m9/G67_record_changes_7d7a73e_d57bdb5.log
"""
import difflib
import re
import subprocess
import sys
from collections import Counter

from common import ROOT

NUMBER = re.compile(r"(?<![\w.])\d{1,3}(?:,\d{3})+(?!\d)|(?<![\w.])\d+(?:\.\d+)*(?![\w])")
VERDICT = re.compile(r"\*\*[^*]*\b(?:pass|passes|fail|fails|failed|holds?)\b[^*]*\*\*|\d+ of \d+ lines|by the present rule[^.]*fails[^.]*|^\| P\d.*", re.I | re.M)


OTHERS = ("M9-result-summary.md", "lesson.md", "research-note.md")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def sections(commit):
    text = git("show", f"{commit}:docs/m9/exit-test.md")
    text = text[re.search(r"^## 3\b", text, re.M).start():]
    parts = re.split(r"(?m)^(?=### 3\.|## 4)", text)
    return {(re.match(r"### (3\.\d+)|## (4)", p) or [None, "3", None])[1] or "4": p for p in parts} | {name: git("show", f"{commit}:docs/m9/{name}") for name in OTHERS}


def beside(name):
    return name in ("3.11", "4", *OTHERS)


def units(text):
    out = []
    for block in re.split(r"\n\s*\n|\n(?=[*#|]|\d\. )", text):
        flat = " ".join(block.split())
        out += [flat] if flat.startswith(("|", "#")) else [s for s in re.split(r"(?<=[.:?])\s+(?=[A-Z*`(])", flat) if s]
    return out


def show(numbers):
    return ", ".join(numbers) or "none"


def main(a, b):
    old, new = sections(a), sections(b)
    print(f"Sections 3 to 3.10 of docs/m9/exit-test.md, {a} against {b}\n")
    print("Files that differ:\n" + git("diff", "--stat", a, b))
    print("Sections 1 and 2 of the exit test equal:", *(git("show", f"{a}:docs/m9/exit-test.md").split("\n## 3")[0] == git("show", f"{b}:docs/m9/exit-test.md").split("\n## 3")[0],), "\n")
    total, changed = Counter(), []
    for name in new:
        u, v = units(old.get(name, "")), units(new[name])
        gone, came = [x for x in u if x not in v], [x for x in v if x not in u]
        total += Counter() if beside(name) else Counter(gone=len(gone), came=len(came), same=len(u) - len(gone))
        nu, nv = (Counter(n for x in part for n in NUMBER.findall(x)) for part in (u, v))
        lost, won = nu - nv, nv - nu
        print(f"{'=' * 20} {name}: {len(u)} units before, {len(v)} now; {len(gone)} went, {len(came)} came")
        print(f"numbers fewer: {show(sorted(lost.elements()))}\nnumbers more:  {show(sorted(won.elements()))}")
        left = list(came)
        for x in gone:
            near = max(left, key=lambda y: difflib.SequenceMatcher(None, x, y).ratio(), default=None)
            alike = difflib.SequenceMatcher(None, x, near).ratio() if near else 0
            print(f"\n- {x}")
            if alike > 0.5:
                left.remove(near)
                print(f"+ {near}")
            else:
                print("  (no successor in this section)")
            for n in (Counter(NUMBER.findall(x)) - Counter(NUMBER.findall(near if alike > 0.5 else ""))):
                if n not in lost:
                    print(f"    {n}: still in the section")
                    continue
                d = len(n.split(".")[1]) if n.count(".") == 1 else None
                finer = [m for m in won if d is not None and m.count(".") == 1 and len(m.split(".")[1]) > d and abs(float(m) - float(n)) <= 0.5 * 10 ** -d + 1e-12]
                kind = f"more digits: {', '.join(finer)}" if finer else "CHANGED, see the line above" if alike > 0.5 else "went with its sentence"
                changed += [] if beside(name) else [(name, n, kind)]
                print(f"    {n}: {kind}")
        for y in left:
            print(f"\n+ {y}")
        print()
    print(f"{'=' * 20} VERDICTS")
    same = True
    for name in [n for n in new if not beside(n)]:
        p, q = ([" ".join(m.group(0).split()) for m in VERDICT.finditer(" \n".join(units(part.get(name, ""))))] for part in (old, new))
        for x in p:
            print(f"  {name}  {'=' if x in q else '-'} {x[:240]}")
        for y in q:
            if y not in p:
                print(f"  {name}  + {y[:240]}")
        same &= p == q
    print(f"\nCOUNT, Sections 3 to 3.10, units: {total['same']} the same, {total['gone']} went, {total['came']} came")
    print("Numbers that went:")
    print("  none") if not changed else None
    for name, n, kind in changed:
        print(f"  {name}  {n}: {kind}")
    print(f"Verdicts word for word the same: {same}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
