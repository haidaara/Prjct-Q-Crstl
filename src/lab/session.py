"""Lab session: one tiling, the moves made on it, and why (stages L1 to L3 of the lab studio).

The lab page only draws. Every number it shows comes from here:

* the M1 core (``src.lattice``) says whether the picked vertex can flip, and if not, why (the
  five ``FlipStatus`` values), and carries the flip out;
* the M3 energy (``src.energy.matching_rules``, the four-level model of Tang and Jaric 1990,
  Sec. VI D: energy = reversed single-arrow pairs, eps_SS = 1) says what a flip costs;
  ``src.lab.microscope`` lists the twelve edges of the flip so the page can show why;
* the M4 sampler (``src.sampler.metropolis.MetropolisSampler``, stage L3) makes every Monte
  Carlo decision: one vertex picked uniformly among ALL vertices (Tang and Jaric Eq. 6.1), a
  random number drawn only when dE > 0, accepted when it falls below exp(-dE/T). The lab
  reads the sampler's own record of the attempt (``sampler.last``) and never decides itself.
  Stages L1 and L2 used a teaching sampler with the same rule; their runs still replay.

Every move is reported as one event (format ``qlab-events/3``, docs/lab/design-L3.md). The
same events are what a saved run holds, so a run can be replayed on screen without Python and
checked in Python with ``replay_run``. Two speeds: a microscope trial is one full event; a
movie stretch is one event holding a short row per ACCEPTED flip (a rejected attempt changes
nothing), with full snapshots (keyframes) every so often so the page can jump in a long run.
"""

from __future__ import annotations

import json
import math
import random
from collections import Counter

from ..energy.matching_rules import MatchingRuleEnergy
from ..lattice.state import E_PAR, FlipStatus, TilingState, project
from ..measures.violations import arrow_on_edge, tile_bit, violation_census
from ..sampler.metropolis import INF, MetropolisSampler, acceptance
from .microscope import (MismatchNames, changes_of, check_strip, hexagon_edges, movie_row,
                         paper_arrows, strip_delta, tiles_after)
from .panels import all_arrows, panels

# Version 3 (stage L3): the M4 sampler decides; trial events carry the twelve-edge strip, the
# attempt number and the mismatch names, and no stored sentence (the page writes it from the
# numbers with the template WHY_TEMPLATE); new kinds "set-T", "movie" and "keyframe".
# Version 2 (stage L2) added arrows and panel keyframes. Versions 1 and 2 still replay.
EVENT_FORMAT = "qlab-events/3"
SNAPSHOT_FORMAT = "qlab-snapshot/3"
RUN_FORMAT = "qlab-run/3"
RUN_FORMATS = ("qlab-run/1", "qlab-run/2", "qlab-run/3")
WHY_TEMPLATE = "qlab-why/1"
MOVE_KINDS = ("trial", "click", "undo", "redo")
KINDS = MOVE_KINDS + ("set-T", "movie", "keyframe")
# Names kept for stages L4 to L6 (pins, pores, the damage brush, the growth front). Their
# contents are fixed in those stages; until then a reader refuses them, as it refuses any kind
# it does not know, instead of skipping it.
RESERVED_KINDS = ("pin", "pore", "brush", "front")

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


# ---------------------------------------------------------------------- refusals
STATUS_CODE = {s.name: int(s) for s in FlipStatus}
OUTCOME_OF = {"ACCEPTED": "accepted", "THERMAL": "rejected"}


def why_refused(state, c, status, plan):
    """One sentence on why the vertex c cannot flip (status is not DONE). Kept for the replay
    of version 1 and 2 runs, which stored their sentence; version 3 events store none."""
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


def beta_of(temperature):
    t = float(temperature)
    if t != t or t < 0:
        raise ValueError("Temperature must be zero or positive.")
    return INF if t == 0 else 1.0 / t


# ---------------------------------------------------------------------- the session
class LabSession:
    """A tiling under the four-level model, the M4 sampler that moves it, and an event log."""

    def __init__(self, state, name="tiling", seed=1, temperature=1.0, generator="mt19937"):
        if not state.four_level:
            raise ValueError("The lab runs the four-level model only: switch the rule on.")
        if state.rule is not None:
            raise ValueError("A state with a rule hook cannot be shown: the rule is not recorded.")
        self.state = state
        self.name = name
        self.seed = int(seed)
        self.generator = generator
        self.temperature = float(temperature)
        census = violation_census(state, "index")
        bad = {k: v for k, v in census["counts"].items() if k != "single" and v}
        if bad or census["undecorated_tiles"]:
            raise ValueError(f"State outside the four-level model: {bad}, "
                             f"{census['undecorated_tiles']} undecorated tiles.")
        self.model = MatchingRuleEnergy.four_level()
        self.sampler = MetropolisSampler(state, self.model, beta_of(self.temperature), seed=self.seed,
                                         generator=generator)
        self.mismatches = set(census["single"])
        self.energy = len(self.mismatches)
        if self.sampler.energy != self.energy:      # M2's census and M3's count must agree
            raise AssertionError(f"M2 counts {self.energy} mismatches, M3 {self.sampler.energy}.")
        self.names = MismatchNames(self.mismatches)
        self.events = []
        self.hand = Counter()       # outcomes of moves by hand
        self.flips = 0
        self.histogram = None       # src.lab.histogram.StateHistogram, on the small cells
        self._snapshot_bytes = None
        self._rows_since_key = 0
        self.initial = self.snapshot()

    # ------------------------------------------------------------------ counters
    @property
    def trials(self):
        """Monte Carlo attempts so far (the sampler's clock)."""
        return self.sampler.attempts

    @property
    def tally(self):
        out = Counter()
        for name, n in self.sampler.counts.items():
            if n:
                out[OUTCOME_OF.get(name, name)] += n
        out.update(self.hand)
        return out

    def counts(self):
        """The sampler's own counters, by its outcome names."""
        return dict(self.sampler.counts)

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
            "sampler": self.sampler.name,
            "periods": None if periods is None else [list(p) for p in periods],
            "plane_periods": None if periods is None else [list(project(p)) for p in periods],
            "basis": [list(e) for e in E_PAR],
            "index_offset": st.index_offset,
            "tiles": [list(st.tile_base[s]) + [st.tile_i[s], st.tile_j[s]] for s in range(len(st.tile_base))],
            "present": [int(x) for x in st.tile_present],
            "pinned": [int(x) for x in st.tile_pinned],
            # Slot order: the list a uniform pick draws from. A flip puts the new centre in the
            # slot of the old one (M1 core), so movie rows name vertices by slot.
            "vertices": [[list(v), self.vertex_status(v), len(st.vert_tiles[v])] for v in st.slot_vert],
            "mismatches": [_edge_json(e) for e in sorted(self.mismatches)],
            "mismatch_names": self.names.as_list(),
            "arrows": all_arrows(st),
            "energy": self.energy,
            "n_events": len(self.events),
            "trials": self.trials,
            "attempts": self.trials,
            "flips": self.flips,
            "tally": dict(self.tally),
            "counts": self.counts(),
            "seed": self.seed,
            "temperature": self.temperature,
            "checksum": checksum(st),
        }

    # ------------------------------------------------------------------ describing a move
    def _cube(self, plan):
        tiles, signs, c_new, c = plan
        st = self.state
        return {"centre": list(c), "signs": {str(f): s for f, s in sorted(signs.items())},
                "tiles": [[s, st.tile_i[s], st.tile_j[s]] for s in tiles]}

    def _describe(self, kind, c, temperature=None, detail=True):
        """The event of a move at c, before anything is decided: what the core plans and what
        the flip would cost, edge by edge. The state is not changed. The twelve-edge strip is
        always computed and checked; with ``detail`` False it is not put in the event (fast
        play and long runs, where no one reads it: it is about 1.6 KB per allowed flip)."""
        st = self.state
        status, plan = st.flip_plan(c)
        ev = {"n": len(self.events), "kind": kind, "vertex": list(c), "index": st.index(c),
              "n_tiles": len(st.vert_tiles[c]), "status": status.name}
        if kind == "trial":
            ev["T"] = temperature
            ev["slot"] = st.vert_slot[c]
        if plan is None:
            ev["outcome"] = "no-hexagon"
            return ev, None, None
        tiles, signs, c_new, _ = plan
        ev["new_vertex"] = list(c_new)
        ev["new_index"] = st.index(c_new)
        ev["cube"] = self._cube(plan)
        if status is not DONE:
            ev["outcome"] = "refused"
            return ev, plan, None
        strip = hexagon_edges(st, self.model, plan)
        toggled = check_strip(st, plan, strip)      # the two edges of M3's rule
        if detail:
            ev["toggled"] = toggled
            ev["edges"] = strip
        after = tiles_after(st, self.model, plan)
        ev["moves"] = [[s, list(st.tile_base[s]), list(after[s].corners[0])] for s in tiles]
        ev["arrows"] = [[s, paper_arrows(after[s])] for s in tiles]       # after the flip
        ev["mismatch_before"] = sorted(r["edge"] for r in strip if r["before"] == "single")
        ev["mismatch_after"] = sorted(r["edge"] for r in strip if r["after"] == "single")
        d = strip_delta(strip)
        ev["dE"] = d
        ev["e_before"] = self.energy
        ev["e_trial"] = self.energy + d
        return ev, plan, strip

    def _carried_out(self, ev, plan, strip):
        """Bookkeeping after a flip the core has made: mismatches, names, energy, dots."""
        st = self.state
        for s, _, new in ev["moves"]:
            if list(st.tile_base[s]) != new:
                raise AssertionError(f"Tile {s} landed at {st.tile_base[s]}, the strip said {new}.")
        healed, created = changes_of(strip)
        self.mismatches.difference_update(healed)
        self.mismatches.update(created)
        self.energy += ev["dE"]
        self.flips += 1
        ev["mis"] = self.names.apply(healed, created)
        outline = set()
        for s in plan[0]:
            outline.update(st.tile_corners[s])
        ev["dots"] = [[list(v), self.vertex_status(v), len(st.vert_tiles[v])] for v in sorted(outline)]

    def _finish(self, ev, changed):
        ev["changed"] = changed
        ev["E"] = self.energy
        ev["flips"] = self.flips
        ev["trials"] = self.trials
        self.events.append(ev)
        return ev

    # ------------------------------------------------------------------ moves by hand
    def click(self, vertex, kind="click"):
        """Flip by hand at the vertex (any periodic image). Always carried out when the core
        allows it, whatever it costs; the event says what it cost. No Monte Carlo test, no
        attempt counted.

        ``kind`` is "click", or "undo" / "redo" when the page takes back or makes again a flip
        (it sends the centre to flip; the engine still decides and counts as for any flip)."""
        if kind not in ("click", "undo", "redo"):
            raise ValueError(f"Unknown kind of hand move {kind!r}.")
        st = self.state
        c = st.canonical(tuple(vertex))
        ev, plan, strip = self._describe(kind, c)
        if strip is None:
            self.hand[ev["status"]] += 1
            return self._finish(ev, changed=False)
        done, landed = st.flip(c)
        if done is not DONE or tuple(landed) != tuple(plan[2]):
            raise RuntimeError(f"Flip at {c} was planned but not carried out ({done}).")
        ev["outcome"] = {"click": "flipped", "undo": "undone", "redo": "redone"}[kind]
        self._carried_out(ev, plan, strip)
        self.sampler.energy = self.energy          # the sampler's running total follows the hand
        self.hand[ev["outcome"]] += 1
        if self.histogram is not None:
            self.histogram.restart(self, "a flip by hand")
        return self._finish(ev, changed=True)

    # ------------------------------------------------------------------ temperature
    def set_temperature(self, temperature):
        """Change T for the next attempts; logged as a "set-T" event at the attempt number
        where it takes effect (nothing is logged when T does not change)."""
        t = float(temperature)
        beta = beta_of(t)
        if t == self.temperature:
            return None
        self.sampler.set_beta(beta)
        self.temperature = t
        ev = {"n": len(self.events), "kind": "set-T", "T": t, "attempt": self.trials}
        if self.histogram is not None:
            self.histogram.restart(self, f"T changed to {t:g}")
        return self._finish(ev, changed=False)

    # ------------------------------------------------------------------ the microscope
    def _peek(self):
        """The vertex the sampler will pick next: its pick stream read and put back (the
        stream's own mark/rewind, as a failed attempt does), so the lab can describe the move
        before the sampler makes it. The sampler then draws the same number again; ``trial``
        checks that it picked this vertex."""
        stream = self.sampler.pick_stream
        slots = self.state.slot_vert
        stream.mark()
        c = slots[stream.below(len(slots))]
        stream.rewind()
        return c

    def trial(self, temperature=None, detail=True):
        """One Monte Carlo attempt of the M4 sampler, described in full (``detail``: with the
        twelve-edge strip in the event)."""
        if temperature is not None:
            self.set_temperature(temperature)
        sm, st = self.sampler, self.state
        c = self._peek()
        ev, plan, strip = self._describe("trial", c, self.temperature, detail)
        outcome = sm.step()
        picked, _, delta, drawn, new_centre = sm.last
        if picked != c:
            raise AssertionError(f"The sampler picked {picked}, the lab described {c}.")
        ev["attempt"] = sm.attempts
        if strip is None:
            if outcome != ev["status"]:
                raise AssertionError(f"Core says {ev['status']}, sampler {outcome}.")
            self._sample()
            return self._finish(ev, changed=False)
        if delta != ev["dE"]:
            raise AssertionError(f"Strip gives dE = {ev['dE']}, the sampler {delta}.")
        ev["p_accept"] = acceptance(sm.beta, delta)
        ev["draw"] = drawn
        ev["outcome"] = OUTCOME_OF[outcome]
        changed = outcome == "ACCEPTED"
        if changed:
            if tuple(new_centre) != tuple(plan[2]):
                raise AssertionError(f"The sampler moved the centre to {new_centre}, not {plan[2]}.")
            self._carried_out(ev, plan, strip)
            if self.energy != sm.energy:
                raise AssertionError(f"Lab energy {self.energy}, sampler {sm.energy}.")
        self._sample()
        return self._finish(ev, changed=changed)

    def trials_batch(self, count, temperature=None, until_flips=None, detail=True):
        """Up to ``count`` attempts described in full; stops early once ``until_flips``
        state changes were made in this batch."""
        out, made = [], 0
        if temperature is not None:
            ev = self.set_temperature(temperature)
            if ev is not None:
                out.append(ev)
        for _ in range(int(count)):
            ev = self.trial(detail=detail)
            out.append(ev)
            made += ev["changed"]
            if until_flips is not None and made >= until_flips:
                break
        return out

    def _sample(self):
        if self.histogram is not None and self.sampler.attempts % len(self.state.slot_vert) == 0:
            self.histogram.record(self.state)

    # ------------------------------------------------------------------ the movie
    def movie(self, attempts, temperature=None):
        """``attempts`` attempts of the M4 sampler at full speed. Returns the new events: one
        "movie" event with a row per accepted flip (``microscope.movie_row``), the counters at
        its end, and a "keyframe" snapshot when the rows written since the last one have grown
        as large as a snapshot (so keyframes stay at most about half of a saved movie)."""
        out = []
        if temperature is not None:
            ev = self.set_temperature(temperature)
            if ev is not None:
                out.append(ev)
        sm, st, model, names = self.sampler, self.state, self.model, self.names
        n_slots = len(st.slot_vert)
        rows, start = [], sm.attempts
        e0 = self.energy
        for _ in range(int(attempts)):
            slot = None
            if sm.step() == "ACCEPTED":
                c, _, delta, _, new_centre = sm.last
                slot = st.vert_slot[new_centre]
                rows.append(movie_row(st, model, names, sm.attempts, c, new_centre, delta, slot))
            if self.histogram is not None and sm.attempts % n_slots == 0:
                self.histogram.record(st)
        for row in rows:
            for name, low, fam, sign in row[6]:
                (self.mismatches.add if sign > 0 else self.mismatches.discard)((tuple(low), fam))
        self.energy = sm.energy
        self.flips += len(rows)
        if self.energy - e0 != sum(r[3] for r in rows) or len(self.mismatches) != self.energy:
            raise AssertionError("Movie rows do not add up to the sampler's energy.")
        ev = {"n": len(self.events), "kind": "movie", "T": self.temperature, "from": start,
              "to": sm.attempts, "rows": rows, "counts": self.counts()}
        out.append(self._finish(ev, changed=bool(rows)))
        self._rows_since_key += len(dumps(rows))
        if self._snapshot_bytes is None:
            self._snapshot_bytes = len(dumps(self.initial))
        if self._rows_since_key >= self._snapshot_bytes:
            out.append(self.keyframe())
        return out

    def keyframe(self):
        """A full snapshot as an event: a replay can start here instead of at the beginning."""
        self._rows_since_key = 0
        ev = {"n": len(self.events), "kind": "keyframe"}
        ev["snapshot"] = self.snapshot()
        return self._finish(ev, changed=False)

    # ------------------------------------------------------------------ runs
    def panel(self, parts=("perp", "diffraction")):
        """The L2 panels of the state now, as of the last event."""
        out = panels(self.state, len(self.events) - 1, parts)
        out["attempts"] = self.trials
        return out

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
            "why_template": WHY_TEMPLATE,
            "provenance": provenance,
            "settings": {"seed": self.seed, "name": self.name, "generator": self.generator,
                         "sampler": "M4 MetropolisSampler: " + self.sampler.name,
                         "temperature": self.initial["temperature"]},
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


def check_kind(ev):
    kind = ev.get("kind")
    if kind in KINDS:
        return kind
    if kind in RESERVED_KINDS:
        raise ValueError(f"Event {ev.get('n')} is of kind {kind!r}, a name kept for stages L4 to L6 "
                         "whose contents are not fixed yet: this reader cannot apply it.")
    raise ValueError(f"Event {ev.get('n')} is of an unknown kind {kind!r}: refused, not skipped.")


def keyframe_numbers(events, count):
    """-1 (the start), about ``count`` - 2 event numbers spread evenly over the events that
    changed the state, and the last event."""
    changed = [ev["n"] for ev in events if ev.get("changed")]
    out = {-1}
    if events:
        out.add(events[-1]["n"])
    inner = max(0, count - 2)
    for k in range(inner):
        if changed:
            out.add(changed[min(len(changed) - 1, (k + 1) * len(changed) // (inner + 1))])
    return sorted(out)


def _replay_changes(st, ev):
    """Make the state changes of one recorded event again on ``st`` (no decisions)."""
    kind = check_kind(ev)
    if kind in MOVE_KINDS:
        if ev["changed"]:
            done, landed = st.flip(st.canonical(tuple(ev["vertex"])))
            if done is not DONE or list(landed) != ev["new_vertex"]:
                raise AssertionError(f"Event {ev['n']} does not replay ({done}).")
    elif kind == "movie":
        for row in ev["rows"]:
            slot, new_centre = row[1], row[2]
            old = st.slot_vert[slot]
            done, landed = st.flip(old)
            if done is not DONE or list(landed) != new_centre:
                raise AssertionError(f"Movie row at attempt {row[0]} does not replay ({done}).")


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
        _replay_changes(st, ev)
        if ev["n"] == wanted[k]:
            out.append(panels(st, ev["n"], parts))
            k += 1
    return out


def replay_run(run, check_random=True):
    """Re-make every event of a saved run with the engine and compare it with the record.

    Version 3: a new session on the initial snapshot with the recorded seed; every trial is
    made again by the M4 sampler (so the picks and random numbers are drawn again from the
    seed) and every field the page uses must agree; every movie stretch is run again and its
    rows must agree exactly; every keyframe must equal the state reached. With
    ``check_random=False`` (or for version 1 and 2 runs, made with the teaching sampler) the
    recorded vertex and random number are used instead of new draws: the geometry, the energy
    change, the probability and the outcome are still recomputed and compared. Returns the
    final state; raises AssertionError on the first disagreement."""
    if run.get("format") not in RUN_FORMATS:
        raise ValueError("Not a lab run file.")
    if run["format"] != RUN_FORMAT:
        return _replay_legacy(run, check_random)
    snap = run["initial"]
    st = state_from_snapshot(snap)
    session = LabSession(st, name=snap["name"], seed=run["settings"]["seed"],
                         temperature=snap["temperature"],
                         generator=run["settings"].get("generator", "mt19937"))
    session.events = []
    trial_keys = ("vertex", "status", "outcome", "new_vertex", "moves", "mismatch_before",
                  "mismatch_after", "dE", "p_accept", "draw", "E", "changed", "arrows", "edges",
                  "toggled", "mis", "dots", "attempt")
    for rec in run["events"]:
        kind = check_kind(rec)
        if kind == "set-T":
            ev = session.set_temperature(rec["T"])
            if ev is None or (check_random and ev["attempt"] != rec["attempt"]):
                raise AssertionError(f"Event {rec['n']}: temperature change does not replay.")
            continue
        if kind == "keyframe":
            # the whole snapshot, not only its checksum: the page starts scrubbing from it
            # (tiles, energy, mismatches and their names, counters must all be the state reached)
            mine = json.loads(dumps(session.snapshot()))
            theirs = rec["snapshot"]
            skip = () if check_random else ("attempts", "counts", "sampler", "tally", "trials", "n_events", "flips")
            bad = sorted(k for k in set(mine) | set(theirs) if k not in skip and not same_record(mine.get(k), theirs.get(k)))
            if bad:
                raise AssertionError(f"Keyframe {rec['n']}: the snapshot differs from the state reached ("
                                     + ", ".join(f"{k}: {theirs.get(k)!r:.60} recorded, {mine.get(k)!r:.60} replayed" for k in bad) + ").")
            session.events.append(rec)
            continue
        if kind == "movie":
            if session.temperature != rec["T"]:
                raise AssertionError(f"Event {rec['n']}: recorded at T = {rec['T']}, session at {session.temperature}.")
            if check_random and session.trials != rec["from"]:
                raise AssertionError(f"Event {rec['n']}: starts at attempt {rec['from']}, session at {session.trials}.")
            if check_random:
                before = len(session.events)
                new = session.movie(rec["to"] - rec["from"])
                ev = next(e for e in new if e["kind"] == "movie")
                if json.loads(dumps(ev["rows"])) != rec["rows"] or ev["counts"] != rec["counts"]:
                    raise AssertionError(f"Event {rec['n']}: the movie rows differ from the record.")
                # a keyframe the replay wrote is matched by the recorded one that follows
                session.events = session.events[:before] + [e for e in session.events[before:] if e["kind"] != "keyframe"]
                session._rows_since_key = 0
            else:
                _apply_rows(session, rec)
            continue
        if kind == "trial":
            before = len(session.events)
            ev = session.trial(rec["T"], detail="edges" in rec) if check_random else _forced_trial(session, rec)
            if ev["kind"] == "set-T":
                raise AssertionError("Unexpected temperature change.")
            # drop only a temperature change this trial call wrote (the recorded one came before)
            session.events = session.events[:before] + [e for e in session.events[before:] if e["kind"] != "set-T"]
            if check_random:
                session.events = session.events[:-1] + [ev]
        else:
            ev = session.click(tuple(rec["vertex"]), kind)
        for key in trial_keys:
            if key == "attempt" and not check_random:
                continue
            if key in rec and json.loads(dumps(rec.get(key))) != json.loads(dumps(ev.get(key))):
                raise AssertionError(f"Event {rec['n']}: {key} recorded {rec.get(key)!r}, "
                                     f"engine {ev.get(key)!r}.")
    if checksum(st) != run["final_checksum"]:
        raise AssertionError("Final checksum differs from the record.")
    if run.get("panels"):
        _check_panels(run)
    return st


def _apply_rows(session, ev):
    """Make the flips of a recorded movie stretch with the core and take its mismatch changes
    and names as recorded (used when new draws are not wanted); the energy must add up."""
    st = session.state
    _replay_changes(st, ev)
    for row in ev["rows"]:
        for name, low, fam, sign in row[6]:
            e = (tuple(low), fam)
            if sign > 0:
                session.mismatches.add(e)
                session.names.names[e] = name
                session.names.next = max(session.names.next, name + 1)
            else:
                session.mismatches.discard(e)
                session.names.names.pop(e, None)
        session.energy += row[3]
        session.flips += 1
    census = violation_census(st, "index")
    if set(census["single"]) != session.mismatches or len(session.mismatches) != session.energy:
        raise AssertionError(f"Event {ev['n']}: the recorded rows do not give the state's mismatches.")
    session.sampler.energy = session.energy


def _forced_trial(session, rec):
    """A trial at the recorded vertex with the recorded random number: the lab's own reading
    of the Metropolis rule, used only when new draws are not wanted. The sampler's clock is
    not advanced; the state change is made by the core."""
    st = session.state
    c = st.canonical(tuple(rec["vertex"]))
    ev, plan, strip = session._describe("trial", c, rec["T"])
    ev["attempt"] = rec.get("attempt")
    if strip is None:
        ev["changed"], ev["E"] = False, session.energy
        return ev
    d = ev["dE"]
    p = acceptance(beta_of(rec["T"]), d)
    keep = d <= 0 or (rec.get("draw") is not None and rec["draw"] < p)
    ev["p_accept"], ev["draw"] = p, (rec.get("draw") if d > 0 else None)
    ev["outcome"] = "accepted" if keep else "rejected"
    if keep:
        done, _ = st.flip(c)
        if done is not DONE:
            raise AssertionError(f"Event {rec['n']}: the core refuses the recorded flip.")
        session._carried_out(ev, plan, strip)
    ev["changed"], ev["E"] = keep, session.energy
    return ev


def _replay_legacy(run, check_random):
    """Replay of a version 1 or 2 run (teaching sampler: one ``random.Random(seed)``, a
    ``randrange`` for the pick and a ``random()`` only when dE > 0)."""
    snap = run["initial"]
    st = state_from_snapshot(snap)
    session = LabSession(st, name=snap["name"], seed=run["settings"]["seed"])
    rng = random.Random(run["settings"]["seed"])
    for rec in run["events"]:
        if rec["kind"] == "trial":
            if check_random:
                c = st.slot_vert[rng.randrange(len(st.slot_vert))]
                if list(c) != rec["vertex"]:
                    raise AssertionError(f"Event {rec['n']}: pick {c} differs from the record.")
            fake = dict(rec)
            if check_random and rec.get("dE") is not None and rec["dE"] > 0:
                fake["draw"] = rng.random()
            ev = _forced_trial(session, fake)
        else:
            ev = session.click(tuple(rec["vertex"]), rec["kind"])
        # (the order of the three tiles may differ: the L1/L2 engine flipped a rejected trial
        # and back, which reorders the core's lists of tiles at a vertex; the set is compared)
        for key in ("vertex", "status", "outcome", "new_vertex", "moves", "mismatch_before",
                    "mismatch_after", "dE", "draw", "E", "changed"):
            a, b = json.loads(dumps(rec.get(key))), json.loads(dumps(ev.get(key)))
            if key == "moves" and a and b:
                a, b = sorted(a), sorted(b)
            if a != b:
                raise AssertionError(f"Event {rec['n']}: {key} recorded {rec.get(key)!r}, "
                                     f"engine {ev.get(key)!r}.")
        if rec.get("p_accept") is not None and abs(rec["p_accept"] - ev["p_accept"]) > 1e-12:
            raise AssertionError(f"Event {rec['n']}: p_accept differs.")
        if "arrows" in rec and rec["changed"] and sorted(rec["arrows"]) != sorted(ev["arrows"]):
            raise AssertionError(f"Event {rec['n']}: arrows differ.")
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


def same_record(a, b, tol=1e-9):
    """Two JSON values agree: whole numbers, texts and structure exactly, other numbers within
    ``tol``. The cosines of the C library differ in the last digit between Linux and Windows, and
    with them every position and width; a run recorded on one must replay on the other."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same_record(a[k], b[k], tol) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same_record(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, float) and isinstance(b, (int, float)) or isinstance(b, float) and isinstance(a, int):
        return a == b or abs(a - b) <= tol
    return a == b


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
