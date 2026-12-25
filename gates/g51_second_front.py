"""G51. The moving front built a second way, and other random number generators (gates/protocols/m8.md).

A. A staircase front from M5's kernel alone. Zone of a vertex = whole number of edge lengths between it and the seed line
   (both sides), made anew after every piece of 1 / (8 v) sweeps; beta of a zone = profile at the middle of the zone and
   of the piece. FastSampler.run_general(betas=, zone=): the picked vertex decides. No strip. The front starts with the hot
   end of its ramp at y = 4 (cold end at 4 - w). Against FrontSampler(seed_strip=0) from the same 40 hot starts (set g51 of
   gates/m8_hot_starts.py). Seeds: gates/m8/G51/stair/<v>/<k> and gates/m8/G51/front/<v>/<k>.
   ``places`` finds the mismatches of either sampler from its arrays: on every 2-3 edge the two tiles beside it are found from
   the next edges at its lower end, and the arrows they ask for are compared (ribbons.sigma); their number must equal the
   energy the sampler carries. Bins and zones as in M8: Y = 30 to 68, places closer than 7 left out.
   Lines: ratio staircase / front, paired over hot starts, near (D 0 to 10) and mid (10 to 30), v = 0.03 and 0.3: within 5%
   beyond three standard errors.
B. The production condition front v = 0.1, w = 10, cold 6 through M8's own runner in copies of the tree whose kernel.c draws from
   another generator (machinery of G26): PCG-XSL-RR 128/64 (G26's number 4), and the Mersenne Twister, which G26 had only in the
   Python sampler (its number 2), written here into the kernel as MT19937-64 and compared with the reference numbers of its
   authors. Production hot starts 0 to 39, seeds gates/m8/G51/gen/<generator>/<k>. kernel_front.c of a copy includes the
   copy's kernel.c. Lines: density near, mid, energy after settling against the production runs: Welch p > 0.001.

Fine (reported, not judged; m8.md, outcome of A): v = 0.3, the same 40 hot starts, new run seeds gates/m8/G51/<how>/0.3/<k>/<r> for the front, the staircase
   and a staircase twice as fine (zones of half an edge length, pieces of 1 / (16 v) sweeps). r = 1 to 5 is what the protocol asks for; r = 1 to 20 stands
   beside it, because five leave three errors near 3% and a run takes seconds (runner's choice, before the runs). Errors from the 40 means per start.

Run:  python gates/g51_second_front.py a [WORKERS] | b [WORKERS] | fine [WORKERS [front,stair,fine]] | close
      (python gates/g51_second_front.py child <generator> <hot folder> <file> WORKERS: inside a copy)
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

import m8_hot_starts as H
import m8_tools as T
from common import P_LINE, ROOT, Gate
from src.lattice.state import E_PAR
from src.measures import ribbons as R

OUT = T.STORE / "G51"
SPEEDS, W, COLD, START = (0.03, 0.3), 10.0, 6.0, 4.0 - 10.0
FIRST, LAST, PIECES, EDGE = 30, 68, 8, 7.0
CONDITION = "front_w55_v0.1_w10_c6"


# ------------------------------------------------------------------------------------------- A
class Across:
    """Distances from the seed line, from the periods and the labels alone."""

    def __init__(self, periods):
        e = np.array(E_PAR)
        u, v = (np.array(p, float) @ e for p in periods)
        normal = np.array([-u[1], u[0]]) / np.hypot(*u)
        self.breadth, self.height, self.along = float(np.hypot(*u)), float(abs(v @ normal)), e @ normal

    def __call__(self, s):
        return np.abs(s - self.height * np.floor(s / self.height + 0.5))


def _arrow_table():
    """[family f][how many tenths of a turn to the next edge]: arrow a tile asks for on the 2-3 edge +e_f, seen from its
    lower end; first index 0 for the tile on the left (next edge counted anticlockwise), 1 for the one on the right."""
    out = np.zeros((2, 5, 10), int)
    for f in range(5):
        for turn in range(1, 5):
            for side, d in ((0, (2 * f + turn) % 10), (1, (2 * f - turn) % 10)):
                g, base = (d // 2, True) if d % 2 == 0 else (((d + 5) % 10) // 2, False)
                out[side, f, turn] = R.sigma(f, g, rung_at_base=base)
    return out


ARROWS = _arrow_table()


def places(s, across):
    """Distance from the seed line of the middle of every mismatched edge."""
    has = s.nb >= 0
    low, d = np.nonzero(has[:, ::2] & (s.idx == 2)[:, None])
    turn = np.zeros((2, len(low)), int)
    for t in range(4, 0, -1):
        turn[0][has[low, (2 * d + t) % 10]] = t
        turn[1][has[low, (2 * d - t) % 10]] = t
    if turn.min() < 1:
        raise AssertionError("an edge without a tile on one side")
    bad = ARROWS[0, d, turn[0]] != ARROWS[1, d, turn[1]]
    if bad.sum() != s.energy:
        raise AssertionError(f"{bad.sum()} mismatches found, energy {s.energy}")
    return across(s.coord[low[bad]] @ across.along + across.along[d[bad]] / 2)


def staircase(s, v, across, read, step=1.0, pieces=PIECES):
    zones = int(across.height / 2 / step) + 1
    middle = (np.arange(zones) + 0.5) * step
    done, first = 0, s.attempts
    for i in range(round(pieces * (LAST - START))):
        zone = np.minimum(np.floor(across(s.coord @ across.along) / step).astype(np.int32), zones - 1)
        y_cold = START + (i + 0.5) / pieces
        betas = COLD * np.clip((y_cold + W - middle) / W, 0.0, 1.0)
        upto = round((i + 1) / (pieces * v) * s.n)
        s.run_general(upto - done, betas=[float(b) for b in betas], zone=zone)
        done = upto
        if (i + 1) % pieces == 0:
            read(START + (i + 1) // pieces)
    assert s.attempts - first == done


def front(s, v, across, read):
    from src.sampler.fast.front import moving_front
    s.begin()
    for y_cold in range(int(START) + 1, LAST + 1):
        s.run_to((y_cold - START) / v, moving_front(COLD, v, W, start=START))
        read(y_cold)


def one_a(job):
    from src.lattice.long_cells import long_cell
    from src.sampler.fast import FastSampler
    from src.sampler.fast.front import FrontSampler
    t0 = time.time()
    state = long_cell(*H.W55)
    s = FastSampler(state, 0.0, seed=job["seed"]) if job["how"] in ("stair", "fine") else FrontSampler(state, 0.0, seed=job["seed"], seed_strip=0.0)
    H.load("g51", job["hot"], s)
    across = Across(s.periods)
    behind = [[] for _ in range(LAST - 4)]                   # M8's list: entry j - 1 at Y = 4 + j

    def read(y_cold):
        if y_cold >= FIRST:
            y = places(s, across)
            d = y_cold - y[y > EDGE]
            behind[int(y_cold) - 5] = np.bincount(np.floor(d[d >= 0]).astype(int), minlength=1).tolist()
    if job["how"] == "fine":
        staircase(s, job["v"], across, read, 0.5, 2 * PIECES)
    else:
        (staircase if job["how"] == "stair" else front)(s, job["v"], across, read)
    s.verify()
    return {**job, "behind": behind, "energy": s.energy, "sweeps": s.attempts / s.n, "seconds": round(time.time() - t0, 1)}


def jobs_a(how, v):
    return [{"seed": f"gates/m8/G51/{how}/{v:g}/{k}", "hot": k, "how": how, "v": v} for k in range(T.RUNS)]


def part_a(workers):
    for v in SPEEDS:
        for how in ("stair", "front"):
            rows = T.run_all(one_a, jobs_a(how, v), OUT / f"{how}_{v:g}.jsonl", workers, progress=False)
            print(how, v, len(rows), "runs, seconds", round(sum(r["seconds"] for r in rows)), flush=True)


def fine(workers, only=None, v=0.3, seeds=20):
    """Ratios with errors from the 40 means per start, for r = 1..5 and r = 1..20, and the profile behind the cold edge bin by bin."""
    g, out, rows = T.geometry(T.production()), {}, {}
    for how in only or ("front", "stair", "fine"):
        jobs = [{"seed": f"gates/m8/G51/{how}/{v:g}/{k}/{r}", "hot": k, "how": how, "v": v} for r in range(1, seeds + 1) for k in range(T.RUNS)]
        rows[how] = T.run_all(one_a, jobs, OUT / f"more_{how}_{v:g}.jsonl", workers, progress=False)
        print(f"{how}: {len(rows[how])} runs, {sum(x['seconds'] for x in rows[how]):.0f} s", flush=True)
    if only:                                                 # a part made on another machine; it is counted where all three are
        return
    for many in (5, seeds):
        for zone, z in (("near", T.NEAR), ("mid", T.MID)):
            mean = {how: np.array([T.front_zone(x, g, z) for x in rows[how][:many * T.RUNS]]).reshape(many, T.RUNS).mean(axis=0) for how in rows}
            line = {}
            for a, b in (("stair", "front"), ("fine", "front"), ("fine", "stair")):
                ratio, error = T.paired_ratio(mean[a], mean[b])
                line[f"{a} over {b}"] = (ratio, error)
            out[f"{many} seeds, {zone}"] = line
            print(f"  {many} seeds per start, {zone}: front {mean['front'].mean():.3f} per 1,000 tiles; "
                  + "; ".join(f"{k} {r:.4f}({e:.4f})" for k, (r, e) in line.items()), flush=True)
            r, e = line["fine over front"]
            print(f"    fine staircase more than 2% off beyond three errors: {abs(r - 1) - 3 * e > 0.02}; three errors {3 * e:.1%}")
            nearer = np.abs(mean["stair"].mean() - mean["front"].mean()) - np.abs(mean["fine"].mean() - mean["front"].mean())
            d = mean["stair"] - mean["fine"]
            print(f"    nearer to the front than the coarse one by {nearer:.3f}, error of their difference {d.std(ddof=1) / len(d) ** 0.5:.3f}")
    (OUT / "fine.json").write_text(json.dumps(out, indent=1))


# ------------------------------------------------------------------------------------------- B
MT = """    /* MT19937-64 (Matsumoto and Nishimura 2004, mt19937-64.c: init_genrand64, init_by_array64, genrand64_int64).
     * A stream freshly filled by qc_seed gives its four words as the key; its place in the table is then kept in s. */
    enum { NN = 312, MM = 156, STREAMS = 4096 };
    static uint64_t table[STREAMS][NN];
    static int at[STREAMS], used = 0;
    const uint64_t mark = 0x4d54313939333736ULL;
    if (s[0] != mark || s[2] != ~s[1] || s[1] >= (uint64_t)used) {
        if (used == STREAMS) __builtin_trap();
        uint64_t *m = table[used];
        m[0] = 19650218ULL;
        for (int i = 1; i < NN; i++) m[i] = 6364136223846793005ULL * (m[i - 1] ^ (m[i - 1] >> 62)) + (uint64_t)i;
        int i = 1, j = 0;
        for (int k = NN; k; k--) {
            m[i] = (m[i] ^ ((m[i - 1] ^ (m[i - 1] >> 62)) * 3935559000370003845ULL)) + s[j] + (uint64_t)j;
            i++; j++;
            if (i >= NN) { m[0] = m[NN - 1]; i = 1; }
            if (j >= 4) j = 0;
        }
        for (int k = NN - 1; k; k--) {
            m[i] = (m[i] ^ ((m[i - 1] ^ (m[i - 1] >> 62)) * 2862933555777941757ULL)) - (uint64_t)i;
            i++;
            if (i >= NN) { m[0] = m[NN - 1]; i = 1; }
        }
        m[0] = 1ULL << 63;
        at[used] = NN;
        s[0] = mark; s[1] = (uint64_t)used; s[2] = ~s[1];
        used++;
    }
    const int me = (int)s[1];
    uint64_t *m = table[me];
    if (at[me] >= NN) {
        for (int i = 0; i < NN; i++) {
            const uint64_t y = (m[i] & 0xFFFFFFFF80000000ULL) | (m[(i + 1) % NN] & 0x7FFFFFFFULL);
            m[i] = m[(i + MM) % NN] ^ (y >> 1) ^ ((y & 1) ? 0xB5026F5AA96619E9ULL : 0ULL);
        }
        at[me] = 0;
    }
    uint64_t x = m[at[me]++];
    x ^= (x >> 29) & 0x5555555555555555ULL;
    x ^= (x << 17) & 0x71D67FFFEDA60000ULL;
    x ^= (x << 37) & 0xFFF7EEE000000000ULL;
    x ^= x >> 43;
    return x;
"""
MT_KEY = (0x12345, 0x23456, 0x34567, 0x45678)                # the key of the authors' mt19937-64.out.txt
MT_FIRST = (7266447313870364031, 4946485549665804864)


def draw(tree, words, count):
    """The first uniform numbers that the kernel of a tree makes from four words of a stream."""
    code = ("import ctypes, json, sys, numpy as np; from src.sampler.fast import library; L = library(); "
            "a = np.array(json.loads(sys.argv[1]), np.uint64); b = a.copy(); o = np.zeros(1, np.int32); u = np.zeros(int(sys.argv[2])); "
            "p = lambda x: x.ctypes.data_as(ctypes.c_void_p); L.qc_draw.argtypes = None; "
            "L.qc_draw(2, p(b), p(a), 0, p(o), len(u), p(u)); print(json.dumps(u.tolist()))")
    r = subprocess.run([sys.executable, "-c", code, json.dumps([int(w) for w in words]), str(count)], cwd=tree, capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def child(generator, hot, target, workers):
    import src.sampler.fast as fast
    assert Path(fast.__file__).resolve().is_relative_to(Path.cwd().resolve())
    one_b.module = T.production(hot=lambda name, k: Path(hot) / f"{name}-{k}.npz")
    one_b.module.cell("w55")
    jobs = [{"cell": "w55", "hot": k, "seed": f"gates/m8/G51/gen/{generator}/{k}", "kind": "front", "v": 0.1, "w": W, "cold": COLD,
             "rule": "metropolis"} for k in range(T.RUNS)]
    rows = T.run_all(one_b, jobs, Path(target), workers, progress=False)
    print(generator, len(rows), "runs; checks broken in", [r["seed"] for r in rows if not all(r["checks"].values())])


def one_b(spec):
    return one_b.module.one_run(spec)


def part_b(workers):
    import shutil

    import g26_generators as G26
    from g52_fair_control import hot_file
    hot = hot_file("w55", 0).parent
    record = {}
    for name, body in (("pcgkernel", G26.PCG), ("mt19937", MT)):
        tree = G26.tree(body)
        if name == "mt19937":
            got, want = draw(tree, MT_KEY, 2), [(x >> 11) / 2.0 ** 53 for x in MT_FIRST]
            record[name] = {"reference numbers": got == want}
            if got != want:
                raise SystemExit(f"MT19937-64 does not give its authors' numbers: {got}, {want}")
        subprocess.run([sys.executable, "gates/g51_second_front.py", "child", name, str(hot), str(OUT / f"gen_{name}.jsonl"), str(workers)],
                       cwd=tree, check=True)
        libraries = sorted(p.name for p in (tree / "src/sampler/fast/_build").glob("kernel_front*"))
        record.setdefault(name, {})["library"] = libraries
        shutil.rmtree(tree)
    (OUT / "b.json").write_text(json.dumps(record, indent=1))
    print(record)


# ------------------------------------------------------------------------------------------- record
def close():
    gate = Gate("G51", "The front built a second way, and other generators")
    g = T.geometry(T.production())
    for v in SPEEDS:
        a, b = (T.run_all(None, jobs_a(how, v), OUT / f"{how}_{v:g}.jsonl", 1) for how in ("stair", "front"))
        for zone, z in (("near", T.NEAR), ("mid", T.MID)):
            x, y = ([T.front_zone(r, g, z) for r in rows] for rows in (a, b))
            ratio, error = T.paired_ratio(x, y)
            gate.line(f"A v {v:g} {zone}", T.within(ratio, error, 0.05),
                      f"staircase {np.mean(x):.2f}, front {np.mean(y):.2f} per 1,000 tiles, ratio {ratio:.4f}({error:.4f}); three errors {3 * error:.0%}, "
                      f"not excluded by them: a difference of {abs(ratio - 1) + 3 * error:.0%}")
    if (OUT / "b.json").exists():
        theirs = T.stored(CONDITION)
        for name in ("pcgkernel", "mt19937"):
            mine = [json.loads(x) for x in (OUT / f"gen_{name}.jsonl").read_text().splitlines()]
            if len(mine) != T.RUNS:
                raise SystemExit(f"{name}: {len(mine)} runs")
            for what, get in (("density near", lambda r: T.front_zone(r, g, T.NEAR)), ("density mid", lambda r: T.front_zone(r, g, T.MID)),
                              ("energy after settling", lambda r: r["settled"]["E"])):
                x, y = [get(r) for r in mine], [get(r) for r in theirs]
                p, (m, dm), (n, dn) = T.welch(x, y), T.mean_error(x), T.mean_error(y)
                gate.line(f"B {name}: {what}", p > P_LINE, f"p {p:.4f}; {m:.4g}({dm:.2g}) against {n:.4g}({dn:.2g}) with the shipped generator; three errors {3 * np.hypot(dm, dn) / n:.0%}, "
                                                                f"not excluded by them: a difference of {(abs(m - n) + 3 * np.hypot(dm, dn)) / n:.0%}")
    else:
        gate.unjudged("B other generators", "waits for the store of M8")
    gate.close()
    if (OUT / "fine.json").exists():
        path = ROOT / "gates/records/G51.json"
        path.write_text(json.dumps(json.loads(path.read_text()) | {"finer staircase, reported": json.loads((OUT / "fine.json").read_text())}, indent=1))


if __name__ == "__main__":
    part = sys.argv[1]
    if part == "child":
        child(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]))
    elif part == "close":
        close()
    else:
        {"a": part_a, "b": part_b, "fine": fine}[part](int(sys.argv[2]) if len(sys.argv) > 2 else 4, *([sys.argv[3].split(",")] if len(sys.argv) > 3 else []))
