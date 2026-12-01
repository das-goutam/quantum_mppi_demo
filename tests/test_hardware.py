"""Checks of the device experiments that need no IBM account."""
import glob
import json
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hardware"))
import run_study as rs  # noqa: E402

RESULTS = os.path.join(ROOT, "results", "hardware")
SCAN_A = os.path.join(RESULTS, "scan_ibm_kingston_20261127_012725.json")
SCAN_B = os.path.join(RESULTS, "scan_ibm_kingston_20261127_013741.json")
LOOP = os.path.join(RESULTS, "loop_ibm_kingston_20261127_013153.json")
SCAN_C = os.path.join(RESULTS, "scan_ibm_kingston_20261201_031758.json")
LOOP_3 = os.path.join(RESULTS, "loop_ibm_kingston_20261201_032216.json")
PREDICTION = os.path.join(RESULTS, "prediction_ibm_kingston_20261201_031413.json")


def load(path):
    with open(path) as fh:
        return json.load(fh)


@pytest.mark.parametrize("entry", rs.SCAN, ids=[e[0] for e in rs.SCAN])
def test_circuits_give_the_ideal_distribution(entry):
    name, N, x, obstacles, variants, ks = entry
    problem = rs.scan_problem(N, obstacles, x)
    for variant in variants:
        for k in (ks if variant == "lean" else (1,)):
            assert rs.ideal_error(problem, k, variant) < 1e-9


def test_reduced_circuit_for_every_planning_problem_of_the_task():
    for problem in rs.reachable_problems(rs.loop_task()):
        assert rs.ideal_error(problem, 1, "lean") < 1e-9


@pytest.mark.parametrize("path", [SCAN_A, SCAN_B, LOOP, SCAN_C, LOOP_3], ids=["scan_A", "scan_B", "loop", "scan_C", "loop_3"])
def test_stored_analysis_follows_from_the_raw_counts(path):
    record = load(path)
    stored = [r for r in record["analysis"]["rows"] if r["arm"] == "all"]
    assert len(stored) == len(record["plan"])
    rng = np.random.default_rng(0)
    for item, counts, row in zip(record["plan"], record["counts"], stored):
        problem = rs.problem_from_spec(item["spec"])
        hist = rs.histogram(item, counts)
        # with gate twirling the service runs 1536 shots per execution where 1500 were requested
        assert hist.sum() == row["shots"] >= item["shots"] * len(item["masks"])
        new = rs.summarise(problem, item["k"], hist, rng)
        for key in ("shots", "accepted", "accept", "gain", "r", "tv", "nu_hat"):
            if row.get(key) is not None:
                assert new[key] == pytest.approx(row[key], abs=1e-12)


def test_shot_totals():
    assert rs.total_shots(load(SCAN_A)["plan"]) == 207000
    assert rs.total_shots(load(LOOP)["plan"]) == 105000
    b = load(SCAN_B)
    assert sum(sum(sum(c.values()) for c in rows) for rows in b["counts"]) == 211968


def test_four_circuits_save_rollouts_in_both_scans():
    def winners(path):
        rows = [r for r in load(path)["analysis"]["rows"] if r["arm"] == "all" and r["k"] > 0]
        return {(r["name"], r["variant"], r["k"]) for r in rows if (r["gain"] - 1) / r["gain_se"] > 3}
    both = winners(SCAN_A) & winners(SCAN_B)
    assert both == {("N2M1", "lean", 1), ("N3M1", "lean", 1), ("N3M2", "lean", 1), ("N3M1", "full", 1)}


def test_every_job_has_a_manifest():
    for path in glob.glob(os.path.join(RESULTS, "*_ibm_kingston_*.json")):
        if os.path.basename(path).startswith("prediction_"):
            continue
        job = load(path)["job_id"]
        assert os.path.exists(os.path.join(RESULTS, f"job_{job}.json"))


@pytest.mark.parametrize("entry", rs.SCAN, ids=[e[0] for e in rs.SCAN])
def test_relative_phase_circuits_give_the_ideal_final_state(entry):
    name, N, x, obstacles, variants, ks = entry
    problem = rs.scan_problem(N, obstacles, x)
    for k in ks:
        for variant in ("lean", "leanrp"):
            assert rs.ideal_error(problem, k, variant) < 1e-9
            assert rs.state_error(problem, k, variant) < 1e-9


@pytest.mark.parametrize("horizon", [3, 5])
def test_relative_phase_circuit_for_every_planning_problem_of_the_task(horizon):
    for problem in rs.reachable_problems(rs.loop_task(horizon)):
        assert problem.N <= horizon
        assert rs.state_error(problem, 1, "leanrp") < 1e-9


def test_relative_phase_circuits_use_fewer_two_qubit_gates():
    from qiskit import transpile
    for name, N, x, obstacles, variants, ks in rs.SCAN:
        problem = rs.scan_problem(N, obstacles, x)
        count = {}
        for variant in ("lean", "leanrp"):
            qc = transpile(rs.logical_circuit(problem, 1, variant), basis_gates=["cx", "u"],
                           optimization_level=1, seed_transpiler=0)
            count[variant] = qc.count_ops().get("cx", 0)
        assert count["leanrp"] <= count["lean"], name


def test_state_check_detects_a_wrong_phase(monkeypatch):
    name, N, x, obstacles, variants, ks = next(e for e in rs.SCAN if e[0] == "A5")
    problem = rs.scan_problem(N, obstacles, x)
    original = rs.logical_circuit

    def faulty(problem, k, variant):
        good = original(problem, k, variant)
        bad = good.remove_final_measurements(inplace=False)
        bad.s(0)                               # changes a phase and leaves every probability unchanged
        bad.add_register(*good.cregs)
        bad.measure(range(problem.N), range(problem.N))
        return bad

    monkeypatch.setattr(rs, "logical_circuit", faulty)
    assert rs.ideal_error(problem, 1, "lean") < 1e-9
    assert rs.state_error(problem, 1, "lean") > 1e-3


def test_cache_key_depends_on_the_circuit():
    name, N, x, obstacles, variants, ks = rs.SCAN[0]
    problem = rs.scan_problem(N, obstacles, x)
    prints = {v: rs.circuit_fingerprint(rs.logical_circuit(problem, 1, v)) for v in ("lean", "leanrp", "full")}
    assert len(set(prints.values())) == 3


def test_scan_plan_variants():
    lean = rs.scan_plan(1500, 0)
    both = rs.scan_plan(1500, 0, reduced="both")
    assert {i["variant"] for i in lean} == {"lean", "full"}
    assert {i["variant"] for i in both} == {"lean", "leanrp", "full"}
    assert [(i["name"], i["k"], i["variant"]) for i in both if i["variant"] != "leanrp"] == \
           [(i["name"], i["k"], i["variant"]) for i in lean]


def test_loop_plan_takes_horizon_and_variant():
    plan = rs.loop_plan(500, 5, (6,), rs.EPS_DEFAULT, 0, horizon=3, variant="leanrp")
    assert plan and all(i["variant"] == "leanrp" and len(i["spec"]["safe"]) <= 3 for i in plan)


def test_rollout_steps_compose_to_the_rollout():
    from qiskit import QuantumRegister
    for problem in rs.reachable_problems(rs.loop_task()):
        sets = rs.flag_sets(problem)
        m = sum(1 for s in sets if s)
        z, y, f = QuantumRegister(problem.N, "z"), QuantumRegister(2, "y"), QuantumRegister(max(m, 1), "f")
        steps = rs.lean_rollout_steps(problem, z, y, f, sets)
        assert len(steps) == problem.N
        assert sum(len(step.data) for step in steps) == len(rs._lean_rollout(problem, z, y, f, sets).data)


def test_drawings_show_the_circuits_of_the_study():
    import draw_circuits as dc
    for name, N, x, obstacles, variants, ks in rs.SCAN:
        problem = rs.scan_problem(N, obstacles, x)
        for variant in list(variants) + ["leanrp"]:
            staged = dc.staged_circuit(problem, 1, variant)          # raises if the drawing differs
            assert dc.gate_list(staged) == dc.gate_list(rs.logical_circuit(problem, 1, variant))
            assert sum(1 for ins in staged.data if ins.operation.name == "barrier") == 5


def test_catalogue_counts_of_the_controller_task():
    groups = {}
    for problem in rs.reachable_problems(rs.loop_task()):
        groups.setdefault(rs.spec_key(rs.spec_of(problem)), []).append(problem)
    assert sum(len(members) for members in groups.values()) == 38
    assert len(groups) == 28
    assert sum(1 for members in groups.values() if members[0].n_feasible > 0) == 24


@pytest.mark.parametrize("name", ["N2M1", "N3M1", "N4M2"])
def test_walkthrough_follows_the_circuit_of_the_study(name):
    import make_walkthrough as mw
    w = mw.Walkthrough(name)                                         # raises if the circuit differs
    probabilities = w.steps[-1]["amp"] ** 2
    assert np.allclose(probabilities, rs.ideal_distribution(w.problem, 1)[0], atol=1e-9)
    assert abs(probabilities[w.feasible].sum() - w.q) < 1e-9
    start = w.x0 // 2
    for index, step in enumerate(w.steps):
        if step["stage"] in ("Start", "Hadamard", "Reflect", "Measure") or step["heading"].endswith("undo move 1"):
            assert all(work in (start, None) for work in step["work"]), index    # position at start, flags at zero
    marked = next(step for step in w.steps if step["stage"] == "Mark")
    assert np.array_equal(marked["amp"] < 0, w.feasible)


def test_december_run():
    scan, loop = load(SCAN_C), load(LOOP_3)
    assert rs.total_shots(scan["plan"]) == 351000 and rs.total_shots(loop["plan"]) == 104000
    assert loop["horizon"] == 3 and loop["variant"] == "leanrp"
    rows = {(r["name"], r["variant"], r["k"]): r for r in scan["analysis"]["rows"] if r["arm"] == "all"}
    pairs = [(rows[(n, "lean", k)], rows[(n, "leanrp", k)]) for n, v, k in rows if v == "lean" and k > 0]
    assert len(pairs) == 12
    assert sum(b["gain"] > a["gain"] for a, b in pairs) == 11
    wins = [k for k, r in rows.items() if k[2] > 0 and (r["gain"] - 1) / r["gain_se"] > 3]
    assert len(wins) == 15 and ("C5", "leanrp", 1) in wins and ("N5M1", "leanrp", 1) in wins
    runs = {(r["sampler"], r["B"]): r for r in loop["analysis"]["loop"]["runs"]}
    for B in loop["budgets"][:3]:
        assert runs[("device, k = 1", B)]["fail"] < runs[("classical", B)]["fail"] - 3 * runs[("classical", B)]["fail_se"]
    assert runs[("classical", 6)]["fail"] == pytest.approx(0.426)
    assert runs[("device, k = 1", 6)]["fail"] == pytest.approx(0.148)


def test_prediction_was_written_before_the_run_and_matches():
    import compare_prediction as cp
    prediction = load(PREDICTION)
    assert prediction["created"] < load(SCAN_C)["submitted"] < load(LOOP_3)["submitted"]
    gains = cp.compare_scan(prediction, load(SCAN_C), "A")
    assert len(gains) == 28
    k1 = [abs(r["measured"] - r["predicted"]) for r in gains if r["k"] == 1]
    assert sum(k1) / len(k1) < 0.06
    assert sum((r["measured"] > 1) == (r["predicted"] > 1) for r in gains) == 27
    for r in cp.compare_loop(prediction, load(LOOP_3), "A"):
        assert abs(r["z"]) < 2
