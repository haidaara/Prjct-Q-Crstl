"""Start the lab studio: the Python engine behind a small server on this computer only.

The page (lab-studio/index.html) asks the engine for every move; the engine is the M1 core
with the four-level energy (src/lab/session.py). Nothing leaves the machine: the server
listens on 127.0.0.1. Opened without this server, the page replays saved runs only.

    python lab-studio/tools/serve_lab.py [--port 8766] [--no-open]
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.lab.session import LabSession, dumps, open_source, sources  # noqa: E402
from src.lattice.json_io import provenance  # noqa: E402

MAX_BATCH = 20000


class Lab:
    """The one session this server holds."""

    def __init__(self):
        self.lock = threading.Lock()
        self.session = None
        self.source = None

    def open(self, name, seed=1, temperature=1.0):
        state = open_source(name, ROOT)
        self.session = LabSession(state, name=name, seed=seed, temperature=temperature)
        self.source = name
        return self.session.snapshot()


LAB_STATE = Lab()


def measures(session):
    try:
        from src.measures.summary import measure_all
    except ImportError as error:  # numpy missing
        return {"error": f"The M2 measures need numpy ({error}). Install it with: pip install numpy"}
    record = measure_all(session.state, clusters=session.state.n_tiles <= 1500)
    return {"measures": record, "energy": session.energy, "n_events": len(session.events)}


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_request(self, code="-", size="-"):
        if str(code).isdigit() and int(code) >= 400:  # only failures, to keep the window readable
            super().log_request(code, size)

    def _json(self, payload, status=200):
        body = (payload if isinstance(payload, str) else dumps(payload)).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(length) or b"{}")

    def do_GET(self):
        if not self.path.startswith("/api/"):
            return super().do_GET()
        lab = LAB_STATE
        with lab.lock:
            try:
                if self.path == "/api/sources":
                    return self._json({"sources": sources(), "current": lab.source})
                if lab.session is None:
                    lab.open("cell-199")
                if self.path == "/api/state":
                    return self._json(lab.session.snapshot())
                if self.path == "/api/run":
                    keyframes = 24 if lab.session.state.n_vertices <= 1500 else 8
                    return self._json(lab.session.run_record(provenance(
                        seeds=[lab.session.seed], model="four-level, lab teaching sampler",
                        note="saved from the lab studio"), keyframes=keyframes))
                if self.path == "/api/panels":
                    return self._json(lab.session.panel())
                if self.path == "/api/measures":
                    return self._json(measures(lab.session))
            except Exception as error:  # report to the page, keep serving
                return self._json({"error": f"{type(error).__name__}: {error}"}, 500)
        self._json({"error": "unknown request"}, 404)

    def do_POST(self):
        lab = LAB_STATE
        with lab.lock:
            try:
                data = self._body()
                if self.path == "/api/open":
                    return self._json(lab.open(data.get("source", "cell-199"), int(data.get("seed", 1)),
                                               float(data.get("temperature", 1.0))))
                if lab.session is None:
                    lab.open("cell-199")
                s = lab.session
                if self.path == "/api/flip":
                    ev = s.click(tuple(int(x) for x in data["vertex"]), data.get("kind", "click"))
                    return self._json(_with_panel({"events": [ev], "checksum": _checksum(s)}, s, data))
                if self.path == "/api/trials":
                    count = max(1, min(MAX_BATCH, int(data.get("count", 1))))
                    temperature = data.get("temperature")
                    until = data.get("until_flips")
                    evs = s.trials_batch(count, None if temperature is None else float(temperature),
                                         None if until is None else int(until))
                    return self._json(_with_panel({"events": evs, "checksum": _checksum(s)}, s, data))
            except (KeyError, ValueError, TypeError) as error:
                return self._json({"error": f"{type(error).__name__}: {error}"}, 400)
            except Exception as error:
                return self._json({"error": f"{type(error).__name__}: {error}"}, 500)
        self._json({"error": "unknown request"}, 404)


def _with_panel(answer, session, data):
    """Add the L2 panels as of the last event when the page asks for them ("panels": true).
    The page shows them when its screen reaches that event."""
    if data.get("panels"):
        try:
            answer["panel"] = session.panel()
        except ImportError as error:  # numpy missing
            answer["panel_error"] = f"The L2 panels need numpy ({error}). Install it with: pip install numpy"
    return answer


def _checksum(session):
    from src.lab.session import checksum
    return checksum(session.state)


def open_browser(url):
    for variable in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        if directory := os.environ.get(variable):
            edge = Path(directory) / "Microsoft/Edge/Application/msedge.exe"
            if edge.is_file():
                subprocess.Popen([str(edge), url])
                return
    webbrowser.open(url)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--source", default="cell-199")
    args = parser.parse_args()
    LAB_STATE.open(args.source)
    handler = partial(Handler, directory=str(LAB))
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    except OSError as error:
        if error.errno not in (48, 98, 10048):
            raise
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    with server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Qcrystal Lab Studio   {url}\nThe engine runs in this window. Press Ctrl+C to stop.", flush=True)
        if not args.no_open:
            open_browser(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
