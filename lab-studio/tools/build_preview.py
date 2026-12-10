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


def build(run_path, out_path):
    html = (LAB / "index.html").read_text(encoding="utf-8")
    css = (LAB / "app" / "lab.css").read_text(encoding="utf-8")
    run = json.loads(Path(run_path).read_text(encoding="utf-8"))
    if run.get("format") != "qlab-run/1":
        raise SystemExit("Not a lab run file.")
    data = json.dumps(run, separators=(",", ":")).replace("</", "<\\/")
    html = html.replace('<link rel="stylesheet" href="app/lab.css">', "<style>\n" + css + "</style>")
    scripts = ""
    for name in ("geometry.js", "lab.js"):
        scripts += "<script>\n" + (LAB / "app" / name).read_text(encoding="utf-8").replace("</script", "<\\/script") + "</script>\n"
    html = re.sub(r'<script src="app/geometry.js"></script>\s*<script src="app/lab.js"></script>\n',
                  lambda _: "<script>window.QLAB_EMBEDDED_RUN=" + data + ";</script>\n" + scripts, html)
    if "QLAB_EMBEDDED_RUN" not in html:
        raise SystemExit("index.html no longer has the two script tags this tool replaces.")
    Path(out_path).write_text(html, encoding="utf-8")
    print(f"{out_path}: {len(html) / 1e6:.2f} MB, {len(run['events'])} events")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    build(sys.argv[1], sys.argv[2])
