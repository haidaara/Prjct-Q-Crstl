"""Build one self-contained HTML file of the obstacle page (stage L5) with saved runs inside.

The result opens anywhere (no server, no Python) and shows the runs as saved: the pictures, the
curve, every ribbon and its counts. The live page is started with Start Lab.cmd.

    python lab-studio/tools/build_preview_l5.py OUT.html RUN.json "title" [RUN.json "title" ...]
"""
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
SEARCH_META = ('<meta name="claude:search" content="Obstacle and ribbon viewer of a Penrose-type rhombus tiling lab: saved '
               'cooling runs round a pore and round a pinned region. Tap a tile to highlight its ribbon and see where it '
               'ends, step through the pictures, read mismatch counts per ribbon. Dark teal tiling with gold ribbons and '
               'red mismatch edges.">')


def build(out_path, runs):
    html = (LAB / "obstacles.html").read_text(encoding="utf-8")
    recs = []
    for path, title in runs:
        rec = json.loads(Path(path).read_text(encoding="utf-8"))
        if rec.get("format") != "qlab-obstacles/1":
            raise SystemExit(f"{path} is not a run of the obstacle page.")
        recs.append({"title": title, "record": rec})
    html = html.replace("</title>\n", "</title>\n" + SEARCH_META + "\n", 1)
    data = json.dumps(recs, separators=(",", ":")).replace("</", "<\\/")
    for name in ("lab.css", "l5.css"):
        tag = f'<link rel="stylesheet" href="app/{name}">'
        if tag not in html:
            raise SystemExit(f"obstacles.html no longer links {name}.")
        html = html.replace(tag, "<style>\n" + (LAB / "app" / name).read_text(encoding="utf-8") + "</style>")
    scripts = "<script>window.L5_EMBEDDED_RUNS=" + data + ";</script>\n"
    for name in ("geometry.js", "l5.js"):
        tag = f'<script src="app/{name}"></script>'
        if tag not in html:
            raise SystemExit(f"obstacles.html no longer loads {name}.")
        js = (LAB / "app" / name).read_text(encoding="utf-8").replace("</script", "<\\/script")
        html = html.replace(tag + "\n", (scripts if name == "geometry.js" else "") + "<script>\n" + js + "</script>\n")
    Path(out_path).write_text(html, encoding="utf-8")
    print(f"{out_path}: {len(html) / 1e6:.2f} MB, {len(recs)} runs")


if __name__ == "__main__":
    if len(sys.argv) < 4 or len(sys.argv) % 2:
        raise SystemExit(__doc__)
    build(sys.argv[1], list(zip(sys.argv[2::2], sys.argv[3::2])))
