# Circuit catalogue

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

CNOT and Toffoli count the gates of the drawing, and Toffoli includes gates with more than two controls. "Two-qubit gates on device" is the count after compilation for `ibm_kingston` in the stored runs. Acceptance is the fraction of shots that returned a feasible plan. Gain is $\widehat q_k/((2k+1)p)$, and a gain above 1 means fewer rollouts per accepted plan than classical sampling. Scan A used no error suppression. Scan B used dynamical decoupling and gate twirling.

| Problem | Circuit | $k$ | Qubits | CNOT | Toffoli | Two-qubit gates on device | Ideal acceptance | Acceptance A | Acceptance B | Gain A | Gain B | Drawing |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| N2M1 | reduced | 1 | 5 | 7 | 2 | 21 | 1.000 | 0.896 | 0.876 | 1.20 | 1.17 | [pdf](scan/N2M1_lean_k1.pdf) |
| N2M1 | reduced, relative-phase Toffoli | 1 | 5 | 7 | 2 | not run | 1.000 |  |  |  |  | [pdf](scan/N2M1_leanrp_k1.pdf) |
| N3M1 | standard | 1 | 8 | 6 | 14 | 143 | 0.781 | 0.444 | 0.434 | 1.18 | 1.16 | [pdf](scan/N3M1_full_k1.pdf) |
| N3M1 | reduced | 1 | 7 | 13 | 5 | 72 | 0.781 | 0.431 | 0.535 | 1.15 | 1.43 | [pdf](scan/N3M1_lean_k1.pdf) |
| N3M1 | reduced, relative-phase Toffoli | 1 | 7 | 13 | 5 | not run | 0.781 |  |  |  |  | [pdf](scan/N3M1_leanrp_k1.pdf) |
| N3M2 | reduced | 1 | 6 | 8 | 5 | 57 | 1.000 | 0.792 | 0.765 | 1.06 | 1.02 | [pdf](scan/N3M2_lean_k1.pdf) |
| N3M2 | reduced, relative-phase Toffoli | 1 | 6 | 8 | 5 | not run | 1.000 |  |  |  |  | [pdf](scan/N3M2_leanrp_k1.pdf) |
| N4M1 | reduced | 1 | 8 | 13 | 11 | 127 | 0.473 | 0.179 | 0.152 | 0.96 | 0.81 | [pdf](scan/N4M1_lean_k1.pdf) |
| N4M1 | reduced, relative-phase Toffoli | 1 | 8 | 13 | 11 | not run | 0.473 |  |  |  |  | [pdf](scan/N4M1_leanrp_k1.pdf) |
| N4M1 | reduced | 2 | 8 | 26 | 22 | 260 | 0.908 | 0.341 | 0.275 | 1.09 | 0.88 | [pdf](scan/N4M1_lean_k2.pdf) |
| N4M1 | reduced, relative-phase Toffoli | 2 | 8 | 26 | 22 | not run | 0.908 |  |  |  |  | [pdf](scan/N4M1_leanrp_k2.pdf) |
| N4M2 | standard | 1 | 10 | 8 | 18 | 222 | 0.781 | 0.322 | 0.313 | 0.86 | 0.84 | [pdf](scan/N4M2_full_k1.pdf) |
| N4M2 | reduced | 1 | 8 | 15 | 9 | 113 | 0.781 | 0.421 | 0.303 | 1.12 | 0.81 | [pdf](scan/N4M2_lean_k1.pdf) |
| N4M2 | reduced, relative-phase Toffoli | 1 | 8 | 15 | 9 | not run | 0.781 |  |  |  |  | [pdf](scan/N4M2_leanrp_k1.pdf) |
| N4M4 | reduced | 1 | 8 | 15 | 9 | 120 | 1.000 | 0.628 | 0.597 | 0.84 | 0.80 | [pdf](scan/N4M4_lean_k1.pdf) |
| N4M4 | reduced, relative-phase Toffoli | 1 | 8 | 15 | 9 | not run | 1.000 |  |  |  |  | [pdf](scan/N4M4_leanrp_k1.pdf) |
| C5 | standard | 1 | 12 | 10 | 22 | 327 | 0.646 | 0.212 | 0.166 | 0.75 | 0.59 | [pdf](scan/C5_full_k1.pdf) |
| C5 | reduced | 1 | 10 | 20 | 14 | 177 | 0.646 | 0.300 | 0.259 | 1.07 | 0.92 | [pdf](scan/C5_lean_k1.pdf) |
| C5 | reduced, relative-phase Toffoli | 1 | 10 | 20 | 14 | not run | 0.646 |  |  |  |  | [pdf](scan/C5_leanrp_k1.pdf) |
| A5 | standard | 1 | 12 | 14 | 18 | 309 | 0.881 | 0.283 | 0.261 | 0.60 | 0.56 | [pdf](scan/A5_full_k1.pdf) |
| A5 | reduced | 1 | 11 | 18 | 16 | 229 | 0.881 | 0.331 | 0.290 | 0.71 | 0.62 | [pdf](scan/A5_lean_k1.pdf) |
| A5 | reduced, relative-phase Toffoli | 1 | 11 | 18 | 16 | not run | 0.881 |  |  |  |  | [pdf](scan/A5_leanrp_k1.pdf) |
| N5M8 | reduced | 1 | 9 | 13 | 17 | 173 | 1.000 | 0.415 | 0.424 | 0.55 | 0.56 | [pdf](scan/N5M8_lean_k1.pdf) |
| N5M8 | reduced, relative-phase Toffoli | 1 | 9 | 13 | 17 | not run | 1.000 |  |  |  |  | [pdf](scan/N5M8_leanrp_k1.pdf) |
| N5M1 | reduced | 1 | 10 | 16 | 16 | 198 | 0.258 | 0.103 | 0.096 | 1.10 | 1.03 | [pdf](scan/N5M1_lean_k1.pdf) |
| N5M1 | reduced, relative-phase Toffoli | 1 | 10 | 16 | 16 | not run | 0.258 |  |  |  |  | [pdf](scan/N5M1_leanrp_k1.pdf) |
| N5M1 | reduced | 2 | 10 | 32 | 32 | 410 | 0.602 | 0.133 | 0.080 | 0.85 | 0.52 | [pdf](scan/N5M1_lean_k2.pdf) |
| N5M1 | reduced, relative-phase Toffoli | 2 | 10 | 32 | 32 | not run | 0.602 |  |  |  |  | [pdf](scan/N5M1_leanrp_k2.pdf) |

The relative-phase circuits have not been run on a device, so they have no measured values.

## Circuits of the controller

The controller plans $N=5$ moves ahead during an 18-step episode. It can reach 38 pairs of position and time. Pairs with the same obstacle pattern ahead share a circuit, which leaves 28 circuits. All are reduced circuits with $k=1$. "Also covers" lists the other pairs that use the same circuit. Shots is the size of the stored sample pool. Four problems have no feasible plan, so they have no acceptance.

| Position, time | Also covers | Blocked positions | Feasible plans of 32 | Qubits | Two-qubit gates on device | Shots | Ideal acceptance | Measured acceptance | Drawing |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| (2, 0) |  | step 5: 1, 2, 3 | 5 | 10 | 212 | 5500 | 0.881 | 0.329 | [pdf](controller/x2_t0.pdf) |
| (1, 1) | (1, 11) | step 4: 1, 2, 3; step 5: 1, 2, 3 | 2 | 10 | 173 | 3500 | 0.473 | 0.159 | [pdf](controller/x1_t1.pdf) |
| (3, 1) | (3, 11) | step 4: 1, 2, 3; step 5: 1, 2, 3 | 8 | 9 | 173 | 7500 | 1.000 | 0.407 | [pdf](controller/x3_t1.pdf) |
| (2, 2) | (2, 12) | step 3: 1, 2, 3; step 4: 1, 2, 3 | 3 | 10 | 177 | 7500 | 0.646 | 0.309 | [pdf](controller/x2_t2.pdf) |
| (4, 2) | (4, 12) | step 3: 1, 2, 3; step 4: 1, 2, 3 | 9 | 9 | 169 | 3500 | 0.989 | 0.554 | [pdf](controller/x4_t2.pdf) |
| (1, 3) | (1, 13) | step 2: 1, 2, 3; step 3: 1, 2, 3 | 0 | 9 | 136 | 1000 |  |  | [pdf](controller/x1_t3.pdf) |
| (3, 3) | (3, 13) | step 2: 1, 2, 3; step 3: 1, 2, 3 | 6 | 9 | 169 | 9500 | 0.949 | 0.419 | [pdf](controller/x3_t3.pdf) |
| (5, 3) | (5, 13) | step 2: 1, 2, 3; step 3: 1, 2, 3 | 12 | 9 | 161 | 1500 | 0.844 | 0.556 | [pdf](controller/x5_t3.pdf) |
| (2, 4) | (2, 14) | step 1: 1, 2, 3; step 2: 1, 2, 3 | 0 | 8 | 135 | 1000 |  |  | [pdf](controller/x2_t4.pdf) |
| (4, 4) | (4, 14) | step 1: 1, 2, 3; step 2: 1, 2, 3 | 10 | 10 | 195 | 10000 | 0.957 | 0.512 | [pdf](controller/x4_t4.pdf) |
| (6, 4) | (6, 14) | step 1: 1, 2, 3; step 2: 1, 2, 3 | 10 | 10 | 173 | 1000 | 0.957 | 0.386 | [pdf](controller/x6_t4.pdf) |
| (5, 5) |  | step 1: 1, 2, 3; step 5: 4, 5, 6 | 5 | 10 | 208 | 5500 | 0.881 | 0.358 | [pdf](controller/x5_t5.pdf) |
| (4, 6) |  | step 4: 4, 5, 6; step 5: 4, 5, 6 | 8 | 9 | 170 | 5000 | 1.000 | 0.493 | [pdf](controller/x4_t6.pdf) |
| (6, 6) |  | step 4: 4, 5, 6; step 5: 4, 5, 6 | 2 | 10 | 154 | 1000 | 0.473 | 0.172 | [pdf](controller/x6_t6.pdf) |
| (3, 7) |  | step 3: 4, 5, 6; step 4: 4, 5, 6 | 9 | 9 | 176 | 5000 | 0.989 | 0.520 | [pdf](controller/x3_t7.pdf) |
| (5, 7) |  | step 3: 4, 5, 6; step 4: 4, 5, 6 | 3 | 10 | 186 | 1000 | 0.646 | 0.248 | [pdf](controller/x5_t7.pdf) |
| (2, 8) |  | step 2: 4, 5, 6; step 3: 4, 5, 6 | 12 | 9 | 162 | 4500 | 0.844 | 0.550 | [pdf](controller/x2_t8.pdf) |
| (4, 8) |  | step 2: 4, 5, 6; step 3: 4, 5, 6 | 6 | 9 | 165 | 1000 | 0.949 | 0.448 | [pdf](controller/x4_t8.pdf) |
| (6, 8) |  | step 2: 4, 5, 6; step 3: 4, 5, 6 | 0 | 9 | 138 | 1000 |  |  | [pdf](controller/x6_t8.pdf) |
| (1, 9) |  | step 1: 4, 5, 6; step 2: 4, 5, 6 | 10 | 10 | 185 | 2000 | 0.957 | 0.428 | [pdf](controller/x1_t9.pdf) |
| (3, 9) |  | step 1: 4, 5, 6; step 2: 4, 5, 6 | 10 | 10 | 210 | 3500 | 0.957 | 0.429 | [pdf](controller/x3_t9.pdf) |
| (5, 9) |  | step 1: 4, 5, 6; step 2: 4, 5, 6 | 0 | 8 | 136 | 1000 |  |  | [pdf](controller/x5_t9.pdf) |
| (2, 10) |  | step 1: 4, 5, 6; step 5: 1, 2, 3 | 5 | 10 | 212 | 5500 | 0.881 | 0.324 | [pdf](controller/x2_t10.pdf) |
| (5, 15) |  | step 1: 1, 2, 3 | 19 | 10 | 208 | 5500 | 0.232 | 0.488 | [pdf](controller/x5_t15.pdf) |
| (4, 16) |  | none | 23 | 10 | 217 | 5000 | 0.011 | 0.504 | [pdf](controller/x4_t16.pdf) |
| (6, 16) |  | none | 10 | 10 | 173 | 1000 | 0.957 | 0.387 | [pdf](controller/x6_t16.pdf) |
| (3, 17) |  | none | 23 | 10 | 204 | 4500 | 0.011 | 0.559 | [pdf](controller/x3_t17.pdf) |
| (5, 17) |  | none | 19 | 10 | 208 | 1500 | 0.232 | 0.478 | [pdf](controller/x5_t17.pdf) |
