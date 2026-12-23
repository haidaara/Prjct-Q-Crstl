"""Lab session (stage L1 of the lab studio): one tiling, the moves made on it, and why.

The lab page only draws. Every number it shows comes from here, computed with the M1 core
(``src.lattice``) and the M2 violation rule (``src.measures.violations``):

* whether the picked vertex can flip, and if not, why (the five ``FlipStatus`` values);
* the mismatches on the nine edges of the hexagon before and after the flip;
* the energy of the four-level model of Tang and Jaric (1990, Sec. VI D): the number of
  reversed single-arrow pairs, eps_SS = 1 (the other two kinds cannot occur when the four-level
  rule holds; a state where they do is refused);
* for a Monte Carlo trial, the Metropolis decision: pick one vertex uniformly among ALL
  vertices (their Sec. VI A; the reverse move is picked with the same probability 1/N, so the
  plain acceptance min(1, exp(-dE/T)) is correct, Newman and Barkema Eqs. 2.16-2.17, 3.7), draw
  a random number only when dE > 0, keep or undo.

This is a teaching sampler, the same rule as the model choice pilot. The validated sampler is
M4; nothing measured here is a result.

Every move is reported as one event (format ``qlab-events/1``, docs/lab/design.md). The same
events are what a saved run holds, so a run can be replayed on screen without Python and
checked in Python with ``replay_run``.
"""

from __future__ import annotations

import json
import math
import random
from collections import Counter

from ..lattice.state import E_PAR, FlipStatus, TilingState, project
from ..measures.violations import arrow_on_edge, tile_bit, violation_census
from .panels import all_arrows, panels, tile_arrows

# Version 2 (stage L2) adds the arrows of every tile to the snapshot, the arrows of the three
# moved tiles to each flip event, and keyframes of the L2 panels to a run. Version 1 runs
# (stage L1) still replay.
EVENT_FORMAT = "qlab-events/2"
SNAPSHOT_FORMAT = "qlab-snapshot/2"
RUN_FORMAT = "qlab-run/2"
RUN_FORMATS = ("qlab-run/1", "qlab-run/2")

DONE = FlipStatus.DONE


# ---------------------------------------------------------------------- checksums
def fnv1a(text):
    """32-bit FNV-1a of a string (UTF-8 bytes). The page computes the same number."""
    h = 0x811C9DC5
    for byte in text.encode("utf-8"):
        h ^= byte
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def face_text(state):
    """Canonical text of the tiling: one 'b0,b1,b2,b3,b4,i,j;' per serial number, present
    tiles only (an absent tile writes '-;')."""
    parts = []
    for serial in range(len(state.tile_base)):
        if not state.tile_present[serial]:
            parts.append("-;")
            continue
        base = state.tile_base[serial]
        parts.append(",".join(str(x) for x in base) + f",{state.tile_i[serial]},{state.tile_j[serial]};")
    return "".join(parts)


def checksum(state):
    return fnv1a(face_text(state))


# ---------------------------------------------------------------------- mismatches
def edges_of(state, tiles):
    """The edge keys (low endpoint, family) of the given tiles."""
    edges = set()
    corners, ti, tj = state.tile_corners, state.tile_i, state.tile_j
    for s in tiles:
        c, i, j = corners[s], ti[s], tj[s]
        edges.update(((c[0], i), (c[0], j), (c[2], i), (c[1], j)))
    return edges


def edge_kind(state, edge):
    """'single', 'double', 'mixed', 'ok', 'open' (one tile only) or 'undecorated'.

    Same rule as ``violations.violation_census`` with the index-derived decoration."""
    tiles = state.edge_tiles.get(edge)
    if tiles is None or len(tiles) != 2:
        return "open"
    arrows = []
    for serial in tiles:
        bit = tile_bit(state, serial, "index")
        if bit is None:
            return "undecorated"
        arrows.append(arrow_on_edge(state, serial, edge, bit))
    if arrows[0][0] != arrows[1][0]:
        return "mixed"
    if arrows[0][1] != arrows[1][1]:
        return "single" if arrows[0][0] == "S" else "double"
    return "ok"


def local_mismatches(state, tiles):
    """Reversed single-arrow pairs on the edges of the given tiles, as a sorted list.

    Raises when a double or mixed violation or an undecorated tile appears: such a state is
    outside the four-level model (infinite energy), not a state the lab can show."""
    out = []
    for edge in edges_of(state, tiles):
        kind = edge_kind(state, edge)
        if kind == "single":
            out.append(edge)
        elif kind in ("double", "mixed", "undecorated"):
            raise RuntimeError(f"Edge {edge} has a {kind} violation: outside the four-level model.")
    return sorted(out)


def _edge_json(edge):
    return [list(edge[0]), edge[1]]


# ---------------------------------------------------------------------- explanations
STATUS_CODE = {s.name: int(s) for s in FlipStatus}


def why_refused(state, c, status, plan):
    """One sentence on why the vertex c cannot flip (status is not DONE)."""
    n = len(state.vert_tiles[c])
    if status is FlipStatus.NOT_THREEFOLD:
        return (f"{n} tiles meet at this vertex. A flip needs exactly three tiles closing up a "
                "hexagon around it, so nothing can move here.")
    if status is FlipStatus.OPEN:
        return ("Three tiles meet here, but they do not close up around the vertex (it lies on the "
                "outline or on a pore edge), so there is no hexagon to flip.")
    if status is FlipStatus.PINNED:
        return "The hexagon contains a pinned tile (the fixed outline), so it may not move."
    if status is FlipStatus.FORBIDDEN:
        old, new = state.index(c), state.index(plan[2])
        return (f"The flip would move this vertex from index {old} to index {new}, outside the "
                "four levels 1 to 4 of the model, so the four-level rule forbids it (a short "
                f"hexagon with centre index {old}).")
    raise ValueError(status)


def why_flip(ev):
    """One sentence on the decision for a flip that is geometrically allowed."""
    d, a, b = ev["dE"], len(ev["mismatch_before"]), len(ev["mismatch_after"])
    counted = (f"On the nine edges of the hexagon the mismatches go from {a} to {b}, "
               + (f"so the energy changes by {d:+d}." if d else
                  "so the energy does not change: the mismatch has only moved."))
    if ev["kind"] == "click":
        return "You flipped it by hand (no Monte Carlo test). " + counted
    if ev["kind"] == "undo":
        return "Undo: this flip takes back your last flip (no Monte Carlo test). " + counted
    if ev["kind"] == "redo":
        return "Redo: this flip makes again the flip you took back (no Monte Carlo test). " + counted
    if d <= 0:
        return counted + " The energy does not rise, so Metropolis always accepts."
    p, r = ev["p_accept"], ev["draw"]
    if ev["outcome"] == "accepted":
        return (counted + f" It costs energy: accepted only with probability exp(-{d}/T) = {p:.4f}. "
                f"The random number {r:.4f} is below it, so the flip is kept.")
    return (counted + f" It costs energy: accepted only with probability exp(-{d}/T) = {p:.4f}. "
            f"The random number {r:.4f} is not below it, so the flip is undone.")


# ---------------------------------------------------------------------- the session
class LabSession:
    """A tiling under the four-level model, with an event log."""

    def __init__(self, state, name="tiling", seed=1, temperature=1.0):
        if not state.four_level:
            raise ValueError("The lab runs the four-level model only: switch the rule on.")
        if state.rule is not None:
            raise ValueError("A state with a rule hook cannot be shown: the rule is not recorded.")
        self.state = state
        self.name = name
        self.seed = int(seed)
        self.rng = random.Random(self.seed)
        self.temperature = float(temperature)
        census = violation_census(state, "index")
        bad = {k: v for k, v in census["counts"].items() if k != "single" and v}
        if bad or census["undecorated_tiles"]:
            raise ValueError(f"State outside the four-level model: {bad}, "
                             f"{census['undecorated_tiles']} undecorated tiles.")
        self.mismatches = set(census["single"])
        self.energy = len(self.mismatches)
        self.events = []
        self.tally = Counter()
        self.trials = 0
        self.flips = 0
        self.initial = self.snapshot()

    # ------------------------------------------------------------------ what the page draws
    def vertex_status(self, v):
        return int(self.state.flip_plan(v)[0])

    def snapshot(self):
        """Everything the page needs to draw the tiling now (integers plus the projection)."""
        st = self.state
        periods = st.periods
        return {
            "format": SNAPSHOT_FORMAT,
            "name": self.name,
            "model": "four-level (Tang-Jaric 1990 Sec. VI D): energy = reversed single-arrow pairs, eps_SS = 1",
            "periods": None if periods is None else [list(p) for p in periods],
            "plane_periods": None if periods is None else [list(project(p)) for p in periods],
            "basis": [list(e) for e in E_PAR],
            "index_offset": st.index_offset,
            "tiles": [list(st.tile_base[s]) + [st.tile_i[s], st.tile_j[s]] for s in range(len(st.tile_base))],
            "present": [int(x) for x in st.tile_present],
            "pinned": [int(x) for x in st.tile_pinned],
            # Slot order: the list a uniform pick draws from.
            "vertices": [[list(v), self.vertex_status(v), len(st.vert_tiles[v])] for v in st.slot_vert],
            "mismatches": [_edge_json(e) for e in sorted(self.mismatches)],
            # Four arrows per tile in polygon edge order (src/lab/panels.py: +-1 double,
            # +-2 single, sign = head at the high / low end; single heads at the obtuse end).
            "arrows": all_arrows(st),
            "energy": self.energy,
            "n_events": len(self.events),
            "trials": self.trials,
            "flips": self.flips,
            "tally": dict(self.tally),
            "seed": self.seed,
            "temperature": self.temperature,
            "checksum": checksum(st),
        }

    # ------------------------------------------------------------------ moves
    def _cube(self, plan):
        tiles, signs, c_new, c = plan
        st = self.state
        return {"centre": list(c), "signs": {str(f): s for f, s in sorted(signs.items())},
                "tiles": [[s, st.tile_i[s], st.tile_j[s]] for s in tiles]}

    def _move(self, kind, c, temperature=None):
        st = self.state
        c = st.canonical(c)
        status, plan = st.flip_plan(c)
        ev = {"n": len(self.events), "kind": kind, "vertex": list(c), "index": st.index(c),
              "n_tiles": len(st.vert_tiles[c]), "status": status.name, "T": temperature}
        if kind == "trial":
            self.trials += 1
            ev["slot"] = st.vert_slot[c]
        if plan is None:
            ev.update(outcome="no-hexagon", why=why_refused(st, c, status, plan))
            return self._finish(ev, changed=False)
        tiles, signs, c_new, _ = plan
        ev["new_vertex"] = list(c_new)
        ev["new_index"] = st.index(c_new)
        ev["cube"] = self._cube(plan)
        if status is not DONE:
            ev.update(outcome="refused", why=why_refused(st, c, status, plan))
            return self._finish(ev, changed=False)

        before = local_mismatches(st, tiles)
        old_bases = [list(st.tile_base[s]) for s in tiles]
        done, landed = st.flip(c)
        if done is not DONE or landed != c_new:
            raise RuntimeError(f"Flip at {c} was planned but not carried out ({done}).")
        after = local_mismatches(st, tiles)
        ev["moves"] = [[s, old, list(st.tile_base[s])] for s, old in zip(tiles, old_bases)]
        ev["arrows"] = [[s, tile_arrows(st, s)] for s in tiles]       # after the flip
        ev["mismatch_before"] = [_edge_json(e) for e in before]
        ev["mismatch_after"] = [_edge_json(e) for e in after]
        d = len(after) - len(before)
        ev["dE"] = d
        ev["e_before"] = self.energy
        ev["e_trial"] = self.energy + d

        keep = True
        if kind == "trial":
            if d <= 0:
                ev["p_accept"], ev["draw"] = 1.0, None
            else:
                p = math.exp(-d / temperature) if temperature > 0 else 0.0
                r = self.rng.random()
                ev["p_accept"], ev["draw"] = p, r
                keep = r < p
            ev["outcome"] = "accepted" if keep else "rejected"
        else:
            ev["outcome"] = {"click": "flipped", "undo": "undone", "redo": "redone"}[kind]
        if keep:
            self.mismatches.difference_update(before)
            self.mismatches.update(after)
            self.energy += d
            self.flips += 1
            outline = set()
            for s in tiles:
                outline.update(st.tile_corners[s])
            ev["dots"] = [[list(v), self.vertex_status(v), len(st.vert_tiles[v])] for v in sorted(outline)]
        else:
            back, home = st.flip(c_new)
            if back is not DONE or home != c:
                raise RuntimeError(f"Undoing the flip at {c} failed ({back}).")
        ev["why"] = why_flip(ev)
        return self._finish(ev, changed=keep)

    def _finish(self, ev, changed):
        ev["changed"] = changed
        ev["E"] = self.energy
        ev["flips"] = self.flips
        ev["trials"] = self.trials
        self.tally[ev["outcome"] if ev["status"] in ("DONE",) else ev["status"]] += 1
        self.events.append(ev)
        return ev

    def click(self, vertex, kind="click"):
        """Flip by hand at the vertex (any periodic image). Always carried out when the core
        allows it, whatever it costs; the event says what it cost.

        ``kind`` is "click", or "undo" / "redo" when the page takes back or makes again a flip
        (it sends the centre to flip; the engine still decides and counts as for any flip)."""
        if kind not in ("click", "undo", "redo"):
            raise ValueError(f"Unknown kind of hand move {kind!r}.")
        return self._move(kind, tuple(vertex))

    def trial(self, temperature=None):
        """One Metropolis trial: a uniform pick among all vertices, then the decision."""
        t = self.temperature if temperature is None else float(temperature)
        if t < 0:
            raise ValueError("Temperature must be zero or positive.")
        self.temperature = t
        slots = self.state.slot_vert
        c = slots[self.rng.randrange(len(slots))]
        return self._move("trial", c, temperature=t)

    def trials_batch(self, count, temperature=None, until_flips=None):
        """Up to ``count`` trials; stops early once ``until_flips`` state changes were made in
        this batch."""
        out, made = [], 0
        for _ in range(int(count)):
            ev = self.trial(temperature)
            out.append(ev)
            made += ev["changed"]
            if until_flips is not None and made >= until_flips:
                break
        return out

    # ------------------------------------------------------------------ runs
    def panel(self, parts=("perp", "diffraction")):
        """The L2 panels of the state now, as of the last event."""
        return panels(self.state, len(self.events) - 1, parts)

    def run_record(self, provenance=None, keyframes=0):
        """The run so far. With ``keyframes`` > 0 the L2 panels are added at about that many
        moments (the start, evenly spaced state changes, the end), computed by replaying the
        run, so that the panels can be watched in a replay without Python."""
        run = self._record(provenance)
        if keyframes:
            run["panels"] = panels_along(run, keyframe_numbers(run["events"], keyframes))
        return run

    def _record(self, provenance):
        return {
            "format": RUN_FORMAT,
            "event_format": EVENT_FORMAT,
            "provenance": provenance,
            "settings": {"seed": self.seed, "name": self.name,
                         "sampler": "uniform pick over all vertices, Metropolis (teaching sampler, not M4)"},
            "initial": self.initial,
            "events": self.events,
            "final_checksum": checksum(self.state),
            "final_energy": self.energy,
        }


# ---------------------------------------------------------------------- rebuilding and replay
def state_from_snapshot(snap):
    """TilingState with the faces, periods, pins and vertex slot order of a snapshot."""
    faces = [(tuple(row[:5]), row[5], row[6]) for row in snap["tiles"]]
    st = TilingState(faces, periods=snap["periods"], index_offset=snap["index_offset"],
                     present=snap["present"], pinned=snap["pinned"],
                     vertex_order=[tuple(v[0]) for v in snap["vertices"]])
    st.four_level = True
    return st


def keyframe_numbers(events, count):
    """-1 (the start), about ``count`` - 2 event numbers spread evenly over the events that
    changed the state, and the last event."""
    changed = [ev["n"] for ev in events if ev["changed"]]
    out = {-1}
    if events:
        out.add(events[-1]["n"])
    inner = max(0, count - 2)
    for k in range(inner):
        if changed:
            out.add(changed[min(len(changed) - 1, (k + 1) * len(changed) // (inner + 1))])
    return sorted(out)


def panels_along(run, numbers, parts=("perp", "diffraction")):
    """The L2 panels as of each event number in ``numbers`` (-1 = before any event), found by
    making the run's state changes again on a copy of its initial state."""
    st = state_from_snapshot(run["initial"])
    wanted = sorted(set(numbers))
    out, k = [], 0
    if wanted and wanted[0] == -1:
        out.append(panels(st, -1, parts))
        k = 1
    for ev in run["events"]:
        if k >= len(wanted):
            break
        if ev["changed"]:
            done, landed = st.flip(st.canonical(tuple(ev["vertex"])))
            if done is not DONE or list(landed) != ev["new_vertex"]:
                raise AssertionError(f"Event {ev['n']} does not replay ({done}).")
        if ev["n"] == wanted[k]:
            out.append(panels(st, ev["n"], parts))
            k += 1
    return out


def replay_run(run, check_random=True):
    """Re-make every move of a saved run with the engine and compare it with the record.

    Each event's status, new vertex, tile moves, mismatches and energy change are recomputed
    and must agree; with ``check_random`` the picks and random numbers are drawn again from
    the seed and must agree too. Returns the final state; raises AssertionError on the first
    disagreement."""
    if run.get("format") not in RUN_FORMATS:
        raise ValueError("Not a lab run file.")
    snap = run["initial"]
    st = state_from_snapshot(snap)
    session = LabSession(st, name=snap["name"], seed=run["settings"]["seed"])
    session.events = []  # the new session repeats the moves and records its own
    for rec in run["events"]:
        if rec["kind"] == "trial":
            if check_random:
                ev = session.trial(rec["T"])
            else:
                ev = _forced_trial(session, rec)
        else:
            ev = session.click(tuple(rec["vertex"]), rec["kind"])
        keys = ("vertex", "status", "outcome", "new_vertex", "moves", "mismatch_before",
                "mismatch_after", "dE", "p_accept", "draw", "E", "changed")
        for key in keys + (("arrows",) if "arrows" in rec else ()):
            if rec.get(key) != ev.get(key):
                raise AssertionError(f"Event {rec['n']}: {key} recorded {rec.get(key)!r}, "
                                     f"engine {ev.get(key)!r}.")
    if checksum(st) != run["final_checksum"]:
        raise AssertionError("Final checksum differs from the record.")
    if run.get("panels"):
        _check_panels(run)
    return st


def _check_panels(run, tol=1e-9):
    """The panel keyframes of a run, computed again, must agree with the record."""
    again = panels_along(run, [p["n"] for p in run["panels"]])
    for rec, new in zip(run["panels"], again):
        for key in ("W2", "excess", "outside"):
            if abs(rec["perp"][key] - new["perp"][key]) > tol:
                raise AssertionError(f"Panel at event {rec['n']}: {key} recorded {rec['perp'][key]}, "
                                     f"engine {new['perp'][key]}.")
        for a, b in zip(rec["diffraction"]["tracked"], new["diffraction"]["tracked"]):
            if abs(a["height"] - b["height"]) > tol:
                raise AssertionError(f"Panel at event {rec['n']}: {a['name']} differs.")


def _forced_trial(session, rec):
    """A trial at the recorded vertex with the recorded random number (no generator)."""
    class Fixed:
        def __init__(self, value):
            self.value = value

        def random(self):
            return self.value

    saved = session.rng
    session.rng = Fixed(rec.get("draw"))
    try:
        return session._move("trial", tuple(rec["vertex"]), temperature=rec["T"])
    finally:
        session.rng = saved


def dumps(obj):
    return json.dumps(obj, separators=(",", ":"))


# ---------------------------------------------------------------------- tilings the lab offers
CELL_SIZES = {11: 2, 29: 3, 76: 4, 199: 5, 521: 6, 1364: 7}   # tiles -> k of fibonacci_cell
REFERENCE_PATH = "data/sample_example/processed/penrose_tiling_energy_initialized.json"


def sources():
    """Names and one-line descriptions of the tilings the lab can open."""
    out = [{"name": f"cell-{n}", "label": f"Periodic cell, {n:,} tiles (Tang-Jaric Fibonacci cell)"}
           for n in CELL_SIZES]
    out.append({"name": "reference-4406",
                "label": "Reference patch, 4,406 tiles, fixed outline (rim tiles pinned)"})
    return out


def open_source(name, root):
    """TilingState for a source name; ``root`` is the repository folder."""
    from pathlib import Path

    if name.startswith("cell-"):
        from ..lattice.approximant import fibonacci_cell, make_approximant

        n = int(name[5:])
        if n not in CELL_SIZES:
            raise ValueError(f"No cell with {n} tiles here.")
        p, q = fibonacci_cell(CELL_SIZES[n])
        return make_approximant(p, q)
    if name == "reference-4406":
        from ..lattice.json_io import load_legacy

        return load_legacy(Path(root) / REFERENCE_PATH, four_level=True)
    raise ValueError(f"Unknown tiling {name!r}.")
