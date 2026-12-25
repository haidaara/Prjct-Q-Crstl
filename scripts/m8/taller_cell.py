"""Front and matched uniform cooling at v = 0.1 in a taller cell: densities and ratios, zone by zone and along the way.

The 80 runs belong to gate G56 (program, seeds and lines of the gate runner; its record is copied to
docs/m8/logs/gates/G56.json). The gate judges the densities behind the front and the ratio of the near zone. This program
reads the same runs with the functions of exit_test.py and adds what the gate leaves out: the control, the ratio of the mid
zone, and the front in four parts of its way. It decides nothing.

Run:  python scripts/m8/taller_cell.py FOLDER      (FOLDER holds tall_front.jsonl and tall_uniform.jsonl)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m8 import common as C  # noqa: E402
from scripts.m8 import exit_test as X  # noqa: E402

C.CELLS["tall"] = ((21, 13), (89, 55))
WAY = (38, 69)                                                      # cold end from Y = 38 to 68, as in the gate
PARTS = ((38, 46), (46, 54), (54, 61), (61, 69))


def main(folder):
    lines = []

    def say(text):
        print(text, flush=True)
        lines.append(text)

    def compare(what, a, b):
        say(f"  {what:34s} w55 {X.pm(a)}   taller {X.pm(b)}   z {X.z_free(b, a):+.1f}")

    X.load()
    old = {kind: X.get(kind, 0.1) for kind in ("front", "uniform")}
    new = {kind: [json.loads(line) for line in (Path(folder) / f"tall_{kind}.jsonl").read_text().splitlines()] for kind in old}
    new = {kind: sorted(runs, key=lambda r: int(r["seed"].rsplit("/", 1)[1])) for kind, runs in new.items()}
    assert all([r["hot"] for r in runs] == list(range(40)) and all(all(r["checks"].values()) for r in runs) for runs in new.values())
    c, d = C.cell("w55"), C.cell("tall")
    say("M8: v = 0.1, ramp 10, cold side 6 in the taller cell of gate G56 (scripts/m8/taller_cell.py); 40 runs of each kind. It decides nothing.")
    say(f"  w55: {round(c.density * c.height * c.breadth)} tiles, height {c.height:.1f}; taller: {round(d.density * d.height * d.breadth)} tiles, height {d.height:.1f}, same breadth {d.breadth:.1f}")
    say("  mismatches per 1,000 tiles; z = difference of the two cells in its standard error")
    for zone in ("near", "mid"):
        z = X.ZONES[zone]
        a, b = ([X.density(r, cell, z, WAY) for r in runs["front"]] for cell, runs in (("w55", old), ("tall", new)))
        p, q = (X.zone_values(runs["uniform"], z, cell) for cell, runs in (("w55", old), ("tall", new)))
        compare(f"{zone}, front, Y = 38 to 68", a, b)
        compare(f"{zone}, uniform cooling", p, q)
        (r, dr), (s, ds) = X.ratio(a, p), X.ratio(b, q)
        say(f"  {zone + ', front / uniform':34s} w55 {r:.3f}({dr:.3f})   taller {s:.3f}({ds:.3f})")
        for part in PARTS:
            compare(f"{zone}, front, Y = {part[0]} to {part[1] - 1}", *([X.density(x, cell, z, part) for x in runs["front"]] for cell, runs in (("w55", old), ("tall", new))))
    (C.LOGS / "taller_cell.log").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
