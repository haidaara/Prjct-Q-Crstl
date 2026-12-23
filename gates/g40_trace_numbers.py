"""G40. Sixty numbers drawn at random from the result summaries, traced to a log line.

Summaries: docs/m4/M4-result-summary.md, docs/m5/M5-result-summary.md, docs/m6/M6-result-summary.md,
docs/m7/M7-result-summary.md (M1-M3 and the pilot have exit-test records but no result summary).
Numbers: every token with a decimal point, or of three or more digits, that is not a date, a year,
a section or figure number ("Sec. 3.9", "Fig. 22", "Eq. 6.11"), a commit hash or part of a file
name. 60 are drawn with random.Random("G40") (15 per summary).
Tracing, automatic first: the token appears verbatim in a log of the same milestone
(docs/<m>/logs/*.log, exit-test.md, research-note.md excluded), or some number stored in the
milestone's JSON logs rounds to it at the quoted number of decimals (also x100 for percentages).
Tokens not traced automatically are listed; each is then traced by hand from the logs (the
record gives the log line or the computation), or marked untraced.
Pass line (fixed before the run): all 60 traced, and each equal to the digits quoted.
This script does the draw and the automatic part and writes gates/records/G40_draw.json.
"""
import json
import random
import re
from pathlib import Path

from common import ROOT, Gate

SUMMARIES = {"m4": "docs/m4/M4-result-summary.md", "m5": "docs/m5/M5-result-summary.md",
             "m6": "docs/m6/M6-result-summary.md", "m7": "docs/m7/M7-result-summary.md"}
TOKEN = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+\.\d+|\d{3,})(?![\w])")
SKIP_BEFORE = re.compile(r"(Sec\.|Section|Fig\.|Figs\.|Eq\.|Eqs\.|record|part|Part|rev|PR|note|notes|p\.|pp\.|Table)\s*$")


def tokens(text):
    out = []
    for m in TOKEN.finditer(text):
        tok = m.group(1)
        before = text[max(0, m.start() - 12):m.start()]
        after = text[m.end():m.end() + 3]
        if SKIP_BEFORE.search(before) or re.fullmatch(r"(19|20)\d\d", tok) or after.startswith((".py", ".md", ".log", "/")):
            continue
        if re.search(r"[0-9a-f]{7}", text[max(0, m.start() - 8):m.end() + 8]) and not re.fullmatch(r"[\d.,]+", text[max(0, m.start() - 1):m.end() + 1].strip("( )")):
            continue
        out.append((tok, text[max(0, m.start() - 60):m.end() + 40].replace("\n", " ")))
    return out


def json_numbers(obj, out):
    if isinstance(obj, dict):
        for v in obj.values():
            json_numbers(v, out)
    elif isinstance(obj, list):
        for v in obj:
            json_numbers(v, out)
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        out.append(float(obj))


def traced(tok, logs_text, numbers):
    if tok in logs_text:
        return "verbatim in a log"
    value = float(tok.replace(",", ""))
    decimals = len(tok.split(".")[1]) if "." in tok else 0
    for x in numbers:
        for scale in (1, 100):
            if round(x * scale, decimals) == value:
                return f"JSON number {x!r}" + (" x100" if scale == 100 else "")
    return None


if __name__ == "__main__":
    rng = random.Random("G40")
    draw = []
    for m, path in SUMMARIES.items():
        text = (ROOT / path).read_text()
        toks = tokens(text)
        logs = ROOT / "docs" / m / "logs"
        logs_text = "\n".join(p.read_text(errors="replace") for p in sorted(logs.glob("*.log")))
        logs_text += "\n" + (ROOT / "docs" / m / "exit-test.md").read_text()
        numbers = []
        for p in sorted(logs.glob("*.json")):
            try:
                json_numbers(json.loads(p.read_text()), numbers)
            except json.JSONDecodeError:
                pass
        for tok, context in rng.sample(toks, 15):
            draw.append({"milestone": m, "token": tok, "context": context, "auto": traced(tok, logs_text, numbers)})
    (ROOT / "gates" / "records" / "G40_draw.json").write_text(json.dumps(draw, indent=1))
    auto = sum(1 for d in draw if d["auto"])
    print(f"{auto} of {len(draw)} traced automatically")
    for d in draw:
        if not d["auto"]:
            print(f"  {d['milestone']}: {d['token']!r}  ...{d['context']}...")
