"""G67 D for Section 3.11 of M9's record, asked by the gates thread, 25 December, 23:24 UTC: every statement about Wang et al. (Phys. Rev. Lett. 135, 166203 (2025))
with the page or figure the record names, set beside the paper itself and beside the References thread's notes 13 and 28.

The paper is not in the repository (copyright); its folder is an argument, and the SHA-256 of both files is printed. For each statement: the record's words, a short
passage of the paper that must stand on the page named (checked on the text of that page, hyphens and line ends taken out), the sentence of note 13 or 28 (checked in the
file), and where the record gives a number read off a figure, the number read here from the picture itself: the tick marks give the scale, the colour gives the curve.
The program judges two things: whether the passages stand where the record says, and whether a value read off here agrees with the record's to 0.002.
What the passages say, and whether the record's words say the same, is read by the gates thread. "REMARK" is the runner's reading.

Added for the count on d57bdb5 (gates thread, 23:40 UTC): the sentences of rows 4 and 5 and those of 3.2 on the Independent review are printed whole, and what 3.2 says of
the review is counted from the table of its report: how many walls, how many of them drawn, for how many not every listed tiling was checked.

Run:  python gates/g67_wang.py /mnt/project-files/papers /mnt/project-files/brain-map /mnt/project-files/independent-review > gates/records/logs/m9/G67_wang.log
"""
import hashlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from common import ROOT, Gate

LETTER, SUPPLEMENT = "Wang_2025_PRL_135_166203.pdf", "Wang_2025_PRL_135_166203_SI.pdf"
# (statement of 3.11 as a passage of the record, [(file, page, passage)], [(note, passage)], remark)
ROWS = [
    ("The front of the crystal has a groove behind the pore; it closes and the front becomes convex again, so no grain boundary is left",
     [("L", 2, "fully convex as solidification proceeds, without any long-lasting grooves [Fig. 1(b)]"), ("L", 2, "is a single grain free of internal boundaries"),
      ("L", 3, "noting the formation of a deep, V-shaped groove along the coalescence axis and its gradual disappearance over time (Fig. S6"),
      ("S", 8, "Fig. S6 shows the evolution of the solid-liquid interface")],
     [("13", "\"without any long-lasting grooves\""), ("13", "(about 7.5 million steps) and disappears over the next 5 million steps (Fig. S6)")], ""),
    ("The positional order drops on the meeting line and recovers**, in the end to \"negligible levels\" of disorder, though their last curve still lies a little lower on the meeting line",
     [("L", 3, "subsequently relaxing to negligible levels during solidification"), ("L", 3, "the positional disorder relaxes to negligible levels [Figs. 2(d) and 2(e), black line]")],
     [("13", "about 0.088 in the dip against 0.12 away from it at 7.6 million steps"), ("13", "no dip left at 20 million steps (about 0.125 to 0.13 everywhere)")],
     "the words are theirs; their own last curve in Fig. 2(e) still dips at the axis, 7% (values below), which note 13 misreads. On 7d7a73e the record gave the words without the dip; since d57bdb5 it names it"),
    ("\"Logarithmiclike\" is their word; that it is incomplete is read off their figure: 0.110 at the end against 0.125 without a pore, 12% lower",
     [("L", 5, "exhibit a logarithmiclike recovery along the coalescence axis"), ("L", 5, "baselines from a pore-free simulation")],
     [("13", "goes from 0.087 to 0.110 while the pore-free baseline is 0.125"), ("13", "the collision site has not yet reached the baseline in positional order"), ("28", "recovery 0.087 to 0.110 against 0.125, \"logarithmiclike\"")], ""),
    ("Orientational disorder lasts longer than positional disorder",
     [("L", 3, "despite the presence of residual orientational disorder [Fig. 2(f), dark blue and black lines]. Meanwhile, the positional disorder relaxes to negligible levels")],
     [("13", "while some orientational disorder remains")],
     "p. 3 with Fig. 2(f) carries it. On 7d7a73e the record named Fig. 4(b), p. 5, too, which shows the reverse: there the orientational order ends 2% below its line without a pore, the positional order of Fig. 4(a) 12% (values below). Taken out in d57bdb5"),
    ("Little dependence on size, shape and distance of the pore**: correlations below 0.4",
     [("L", 5, "reveal weak correlation coefficients (|r| < 0.4; see Table S1"), ("L", 4, "the minor axis of the pore, its axis ratio Raxis , and the pore-seed distance"),
      ("S", 9, "Figure S7: Correlations of pore parameters with"), ("S", 10, "Figure S8: Pearson"), ("S", 10, "Table S1: Correlation level")],
     [("13", "Pore geometry hardly matters: correlation coefficients between the order measures and the pore or growth parameters are below 0.4 in magnitude (Figs. S7, S8)")],
     "M9's side of the row: the log has each form within 7% of their mean, from 0.93 to 1.06 (exit_test.log, lines 2.1 and 2.2). On 7d7a73e the record said \"of each other\", which would be up to 14%; since d57bdb5 \"of their mean\""),
    ("The order rises slowly in the whole sample**, not only at the pore",
     [("S", 11, "the global increase in"), ("S", 11, "This gradual, global shift in positional order is likely attributed to the error-and-repair growth mechanism")],
     [("13", "No global rise of ||xi||")], "note 13 gives it from the other side: absent in their periodic crystal"),
    ("Phason strain is raised along the wall of the pore",
     [("S", 4, "this can be accommodated by elevating phason strain along the pore boundary"), ("S", 4, "The elevated phasonic strain along the pore boundary can also be seen in the simulations (Figs. 2(a")],
     [("13", "\"elevating phason strain along the pore boundary\"")], ""),
    ("The potential energy on the meeting line sinks below its surroundings, with more long bonds",
     [("L", 3, "at later stages, the relative potential energy along the coalescence axis decreases significantly"), ("L", 4, "indicating a relative increase in the number of longer bonds")],
     [("13", "Later the potential energy on the axis falls below that of the surroundings"), ("13", "meaning more long bonds, which belong to the nonagon and decagon tiles")], ""),
    ("They vary the pore and look at the groove and at how long the line is where the arms join, not at the speed itself",
     [("L", 4, "how growth conditions (namely, the length of the coalescence region and the groove depth)")], [], ""),
    ("theirs is made of frozen particles in a liquid-like order (p. 2)",
     [("L", 2, "cylindrical walls of particles frozen in a fluidlike configuration"), ("L", 2, "Likewise, pores are constructed from frozen particles"), ("S", 4, "constructed from particles frozen in a fluid-like configuration")],
     [("13", "Walls and pores are made of particles frozen in a liquid-like arrangement"), ("28", "pores of frozen liquid-like particles")], ""),
    ("made after their supplement 2.6: ten Bragg peaks",
     [("S", 8, "Bragg peak filtering and positional order parameter"), ("S", 8, "around all twenty peaks (ten peak pairs)"), ("L", 3, "Plots are binned at 4")],
     [("13", "ten brightest pairs of diffraction peaks after windowing (Supplement 2.6)")], "ten here means one of each pair, as in src/measures/local_order.py: the same twenty places"),
]


def flat(text):
    text = re.sub(r"-\s*\n\s*(?=[a-z])", "", text).translate(str.maketrans({"–": "-", "−": "-", "“": '"', "”": '"', "’": "'"}))
    return re.sub(r"\s+", " ", re.sub(r"\bj(\w)j\b", r"|\1|", text))


def squeeze(text):
    """Letters, digits and signs only, without hyphens: line ends and the text layer's lost hyphens do not matter."""
    return re.sub(r"[\s-]", "", flat(text)).lower()


def curve(picture, colour, box, x_of, y_of, tol=26):
    """(x, y) of a curve of one colour in a picture: the middle of its pixels in every column of the box."""
    x0, x1, y0, y1 = box
    near = (np.abs(picture[y0:y1, x0:x1] - np.array(colour)).max(axis=2) < tol)
    cols = np.flatnonzero(near.sum(axis=0) > 2)
    rows = np.array([np.median(np.flatnonzero(near[:, c])) for c in cols])
    return x_of(cols + x0), y_of(rows + y0)


def ticks(picture, x0, x1, y0, y1, along):
    """Middles of the dark tick marks in a narrow strip beside an axis."""
    dark = (picture[y0:y1, x0:x1].max(axis=2) < 90).all(axis=1 if along == "y" else 0)
    at = np.flatnonzero(dark)
    groups = np.split(at, np.flatnonzero(np.diff(at) > 3) + 1)
    return np.array([g.mean() for g in groups if len(g)]) + (y0 if along == "y" else x0)


def scale(marks, values):
    a, b = np.polyfit(marks, values, 1)
    print(f"      ticks at {np.round(marks, 1).tolist()} for {np.round(values, 3).tolist()}, largest residue {np.abs(np.polyval((a, b), marks) - values).max():.5f}")
    return lambda p: a * p + b


def figures(paper):
    """Values read off Figs. 2(e), 4(a), 4(b) of the Letter from the pictures in the file."""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdfimages", "-f", "3", "-l", "5", "-png", str(paper), f"{tmp}/i"], check=True)
        two, four = (np.asarray(Image.open(f"{tmp}/i-{k}.png").convert("RGB")).astype(int) for k in ("000", "002"))
    out = {}
    print("   Fig. 2(e), Letter p. 3")
    y = scale(ticks(two, 190, 202, 880, 1700, "y"), np.array([0.13, 0.12, 0.11, 0.10, 0.09]))
    x = scale(ticks(two, 200, 998, 1704, 1712, "x"), np.array([-3.0, -2, -1, 1, 2, 3]))          # the mark at 0 lies under the red box
    for name, colour in (("7.6 million steps", (166, 218, 206)), ("20 million steps", (43, 20, 32))):
        a, v = curve(two, colour, (200, 990, 880, 1700), x, y)
        axis, away = v[np.abs(a) < 0.25].min(), np.median(v[np.abs(a) > 1.0])
        out[name] = axis, away
        print(f"      {name}: lowest within 0.25 rad of the axis {axis:.4f}, median beyond 1 rad {away:.4f}, {100 * (axis / away - 1):+.0f}%")
    for name, left, values in (("Fig. 4(a), positional order", 234, [0.13, 0.12, 0.11, 0.10, 0.09]), ("Fig. 4(b), orientational order", 1302, [0.54, 0.52, 0.50, 0.48, 0.46, 0.44])):
        print(f"   {name}, Letter p. 5")
        y = scale(ticks(four, left + 6, left + 14, 30, 610, "y"), np.array(values))
        blue, yellow = (13, 42, 78), (255, 204, 13)
        def value(p, colour, x0, x1): return curve(four, colour, (x0, x1, 30, 610), lambda c: c, p)[1]
        line, last = np.median(value(y, yellow, left + 10, left + 700)), value(y, blue, left + 727, left + 731)
        first = value(y, blue, left + 32, left + 37)
        out[name] = np.median(last), line
        print(f"      collision site: first point about {np.median(first):.4f}, last {np.median(last):.4f}; line without a pore {line:.4f}; last against the line {100 * (np.median(last) / line - 1):+.0f}%")
    return out


def lemma(g, record, path):
    """Section 3.2 on what the Independent review checked, beside the table of its report."""
    text = path.read_text()
    print(f"\nC. {path.name} of the Independent review (lemma), SHA-256 {hashlib.sha256(path.read_bytes()).hexdigest()}")
    walls = drawn = partly = 0
    for row in re.findall(r"^\| \d+ tiles, .*", text, re.M):
        cells = [c.strip() for c in row.strip("|").split("|")]
        print(f"   REVIEW {row[:230]}")
        walls += int(cells[1])
        drawn += int(cells[1]) * ("disc pore" not in cells[0])
        partly += "40,000 checked" in row
    at = record.index("* *Is it true?*")
    said = " ".join(record[at:record.index("* *Is it new?*")].split())
    print(f"   RECORD {said}")
    good = all(x in said for x in (f"took {walls} walls", "for two of the walls it checked 40,000", "all but one drawn at random")) and walls - drawn == 1 and partly == 2
    g.line("C what 3.2 says of the Independent review stands in its report", good, f"{walls} walls, {drawn} drawn at random, {partly} with 40,000 of the listed tilings checked")


def main(papers, notes, review):
    g = Gate("G67_wang", "G67 D: the statements of M9's Section 3.11 about Wang et al., beside the paper and the References thread's notes")
    pages = {}
    for key, name in (("L", LETTER), ("S", SUPPLEMENT)):
        path = Path(papers) / name
        text = subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, check=True).stdout.split("\f")
        pages[key] = [squeeze(p) for p in text]
        print(f"{key}: {name}, {len(text) - 1} pages, SHA-256 {hashlib.sha256(path.read_bytes()).hexdigest()}")
    note = {k: squeeze(next(Path(notes).glob(f"{k}-*.md")).read_text()) for k in ("13", "28")}
    record = (ROOT / "docs/m9/exit-test.md").read_text()
    part = squeeze(record[record.index("### 3.11"):record.index("\n## 4")])
    lost = []
    for k, (said, places, notes_, remark) in enumerate(ROWS, 1):
        here = squeeze(said) in part
        print(f"\n{k}. RECORD {'' if here else '(NOT FOUND IN 3.11) '}{said}")
        lost += [] if here else [f"{k} record"]
        for key, page, words in places:
            found = [n for n, p in enumerate(pages[key], 1) if squeeze(words) in p]
            print(f"   {'PAPER' if key == 'L' else 'SUPPL'} p. {page}: \"{words}\"  {'found there' if page in found else f'NOT THERE, found on {found}'}")
            lost += [] if page in found else [f"{k} {key} p. {page}"]
        for name, words in notes_:
            there = squeeze(words) in note[name]
            print(f"   NOTE {name}: {words}  {'found' if there else 'NOT FOUND'}")
            lost += [] if there else [f"{k} note {name}"]
        if remark:
            print(f"   REMARK {remark}")
    for words in ("Orientational disorder lasts longer", "Little dependence on size, shape"):
        print("\nWHOLE ROW " + next(x for x in record[record.index("### 3.11"):].splitlines() if words in x))
    lemma(g, record, Path(review) / "m9-lemma" / "review.md")
    print("\nValues read off the figures here, from the pictures in the file:")
    out = figures(Path(papers) / LETTER)
    quoted = {"dip at 7.6 million steps": (0.088, out["7.6 million steps"][0]), "beside it": (0.12, out["7.6 million steps"][1]),
              "end of Fig. 4(a)": (0.110, out["Fig. 4(a), positional order"][0]), "without a pore": (0.125, out["Fig. 4(a), positional order"][1])}
    g.line("D every passage stands on the page or in the note named", not lost, f"{len(ROWS)} statements; missing: {', '.join(lost) or 'none'}")
    g.line("D the four values the record gives as read off agree with a second reading to 0.002", all(abs(a - b) <= 0.002 for a, b in quoted.values()),
           "; ".join(f"{k}: record {a}, here {b:.4f}" for k, (a, b) in quoted.items()))
    g.unjudged("D the record's words say what the passages say", "read by the gates thread from this log; rows 2, 4 and 5 have a remark")
    g.close()


if __name__ == "__main__":
    main(*sys.argv[1:4])
