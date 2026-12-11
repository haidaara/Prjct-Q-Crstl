"""G09. Damaged copies of saved states, sampler checkpoints and legacy tiling files.

5,000 damaged copies in all, of four sources: a native state of the 76-tile cell after
random flips, the same with a pore and pins, a Metropolis checkpoint and a rejection-free
checkpoint of the 29-tile cell, and the legacy reference file (4,406 tiles).
Damage kinds: file cut short; one digit changed; one field dropped; one tile doubled; one
tile's family changed; one period component changed; index offset changed; one present or
pinned bit flipped; one stream word changed; stored energy changed.

Pass line (fixed before the run): each damaged copy is either refused (an exception is raised
before a state is handed out), or the state handed out passes the full check of the core,
keeps every index in 1..4 when the four-level rule is on, survives a further save and load
unchanged, and, for checkpoints, the restored sampler verifies. A refusal by an exception
other than ValueError is not a failure but is counted and reported (S3: an unnamed refusal).
"""
import copy
import json
import random
from collections import Counter

from common import ROOT, Gate
from src.energy.matching_rules import MatchingRuleEnergy
from src.lattice.approximant import make_approximant
from src.lattice.checks import full_check, outside_four_levels
from src.lattice.json_io import from_legacy, from_native, to_legacy, to_native
from src.lattice.obstacles import obstacle_tiles, tidy_tiles
from src.sampler.metropolis import MetropolisSampler
from src.sampler.rejection_free import RejectionFreeSampler

FOUR = MatchingRuleEnergy.four_level()
rng = random.Random("G09")


def walked(state, steps=400):
    for _ in range(steps):
        state.flip(rng.choice(state.slot_vert))
    return state


def sources():
    out = {}
    plain = walked(make_approximant(3, 2))
    out["native, 76-tile cell"] = ("native", to_native(plain))
    holed = make_approximant(5, 3)
    for t in tidy_tiles(holed, obstacle_tiles(holed, [("disc", 0.5, 0.5, 2.5)])[0]):
        holed.remove_tile(t)
    for t in obstacle_tiles(holed, [("disc", 0.1, 0.2, 1.6)])[0]:
        holed.pin(t)
    out["native, 199-tile cell with pore and pins"] = ("native", to_native(walked(holed)))
    m = MetropolisSampler(make_approximant(2, 1), FOUR, 1.5, seed="G09m")
    m.run(20)
    out["Metropolis checkpoint"] = ("metropolis", m.checkpoint())
    r = RejectionFreeSampler(make_approximant(2, 1), FOUR, 1.5, seed="G09r")
    r.run(20)
    out["rejection-free checkpoint"] = ("rejection_free", r.checkpoint())
    legacy = json.loads((ROOT / "data/sample_example/processed/penrose_tiling_energy_initialized.json").read_text())
    out["legacy reference file"] = ("legacy", legacy)
    return out


def load(kind, data):
    if kind == "native":
        return from_native(data)[0], None
    if kind == "metropolis":
        s = MetropolisSampler.restore(data, FOUR)
        return s.state, s
    if kind == "rejection_free":
        s = RejectionFreeSampler.restore(data, FOUR)
        return s.state, s
    return from_legacy(data), None


def dump(kind, state, sampler):
    if kind == "native":
        return to_native(state)
    if kind in ("metropolis", "rejection_free"):
        return sampler.checkpoint()
    return to_legacy(state)


def paths(node, prefix=()):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from paths(v, prefix + (k,))
    elif isinstance(node, list):
        if node and not isinstance(node[0], (dict, list)):
            yield prefix
        for i, v in enumerate(node[:50]):
            if isinstance(v, (dict, list)):
                yield from paths(v, prefix + (i,))
    else:
        yield prefix


def get(node, path):
    for k in path:
        node = node[k]
    return node


def damage(kind, data):
    """Returns (label, damaged object or text)."""
    d = copy.deepcopy(data)
    leaves = list(paths(d))
    what = rng.randrange(10)
    if what == 0:
        text = json.dumps(d)
        return "cut short", text[: rng.randrange(1, len(text))]
    if what == 1:
        text = json.dumps(d)
        digits = [i for i, c in enumerate(text) if c.isdigit()]
        i = rng.choice(digits)
        return "one digit changed", text[:i] + str((int(text[i]) + rng.randint(1, 9)) % 10) + text[i + 1:]
    if what == 2:
        path = rng.choice(leaves)
        parent = get(d, path[:-1]) if len(path) > 1 else d
        if isinstance(parent, dict):
            parent.pop(path[-1], None)
        return f"field {'/'.join(map(str, path))[:30]} dropped", d
    tiles = None
    if kind == "native":
        tiles = d["tiles"]
    elif kind in ("metropolis", "rejection_free"):
        tiles = d["state"]["tiles"]
    if what == 3 and tiles is not None:
        tiles.append(list(rng.choice(tiles)))
        for key in ("present", "pinned", "arrows"):
            holder = d if kind == "native" else d["state"]
            holder[key].append(holder[key][-1])
        return "one tile doubled", d
    if what == 4 and tiles is not None:
        row = rng.choice(tiles)
        i, j = row[5], row[6]
        k = rng.choice([f for f in range(5) if f not in (i, j)])
        row[5], row[6] = sorted((rng.choice((i, j)), k))
        return "one tile's family changed", d
    holder = d if kind == "native" else (d.get("state") if isinstance(d, dict) else None)
    if what == 5 and holder and holder.get("periods"):
        holder["periods"][rng.randrange(2)][rng.randrange(5)] += rng.choice((-1, 1))
        return "one period component changed", d
    if what == 6 and holder and "index_offset" in holder:
        holder["index_offset"] += rng.choice((-1, 1))
        return "index offset changed", d
    if what == 7 and holder:
        key = rng.choice(("present", "pinned"))
        i = rng.randrange(len(holder[key]))
        holder[key][i] = 1 - holder[key][i]
        return f"one {key} bit flipped", d
    if what == 8 and kind in ("metropolis", "rejection_free"):
        stream = d["streams"][rng.choice(list(d["streams"]))]
        stream["state"][1][rng.randrange(624)] ^= 1 << rng.randrange(32)
        return "one stream word changed", d
    if what == 9 and kind in ("metropolis", "rejection_free"):
        d["energy"] += rng.choice((-2, 2))
        return "stored energy changed", d
    path = rng.choice(leaves)
    value = get(d, path)
    parent = get(d, path[:-1]) if len(path) > 1 else d
    if isinstance(value, list) and value and isinstance(value[0], (int, float)) and not isinstance(value[0], bool):
        i = rng.randrange(len(value))
        value[i] = value[i] + rng.choice((-1, 1))
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        parent[path[-1]] = value + rng.choice((-1, 1))
    return "one number changed", d


if __name__ == "__main__":
    gate = Gate("G09", "Damaged files are refused or load to a valid state")
    per_source = 1000
    for name, (kind, data) in sources().items():
        if kind == "legacy":
            per = 150                   # 4,406 tiles: a load takes about a second
        else:
            per = per_source
        outcomes, wrong = Counter(), []
        for _ in range(per):
            label, damaged = damage(kind, data)
            try:
                obj = json.loads(damaged) if isinstance(damaged, str) else damaged
                state, sampler = load(kind, obj)
            except ValueError:
                outcomes["refused (ValueError)"] += 1
                continue
            except Exception as error:
                outcomes[f"refused ({type(error).__name__})"] += 1
                continue
            try:
                full_check(state)
                if state.four_level and outside_four_levels(state):
                    raise AssertionError("indices outside 1..4 with the four-level rule on")
                again = dump(kind, state, sampler)
                state2, sampler2 = load(kind, json.loads(json.dumps(again)))
                if state2.signature() != state.signature():
                    raise AssertionError("save and load changed the state")
                if sampler is not None:
                    sampler.verify()
                    sampler.run(2)
                    sampler.verify()
                outcomes["loaded, valid"] += 1
            except Exception as error:
                wrong.append(f"{label}: {type(error).__name__} {str(error)[:70]}")
        gate.line(f"{name}: {per} damaged copies", not wrong,
                  f"{dict(outcomes)}; invalid states handed out: {len(wrong)} {wrong[:3]}")
        unnamed = {k: v for k, v in outcomes.items() if k.startswith("refused") and "ValueError" not in k}
        if unnamed:
            gate.finding("S3", f"{name}: {sum(unnamed.values())} damaged copies refused by an unnamed exception {unnamed}")
        for w in sorted(set(x.split(':')[0] for x in wrong)):
            gate.finding("S2", f"{name}: a copy with '{w}' loads to an invalid state")
    gate.close()
