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
import time
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.lab import console as anneal_console  # noqa: E402
from src.lab import obstacle_lab  # noqa: E402
from src.lab.histogram import StateHistogram  # noqa: E402
from src.lab.session import LabSession, dumps, open_source, sources  # noqa: E402
from src.lattice.json_io import provenance  # noqa: E402

MAX_BATCH = 20000
MAX_MOVIE = 400000
HISTOGRAM_SOURCES = ("cell-11", "cell-29")    # small enough to list every state exactly (M4)


class Lab:
    """The one session this server holds."""

    def __init__(self):
        self.lock = threading.Lock()
        self.session = None
        self.source = None
        self.listings = {}          # source name -> exact listing (M4), or "computing"

    def open(self, name, seed=1, temperature=1.0):
        state = open_source(name, ROOT)
        self.session = LabSession(state, name=name, seed=seed, temperature=temperature)
        self.source = name
        self.attach_histogram()
        return self.session.snapshot()

    def attach_histogram(self):
        """Give the session its histogram when the exact list of states is ready; start the
        listing in the background the first time (29-tile cell: about 20 s)."""
        name, session = self.source, self.session
        if name not in HISTOGRAM_SOURCES or session.histogram is not None:
            return
        listing = self.listings.get(name)
        if listing is None:
            self.listings[name] = "computing"
            start = open_source(name, ROOT)

            def work():
                from src.sampler.exact import list_states
                result = list_states(start, session.model)
                with self.lock:
                    self.listings[name] = result
                    if self.source == name:
                        self.attach_histogram()
            threading.Thread(target=work, daemon=True).start()
            return
        if listing == "computing":
            return
        session.histogram = StateHistogram(listing)
        session.histogram.restart(session, "opened" if not session.trials else "the exact list became ready")

    def histogram(self):
        name, session = self.source, self.session
        if name not in HISTOGRAM_SOURCES:
            return {"available": False, "why": "The exact list of states exists only for the 11- and 29-tile cells."}
        if session.histogram is None:
            return {"available": False, "why": "Listing every state of the cell exactly (M4), about 20 s…",
                    "computing": True}
        report = session.histogram.report(session.temperature)
        report["available"] = True
        report["n_events"] = len(session.events)
        return report


LAB_STATE = Lab()


class Console:
    """The annealing console of stage L4: up to two runs, A and B (src/lab/console.py)."""

    def __init__(self):
        self.runs = {}

    def run(self, label):
        if label not in ("A", "B"):
            raise ValueError("A run is called A or B.")
        if label not in self.runs:
            raise ValueError(f"Run {label} has not been started.")
        return self.runs[label]

    def new(self, data):
        label = data.get("label", "A")
        if label not in ("A", "B"):
            raise ValueError("A run is called A or B.")
        run = anneal_console.AnnealRun(
            cell=int(data.get("cell", 199)), seed=int(data.get("seed", 1)), start=data.get("start", "ideal"),
            hot_sweeps=int(data.get("hot_sweeps", 0)), rule=data.get("rule", "metropolis"),
            read_every=int(data.get("read_every", 1)), stages=data.get("stages", []), label=label)
        self.runs[label] = run
        return {"info": run.info(), "status": run.status(), "frame": run.frame(), "readings": list(run.readings)}

    def answer(self, run, new_readings, frame=True):
        out = {"status": run.status(), "readings": new_readings}
        if frame:
            out["frame"] = run.frame()
        return out

    def handle(self, path, data):
        if path == "/api/anneal/new":
            return self.new(data)
        if path == "/api/anneal/preset":
            return anneal_console.preset(data.pop("kind"), **data)
        if path == "/api/anneal/compare":
            return anneal_console.compare(self.run("A"), self.run("B"))
        if path == "/api/anneal/replay":
            result = anneal_console.replay(data["record"])
            return {"ok": result["ok"], "differences": result["differences"],
                    "final": result["run"].record()["final"]}
        run = self.run(data.get("label", "A"))
        if path == "/api/anneal/advance":
            sweeps = max(0, min(1_000_000, int(data.get("sweeps", 1))))
            if sweeps * run.n > 50_000_000:
                raise ValueError("At most 50 million attempts per request.")
            return self.answer(run, run.advance(sweeps), bool(data.get("frame", True)))
        if path == "/api/anneal/plan":
            run.set_plan(data["stages"])
            return self.answer(run, [], False)
        if path == "/api/anneal/zone":
            slots, how = run.zone_slots(data["how"])
            return {"slots": slots, "how": how}
        if path == "/api/anneal/brush":
            zone, slots = run.brush(data["how"], data["hot_beta"], int(data["sweeps"]), data.get("rest_beta"))
            out = self.answer(run, [], True)
            out["zone"], out["slots"] = zone, slots
            return out
        if path == "/api/anneal/peaks":
            return anneal_console.peaks(run)
        if path == "/api/anneal/phase":
            return anneal_console.spot_phase(run, [int(x) for x in data["m"]], float(data.get("radius", 2.5)))
        if path == "/api/anneal/frame":
            return self.answer(run, [], True)
        if path == "/api/anneal/record":
            return run.record(provenance(seeds=[run.config["seed"]],
                                         model="four-level, M6 runner on the compiled M5 sampler (lab L4)",
                                         note="saved from the lab's annealing console"))
        raise KeyError(path)


CONSOLE = Console()


class Obstacles:
    """The obstacle editor and ribbon view of stage L5: one layout or one run (src/lab/obstacle_lab.py)."""

    def __init__(self):
        self.run = None

    def layout(self, data):
        """A layout with its ribbons, before any move. Nothing is kept here: the page holds the list."""
        layout = obstacle_lab.Layout(data.get("base", "cell-521"), data.get("obstacles", []))
        frame = obstacle_lab.draw_frame(layout, obstacle_lab.OpenSampler(layout.state, 0.0, seed="layout"))
        return {"info": layout.info(), "frame": frame,
                "obstacles": [{"kind": ob["kind"], "shape": ob["shape"]} for ob in layout.obstacles]}

    def answer(self, new_readings):
        return {"status": self.run.status(), "readings": new_readings, "frame": self.run.frame()}

    def handle(self, path, data):
        if path == "/api/obstacle/m7":
            return {"layouts": obstacle_lab.m7_layouts()}
        if path == "/api/obstacle/layout":
            return self.layout(data)
        if path == "/api/obstacle/cooling":
            return {"stages": obstacle_lab.m7_cooling(int(data["size"]), data["schedule"])}
        if path == "/api/obstacle/replay":
            result = obstacle_lab.replay(data["record"])
            return {"ok": result["ok"], "differences": result["differences"], "final": result["run"].status()}
        if path == "/api/obstacle/start":
            self.run = obstacle_lab.ObstacleRun(
                data.get("base", "cell-521"), data.get("obstacles", []), data.get("seed", "lab-1"),
                data.get("start", "hot"), data.get("hot_sweeps"), data.get("read_every", 10), data.get("stages", []))
            return dict(self.answer(list(self.run.readings)), info=self.run.info())
        if self.run is None:
            raise ValueError("No run has been started.")
        if path == "/api/obstacle/advance":
            pieces, seconds = max(0, min(5000, int(data.get("pieces", 1)))), float(data.get("seconds", 30))
            first, stop = len(self.run.readings), time.monotonic() + min(seconds, 30)
            while pieces > 0 and not self.run.finished and time.monotonic() < stop:
                self.run.advance(1)     # one piece at a time: the time limit never cuts a piece
                pieces -= 1
            return self.answer(self.run.readings[first:])
        if path == "/api/obstacle/plan":
            self.run.set_plan(data["stages"])
            return self.answer([])
        if path == "/api/obstacle/damage":
            zone, slots = self.run.damage(float(data["reach"]), int(data["sweeps"]), data["rest_beta"])
            return dict(self.answer([]), zone=zone, vertices=len(slots))
        if path == "/api/obstacle/record":
            return self.run.record(provenance(seeds=[self.run.config["seed"]],
                                              model="four-level with pores and pins, M7 sampler (lab L5)",
                                              note="saved from the lab's obstacle editor"))
        raise KeyError(path)


OBSTACLES = Obstacles()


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
                        seeds=[lab.session.seed], model="four-level, M4 Metropolis sampler (lab L3)",
                        note="saved from the lab studio"), keyframes=keyframes))
                if self.path == "/api/panels":
                    return self._json(lab.session.panel())
                if self.path == "/api/measures":
                    return self._json(measures(lab.session))
                if self.path == "/api/histogram":
                    return self._json(lab.histogram())
            except Exception as error:  # report to the page, keep serving
                return self._json({"error": f"{type(error).__name__}: {error}"}, 500)
        self._json({"error": "unknown request"}, 404)

    def do_POST(self):
        lab = LAB_STATE
        pages = {"/api/anneal/": CONSOLE, "/api/obstacle/": OBSTACLES}
        page = next((p for prefix, p in pages.items() if self.path.startswith(prefix)), None)
        if page is not None:
            with lab.lock:
                try:
                    return self._json(page.handle(self.path, self._body()))
                except KeyError as error:
                    return self._json({"error": f"unknown request or missing field {error}"}, 400)
                except (ValueError, TypeError) as error:
                    return self._json({"error": f"{type(error).__name__}: {error}"}, 400)
                except Exception as error:
                    return self._json({"error": f"{type(error).__name__}: {error}"}, 500)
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
                                         None if until is None else int(until), bool(data.get("detail", True)))
                    return self._json(_with_panel({"events": evs, "checksum": _checksum(s)}, s, data))
                if self.path == "/api/movie":
                    attempts = max(1, min(MAX_MOVIE, int(data.get("attempts", 1000))))
                    temperature = data.get("temperature")
                    evs = s.movie(attempts, None if temperature is None else float(temperature))
                    return self._json(_with_panel({"events": evs, "checksum": _checksum(s)}, s, data))
                if self.path == "/api/histogram":
                    if s.histogram is not None and data.get("action") == "restart":
                        s.histogram.restart(s, "restarted by hand")
                    return self._json(lab.histogram())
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
