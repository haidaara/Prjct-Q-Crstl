"""G57 A to F and G67 A to H: records and sources of M8 and M9 (gates/protocols/m8.md, m9.md). The program reads and lists; where a line needs a reader
(what a source says, whether a change weakens a line) it prints what the reader needs and leaves the line unjudged for the gates thread.

Record: Section 3 and later of docs/<m>/exit-test.md, and docs/<m>/M<k>-result-summary.md if it exists.
A  Every number of the record (rule of G40: a decimal, or three digits and more, no year, date, hash, section, figure or equation number) is looked for in
   the logs of docs/<m>/logs: as it stands, or as a number of a JSON log that rounds to it (also as a percentage). The record is not a log of itself.
   A number found by neither is printed with its sentence and fails the line; there is no list of exceptions.
   Changed after a trial by the M8 thread on its draft (ba8f6cf), on the word of the gates thread, 25 December, 14:52 UTC: numbers are compared without
   thousands separators on both sides, as a general rule. With the first rule 372 of 377 numbers were found there ("3,320" four times against "3320" in
   the logs, "13,888" once). Since 17:52 UTC both forms are lines of the
   record, the first as failed as first written (gates thread, 17:48). A number of an earlier milestone may also stand in another committed log (.log, .json, .csv under a
   folder logs) if the paragraph of the number names that file; the file is printed. Beside, not judged: numbers found only as a part of a longer number.
   M9 (gates thread, 25 December, 22:04 UTC): also docs/m9/lesson.md and Section 9 on of the note. A number that stands only in the logs of scripts/m9/after_the_fact.py (looked at after the exit test
   had been read) must stand under the word "afterwards" of its paragraph, or it fails a line of its own. After the first count on 901c626 (22:07) the second form leaves out the number that opens a
   heading ("### 3.10"), which is a section number; the first form still counts it.
   Second count, on 7d7a73e (gates thread, 23:24 and 23:26 UTC): the logs of beside_wang.py and dead_doors.py, written after the exit test too, are treated as those of
   after_the_fact.py, which is stricter; a section whose first sentence says "Everything in this section was looked at afterwards" (3.11) carries the word for all its paragraphs.
   After the first run of this count (23:31 UTC) an amended form of the "afterwards" line was added beside the first, and the amended form of the trace leaves out volume and page of a
   journal citation and reads 83.40 in a named log as 83.4. The first forms stay lines of the record.
B  (M8) / E (M9)  One unit of density through note, protocol and record: every "per 1,000 ..." is printed; one wording passes. For M9 also the words
   "unpaired" and "forced" with the sentence that defines them.
B  (M9)  No compiled file in git, and git ignores scripts/m9/_build.
C  (M8) / D (M9)  Every source marked as an extract, an abstract or read in part in the note's table is looked for by name in the record. None may stand there.
C  (M8)  Zurek and Dorner 2008 nowhere in docs/m8.
C  (M9)  The record names the Independent review and the References thread's note 25 where it calls the lemma new.
D  (M8)  Every file that docs/m8 names exists in the tree.
F  (M9)  The record names 2.3, 3.1 and 6.1 (band set or moved with pilot numbers), and 5.1, 7.1 (moved after the dry run).
E, F (M8) / G, H (M9)  The lists of g57_changes.py and the tables gates/records/G57_F.md, G67_H.md: named here, judged by the gates thread.

Run:  python gates/g57_records.py m8|m9          (writes gates/records/G57.json or G67.json)
"""
import re
import subprocess
import sys

from common import ROOT, Gate
from g03_claim_map import milestone_logs
from g40_trace_numbers import tokens, traced

NOTE = {"m8": "docs/m8/research-note.md", "m9": "docs/m9/research-note.md"}
PARTLY = re.compile(r"\b(extracts?|abstract|in part|first part)\b")
LATE = ("after_the_fact", "beside_wang", "dead_doors")           # logs of what was looked at after the exit test of M9 had been read
CITED = re.compile(r"Phys\. Rev\. (?:Lett|[A-E])\. \d+, \d+ \(\d{4}\)")
SEPARATOR = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")


# lines that need a reader: what the gates thread has decided, in its own protocol file
JUDGED = {"C the formula of del Campo and Zurek, the relation of Joseph and Elser": "judged by the gates thread, m8.md (15:47 UTC, head 97526c8): holds; brain-map/27, Section 1",
          "E nothing was weakened": "judged by the gates thread, m8.md (15:47 UTC, head 97526c8): holds, and stands on 7f887d7 (16:03 UTC), baac84c (17:23) and fa0ac03 (17:29; docs and programs no gate runs); logs/m8/G57_changes.log read whole",
          "F amendments of the protocol": "judged by the gates thread, m8.md, 18:20 UTC: holds; G57_F.md, 31 rows, read row by row"}


def judged(gate, name, waits):
    gate.line(name, True, JUDGED[name]) if name in JUDGED else gate.unjudged(name, waits)


def read(path):
    return (ROOT / path).read_text()


def record(m):
    """[(file, text)]: what the milestone states as its result."""
    text, summary = read(f"docs/{m}/exit-test.md"), ROOT / "docs" / m / f"M{m[1:]}-result-summary.md"
    start = re.search(r"^## 3\b", text, re.M)
    parts = [("exit-test.md, Section 3 on", text[start.start():])] if start else []
    parts += [(summary.name, summary.read_text())] if summary.exists() else []
    if m == "m9":
        note = read(NOTE[m])
        late = re.search(r"^## 9\b", note, re.M)
        parts += [("lesson.md", read("docs/m9/lesson.md"))] * (ROOT / "docs/m9/lesson.md").exists() + ([("research-note.md, Section 9 on", note[late.start():])] if late else [])
    return parts


def afterwards(g, parts):
    """The numbers that only the logs of what was looked at after the exit test carry, and whether their paragraph (or the first sentence of their section) says so."""
    from pathlib import Path

    def late(p):
        return p.name.startswith(LATE)
    keep, kept = Path.rglob, {}
    for part in ("with", "without"):
        Path.rglob = (lambda self, pattern: [p for p in keep(self, pattern) if not late(p)]) if part == "without" else keep
        try:
            logs, values = milestone_logs("m9", include_record=False)
            kept[part] = logs, [abs(v) for v in values]                                      # the record's numbers come without their sign
        finally:
            Path.rglob = keep
    bad, first, count = [], [], 0
    for name, text in parts:
        flat = text.replace("\n", " ")
        heads = {f"{x.group(1)} {x.group(2)}" for x in re.finditer(r"^#+ (\d+\.\d+) (\S+)", text, re.M)}
        for tok, context in tokens(text):
            bare = SEPARATOR.sub("", tok)
            if traced(bare, SEPARATOR.sub("", kept["without"][0]), kept["without"][1]) or not traced(bare, SEPARATOR.sub("", kept["with"][0]), kept["with"][1]):
                continue
            at = flat.index(context) + context.index(tok)
            start = max(text.rfind(x, 0, at) for x in ("\n* ", "\n#", "\n1. ", "\n2. ", "\n3. "))
            head = text[max(text.rfind("\n## ", 0, at), text.rfind("\n### ", 0, at), 0):at]
            whole = re.match(r"\s*#+ [^\n]*\n+\*?Everything in this section was looked at afterwards", head)
            marked, count = bool(whole) or "afterwards" in text[max(start, 0):at].lower(), count + 1
            other = next((x for x in (("number of a heading" if any(f"# {h}" in context for h in heads if h.startswith(tok + " ")) else None), elsewhere(bare, text, context),
                                      "the word stands later in the sentence" if "afterwards" in sentence(text, at).lower() else None) if x), None)
            print(f"A. only in {', '.join(LATE)}: {tok} in {name}, {'marked' if marked else other or 'NOT MARKED'}: {context}")
            first += [] if marked else [f"{tok} ({name})"]
            bad += [] if marked or other else [f"{tok} ({name})"]
    what = f"{count} numbers stand only in the logs {', '.join(LATE)}; without the word: "
    g.line("A as first coded: numbers looked at after the exit test had been read stand under the word afterwards", not first, what + (", ".join(first) or "none"))
    g.line("A as amended: the word before the number or later in its sentence; no heading numbers, none that a log named there carries", not bad, what + (", ".join(bad) or "none"))


def sentence(text, at):
    a, b = max(text.rfind(". ", 0, at), text.rfind("\n\n", 0, at), text.rfind("\n|", 0, at), text.rfind("\n* ", 0, at)), re.search(r"\.\s|\n\n|\n\||\n\* ", text[at:])
    return " ".join(text[a + 1:at + b.start() + 1 if b else len(text)].split())


def elsewhere(bare, text, context):
    """The number as a whole number in a committed log that its paragraph names; 83.40 in the log is 83.4."""
    at = text.replace("\n", " ").index(context)
    a, b = max(text.rfind("\n\n", 0, at), text.rfind("\n* ", 0, at + 60)), re.compile(r"\n\n|\n\* ").search(text, at + 60)
    for path in re.findall(r"`([\w./-]+/logs/[\w./-]+\.(?:log|json|csv))`", text[max(a, 0):b.start() if b else len(text)]):
        plain = SEPARATOR.sub("", read(path)) if (ROOT / path).exists() else ""
        if re.search(rf"(?<![\d.]){re.escape(bare)}(?!\d|\.\d)", plain):
            return f"in {path}, named there"
        for x in re.findall(rf"(?<![\d.]){re.escape(bare)}0+(?!\d|\.\d)", plain) if "." in bare else []:
            return f"as {x} in {path}, named there"
    return None


def numbers(g, m, parts):
    logs, values = milestone_logs(m, include_record=False)
    plain = SEPARATOR.sub("", logs)
    written = {float(x) for x in re.findall(r"(?<![\w.])\d+(?:\.\d+)?", plain)}
    print(f"A. logs of docs/{m}/logs: {len(logs):,} characters, {len(values):,} numbers in JSON files")
    count, first, missing, inside = 0, [], [], []                 # first: the numbers that the first rule does not find
    for name, text in parts:
        heads = {f"{x.group(1)} {x.group(2)}" for x in re.finditer(r"^#+ (\d+\.\d+) (\S+)", text, re.M)}
        for tok, context in tokens(text):
            count += 1
            bare = SEPARATOR.sub("", tok)
            first += [] if traced(tok, logs, values) else [tok]
            if any(f"# {h}" in context for h in heads if h.startswith(tok + " ")):
                print(f"   {name[:12]}  {tok:>12s}  number of a heading")
                continue
            if any(tok in x.group(0) and x.group(0) in context for x in CITED.finditer(context)):
                print(f"   {name[:12]}  {tok:>12s}  volume or page of a citation: {CITED.search(context).group(0)}")
                continue
            how = traced(bare, plain, values) or elsewhere(bare, text, context)
            if how == "verbatim in a log" and not re.search(rf"(?<![\d.]){re.escape(bare)}(?!\d|\.\d)", plain):
                decimals = len(bare.split(".")[1]) if "." in bare else 0
                longer = next((x for x in sorted(written) if round(x, decimals) == float(bare)), None)
                how = f"rounds from {longer!r} in a log" if longer is not None else traced(bare, "", values) or "ONLY A PART OF A LONGER NUMBER"
                inside += [tok] if how.startswith("ONLY") else []
            print(f"   {name[:12]}  {tok:>12s}  {how or 'NOT FOUND: ' + context}" + (f": {context}" if how and how.startswith("ONLY") else ""))
            missing += [] if how else [tok]
    g.line("A as first written: every number of the record stands in a log, digit for digit", bool(parts) and not first,
           f"{count - len(first)} of {count} numbers in {', '.join(n for n, _ in parts)}; not found: {', '.join(first) or 'none'}")
    g.line("A as amended after a trial on the draft: without thousands separators, or in a committed log named by the paragraph", bool(parts) and not missing,
           f"{count - len(missing)} of {count}; found in no log: {', '.join(missing) or 'none'}; beside: only a part of a longer number {', '.join(inside) or 'none'}")


def units(g, m, parts, name):
    texts = [("note", read(NOTE[m])), ("protocol", read(f"docs/{m}/exit-test.md").split("\n## 3")[0]), *parts]
    found = {}
    for where, text in texts:
        for x in re.finditer(r"per\s+(?:1,?000|100|thousand)\s+(?:square\s+edge\s+lengths?|\w+)", text):
            found.setdefault(" ".join(x.group(0).split()), []).append((where, sentence(text, x.start())))
    for unit, places in found.items():
        print(f"{name}. '{unit}': {len(places)} times")
        for where, s in places:
            print(f"     {where}: {s[:200]}")
    g.line(f"{name} one unit for the density", len(found) == 1 and bool(parts), "; ".join(f"'{u}' in {', '.join(sorted({w for w, _ in p}))}" for u, p in found.items()) or "no unit found")


def extracts(g, m, parts, name):
    """Sources the note marks as not read in full: the first name of each row, looked for in the record."""
    rows = [r for r in read(NOTE[m]).splitlines() if PARTLY.search(r) and (r.startswith("|") or re.search(r"\b(19|20)\d\d\b", r))]
    names = sorted(({w for r in rows for w in re.findall(r"\b(?:del )?[A-ZÖÄÜ][a-zöäüéáñ]{2,}(?:-[A-Z][a-zí]+)?\b", re.split(r"\||arXiv|cond-mat", r.strip("| "))[0])}
                   - {"This", "Before", "When", "Growth", "Nature", "Communications", "Physics", "Abstract", "With", "There", "The", "For", "And"})
                   | ({"Schmiedeberg", "Frachebourg", "Han", "Zhou"} if m == "m9" else set()))          # those the protocol names
    hits = [(w, where, sentence(text, x.start())) for where, text in parts for w in names for x in re.finditer(rf"\b{re.escape(w)}\b", text)]
    print(f"{name}. rows of the note marked as read in part:")
    for r in rows:
        print("     " + r[:220])
    for w, where, s in hits:
        print(f"     {w} in {where}: {s[:300]}")
    g.line(f"{name} no source read in part carries a statement of the record", bool(parts) and not hits, f"{len(rows)} rows, names looked for: {', '.join(names)}; in the record: {', '.join(sorted({w for w, _, _ in hits})) or 'none'}")


def files_named(g, m):
    named = {(p.name, x) for p in (ROOT / "docs" / m).glob("*.md") for x in re.findall(r"`((?:docs|src|scripts|tests|gates)/[\w./-]+?)`", p.read_text())}
    gone = sorted(x for x in named if not (ROOT / x[1]).exists())
    for where, x in gone:
        print(f"D. {where} names {x}: not in the tree")
    g.line("D every file named by docs/m8 is in the tree", not gone, f"{len(named)} names; missing: {', '.join(x for _, x in gone) or 'none'}")


def named(g, parts, name, what, words):
    out = {}
    for w in words:
        out[w] = [(where, sentence(text, x.start())) for where, text in parts for x in re.finditer(w, text)]
        for where, s in out[w]:
            print(f"{name}. '{w}' in {where}: {s[:400]}")
    g.line(f"{name} {what}", all(out.values()), "; ".join(f"'{w}' {len(x)} times" for w, x in out.items()) + "; what the sentences say is read by the gates thread")


def main(m):
    last = subprocess.run(["git", "log", "-1", "--no-merges", "--format=%h", "--", f"docs/{m}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    g, parts = Gate({"m8": "G57", "m9": "G67"}[m], f"Records and sources of M{m[1:]}, last commit of docs/{m}: {last}"), record(m)
    if not parts:
        print("no Section 3 and no summary yet: the lines on the record fail for want of a record")
    numbers(g, m, parts)
    if m == "m9":
        afterwards(g, parts)
    if m == "m8":
        units(g, m, parts, "B")
        extracts(g, m, parts, "C")
        dorner = [p.name for p in (ROOT / "docs/m8").glob("*.md") if "Dorner" in p.read_text()]
        g.line("C Zurek and Dorner 2008 is not cited", not dorner, f"named in: {', '.join(dorner) or 'no file of docs/m8'}")
        judged(g, "C the formula of del Campo and Zurek, the relation of Joseph and Elser", "confirmed on the page by the References thread; its note is to be named by the gates thread")
        files_named(g, m)
        judged(g, "E nothing was weakened", "read by the gates thread from logs/m8/G57_changes.log")
        judged(g, "F amendments of the protocol", "read by the gates thread from G57_F.md")
    else:
        tree = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True, cwd=ROOT).stdout.split("\n")
        built = [x for x in tree if re.search(r"\.(so|dll|dylib|pyd|o|obj|pyc)$", x) or "/_build/" in x]
        ignored = subprocess.run(["git", "check-ignore", "scripts/m9/_build/x.so"], capture_output=True, text=True, cwd=ROOT).returncode == 0
        g.line("B no compiled file in git", not built and ignored, f"compiled files: {', '.join(built) or 'none'}; scripts/m9/_build ignored: {ignored}")
        named(g, parts, "C", "the lemma's newness rests on named checks", ["Independent review", r"note 25"])
        extracts(g, m, parts, "D")
        units(g, m, parts, "E")
        named(g, parts, "E", "one word for each class", ["unpaired", "forced"])
        named(g, parts, "F", "bands set with pilot numbers are named", [r"\b2\.3\b", r"\b3\.1\b", r"\b6\.1\b", r"\b5\.1\b", r"\b7\.1\b"])
        judged(g, "G nothing was weakened", "read by the gates thread from logs/m9/G67_changes.log")
        judged(g, "H amendments of the protocol", "read by the gates thread from G67_H.md")
    g.close()


if __name__ == "__main__":
    main(sys.argv[1])
