"""The lab's own server (lab-studio/tools/serve_lab.py) for G45P, with one addition: every event carries the engine's checksum after it, under
the key "gate". The page does not read that key. Nothing else is changed.  Run by gates/g45p_page.cjs."""
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.lab.session import LabSession, checksum  # noqa: E402

finish = LabSession._finish


def with_checksum(self, ev, changed):
    if changed or getattr(self, "_gate", None) is None:
        self._gate = checksum(self.state)
    ev = finish(self, ev, changed)
    ev["gate"] = self._gate
    return ev


LabSession._finish = with_checksum
sys.argv[0] = str(ROOT / "lab-studio" / "tools" / "serve_lab.py")
runpy.run_path(sys.argv[0], run_name="__main__")
