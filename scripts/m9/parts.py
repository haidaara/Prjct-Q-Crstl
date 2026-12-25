"""M9: every production run, part by part. Fixed before the first production run; nothing here depends on
a result. Why these numbers: docs/m9/design.md and docs/m9/exit-test.md, Section 1."""
PARTS = ("a", "b", "c", "d")
DRY = False                          # True: a few runs on pilot seeds and pilot hot starts

HOT_STARTS = 40                      # run k starts from hot start k mod 40, its obstacle stands at place k
RUNS = 40
RUNS_PAIR = 80                       # pore, pin and ghost, which carry the comparison of open and shut doors
RUNS_SLOW_DOORS = 160                # few mismatches are lost behind a slow front
DISCS = (3.0, 6.0, 10.0)
WALL_FORMS = (("disc", 2.0), ("disc", 3.0), ("disc", 6.0), ("disc", 10.0), ("disc", 14.0),
              ("ellipse", 12.0, 4.0, 0.0), ("ellipse", 12.0, 4.0, 90.0))
WALL_BETAS = (0.0, 1.0, 2.0, 3.0)


def count(n):
    return max(4, n // 10) if DRY else n


def group(part, name, runs=RUNS, **spec):
    runs = count(runs)
    seed = f"m9/pilot/dry/{part}/{name}" if DRY else f"m9/{part}/{name}"
    tag = (lambda k: f"pilot/dry/{k}") if DRY else (lambda k: k)
    return name, [{"what": "run", "seed": f"{seed}/{k}", "hot": tag(k % count(HOT_STARTS)), "place": tag(k), **spec}
                  for k in range(runs)]


def fronts(part, name, kind="pore", wall="cut", radius=6.0, v=0.3, cold=4.0, path="bent", history="front",
           then="hold", runs=RUNS, **more):
    return group(part, name, runs, kind=kind, wall=wall, form=("disc", radius), v=v, cold=cold, path=path,
                 history=history, then=then, **more)


def conditions(part):
    if part == "a":            # what a wall forces, before any front
        c = [group(part, f"walls_b{b:g}", what="walls", wall_beta=b, forms=WALL_FORMS) for b in WALL_BETAS]
    elif part == "b":          # by which door: zero temperature behind the front
        c = [fronts(part, f"doors_r{r:g}_v{v:g}", radius=r, v=v, then="cold", runs=n)
             for r in (6.0, 10.0) for v, n in ((0.03, RUNS_SLOW_DOORS), (0.3, RUNS))]
        c += [fronts(part, f"doors_r{r:g}_quench", radius=r, history="none", then="cold") for r in (6.0, 10.0)]
    elif part == "c":          # how fast, and what is left
        c = [fronts(part, "pore", runs=RUNS_PAIR), fronts(part, "pin", kind="pin", runs=RUNS_PAIR),
             fronts(part, "ghost", kind="ghost", runs=RUNS_PAIR),
             fronts(part, "pore_fit", wall="fit"), fronts(part, "pin_fit", kind="pin", wall="fit"),
             fronts(part, "pore_v0.03", v=0.03), fronts(part, "pore_v1", v=1.0),
             fronts(part, "pore_straight", path="straight"), fronts(part, "pore_uniform", history="uniform"),
             fronts(part, "pore_freeze", freeze=True),
             fronts(part, "pore_r3", radius=3.0), fronts(part, "pore_r10", radius=10.0),
             fronts(part, "pore_c3", cold=3.0), fronts(part, "pore_c5", cold=5.0),
             fronts(part, "pore_heatbath", rule="heat_bath")]
    elif part == "d":          # the lowest energy known for a layout, without a front
        c = []
        for sweeps in (3000, 30000):
            name, specs = fronts(part, f"anneal_{sweeps}", runs=20, what="anneal", sweeps=sweeps)
            c.append((name, [{**s, "seed": f"{s['seed']}/{j}"} for s in specs for j in range(3 if sweeps > 3000 else 1)]))
    else:
        raise ValueError(part)
    return dict(c)
