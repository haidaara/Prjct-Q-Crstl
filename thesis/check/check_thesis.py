"""Checks the text of the thesis against the project's records.

  python thesis/check/check_thesis.py

1. Every number with three or more digits must occur in the records of its chapter (RECORDS),
   or stand in ELSEWHERE with the reason. This finds a mistyped or outdated number. It does not
   prove that the number is used for the right thing: that was read by eye, chapter by chapter.
2. The rows of the result tables must agree with one row of the record they come from.
3. Numbers that follow from a formula or from stored data are computed again.
4. Citations: keys that are missing, and sources that were not read in full.
Exit code 1 if anything in 1 to 3, or a missing key, fails.
"""
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
THESIS = ROOT / "thesis"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_model import fibonacci_cell, make_approximant, worm_energy, worms  # noqa: E402
from scripts.m5.targets import published_specific_heat  # noqa: E402

TAU = (1 + math.sqrt(5)) / 2

# Chapter or appendix -> where its numbers must be found.
GATES = ("gates/protocols/*.md", "gates/records/*.md")
RECORDS = {
    "03": ("docs/m1/*.md", "docs/m3/*.md", "docs/m4/*.md", "docs/m6/*.md", "docs/m7/*.md",
           "docs/theory/*.md"),
    "04": ("docs/m2/*.md", "docs/m5/*.md"),
    "05": ("docs/m3/*.md", "docs/m4/*.md", "docs/m5/*.md", *GATES),
    "06": ("docs/m5/*.md", "scripts/m5/targets.py", "docs/theory/worm-energy.md"),
    "07": ("docs/m6/*.md",),
    "08": ("docs/m7/*.md",),
    "A": ("docs/m3/*.md", "docs/m4/*.md", "docs/m7/*.md", *GATES),
    "B": GATES,
    "D": ("docs/m2/*.md", "docs/m5/*.md", "docs/m7/*.md", *GATES),
}

# Numbers that are not in the records of the chapter, with the reason. "computed" ones are in part 3.
ELSEWHERE = {
    "03": {"0.14590": "computed", "0.05573": "computed", "0.02129": "computed", "0.00813": "computed",
           "0.00311": "computed", "0.00119": "computed", "0.00045": "computed", "0.00017": "computed",
           "9349": "computed", "10.9": "drawing", "2.75": "drawing"},
    "04": {"0.384": "constant of the published fit, 0.3841"},
    "06": {"356": "number of states at energy 4, Table 5.1", "13888": "Table 5.1",
           "0.184": "computed", "0.242": "computed", "0.264": "computed", "0.266": "computed",
           "1.37": "computed", "2.176": "computed", "2.53": "computed", "1042": "computed", "397": "computed",
           "152": "computed", "748": "computed", "484.8": "computed",
           **{x: "Table 6.2, computed" for x in ("30.4 30.6 14.1 13.0 80.1 85.7 37.8 38.5 16.9 15.9 "
                                                 "209.3 230.2 98.8 106.6 44.8 46.2").split()}},
    "A": {},
    "D": {"0.0497": "0.04970 in docs/m5/exit-test.md"},
}

NUMBER = re.compile(r"(?<![\w.])\d+(?:,\d{3})*(?:\.\d+)?(?:\(\d+(?:\.\d+)?\))?")
COMMANDS = re.compile(r"\\(?:cite|cref|Cref|label|ref|includegraphics|input|texttt|url)(?:\[[^]]*\])*\{[^}]*\}")
problems = []


def report(ok, text):
    print(("ok    " if ok else "FAIL  ") + text)
    if not ok:
        problems.append(text)


def plain(text):
    """Thousands without separators, LaTeX or Markdown."""
    text = text.replace("{,}", ",")
    return re.sub(r"(?<=\d)[ \u202f\u00a0,](?=\d{3}(?!\d))", "", text)


def tex(path):
    text = re.sub(r"(?<!\\)%.*", "", path.read_text(encoding="utf-8"))
    return plain(COMMANDS.sub(" ", text))


def sources():
    for path in sorted(THESIS.glob("chapters/*.tex")) + sorted(THESIS.glob("appendices/*.tex")):
        yield path.name.split("-")[0], path


def has(text, number):
    return re.search(r"(?<![\d.])" + re.escape(number) + r"(?!\d)", text) is not None


# ---- 1. numbers
def check_numbers():
    for key, path in sources():
        if key not in RECORDS:
            continue
        record = "\n".join(plain(p.read_text(encoding="utf-8", errors="ignore"))
                           for pattern in RECORDS[key] for p in sorted(ROOT.glob(pattern)))
        found, missing, seen = 0, [], set()
        for match in NUMBER.finditer(tex(path)):
            number = match.group(0)
            base = number.split("(")[0]
            if len(re.sub(r"\D", "", base)) < 3 or number in seen or re.fullmatch(r"(19|20)\d\d", number):
                continue
            seen.add(number)
            # an error bar may be written "a +- b" in a record, so the value alone is enough there
            if has(record, number) or has(record, base) or base in ELSEWHERE.get(key, {}):
                found += 1
            else:
                missing.append(number)
        report(not missing, f"{path.name}: {found} numbers found in the records"
               + (f", missing {missing}" if missing else ""))


# ---- 2. table rows
def cells(row):
    row = re.sub(r"\\(?:midrule|toprule|bottomrule|multicolumn\S*)", "", row).replace("\\\\", "")
    return [c.strip().replace("$", "") for c in row.split("&")]


def table(name, label):
    text = plain((THESIS / name).read_text(encoding="utf-8"))
    start = text.index("\\label{" + label + "}")
    body = text[text.index("\\midrule", start) + 8:text.index("\\bottomrule", start)]
    return [cells(r) for r in body.split("\\\\") if "&" in r]


def record_rows(name):
    text = plain((ROOT / name).read_text(encoding="utf-8"))
    return [[c.strip().strip("*") for c in line.strip().strip("|").split("|")]
            for line in text.splitlines() if line.startswith("|")]


def check_rows(title, rows, record, pick):
    """Each thesis row must equal the picked columns of one record row."""
    record = [pick(r) for r in record_rows(record) if len(r) > 6]
    bad = [r for r in rows if r not in record]
    report(not bad and len(rows) > 0, f"{title}: {len(rows) - len(bad)} of {len(rows)} rows equal the record"
           + (f", not {bad}" if bad else ""))


def check_tables():
    rows = table("chapters/07-annealing.tex", "tab:traps")
    check_rows("Table 7.1 (quench)", rows, "docs/m6/exit-test.md",
               lambda r: r[:3] + [r[3].replace("0.000 [0.000,", "0 [0,")] + [r[5]])
    rows = table("chapters/08-obstacles.tex", "tab:obstacles")
    names = {"clean cell, 1364 tiles": "no obstacle"}
    check_rows("Table 8.1 (cooling with obstacles)", rows, "docs/m7/exit-test.md",
               lambda r: [names.get(r[0], r[0])] + r[3:8])


# ---- 3. computed numbers
def near(name, written, value, digits):
    report(abs(round(value, digits) - written) < 0.5 * 10 ** -digits, f"{name}: {written} (computed {value:.6f})")


def check_computed():
    strains = {2: 0.14590, 3: 0.05573, 4: 0.02129, 5: 0.00813, 6: 0.00311, 7: 0.00119, 8: 0.00045, 9: 0.00017}
    for k, written in strains.items():
        near(f"strain of cell k = {k}", written, TAU ** (-2 * k), 5)
    fib = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55]
    tiles = [4 * fib[k] ** 2 + 6 * fib[k] * fib[k - 1] + fib[k - 1] ** 2 for k in range(2, 10)]
    report(tiles == [11, 29, 76, 199, 521, 1364, 3571, 9349], f"tiles of the cells: {tiles}")
    near("ideal width", 0.8354, (2 + math.cos(math.radians(72))) / 6 * (1 + TAU ** 4) / (1 + TAU ** 2), 4)

    levels = dict(zip(range(2, 22, 2), (32, 356, 1478, 3038, 3706, 2916, 1626, 618, 110, 8)))
    report(sum(levels.values()) == 13888, "Table 5.1 adds up to 13888")
    for beta, written in ((0.5, 6.561196), (1, 4.248673), (2, 2.387839)):
        z = sum(g * math.exp(-beta * e) for e, g in levels.items())
        near(f"mean energy, 29 tiles, beta {beta}", written,
             sum(g * e * math.exp(-beta * e) for e, g in levels.items()) / z, 6)
    near("entropy between the two ends, 29 tiles", 0.20942, math.log(13888 / 32) / 29, 5)
    near("K from the slope 0.2079", 0.766, 1 / (2 * math.pi * 0.2079), 3)

    rows = {r["beta"]: r["e_cells"] for r in
            json.loads((ROOT / "docs/m5/logs/exit_test.json").read_text())["part5"]["rows"]}
    for n, written in (("76", 0.184), ("199", 0.242), ("521", 0.264), ("1364", 0.266), ("3571", 0.266)):
        near(f"specific heat at beta 2 from the energies, {n} tiles", written,
             -4 * (rows[2.25][n][0] - rows[1.75][n][0]) / 0.5, 3)
    peak = max(range(1001, 4000), key=lambda i: published_specific_heat(i / 1000)) / 1000
    near("beta at the maximum of the published specific heat", 1.91, peak, 2)
    near("published maximum", 0.268, published_specific_heat(peak), 3)


def check_worms():
    """Section 6.2: worm counts, the sum over levels, and Table 6.2 against the stored energies."""
    fib = [0, 1]
    while len(fib) < 40:
        fib.append(fib[-1] + fib[-2])
    count = {k: worms(make_approximant(*fibonacci_cell(k))) for k in (5, 7, 8, 9)}
    report([count[9][h] for h in (1, 3, 6)] == [1042, 397, 152], f"worms of the 9349-tile cell: {count[9]}")
    levels = {fib[k + 3] - 2 for k in range(1, 9)}
    report(levels == {1, 3, 6, 11, 19, 32, 53, 87} and levels <= set(count[9]), "worm lengths F_(k+3) - 2")
    near("worms, limit of low temperature, 199 tiles", 748, sum(n * h * (h + 1) for h, n in count[5].items()), 0)
    record = json.loads((ROOT / "gates/records/G32.json").read_text())
    levels = record["counts"]["199 up to 6"]["levels"]
    near("the same from counted states", 484.8, 2 * levels["4"] / levels["2"], 1)
    slope = 2 * TAU ** 2 / (5 * math.log(TAU))
    near("slope of the worm sum", 2.176, slope, 3)
    near("constant A", 1.37, TAU ** 4 / 5, 2)
    beta = 8
    total = sum(2 * TAU ** (-2 * k - 4) * worm_energy(fib[k + 3] - 2, beta) for k in range(1, 36))
    near("constant of the worm sum", -2.53, total * math.exp(2 * beta) - slope * beta, 2)

    energy = {r["beta"]: r["e_cells"] for r in
              json.loads((ROOT / "docs/m5/logs/exit_test.json").read_text())["part5"]["rows"]}
    largest = {2.5: 0.024842, 3.0: 0.011618, 3.5: 0.005159}            # docs/m5/addendum-9349.md
    for row in table("chapters/06-equilibrium.tex", "tab:worms"):
        n, values = int(row[0]), [float(c) for c in row[1:]]
        cell = count[{1364: 7, 3571: 8, 9349: 9}[n]]
        expected = []
        for beta in (2.5, 3.0, 3.5):
            theory = sum(m * worm_energy(h, beta) for h, m in cell.items())
            runs = n * (largest[beta] if n == 9349 else energy[beta][str(n)][0]) - 2
            expected += [round(theory, 1), round(runs, 1), round(theory / runs, 2)]
        report(values == expected, f"Table 6.2, {n} tiles" + ("" if values == expected else f": {values}, computed {expected}"))


# ---- 4. citations
def check_citations():
    bib = (THESIS / "references.bib").read_text(encoding="utf-8")
    entries = {m.group(1): m.group(0) for m in re.finditer(r"@\w+\{(\w+),.*", bib)}
    cited = {}
    for path in sorted(THESIS.glob("*/*.tex")):
        for m in re.finditer(r"\\cite(?:\[[^]]*\])*\{([^}]*)\}", path.read_text(encoding="utf-8")):
            for key in m.group(1).split(","):
                cited.setdefault(key.strip(), set()).add(path.stem)
    missing = sorted(set(cited) - set(entries))
    report(not missing, f"{len(cited)} sources cited, all in references.bib" if not missing else f"no entry: {missing}")
    for key in sorted(cited):
        if key in entries and "keywords={read}" not in entries[key]:
            state = re.search(r"keywords=\{(\w+)\}", entries[key])
            print(f"note  {key} is '{state.group(1) if state else 'unmarked'}', cited in {', '.join(sorted(cited[key]))}")
    unused = sorted(set(entries) - set(cited))
    if unused:
        print(f"note  in references.bib but not cited: {', '.join(unused)}")


if __name__ == "__main__":
    check_numbers()
    check_tables()
    check_computed()
    check_worms()
    check_citations()
    print(f"\n{len(problems)} problem(s)")
    sys.exit(1 if problems else 0)
