"""Predictions for a device run, written down before the run.

The script compiles the circuits of the next scan and of the next controller run exactly as
run_study.py will compile them (same seeds, same cache), and predicts their results with the
noise model fitted to earlier device data. Run it on the same day as the device run, before
submitting. The device run then reuses the compiled circuits from the cache, so the predictions
refer to the circuits that are actually submitted.

Noise model. A circuit with G two-qubit gates returns the ideal output with probability
r = exp(-eps * G) and a uniformly random plan otherwise. eps is the error per two-qubit gate
fitted to the stored scans of November 27: scan A without error suppression and scan B with it.
Every number written here is therefore a prediction for circuits that the fit has not seen.

Use (from the repository root)
  python hardware/predict.py                                   # real device, needs the saved account
  python hardware/predict.py --fake kingston                   # simulated device, no account
  python hardware/predict.py --horizon 3 --variant leanrp --scan-variant both

Writes results/hardware/prediction_<date>_<time>.json and prints the tables. No processor time
is used: compiling and the noise model run on this computer.
"""
import argparse
import datetime
import glob
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_study as rs                                                     # noqa: E402


def stored_eps():
    """Error per two-qubit gate of the stored scans: (without suppression, with suppression)."""
    found = {}
    for path in sorted(glob.glob(os.path.join(rs.OUT_DIR, "scan_*.json"))):
        record = json.load(open(path))
        decay = record.get("analysis", {}).get("decay")
        if decay and "note" not in record:                       # device data only, not the stand-in
            found.setdefault(bool(record.get("suppress")), (decay["eps"], os.path.basename(path)))
    return found.get(False), found.get(True)


def git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=rs.ROOT, capture_output=True,
                              text=True, timeout=10).stdout.strip() or None
    except Exception:
        return None


def predict_scan(plan, eps_values):
    rows = []
    for item in plan:
        if item["k"] == 0:
            continue
        problem = rs.problem_from_spec(item["spec"])
        p = problem.n_feasible / problem.n_codewords
        q = rs.ideal_distribution(problem, item["k"])[1]
        row = dict(name=item["name"], variant=item["variant"], k=item["k"], two_qubit_gates=item["two_qubit_gates"],
                   p=p, accept_ideal=q, gain_ideal=q / ((2 * item["k"] + 1) * p))
        for label, eps in eps_values.items():
            r = math.exp(-eps * item["two_qubit_gates"])
            accept = r * q + (1 - r) * p
            row[f"accept_{label}"] = accept
            row[f"gain_{label}"] = accept / ((2 * item["k"] + 1) * p)
        rows.append(row)
    return rows


def predict_loop(plan, horizon, eps_values, episodes):
    task = rs.loop_task(horizon)
    gates = {rs.spec_key(item["spec"]): item["two_qubit_gates"] for item in plan}
    rows = []
    for n, (label, eps) in enumerate(eps_values.items()):
        sampler = rs.ModelSampler(lambda key, e=eps: math.exp(-e * gates[key]), 3 + n)
        runs, _ = rs.closed_loop_runs(task, sampler, episodes, list(rs.LOOP_BUDGETS), seed=6, with_classical=(n == 0))
        for r in runs:
            if r["sampler"] != "classical":
                r["sampler"] = r["sampler"].replace("device", f"model {label}")
        rows += runs
    ideal, _ = rs.closed_loop_runs(task, rs.ModelSampler(lambda key: 1.0, 4), episodes, list(rs.LOOP_BUDGETS),
                                   seed=8, with_classical=False)
    for r in ideal:
        r["sampler"] = r["sampler"].replace("device", "ideal")
    return rows + ideal


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fake", nargs="?", const="kingston", help="simulated device, for example kingston")
    ap.add_argument("--backend", help=f"IBM device, default {rs.DEFAULT_BACKEND}")
    ap.add_argument("--scan-variant", choices=("lean", "leanrp", "both", "none"), default="both",
                    help="circuits of the next scan, none to skip the scan")
    ap.add_argument("--horizon", type=int, choices=(2, 3, 4, 5), default=3, help="horizon of the next controller run")
    ap.add_argument("--variant", choices=("lean", "leanrp", "none"), default="leanrp",
                    help="circuit of the next controller run, none to skip it")
    ap.add_argument("--eps", type=float, nargs="+", help="errors per two-qubit gate, default: fits of the stored scans")
    ap.add_argument("--tries", type=int, default=8, help="compilation seeds, keep equal to the device run")
    ap.add_argument("--seed", type=int, default=2026, help="keep equal to the device run")
    ap.add_argument("--episodes", type=int, default=rs.LOOP_EPISODES)
    args = ap.parse_args()
    args.dry_run, args.suppress = True, False

    if args.eps:
        eps_values = {f"eps={e:g}": e for e in args.eps}
        eps_source = "given on the command line"
    else:
        a, b = stored_eps()
        if a is None:
            sys.exit("No stored scan with a noise fit found. Pass --eps.")
        eps_values = {"A": a[0]}
        eps_source = {"A": a[1]}
        if b is not None:
            eps_values["B"] = b[0]
            eps_source["B"] = b[1]
    print("Noise model: error per two-qubit gate " +
          ", ".join(f"{k} {v:.4f}" for k, v in eps_values.items()))

    backend, name, _ = rs.get_backend(args)
    today = datetime.date.today().isoformat()
    print(f"Device: {name}. Compiling as the device run will (cache of {today}) ...")
    out = dict(kind="prediction", created=datetime.datetime.now().isoformat(timespec="seconds"), backend=name,
               commit=git_commit(), eps=eps_values, eps_source=eps_source,
               model="ideal output with probability exp(-eps * two-qubit gates), uniform plan otherwise")

    if args.scan_variant != "none":
        plan = rs.scan_plan(rs.SCAN_SHOTS_PER_ROW, args.seed, reduced=args.scan_variant)
        rs.compile_circuits(plan, backend, args.tries, cache_tag=(name, today), quiet=True)
        rows = predict_scan(plan, eps_values)
        out["scan"] = dict(variant=args.scan_variant, rows=rows)
        print(f"\nScan, circuits {args.scan_variant}. Predicted acceptance and gain")
        head = f"{'problem':<8}{'circuit':<8}{'k':>2}{'gates':>7}{'p':>7}{'ideal':>7}"
        for label in eps_values:
            head += f"{'acc ' + label:>9}{'gain ' + label:>9}"
        print(head)
        for r in rows:
            line = (f"{r['name']:<8}{r['variant']:<8}{r['k']:>2}{r['two_qubit_gates']:>7}{r['p']:>7.3f}"
                    f"{r['accept_ideal']:>7.3f}")
            for label in eps_values:
                line += f"{r['accept_' + label]:>9.3f}{r['gain_' + label]:>9.2f}"
            print(line)

    if args.variant != "none":
        shots = rs.LOOP_SHOTS_PER_ROW
        draft = rs.loop_plan(shots, args.episodes, rs.LOOP_BUDGETS, rs.EPS_DEFAULT, args.seed,
                             horizon=args.horizon, variant=args.variant)
        rs.compile_circuits(draft, backend, args.tries, cache_tag=(name, today), quiet=True)
        gates = {rs.spec_key(i["spec"]): i["two_qubit_gates"] for i in draft}
        plan = rs.loop_plan(shots, args.episodes, rs.LOOP_BUDGETS, rs.EPS_DEFAULT, args.seed, gates_of_key=gates,
                            horizon=args.horizon, variant=args.variant)
        rs.compile_circuits(plan, backend, args.tries, cache_tag=(name, today), quiet=True)
        print(f"\nController, horizon {args.horizon}, circuit {args.variant}: {len(plan)} circuits, "
              f"two-qubit gates {min(gates.values())} to {max(gates.values())}. Replaying {args.episodes} episodes ...")
        rows = predict_loop(plan, args.horizon, eps_values, args.episodes)
        out["loop"] = dict(horizon=args.horizon, variant=args.variant, episodes=args.episodes,
                           budgets=list(rs.LOOP_BUDGETS), gates=gates, runs=rows)
        print("Predicted percentage of episodes with a constraint violation, and mean cost at the largest budget")
        print(f"{'sampler':<24}" + "".join(f"{b:>7}" for b in rs.LOOP_BUDGETS) + f"{'cost':>8}")
        for sampler in dict.fromkeys(r["sampler"] for r in rows):
            sel = [r for r in rows if r["sampler"] == sampler]
            cost = sel[-1]["mean_cost"]
            print(f"{sampler:<24}" + "".join(f"{100 * r['fail']:>7.1f}" for r in sel) +
                  (f"{cost:>8.2f}" if cost is not None else f"{'':>8}"))

    os.makedirs(rs.OUT_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(rs.OUT_DIR, f"prediction_{name}_{stamp}.json")
    with open(path, "w") as fh:
        json.dump(out, fh, indent=1)
    print(f"\nSaved {os.path.relpath(path, rs.ROOT)}. Keep this file unchanged and commit it before the device run.")


if __name__ == "__main__":
    main()
