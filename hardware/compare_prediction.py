"""Compare a prediction file of predict.py with the device results that followed it.

Use (from the repository root)
  python hardware/compare_prediction.py results/hardware/prediction_<...>.json results/hardware/scan_<...>.json
  python hardware/compare_prediction.py results/hardware/prediction_<...>.json results/hardware/loop_<...>.json

For a scan it prints the predicted and measured gain of every circuit. For a controller run it
prints the predicted and measured violation rates with their difference in standard errors.
The prediction file must be older than the result file, otherwise the script refuses.
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def load(path):
    with open(path) as fh:
        return json.load(fh)


def compare_scan(prediction, result, label):
    predicted = {(r["name"], r["variant"], r["k"]): r for r in prediction["scan"]["rows"]}
    measured = [r for r in result["analysis"]["rows"] if r["arm"] == "all" and r["k"] > 0]
    out = []
    for r in measured:
        p = predicted.get((r["name"], r["variant"], r["k"]))
        if p is None:
            continue
        if p["two_qubit_gates"] != r["two_qubit_gates"]:
            print(f"  note: {r['name']} {r['variant']} k={r['k']} was compiled to {r['two_qubit_gates']} gates, "
                  f"the prediction assumed {p['two_qubit_gates']}")
        out.append(dict(name=r["name"], variant=r["variant"], k=r["k"], gates=r["two_qubit_gates"],
                        predicted=p[f"gain_{label}"], measured=r["gain"], se=r["gain_se"]))
    return out


def compare_loop(prediction, result, label):
    runs = prediction["loop"]["runs"]
    measured = result["analysis"]["loop"]["runs"]
    out = []
    for name, pred_name in (("classical", "classical"), ("device, k = 1", f"model {label}, k = 1"),
                            ("device, adaptive", f"model {label}, adaptive")):
        for r in (x for x in measured if x["sampler"] == name):
            p = next((x for x in runs if x["sampler"] == pred_name and x["B"] == r["B"]), None)
            if p is None:
                continue
            se = math.sqrt(r["fail_se"] ** 2 + p["fail_se"] ** 2)
            out.append(dict(sampler=name, B=r["B"], predicted=p["fail"], measured=r["fail"],
                            z=(r["fail"] - p["fail"]) / se if se > 0 else 0.0,
                            cost_predicted=p["mean_cost"], cost_measured=r["mean_cost"]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("prediction")
    ap.add_argument("result")
    ap.add_argument("--model", default="A", help="which noise fit of the prediction file to compare with")
    args = ap.parse_args()
    prediction, result = load(args.prediction), load(args.result)
    if prediction["created"] >= result["submitted"]:
        sys.exit("The prediction is not older than the result. Nothing compared.")
    eps = prediction["eps"][args.model]
    print(f"Prediction of {prediction['created']} (commit {prediction.get('commit')}), noise fit {args.model}: "
          f"{eps:.4f} per two-qubit gate")
    print(f"Result submitted {result['submitted']} on {result['backend']}, job {result.get('job_id')}")

    if result["kind"] == "scan":
        rows = compare_scan(prediction, result, args.model)
        print(f"\n{'problem':<8}{'circuit':<8}{'k':>2}{'gates':>7}{'predicted':>11}{'measured':>10}{'+/-':>7}")
        for r in rows:
            print(f"{r['name']:<8}{r['variant']:<8}{r['k']:>2}{r['gates']:>7}{r['predicted']:>11.2f}"
                  f"{r['measured']:>10.2f}{r['se']:>7.2f}")
        errors = [abs(r["measured"] - r["predicted"]) for r in rows]
        k1 = [abs(r["measured"] - r["predicted"]) for r in rows if r["k"] == 1]
        side = sum((r["measured"] > 1) == (r["predicted"] > 1) for r in rows)
        print(f"\nMean absolute error of the gain: {sum(errors) / len(errors):.3f} over {len(rows)} circuits, "
              f"{sum(k1) / len(k1):.3f} over the {len(k1)} circuits with k = 1")
        print(f"Prediction and measurement on the same side of 1: {side} of {len(rows)}")
    elif result["kind"] == "loop":
        if prediction["loop"]["horizon"] != result.get("horizon", 5) or \
                prediction["loop"]["variant"] != result.get("variant", "lean"):
            sys.exit("The prediction is for another horizon or circuit.")
        rows = compare_loop(prediction, result, args.model)
        print(f"\nViolations in percent, horizon {result.get('horizon', 5)}, circuit {result.get('variant', 'lean')}")
        print(f"{'sampler':<18}{'B':>4}{'predicted':>11}{'measured':>10}{'difference / se':>17}")
        for r in rows:
            print(f"{r['sampler']:<18}{r['B']:>4}{100 * r['predicted']:>11.1f}{100 * r['measured']:>10.1f}"
                  f"{r['z']:>17.1f}")
        print("\nThe classical rows compare two simulations of the same classical sampler and show the replay noise.")
    else:
        sys.exit(f"Unknown kind {result['kind']}")


if __name__ == "__main__":
    main()
