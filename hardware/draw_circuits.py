"""Draw every circuit of the hardware study and write the circuit catalogue.

The drawings show the circuits as they are written in Qiskit, before compilation for a device.
Labelled barriers separate the stages of one Grover iteration: rollout, mark, uncompute, reflect.
Before a drawing is saved, its gate sequence is compared with the circuit that the study
actually uses (`logical_circuit` in run_study.py), so a drawing cannot differ from that circuit.

Use (from the repository root)
  python hardware/draw_circuits.py                 # writes docs/circuits
  python hardware/draw_circuits.py --out some/dir  # writes elsewhere

Output
  scan/<problem>_<circuit>_k<k>.pdf    one file per circuit of the scan
  controller/x<x>_t<t>.pdf             one file per planning problem of the controller
  all_scan_circuits.pdf                all scan circuits in one file
  all_controller_circuits.pdf          all controller circuits in one file
  preview/*.png                        pictures used by the documentation
  README.md                            tables of all circuits with the stored device results
"""
import argparse
import glob
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["pdf.fonttype"] = 42       # embed TrueType fonts, no Type 3 fonts
matplotlib.rcParams["ps.fonttype"] = 42
import matplotlib.pyplot as plt                                    # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages               # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister     # noqa: E402

import run_study as study                                                  # noqa: E402
from qmppi.circuits import (_phase_flip_if_all_zero, preparation_circuit,  # noqa: E402
                            reflection_circuit, rollout_circuit)

CIRCUIT_NAME = {"full": "standard", "lean": "reduced", "leanrp": "reduced, relative-phase Toffoli"}
PREVIEW = ("N3M1",)                    # problems whose drawings are also saved as pictures


def gate_list(qc):
    """Gates of a circuit as (name, qubit indices), without barriers."""
    return [(ins.operation.name, tuple(qc.find_bit(q).index for q in ins.qubits))
            for ins in qc.data if ins.operation.name != "barrier"]


def staged_circuit(problem, k, variant):
    """The circuit of the study with a labelled barrier in front of every stage."""
    N = problem.N
    if variant == "full":
        z, y, f = QuantumRegister(N, "z"), QuantumRegister(2, "y"), QuantumRegister(N, "f")
        qc = QuantumCircuit(z, y, f)
        qc.compose(preparation_circuit(problem), inplace=True)
        rollout = rollout_circuit(problem)
        for _ in range(k):
            qc.barrier(label="rollout")
            qc.compose(rollout, inplace=True)
            qc.barrier(label="mark")
            _phase_flip_if_all_zero(qc, list(f))
            qc.barrier(label="uncompute")
            qc.compose(rollout.inverse(), inplace=True)
            qc.barrier(label="reflect")
            qc.compose(reflection_circuit(problem), inplace=True)
    else:
        rp = variant == "leanrp"
        sets = study.flag_sets(problem)
        m = sum(1 for s in sets if s)
        z, y, f = QuantumRegister(N, "z"), QuantumRegister(2, "y"), QuantumRegister(max(m, 1), "f")
        qc = QuantumCircuit(z, y, f)
        for b in range(2):
            if ((problem.x // 2) >> b) & 1:
                qc.x(y[b])
        qc.h(z)
        rollout = study._lean_rollout(problem, z, y, f, sets, rp)
        for _ in range(k):
            qc.barrier(label="rollout")
            qc.compose(rollout, inplace=True)
            qc.barrier(label="mark")
            study._flip_if_all_zero(qc, f[:m] if m else f[:1])
            qc.barrier(label="uncompute")
            qc.compose(rollout.inverse(), inplace=True)
            qc.barrier(label="reflect")
            qc.h(z)
            study._flip_if_all_zero(qc, z, clean=list(f))
            qc.h(z)
    c = ClassicalRegister(N, "c")
    qc.add_register(c)
    qc.barrier(label="measure")
    qc.measure(qc.qregs[0], c)
    if gate_list(qc) != gate_list(study.logical_circuit(problem, k, variant)):
        raise RuntimeError("the drawing differs from the circuit of the study")
    return qc


def gate_counts(qc):
    ops = qc.count_ops()
    return {name: int(ops.get(name, 0)) for name in ("cx", "ccx", "rccx", "mcx")}


def blocked_text(problem):
    """Positions 1 to 6 that are blocked at each planning step, as text."""
    parts = []
    for t, safe in enumerate(problem.safe, start=1):
        blocked = [v for v in range(1, 7) if v not in safe]
        if blocked:
            parts.append(f"step {t}: " + ", ".join(str(v) for v in blocked))
    return "; ".join(parts) if parts else "none"


def draw(qc, title, path, pages=None, png=None):
    fig = qc.draw("mpl", fold=42, idle_wires=True, scale=0.55)
    fig.suptitle(title, fontsize=11, y=1.0)
    fig.savefig(path, bbox_inches="tight")
    if pages is not None:
        pages.savefig(fig, bbox_inches="tight")
    if png is not None:
        fig.savefig(png, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------------------
# stored device results
# ----------------------------------------------------------------------------------------
def stored_rows():
    """Rows of the stored analyses: {(scan label, name, circuit, k): row} and {name: row}."""
    scan, loop = {}, {}
    folder = os.path.join(ROOT, "results", "hardware")
    for path in sorted(glob.glob(os.path.join(folder, "scan_*.json"))):
        record = json.load(open(path))
        label = "B" if record.get("suppress") else "A"
        for row in record.get("analysis", {}).get("rows", []):
            if row["arm"] == "all":
                scan[(label, row["name"], row["variant"], row["k"])] = row
    for path in sorted(glob.glob(os.path.join(folder, "loop_*.json"))):
        record = json.load(open(path))
        for row in record.get("analysis", {}).get("rows", []):
            if row["arm"] == "all":
                loop[row["name"]] = row
    return scan, loop


def num(row, key, digits):
    return "" if row is None or row.get(key) is None else f"{row[key]:.{digits}f}"


# ----------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "circuits"))
    args = ap.parse_args()
    out = os.path.abspath(args.out)
    for sub in ("scan", "controller", "preview"):
        os.makedirs(os.path.join(out, sub), exist_ok=True)
    scan_rows, loop_rows = stored_rows()

    # ---- circuits of the scan --------------------------------------------------------
    scan_table, problem_table = [], []
    with PdfPages(os.path.join(out, "all_scan_circuits.pdf")) as pages:
        for name, N, x, obstacles, variants, ks in study.SCAN:
            problem = study.scan_problem(N, obstacles, x)
            M, D = problem.n_feasible, problem.n_codewords
            problem_table.append(f"| {name} | {N} | {x} | {blocked_text(problem)} | {M} of {D} | {M / D:.3f} |")
            todo = []
            for variant in variants:
                for k in (ks if variant != "full" else (1,)):
                    todo.append((variant, k))
                    if variant == "lean":
                        todo.append(("leanrp", k))
            order = {"full": 0, "lean": 1, "leanrp": 2}
            for variant, k in sorted(todo, key=lambda vk: (vk[1], order[vk[0]])):
                qc = staged_circuit(problem, k, variant)
                counts = gate_counts(qc)
                stem = f"{name}_{variant}_k{k}"
                title = (f"{name}, {CIRCUIT_NAME[variant]} circuit, k = {k}\n"
                         f"start {x}, N = {N}, blocked at {blocked_text(problem)}. "
                         f"{qc.num_qubits} qubits, {counts['cx']} CNOT, "
                         f"{counts['ccx'] + counts['rccx'] + counts['mcx']} Toffoli or larger")
                png = os.path.join(out, "preview", stem + ".png") if name in PREVIEW else None
                draw(qc, title, os.path.join(out, "scan", stem + ".pdf"), pages, png)
                a, b = scan_rows.get(("A", name, variant, k)), scan_rows.get(("B", name, variant, k))
                toffoli = counts["ccx"] + counts["rccx"] + counts["mcx"]
                device = f"{a['two_qubit_gates']}" if a else "not run"
                ideal = study.ideal_distribution(problem, k)[1]
                scan_table.append(
                    f"| {name} | {CIRCUIT_NAME[variant]} | {k} | {qc.num_qubits} | {counts['cx']} | {toffoli} | "
                    f"{device} | {ideal:.3f} | {num(a, 'accept', 3)} | {num(b, 'accept', 3)} | "
                    f"{num(a, 'gain', 2)} | {num(b, 'gain', 2)} | [pdf](scan/{stem}.pdf) |")

    # ---- circuits of the controller --------------------------------------------------
    task = study.loop_task(5)
    groups = {}
    for problem in study.reachable_problems(task):
        groups.setdefault(study.spec_key(study.spec_of(problem)), []).append(problem)
    loop_table = []
    with PdfPages(os.path.join(out, "all_controller_circuits.pdf")) as pages:
        for members in groups.values():
            problem = members[0]
            qc = staged_circuit(problem, 1, "lean")
            counts = gate_counts(qc)
            stem = f"x{problem.x}_t{problem.t}"
            M, D = problem.n_feasible, problem.n_codewords
            title = (f"Controller problem: position {problem.x} at time {problem.t}, reduced circuit, k = 1\n"
                     f"N = 5, blocked at {blocked_text(problem)}. {M} of {D} plans feasible. "
                     f"{qc.num_qubits} qubits, {counts['cx']} CNOT, {counts['ccx'] + counts['mcx']} Toffoli or larger")
            draw(qc, title, os.path.join(out, "controller", stem + ".pdf"), pages)
            row = loop_rows.get(f"x{problem.x}t{problem.t}")
            also = ", ".join(f"({p.x}, {p.t})" for p in members[1:]) or ""
            loop_table.append(
                f"| ({problem.x}, {problem.t}) | {also} | {blocked_text(problem)} | {M} | {qc.num_qubits} | "
                f"{row['two_qubit_gates'] if row else ''} | {row['shots'] if row else ''} | "
                f"{num(row, 'accept_ideal', 3) if M else ''} | {num(row, 'accept', 3) if M else ''} | "
                f"[pdf](controller/{stem}.pdf) |")

    n_pairs = sum(len(v) for v in groups.values())
    text = f"""# Circuit catalogue

[Overview](../../README.md) · [How it works](../how_it_works.md) · [Worked example](../worked_example.md) · [Questions and answers](../faq.md) · [Hardware experiments](../../hardware/README.md)

This folder holds a drawing of every circuit of the hardware study. `python hardware/draw_circuits.py` writes all files in this folder, including this page.

The drawings show the circuits as written in Qiskit, before compilation for a device. Labelled barriers separate the stages: `rollout`, `mark`, `uncompute`, `reflect` and `measure`. The registers are the moves `z`, the position `y` and the violation flags `f`. The script compares the gates of every drawing with the circuit that the study uses and stops if they differ.

All circuits in one file: [scan circuits](all_scan_circuits.pdf), [controller circuits](all_controller_circuits.pdf).

## Example

The reduced circuit of the problem N3M1, with seven qubits. The [worked example](../worked_example.md) follows this circuit gate by gate.

![Reduced circuit of the problem N3M1](preview/N3M1_lean_k1.png)

The standard circuit of the same problem keeps one flag for every step and needs eight qubits.

![Standard circuit of the problem N3M1](preview/N3M1_full_k1.png)

## Why there are many circuits

The obstacles are written into the gates. A flag is computed only for a step where a position can be blocked, and its gates depend on which positions are blocked. A different start position or obstacle pattern therefore gives a different circuit. All circuits come from the same code and have the same stages.

## Planning problems of the scan

A name such as N3M1 means a horizon of $N=3$ moves with $M=1$ feasible plan among the $2^N$ plans. C5 and A5 are five-move problems that keep their earlier names. Positions 0 and 7 are walls in every problem.

| Problem | $N$ | Start | Blocked positions | Feasible plans $M$ | $p=M/2^N$ |
|---|---:|---:|---|---:|---:|
{chr(10).join(problem_table)}

## Circuits of the scan

Up to three circuits are drawn for a problem. The *standard* circuit is the one of `qmppi/circuits.py`. The *reduced* circuit keeps only the flags that can be set and uses the cheapest gates for each flag. The *reduced, relative-phase Toffoli* circuit replaces every Toffoli gate of the rollout by a cheaper gate that is exact in this use.

CNOT and Toffoli count the gates of the drawing, and Toffoli includes gates with more than two controls. "Two-qubit gates on device" is the count after compilation for `ibm_kingston` in the stored runs. Acceptance is the fraction of shots that returned a feasible plan. Gain is $\\widehat q_k/((2k+1)p)$, and a gain above 1 means fewer rollouts per accepted plan than classical sampling. Scan A used no error suppression. Scan B used dynamical decoupling and gate twirling.

| Problem | Circuit | $k$ | Qubits | CNOT | Toffoli | Two-qubit gates on device | Ideal acceptance | Acceptance A | Acceptance B | Gain A | Gain B | Drawing |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
{chr(10).join(scan_table)}

The relative-phase circuits have not been run on a device, so they have no measured values.

## Circuits of the controller

The controller plans $N=5$ moves ahead during an 18-step episode. It can reach {n_pairs} pairs of position and time. Pairs with the same obstacle pattern ahead share a circuit, which leaves {len(groups)} circuits. All are reduced circuits with $k=1$. "Also covers" lists the other pairs that use the same circuit. Shots is the size of the stored sample pool. Four problems have no feasible plan, so they have no acceptance.

| Position, time | Also covers | Blocked positions | Feasible plans of 32 | Qubits | Two-qubit gates on device | Shots | Ideal acceptance | Measured acceptance | Drawing |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
{chr(10).join(loop_table)}
"""
    with open(os.path.join(out, "README.md"), "w") as fh:
        fh.write(text)
    print(f"{len(scan_table)} scan circuits, {len(loop_table)} controller circuits ({n_pairs} position-time pairs)")
    print("written to", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main()
