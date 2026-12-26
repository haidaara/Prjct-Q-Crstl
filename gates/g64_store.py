"""G64, before its lines: is the store that the runner reads the one that the two machines of M9 wrote (condition of the release, 25 December 2026, 19:55 UTC)?

Per machine: the commit of the release and a clean tree before and after the runs; every file named in manifest-after.json lies in the runner's copy with the SHA-256 of the manifest; every run file,
state file and hot start of the copy is named in a manifest; the run files hold as many runs as part, condition and seed ask for. The kernels that the machine had built are compared with those that
the runner's own tree builds (the file name carries the checksum of the source and of the compiler's call).

Run:  python gates/g64_store.py FOLDER_OF_BOTH_MACHINES COPY
"""
import hashlib
import json
import sys
from pathlib import Path

import m8_tools as T
from common import Gate
from scripts.m9 import parts as P

RELEASED = "54c29709aaf8d721094233855fa2e01c5ed592cf"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def place(name, copy):
    kind = Path(name).parent.name
    return copy / kind / Path(name).name if kind in ("states", "hot", "runs") else T.ROOT / name


if __name__ == "__main__":
    both, copy = Path(sys.argv[1]), Path(sys.argv[2])
    g, named = Gate("G64_store", "The runner's copy of M9's store is what the two machines wrote"), set()
    for machine in ("machine-1", "machine-2"):
        before, after = (json.loads((both / machine / f"manifest-{x}.json").read_text()) for x in ("before", "after"))
        files, fitted = dict(after["files"]), both / machine / "manifest-fitted-hot.json"
        g.line(f"{machine}: the released commit, a clean tree before and after", all(m["commit"] == RELEASED and m["tree_clean"] and not m["git_status"] for m in (before, after)),
               f"{after['commit'][:7]}, before {before['written']}, after {after['written']}; {after['processor']}; Python {after['python']}; {after['compiler']}")
        data = {k: v for k, v in files.items() if k.startswith("data/")}
        wrong = [k for k, v in data.items() if not place(k, copy).exists() or sha(place(k, copy)) != v]
        kinds = {x: sum(Path(k).parent.name == x for k in data) for x in ("runs", "states", "hot")}
        g.line(f"{machine}: every file of the manifest is in the copy with its SHA-256", not wrong, f"{len(data)} files {kinds}; wrong or missing: {wrong[:5] or 'none'}")
        named |= {place(k, copy) for k in data}
        built = {k: v for k, v in files.items() if k.endswith(".so")}
        same = [k for k, v in built.items() if (T.ROOT / k).exists() and sha(T.ROOT / k) == v]
        absent = [Path(k).name for k in built if not (T.ROOT / k).exists()]
        g.line(f"{machine}: the kernels built there are those of the runner's tree", len(same) + len(absent) == len(built) and same,
               f"{len(same)} of {len(built)} byte for byte equal ({', '.join(Path(k).name for k in same)}); not in the runner's tree, so not compared: {', '.join(absent) or 'none'}")
        if fitted.exists():
            m = json.loads(fitted.read_text())
            bad = [k for k, v in m["files"].items() if sha(both / machine / "hot" / Path(k).name) != v]
            print(f"  {machine}: beside, its own hot starts with a fitting wall, made after production ({m['written']}, commit {m['commit'][:7]}): {len(m['files'])} files, wrong checksum {len(bad)}")
    there = {p for x in ("runs", "states", "hot") for p in (copy / x).iterdir()}
    g.line("no file of the copy without a manifest", there == named, f"{len(there)} files, {len(named)} named; difference {sorted(p.name for p in there ^ named)[:5] or 'none'}")
    want = {n: [s["seed"] for s in specs] for part in "abcd" for n, specs in P.conditions(part).items()}
    have = {p.stem: [json.loads(x)["seed"] for x in p.read_text().splitlines()] for p in (copy / "runs").glob("*.jsonl")}
    g.line("every run that the released program asks for is there once", want.keys() == have.keys() and all(sorted(want[n]) == sorted(have[n]) for n in want),
           f"{len(have)} conditions, {sum(map(len, have.values()))} runs; " + ", ".join(f"{n} {len(v)}" for n, v in sorted(have.items())))
    g.close()
