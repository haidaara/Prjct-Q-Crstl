"""Production of M9 ran on two machines: parts a, b, d here, part c on the second. This script decides whether the two may be used as one store.

  python scripts/m9/two_machines.py <folder of machine 1> <folder of machine 2> [--dry]

1. every file named in the last manifest of machine 2 is there with the SHA-256 written there;
2. every hot start of part c, made here too (the 80 with a fitting obstacle only for this purpose), is the same, byte for byte;
3. the run files of part c hold every run once, in the plan's own seeds;
4. two runs of each condition of part c, drawn by a number made from the files of machine 2 (so not known before they arrived), are made again
   here: every stored field but the seconds, and the SHA-256 of the two stored tilings, must be equal.

Prints every number it compares; writes docs/m9/logs/two_machines.json. Ends with an error if one line fails.
"""
import hashlib
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.m9 import common as C  # noqa: E402
from scripts.m9 import parts as P  # noqa: E402


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def plain(result):
    """As it stands in the file: through JSON, without the seconds."""
    return {k: v for k, v in json.loads(json.dumps(result)).items() if k != "seconds"}


def main(argv):
    if "--dry" in argv:
        P.DRY, C.STORE_PREFIX = True, "dry_"
    one, two = (Path(a) for a in argv if not a.startswith("--"))
    ok, out = [], {}

    def say(good, text):
        ok.append(bool(good))
        print(("  PASS  " if good else "  FAIL  ") + text, flush=True)

    manifest = json.loads((two / "manifest-after.json").read_text())
    named = {k: v for k, v in manifest["files"].items() if k.startswith("data/m9/")}
    wrong = [k for k, v in named.items() if not (two / k.removeprefix("data/m9/")).exists() or sha(two / k.removeprefix("data/m9/")) != v]
    say(named and not wrong, f"1. {len(named) - len(wrong)} of {len(named)} files of machine 2 agree with its manifest {wrong[:3]}")
    say(manifest["tree_clean"] and manifest["commit"] == json.loads((one / "manifest-before.json").read_text())["commit"],
        f"   commit {manifest['commit']}, tree clean: {manifest['tree_clean']}")

    todo, theirs = P.conditions("c"), {}
    with Pool(4) as pool:
        paths = pool.map(C.make_hot, C.hot_jobs([s for specs in todo.values() for s in specs]), chunksize=1)
    both = sorted(p.name for p in paths)
    hot = {p.name: [sha(p), sha(two / "hot" / p.name) if (two / "hot" / p.name).exists() else None] for p in paths}
    differ = [name for name, (x, y) in hot.items() if x != y]
    say(both and not differ, f"2. {len(both) - len(differ)} of {len(both)} hot starts of part c, made on both machines, are equal byte for byte {differ[:3]}")
    out["hot"] = hot

    for name, specs in todo.items():
        lines = [json.loads(x) for x in (two / "runs" / f"{C.STORE_PREFIX}{name}.jsonl").read_text().splitlines()]
        theirs[name] = {r["seed"]: r for r in lines}
        if len(lines) != len(specs) or set(theirs[name]) != {s["seed"] for s in specs}:
            say(False, f"3. {name}: {len(lines)} lines, {len(theirs[name])} seeds, {len(specs)} planned")
    say(sum(map(len, theirs.values())) == sum(map(len, todo.values())), f"3. {sum(map(len, theirs.values()))} runs in {len(theirs)} conditions, planned {sum(map(len, todo.values()))}")

    drawn = hashlib.sha256("".join(f"{k}{v}" for k, v in sorted(named.items())).encode()).hexdigest()
    rng = random.Random(drawn)
    specs = [s for name in todo for s in rng.sample(todo[name], 2)]
    print(f"   drawn with {drawn}", flush=True)
    C.STATES = C.ROOT / "data" / "m9" / "again"                                    # not into the store
    with Pool(4) as pool:
        for spec, mine in zip(specs, pool.imap(C.carry_out, specs)):
            name = next(n for n, t in todo.items() if spec in t)
            a, b = plain(mine), plain(theirs[name][spec["seed"]])
            fields = [k for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]
            text = json.dumps(a, sort_keys=True)
            say(not fields, f"4. {spec['seed']}: {len(a)} fields, {len(text)} characters, tilings {a['states']['start'][:12]} and {a['states']['end'][:12]}"
                + (f", DIFFERENT in {fields}" if fields else ", all equal"))
            out.setdefault("again", {})[spec["seed"]] = {"different": fields, "here": hashlib.sha256(text.encode()).hexdigest(),
                                                         "there": hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest()}
    out.update(drawn=drawn, lines=len(ok), passed=sum(ok))
    path = (Path("/tmp") if P.DRY else C.ROOT / "docs" / "m9" / "logs") / "two_machines.json"
    path.write_text(json.dumps(out, indent=1) + "\n")
    print(f"{sum(ok)} of {len(ok)} lines pass")
    sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    main(sys.argv[1:])
