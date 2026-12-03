# Questions and answers

**View:** **Folder pages** | [Everything on one page](../ONE_PAGE.md#part-faq)

[Overview](../README.md) · [How it works](how_it_works.md) · [Worked example](worked_example.md) · [Circuit catalogue](circuits/README.md) · [Code guide](code_guide.md) · [Experiments](experiments.md)

Short answers to the questions that come up most often when someone reads this repository for the first time. The numbers are taken from the stored results in `results/`.

**The idea**
- [What is a plan, and is it the same as a trajectory?](#what-is-a-plan-and-is-it-the-same-as-a-trajectory)
- [How are plans found without a quantum computer, and what changes here?](#how-are-plans-found-without-a-quantum-computer-and-what-changes-here)
- [How does the circuit know which plans are feasible?](#how-does-the-circuit-know-which-plans-are-feasible)
- [How does amplification raise only the feasible plans?](#how-does-amplification-raise-only-the-feasible-plans)
- [What is the angle θ?](#what-is-the-angle-θ)
- [Does the circuit need to know the number of feasible plans?](#does-the-circuit-need-to-know-the-number-of-feasible-plans)
- [Which plan comes out when several are feasible?](#which-plan-comes-out-when-several-are-feasible)
- [Is feasibility checked twice?](#is-feasibility-checked-twice)
- [Can amplification make things worse?](#can-amplification-make-things-worse)

**The circuits**
- [What do the names N3M1, C5 and A5 mean?](#what-do-the-names-n3m1-c5-and-a5-mean)
- [How do walls and obstacles enter the circuit?](#how-do-walls-and-obstacles-enter-the-circuit)
- [What is uncomputation, and why is it needed?](#what-is-uncomputation-and-why-is-it-needed)
- [What are the standard, reduced and relative-phase circuits?](#what-are-the-standard-reduced-and-relative-phase-circuits)
- [Why are there so many circuits?](#why-are-there-so-many-circuits)
- [Could one general circuit handle unknown obstacles?](#could-one-general-circuit-handle-unknown-obstacles)
- [Which parts are standard Qiskit, and which were written for this project?](#which-parts-are-standard-qiskit-and-which-were-written-for-this-project)

**Shots, batches and budgets**
- [What is a shot?](#what-is-a-shot)
- [What is a batch, and what are the masks?](#what-is-a-batch-and-what-are-the-masks)
- [Were only the good batches used?](#were-only-the-good-batches-used)
- [What is the budget, and why does a shot cost three rollouts?](#what-is-the-budget-and-why-does-a-shot-cost-three-rollouts)

**The hardware results**
- [What was run on the device, and when?](#what-was-run-on-the-device-and-when)
- [How often did the device return a feasible plan?](#how-often-did-the-device-return-a-feasible-plan)
- [Did the device save rollouts?](#did-the-device-save-rollouts)
- [Would more iterations help?](#would-more-iterations-help)
- [Is one iteration enough when feasible plans are rare?](#is-one-iteration-enough-when-feasible-plans-are-rare)
- [Why amplitude amplification and not amplitude estimation?](#why-amplitude-amplification-and-not-amplitude-estimation)
- [Which error mitigation was used, and what else could help?](#which-error-mitigation-was-used-and-what-else-could-help)
- [Would another IBM device give better results?](#would-another-ibm-device-give-better-results)
- [Were the results predicted before the run?](#were-the-results-predicted-before-the-run)

**The controller experiment**
- [What is the difference between the scan and the controller experiment?](#what-is-the-difference-between-the-scan-and-the-controller-experiment)
- [How can the experiment be closed loop if the device ran beforehand?](#how-can-the-experiment-be-closed-loop-if-the-device-ran-beforehand)
- [How are the future planning problems known in advance?](#how-are-the-future-planning-problems-known-in-advance)
- [What exactly was stored?](#what-exactly-was-stored)
- [What happens when no sampled plan is feasible?](#what-happens-when-no-sampled-plan-is-feasible)
- [What did the controller experiment show?](#what-did-the-controller-experiment-show)
- [Why does the controller improve at horizon 3 although most of its circuits lose?](#why-does-the-controller-improve-at-horizon-3-although-most-of-its-circuits-lose)
- [Is the horizon-3 result a fair comparison?](#is-the-horizon-3-result-a-fair-comparison)
- [Why collect the controller samples again on another day?](#why-collect-the-controller-samples-again-on-another-day)
- [Does this show a quantum advantage?](#does-this-show-a-quantum-advantage)
- [So what is the verdict?](#so-what-is-the-verdict)

---

## The idea

### What is a plan, and is it the same as a trajectory?

A plan is a list of $N$ moves, each $+1$ or $-1$. Its trajectory is the list of positions that these moves visit from the current position. One determines the other, and the repository uses both words for the same object. With $N$ moves there are $2^N$ plans. A plan is feasible if its trajectory never touches a wall or an obstacle.

### How are plans found without a quantum computer, and what changes here?

Classical MPPI draws plans at random, simulates each one with the model, discards the infeasible ones, and averages the first moves of the rest with cost weights. If a fraction $p$ of all plans is feasible, then $B$ random plans contain no feasible plan with probability $(1-p)^B$. With $p=0.094$ and $B=6$ this is 55%.

Here, only the first step changes. Plans are drawn from a quantum circuit that makes feasible plans more likely. The check, the weights and the average stay classical.

| Step | Classical MPPI | This repository |
|---|---|---|
| Draw candidate plans | uniformly at random | measure the amplified circuit |
| Check feasibility | classical rollout | classical rollout |
| Weight by cost | $w=e^{-S/\lambda}$ | $w=e^{-S/\lambda}$ |
| Choose the move | sign of the weighted average | sign of the weighted average |

### How does the circuit know which plans are feasible?

It simulates every plan inside the circuit. The rollout gates compute the position after each move and set a flag qubit when that position is blocked. A plan is feasible exactly when all its flags are 0. The circuit does not hold a list of feasible plans. It applies the same test to all plans at once. See the [worked example](worked_example.md#rollout).

### How does amplification raise only the feasible plans?

In two steps. The *mark* step multiplies the amplitude by $-1$ when all flags are 0. This is the only step that looks at feasibility. The *reflect* step then replaces every amplitude $a$ by $2\bar a-a$, where $\bar a$ is the average amplitude. It treats all plans alike. The marked plans lie far below the average, so the reflection moves them far above it.

For eight plans with one feasible plan, all amplitudes start at 0.354. After the mark step the feasible plan has $-0.354$ and the average is 0.265. After the reflection the feasible plan has $2(0.265)+0.354=0.884$ and each other plan has $2(0.265)-0.354=0.177$. The probabilities are $0.884^2=0.78$ and $0.177^2=0.03$.

### What is the angle θ?

It is a compact way to state how rare the feasible plans are,

$$\sin^2\theta=p=\frac{M}{2^N},$$

with $M$ feasible plans among $2^N$. One Grover iteration (mark, uncompute, reflect) rotates the state by $2\theta$. After $k$ iterations a measurement returns a feasible plan with probability

$$q_k=\sin^2\big((2k+1)\,\theta\big).$$

For $p=1/8$, $\theta=0.361$ rad and $q_1=0.781$.

### Does the circuit need to know the number of feasible plans?

No. The circuit only needs the test "is this plan feasible", which is the rollout. The number $M$ is used in two places outside the circuit. It predicts the ideal acceptance $q_k$, and it tells which number of iterations $k$ would be best. In the test problems, $M$ is found by listing all plans on a classical computer. A controller does not have $M$, which is one reason for the adaptive sampler described [below](#can-amplification-make-things-worse).

### Which plan comes out when several are feasible?

One of them at random. On an ideal device every feasible plan has the same probability $q_k/M$. Amplification does not prefer cheap plans. The preference for low cost comes afterwards from the classical weights $e^{-S/\lambda}$.

A useful picture is a loaded die with one face per plan. Random sampling rolls a fair die. The circuit loads the die towards the feasible faces, all by the same amount.

### Is feasibility checked twice?

Yes, for two different purposes. The check inside the circuit steers the probabilities, so that fewer shots are wasted. The classical check after the measurement decides whether a plan may be used. A real device is noisy and returns infeasible plans in a sizeable share of the shots. Because of the classical check, noise costs shots and does not let an infeasible plan through.

The classical check does not protect against everything. Noise can also make some feasible plans come out more often than others, and that biases the weighted update even when every accepted plan is feasible. The measured bias is small but not zero; see [how often the device returned a feasible plan](#how-often-did-the-device-return-a-feasible-plan).

### Can amplification make things worse?

Yes, when feasible plans are common. The rotation by $2\theta$ can pass the best point. One planning problem of the controller has 23 feasible plans among 32, so $p=0.72$. One ideal iteration gives $q_1=0.011$, far below the 0.72 of a random draw. With a horizon of 3, several problems have 6 of 8 feasible plans. Then $\theta=60^\circ$, $3\theta=180^\circ$ and $q_1=0$: an ideal iteration never returns a feasible plan. On the device these circuits returned one in 10% to 13% of the shots, only because of noise.

The adaptive sampler handles this. It first draws three plans classically. Only if none of them is feasible does it spend the rest of its budget on circuit shots. Feasible plans then look rare, which is the case where one iteration helps.

---

## The circuits

### What do the names N3M1, C5 and A5 mean?

A name $\mathrm{N}x\mathrm{M}y$ is a test problem with a horizon of $x$ moves and $y$ feasible plans. N3M1 has three moves and one feasible plan among eight. C5 and A5 are five-move problems with 3 and 5 feasible plans that kept their earlier names. All problems use the same corridor and differ in the start position and in the blocked positions. The [circuit catalogue](circuits/README.md#planning-problems-of-the-scan) lists them.

### How do walls and obstacles enter the circuit?

Through the flags. For each planning step, the problem states which positions are allowed. Walls and obstacles are treated the same way, as positions that are not allowed at that step. After the rollout has applied a move, a flag qubit is set if the position register holds a value that is not allowed. The gates that set the flag are chosen from the blocked positions when the circuit is built. A different obstacle pattern therefore gives different gates.

### What is uncomputation, and why is it needed?

After the mark step, the circuit applies the rollout gates again in reverse order. This returns the position register and the flags to their start values for every plan. The minus sign from the mark step is not affected, because it sits on the move qubits.

The reflection only works if the amplitudes of different plans can interfere, and they can only interfere if the work qubits hold the same value for all plans. Without uncomputation the flags would still tell the plans apart and the reflection would not change the probabilities. The reversed rollout is the reason that one iteration costs two rollouts.

### What are the standard, reduced and relative-phase circuits?

They are three circuits for the same problem with the same ideal output.

| Circuit | Name in the code | What it does | Run on the device |
|---|---|---|---|
| Standard | `full` | One flag per planning step, general gates for every flag. $2N+2$ qubits. | yes |
| Reduced | `lean` | A flag only for a step where a position can be blocked, and the cheapest gates for each flag. The first move uses the known start position. | yes |
| Reduced, relative-phase Toffoli | `leanrp` | The reduced circuit with every Toffoli gate of the rollout replaced by a cheaper gate that is correct up to a phase. The phases cancel, because the rollout is followed by the mark step and by its own inverse. | yes, from December 1 |

For the five-move problem C5, the compiled circuits have 327 two-qubit gates (standard) and 177 (reduced) on `ibm_kingston`. Before any circuit is used, the code checks on an ideal simulator that it gives exactly the ideal output distribution and that the work qubits end in their start values.

### Why are there so many circuits?

Because the obstacles are written into the gates. Each planning problem, meaning a start position and a pattern of blocked positions ahead, has its own circuit. The scan has ten problems, some in several versions, and the controller task has 28 distinct problems. All circuits come from the same code and have the same stages. Only the flag gates and the first move differ. Drawings of all of them are in the [circuit catalogue](circuits/README.md).

### Could one general circuit handle unknown obstacles?

In principle, yes. The obstacle map would become an input of the circuit, held in extra qubits or set by classically controlled gates, and the rollout would look up at every step whether the new position is blocked. This costs more qubits and many more gates. Gate count is what limits the present device, so this repository writes the known obstacles into the gates and keeps each circuit as short as possible. No general circuit is implemented here.

A controller that learns its map while it runs does not need one either. It knows the map before each planning step and can build the circuit for that map at that moment, as the code here does. The open question in that case is the time needed to compile and to reach the device.

### Which parts are standard Qiskit, and which were written for this project?

Qiskit provides the gates, the simulator, the compiler and the connection to the device. Each circuit was compiled eight times with different seeds and the version with the fewest two-qubit gates was kept. Dynamical decoupling and gate twirling are built-in options of Qiskit Runtime. Amplitude amplification itself is a textbook method.

Written for this project are the reversible rollout of the corridor, the flag gates, the reduced circuits, the checks that the reduced circuits are exact, the readout masks, the analysis, and the controller replay. The reduced circuits are tailored to this task by hand. They are not the output of a general optimiser.

---

## Shots, batches and budgets

### What is a shot?

One run of the whole circuit, from the start state to the measurement. A shot returns one plan. The outcome is random, so a single shot says little about the probabilities. Repeating the shot many times and counting the outcomes gives the probabilities. For N3M1 in scan A, the feasible plan appeared in 5,169 of 12,000 shots, so the acceptance is 0.431.

### What is a batch, and what are the masks?

A batch is one submission of a circuit with a fixed number of shots. The code calls it a row. In the scan, each amplified circuit ran in 8 batches of 1,500 shots in scan A and 1,536 shots in scan B. For the controller, each circuit ran in 2 to 20 batches of 500 shots, depending on how often the controller needs that circuit.

Batches differ by a *readout mask*. A mask flips a chosen subset of the move qubits with X gates just before the measurement, and the analysis flips the measured bits back. A device typically misreads a 1 more often than a 0. Masks spread this error evenly over the outcomes, so that no plan is favoured by the readout. In the scan, four batches of each circuit used no mask and four used masks. The controller batches all used masks. All batches of a job are sent to the device together.

### Were only the good batches used?

No. All batches of a circuit are added into one histogram, and every number is computed from that histogram. For N3M1 in scan A, the batches without masks gave 0.436, the batches with masks gave 0.425, and all batches together gave 0.431.

### What is the budget, and why does a shot cost three rollouts?

The budget $B$ is the number of rollouts that the controller may spend at one control step. A rollout is one simulation of one plan with the model. Classical sampling spends one rollout per plan. A shot with $k$ iterations is charged $2k+1$ rollouts, since each iteration runs the rollout forwards and backwards and the measured plan needs one classical check. With one iteration a shot costs 3.

For N3M1 and a budget of 6:

| | Plans obtained | Chance that one is feasible | Feasible plans on average | Chance of at least one |
|---|---:|---:|---:|---:|
| Classical | 6 | 0.125 | 0.75 | 0.55 |
| Device, one iteration | 2 | 0.431 | 0.86 | 0.68 |

The *gain* is the ratio of the two averages per rollout,

$$\Gamma_k=\frac{\widehat q_k}{(2k+1)\,p},$$

where $\widehat q_k$ is the measured acceptance. A gain above 1 means that the circuit needs fewer rollouts per feasible plan. One ideal iteration reaches a gain of at most 3, which it approaches when feasible plans are rare.

This counts model evaluations. It does not count time, gates, compilation or access to the device.

---

## The hardware results

### What was run on the device, and when?

All runs used `ibm_kingston`, in three sessions.

| Date | Run | What it measured |
|---|---|---|
| November 27 | scan A | standard and reduced circuits of ten test problems |
| November 27 | scan B | the same circuits with dynamical decoupling and gate twirling |
| November 27 | controller pools, horizon 5 | samples for every planning problem of the controller, planning 5 moves ahead |
| December 1 | predictions | the expected results of the next two runs, committed before they ran |
| December 1 | scan C | reduced and relative-phase circuits side by side, plus the standard circuits |
| December 1 | controller pools, horizon 3 | relative-phase samples for every planning problem, planning 3 moves ahead |
| December 3 | controller pools, horizon 3, repeat | the same circuits again, with hypotheses committed before the job |

### How often did the device return a feasible plan?

The table shows the circuits with one iteration. The reduced circuits are from scan A (November 27) and scan C (December 1), the relative-phase circuits from scan C.

| Problem | Random draw $p$ | Ideal circuit $q_1$ | Reduced, Nov 27 | Reduced, Dec 1 | Relative phase, Dec 1 | Break-even $3p$ |
|---|---:|---:|---:|---:|---:|---:|
| N2M1 | 0.250 | 1.000 | 0.896 | 0.905 | 0.902 | 0.750 |
| N3M1 | 0.125 | 0.781 | 0.431 | 0.566 | 0.608 | 0.375 |
| N3M2 | 0.250 | 1.000 | 0.792 | 0.802 | 0.891 | 0.750 |
| N4M1 | 0.062 | 0.473 | 0.179 | 0.252 | 0.333 | 0.188 |
| N4M2 | 0.125 | 0.781 | 0.421 | 0.458 | 0.561 | 0.375 |
| N4M4 | 0.250 | 1.000 | 0.628 | 0.638 | 0.740 | 0.750 |
| C5 | 0.094 | 0.646 | 0.300 | 0.288 | 0.327 | 0.281 |
| A5 | 0.156 | 0.881 | 0.331 | 0.324 | 0.389 | 0.469 |
| N5M8 | 0.250 | 1.000 | 0.415 | 0.468 | 0.604 | 0.750 |
| N5M1 | 0.031 | 0.258 | 0.103 | 0.095 | 0.120 | 0.094 |

The device beats a random draw in every row. It saves rollouts only when it also exceeds the break-even value $3p$ in the last column. The full table with all three scans and all circuits is in the [circuit catalogue](circuits/README.md#circuits-of-the-scan).

The feasible plans that come out are close to equally likely, but not exactly. For C5 on November 27 the three feasible plans came out 33.0%, 34.3% and 32.7% of the accepted shots. On December 1 the uniformity test rejected for 10 of 15 circuits. The largest distance from uniform was 0.061, and the update of A5 came out 0.067 ± 0.018 where the exact value is 0.002.

### Did the device save rollouts?

For the smallest circuits, yes. Four circuits have a gain above 1 by more than three standard errors in both scans. They are the reduced circuits of N2M1, N3M1 and N3M2 and the standard circuit of N3M1, with gains from 1.02 to 1.43. Several larger reduced circuits are above 1 in one scan and below in the other. The standard five-move circuits are below 1 in both scans, with gains from 0.56 to 0.75.

On December 1 the relative-phase circuits saved rollouts much more often. In scan C, 15 of 28 circuits had a gain above 1 by more than three standard errors (9 of 12 relative-phase, 5 of 12 reduced and 1 of 4 standard circuits). The 16 circuits of the November scans gave 6 of 16 in scan C, against 8 of 16 in scan A and 4 of 16 in scan B, so the higher count comes from the relative-phase circuits. The five-move problems C5 and N5M1 had already passed 1 with the reduced circuit on November 27 (1.07 and 1.10) and reached 1.16 and 1.28 with relative-phase gates.

The loss grows with the number of gates on average. A fit of all circuits gives an effective error of about 0.60% per two-qubit gate in scan A, 0.70% in scan B and 0.55% in scan C. This is a fitted average over a whole circuit, not a measured property of single gates, and the fit is only approximate: in scan C the chi-squared is about 1685 for 27 degrees of freedom, so the circuits scatter far more around the fitted line than their counting errors allow. The 0.55% is an effective decay parameter. There is no sharp gate count at which the gain drops below 1. The feasible fraction, the number of iterations and the layout of the circuit on the chip matter as well. For example, the 143-gate standard circuit of N3M1 saved rollouts in every scan, while the 113-gate reduced circuit of N4M2 did not in scan B.

### Would more iterations help?

Only for short circuits. A second iteration raises the ideal acceptance when feasible plans are rare, but it costs 5 rollouts in place of 3 and roughly doubles the number of gates.

| Problem | Circuit | Gain with $k=1$, scans A, B, C | Gain with $k=2$, scans A, B, C | Two-qubit gates, $k=1$ and $k=2$ |
|---|---|---:|---:|---:|
| N4M1 | reduced | 0.96, 0.81, 1.34 | 1.09, 0.88, 0.99 | 127, 260 |
| N4M1 | relative phase | 1.78 (C only) | 1.36 (C only) | 91, 179 |
| N5M1 | reduced | 1.10, 1.03, 1.02 | 0.85, 0.52, 0.72 | 198, 410 |
| N5M1 | relative phase | 1.28 (C only) | 1.08 (C only) | 161, 332 |

On November 27 the second iteration helped for the four-move problem in one scan and hurt for the five-move problem. On December 1 one iteration was better than two for every circuit. The second iteration did better than the noise model predicted, so the model is too pessimistic for deeper circuits.

### Is one iteration enough when feasible plans are rare?

No. For small $p$, one iteration multiplies the acceptance by about 9, since $\sin^2 3\theta\approx 9\theta^2$. With $p=0.001$ the acceptance becomes 0.009. Reaching an acceptance near 1 needs about

$$k\approx\frac{\pi}{4\,\theta}-\frac12$$

iterations, which is 24 for $p=10^{-3}$ and 785 for $p=10^{-6}$. With about 150 CNOT gates per iteration and 0.6% error per gate, 24 iterations leave essentially no signal on the present device. Shallow amplification therefore gives a constant factor of at most about 3 in rollouts. A large gain for rare events needs an error-corrected device.

### Why amplitude amplification and not amplitude estimation?

The earlier paper, [*Model Predictive Path Integral Control as a Quantum Query Problem*](https://arxiv.org/abs/2607.28851), uses amplitude estimation to estimate the MPPI update with a quadratic saving in queries. This repository uses a different primitive for three reasons.

1. Amplitude estimation applies the Grover iteration many times in one coherent run, on the order of $1/\varepsilon$ times for accuracy $\varepsilon$. On the present device, a single iteration already loses about half of its ideal acceptance for circuits of three or more moves.
2. Amplitude estimation returns a number. Amplification returns plans, and every plan can be checked on a classical computer before it is used. Noise then reduces efficiency and cannot make an infeasible plan pass.
3. The controller works with a handful of rollouts per step. The advantage of amplitude estimation appears at high accuracy and large budgets.

The price is that the saving is a constant factor and not a quadratic one.

### Which error mitigation was used, and what else could help?

| Technique | Where | Effect seen |
|---|---|---|
| Readout masks | half of the scan batches, all controller batches | acceptance changed by 0.4 percentage points on average, 2.5 at most |
| Dynamical decoupling and gate twirling | scan B only | fitted error per gate 0.70%, against 0.60% in scan A without them |
| Best of eight compilations | all circuits | not measured separately |

Neither technique gave a consistent improvement. The two scans also ran at different times, so their difference does not isolate the effect of the settings.

The clearest lever was fewer gates. On December 1 the relative-phase circuits needed 12 to 206 two-qubit gates where the reduced circuits needed 21 to 229 for the ten one-iteration scan circuits, and they raised the gain in 11 of 12 problems measured in the same job. Other options are a correction of the readout with a measured confusion matrix, the choice of the best qubits on the day of the run, and extra check qubits with post-selection. Zero-noise extrapolation and probabilistic error cancellation correct expectation values and do not apply directly to single sampled plans.

### Would another IBM device give better results?

It depends on its gate errors, and it cannot be told without a run. The circuits would have the same length, and a device with a lower two-qubit error would lose less per gate. The ranking of devices also changes with their calibration. All stored results are from `ibm_kingston`. Even there, the fitted error per gate changed from 0.60% (November 27) to 0.55% (December 1).

### What is the noise model behind the predictions, and where does it come from?

It is a modelling choice made for this study. It is not taken from a paper, and it is the simplest standard approximation, a global white-noise (global depolarizing) model.

1. If each two-qubit gate fails independently with a small probability $\varepsilon$, a circuit with $G$ two-qubit gates runs without any failure with probability $(1-\varepsilon)^G\approx e^{-\varepsilon G}$. Call this $r$.
2. When a failure happens, the output is assumed to be scrambled into a uniformly random plan. A random plan is feasible with probability $p$, the classical acceptance.
3. The acceptance of the device is therefore
$$\tilde q = r\,q + (1-r)\,p,\qquad r=e^{-\varepsilon G},$$
where $q$ is the ideal amplified acceptance from an exact simulation.
4. The gain follows by dividing by the cost of one shot, $\Gamma_k=\tilde q/\big((2k+1)\,p\big)$. The controller predictions replay the episodes with a sampler that accepts with probability $\tilde q$ and uses the same budgets as the device run.

The only fitted number is $\varepsilon$, the same for every circuit, so the model cannot be tuned circuit by circuit. This is deliberate: a prediction made in advance can then fail. It was fitted to the two November 27 scans (0.60% and 0.70%) and fixed before the December 1 run. $G$ is the two-qubit gate count after compilation for the device, which `predict.py` obtains by compiling the circuits as `run_study.py` will.

The model is an approximation. Real errors are not all scrambling and not independent per gate, and readout error, crosstalk and the choice of qubits matter. The fit of December 1 has a chi-squared of about 1685 for 27 degrees of freedom, so the circuits scatter far more than counting error allows. The model captures the average trend, and the fitted $\varepsilon$ is an effective decay parameter. The fit is made by `fit_decay` in `hardware/run_study.py`.

### Were the results predicted before the run?

For December 1, yes. `hardware/predict.py` compiled the circuits of both jobs and predicted their results with the noise model fitted on November 27, in which a circuit with $G$ two-qubit gates returns the ideal output with probability $e^{-0.006\,G}$ and a uniformly random plan otherwise. The prediction file was committed to the repository before the jobs were submitted, and the device ran the same compiled circuits.

- **Scan.** The predicted gain was off by 0.05 on average for one-iteration circuits. Prediction and measurement fell on the same side of 1 for 27 of 28 circuits.
- **Controller.** All measured violation rates were within two standard errors of the prediction, and slightly better.

`hardware/compare_prediction.py` prints the comparison. On November 27 there was no prediction: the model was fitted to the same data that it was then compared with, so that agreement only shows that the model describes the data.

---

## The controller experiment

### What is the difference between the scan and the controller experiment?

The scan measures single planning problems. Each circuit is run for thousands of shots, and the result is an acceptance, a gain, and a test of how uniform the accepted plans are. Nothing moves.

The controller experiment runs the control task. A point crosses an 18-step corridor with moving obstacles. At each step the controller plans five moves (November 27) or three moves (December 1), executes one, and plans again. The result is how often an episode ends in a constraint violation.

### How can the experiment be closed loop if the device ran beforehand?

The circuit of a planning step depends only on the current position and the current time. The shots of every such circuit were collected on the device first and stored in one pool per circuit. The controller then runs on a classical computer. At each step it looks up the pool of its current position and time, takes the next unused shots, checks them, and chooses its move. That move decides which pool it needs at the next step.

The feedback through the state is therefore real, and the samples have the noise of the device. What the replay leaves out is time. The device is not queried during the episode, and no delay is measured. Each stored shot is used at most once within a run of 500 episodes.

### How are the future planning problems known in advance?

The corridor, the obstacle schedule and the dynamics are known and contain no randomness. A short classical recursion lists every position that a safe sequence of moves can reach at every time (`reachable_problems` in `hardware/run_study.py`). This gives 38 pairs of position and time. Pairs with the same blocked positions ahead share a circuit, which leaves 28 circuits when the controller plans 5 moves ahead and 24 when it plans 3 moves ahead. Four of them have no feasible plan at all in either case.

This works because the task is small and fully known. It is a property of the experiment and not of the method.

### What exactly was stored?

Every measured bit string of every shot, feasible or not. Nothing was filtered. On November 27 the pools held 1,000 to 10,000 shots per circuit and 105,000 shots in total, and on December 1 they held 104,000. The size of each pool follows from a trial run of the controller with a simulated sampler, plus a margin of 30%.

The pools contain amplified samples. Amplification happens inside each shot before the measurement, so feasible plans are already over-represented in the stored data. The classical check during the replay removes the remaining infeasible plans.

### What happens when no sampled plan is feasible?

The budget of that step is spent, and the controller falls back. If it still holds a verified plan from an earlier step, it executes the next move of that plan. If no stored move remains, it chooses a random move. A sampled move and a stored move both lead to a position that a classical rollout has verified, so a violation can only follow a random move.

With two shots and an acceptance of 0.431, both shots fail with probability $0.569^2=0.32$.

### What did the controller experiment show?

**November 27, planning 5 moves ahead.** Percentage of 500 episodes with a constraint violation, by budget per step:

| Sampler | 6 | 9 | 12 | 18 | 24 |
|---|---:|---:|---:|---:|---:|
| Classical | 11.4 | 5.2 | 1.4 | 0.2 | 0.0 |
| Device, one iteration | 17.4 | 8.4 | 4.2 | 0.8 | 0.2 |
| Device, adaptive | 15.4 | 6.4 | 2.8 | 1.2 | 0.0 |
| Ideal circuit, one iteration | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Ideal circuit, adaptive | 2.0 | 0.0 | 0.0 | 0.0 | 0.0 |

With the five-move circuits on this device, the stored device samples did worse than classical sampling at small budgets. An ideal device would do better than classical sampling. The five-move circuits have 135 to 217 two-qubit gates, a range where most scan circuits also show gains below 1.

**December 1, planning 3 moves ahead, relative-phase circuits with 10 to 62 two-qubit gates:**

| Sampler | 6 | 9 | 12 | 18 | 24 |
|---|---:|---:|---:|---:|---:|
| Classical | 42.6 | 25.6 | 21.0 | 6.0 | 3.0 |
| Device, one iteration | 14.8 | 4.4 | 1.8 | 0.2 | 0.0 |
| Device, adaptive | 19.8 | 7.6 | 3.8 | 0.2 | 0.0 |
| Predicted before the run, one iteration | 16.2 | 6.8 | 2.8 | 0.4 | 0.0 |
| Ideal circuit, one iteration | 5.2 | 0.4 | 0.2 | 0.2 | 0.0 |

Now the device samples gave fewer violations than classical sampling at every budget. The price of one iteration is a higher cost: its episodes without a violation cost 14.7 at six rollouts, against 11.7 for classical sampling. The adaptive sampler had about the cost of classical sampling (11.5) and less than half its violations. These costs are averages over episodes without a violation, and since the failure rates differ, they do not show equal overall cost.

### Why does the controller improve at horizon 3 although most of its circuits lose?

Because the violations come from a few planning problems, and those are the ones where amplification works best.

At position 2 at time 2, an obstacle will block positions 1, 2 and 3 three steps later. Only one of the eight plans, $+\,+\,+$, gets out of the way in time. The same happens at position 5 at time 7. Six random plans miss the one feasible plan with probability $0.875^6=0.45$. The controller then follows its stored plan, which was made before the obstacle came into view, and later reaches a position from which no plan is safe. On the device, the circuits of these two problems returned the feasible plan in 62% of the shots, a gain of about 1.65.

At most other problems, most plans are feasible, and one iteration overshoots. The gains there go down to 0.04. When this happens the controller falls back to its stored plan, which did not raise the violations in the 500 replayed episodes but is not optimised. That is where the higher cost comes from. The adaptive sampler only calls the circuit when three classical draws find nothing, so it keeps the benefit at the hard problems and reduces the exposure to the overshoot at the easy ones.

### Is the horizon-3 result a fair comparison?

It is a fair comparison of samplers: same task, same horizon, same rollout budget, and the same classical check and update. It is not a comparison with the best controller. Classical sampling with a horizon of 5 had 11.4% violations at six rollouts on November 27, fewer than the device with a horizon of 3 (14.8%). A rollout over 5 moves also does more work than one over 3, so even that comparison is not exact. The claim is limited to: at the same horizon and budget, device samples from short circuits made the controller safer than random samples.

### Why collect the controller samples again on another day?

The device changes between calibrations. The fitted error per gate was 0.60% and 0.70% in the two November scans and 0.55% on December 1. All 500 replayed episodes draw from one set of stored samples, so more episodes do not show how much the result varies between device runs. A second collection on another day gives fresh samples under a different calibration. The horizon-3 pools were collected again on December 3, with the hypotheses and the analysis committed before the job ([pre-registration](../prereg/E2_ibm_repeat.md)). The device was noisier, and the circuit of the hardest planning problem accepted 51% of its shots instead of 62%. The device samples still had fewer violations than both classical samplers at six rollouts (15.6% against 23.3% without and 39.7% with replacement), and the smaller margin matched the sensitivity analysis written before the run.

### Does this show a quantum advantage?

No. Every problem here has at most 32 plans and is solved exactly by a classical computer. The experiments show that the circuits are correct, that the classical check keeps the controller from using infeasible plans, and for which circuits the present device saves rollouts. The comparisons count model evaluations, not time. They do not show a speed-up, and they do not measure a real-time loop.

### So what is the verdict?

- **What works.** On `ibm_kingston`, amplified sampling with a classical check saves model evaluations against random sampling when the circuit is short and feasible plans are rare. With relative-phase circuits this reaches five-move problems. In a controller whose circuits are short (horizon 3), device samples cut violations to about a third at the smallest budget, as predicted before the run.
- **What does not.** Long circuits (the horizon-5 controller, the standard five-move circuits) lose to random sampling. Where most plans are feasible, one iteration overshoots, and the adaptive sampler is needed to avoid paying in cost.
- **What stays open.** The accepted samples are slightly biased. Each configuration has been measured on one day. The horizon-3 controller is compared at equal horizon only, and classical sampling with a longer horizon still does better. There is no evidence of a computational advantage.
