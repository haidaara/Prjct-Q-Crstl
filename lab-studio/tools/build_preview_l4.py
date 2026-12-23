"""Build one self-contained HTML file of the annealing console (stage L4) with saved runs inside.

The result opens anywhere (no server, no Python) and shows the runs as saved: the curves from
their readings and the tiling at the end of every stage. The live console is started with
Start Lab.cmd.

    python lab-studio/tools/build_preview_l4.py RUN_A.json [RUN_B.json] OUT.html
"""
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
SEARCH_META = ('<meta name="claude:search" content="Annealing console of a Penrose-type rhombus tiling lab: '
               'two saved annealing runs side by side, energy against temperature and against sweeps, '
               'damage and healing times, perpendicular-space insets, diffraction peak heights. Dark teal '
               'tiling views with red mismatch edges.">')


def build(runs, out_path):
    html = (LAB / "anneal.html").read_text(encoding="utf-8")
    recs = {}
    for label, path in zip("AB", runs):
        rec = json.loads(Path(path).read_text(encoding="utf-8"))
        if rec.get("format") != "qlab-anneal/1":
            raise SystemExit(f"{path} is not a console run.")
        recs[label] = rec
    data = json.dumps(recs, separators=(",", ":")).replace("</", "<\\/")
    for name in ("lab.css", "l4.css"):
        css = (LAB / "app" / name).read_text(encoding="utf-8")
        tag = f'<link rel="stylesheet" href="app/{name}">'
        if tag not in html:
            raise SystemExit(f"anneal.html no longer links {name}.")
        html = html.replace(tag, "<style>\n" + css + "</style>")
    html = html.replace("</title>\n", "</title>\n" + SEARCH_META + "\n", 1)
    scripts = "<script>window.L4_EMBEDDED_RUNS=" + data + ";</script>\n"
    for name in ("geometry.js", "l4.js"):
        tag = f'<script src="app/{name}"></script>'
        if tag not in html:
            raise SystemExit(f"anneal.html no longer loads {name}.")
        js = (LAB / "app" / name).read_text(encoding="utf-8").replace("</script", "<\\/script")
        html = html.replace(tag + "\n", (scripts if name == "geometry.js" else "") + "<script>\n" + js + "</script>\n")
    Path(out_path).write_text(html, encoding="utf-8")
    print(f"{out_path}: {len(html) / 1e6:.2f} MB, runs {', '.join(recs)}")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    build(sys.argv[1:-1], sys.argv[-1])
