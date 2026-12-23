"""G23, preparation: writes the 38 broken copies of gates/protocols/g23_g28.md as patches under
gates/mutants/. Each is given here as (file, text, replacement, how often the text occurs); a site
that is not found exactly so often stops the script. Run on the fixed tree:

  python gates/g23_make_mutants.py
"""
import difflib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
K, KO = "src/sampler/fast/kernel.c", "src/sampler/fast/kernel_open.c"
FAST, OPEN = "src/sampler/fast/__init__.py", "src/sampler/fast/open.py"
STATE, RULES = "src/lattice/state.py", "src/energy/matching_rules.py"
ERR, SURV = "src/sampler/errors.py", "src/annealing/survival.py"

WAIT = """        double q = w / n;
        double wait = 1.0;
        if (q < 1.0) {
            double u = 1.0 - uniform(clock);                     /* in (0, 1] */
            wait = 1.0 + floor(log(u) / log1p(-q));
        }
        if (wait > (double)(t_end - now)) { now = t_end; break; }
        now += (long long)wait;
"""
REFRESH = "        for (int m = 0; m < 3; m++) { refresh(&t, &k, h.a[m]); refresh(&t, &k, h.b[m]); }\n"
PICK = "        int c = (int)below(pick, un, limit);\n        int status = hexagon_at(nb, idx, c, &h);\n"

MUTANTS = {
    "B01": ("expected_tile_count leaves out the orientation pair (3, 4)",
            [("src/lattice/approximant.py", "for a in range(5) for b in range(a + 1, 5))", "for a in range(5) for b in range(a + 1, 5) if (a, b) != (3, 4))", 1)]),
    "B02": ("flip_plan does not check that the tiles agree on the direction of the second family",
            [(STATE, "if signs.setdefault(i, si) != si or signs.setdefault(j, sj) != sj:", "signs.setdefault(j, sj)\n            if signs.setdefault(i, si) != si:", 1)]),
    "B03": ("the index rule of the flip accepts 0..4",
            [(STATE, "not allowed[0] <= sum(c_new)", "not allowed[0] - 1 <= sum(c_new)", 1)]),
    "B04": ("the reduction uses the first period only",
            [(STATE, "        q = n[self.c2] // b2[self.c2]\n        if q:\n            n = tuple(a - q * b for a, b in zip(n, b2))\n", "", 1)]),
    "B05": ("half_turn uses 5 - index_offset",
            [("src/lattice/shift.py", "total = 5 - 2 * state.index_offset", "total = 5 - state.index_offset", 1)]),
    "B06": ("validate_import accepts a vertex with two lifts",
            [("src/lattice/checks.py", '    check_single_lift(state)\n    try:\n        check_edge_to_edge(state)\n        if state.periods is None:', '    try:\n        check_edge_to_edge(state)\n        if state.periods is None:', 1)]),
    "B07": ("an edge whose low end has index 3 counts as a single-arrow edge too",
            [(RULES, "    if (tile.bit == 0) == at_base:\n", "    if (tile.bit == 0) == at_base and not (tile.bit == 1 and not at_base):\n", 1)]),
    "B08": ("the single arrow of edge family 0 points the other way",
            [(RULES, '    return "S", (-toward_corner if is_thick(tile.i, tile.j) else toward_corner)', '    return "S", (-toward_corner if is_thick(tile.i, tile.j) != (family == 0) else toward_corner)', 1)]),
    "B09": ("the two-edge rule takes a family of the unlike tile",
            [(RULES, "    return families.pop()\n", "    return state.tile_i[moving[odd]]\n", 1)]),
    "B10": ("an open edge costs 1",
            [(RULES, '        return self.energy_of_counts(self.census(state)["counts"])\n', '        found = self.census(state)\n        return self.energy_of_counts(found["counts"]) + found["open_edges"]\n', 1)]),
    "B11": ("compiled kernel: the cost of a flip at an index-2 centre has the wrong sign",
            [(K, "    int before = local_energy(nb, idx, c, h->dir, h->a);\n    do_flip(nb, idx, coord, c, h->dir, h->a, h->b);\n    return local_energy(nb, idx, c, h->back, h->b) - before;\n",
              "    int two = idx[c] == 2, before = local_energy(nb, idx, c, h->dir, h->a);\n    do_flip(nb, idx, coord, c, h->dir, h->a, h->b);\n    int delta = local_energy(nb, idx, c, h->back, h->b) - before;\n    return two ? -delta : delta;\n", 1)]),
    "B12": ("an uphill move is accepted with exp(-beta d / 2) (Python samplers)",
            [("src/sampler/metropolis.py", "return math.exp(-beta * delta)", "return math.exp(-beta * delta / 2)", 1)]),
    "B13": ("a move of cost 0 is accepted half the time (compiled plain run)",
            [(K, "        if (delta > 0) {\n            double u = (double)(next(acc) >> 11) * (1.0 / 9007199254740992.0);\n            go = u < pacc[delta > 12 ? 12 : delta];\n",
              "        if (delta >= 0) {\n            double u = (double)(next(acc) >> 11) * (1.0 / 9007199254740992.0);\n            go = u < (delta == 0 ? 0.5 : pacc[delta > 12 ? 12 : delta]);\n", 1)]),
    "B14": ("the last vertex slot is never picked (Python Metropolis)",
            [("src/sampler/metropolis.py", "c = slots[picks.below(len(slots))]", "c = slots[picks.below(len(slots) - 1)]", 1)]),
    "B15": ("the vertex is picked among the flippable ones (compiled runs)",
            [(K, PICK, "        int c, status;\n        do { c = (int)below(pick, un, limit); status = hexagon_at(nb, idx, c, &h); } while (status);\n", 2)]),
    "B16": ("set_beta keeps the old acceptance table (FastSampler)",
            [(FAST, "        beta = self.beta = temperature(beta)\n", '        beta = self.beta = temperature(beta)\n        if hasattr(self, "_pacc"):\n            return\n', 1)]),
    "B17": ("a run of s sweeps makes s (N - 1) attempts (FastSampler)",
            [(FAST, 'self.run_attempts(whole(sweeps, "sweeps") * self.n)', 'self.run_attempts(whole(sweeps, "sweeps") * (self.n - 1))', 1)]),
    "B18": ("compiled rejection-free: the wait is drawn with the rate of the state arrived at",
            [(KO, WAIT, "", 1),
             (KO, REFRESH, REFRESH + "        w = 0.0;\n        for (int c = 0; c < nc; c++)\n            if (count[c]) w += count[c] * table[c];\n"
              "        if (w <= 0.0) { now = t_end; result = 2; break; }\n" + WAIT, 1)]),
    "B19": ("compiled rejection-free: one neighbour of the flipped vertex keeps its old class",
            [(KO, "refresh(&t, &k, h.a[m]); refresh(&t, &k, h.b[m]); }", "refresh(&t, &k, h.a[m]); if (m < 2) refresh(&t, &k, h.b[m]); }", 1)]),
    "B20": ("run_general: zone z has the temperature of zone z + 1",
            [(FAST, "[acceptance_table(b, rule) for b in betas]", "[acceptance_table(b, rule) for b in [*betas[1:], betas[0]]]", 1)]),
    "B21": ("compiled runs: one extra number of the accept stream per attempt",
            [(K, PICK, "        int c = (int)below(pick, un, limit);\n        next(acc);\n        int status = hexagon_at(nb, idx, c, &h);\n", 2)]),
    "B22": ("OpenSampler: a pinned tile does not hold a hexagon in which it is the middle (unlike) tile",
            [(OPEN, "                if state.tile_pinned[serial]:\n                    self.frozen[v] = 1\n",
              "                if state.tile_pinned[serial]:\n                    around = state.vert_tiles[vertex]\n"
              "                    thick = [(state.tile_j[s] - state.tile_i[s]) % 5 in (1, 4) for s in around]\n"
              "                    if len(around) != 3 or thick.count((j - i) % 5 in (1, 4)) != 1:\n                        self.frozen[v] = 1\n", 1)]),
    "B23": ("tau_int without the 1/2",
            [(ERR, "    tau = max(tau, 0.5 * 1e-3)\n", "    tau = max(tau - 0.5, 0.5 * 1e-3)\n", 1)]),
    "B24": ("the error of a mean lacks the factor 2",
            [(ERR, '"error": math.sqrt(2 * tau * g0 / n)', '"error": math.sqrt(tau * g0 / n)', 1)]),
    "B25": ("blocking returns the naive error",
            [(ERR, "    tau = 0.5 * (error / naive) ** 2 if naive > 0 else 0.5\n", "    error = naive\n    tau = 0.5 * (error / naive) ** 2 if naive > 0 else 0.5\n", 1)]),
    "B26": ("jackknife with 1 / g", [(ERR, "math.sqrt((g - 1) / g * math.fsum(", "math.sqrt(1 / g * math.fsum(", 1)]),
    "B27": ("specific heat with beta", [(ERR, "return beta * beta * (m2 - m1 * m1) / n_tiles", "return beta * (m2 - m1 * m1) / n_tiles", 1)]),
    "B28": ("pooled_chi2 with one degree of freedom too many", [(ERR, "    dof = len(cells) - 1\n    return chi2, dof", "    dof = len(cells)\n    return chi2, dof", 1)]),
    "B29": ("wilson at one standard deviation", [(SURV, "Z95 = 1.959963984540054", "Z95 = 1.0", 1)]),
    "B30": ("a run cut off by the cap counts as finished at the cap",
            [(SURV, "    times, finished = times[order], finished[order]\n", "    times, finished = times[order], np.ones(len(order), dtype=bool)\n", 1)]),
    "B31": ("the third perpendicular vector has the angle of the physical one",
            [(STATE, "E_PERP = tuple((cos(4 * pi * a / 5), -sin(4 * pi * a / 5)) for a in range(5))",
              "E_PERP = tuple((cos((2 if a == 2 else 4) * pi * a / 5), -sin((2 if a == 2 else 4) * pi * a / 5)) for a in range(5))", 1)]),
    "B32": ("the width is taken about the origin (FastSampler)", [(FAST, "        h = h - h.mean(axis=0)\n", "", 1)]),
    "B33": ("K = 1 / (pi slope) in M5's exit test",
            [("scripts/m5/exit_test.py", "1 / (2 * math.pi * T.K_INFINITE)", "1 / (math.pi * T.K_INFINITE)", 1),
             ("scripts/m5/exit_test.py", "1 / (2 * math.pi * zero['slope'])", "1 / (math.pi * zero['slope'])", 1)]),
    "B34": ("the ideal tiling's width stands in for the zero-temperature average",
            [("scripts/m5/zero_temperature.py", 'w0[n] = (c["W2"]["mean"], c["W2"]["error"])', 'w0[n] = (ideal[n], c["W2"]["error"])', 1)]),
    "B35": ("size extrapolation of the energy in 1 / sqrt(N)",
            [("scripts/m5/exit_test.py", "1.0 / n] for n, f in fam])", "1.0 / math.sqrt(n)] for n, f in fam])", 1),
             ("scripts/m5/exit_test.py", "wls([1 / n for n in (521, 1364, 3571)]", "wls([1 / math.sqrt(n) for n in (521, 1364, 3571)]", 1),
             ("scripts/m5/exit_test.py", "wls([1 / n for n in cells]", "wls([1 / math.sqrt(n) for n in cells]", 1)]),
    "B36": ("the linear schedule in beta leaves out its last temperature",
            [("src/annealing/schedules.py", "* k / (steps - 1) for k in range(steps)]\n    return stepwise(betas,", "* k / (steps - 1) for k in range(steps - 1)]\n    return stepwise(betas,", 1)]),
    "B37": ("the first passage waits for an energy below the target", [(K, "while (t < attempts && e > target) {", "while (t < attempts && e >= target) {", 1)]),
    "B38": ("at zero temperature a move of cost 0 is refused",
            [(FAST, "        table = np.ascontiguousarray([acceptance_table(b, rule) for b in betas])\n",
              "        table = np.ascontiguousarray([acceptance_table(b, rule) for b in betas])\n        table[[b == math.inf for b in betas], MAX_DELTA] = 0.0\n", 1)]),
}


def main():
    out = ROOT / "gates" / "mutants"
    out.mkdir(exist_ok=True)
    for name, (what, edits) in MUTANTS.items():
        texts = {}
        for file, old, new, times in edits:
            old_text = (ROOT / file).read_text()
            text = texts.get(file, (old_text, old_text))[1]
            if text.count(old) != times:
                raise SystemExit(f"{name}: the site in {file} occurs {text.count(old)} times, not {times}")
            texts[file] = (old_text, text.replace(old, new))
        lines = [f"{name}: {what}\n\n"]
        for file, (a, b) in texts.items():
            lines += difflib.unified_diff(a.splitlines(True), b.splitlines(True), f"a/{file}", f"b/{file}")
        (out / f"{name}.patch").write_text("".join(lines))
    print(f"{len(MUTANTS)} patches")


if __name__ == "__main__":
    main()
