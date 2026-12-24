"""G46, 24 December 2026: the gates keep their exact listings and exact values in a store outside the tree (GATES_CACHE,
/tmp/gates_cache), so a rerun on a later core reads tables made by an earlier one. This script makes every stored table
again with the core it stands in, in an empty store, and compares: listings by their fields, faces and moves, values
relative to 1e-9.

  python gates/diagnostics/g46_exact_tables.py OLD_STORE EMPTY_FOLDER > gates/records/G46_exact_tables.txt
"""
import json
import os
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

OLD = Path(sys.argv[1])
os.environ["GATES_CACHE"], os.environ["OMP_NUM_THREADS"] = sys.argv[2], "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import g18_exact_counts as G  # noqa: E402
import g24b_revised_error_tool as g24b  # noqa: E402
import stage3_chains as S  # noqa: E402


def same(x, y):
    return pickle.dumps(x) == pickle.dumps(y) or (isinstance(x, (int, float, str, tuple, list, dict)) and x == y)


def listing(fixture):
    a, b = pickle.loads((OLD / f"G18_{fixture}.pkl").read_bytes()), G.listing(fixture)
    fields = sorted(set(vars(a)) | set(vars(b)))
    differ = [k for k in fields if k not in vars(a) or k not in vars(b) or not same(vars(a)[k], vars(b)[k])]
    moves = all(a.targets(i) == b.targets(i) for i in range(len(b))) if len(a) == len(b) else False
    faces = [list(f) for f in a.faces] == [list(f) for f in b.faces]
    return f"listing {fixture}: {len(a)} states in the store, {len(b)} now; fields that differ {differ}; moves equal {moves}; faces equal {faces}"


def value(name):
    kind, fixture, beta = name.removesuffix(".json").split("_")
    old, new = json.loads((OLD / name).read_text()), (S.exact_values if kind == "stage3" else g24b.slowest_even)(fixture, float(beta))

    def flat(v):
        return [x for k in sorted(v) for x in flat(v[k])] if isinstance(v, dict) else [v]
    pairs = list(zip(flat(old), flat(new), strict=True))
    return name, max(abs(x - y) / abs(x) if x else abs(y) for x, y in pairs)


if __name__ == "__main__":
    with Pool(4) as pool:
        for text in pool.imap(listing, ["cell11", "patch36", "pore29", "pin29", "cell29"]):
            print(text, flush=True)
        got = dict(pool.imap_unordered(value, sorted(p.name for p in OLD.glob("*.json"))))
    print(f"{len(got)} files of exact values; largest relative difference {max(got.values()):.1e}; above 1e-9: {[k for k, v in got.items() if v > 1e-9]}")
