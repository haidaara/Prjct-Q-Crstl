"""Serve the portable studio on loopback and open it in Edge on Windows."""
import argparse
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import webbrowser

ROOT = Path(__file__).resolve().parents[1]


class StudioRequestHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        if Path(self.translate_path(self.path)).suffix.lower() in {".html", ".js", ".css"}:
            self.send_header("Cache-Control", "no-store")
        super().end_headers()


def open_studio(url):
    for variable in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        if directory := os.environ.get(variable):
            edge = Path(directory) / "Microsoft/Edge/Application/msedge.exe"
            if edge.is_file():
                subprocess.Popen([str(edge), url])
                return
    webbrowser.open(url)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    handler = partial(StudioRequestHandler, directory=str(ROOT))
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    except OSError as error:
        if error.errno not in (48, 98, 10048):
            raise
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    with server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Qcrystal Field Studio   {url}\nPress Ctrl+C to stop.", flush=True)
        if not args.no_open:
            open_studio(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

