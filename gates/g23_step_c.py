"""G23, step (c): B33 and B34 as they read after the refactor of M5's analysis (stiffness_and_slope and
zero_width in scripts/m5/analysis.py). Each wrong copy must fail tests/doors/test_surviving_copies.py on
an assertion; the unchanged tree must pass it. The patches B33 and B34 themselves stay as they were run.

  python gates/g23_step_c.py
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from common import ROOT

FILE = "scripts/m5/analysis.py"
COPIES = {"unchanged": ("", ""),
          "B33": ("return 1 / (2 * math.pi * value)", "return 1 / (math.pi * value)"),
          "B34": ('return cold["W2"]["mean"], cold["W2"]["error"]', 'return 0.8225863, cold["W2"]["error"]'),
          "thermal width without the error of W0": ("math.hypot(width[1], zero[1])", "width[1]")}

if __name__ == "__main__":
    for name, (old, new) in COPIES.items():
        with tempfile.TemporaryDirectory(prefix="g23c_") as folder:
            for part in ("src", "scripts", "tests"):
                shutil.copytree(ROOT / part, Path(folder) / part, ignore=shutil.ignore_patterns("__pycache__"))
            path = Path(folder) / FILE
            text = path.read_text()
            if old and text.count(old) != 1:
                raise SystemExit(f"{name}: the text to change is not there once")
            path.write_text(text.replace(old, new) if old else text)
            p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/doors/test_surviving_copies.py"],
                               cwd=folder, capture_output=True, text=True)
            print(f"{name}: {p.stdout.strip().splitlines()[-1]}")
            for line in re.findall(r"^(?:FAILED|ERROR) .*|^E  +(?:assert|Assert).*", p.stdout, re.M):
                print(f"    {line.strip()[:180]}")
