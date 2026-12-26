"""What the first forms of changed pass lines of G01 to G46 give on the numbers in the committed records.

For gates/records/G01-G46_first_forms.md. Many lines were changed before their gate ran, so their first form was never
judged. The records keep enough numbers to judge it afterwards. Nothing is simulated here; every input is a file under
gates/records. "FAIL" is what the first form would have given on the data of the record, not a new verdict.

  python gates/diagnostics/first_forms.py            the first forms (kept as gates/records/logs/first_forms.log)
  python gates/diagnostics/first_forms.py check      every commit time and every file named in the table exists as written
"""
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.stats import chi2 as chi_square

RECORDS = Path(__file__).resolve().parents[1] / "records"


def record(name):
    return json.loads((RECORDS / f"{name}.json").read_text())


def lines(name, start=""):
    return [(l["name"], l["detail"], l["passed"]) for l in record(name)["lines"] if l["name"].startswith(start)]


def number(text, pattern):
    return float(re.search(pattern, text)[1])


def say(line, ok, text):
    print(f"[{'pass' if ok else 'FAIL'}] {line}: {text}")


def line_fit(x, y, e, at):
    """Straight line in x: ((slope, error), (value at ``at``, error), chi-square)."""
    a, y, e = np.stack([np.ones(len(x)), np.array(x)], axis=1), np.array(y), np.array(e)
    cov = np.linalg.inv((a.T / e ** 2) @ a)
    par = cov @ (a.T / e ** 2) @ y
    v = np.array([1, at])
    return (par[1], cov[1, 1] ** .5), (v @ par, (v @ cov @ v) ** .5), float((((y - a @ par) / e) ** 2).sum())


def g12():
    (_, text, _), = lines("G12", "7.")
    low, high = number(text, r"from ([\d.]+)"), number(text, r"to ([\d.]+);")
    say("G12 7, single ratios in 0.8 to 1.2 (first form asked it on 16,384 values)", 0.8 < low and high < 1.2, f"{low} to {high} on the 8,192 values of the present record")
    (_, text, _), = lines("first-runs/G12-run1", "7.")
    say("G12 7, first record", False, text)


def g23():
    all_lines = lines("G23")
    own = [n for n, d, _ in all_lines if "own check" in d]
    found = sum(p for *_, p in all_lines)
    say("G23, caught = a test fails on an assertion", False, f"{found - len(own)} of {len(all_lines)}; with the code's own check {found}; own check: {own}")


def g26():
    z = [abs(number(d, r"z ([-+][\d.]+)")) for n, d, _ in lines("G26", "B")]
    say("G26 B, |z| < 3.29", max(z) < 3.29, f"{len(z)} lines, largest |z| {max(z):.2f}")


def g27():
    r = lines("first-runs/G27-run1", "B")
    say("G27 B, ratio in 0.7 to 1.3", all(p for *_, p in r), f"{sum(p for *_, p in r)} of {len(r)}; " + "; ".join(f"{n}: {d}" for n, d, p in r if not p))
    now = {n for n, *_ in lines("G27")}
    print("       lines of the first record that are no longer judged: " + ", ".join(n for n, *_ in lines("first-runs/G27-run1") if n not in now))


def g29():
    z = [r["z"] for r in record("G29")["rows"]]
    total = sum(x * x for x in z)
    say("G29 A, |z| < 3.29", max(map(abs, z)) < 3.29, f"{len(z)} lines, largest |z| {max(map(abs, z)):.2f}")
    say("G29 B, chi-square with 10 degrees of freedom", chi_square.sf(total, 10) > 1e-3, f"{total:.1f}, p {chi_square.sf(total, 10):.3f}")


def g30():
    slope = {n[8:].strip(): abs(number(d, r"z ([-+][\d.]+)")) for n, d, _ in lines("G30", "A slope")}
    fit = {n[6:].strip(): d for n, d, _ in lines("G30", "A fit")}
    bad = [k for k, z in slope.items() if z >= 3.29 or "p nan" not in fit[k] and number(fit[k], r"p ([\d.e-]+)") <= 1e-3]
    say("G30 A, slope and fit as one line", not bad, f"{len(slope)} pairs, largest |z| {max(slope.values()):.2f}; no degree of freedom, silent in the first form: {[k for k, d in fit.items() if 'p nan' in d]}")


def g31():
    r = record("G31")

    def simpson(n, h):
        w, even = np.zeros(n + 1), n if n % 2 == 0 else n - 3
        for k in range(0, even, 2):
            w[k:k + 3] += np.array([1, 4, 1]) * h / 3
        if n % 2:
            w[n - 3:] += np.array([1, 3, 3, 1]) * 3 * h / 8
        return w

    def integral(e, e0, stride):
        p = e[::stride]
        w = simpson(len(p) - 1, 0.05 * stride)
        w[-1] += 0.5
        return float(w @ (p[:, 0] - e0)), float(np.sqrt(((w * p[:, 1]) ** 2).sum()))

    text = {n: d for n, d, _ in lines("G31")}
    for cell, curve in r["curves"].items():
        e = np.array([m[:2] for m in curve], float)
        e0 = 4 if cell == "s2u" else 2
        fine, coarse, text_coarse = (integral(e, e0, s) for s in (1, 2, 4))
        gap, gap_text = abs(fine[0] - coarse[0]) / fine[1], abs(coarse[0] - text_coarse[0]) / coarse[1]
        say(f"G31 step, {cell}: grids of step 0.05 and 0.1 differ by less than the statistical error", gap < 1, f"{fine[0]:.5f}({fine[1]:.5f}) and {coarse[0]:.5f}, {gap:.2f} errors; grids 0.1 and 0.2 of the protocol: {gap_text:.2f} errors")
        if f"A {cell}" in text:
            want = number(text[f"A {cell}"], r"exact ln ratio ([\d.]+)")
            say(f"G31 A, {cell}: against the exact ln ratio, |z| < 3.29", abs(fine[0] - want) < 3.29 * fine[1], f"z {(fine[0] - want) / fine[1]:+.2f}")
    for n, d in text.items():
        if n.startswith("B"):
            p = number(d, r"chi-square law ([\d.e-]+)")
            say(f"G31 {n}: chi-square with 3 degrees of freedom", p > 1e-3, f"p {p}")


def g33():
    for row in record("G33")["sets"] if "sets" in record("G33") else record("G33")["rows"]:
        z = np.array(list(row["z"].values()))
        total = float((z ** 2).sum())
        name = f"G33 {row['line']} {row['kind']} beta {row['beta']}"
        say(f"{name}: every |z| < 3.29", abs(z).max() < 3.29, f"{len(z)} differences, largest |z| {abs(z).max():.2f}")
        say(f"{name}: all z^2 as one chi-square", chi_square.sf(total, len(z)) > 1e-3, f"{total:.1f} on {len(z)}, p {chi_square.sf(total, len(z)):.3f}")
        say(f"{name}: one T^2 of dimension 40", row["p_joint"] > 1e-3, f"p {row['p_joint']:.3f}")


def g34():
    z = [abs(number(d, r"z ([-+][\d.]+)")) for _, d, _ in lines("G34", "A")]
    say("G34 A, |z| < 3.29", max(z) < 3.29, f"{len(z)} lines, largest |z| {max(z):.2f}")
    for beta in ("1.0", "2.0"):
        (_, fit, _), (_, limit, _) = lines("G34", f"B beta {beta}")
        p, z = number(fit, r"chi-square law ([\d.e-]+)"), number(limit, r"z ([-+][\d.]+)")
        say(f"G34 B beta {beta}, fit and intercept as one line", p > 1e-3 and abs(z) < 3.29, f"fit p {p:.3g}, z {z:+.2f}")


def g35():
    p = {n: number(d, r"chi-square law ([\d.e-]+)") for n, d, _ in lines("G35", "A")}
    z = {n: abs(number(d, r"z ([-+][\d.]+)")) for n, d, _ in lines("G35", "B")}
    say("G35 A, chi-square law", min(p.values()) > 1e-3, f"{len(p)} lines, smallest p {min(p.values())} ({min(p, key=p.get)})")
    say("G35 B, |z| < 3.29", max(z.values()) < 3.29, f"{len(z)} lines, largest |z| {max(z.values()):.2f}")


def g36():
    log_tau = next(iter(record("G36")["log_tau"].values()))
    betas = (3.0, 3.5, 4.0, 4.5)
    for n, last in ((76, (4.5, 5.0)), (199, (4.0, 4.5))):
        (s, e), _, _ = line_fit(betas, *zip(*(log_tau[f"{n}/{b}"][:2] for b in betas)), 0)
        say(f"G36 B, {n} tiles, protocol of 17:19: slope over beta 3 to 4.5 is 2, |z| < 3.29", abs(s - 2) < 3.29 * e, f"{s:.4f}({e:.4f}), z {(s - 2) / e:+.2f}")
        (a, ea), (b, eb) = (log_tau[f"{n}/{b}"][:2] for b in last)
        s, e = (b - a) / 0.5, math.hypot(ea, eb) / 0.5
        say(f"G36 B, {n} tiles, amendment of 18:30: slope between beta {last[0]} and {last[1]} is 2", abs(s - 2) < 3.29 * e, f"{s:.4f}({e:.4f}), z {(s - 2) / e:+.2f}")


def g37():
    size = record("G37")["size"]
    for beta in ("1.0", "2.0"):
        cells = (76, 199, 521, 1364, 3571)
        _, (p, ep), chi2 = line_fit([1 / n for n in cells], *zip(*(size[f"{n}/{beta}"][:2] for n in cells)), 1 / 9349)
        v, ev = size[f"9349/{beta}"][:2]
        z = (v - p) / math.hypot(ep, ev)
        say(f"G37 C beta {beta}, 9,349 tiles predicted from all five cells, |z| < 3.29", abs(z) < 3.29, f"predicted {p:.6f}({ep:.6f}), found {v:.6f}({ev:.6f}), z {z:+.1f}; fit chi2 {chi2:.1f} on 3")
    for n, d, _ in lines("G37", "D error bar"):
        x = number(d, r"error x ([\d.]+)")
        say(f"G37 {n}: error within 15% of that read every sweep", abs(x - 1) < 0.15, f"error x {x}")


def f1b():
    p = {n: number(d, r"chi-square law ([\d.e-]+)") for n, d, _ in lines("F1b", "A")}
    say("F1b A, chi-square law", min(p.values()) > 1e-3, f"{len(p)} lines, smallest p {min(p.values())}")


def f2():
    log = (RECORDS / "logs" / "F2_M7.log").read_text().splitlines()
    p = [min(map(float, re.findall(r"([\d.e-]+) \(x[12]\)", l))) for l in log if re.match(r"\[.{4}\] D clean", l)]
    z = [abs(float(re.search(r"z ([-+][\d.]+)", l)[1])) for l in log if re.match(r"\[.{4}\] C clean", l)]
    say("F2 D on the clean cell, p > 0.001", min(p) > 1e-3, f"{len(p)} temperatures, smallest p {min(p)}")
    say("F2 C on the clean cell, |z| < 3.29", max(z) < 3.29, f"{len(z)} slopes, largest |z| {max(z):.2f}")
    c, d = lines("F2_M7", "C"), lines("F2_M7", "D")
    say("F2 C, judged only where D passes", all(ok for *_, ok in c), f"D passes {sum(ok for *_, ok in d)} of {len(d)}, so the same {len(c)} lines are judged in both forms: {sum(ok for *_, ok in c)} pass")


def common_rule():
    """Stage 4 and G26: |z| < 3.29 became Student's p > 0.001, which is wider for few chains. Did that save a line?"""
    for name in ("F1b", "G26", "G29", "G30", "G31", "G32", "G33", "G34", "G35", "G36", "G37", "G37E2"):
        found = [(abs(float(z)), n) for n, d, ok in lines(name) if ok and not n.startswith("P ") for z in re.findall(r"(?<![A-Za-z])z ([-+]?\d+\.\d+)", d)]
        if found:
            say(f"{name}, all passing lines with a z, |z| < 3.29", max(found)[0] < 3.29, f"{len(found)} values, largest {max(found)[0]:.2f} ({max(found)[1]})")


def check():
    text = (RECORDS / "G01-G46_first_forms.md").read_text()
    git = lambda *a: subprocess.run(["git", *a], cwd=RECORDS, capture_output=True, text=True, check=True, env={**os.environ, "TZ": "UTC"}).stdout.strip()
    pairs = sorted(set(re.findall(r"`([0-9a-f]{7})`, (\d\d Dec \d\d:\d\d:\d\d)", text)))
    bare = set(re.findall(r"`([0-9a-f]{7})`", text)) - {c for c, _ in pairs}
    for commit, when in pairs:
        true = git("show", "-s", "--date=format-local:%d Dec %H:%M:%S", "--format=%cd", commit)
        if true != when:
            print(f"[FAIL] {commit}: {when} in the table, {true} in git")
    print(f"{len(pairs)} commits with their times compared with git; named without a time: {sorted(bare)}")
    files = sorted(set(re.findall(r"`([\w./-]+\.(?:json|log|txt|md|py))`", text)))
    root = RECORDS.parents[1]
    missing = [f for f in files if not any((base / f).exists() for base in (RECORDS, root, root / "gates", root / "gates" / "protocols"))]
    print(f"{len(files)} files named, missing: {missing}")


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        sys.exit(check())
    for gate in (common_rule, g12, g23, g26, g27, g29, g30, g31, g33, g34, g35, g36, g37, f1b, f2):
        gate()
