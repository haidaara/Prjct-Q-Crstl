"""Does each line of check-l5.cjs catch the error it is there for?

First the parts are run on an unchanged copy, where every line must pass: a line that fails
anyway catches nothing. Then one error at a time is planted in a copy of the lab (page, engine or server), the part of
``check-l5.cjs`` that should notice is run on the copy, and the line named here must FAIL. The
project itself is not touched. Exit 0 when every planted error is caught by its line.

    python lab-studio/tools/planted_l5.py [--port 9100] [--only NAME]
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE, ENGINE = "lab-studio/app/l5.js", "src/lab/obstacle_lab.py"
RED = "if (seen(x + sx, y + sy)) edge(red, x + sx, y + sy, f);"
# name: (part, file, text, text with the error, words of the line that must fail)
PLANTED = {
    "a total on the screen is one too high": (
        2, PAGE, 'v("pairs", t.pairs)', 'v("pairs", t.pairs + 1)', "M7's production run"),
    "one ribbon of the list shows one mismatch more": (
        2, PAGE, "<td>${plus}</td>", "<td>${plus + (r.id === 5 ? 1 : 0)}</td>", "M7's production run"),
    "the engine cuts a run at a place it does not record": (
        2, ENGINE, "            s.advance(k * self.n)\n",
        "            s.advance(k * self.n // 2)\n            s.advance(k * self.n - k * self.n // 2)\n", "M7's production run"),
    "hot start on a patch as long as before the cut (the error found on 25 December)": (
        1, ENGINE, 'self.size if self.periods else self.counts["tiles"]', "self.size", "M7's hot start"),
    "damage zone a little too wide": (
        1, ENGINE, "np.flatnonzero(distance < reach)", "np.flatnonzero(distance < reach + 0.1)", "the same damage zone"),
    "one tile too many is highlighted": (
        3, PAGE, "(ob >= 0 ? t[6] === ob", "(k === 200 || ob >= 0 ? t[6] === ob || k === 200", "highlighted in turn"),
    "one tile of a ribbon is not highlighted": (
        3, PAGE, ": hi.has(t[4]) || hi.has(t[5]))", ": k !== 200 && (hi.has(t[4]) || hi.has(t[5])))", "highlighted in turn"),
    "a tile taken out by the pore is painted like the ribbon": (
        3, PAGE, "ctx.fillStyle = C.pore; ctx.fill(holes);",
        "ctx.fillStyle = C.pore; ctx.fill(holes); if (ghosts.size) { ctx.fillStyle = C.hiThick; ctx.fill(ghost); }", "inside the pore"),
    "one ribbon end is drawn one edge length away after a run": (
        3, ENGINE, "        moving.append([r.plus", "        if sampler.moves and ends:\n            ends[0] = r.rungs[0]\n        moving.append([r.plus",
        "ribbon ends sit on the same wall edges"),
    "an obstacle may take nearly the whole tiling": (
        4, ENGINE, "MAX_OBSTACLE_SHARE = 0.6", "MAX_OBSTACLE_SHARE = 0.97", "refused with a reason"),
    "obstacles stay changeable during a run": (
        4, PAGE, "b.disabled = !edit;", "b.disabled = false;", "during a run"),
    "the page accepts a kind it does not know": (
        5, PAGE, '["pore", "pin", "plan", "brush"].includes(ev.kind)', '["pore", "pin", "plan", "brush", "front"].includes(ev.kind)', "stopped"),
    "replay does not look at the readings": (
        5, ENGINE, '("events", "readings",', '("events",', "one changed number"),
    "a drag ends in a tap": (
        6, PAGE, 'ev.type === "pointerup" && !moved', 'ev.type === "pointerup"', "one finger drags"),
    "one mismatch is not painted": (
        7, PAGE, "for (const [x, y, f] of S.frame.mismatches) " + RED, "for (const [x, y, f] of S.frame.mismatches.slice(1)) " + RED, "mismatches are red"),
    "one ordinary edge is painted red": (
        7, PAGE, RED, RED + " edge(red, S.frame.tiles[150][0] + sx, S.frame.tiles[150][1] + sy, S.frame.tiles[150][2]);", "mismatches are red"),
    "one pinned tile has no hatching": (
        7, PAGE, "if (t[6] >= 0) {", "if (t[6] >= 0 && k !== S.frame.tiles.findIndex((q) => q[6] >= 0)) {", "show their hatching"),
    "one tile taken out is painted a little lighter": (
        7, PAGE, "ctx.lineWidth = 1; ctx.stroke(holes);", "ctx.lineWidth = 1; ctx.stroke(holes); "
        "{ const one = new Path2D(); poly(one, S.info.ideal.find((q) => q[4] === 0), sx, sy); ctx.fillStyle = \"#20303a\"; ctx.fill(one); }", "the pore is dark"),
    "one free tile is hatched": (
        7, PAGE, "if (t[6] >= 0) {", "if (t[6] >= 0 || k === S.frame.tiles.findIndex((q) => q[6] < 0)) {", "show their hatching"),
    # found missing by the audit of 25 December 2026, added the same day
    "temperature on the screen is beta": (
        1, PAGE, "`T = ${tText(cur.beta)}", "`T = ${cur.beta}", "two pores, 521 tiles"),
    "sweep count one too high": (
        1, PAGE, "int(Math.round(st.sweeps))", "int(Math.round(st.sweeps) + 1)", "two pores, 521 tiles"),
    "lowest E one too high": (
        1, PAGE, 'v("lowest", low.energy)', 'v("lowest", low.energy + 1)', "two pores, 521 tiles"),
    "the list names the walls in the wrong order": (
        1, PAGE, "${place(r.start)} → ${place(r.end)}", "${place(r.end)} → ${place(r.start)}", "two pores, 521 tiles"),
    "net side on the card one too high": (
        1, PAGE, '<dd id="focus-net">${signed(net)}', '<dd id="focus-net">${signed(net + 1)}', "the cards of all"),
    "end arrows on the card swapped": (
        1, PAGE, "start ${arrow(entry)}", "start ${arrow(exit)}", "the cards of all"),
    "curve drawn at half height": (
        1, PAGE, "Math.min(1, v / emax)}", "Math.min(1, v / emax / 2)}", "the painted curve"),
    "curve drawn at half height, its axis not": (
        1, PAGE, "ctx.lineTo(q.X(r), q.Y(hi(r)))", "ctx.lineTo(q.X(r), q.Y(hi(r) / 2))", "the painted curve"),
    "paired and unpaired swapped in the curve": (
        1, PAGE, "area(() => 0, (r) => r[4], C.single); area((r) => r[4], (r) => r[2], C.pair);",
        "area(() => 0, (r) => 2 * r[3], C.single); area((r) => 2 * r[3], (r) => r[2], C.pair);", "the painted curve"),
    "bound line on the curve one too high": (
        1, PAGE, "yb = q.Y(S.info.bound)", "yb = q.Y(S.info.bound + 1)", "the dashed line"),
    "the sentence under the pointer is one reading late": (
        1, PAGE, "const r = rows[S.hover], x", "const r = rows[Math.max(0, S.hover - 1)], x", "the sentence under the pointer"),
    "side marks + and - swapped on the map": (
        3, PAGE, "if (side > 0) {", "if (side < 0) {", "show their side"),
    "arrows on open ends drawn backwards": (
        3, PAGE, "y + sy + e[f][1]), arrow, arrow !==", "y + sy + e[f][1]), -arrow, arrow !==", "point the right way"),
    "labels start and end swapped": (
        3, PAGE, 'which ? "end" : "start", C.hiThin', 'which ? "start" : "end", C.hiThin', "point the right way"),
    "an arrow turned over is not orange": (
        3, PAGE, "turned ? C.turned : ", "turned ? \"#ffffff\" : ", "point the right way"),
    "thick and thin tiles swap their colours": (
        7, PAGE, "const thick = isThick(t[2], t[3]);", "const thick = !isThick(t[2], t[3]);", "have their own colour"),
    "mismatches painted over a third of their edge only": (
        7, PAGE, RED, "if (seen(x + sx, y + sy)) { const a = P(x + sx, y + sy), b = P(x + sx + e[f][0] / 3, y + sy + e[f][1] / 3); "
        "red.moveTo(...a); red.lineTo(...b); }", "mismatches are red"),
    "a third of one ordinary edge is red": (
        7, PAGE, RED, RED + " { const q = S.frame.tiles[150], a = P(q[0] + sx, q[1] + sy), b = P(q[0] + sx + e[q[2]][0] / 3, "
        "q[1] + sy + e[q[2]][1] / 3); red.moveTo(...a); red.lineTo(...b); }", "mismatches are red"),
}


CONTROL = (PAGE, '"use strict";', '"use strict"; ', "")      # one more space: nothing changes


def try_one(job):
    (name, (part, file, text, wrong, words)), port = job
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder)
        for part_of in ("src", "scripts", "lab-studio"):
            shutil.copytree(ROOT / part_of, copy / part_of, ignore=shutil.ignore_patterns("__pycache__", "runs"))
        path = copy / file
        source = path.read_text(encoding="utf-8")
        if source.count(text) != 1:
            return name, words, None, [f"the text to change occurs {source.count(text)} times"]
        path.write_text(source.replace(text, wrong), encoding="utf-8")
        out = subprocess.run(["node", str(copy / "lab-studio/tools/check-l5.cjs"), "--port", str(port), "--only", str(part)],
                             capture_output=True, text=True, encoding="utf-8")
    failed = [line for line in out.stdout.splitlines() if line.startswith("FAIL")]
    if out.returncode and not failed:
        failed = ["the script did not finish: " + (out.stdout + out.stderr)[-200:]]
    return name, words, any(words in line for line in failed) and out.returncode == 1, failed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=9100)
    ap.add_argument("--only")
    a = ap.parse_args()
    chosen = [(k, v) for k, v in PLANTED.items() if a.only in (None, k)]
    missed, parts = 0, sorted({v[0] for _, v in chosen})
    with ThreadPoolExecutor(3) as pool:
        for part, (_, _, caught, failed) in zip(parts, pool.map(try_one, [
                ((f"part {k}", (k, *CONTROL)), a.port + 500 + 10 * k) for k in parts])):
            print(f"{'FAILS ' if caught is not False or failed else 'PASSES'} part {part} with nothing planted"
                  + "".join("\n       " + line[:230] for line in failed), flush=True)
            if caught is not False or failed:
                sys.exit(1)
    with ThreadPoolExecutor(3) as pool:
        for name, words, caught, failed in pool.map(try_one, [(item, a.port + 10 * k) for k, item in enumerate(chosen)]):
            missed += not caught
            print(f"{'CAUGHT' if caught else 'MISSED'} {name}\n       line “{words}”: "
                  + ("; ".join(line[:230] for line in failed) or "nothing failed"), flush=True)
    print(f"{len(chosen) - missed} of {len(chosen)} planted errors caught by the line meant for them.")
    sys.exit(1 if missed else 0)


if __name__ == "__main__":
    main()
