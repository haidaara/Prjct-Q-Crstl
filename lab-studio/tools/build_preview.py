"""Build one self-contained HTML file of the lab page with a saved run inside it.

The result opens anywhere (no server, no Python) in replay mode. Used for the preview that
can be published or e-mailed; the live lab is still started with Start Lab.cmd.

    python lab-studio/tools/build_preview.py RUN.json OUT.html
"""
import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
SEARCH_META = ('<meta name="claude:search" content="Replay of a recorded Monte Carlo run on a Penrose-type '
               'rhombus tiling. Step through each trial flip, see whether it is accepted or rejected and why, '
               'with the energy change, acceptance probability and random number on a decision bar, the twelve edges of the flip, and movie stretches of thousands of attempts. Dark teal tiling view with '
               'arrows and red mismatch edges, a perpendicular-space window panel, a diffraction pattern, '
               'a decision panel, a lifted-flip cube and an energy curve.">')


def build(run_path, out_path):
    html = (LAB / "index.html").read_text(encoding="utf-8")
    css = (LAB / "app" / "lab.css").read_text(encoding="utf-8")
    run = json.loads(Path(run_path).read_text(encoding="utf-8"))
    if run.get("format") not in ("qlab-run/1", "qlab-run/2", "qlab-run/3"):
        raise SystemExit("Not a lab run file.")
    data = json.dumps(run, separators=(",", ":")).replace("</", "<\\/")
    html = html.replace('<link rel="stylesheet" href="app/lab.css">', "<style>\n" + css + "</style>")
    html = html.replace("</title>\n", "</title>\n" + SEARCH_META + "\n", 1)
    scripts = ""
    for name in ("geometry.js", "panels.js", "l3.js", "lab.js"):
        scripts += "<script>\n" + (LAB / "app" / name).read_text(encoding="utf-8").replace("</script", "<\\/script") + "</script>\n"
    html = re.sub(r'<script src="app/geometry.js"></script>\s*<script src="app/panels.js"></script>\s*<script src="app/l3.js"></script>\s*<script src="app/lab.js"></script>\n',
                  lambda _: "<script>window.QLAB_EMBEDDED_RUN=" + data + ";</script>\n" + scripts, html)
    if "QLAB_EMBEDDED_RUN" not in html:
        raise SystemExit("index.html no longer has the four script tags this tool replaces.")
    Path(out_path).write_text(html, encoding="utf-8")
    print(f"{out_path}: {len(html) / 1e6:.2f} MB, {len(run['events'])} events")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    build(sys.argv[1], sys.argv[2])
