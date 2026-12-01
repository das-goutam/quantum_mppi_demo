# Circuit catalogue

[Overview](../../README.md) · [How it works](../how_it_works.md) · [Worked example](../worked_example.md) · [Questions and answers](../faq.md) · [Hardware experiments](../../hardware/README.md)

This folder holds a drawing of every circuit of the hardware study. `python hardware/draw_circuits.py` writes all files in this folder, including this page.

The drawings show the circuits as written in Qiskit, before compilation for a device. Labelled barriers separate the stages: `rollout`, `mark`, `uncompute`, `reflect` and `measure`. The registers are the moves `z`, the position `y` and the violation flags `f`. The script compares the gates of every drawing with the circuit that the study uses and stops if they differ.

All circuits in one file: [scan circuits](all_scan_circuits.pdf), [controller circuits, horizon 5](all_controller_circuits.pdf), [controller circuits, horizon 3](all_controller_h3_circuits.pdf).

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
| N2M1 | 2 | 2 | step 2: 1, 2 | 1 of 4 | 0.250 |
| N3M1 | 3 | 2 | step 3: 1, 2, 3 | 1 of 8 | 0.125 |
| N3M2 | 3 | 2 | step 2: 1, 2 | 2 of 8 | 0.250 |
| N4M1 | 4 | 2 | step 4: 1, 2, 3, 4 | 1 of 16 | 0.062 |
| N4M2 | 4 | 2 | step 3: 1, 2, 3 | 2 of 16 | 0.125 |
| N4M4 | 4 | 3 | step 3: 3, 4; step 4: 3, 4 | 4 of 16 | 0.250 |
| C5 | 5 | 2 | step 3: 1, 2, 3 | 3 of 32 | 0.094 |
| A5 | 5 | 2 | step 3: 3, 4; step 4: 3, 4 | 5 of 32 | 0.156 |
| N5M8 | 5 | 3 | step 4: 1, 2, 3 | 8 of 32 | 0.250 |
| N5M1 | 5 | 2 | step 4: 1, 2, 3, 4 | 1 of 32 | 0.031 |

## Circuits of the scan

Up to three circuits are drawn for a problem. The *standard* circuit is the one of `qmppi/circuits.py`. The *reduced* circuit keeps only the flags that can be set and uses the cheapest gates for each flag. The *reduced, relative-phase Toffoli* circuit replaces every Toffoli gate of the rollout by a cheaper gate that is exact in this use.

CNOT and Toffoli count the gates of the drawing, and Toffoli includes gates with more than two controls. "Two-qubit gates on device" is the count after compilation for `ibm_kingston` in the latest stored run. Acceptance is the fraction of shots that returned a feasible plan. Gain is $\widehat q_k/((2k+1)p)$, and a gain above 1 means fewer rollouts per accepted plan than classical sampling. The scans are scan A: 2026-11-27; scan B: 2026-11-27, with dynamical decoupling and gate twirling; scan C: 2026-12-01. The relative-phase circuits were first run in scan C, so they have no values in scans A and B.

| Problem | Circuit | $k$ | Qubits | CNOT | Toffoli | Two-qubit gates on device | Ideal acceptance | Acceptance A | Acceptance B | Acceptance C | Gain A | Gain B | Gain C | Drawing |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| N2M1 | reduced | 1 | 5 | 7 | 2 | 21 | 1.000 | 0.896 | 0.876 | 0.905 | 1.20 | 1.17 | 1.21 | [pdf](scan/N2M1_lean_k1.pdf) |
| N2M1 | reduced, relative-phase Toffoli | 1 | 5 | 7 | 2 | 12 | 1.000 |  |  | 0.902 |  |  | 1.20 | [pdf](scan/N2M1_leanrp_k1.pdf) |
| N3M1 | standard | 1 | 8 | 6 | 14 | 143 | 0.781 | 0.444 | 0.434 | 0.441 | 1.18 | 1.16 | 1.18 | [pdf](scan/N3M1_full_k1.pdf) |
| N3M1 | reduced | 1 | 7 | 13 | 5 | 72 | 0.781 | 0.431 | 0.535 | 0.566 | 1.15 | 1.43 | 1.51 | [pdf](scan/N3M1_lean_k1.pdf) |
| N3M1 | reduced, relative-phase Toffoli | 1 | 7 | 13 | 5 | 62 | 0.781 |  |  | 0.608 |  |  | 1.62 | [pdf](scan/N3M1_leanrp_k1.pdf) |
| N3M2 | reduced | 1 | 6 | 8 | 5 | 57 | 1.000 | 0.792 | 0.765 | 0.802 | 1.06 | 1.02 | 1.07 | [pdf](scan/N3M2_lean_k1.pdf) |
| N3M2 | reduced, relative-phase Toffoli | 1 | 6 | 8 | 5 | 18 | 1.000 |  |  | 0.891 |  |  | 1.19 | [pdf](scan/N3M2_leanrp_k1.pdf) |
| N4M1 | reduced | 1 | 8 | 13 | 11 | 127 | 0.473 | 0.179 | 0.152 | 0.252 | 0.96 | 0.81 | 1.34 | [pdf](scan/N4M1_lean_k1.pdf) |
| N4M1 | reduced, relative-phase Toffoli | 1 | 8 | 13 | 11 | 91 | 0.473 |  |  | 0.333 |  |  | 1.78 | [pdf](scan/N4M1_leanrp_k1.pdf) |
| N4M1 | reduced | 2 | 8 | 26 | 22 | 260 | 0.908 | 0.341 | 0.275 | 0.310 | 1.09 | 0.88 | 0.99 | [pdf](scan/N4M1_lean_k2.pdf) |
| N4M1 | reduced, relative-phase Toffoli | 2 | 8 | 26 | 22 | 179 | 0.908 |  |  | 0.426 |  |  | 1.36 | [pdf](scan/N4M1_leanrp_k2.pdf) |
| N4M2 | standard | 1 | 10 | 8 | 18 | 222 | 0.781 | 0.322 | 0.313 | 0.354 | 0.86 | 0.84 | 0.94 | [pdf](scan/N4M2_full_k1.pdf) |
| N4M2 | reduced | 1 | 8 | 15 | 9 | 113 | 0.781 | 0.421 | 0.303 | 0.458 | 1.12 | 0.81 | 1.22 | [pdf](scan/N4M2_lean_k1.pdf) |
| N4M2 | reduced, relative-phase Toffoli | 1 | 8 | 15 | 9 | 67 | 0.781 |  |  | 0.561 |  |  | 1.50 | [pdf](scan/N4M2_leanrp_k1.pdf) |
| N4M4 | reduced | 1 | 8 | 15 | 9 | 120 | 1.000 | 0.628 | 0.597 | 0.638 | 0.84 | 0.80 | 0.85 | [pdf](scan/N4M4_lean_k1.pdf) |
| N4M4 | reduced, relative-phase Toffoli | 1 | 8 | 15 | 9 | 91 | 1.000 |  |  | 0.740 |  |  | 0.99 | [pdf](scan/N4M4_leanrp_k1.pdf) |
| C5 | standard | 1 | 12 | 10 | 22 | 327 | 0.646 | 0.212 | 0.166 | 0.163 | 0.75 | 0.59 | 0.58 | [pdf](scan/C5_full_k1.pdf) |
| C5 | reduced | 1 | 10 | 20 | 14 | 177 | 0.646 | 0.300 | 0.259 | 0.288 | 1.07 | 0.92 | 1.02 | [pdf](scan/C5_lean_k1.pdf) |
| C5 | reduced, relative-phase Toffoli | 1 | 10 | 20 | 14 | 162 | 0.646 |  |  | 0.327 |  |  | 1.16 | [pdf](scan/C5_leanrp_k1.pdf) |
| A5 | standard | 1 | 12 | 14 | 18 | 309 | 0.881 | 0.283 | 0.261 | 0.282 | 0.60 | 0.56 | 0.60 | [pdf](scan/A5_full_k1.pdf) |
| A5 | reduced | 1 | 11 | 18 | 16 | 229 | 0.881 | 0.331 | 0.290 | 0.324 | 0.71 | 0.62 | 0.69 | [pdf](scan/A5_lean_k1.pdf) |
| A5 | reduced, relative-phase Toffoli | 1 | 11 | 18 | 16 | 206 | 0.881 |  |  | 0.389 |  |  | 0.83 | [pdf](scan/A5_leanrp_k1.pdf) |
| N5M8 | reduced | 1 | 9 | 13 | 17 | 173 | 1.000 | 0.415 | 0.424 | 0.468 | 0.55 | 0.56 | 0.62 | [pdf](scan/N5M8_lean_k1.pdf) |
| N5M8 | reduced, relative-phase Toffoli | 1 | 9 | 13 | 17 | 126 | 1.000 |  |  | 0.604 |  |  | 0.81 | [pdf](scan/N5M8_leanrp_k1.pdf) |
| N5M1 | reduced | 1 | 10 | 16 | 16 | 198 | 0.258 | 0.103 | 0.096 | 0.095 | 1.10 | 1.03 | 1.02 | [pdf](scan/N5M1_lean_k1.pdf) |
| N5M1 | reduced, relative-phase Toffoli | 1 | 10 | 16 | 16 | 161 | 0.258 |  |  | 0.120 |  |  | 1.28 | [pdf](scan/N5M1_leanrp_k1.pdf) |
| N5M1 | reduced | 2 | 10 | 32 | 32 | 410 | 0.602 | 0.133 | 0.080 | 0.113 | 0.85 | 0.52 | 0.72 | [pdf](scan/N5M1_lean_k2.pdf) |
| N5M1 | reduced, relative-phase Toffoli | 2 | 10 | 32 | 32 | 332 | 0.602 |  |  | 0.168 |  |  | 1.08 | [pdf](scan/N5M1_leanrp_k2.pdf) |

## Circuits of the controller, horizon 5 (November 27)

The controller plans $N=5$ moves ahead during an 18-step episode. It can reach 38 pairs of position and time. Pairs with the same obstacle pattern ahead share a circuit, which leaves 28 circuits. All are reduced circuits with $k=1$, and each has 32 plans. "Also covers" lists the other pairs that use the same circuit. Shots is the size of the stored sample pool. 4 problems have no feasible plan, so they have no acceptance.

| Position, time | Also covers | Blocked positions | Feasible plans | Qubits | Two-qubit gates on device | Shots | Ideal acceptance | Measured acceptance | Gain | Drawing |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| (2, 0) |  | step 5: 1, 2, 3 | 5 | 10 | 212 | 5500 | 0.881 | 0.329 | 0.70 | [pdf](controller/x2_t0.pdf) |
| (1, 1) | (1, 11) | step 4: 1, 2, 3; step 5: 1, 2, 3 | 2 | 10 | 173 | 3500 | 0.473 | 0.159 | 0.85 | [pdf](controller/x1_t1.pdf) |
| (3, 1) | (3, 11) | step 4: 1, 2, 3; step 5: 1, 2, 3 | 8 | 9 | 173 | 7500 | 1.000 | 0.407 | 0.54 | [pdf](controller/x3_t1.pdf) |
| (2, 2) | (2, 12) | step 3: 1, 2, 3; step 4: 1, 2, 3 | 3 | 10 | 177 | 7500 | 0.646 | 0.309 | 1.10 | [pdf](controller/x2_t2.pdf) |
| (4, 2) | (4, 12) | step 3: 1, 2, 3; step 4: 1, 2, 3 | 9 | 9 | 169 | 3500 | 0.989 | 0.554 | 0.66 | [pdf](controller/x4_t2.pdf) |
| (1, 3) | (1, 13) | step 2: 1, 2, 3; step 3: 1, 2, 3 | 0 | 9 | 136 | 1000 |  |  |  | [pdf](controller/x1_t3.pdf) |
| (3, 3) | (3, 13) | step 2: 1, 2, 3; step 3: 1, 2, 3 | 6 | 9 | 169 | 9500 | 0.949 | 0.419 | 0.75 | [pdf](controller/x3_t3.pdf) |
| (5, 3) | (5, 13) | step 2: 1, 2, 3; step 3: 1, 2, 3 | 12 | 9 | 161 | 1500 | 0.844 | 0.556 | 0.49 | [pdf](controller/x5_t3.pdf) |
| (2, 4) | (2, 14) | step 1: 1, 2, 3; step 2: 1, 2, 3 | 0 | 8 | 135 | 1000 |  |  |  | [pdf](controller/x2_t4.pdf) |
| (4, 4) | (4, 14) | step 1: 1, 2, 3; step 2: 1, 2, 3 | 10 | 10 | 195 | 10000 | 0.957 | 0.512 | 0.55 | [pdf](controller/x4_t4.pdf) |
| (6, 4) | (6, 14) | step 1: 1, 2, 3; step 2: 1, 2, 3 | 10 | 10 | 173 | 1000 | 0.957 | 0.386 | 0.41 | [pdf](controller/x6_t4.pdf) |
| (5, 5) |  | step 1: 1, 2, 3; step 5: 4, 5, 6 | 5 | 10 | 208 | 5500 | 0.881 | 0.358 | 0.76 | [pdf](controller/x5_t5.pdf) |
| (4, 6) |  | step 4: 4, 5, 6; step 5: 4, 5, 6 | 8 | 9 | 170 | 5000 | 1.000 | 0.493 | 0.66 | [pdf](controller/x4_t6.pdf) |
| (6, 6) |  | step 4: 4, 5, 6; step 5: 4, 5, 6 | 2 | 10 | 154 | 1000 | 0.473 | 0.172 | 0.92 | [pdf](controller/x6_t6.pdf) |
| (3, 7) |  | step 3: 4, 5, 6; step 4: 4, 5, 6 | 9 | 9 | 176 | 5000 | 0.989 | 0.520 | 0.62 | [pdf](controller/x3_t7.pdf) |
| (5, 7) |  | step 3: 4, 5, 6; step 4: 4, 5, 6 | 3 | 10 | 186 | 1000 | 0.646 | 0.248 | 0.88 | [pdf](controller/x5_t7.pdf) |
| (2, 8) |  | step 2: 4, 5, 6; step 3: 4, 5, 6 | 12 | 9 | 162 | 4500 | 0.844 | 0.550 | 0.49 | [pdf](controller/x2_t8.pdf) |
| (4, 8) |  | step 2: 4, 5, 6; step 3: 4, 5, 6 | 6 | 9 | 165 | 1000 | 0.949 | 0.448 | 0.80 | [pdf](controller/x4_t8.pdf) |
| (6, 8) |  | step 2: 4, 5, 6; step 3: 4, 5, 6 | 0 | 9 | 138 | 1000 |  |  |  | [pdf](controller/x6_t8.pdf) |
| (1, 9) |  | step 1: 4, 5, 6; step 2: 4, 5, 6 | 10 | 10 | 185 | 2000 | 0.957 | 0.428 | 0.46 | [pdf](controller/x1_t9.pdf) |
| (3, 9) |  | step 1: 4, 5, 6; step 2: 4, 5, 6 | 10 | 10 | 210 | 3500 | 0.957 | 0.429 | 0.46 | [pdf](controller/x3_t9.pdf) |
| (5, 9) |  | step 1: 4, 5, 6; step 2: 4, 5, 6 | 0 | 8 | 136 | 1000 |  |  |  | [pdf](controller/x5_t9.pdf) |
| (2, 10) |  | step 1: 4, 5, 6; step 5: 1, 2, 3 | 5 | 10 | 212 | 5500 | 0.881 | 0.324 | 0.69 | [pdf](controller/x2_t10.pdf) |
| (5, 15) |  | step 1: 1, 2, 3 | 19 | 10 | 208 | 5500 | 0.232 | 0.488 | 0.27 | [pdf](controller/x5_t15.pdf) |
| (4, 16) |  | none | 23 | 10 | 217 | 5000 | 0.011 | 0.504 | 0.23 | [pdf](controller/x4_t16.pdf) |
| (6, 16) |  | none | 10 | 10 | 173 | 1000 | 0.957 | 0.387 | 0.41 | [pdf](controller/x6_t16.pdf) |
| (3, 17) |  | none | 23 | 10 | 204 | 4500 | 0.011 | 0.559 | 0.26 | [pdf](controller/x3_t17.pdf) |
| (5, 17) |  | none | 19 | 10 | 208 | 1500 | 0.232 | 0.478 | 0.27 | [pdf](controller/x5_t17.pdf) |

## Circuits of the controller, horizon 3 (December 1)

The same task with a planning horizon of $N=3$, so each problem has 8 plans. The controller can reach 38 pairs of position and time, which share 24 circuits. All are reduced circuits with relative-phase Toffoli gates and $k=1$. 4 problems have no feasible plan.

Two problems have only one feasible plan among eight: position 2 at time 2 and position 5 at time 7. At these points only one move sequence gets out of the way of the next obstacle in time, and their gains (about 1.65) are the highest of this run. Where most plans are feasible, one iteration overshoots and the gain is far below 1. See the [questions and answers](../faq.md#can-amplification-make-things-worse).

| Position, time | Also covers | Blocked positions | Feasible plans | Qubits | Two-qubit gates on device | Shots | Ideal acceptance | Measured acceptance | Gain | Drawing |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| (2, 0) |  | none | 6 | 6 | 18 | 5500 | 0.000 | 0.101 | 0.04 | [pdf](controller_h3/x2_t0.pdf) |
| (1, 1) | (1, 11) | none | 3 | 7 | 58 | 5000 | 0.844 | 0.718 | 0.64 | [pdf](controller_h3/x1_t1.pdf) |
| (3, 1) | (3, 11), (3, 17) | none | 7 | 6 | 43 | 10000 | 0.219 | 0.357 | 0.14 | [pdf](controller_h3/x3_t1.pdf) |
| (2, 2) | (2, 12) | step 3: 1, 2, 3 | 1 | 7 | 62 | 9000 | 0.781 | 0.618 | 1.65 | [pdf](controller_h3/x2_t2.pdf) |
| (4, 2) | (4, 12) | step 3: 1, 2, 3 | 3 | 6 | 51 | 2000 | 0.844 | 0.701 | 0.62 | [pdf](controller_h3/x4_t2.pdf) |
| (1, 3) | (1, 13) | step 2: 1, 2, 3; step 3: 1, 2, 3 | 0 | 7 | 12 | 1000 |  |  |  | [pdf](controller_h3/x1_t3.pdf) |
| (3, 3) | (3, 13) | step 2: 1, 2, 3; step 3: 1, 2, 3 | 2 | 6 | 31 | 10000 | 1.000 | 0.865 | 1.15 | [pdf](controller_h3/x3_t3.pdf) |
| (5, 3) | (5, 13) | step 2: 1, 2, 3; step 3: 1, 2, 3 | 4 | 6 | 11 | 1000 | 0.500 | 0.496 | 0.33 | [pdf](controller_h3/x5_t3.pdf) |
| (2, 4) | (2, 14) | step 1: 1, 2, 3; step 2: 1, 2, 3 | 0 | 6 | 13 | 1000 |  |  |  | [pdf](controller_h3/x2_t4.pdf) |
| (4, 4) | (4, 14) | step 1: 1, 2, 3; step 2: 1, 2, 3 | 3 | 7 | 60 | 10500 | 0.844 | 0.687 | 0.61 | [pdf](controller_h3/x4_t4.pdf) |
| (6, 4) | (6, 14) | step 1: 1, 2, 3; step 2: 1, 2, 3 | 3 | 7 | 53 | 1000 | 0.844 | 0.680 | 0.60 | [pdf](controller_h3/x6_t4.pdf) |
| (5, 5) | (5, 15) | step 1: 1, 2, 3 | 6 | 6 | 32 | 10500 | 0.000 | 0.120 | 0.05 | [pdf](controller_h3/x5_t5.pdf) |
| (4, 6) | (4, 16) | none | 7 | 6 | 51 | 9000 | 0.219 | 0.408 | 0.16 | [pdf](controller_h3/x4_t6.pdf) |
| (6, 6) | (6, 16) | none | 3 | 7 | 53 | 2000 | 0.844 | 0.704 | 0.63 | [pdf](controller_h3/x6_t6.pdf) |
| (3, 7) |  | step 3: 4, 5, 6 | 3 | 6 | 43 | 4000 | 0.844 | 0.726 | 0.64 | [pdf](controller_h3/x3_t7.pdf) |
| (5, 7) |  | step 3: 4, 5, 6 | 1 | 7 | 53 | 2000 | 0.781 | 0.622 | 1.66 | [pdf](controller_h3/x5_t7.pdf) |
| (2, 8) |  | step 2: 4, 5, 6; step 3: 4, 5, 6 | 4 | 6 | 13 | 3500 | 0.500 | 0.504 | 0.34 | [pdf](controller_h3/x2_t8.pdf) |
| (4, 8) |  | step 2: 4, 5, 6; step 3: 4, 5, 6 | 2 | 6 | 19 | 2000 | 1.000 | 0.888 | 1.18 | [pdf](controller_h3/x4_t8.pdf) |
| (6, 8) |  | step 2: 4, 5, 6; step 3: 4, 5, 6 | 0 | 7 | 15 | 1000 |  |  |  | [pdf](controller_h3/x6_t8.pdf) |
| (1, 9) |  | step 1: 4, 5, 6; step 2: 4, 5, 6 | 3 | 7 | 58 | 2000 | 0.844 | 0.723 | 0.64 | [pdf](controller_h3/x1_t9.pdf) |
| (3, 9) |  | step 1: 4, 5, 6; step 2: 4, 5, 6 | 3 | 7 | 62 | 4000 | 0.844 | 0.695 | 0.62 | [pdf](controller_h3/x3_t9.pdf) |
| (5, 9) |  | step 1: 4, 5, 6; step 2: 4, 5, 6 | 0 | 6 | 10 | 1000 |  |  |  | [pdf](controller_h3/x5_t9.pdf) |
| (2, 10) |  | step 1: 4, 5, 6 | 6 | 6 | 18 | 5500 | 0.000 | 0.105 | 0.05 | [pdf](controller_h3/x2_t10.pdf) |
| (5, 17) |  | none | 6 | 6 | 32 | 1500 | 0.000 | 0.127 | 0.06 | [pdf](controller_h3/x5_t17.pdf) |
