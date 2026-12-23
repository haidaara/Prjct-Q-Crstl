"""M5: longer chains for the points of the scan that were not trusted.

Protocol (docs/m5/exit-test.md, Sec. 2.4): a point that is not trusted is rerun longer with
new seeds, and both the first and the second outcome are recorded. The exit test of the scan
left two points without a plateau for the longest wave in six of eight chains: 1,364 and 3,571
tiles at beta = 3.5 (reduced runs of 4,000 readings, about 1,000 to 1,700 correlation times of
that wave; the calibration finds the plateau in only 70 to 95% of runs of that length).

Here: eight new chains per point (seeds 8 to 15, the same kinds of start as seeds 0 to 7),
16,000 readings each at the same spacing. The line of the exit test stays failed; this is the
second outcome.

  python scripts/m5/rerun_untrusted.py
"""
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.m5.analysis import point  # noqa: E402
from scripts.m5.common import ROOT, Log, run_chain_job  # noqa: E402
from scripts.m5.production import chain_settings, load_times  # noqa: E402

POINTS = [(1364, 3.5), (3571, 3.5)]
SAMPLES = 16000


def settings(tiles, beta, seed, times):
    s = chain_settings(tiles, beta, seed % 8, times)     # kind of start as in the scan
    s.update(seed=seed, samples=SAMPLES)
    return s


def show(log, name, p):
    wave = p["modes"][0]["power"]
    log.say(f"    {name}: e = {p['e']['mean']:.6f}({p['e']['error']:.6f}), plateau in {p['e']['n_trusted']} of 8; "
            f"W2 = {p['W2']['mean']:.5f}({p['W2']['error']:.5f}), plateau in {p['W2']['n_trusted']} of 8; "
            f"longest wave: power {wave['mean']:.4f}({wave['error']:.4f}), plateau in {wave['n_trusted']} of 8, "
            f"tau_int {wave['tau'] * p['every']:.0f} sweeps, Q = {wave['Q']:.2f}")


def main():
    log = Log()
    log.say("M5: second outcome for the points of the scan without a plateau (protocol Sec. 2.4)")
    times = load_times()
    jobs = {pt: [settings(*pt, seed, times) for seed in range(8, 16)] for pt in POINTS}
    with Pool(4) as pool:
        pool.map(run_chain_job, sorted((s for js in jobs.values() for s in js), key=lambda s: s["tiles"]),
                 chunksize=1)
    for pt in POINTS:
        first = point([chain_settings(*pt, seed, times) for seed in range(8)])
        second = point(jobs[pt])
        log.say(f"\n  {pt[0]} tiles, beta {pt[1]}: readings {first['every']} sweeps apart")
        show(log, f"first  ({first['samples']} readings)", first)
        show(log, f"second ({second['samples']} readings)", second)
        a, b = first["modes"][0]["power"], second["modes"][0]["power"]
        z = (a["mean"] - b["mean"]) / (a["error"] ** 2 + b["error"] ** 2) ** 0.5
        ze = (first["e"]["mean"] - second["e"]["mean"]) / (first["e"]["error"] ** 2 + second["e"]["error"] ** 2) ** 0.5
        zw = (first["W2"]["mean"] - second["W2"]["mean"]) / (first["W2"]["error"] ** 2 + second["W2"]["error"] ** 2) ** 0.5
        log.line("longer chains: plateau and closed window for the longest wave in at least six of eight",
                 b["trusted"], f"{b['n_trusted']} of 8")
        log.line("first and second outcome agree within 3 combined errors (energy, width, longest wave)",
                 max(abs(z), abs(ze), abs(zw)) < 3, f"z = {ze:+.2f}, {zw:+.2f}, {z:+.2f}")
    log.say(f"\n{log.passed} of {log.passed + log.failed} lines pass.")
    log.save(ROOT / "docs" / "m5" / "logs" / "rerun_untrusted.log")


if __name__ == "__main__":
    main()
