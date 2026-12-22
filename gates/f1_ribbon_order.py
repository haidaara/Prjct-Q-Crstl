"""F1 (follow-up of G20, finding 1). Why flips miss tilings on one supercell: ribbon order.

Protocol, fixed and committed before the first run.

Theory to be tested (gates thread, 22 Dec 2026). A tiling of a periodic cell with periods
p1, p2 in Z^5 is a set of closed ribbons. A ribbon of family a winds round the cell with the
class w_a = (p1[a], p2[a]) / n_a, where n_a = gcd(p1[a], p2[a]) is the number of ribbons of the
family. Ribbons of the families a and b cross |w_a x w_b| n_a n_b times in every tiling, always
with the same sign: this is the number of tiles of the orientation (a, b), fixed by the periods.
If that number is zero the two families run parallel and never cross. A flip turns over a
hexagon, in which three ribbons cross each other pairwise, so a flip can never carry a ribbon
across one that it does not cross. Hence, for two families that never cross:

    the cyclic order in which their ribbons lie round the cell is the same in every tiling
    that flips can reach.

With n_a = 1 or n_b = 1 there is one order only. With n_a, n_b >= 2 there are several
(2 + 2 ribbons: ABAB and AABB; 3 + 3 ribbons: ABABAB, AABABB, AABBAB, AAABBB).
Of the cells used in M1 to M7 only the 11-tile cell lacks a tile orientation, (3, 5) in the
numbering from 1 (computed from period_vectors for all eleven (P, Q) in use; the other ten
cells, the M5 supercells of 304, 684 and 796 tiles among them, have all ten orientations).

Fixtures: sublattices of the 11-tile cell, u = (1,0,-1,-1,1), v = (0,1,1,-1,-1).
    name   periods        tiles  ribbons of families 3, 5   prediction (written before the run)
    s2u    2u, v          22     1, 1                       connected (G20: yes)
    su2v   u, 2v          22     1, 1                       connected (new)
    suv    u+v, u-v       22     2, 2                       <= 2 groups, one order each;
                                                             G20 found 342 + 172
    s3u    3u, v          33     1, 1                       connected (G20: yes)
    su3v   u, 3v          33     1, 1                       connected (new)
    sd3    u+v, 3v        33     3, 3                       <= 4 groups, one order each (new)
    sm3    u-v, 3v        33     1, 1                       connected (new)

Lines:
  O  on every fixture: every flip group of the census (all four-level tilings, found without
     flips by gates/independent/census_general.py) carries ONE order word, and two different
     groups carry different words. (Then the order is the complete label of the groups.)
  N  the number of flip groups is 1 on the five fixtures predicted connected, and at most 2
     (suv) and 4 (sd3) on the others.
The order word of a tiling is read along one ribbon of a family that crosses both parallel
families: the sequence of the families of the ribbons it crosses, kept only for the two
parallel families, as a cyclic word made least under rotation. It is read on EVERY family
that crosses both, and the words must tell the same grouping.

AMENDMENT 1 (22 Dec, before any result was seen: the first run was stopped after 22 minutes
without output, somewhere in the 33-tile fixtures). Changes of the run, none of the lines:
each fixture runs as its own process and writes gates/records/F1_parts/<name>.json, so a
stop loses one fixture only; `python gates/f1_ribbon_order.py close` builds the record from
the parts. In a flip group of more than 50,000 states the order word is read on 20,000 states
drawn at random (seed "F1") instead of on all. A fixture whose listing passes 3 million
states in one group is reported as "too large" and its lines are not judged.

A failed line means the theory is wrong or incomplete, and the question whether the M5
supercells hide unreachable tilings stays open.
Sources for the theory: de Bruijn 1981 (ribbons as grid lines); Kenyon 1993 (flips connect all
tilings of a simply connected region; the cell here is a torus, where the proof does not
apply); project memory m7-obstacles.md (ribbon crossings fixed by the periods).
"""
import sys
from collections import Counter, defaultdict
from math import gcd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "gates"))
sys.path.insert(0, str(ROOT / "gates" / "independent"))

from common import Gate  # noqa: E402
import census_general as census  # noqa: E402
from src.lattice.state import TilingState  # noqa: E402
from src.energy.matching_rules import MatchingRuleEnergy  # noqa: E402
from src.measures.ribbons import ribbons  # noqa: E402
from src.sampler import exact  # noqa: E402

FOUR = MatchingRuleEnergy.four_level()
u, v = (1, 0, -1, -1, 1), (0, 1, 1, -1, -1)


def comb(a, b):
    return tuple(a * x + b * y for x, y in zip(u, v))


FIXTURES = {"s2u": (comb(2, 0), v, 1), "su2v": (u, comb(0, 2), 1), "suv": (comb(1, 1), comb(1, -1), 2),
            "s3u": (comb(3, 0), v, 1), "su3v": (u, comb(0, 3), 1), "sd3": (comb(1, 1), comb(0, 3), 4),
            "sm3": (comb(1, -1), comb(0, 3), 1)}
PAR = (2, 4)        # families 3 and 5, counted from 0


def least_rotation(word):
    return min(word[i:] + word[:i] for i in range(len(word))) if word else word


def order_words(faces, periods):
    """One cyclic word per family that crosses both parallel families."""
    out = []
    for a in range(5):
        if a in PAR:
            continue
        ribs = ribbons(list(faces), periods=periods, families=[a], decorate=False)
        words = set()
        for r in ribs:
            assert r.closed
            w = ""
            for t in r.tiles:
                _, i, j = faces[t]
                b = j if i == a else i
                if b in PAR:
                    w += "AB"[PAR.index(b)]
            words.add(least_rotation(w))
        out.append(tuple(sorted(words)))
    return tuple(out)


def census_key(faces):
    fs = frozenset((census.red(b), i, j) for b, i, j in faces)
    return census.canonical(fs)[0]



import json
import random

PARTS = ROOT / "gates" / "records" / "F1_parts"


def run_fixture(name):
    U, V, most = FIXTURES[name]
    n_par = [gcd(abs(U[a]), abs(V[a])) for a in PAR]
    cen = census.run(U, V)
    print(name, "census", len(cen), flush=True)
    left = set(cen)
    groups = []
    rng = random.Random("F1")
    while left:
        key0 = min(left)
        st = TilingState([tuple(f) for f in key0], periods=(U, V), index_offset=0, four_level=True)
        lst = exact.list_states(st, FOUR, limit=3_000_000)
        print(name, "group", len(lst), flush=True)
        names = {census_key(lst.faces[i]) for i in range(len(lst))}
        assert names <= left, "a flip group shares states with another one"
        left -= names
        ids = range(len(lst)) if len(lst) <= 50_000 else rng.sample(range(len(lst)), 20_000)
        words = Counter(order_words(lst.faces[i], (U, V)) for i in ids)
        groups.append({"size": len(lst), "lowest": min(lst.energies),
                       "levels": {str(k): v for k, v in sorted(lst.levels().items())},
                       "words": [[list(map(list, w)), c] for w, c in words.items()],
                       "words_read_on": len(ids)})
    PARTS.mkdir(parents=True, exist_ok=True)
    (PARTS / f"{name}.json").write_text(json.dumps({"tilings": len(cen), "ribbons": n_par, "groups": groups}, indent=1))


def close():
    gate = Gate("F1", "Ribbon order: the label of the flip groups on supercells of the 11-tile cell")
    for name, (U, V, most) in FIXTURES.items():
        path = PARTS / f"{name}.json"
        if not path.exists():
            gate.line(f"O {name}: one order word per flip group, different between groups", False, "not run or too large")
            gate.line(f"N {name}: number of flip groups as predicted", False, "not run or too large")
            continue
        part = json.loads(path.read_text())
        groups = part["groups"]
        one_word = all(len(g["words"]) == 1 for g in groups)
        labels = [json.dumps(g["words"][0][0]) for g in groups]
        distinct = len(set(labels)) == len(labels)
        per_family = [[json.dumps(g["words"][0][0][k]) for g in groups] for k in range(3)]
        same_grouping = len(groups) == 1 or all(len(set(col)) == len(groups) for col in per_family)
        detail = (f"{part['tilings']} tilings, ribbons of families 3, 5: {part['ribbons']}; " +
                  "; ".join(f"group of {g['size']} (lowest energy {g['lowest']}, levels {g['levels']}, "
                            f"word {g['words'][0][0][0][0] if len(g['words']) == 1 else str(len(g['words'])) + ' words'}, "
                            f"read on {g['words_read_on']} states)" for g in groups))
        gate.line(f"O {name}: one order word per flip group, different between groups",
                  one_word and distinct and same_grouping, detail)
        ok = len(groups) == 1 if most == 1 else len(groups) <= most
        gate.line(f"N {name}: number of flip groups as predicted ({'1' if most == 1 else '<= ' + str(most)})",
                  ok, f"{len(groups)} groups")
    gate.close()


if __name__ == "__main__":
    if sys.argv[1] == "close":
        close()
    else:
        run_fixture(sys.argv[1])
