"""Read-only probes for the Desktop simulator. Results go to an explicit output path."""
import argparse
import contextlib
import copy
import hashlib
import io
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import tomllib


CLEAN = Path("data/sample_example/processed/penrose_tiling_energy_initialized.json")
ARCHIVE = CLEAN.parent.parent / "obstacles"
PINS = ARCHIVE / "fixed_defects_density_0.1.json"
PORES = ARCHIVE / "pores_density_0.1.json"
CONFIG = Path("configs/phase2_experiments.toml")
CALIBRATION = Path("configs/phason_calibration.json")
CLUSTER = [3592, 3593, 4362]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def xy(tile):
    return tuple(sorted(tuple(v) for v in tile["vertices"]))


def graph_changes(state, initial):
    return {
        "geometry": [a["id"] for a,b in zip(state["tiles"], initial["tiles"]) if xy(a)!=xy(b)],
        "neighbors": sum(sorted(a.get("neighbors", [])) != sorted(b.get("neighbors", []))
                         for a,b in zip(state["tiles"], initial["tiles"])),
    }


def graph_audit(data):
    from collections import defaultdict
    edges = defaultdict(list)
    for tile in data["tiles"]:
        if tile.get("removed"):
            continue
        vs = xy(tile)
        assert len(set(vs)) == 4
        for a,b in zip(tile["vertices"], tile["vertices"][1:]+tile["vertices"][:1]):
            edges[tuple(sorted((tuple(a),tuple(b))))].append(tile["id"])
    expected = defaultdict(set)
    for touching in edges.values():
        if len(touching)==2:
            a,b=touching
            expected[a].add(b)
            expected[b].add(a)
    return {
        "tiles":len(data["tiles"]),
        "polygon_neighbor_mismatches":sum(expected[t["id"]]!=set(t.get("neighbors",[])) for t in data["tiles"]),
        "graph_neighbor_mismatches":sum(
            set(data["adjacency_graph"].get(str(t["id"]),data["adjacency_graph"].get(t["id"],[])))!=set(t.get("neighbors",[]))
            for t in data["tiles"]),
        "non_manifold_edges":sum(len(touching)>2 for touching in edges.values()),
        "removed":sum(bool(t.get("removed")) for t in data["tiles"]),
        "fixed_defects":sum(t.get("obstacle_type")=="fixed_defect" for t in data["tiles"]),
    }


def audit_mc():
    import numpy as np
    from src.simulation.mc_engine import MonteCarloEngine
    from src.utils.script_utils import setup_simulation_components
    from src.utils.energy_utils import compute_total_energy_fresh
    initial=load(CLEAN)
    base=load(CALIBRATION)
    _, scorer, _=setup_simulation_components()

    def engine(temperature, **config):
        _, energy, flips=setup_simulation_components()
        return MonteCarloEngine(temperature,energy,flips,config)

    def forced(temperature,reject=False):
        data=copy.deepcopy(initial)
        try:
            mc=engine(temperature)
        except ValueError as exc:
            return {"temperature":str(temperature),"result":None,"error":type(exc).__name__,
                    "rejected_at":"construction","changes":graph_changes(data,initial),
                    "fresh":compute_total_energy_fresh(scorer,copy.deepcopy(data))}
        mc.initialize_energy(data)
        pool=mc.flip_engine.find_flippable_hexagons(data)
        assert any(set(ids)==set(CLUSTER) for ids in pool)
        mc.flip_engine.find_flippable_hexagons=lambda _:[CLUSTER]
        if reject:
            mc._metropolis_accept=lambda _:False
        error=None
        result=None
        try:
            result=mc.run_step(data)
        except (ZeroDivisionError,OverflowError,ValueError) as exc:
            error=type(exc).__name__
        fresh=compute_total_energy_fresh(scorer,copy.deepcopy(data))
        return {"temperature":str(temperature),"result":result,"error":error,
                "changes":graph_changes(data,initial),"tracked":mc.current_energy,"fresh":fresh}

    def proposals(verify):
        data=copy.deepcopy(initial)
        mc=engine(2.0,verify_energy=verify,verify_frequency=1.0)
        mc.initialize_energy(data)
        apply=mc.flip_engine.apply_flip
        moves=[]
        def traced(ids, tiling):
            moves.append(list(ids))
            return apply(ids,tiling)
        mc.flip_engine.apply_flip=traced
        random.seed(123)
        steps=[mc.run_step(data) for _ in range(6)]
        return {"moves":moves,"steps":steps,"tracked":mc.current_energy,
                "fresh":compute_total_energy_fresh(scorer,copy.deepcopy(data))}

    _,energy,flips=setup_simulation_components()
    data=copy.deepcopy(initial)
    initial_energy=compute_total_energy_fresh(scorer,copy.deepcopy(data))
    previous=flips.find_flippable_hexagons(data)
    cluster=[2971,2972,3355]
    assert flips.apply_flip(cluster,data)
    following=flips.find_flippable_hexagons(data)
    changed_energy=compute_total_energy_fresh(scorer,copy.deepcopy(data))
    projection=np.array(base["M_par"])
    origin=np.array(base["origin"])
    stale={}
    for tid in cluster:
        tile=data["tiles"][tid]
        a,b=sorted(s["family"] for s in tile["strips"])
        n=np.array(tile["lattice_coords"],dtype=float)
        n[a]-=.5
        n[b]-=.5
        stale[str(tid)]=float(np.linalg.norm(projection@n+origin-tile["center"]))
    assert flips.apply_flip(cluster,data)
    inverse=graph_changes(data,initial)
    inverse["max_nearest_corner_difference"]=max(
        min(math.dist(v,w) for w in initial["tiles"][tid]["vertices"])
        for tid in cluster for v in data["tiles"][tid]["vertices"])

    immobile=copy.deepcopy(initial)
    immobile["tiles"][CLUSTER[0]]["immobile"]=True
    candidate_uses_immobile=any(set(ids)==set(CLUSTER) for ids in flips.find_flippable_hexagons(immobile))

    return {
        "zero_temperature":forced(0.0),
        "negative_temperature":forced(-0.1),
        "nan_temperature":forced(math.nan),
        "forced_rejection":forced(0.8,reject=True),
        "rng_verification_off":proposals(False),
        "rng_verification_on":proposals(True),
        "candidate_pool":{"before":len(previous),"after":len(following),
                          "forward_occurrences":sum(set(ids)==set(cluster) for ids in previous),
                          "reverse_occurrences":sum(set(ids)==set(cluster) for ids in following),
                          "energy_change":changed_energy-initial_energy},
        "stale_lift_center_error":stale,
        "inverse_roundtrip":inverse,
        "immobile_with_flippable_true_enters_pool":candidate_uses_immobile,
    }


def audit_inputs():
    from src.obstacle.obstacle_creator import ObstacleCreator, ObstacleSpec
    from src.energy.phason_strain import PhasonStrainCalculator
    from src.utils.config import ConfigManager
    from src.utils.script_utils import setup_simulation_components
    from src.utils.energy_utils import compute_total_energy_fresh
    from src.obstacle_healing.regions import select_measurement_tiles
    from src.obstacle_healing.experiment import ObstacleHealingExperiment
    initial=load(CLEAN)
    pins=load(PINS)
    creator=ObstacleCreator(ConfigManager(str(CONFIG)))
    zero=creator.create_obstacles(initial,ObstacleSpec(type="fixed_defects",density=0.0,positions=[],radii=None))
    empty=copy.deepcopy(initial)
    for tile in empty["tiles"]:
        tile["flippable"]=False
    try:
        creator.create_obstacles(empty,ObstacleSpec(type="fixed_defects",density=0.1,positions=[],radii=None))
        empty_error=None
    except (ValueError, ZeroDivisionError) as exc:
        empty_error=type(exc).__name__
    calculator=PhasonStrainCalculator.from_calibration_file(str(CALIBRATION),stiffness=0.3)
    tid=57
    cold=calculator.diagnostics_for_tile(tid,initial)
    baseline=calculator.compute_energy_for_tile(tid,initial)
    shifted=copy.deepcopy(initial)
    shifted["tiles"][tid]["lattice_coords"]=[v+1 for v in initial["tiles"][tid]["lattice_coords"]]
    after_shift=calculator.diagnostics_for_tile(tid,shifted)
    warm=calculator.compute_energy_for_tile(tid,shifted)
    calculator.clear_cache()
    recalculated=calculator.compute_energy_for_tile(tid,shifted)

    config=tomllib.loads(Path("configs/obstacle_healing.toml").read_text())
    regions=config["regions"]
    def ids(tiling):
        return select_measurement_tiles(tiling,mode="fixed_defects",inner=regions["annulus_inner"],
                                        outer=regions["annulus_outer"],fixed_k=regions["fixed_k"])
    measurement=ids(pins)

    def existing_threshold(scale):
        values=sorted(float(pins["tiles"][i]["local_energy"])*scale for i in measurement)
        return max(values[int(.999*(len(values)-1))]*1.5,sum(values)/len(values)*2.5)

    _,energy,_=setup_simulation_components()
    compute_total_energy_fresh(energy,pins)
    thresholds=[existing_threshold(s) for s in (1.0,.01)]
    flags=[sum(pins["tiles"][i]["local_energy"]>threshold for i in measurement) for threshold in thresholds]
    config["run"]["overwrite"]=False
    config["logging"]["mode"]="normal"
    config["damage"]["enabled"]=False
    config["anneal"]["schedule"]=[{"T":0.3,"steps":1}]
    with tempfile.TemporaryDirectory(prefix="qc-healing-") as tmp:
        altered=load(PINS)
        for tile in altered["tiles"]:
            if tile.get("local_energy") is not None:
                tile["local_energy"]*=0.01
        altered_path=Path(tmp)/"scaled.json"
        altered_path.write_text(json.dumps(altered),encoding="utf-8")
        smoke={}
        for name,path in (("original",PINS),("scaled",altered_path)):
            result=ObstacleHealingExperiment(str(path),tmp,run_name=name,cfg=config).run()
            smoke[name]=result["summary"]
    return {
        "archived_graphs":{p.name:graph_audit(load(p)) for p in (CLEAN,PORES,PINS)},
        "zero_requested_density_added_pins":sum(t.get("obstacle_type")=="fixed_defect" for t in zero["tiles"]),
        "empty_eligible_pool_exception":empty_error,
        "clean_input_fixed_mode_measurement_sites":len(ids(initial)),
        "threshold_cache_probe":{"measurement_sites":len(measurement),"thresholds":thresholds,"flags":flags},
        "desktop_healing_entrypoint":smoke,
        "lift_cache_probe":{"tile":tid,"original":cold,"shifted":after_shift,"original_score":baseline,
                            "shifted_warm_score":warm,"shifted_cold_score":recalculated},
    }


def audit_growth():
    import importlib.util
    from unittest.mock import patch
    from src.energy.widom_inspired_energy import WidomInspiredEnergy
    from src.simulation.growth_engine import GrowthSimulator
    from src.simulation.mc_engine import MonteCarloEngine
    from src.utils.script_utils import setup_simulation_components
    from src.utils.energy_utils import compute_total_energy_fresh
    cases={}
    for path in (CLEAN,PORES,PINS):
        data=load(path)
        _,energy,flips=setup_simulation_components()
        energy.params.treat_ungrown_as_vacuum=True
        mc=MonteCarloEngine(.8,energy,flips)
        growth=GrowthSimulator(mc,{"seed_radius":5.0,"mc_steps_per_growth":2})
        growth.initialize_seed(data,[30.0,30.0])
        random.seed(123)
        mc.initialize_energy(data)
        before=copy.deepcopy(data)
        growth._apply_growth_constraints(data)
        pool=flips.find_flippable_hexagons(data)
        ungrown_proposals=sum(any(data["tiles"][i]["growth_status"]=="ungrown" for i in ids) for ids in pool)
        growth._remove_constraints(data)
        data,new,stats=growth.grow_step(data,{})
        _,fresh,_=setup_simulation_components()
        fresh.params.treat_ungrown_as_vacuum=True
        recomputed=compute_total_energy_fresh(fresh,copy.deepcopy(data))
        cases[path.name]={
            "seed_occupied":sum(not t.get("removed") and t["growth_status"]!="ungrown" for t in before["tiles"]),
            "initial_pin_statuses":sorted(set(t["growth_status"] for t in before["tiles"] if t.get("obstacle_type")=="fixed_defect")),
            "initial_pins_marked_flippable":sum(t.get("obstacle_type")=="fixed_defect" and t["flippable"] for t in before["tiles"]),
            "attached":len(new),"attached_removed_or_immobile":sum(
                data["tiles"][i].get("removed",False) or data["tiles"][i].get("immobile",False) for i in new),
            "accepted":stats["accepted"],"tracked_after_attachment":mc.current_energy,
            "fresh_after_attachment":recomputed,
            "first_pool_size":len(pool),"first_pool_with_an_ungrown_tile":ungrown_proposals,
        }
    entrypoint=Path("scripts/experiments/04_run_growth.py")
    spec=importlib.util.spec_from_file_location("growth_entrypoint",entrypoint)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    config=tomllib.loads(CONFIG.read_text(encoding="utf-8"))
    effective={}
    def capture(params):
        model=WidomInspiredEnergy(params)
        effective.update(phason_enabled=model.params.phason_enabled,
                         treat_ungrown_as_vacuum=model.params.treat_ungrown_as_vacuum)
        return model
    with tempfile.TemporaryDirectory(prefix="qc-growth-") as tmp:
        config["project"]["output_dir"]=tmp
        config["debug"]["verbosity"]=1
        config["growth"].update(tiling_path=CLEAN.as_posix(), growth_steps=1, mc_steps_per_growth=2)
        config["metrics"].update(save_full_state=True, save_visualization=False)
        random.seed(123)
        with patch("src.energy.widom_inspired_energy.WidomInspiredEnergy",side_effect=capture):
            result=module.run_growth_experiment(config,experiment_name="audit_clean")
        cases["desktop_entrypoint"]={"configured_phason_enabled":config["energy"]["phason_enabled"],
                                    "effective_energy":effective,
                                    "first_step":result["series"]["growth_steps"][0],
                                    "saved_full_state":(Path(tmp)/"audit_clean"/"audit_clean_final.json").is_file()}
    return cases


def audit_validators():
    env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1","PYTHONIOENCODING":"utf-8"}
    with tempfile.TemporaryDirectory(prefix="qc-check-") as directory:
        commands = {
            "default_suite":["scripts/validation/run_all.py"],
            "obstacle_default":["scripts/validation/validate_obstacles.py"],
            "growth_gateway":["scripts/test_growth_gateway.py","--input",str(CLEAN)],
            "phason_clean":["scripts/validation/validate_phason_strain.py","--tiling",str(CLEAN),
                            "--samples","120","--topk","3","--report",str(Path(directory)/"phason.json")],
            **{k:["scripts/validation/validate_tiling.py","--tiling",str(p)]
               for k,p in (("geometry_clean",CLEAN),("geometry_pores",PORES),("geometry_pins",PINS))}
        }
        outcomes={}
        for name,args in commands.items():
            result=subprocess.run([sys.executable,"-B","-X","utf8",*args],env=env,
                                  encoding="utf-8",capture_output=True,timeout=120)
            outcomes[name]={"exit":result.returncode,"stdout":result.stdout,"stderr":result.stderr}
        return outcomes


def fingerprint():
    paths=sorted([*Path("src").rglob("*.py"),*Path("scripts").rglob("*.py"),*Path("configs").glob("*"),
                  CLEAN,PORES,PINS])
    return {path.as_posix():hashlib.sha256(path.read_bytes()).hexdigest() for path in paths if path.is_file()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("probe",choices=["mc","inputs","growth","validators"])
    args=parser.parse_args()
    output=args.output.resolve()
    project=args.project.resolve()
    os.chdir(project)
    sys.path.insert(0,str(project))
    before=fingerprint()
    with contextlib.redirect_stdout(io.StringIO()) as log:
        result=globals()["audit_"+args.probe]()
    after=fingerprint()
    assert before==after, "Scientific source, config or input changed during the audit"
    summary={"python":sys.version.split()[0],
             "head":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
             "probe":args.probe,"results":result,
             "sha256":before,"diagnostic_log":log.getvalue()}
    output.write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(args.probe,"saved",output)


if __name__=="__main__":
    main()
