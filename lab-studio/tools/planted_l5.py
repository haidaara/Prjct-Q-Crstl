"""Does each line of check-l5.cjs catch the error it is there for?

One error at a time is planted in a copy of the lab (page, engine or server), the part of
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
}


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
    return name, words, any(words in line for line in failed) and out.returncode == 1, failed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=9100)
    ap.add_argument("--only")
    a = ap.parse_args()
    chosen = [(k, v) for k, v in PLANTED.items() if a.only in (None, k)]
    missed = 0
    with ThreadPoolExecutor(3) as pool:
        for name, words, caught, failed in pool.map(try_one, [(item, a.port + 10 * k) for k, item in enumerate(chosen)]):
            missed += not caught
            print(f"{'CAUGHT' if caught else 'MISSED'} {name}\n       line “{words}”: "
                  + ("; ".join(line[:230] for line in failed) or "nothing failed"), flush=True)
    print(f"{len(chosen) - missed} of {len(chosen)} planted errors caught by the line meant for them.")
    sys.exit(1 if missed else 0)


if __name__ == "__main__":
    main()
