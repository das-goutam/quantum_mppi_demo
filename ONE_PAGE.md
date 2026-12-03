# MPPI with a quantum sampler: everything on one page

**View:** [Folder pages](README.md) | **Everything on one page**

This page joins the overview, the explanations, the experiments, the hardware study and the questions and answers in reading order. The folder pages are the source, and this file is generated from them by `python docs/build_one_page.py`. The drawings of every circuit are in the [circuit catalogue](docs/circuits/README.md).

## Contents

1. [Overview and findings](#part-overview)
2. [How it works](#part-how-it-works)
3. [Worked example, gate by gate](#part-worked-example)
4. [Guide to the code](#part-code-guide)
5. [Experiments and results](#part-experiments)
6. [IBM hardware study](#part-hardware)
7. [Questions and answers](#part-faq)
8. [Stored results](#part-results)

---

<a id="part-overview"></a>

## MPPI with a quantum sampler

This experiment asks whether a quantum sampler can help a controller find plans that avoid obstacles. It combines **model predictive path integral (MPPI) control**, which chooses a move from cost-weighted candidate plans, with a quantum circuit that makes feasible plans more likely to be sampled.

### The example

A point moves one cell up or down in a corridor with moving obstacles. The controller plans five moves ahead, executes one move, and plans again. There are 32 possible five-move plans, so we can also calculate the exact control update for comparison.

![Illustration of sampling, trajectory checks, and control in the corridor](figures/demo.gif)

### What runs where

1. **Quantum circuit:** prepare candidate move sequences, evaluate their feasibility, and increase the probability of measuring a feasible sequence using amplitude amplification.
2. **Classical computer:** check each measured sequence against the model, discard infeasible plans, and give lower-cost plans more weight.
3. **Controller:** use the weighted estimate to choose one move, then repeat from the new state. If no plan is accepted, it follows a stored plan when one is available.

![One circuit run, stage by stage, for a three-move planning problem](figures/circuit_walkthrough.gif)

The animation follows one circuit run for a small planning problem with three moves and one feasible plan. The [worked example](#part-worked-example) explains every stage with its numbers.

We implemented the circuits in Qiskit and tested them in simulation and on IBM hardware. For the hardware controller experiment, samples were collected first and then used in a **classical replay**. The processor was not called at every control step.

### What we found

- In simulation, amplification reduced constraint violations at small sampling budgets.
- **IBM hardware, November 27.** Some small circuits needed fewer counted model evaluations per accepted plan. The standard five-step circuits did not. In controller replay with a five-step horizon, the hardware samples gave more constraint violations than classical sampling at the smallest tested budget (17.4% against 11.4%).
- **IBM hardware, December 1.** Circuits with cheaper relative-phase Toffoli gates saved model evaluations in 15 of 28 circuits (9 of 12 relative-phase, 5 of 12 reduced and 1 of 4 standard circuits). With a three-step horizon, whose circuits are much shorter, the hardware samples gave fewer constraint violations than classical sampling at every budget (14.8% against 42.6% for classical sampling with replacement at the smallest). Both results had been predicted, and the predictions committed, before the run.
- **IBM hardware, December 3, pre-registered repeat.** The horizon-3 controller pools were collected again, with the protocol and the pass criteria committed before the job ([pre-registration](prereg/E2_ibm_repeat.md)). The device was noisier (0.79% effective error per two-qubit gate against 0.61% for the same circuits on December 1). All registered hypotheses held: at six rollouts the device samples gave 15.6% violations (95% interval 12.5% to 19.1%), against 23.3% for classical sampling without replacement and 39.7% with replacement. The margin over sampling without replacement shrank, as the pre-registered sensitivity analysis predicted.

**Verdict.** On today's hardware, amplified sampling with a classical check helps where the circuits are short and feasible plans are rare. It loses where circuits are long or feasible plans are common. The December 1 controller result compares samplers at the same horizon: classical sampling with the longer horizon still had fewer violations. Accepted samples are close to uniform but measurably biased for some circuits, and only the horizon-3 controller result has been measured twice (December 1 and 3). Classical sampling without replacement, which never draws the same plan twice, is a stronger baseline than sampling with replacement and removes all violations at eight rollouts, where it enumerates all eight plans. These results do not establish a runtime advantage or guaranteed safety, and the example is small enough to solve exactly on a classical computer. [Detailed results and comparisons](#part-experiments).

### Try it

Use Python 3.10 or newer. No IBM account is needed for this simulation.

```bash
git clone https://github.com/das-goutam/quantum_mppi_demo.git
cd quantum_mppi_demo
python -m pip install -r requirements.txt
python examples/03_closed_loop.py
```

The script compares classical sampling with an ideal quantum-circuit simulation over an 18-step episode. It prints the proposed and accepted sample counts at each step and saves the trajectories in `figures/closed_loop.png` and `figures/episode_storyboard.png`. It also writes `results/closed_loop_episode.json`.

To read without installing anything, open the [tutorial notebook with saved outputs](tutorial.ipynb). It builds the sampler step by step in simulation and ends with the stored IBM hardware results.

### Further details

| To understand or run | Start here |
|---|---|
| The circuit and control update, step by step | [How it works](#part-how-it-works) |
| One circuit run followed gate by gate, with all numbers | [Worked example](#part-worked-example) |
| Short answers to common questions | [Questions and answers](#part-faq) |
| Drawings and measured results of every circuit | [Circuit catalogue](docs/circuits/README.md) |
| How the code is organised and how to change it | [Code guide](#part-code-guide) |
| Simulation examples, equations, and result tables | [Experiments](#part-experiments) |
| IBM measurements, replay, and device instructions | [Hardware experiments](#part-hardware) |
| Recorded outputs and data | [Results](#part-results) |

The earlier formulation is described in G. Das and T. Tanaka, [*Model Predictive Path Integral Control as a Quantum Query Problem*](https://arxiv.org/abs/2607.28851), IEEE Control Systems Letters, 2026. This implementation uses amplitude amplification to generate samples and computes the weighted update classically. See [CITATION.cff](CITATION.cff) for citation metadata.

---

<a id="part-how-it-works"></a>

## How it works

[Overview](#part-overview) · [Worked example](#part-worked-example) · [Questions and answers](#part-faq) · [Circuit catalogue](docs/circuits/README.md) · [Code guide](#part-code-guide) · [Tutorial notebook](tutorial.ipynb) · [Experiment results](#part-experiments) · [Hardware instructions](#part-hardware)

### 1. Plan five moves and execute one

A point moves up or down by one cell at each time step:

$$x_{t+1}=x_t+u_t,\qquad u_t\in\{-1,+1\}.$$

Here, $x_t$ is its position and $u_t$ is its move. Positions 0 and 7 are walls. Positions 1 through 6 are available unless blocked by a time-dependent obstacle. An episode lasts 18 steps.

At each step, the controller considers plans for the next $N=5$ moves. A *rollout* simulates one plan using the model. A plan is *feasible* if it avoids every wall and obstacle over that horizon. The controller applies one move and plans again from the new state.

### 2. Obtain feasible plans

Classical sampling draws plans uniformly. If the fraction of feasible plans is $p$, then $B$ independent proposals contain no feasible plan with probability $(1-p)^B$. At the initial state, five of 32 plans are feasible. Six classical proposals therefore have about a 36% chance of finding none.

The quantum circuit uses *amplitude amplification* to change the sampling probabilities. It evaluates the dynamics and constraints within the circuit. After measurement, the classical computer checks the returned plan again, because hardware noise can produce an infeasible result.

| Quantum circuit | Classical computer |
|---|---|
| Prepare possible move sequences | Check each measured plan against the model |
| Evaluate feasibility and amplify feasible sequences | Compute costs and weights for accepted plans |
| Measure one candidate plan | Calculate the control update and execute one move |

The quantum circuit does not compute the cost weights. Verification rejects infeasible plans, but noise can still change the relative frequencies of accepted plans and bias the update.

### 3. Encode the moves and position

Each move uses one bit, with 1 for up and 0 for down. Five move qubits represent the 32 possible plans. Hadamard gates prepare an equal superposition of these plans. Measuring immediately would return a uniformly random plan.

The standard circuit uses these registers:

| Register | Qubits for five steps | Purpose |
|---|---:|---|
| Moves `z` | 5 | One up-or-down choice per step |
| Position `y` | 2 | Store $\lfloor x/2\rfloor$ |
| Violation flags `f` | 5 | Record whether each predicted position is unsafe |

Two position qubits suffice because the parity of the position is known from the starting position and the number of moves. Only $\lfloor x/2\rfloor$ needs to be stored. The walls are flagged before a trajectory could wrap around the finite position register.

The standard circuit has $2N+2$ qubits. The reduced hardware circuits can use fewer flags by removing checks that are unnecessary for the particular planning case. See [standard and reduced circuits](#standard-and-reduced-circuits).

The one-cell move is a model choice. Changing its physical scale does not itself need more move qubits. More action choices or a finer position representation can require additional qubits and gates.

### 4. Amplify feasible plans

One Grover iteration performs four operations:

1. Run the reversible rollout and record constraint violations.
2. Change the sign of the amplitude of each plan whose flags are all zero.
3. Reverse the rollout to restore the position and flag registers.
4. Reflect the move amplitudes about their mean.

![Reversible rollout and constraint flags](figures/rollout_circuit.png)

The [worked example](#part-worked-example) follows these four operations gate by gate for a three-move problem and gives the amplitude of every plan after each of them.

On an ideal device, the probability of accepting a measurement after $k$ iterations is

$$q_k=\sin^2\!\left((2k+1)\arcsin\sqrt p\right).$$

At the initial state, one iteration raises this probability from 15.6% to 88.1%. A second iteration lowers it to 80.2%. More iterations are therefore not always better. Ideal amplification preserves equal probabilities among the feasible plans.

A *shot* is one circuit execution and measurement. It returns one candidate sequence. In the code, `depth` means the number of Grover iterations, not the number of sequential gate layers after compilation.

### 5. Check, weight, and apply a move

The classical computer rolls out every measured sequence and rejects infeasible ones. For accepted plans indexed by $i$, it computes

$$\widehat\nu=\frac{\sum_i w_i u_{i,0}}{\sum_i w_i},\qquad w_i=\exp(-S_i/\lambda).$$

Here, $u_{i,0}$ is the first move of plan $i$, $S_i$ is its cost, and $\lambda>0$ controls the preference for lower costs. The example uses stage cost $0.5|x-2|$ and $\lambda=1$.

The lattice controller executes the sign of $\widehat\nu$ and stores the cheapest accepted plan that starts with that move. If the estimate is zero, it uses the first move of the cheapest accepted plan. If no plan is accepted, it follows its stored plan. If no stored move remains, it chooses a random move.

The adaptive sampler first tries three classical proposals. If none is feasible, it uses the remaining budget for one-iteration quantum proposals. This can reduce the effect of amplification overshooting when feasible plans are common, but it does not guarantee an accepted sample.

### 6. Count the work and account for noise

A classical proposal costs one rollout evaluation. A quantum proposal with $k$ iterations is charged $2k+1$ evaluations, for the forward and inverse rollouts plus the classical check. Thus, one iteration must raise acceptance above $3p$ to reduce the expected rollout count per accepted plan.

This compares model queries, not elapsed time. Quantum gates, compilation, device access, and measurement also have costs.

The simulator applies depolarizing noise with parameter `eta` after each CNOT gate and `eta/10` after each single-qubit gate. It also flips each measured bit with probability `eta`. Exact uniformity of accepted samples holds under the stated global depolarizing model, but local gate noise and device errors can distort their distribution.

Longer horizons and additional amplification iterations require more operations. Accumulated errors can offset the increase in ideal acceptance even when enough qubits are available.

### 7. Distinguish simulation from hardware replay

The `examples/` scripts run quantum-circuit simulations on a classical computer. The IBM study ran circuits on a physical processor and stored the measurements for every planning case of the controller: 28 cases with a horizon of 5 moves on November 27, and 24 cases with a horizon of 3 moves on December 1. The controller then drew from the corresponding sample pools during classical replay. It did not call the processor at each control step.

The small task allows exact classical comparison. The experiments establish neither computational advantage nor continued safety. Verification certifies accepted model trajectories over the prediction horizon. It does not guarantee that a feasible plan will be available later, and a weighted mean of safe inputs need not be safe under general nonconvex constraints.

See [experiment results](#part-experiments) for the measured comparisons and [hardware experiments](#part-hardware) for compilation, sample collection, and replay details.

---

<a id="part-worked-example"></a>

## Worked example: one shot, gate by gate

[Overview](#part-overview) · [How it works](#part-how-it-works) · [Questions and answers](#part-faq) · [Circuit catalogue](docs/circuits/README.md) · [Code guide](#part-code-guide)

This page follows one planning problem through the whole circuit, with the numbers at every stage. It then shows how the measured plans become a control move. The problem is small enough that every amplitude can be written down.

- [The planning problem](#1-the-planning-problem)
- [The registers](#2-the-registers)
- [The circuit in motion](#3-the-circuit-in-motion)
- [Stage by stage](#4-stage-by-stage)
- [The same result from one angle](#5-the-same-result-from-one-angle)
- [From shots to a control move](#6-from-shots-to-a-control-move)
- [What the device returned](#7-what-the-device-returned)
- [Other problems](#8-other-problems)

### 1. The planning problem

The example is the problem N3M1 of the hardware scan. A point starts at position $x_0=2$ and plans $N=3$ moves. Each move is $+1$ or $-1$:

$$x_{t+1}=x_t+u_t,\qquad u_t\in\{-1,+1\}.$$

Positions 0 and 7 are walls. An obstacle blocks positions 1, 2 and 3 at the third step. A *plan* is a list of three moves. The *trajectory* of a plan is the list of positions that it visits. The two words describe the same object, and this repository uses them interchangeably. A plan is *feasible* if its trajectory never touches a wall or an obstacle.

There are $2^3=8$ plans. Exactly one is feasible.

| Plan | Positions $x_1,x_2,x_3$ | First violation | Feasible |
|:---:|:---:|---|:---:|
| $-\,-\,-$ | 1, 0, … | wall at step 2 | no |
| $-\,-\,+$ | 1, 0, … | wall at step 2 | no |
| $-\,+\,-$ | 1, 2, 1 | obstacle at step 3 | no |
| $-\,+\,+$ | 1, 2, 3 | obstacle at step 3 | no |
| $+\,-\,-$ | 3, 2, 1 | obstacle at step 3 | no |
| $+\,-\,+$ | 3, 2, 3 | obstacle at step 3 | no |
| $+\,+\,-$ | 3, 4, 3 | obstacle at step 3 | no |
| $+\,+\,+$ | 3, 4, 5 | none | **yes** |

A plan drawn at random is feasible with probability $p=M/2^N=1/8=0.125$, where $M$ is the number of feasible plans. The circuit below raises this probability to $0.781$ on an ideal device.

### 2. The registers

The reduced circuit of this problem uses seven qubits.

| Register | Qubits | Content |
|---|---|---|
| Moves $z_0,z_1,z_2$ | 3 | One move per qubit. $z_t=1$ means $+1$ and $z_t=0$ means $-1$. |
| Position $y_0,y_1$ | 2 | The number $y=\lfloor x/2\rfloor$ in binary. |
| Flags $f_0,f_1$ | 2 | $f_j=1$ records that the plan has reached a blocked position. |

Two position qubits are enough for eight positions. The start position and the number of moves fix whether the current position is even or odd, so the circuit only needs to store $\lfloor x/2\rfloor$. The start position $x_0=2$ gives $y=1$.

Only the move qubits are measured. The position and flag qubits are work space. They are filled during the rollout and emptied again before the measurement.

The complete circuit has five stages, separated by the grey bars in the drawing.

![Reduced circuit of the problem N3M1](docs/circuits/preview/N3M1_lean_k1.png)

### 3. The circuit in motion

![One shot of the amplified sampler for the problem N3M1](figures/circuit_walkthrough.gif)

Each frame shows the state after the highlighted gates have run.

- **Top.** The circuit. Dark gates have run, faded gates are still to come.
- **Left.** The corridor. A solid line shows how much of each plan the position register currently holds. A cross marks the step at which a plan becomes infeasible.
- **Right.** The amplitude of each of the eight plans. The numbers under the bars are the values of the position register $y$ and of the flags $f$ that belong to that plan.

All values come from an exact simulation of the circuit that the hardware study uses. The script `hardware/make_walkthrough.py` builds the animation and stops if its circuit or its final probabilities differ from the ones of the study. The single frames are in [`figures/walkthrough/`](figures/walkthrough).

### 4. Stage by stage

Write the state of the move qubits as $\sum_z a_z\lvert z\rangle$, with one amplitude $a_z$ per plan. The probability of measuring plan $z$ is $a_z^2$.

#### Start and Hadamard gates

An X gate on $y_0$ loads $y=1$. Hadamard gates on the three move qubits then create all plans at once,

$$\lvert\psi_0\rangle=\frac{1}{\sqrt 8}\sum_{z}\lvert z\rangle\,\lvert y=1\rangle\,\lvert f=00\rangle,\qquad a_z=\frac{1}{\sqrt 8}=0.354 .$$

A measurement at this point would return a uniformly random plan. This is what classical sampling does.

#### Rollout

The rollout applies the three moves to the position register, one after another. The gates of move $t$ are controlled by $z_{t-1}$, so every plan updates its own copy of $y$. Nothing is measured, and all eight plans are processed in the same pass.

After a move, a flag qubit is set if the new position is blocked.

- Move 1 cannot reach a blocked position, so it needs no flag.
- After move 2, flag $f_0$ is set for the two plans that are at position 0, which is a wall.
- After move 3, flag $f_1$ is set for the plans at positions 1 and 3, which the obstacle blocks.

<p align="center"><img src="figures/walkthrough/step_05.png" width="820" alt="State after the rollout"></p>

After the rollout, each plan carries its own flags.

| Plan | $-\,-\,-$ | $-\,-\,+$ | $-\,+\,-$ | $-\,+\,+$ | $+\,-\,-$ | $+\,-\,+$ | $+\,+\,-$ | $+\,+\,+$ |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| $f_0f_1$ | 10 | 11 | 01 | 01 | 01 | 01 | 01 | **00** |

A plan is feasible exactly when all its flags are 0. Once a flag is set, the later values of that plan no longer matter.

The amplitudes have not changed yet. The rollout only writes information into the work qubits.

#### Mark

The mark step multiplies the amplitude by $-1$ when all flags are 0. It is a controlled-Z gate on the flag qubits, surrounded by X gates. Only $+\,+\,+$ has both flags equal to 0, so

$$a_{+++}=-0.354,\qquad a_z=+0.354\ \text{ for the other seven plans}.$$

This is the only place where feasibility enters the amplitudes. The average amplitude is now

$$\bar a=\frac{7(0.354)-0.354}{8}=0.265 .$$

<p align="center"><img src="figures/walkthrough/step_06.png" width="820" alt="State after the mark step"></p>

A sign change alone has no effect on a measurement, since probabilities are squares of amplitudes. The next two stages turn the sign into a larger probability.

#### Uncompute

The rollout now runs backwards. The X, CNOT and Toffoli gates of this rollout are each their own inverse, so applying the same gates in reverse order undoes them. Move 3 is undone first, then move 2, then move 1. The flags return to 0 and the position register returns to $y=1$ for every plan.

<p align="center"><img src="figures/walkthrough/step_09.png" width="820" alt="State after the rollout has been undone"></p>

The mark step changed a sign and no bit value, so the reversed rollout finds the work qubits exactly as the forward rollout left them and can empty them. The minus sign stays on the move qubits,

$$\lvert\psi_2\rangle=\Big(\sum_z a_z\lvert z\rangle\Big)\,\lvert y=1\rangle\,\lvert f=00\rangle .$$

This step is necessary. The next stage lets the amplitudes of different plans interfere. Plans can only interfere if the work qubits hold the same value for all of them. If the flags still stored which plan is which, the reflection would have no effect on the probabilities.

#### Reflect

The last stage replaces every amplitude by its mirror image about the average,

$$a_z\ \longmapsto\ 2\bar a-a_z .$$

The circuit builds this from Hadamard gates on the move qubits, a sign flip of the state $z=000$, and Hadamard gates again. The result is

$$a_{+++}=2(0.265)-(-0.354)=0.884,\qquad a_z=2(0.265)-0.354=0.177\ \text{ for the others}.$$

The marked plan was below the average by a large amount, so the reflection moves it far above. The other plans were slightly above the average and move slightly below it.

<p align="center"><img src="figures/walkthrough/step_12.png" width="820" alt="State after the reflection"></p>

The circuit produces these amplitudes with an overall minus sign. A common sign of all amplitudes has no effect on any measurement, so the pictures drop it.

#### Measure

Measuring the move qubits returns one plan. The probabilities are the squares of the amplitudes,

$$\Pr(+\,+\,+)=0.884^2=0.781,\qquad \Pr(z)=0.177^2=0.031\ \text{ for each other plan}.$$

<p align="center"><img src="figures/walkthrough/step_13.png" width="820" alt="Measurement probabilities"></p>

One run of the circuit with one measurement is called a *shot*. A shot returns one plan. It returns the feasible plan with probability 0.781, against 0.125 for a random draw.

### 5. The same result from one angle

The stages mark, uncompute and reflect together form one *Grover iteration*. Its effect has a closed form. Define the angle $\theta$ by

$$\sin^2\theta=p=\frac{M}{2^N}.$$

After the Hadamard gates, the total amplitude on feasible plans is $\sin\theta$. Each Grover iteration rotates the state by $2\theta$. After $k$ iterations the probability of measuring a feasible plan is

$$q_k=\sin^2\big((2k+1)\,\theta\big).$$

For this example $\theta=\arcsin\sqrt{1/8}=0.361$ rad, and one iteration gives $q_1=\sin^2(1.084)=0.781$, the value found above. A second iteration would give $q_2=\sin^2(1.807)=0.945$.

The angle $\theta$ depends on $M$, the number of feasible plans. The circuit never uses $M$ or $\theta$. They are only needed to predict what the circuit will do. For the test problems, $M$ is found by listing all plans on a classical computer.

Too many iterations rotate the state past its best point. If feasible plans are common, even one iteration can lower the acceptance. The [questions and answers](#can-amplification-make-things-worse) give an example.

### 6. From shots to a control move

The controller needs several candidate plans, so it runs several shots. Each shot starts again from the beginning. Every measured plan then goes through three classical steps.

1. **Check.** A classical rollout tests the plan against the walls and obstacles. A plan that fails is discarded. Device noise can return an infeasible plan, and this check keeps such a plan from being used.
2. **Weight.** Each accepted plan $i$ gets the weight $w_i=\exp(-S_i/\lambda)$, where $S_i$ is its cost.
3. **Average.** The control update is the weighted average of the first moves,

$$\widehat\nu=\frac{\sum_i w_i\,u_{i,0}}{\sum_i w_i}.$$

The controller executes the sign of $\widehat\nu$ and plans again from the new position.

The example N3M1 has a single feasible plan, so its update is $\widehat\nu=+1$. A problem with several feasible plans shows the weighting. At the first step of the controller task, the point is at position 2 and plans five moves. Five of the 32 plans are feasible. The stage cost is $0.5\,\lvert x-2\rvert$ and $\lambda=1$.

| Plan | Positions | Cost $S$ | Weight $e^{-S}$ | First move |
|:---:|:---:|---:|---:|:---:|
| $+\,+\,+\,+\,-$ | 3, 4, 5, 6, 5 | 6.5 | 0.0015 | $+1$ |
| $+\,+\,+\,-\,+$ | 3, 4, 5, 4, 5 | 5.5 | 0.0041 | $+1$ |
| $+\,+\,-\,+\,+$ | 3, 4, 3, 4, 5 | 4.5 | 0.0111 | $+1$ |
| $+\,-\,+\,+\,+$ | 3, 2, 3, 4, 5 | 3.5 | 0.0302 | $+1$ |
| $-\,+\,+\,+\,+$ | 1, 2, 3, 4, 5 | 3.5 | 0.0302 | $-1$ |

With all five plans,

$$\widehat\nu=\frac{0.0015+0.0041+0.0111+0.0302-0.0302}{0.0771}=0.217,$$

so the executed move is $+1$. The controller rarely has all five. It uses the accepted plans among its shots, and the estimate varies from step to step.

The two tasks are separate. Amplification makes feasible plans more likely and treats all feasible plans alike. It has no preference for cheap plans. The preference for low cost comes only from the classical weights.

### 7. What the device returned

The ideal acceptance for N3M1 is 0.781. On `ibm_kingston` the reduced circuit returned the feasible plan in 43.1% of 12,000 shots in scan A and in 53.5% of 12,288 shots in scan B, which used error suppression, both on November 27. On December 1 it returned it in 56.6% of 12,000 shots, and the relative-phase version of the same circuit in 60.8%. Random sampling gives 12.5%. The gap to the ideal value comes from gate errors. The reduced circuit has 72 two-qubit gates after compilation for the device, and the relative-phase circuit 62.

The comparison with classical sampling counts rollouts. A shot with $k$ iterations is charged $2k+1$ rollouts. Each iteration contains a forward and a reversed rollout, and the measured plan needs one classical check. A shot with one iteration therefore costs 3. The *gain* is

$$\Gamma_k=\frac{\widehat q_k}{(2k+1)\,p},$$

where $\widehat q_k$ is the measured acceptance. For N3M1 in scan A, $\Gamma_1=0.431/(3\times 0.125)=1.15$. A budget of six rollouts buys six random plans with $6\times0.125=0.75$ feasible plans on average, or two shots with $2\times0.431=0.86$. With the relative-phase circuit of December 1 the gain is $0.608/0.375=1.62$, and two shots give $1.22$ feasible plans on average.

The [circuit catalogue](docs/circuits/README.md) lists these numbers for every circuit. Longer circuits lose more to noise. Most five-move circuits have a gain below 1, but the relative-phase circuits of C5 and N5M1 saved rollouts on December 1.

### 8. Other problems

The same animation can be built for any problem of the scan.

```bash
python hardware/make_walkthrough.py --problem N2M1
python hardware/make_walkthrough.py --problem C5 --frames
```

The five-move problem C5 has three feasible plans among 32. Its animation is [`figures/circuit_walkthrough_C5.gif`](figures/circuit_walkthrough_C5.gif). Drawings of all circuits are in the [circuit catalogue](docs/circuits/README.md).

---

<a id="part-code-guide"></a>

## Code guide

[Overview](#part-overview) · [How it works](#part-how-it-works) · [Worked example](#part-worked-example) · [Questions and answers](#part-faq) · [Circuit catalogue](docs/circuits/README.md) · [Experiments](#part-experiments)

This page explains how the code is organised, what each file does, and where every reported number comes from. Read [how it works](#part-how-it-works) first for the method.

- [The process in one picture](#the-process-in-one-picture)
- [A first session](#a-first-session)
- [The package `qmppi`](#the-package-qmppi)
- [The simulation examples](#the-simulation-examples)
- [The hardware study](#the-hardware-study)
- [Conventions](#conventions)
- [The stored hardware results](#the-stored-hardware-results)
- [Changing the experiment](#changing-the-experiment)
- [Tests](#tests)

### The process in one picture

One control step runs through the same five stages in every experiment. Only the source of the samples changes.

```mermaid
flowchart LR
    A["Planning problem<br/>position x, time t,<br/>blocked positions ahead"] --> B["Build the circuit<br/>prepare, rollout, mark,<br/>uncompute, reflect"]
    B --> C["Shots<br/>one measured plan each"]
    C --> D["Classical check<br/>discard infeasible plans"]
    D --> E["MPPI update<br/>cost weights, weighted<br/>average of first moves"]
    E --> F["Execute one move"]
    F --> A
```

| Stage | Code | Runs on |
|---|---|---|
| Planning problem | `PlanningProblem` in `qmppi/corridor.py` | classical computer |
| Build the circuit | `sampler_circuit` in `qmppi/circuits.py`, `lean_circuit` in `hardware/run_study.py` | classical computer |
| Shots | `QuantumSampler` in `qmppi/samplers.py` (simulator), `hardware/run_study.py` (IBM device) | simulator or device |
| Classical check and MPPI update | `mppi_update` in `qmppi/mppi.py` | classical computer |
| Closed loop | `run_episode` in `qmppi/mppi.py` | classical computer |

The samples come from one of three sources.

| Source | Where | Used for |
|---|---|---|
| Uniform random plans | `ClassicalSampler` | the classical baseline |
| Simulated circuit, ideal or with gate noise | `QuantumSampler` | the examples in `examples/` |
| Stored shots of the IBM device | `PoolSampler` in `hardware/run_study.py` | the controller replay |

### A first session

The following lines run one control step and one episode with an ideal simulated circuit. Run them from the repository root.

```python
import numpy as np
from qmppi import CorridorTask, PlanningProblem, QuantumSampler, sampler_circuit, mppi_update, run_episode

task = CorridorTask()                         # 18 steps, horizon 5, moving obstacles
problem = PlanningProblem(task, x=2, t=0)     # the planning problem at the first step
print(problem.n_feasible, "of", problem.n_codewords, "plans are feasible")

circuit = sampler_circuit(problem, depth=1)   # one Grover iteration
print(circuit.num_qubits, "qubits")

rng = np.random.default_rng(0)
sampler = QuantumSampler(depth=1, eta=0.0)    # ideal simulation
plans, rollouts_used = sampler.propose(problem, budget=12, rng=rng)
update = mppi_update(problem, plans)          # classical check, weights, average
print(len(plans), "shots,", update.n_accepted, "accepted, nu_hat = %.3f, move %+d" % (update.nu_hat, update.move))
print("exact update %.3f" % problem.exact_update())

episode = run_episode(task, sampler, budget=12, rng=rng)
print("violation" if episode["failed"] else "no violation", episode["trajectory"])
```

Output:

```
5 of 32 plans are feasible
12 qubits
4 shots, 3 accepted, nu_hat = 1.000, move +1
exact update 0.217
no violation [2, 1, 2, 3, 4, 5, 4, 3, 2, 1, 2, 3, 2, 3, 4, 5, 4, 3, 4]
```

A budget of 12 rollouts buys four shots, since a shot with one iteration costs three. Three of the four measured plans passed the classical check. The estimate from three plans differs from the exact update 0.217, but its sign and therefore the executed move agree.

### The package `qmppi`

| File | Main objects | Purpose |
|---|---|---|
| `corridor.py` | `CorridorTask` | The task: episode length, horizon $N$, start position, obstacles by time, stage cost, temperature $\lambda$. |
| | `PlanningProblem(task, x, t)` | The problem that the controller sees at position `x` and time `t`. `safe[s]` is the set of allowed positions at planning step `s + 1`. |
| | `PlanningProblem.rollout(codeword)` | The classical rollout of one plan. It returns feasibility, cost, moves and positions. This is the classical check. |
| | `feasible_mask`, `n_feasible`, `feasible_mass`, `exact_update()` | Exact quantities by listing all $2^N$ plans. Used for comparison only. |
| `circuits.py` | `rollout_circuit` | The reversible rollout. It maps moves and start position to the final position and one flag per step. |
| | `preparation_circuit`, `oracle_circuit`, `reflection_circuit` | The parts of one shot. The oracle is rollout, sign flip when all flags are 0, and reversed rollout. |
| | `sampler_circuit(problem, depth)` | The complete standard circuit with `depth` Grover iterations and the measurement. |
| `samplers.py` | `ClassicalSampler` | Uniform random plans, one rollout each. |
| | `QuantumSampler(depth, eta)` | Shots of the standard circuit on the Qiskit Aer simulator. `eta` is the gate-noise parameter, 0 for an ideal device. A shot is charged `2 * depth + 1` rollouts. |
| | `AdaptiveSampler(quantum, pilot=3)` | Three classical plans first. Circuit shots only if none of them is feasible. |
| `mppi.py` | `mppi_update(problem, codewords)` | Checks the plans, computes the weights and the update $\widehat\nu$, and picks the move. Returns `None` if no plan is feasible. |
| | `run_episode(task, sampler, budget, rng)` | One closed-loop episode with a fixed rollout budget per step, including the fallback to a stored plan or a random move. |
| `plotting.py` | | Helpers for the figures. |

Every sampler has the same interface, `propose(problem, budget, rng)`. It returns the proposed plans and the number of rollouts that they are charged. The controller does not know which sampler it is using.

### The simulation examples

Each script in `examples/` is one experiment. It prints its result, writes a JSON file to `results/` and saves figures to `figures/`. `python run_all.py` runs all five.

| Script | Question | Output |
|---|---|---|
| `01_show_circuit.py` | What does the circuit of one planning problem look like? | qubits, gate counts, a text drawing |
| `02_single_update.py` | Does the circuit follow the formula $q_k=\sin^2((2k+1)\theta)$? How good is one update? | acceptance for $k=0,1,2$, shot counts, update error |
| `03_closed_loop.py` | What happens in one 18-step episode? | step-by-step log, trajectory figures |
| `04_benchmark.py` | How often does each sampler violate a constraint at equal budget? | violation rates for six samplers and five budgets |
| `05_noise_study.py` | How much gate noise can the gain tolerate? | acceptance and gain against the noise parameter |

### The hardware study

All files are in `hardware/`. The stored measurements are in `results/hardware/`.

| File | Purpose | Needs an IBM account |
|---|---|---|
| `run_study.py` | Builds the reduced circuits, compiles them, submits the jobs, analyses the counts and replays the controller. | only to submit |
| `draw_circuits.py` | Draws every circuit and writes the [circuit catalogue](docs/circuits/README.md). | no |
| `make_walkthrough.py` | Builds the animation of one shot used in the [worked example](#part-worked-example). | no |
| `make_figure.py` | Combines the stored analyses into `figures/hardware.png` (November 27) and `figures/hardware_dec1.png` (December 1). | no |
| `build_one_page.py` (in `docs/`) | Joins the folder pages into `ONE_PAGE.md` and checks that it is up to date (`--check`). Run it after changing any page. | no |
| `predict.py` | Compiles the circuits of the next run and writes predictions of their results before the run. | only to compile for the real device |
| `compare_prediction.py` | Compares a prediction file with the results that followed it. | no |
| `run_ibm.py` | The pilot run of two standard circuits, and `--save-account` to store the API key outside the repository. | yes |

`run_study.py` is one file with these parts, in the order in which they appear.

| Part | Functions | What it does |
|---|---|---|
| Planning problems | `SCAN`, `scan_problem`, `spec_of`, `problem_from_spec` | The ten problems of the scan. A *spec* is a start position and the allowed positions per step. It identifies a problem and its circuit. |
| Reduced circuits | `flag_sets`, `lean_rollout_steps`, `lean_circuit`, `logical_circuit` | Which flags are needed, the rollout move by move, and the full circuit. `logical_circuit(problem, k, variant)` returns the circuit for `full`, `lean` or `leanrp`. |
| Exactness checks | `ideal_distribution`, `ideal_error`, `state_error` | Compare a circuit with the ideal output distribution and with the ideal final state on a simulator. |
| Compilation | `compile_circuits`, `add_mask_parameters`, `complementary_masks` | Compile for the device with eight seeds, keep the version with the fewest two-qubit gates, and add the readout masks. |
| Experiment plans | `scan_plan`, `loop_plan`, `reachable_problems` | The list of circuits, masks and shots of each job. `reachable_problems` lists the planning problems that the controller can meet. |
| Samplers for the replay | `PoolSampler`, `ModelSampler`, `ClassicalSampler`, `AdaptiveSampler`, `closed_loop_runs` | The replay of the controller with stored device shots, with a noise model, and with classical sampling. |
| Running | `execute`, `cmd_scan`, `cmd_loop`, `cmd_collect`, `cmd_usage` | Estimate the processor time, ask for confirmation, submit, and save the counts. |
| Analysis | `histogram`, `summarise`, `uniformity`, `fit_decay`, `analyse`, `analyse_loop`, `cmd_report` | Acceptance, gain, uniformity of the accepted plans, the fitted error per gate, and the replay table. |

The hardware experiment has five steps.

1. **Predict (optional, done for December 1).** `predict.py` compiles the circuits of the next run and writes the expected results to `results/hardware/prediction_*.json`. Commit this file before submitting.
2. **Plan.** `scan_plan` or `loop_plan` lists the circuits. For the controller, a trial run with `ModelSampler` counts how many shots each circuit needs.
3. **Compile and submit.** Each circuit is checked on an ideal simulator, compiled for the device, and sent with its batches. One job holds all circuits of one experiment.
4. **Collect.** The counts of every batch are saved to `results/hardware/` together with the plan.
5. **Analyse.** `report` recomputes every number from the stored counts. For the controller it also runs the replay. This step needs no IBM account.

The commands are listed in the [hardware instructions](#part-hardware).

### Conventions

| Topic | Convention |
|---|---|
| Plan as a number | A plan is stored as an integer, the *codeword*. Bit $t$ of the integer is the move at step $t$, 1 for $+1$ and 0 for $-1$. Qiskit returns the same integer when move qubit $z_t$ is measured into classical bit $t$. |
| Position register | $y=\lfloor x/2\rfloor$ in two qubits. The parity of $x$ follows from the start position and the step. |
| `depth` and $k$ | Both mean the number of Grover iterations. Neither is the depth of the compiled circuit. |
| Circuit names | `full` is the standard circuit, `lean` the reduced circuit, `leanrp` the reduced circuit with relative-phase Toffoli gates. |
| Cost unit | One classical rollout of one plan. A shot with $k$ iterations is charged $2k+1$. |
| Acceptance | The fraction of shots whose plan passes the classical check. |
| Gain | $\widehat q_k/((2k+1)p)$. Above 1 means fewer rollouts per accepted plan than classical sampling. |
| Batch | One submission of one circuit with one readout mask. The code calls it a row. |

### The stored hardware results

Each file `scan_*.json` and `loop_*.json` in `results/hardware/` holds one job.

| Key | Content |
|---|---|
| `kind`, `backend`, `submitted`, `job_id` | Which experiment, which device, when, and the IBM job. |
| `suppress` | `true` if dynamical decoupling and gate twirling were on. This is scan B. |
| `plan` | One entry per circuit: `name`, `spec`, `k`, `variant`, the `masks` and `shots` of its batches, and the compiled size (`two_qubit_gates`, `depth`, `qubits`). |
| `counts` | The measured counts. One list per circuit with one dictionary per batch, from bit string to number of shots. These are the raw data. |
| `analysis.rows` | One row per circuit and per group of batches (`all`, `plain`, `twirl`): `accept`, `gain`, `accept_ideal`, the fitted acceptance parameter `r`, the uniformity test, and the estimated update. |
| `analysis.decay` | The fit of the acceptance parameter against the number of two-qubit gates. `eps` is the effective error per gate. |
| `analysis.loop.runs` | Controller replay only. One row per sampler and budget with the violation rate `fail` and its standard error. |

Controller files also hold `horizon` and `variant`. A file without them is from the horizon-5 run with reduced circuits.

The files `job_*.json` record what was submitted. A test recomputes `analysis` from `counts` and compares it with the stored values.

Each file `prediction_*.json` holds the predictions written before a run: `created` (time), `commit`, `eps` (the error per two-qubit gate of each noise fit used), `scan.rows` (predicted acceptance and gain per circuit) and `loop.runs` (predicted violation rate and cost per sampler and budget).

### Changing the experiment

| To change | Edit or pass |
|---|---|
| Obstacles, horizon, start, cost, temperature | the arguments of `CorridorTask(...)` |
| Number of Grover iterations in simulation | `QuantumSampler(depth=...)` |
| Simulated gate noise | `QuantumSampler(eta=...)` |
| Rollout budget per step | `run_episode(..., budget=...)` |
| A new problem for the hardware scan | add a line to `SCAN` in `hardware/run_study.py` with a name, the horizon, the start position, the blocked positions by step, the circuits and the values of $k$ |
| Circuit of the hardware runs | `scan --variant lean`, `leanrp` or `both`, and `loop --variant` |
| Horizon of the hardware controller | `loop --horizon 2` to `5` |

After a change to a circuit, run the tests. They compare every circuit with the classical model.

The corridor model is fixed in two places. `PlanningProblem.rollout` is the classical model, and `rollout_circuit` together with `lean_rollout_steps` is the same model as gates. A different system needs a new version of both, and a test that they agree. The amplification, the samplers and the MPPI update do not depend on the model.

### Tests

`python -m pytest` runs all tests in about ten seconds. No IBM account is needed.

| File | What is checked |
|---|---|
| `tests/test_qmppi.py` | The rollout circuit agrees with the classical rollout for every plan. The circuit output follows the ideal formula. Only verified plans enter the update. The estimate converges to the exact update. |
| `tests/test_hardware.py` | Every reduced and relative-phase circuit gives the ideal distribution and the ideal final state, for the scan and for every planning problem of the controller. The stored analysis follows from the raw counts. The shot totals and the headline results match the documentation. The drawings and the animation show the circuits of the study. |

---

<a id="part-experiments"></a>

## Experiments and results

[Overview](#part-overview) · [Method](#part-how-it-works) · [Worked example](#part-worked-example) · [Questions and answers](#part-faq) · [Circuit catalogue](docs/circuits/README.md) · [Code guide](#part-code-guide) · [Hardware instructions](#part-hardware)

This page keeps the detailed simulation and hardware comparisons together. Start with the [overview](#part-overview) for the task and a single example to run.

- [Summary of findings](#summary-of-findings)
- [Run the simulation examples](#run-the-simulation-examples)
- [Simulation experiments](#simulation-experiments)
- [IBM Quantum experiments](#ibm-quantum-experiments)
- [Scope and limitations](#scope-and-limitations)
- [Repository contents](#repository-contents)

### Summary of findings

| Question | Answer from the experiments |
|---|---|
| Does the circuit do what the formula says? | Yes. The simulated circuits match $q_k=\sin^2((2k+1)\theta)$ exactly, and every hardware circuit is checked against the ideal output before it is submitted. |
| Does amplification help the controller in simulation? | Yes, at small budgets and small gate noise. With a noise parameter of 0.001, violations at six rollouts per step fall from 12.3% to 0.3%. |
| Does the real device save rollouts? | For short circuits. On November 27, four circuits of up to three moves did. On December 1, with relative-phase circuits, 15 of 28 circuits did (9 of 12 relative-phase, 5 of 12 reduced, 1 of 4 standard), including the five-move problems C5 and N5M1, which had already passed 1 on November 27. Problems where most plans are feasible did not. |
| Does the real device help the controller? | It depends on the circuit size. At horizon 5 (November 27, 135 to 217 two-qubit gates), device samples gave more violations than classical sampling. At horizon 3 (December 1, 10 to 62 gates), they gave fewer at every budget, 14.8% against 42.6% at six rollouts. |
| Can the device results be predicted? | Largely. Predictions written before the December 1 run from the November 27 noise fit matched the gains within 0.05 on average and the controller rates within two standard errors. |
| Are the accepted samples uniform? | Close, but not exactly. Uniformity is rejected for several circuits, and one update is measurably biased. |
| Is there a quantum advantage? | No. All problems are solved exactly on a classical computer, the comparisons count model evaluations and not time, and classical sampling with a longer horizon still does better than the device with a shorter one. |

### Run the simulation examples

After installing the root `requirements.txt`, run these commands from the repository root. No IBM account is needed. The recorded environment uses Qiskit 2.6.2 and Qiskit Aer 0.18.4.

```bash
python examples/01_show_circuit.py
python examples/02_single_update.py
python examples/03_closed_loop.py
python examples/04_benchmark.py --quick
python examples/05_noise_study.py
python -m pytest
```

Run the benchmark without `--quick` for the full experiment. `python run_all.py` regenerates the simulation results and figures. These scripts write to `results/` and `figures/`, so run them in a separate checkout if you want to retain the archived outputs. Execution time depends on the computer and simulator settings.

### Simulation experiments

#### 1. Circuit construction

`examples/01_show_circuit.py` builds the first planning problem, with five moves and 32 possible input sequences.

| Register | Qubits | Representation |
|---|---:|---|
| Sequence `z` | 5 | One bit per move, with 1 for up and 0 for down |
| Position `y` | 2 | Position stored as $\lfloor x/2\rfloor$ |
| Violation flags `f` | 5 | One flag per prediction step |

The reversible rollout records constraint violations. A sequence is feasible when all flags are zero. The circuit then reverses the rollout to clear the work registers before completing the amplification step.

<p align="center"><img src="figures/rollout_circuit.png" width="900" alt="Reversible rollout and constraint flags"></p>

In the reported simulator compilation, a one-iteration circuit has 160 CNOT gates and 222 single-qubit gates. Hardware compilation produces different counts because it uses the processor's native gates and connectivity.

The code parameter `depth` denotes the number of Grover iterations. It is distinct from the compiled circuit depth, which counts sequential gate layers.

#### 2. Sampling and the control update

`examples/02_single_update.py` compares the circuit with the ideal amplification formula and estimates one control update from measured samples.

At the initial state, five of the 32 sequences are feasible. If $p$ is the feasible fraction and $k$ is the number of Grover iterations, the ideal acceptance probability is

$$
q_k=\sin^2\!\left((2k+1)\arcsin\sqrt{p}\right).
$$

| Grover iterations $k$ | Ideal formula | Circuit statevector |
|---:|---:|---:|
| 0 | 0.156250 | 0.156250 |
| 1 | 0.881348 | 0.881348 |
| 2 | 0.802040 | 0.802040 |

One iteration raises acceptance from 15.6% to 88.1%. A second iteration reduces it for this instance.

<p align="center"><img src="figures/amplification.png" width="900" alt="Simulated amplitudes of the 32 candidate sequences"></p>

The following results use 2,000 shots per setting. A shot is one circuit execution and measurement.

| Simulator setting | Accepted fraction | Counts on the five feasible sequences |
|---|---:|---|
| Ideal | 0.877 | 349, 367, 331, 363, 344 |
| Gate-noise parameter 0.001 | 0.758 | 290, 311, 323, 315, 277 |
| Gate-noise parameter 0.005 | 0.469 | 182, 197, 202, 183, 173 |

<p align="center"><img src="figures/shots.png" width="640" alt="Accepted sequence counts under ideal and noisy simulation"></p>

Ideal amplification preserves uniform sampling among feasible sequences. The simulated noisy counts are close to uniform, but finite samples do not establish exact uniformity. The theoretical uniformity result assumes global depolarizing noise. Local gate noise and hardware errors can change the relative frequencies of accepted sequences.

#### 3. Receding-horizon control

`examples/03_closed_loop.py` runs an 18-step episode with a five-step prediction horizon. At each step, it samples candidate sequences, verifies them, computes the update, and applies one move.

The printed output records the feasible fraction `p`, proposed and accepted sample counts, the estimated update `nu_hat`, the exact update `nu_exact`, and whether the move came from new samples or a stored plan.

<p align="center"><img src="figures/episode_storyboard.png" width="900" alt="Six planning steps from a simulated control episode"></p>

When feasible sequences are common, a fixed Grover iteration can reduce acceptance. This occurs near the end of the example episode, where the controller sometimes relies on its stored plan. The adaptive sampler reduces this effect by trying classical proposals first, but it does not eliminate the possibility of an empty sample set.

#### 4. Closed-loop benchmark

`examples/04_benchmark.py` compares constraint violations at equal rollout budgets. A classical proposal costs one rollout. A quantum proposal with $k$ iterations is charged $2k+1$ rollout evaluations, accounting for the forward and inverse quantum rollouts and the classical verification. This accounting compares model queries, not elapsed runtime or elementary gate operations.

The table gives the percentage of episodes with at least one constraint violation. Each entry uses 300 episodes from [`results/benchmark.json`](results/benchmark.json).

| Sampler | 6 rollouts | 9 rollouts | 12 rollouts | 18 rollouts | 24 rollouts |
|---|---:|---:|---:|---:|---:|
| Classical | 12.3 | 4.3 | 3.3 | 0.3 | 0.0 |
| Quantum, ideal | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Quantum, noise parameter 0.001 | 0.3 | 0.0 | 0.0 | 0.0 | 0.0 |
| Quantum, noise parameter 0.005 | 7.0 | 2.0 | 0.7 | 0.3 | 0.0 |
| Adaptive, ideal | 1.3 | 0.0 | 0.0 | 0.0 | 0.0 |
| Adaptive, noise parameter 0.001 | 3.3 | 0.0 | 0.0 | 0.0 | 0.0 |

<p align="center"><img src="figures/benchmark.png" width="860" alt="Constraint violations and control costs across rollout budgets"></p>

At six rollouts per step, the one-iteration sampler reduces the observed violation rate from 12.3% to 0.3% at noise parameter 0.001. The standard error of the classical rate is about 1.9 percentage points. At 24 rollouts, no violations were observed for any sampler. Zero observed violations do not imply zero failure probability.

Fewer violations do not necessarily imply a lower trajectory cost. At 24 rollouts, the ideal one-iteration sampler has mean cost 12.5, compared with 11.4 for classical sampling and 11.4 for the ideal adaptive sampler, rounded to one decimal place.

#### 5. Noise and rollout cost

`examples/05_noise_study.py` measures acceptance and rollout cost for the initial planning problem, using 3,000 shots per setting.

The simulation applies depolarizing noise with parameter `eta` after each CNOT gate and `eta/10` after each single-qubit gate. Each measured bit is also flipped with probability `eta`. These parameters specify the simulation model, rather than measured device error rates.

<p align="center"><img src="figures/noise_study.png" width="860" alt="Acceptance and rollout-count gain as simulated noise increases"></p>

| Noise parameter | Acceptance, $k=1$ | Gain, $k=1$ | Acceptance, $k=2$ | Gain, $k=2$ |
|---:|---:|---:|---:|---:|
| 0 | 0.876 | 1.87 | 0.808 | 1.03 |
| 0.0005 | 0.816 | 1.74 | 0.741 | 0.95 |
| 0.001 | 0.759 | 1.62 | 0.664 | 0.85 |
| 0.002 | 0.669 | 1.43 | 0.561 | 0.72 |
| 0.005 | 0.474 | 1.01 | 0.363 | 0.47 |
| 0.01 | 0.294 | 0.63 | 0.226 | 0.29 |

Rollout-count gain is the classical expected cost per accepted sequence divided by the quantum expected cost. Its estimate is $\widehat q_k/[(2k+1)p]$, where $\widehat q_k$ is the measured accepted fraction. A value above one indicates fewer counted rollouts per accepted sequence.

The one-iteration estimate is close to break-even at noise parameter 0.005 and below one at 0.01. Two iterations give lower gain than one at every tested noise level. These comparisons apply to this problem and noise model.

### IBM Quantum experiments

Five jobs on `ibm_kingston` in two sessions contain 978,968 shots: three circuit scans and two collections of controller samples. The scan circuits use 5 to 12 qubits. Scripts and instructions are in [`hardware/`](#part-hardware), and raw counts are in [`results/hardware/`](results/hardware/).

| Session | Jobs | What was new |
|---|---|---|
| November 27 | scans A and B, controller pools at horizon 5 | first device study with the standard and reduced circuits |
| December 1 | scan C, controller pools at horizon 3 | relative-phase circuits, a shorter planning horizon, and predictions committed before the run |

#### November 27

![Circuit measurements and controller replay of November 27](figures/hardware.png)

| Measurement | Result |
|---|---|
| Small-circuit rollout gain | Four circuits exceed unit gain by more than three nominal standard errors in both scans. Their measured gains range from 1.02 to 1.43. |
| Standard five-step circuits | Gains are 0.60 and 0.75 in scan A, and 0.56 and 0.59 in scan B. The circuits use 309 and 327 two-qubit gates. |
| Accepted distributions | The largest empirical total variation distance from uniform is 0.036. Small deviations can still be statistically significant. |
| Controller replay at six rollouts per step | The one-iteration hardware sampler has 17.4% violations, compared with 11.4% for classical sampling, over 500 episodes per entry. |

The largest empirical distance among the feasible controller circuits is 0.107. The 0.036 value above applies to the two circuit scans.

Total variation distance measures the difference between probability distributions. The reported value is computed from the accepted-sample histogram, so it is an empirical estimate. The nominal standard errors used for circuit gains do not correct for testing multiple circuits.

#### December 1

The second session tested two changes that the first one suggested. The relative-phase circuits need fewer two-qubit gates, and a planning horizon of 3 moves gives circuits of 10 to 62 two-qubit gates instead of 135 to 217.

![Circuit measurements and controller replay of December 1](figures/hardware_dec1.png)

**Predictions before the run.** `hardware/predict.py` compiled the circuits of both jobs and predicted their results with the noise model fitted on November 27. A circuit with $G$ two-qubit gates returns the ideal output with probability $r=e^{-\varepsilon G}$ and a uniformly random plan otherwise, with $\varepsilon=0.0060$ from scan A. The prediction file was committed before the jobs were submitted, and the device ran the same compiled circuits.

| Measurement | Result |
|---|---|
| Relative-phase against reduced circuits, same job | Higher gain in 11 of 12 problems, unchanged in one. For example N4M1 1.34 → 1.78, N4M2 1.22 → 1.50, C5 1.02 → 1.16, N5M1 1.02 → 1.28. |
| Circuits with gain above 1 by more than three standard errors | 15 of 28 (9 of 12 relative-phase, 5 of 12 reduced, 1 of 4 standard). The 16 circuits of the November scans gave 6 of 16 here, against 8 of 16 in scan A and 4 of 16 in scan B, so the higher count comes from the relative-phase circuits. |
| Prediction of the gain | Mean absolute error 0.05 for the 24 one-iteration circuits and 0.08 for all 28. Same side of 1 for 27 of 28. Two-iteration circuits did better than predicted. |
| Error per two-qubit gate fitted to the scan | 0.55% as an effective decay parameter (chi-squared about 1685 for 27 degrees of freedom, so only an approximate description), against 0.60% and 0.70% on November 27. |
| Accepted distributions | Uniformity rejected for 10 of 15 circuits. Largest distance from uniform 0.061. The update of A5 is biased by about 0.065 with a standard error of 0.018. |
| Controller replay at horizon 3, six rollouts per step | 14.8% violations with one iteration and 19.8% with the adaptive sampler, against 42.6% for classical sampling. Predicted: 16.2% and 23.6%. |

Violations of the horizon-3 controller over 500 replayed episodes, in percent:

| Budget $B$ | Classical | Device, $k=1$ | Device, adaptive | Predicted, $k=1$ | Predicted, adaptive |
|---:|---:|---:|---:|---:|---:|
| 6 | 42.6 | 14.8 | 19.8 | 16.2 | 23.6 |
| 9 | 25.6 | 4.4 | 7.6 | 6.8 | 10.0 |
| 12 | 21.0 | 1.8 | 3.8 | 2.8 | 4.0 |
| 18 | 6.0 | 0.2 | 0.2 | 0.4 | 1.2 |
| 24 | 3.0 | 0.0 | 0.0 | 0.0 | 0.0 |

The one-iteration sampler pays for its lower violation rate with cost. Its episodes without a violation cost 14.7 at six rollouts against 11.7 for classical sampling, because it overshoots where most plans are feasible and then follows stored plans. The adaptive sampler costs 11.5, the same as classical sampling.

The improvement comes from a few planning problems. At position 2 at time 2 and at position 5 at time 7, only one of eight plans gets out of the way of the next obstacle in time. Six random plans miss it with probability $0.875^6=0.45$. The device circuits of these two problems returned the feasible plan in 62% of the shots. The [hardware page](#december-1-relative-phase-circuits-and-a-shorter-horizon) gives the details.

These results compare samplers at the same horizon and budget. Classical sampling with horizon 5 had 11.4% violations at six rollouts on November 27, fewer than the device with horizon 3. The horizon-3 pools were collected again on December 3 under a pre-registered protocol, described on the [hardware page](#december-3-pre-registered-repeat-of-the-horizon-3-pools). The other configurations have been measured on one day.

#### Controller replay procedure

1. Construct and compile circuits for the distinct planning problems of the task. With horizon 5 the controller can reach 38 pairs of state and time, and pairs with the same constraints ahead share one of 28 problems. With horizon 3 the 38 pairs share 24 problems.
2. Measure the circuits on the processor and store a separate sample pool for each problem.
3. Run the 18-step controller classically, drawing from the pool for the current planning problem.
4. Verify each sequence and compute the control update from accepted samples.

At horizon 5, 24 of the 28 planning problems have feasible plans, and their reduced circuits use 154 to 217 two-qubit gates. At horizon 3, 20 of 24 have feasible plans, and their relative-phase circuits use 11 to 62. Each stored shot is used at most once within a sampler–budget entry. Pools are reset across entries, so the comparisons reuse hardware data. Replay episode counts do not represent additional independent hardware measurements. Uncertainty conditional on the stored pools does not include uncertainty from collecting new hardware samples.

The processor is not queried during the controller replay. The experiment therefore evaluates control decisions based on stored device samples, without measuring live controller latency. At horizon 5, hardware samples perform worse than classical sampling at the smallest budget. At horizon 3, they perform better at every budget.

The counts can be analysed without an IBM account. The `report` command recomputes the analysis, rewrites the selected JSON files, and regenerates their figures. Run it on copies to preserve the committed results used in the papers:

```bash
report_dir=$(mktemp -d)
cp results/hardware/scan_*.json results/hardware/loop_*.json "$report_dir/"
python hardware/run_study.py report "$report_dir"/*.json
```

The recomputed files and figures are saved in the temporary directory. The analysis uses fixed random seeds, so repeated runs with the same inputs, code, and numerical environment should be reproducible. Resampling-based statistics can differ from the archived values when the code or environment changes.

### Scope and limitations

The examples demonstrate circuit construction, feasibility amplification, classical verification, and the resulting control update. The reported gains concern rollout counts. Quantum gate cost, compilation, device access, and execution time must also be considered when assessing computational performance.

The corridor is small enough to solve exactly by enumeration through `PlanningProblem.exact_update`. These experiments do not establish an advantage over the best classical solution method.

Verification applies to the stated model and prediction horizon. The controller has no recursive-feasibility guarantee, and the experiments measure how often constraint violations occur. With horizon 3 most violations happen this way: a plan that was safe over three moves leads to a position from which no plan is safe. Noise can also bias the accepted distribution and the weighted update even when every accepted trajectory is feasible.

The horizon-3 result is a comparison at equal horizon and budget, not against the best classical controller. It has been measured on two days, and the other hardware configurations on one.

### Repository contents

| Path | Contents |
|---|---|
| `tutorial.ipynb` | Tutorial with saved outputs: the sampler step by step in simulation, then the stored hardware results |
| `docs/how_it_works.md` | Derivation and implementation details |
| `docs/worked_example.md` | One circuit run followed gate by gate, with all numbers |
| `docs/faq.md` | Questions and answers |
| `docs/code_guide.md` | Organisation of the code, stored data, and how to change the experiment |
| `docs/circuits/` | Drawings of every circuit and a table of their measured results |
| `qmppi/corridor.py` | Task, classical rollout, and exact update |
| `qmppi/circuits.py` | Reversible rollout, phase oracle, and amplification circuit |
| `qmppi/samplers.py` | Classical, quantum, and adaptive samplers |
| `qmppi/mppi.py` | Weighted update and receding-horizon controller |
| `qmppi/plotting.py` | Plotting functions |
| `examples/` | Five simulation experiments |
| `results/` | Stored simulation results and hardware counts |
| `figures/` | Figures and animations |
| `hardware/` | IBM experiment and analysis scripts |
| `tests/` | Circuit checks against the classical model |
| `video/` | Demonstration video and rendering script |
| `run_all.py` | Simulation and figure generation |

`QuantumSampler(depth=..., eta=...)` sets the number of Grover iterations and the simulation noise parameter. `CorridorTask(...)` sets the obstacles, prediction horizon, cost, and temperature. Simulator shots are generated in batches and retained for later use, with each shot consumed at most once within a run.

---

<a id="part-hardware"></a>

## Experiments on IBM Quantum hardware

[Overview](#part-overview) · [Method](#part-how-it-works) · [Worked example](#part-worked-example) · [Questions and answers](#part-faq) · [Circuit catalogue](docs/circuits/README.md) · [Code guide](#part-code-guide) · [All experiment results](#part-experiments)

The sampler was run on `ibm_kingston` (156 qubits) in three sessions, on November 27, December 1 and December 3, 2026.
This folder holds the scripts, and `results/hardware/` holds the raw measurement counts and the analysis.
Six jobs make up the study, 1,082,968 shots in total.

| Date | Record | IBM job | Shots | Content |
|---|---|---|---:|---|
| Nov 27 | Scan A | `dc4i5llhdvas73bpq700` | 207,000 | 16 amplified circuits, horizons 2 to 5, 21 to 410 two-qubit gates |
| Nov 27 | Scan B | `dc4iajanj2vs73dk6qbg` | 211,968 | the same circuits with dynamical decoupling and gate twirling |
| Nov 27 | Controller pools, horizon 5 | `dc4i7u6q4uuc73a8tp0g` | 105,000 | the circuit of every planning problem of the 18-step task |
| Dec 1 | Predictions | none | none | written and committed before the two jobs below |
| Dec 1 | Scan C | `dc785h5hdvas73btl180` | 351,000 | the circuits of scan A plus their relative-phase versions, 12 to 410 two-qubit gates |
| Dec 1 | Controller pools, horizon 3 | `dc787finj2vs73do0m00` | 104,000 | relative-phase circuits of every planning problem at horizon 3 |
| Dec 3 | Controller pools, horizon 3, repeat | `dc8gkmfm9nnc73d91ol0` | 104,000 | the same circuits again, pre-registered in [`prereg/E2_ibm_repeat.md`](prereg/E2_ibm_repeat.md) |

An earlier pilot job (`dc4hkmdhdvas73bppe1g`, 24,000 shots, two circuits) is stored as `pilot_ibm_kingston_*.json`.

### Verdict

* **Rollout savings.** Amplified sampling with a classical check saves rollouts against uniform classical
  sampling for short circuits. On November 27 this held in both scans for four circuits of up to three moves. On
  December 1 the relative-phase circuits raised the gain of 11 of 12 problems measured in the same job. The
  five-move problems C5 and N5M1 had already passed 1 with the reduced circuit on November 27 (1.07 and
  1.10) and reached 1.16 and 1.28 with relative-phase gates. Problems where most plans are feasible did not
  gain.
* **Controller.** At a planning horizon of 5 (November 27), device samples gave more constraint violations
  than classical sampling. At a horizon of 3 (December 1), they gave fewer at every budget, for example
  14.8% against 42.6% at six rollouts per step. The predictions written before the run matched within
  two standard errors. The adaptive sampler reached its lower violation rate at the cost of classical sampling.
  A pre-registered repeat on December 3, on a noisier device, confirmed the result at six rollouts per step
  with a smaller margin (15.6% violations).
* **Limits.** The horizon-3 result compares samplers at the same horizon and budget. Classical sampling with
  horizon 5 (11.4% at six rollouts) still did better than the device with horizon 3. The accepted samples
  are close to, but not exactly, uniform, and the update of one problem is measurably biased. Each
  horizon-3 pools were measured on two days and the other configurations on one. All problems are small enough to solve exactly on a
  classical computer, and the comparisons count model evaluations, not time. No computational advantage
  is shown.

### November 27: the first study

![Device results of November 27](figures/hardware.png)

(a) Measured gain of the 16 circuits in both scans against an ideal device, ordered by two-qubit gate count.
(b) Distance of the accepted samples from uniform against the bound for arbitrary noise.
(c) Constraint violations of the controller replay with stored device samples.

### What the measurements show

* **Four circuits save rollouts in both scans**, with gains from 1.02 to 1.43: the reduced circuits for
  (N, M) = (2, 1), (3, 1) and (3, 2), and the standard circuit for (3, 1). Gate count alone does not decide
  the gain. Some larger circuits save rollouts in scan A only.
* **The standard five-step circuits do not save rollouts.** Their gains are 0.60 and 0.75 in scan A and
  0.56 and 0.59 in scan B (309 and 327 two-qubit gates after compilation for the device).
* **Accepted samples are close to uniform, not exactly uniform.** The uniformity test rejects for 4 of 9
  circuits in each scan, with a total variation distance of at most 0.036. The circuits that fail differ
  between the scans.
* **Readout twirling and the tested error suppression gave no consistent improvement.** The two scans
  differ in settings and in time, so their difference does not isolate the effect of the settings.
* **Controller replay.** With stored device samples, one iteration has more constraint violations than
  classical sampling at small budgets (17.4% against 11.4% at six rollouts per step). Differences decrease
  at larger budgets, but the recorded rates are not identical from 18 rollouts onward. A sampler model
  with a fitted acceptance parameter for each circuit reproduces the replay closely. Its parameters are
  fitted to the same pools, so this agreement shows that the model describes the data, not that it predicts.

### December 1: relative-phase circuits and a shorter horizon

![Device results of December 1](figures/hardware_dec1.png)

(a) Gain of the reduced and relative-phase circuits of every scan problem, measured in the same job, with
the values predicted before the run. Error bars are two standard errors.
(b) Predicted against measured gain for all 28 circuits of scan C.
(c) Constraint violations of the controller replay at horizon 3, with the predictions as dotted lines.
(d) Mean cost of the episodes without a violation.

**Predictions first.** Before submitting, `predict.py` compiled the circuits of both jobs and predicted
their results from the error per two-qubit gate fitted on November 27 (0.60% from scan A). The file
`results/hardware/prediction_ibm_kingston_20261201_031413.json` was written at 03:13 local time and committed
(commit `687583e`) at 03:16, and the jobs were submitted at 03:17 and 03:22. The device then ran exactly the
compiled circuits of the prediction. `compare_prediction.py` prints the comparison.

**Scan C.**

* The relative-phase circuits raised the gain in 11 of 12 problems, with N2M1 unchanged.

  | Problem | Reduced | Relative phase | Two-qubit gates |
  |---|---:|---:|---|
  | N2M1 | 1.21 | 1.20 | 21 → 12 |
  | N3M1 | 1.51 | 1.62 | 72 → 62 |
  | N3M2 | 1.07 | 1.19 | 57 → 18 |
  | N4M1, $k=1$ | 1.34 | 1.78 | 127 → 91 |
  | N4M1, $k=2$ | 0.99 | 1.36 | 260 → 179 |
  | N4M2 | 1.22 | 1.50 | 113 → 67 |
  | N4M4 | 0.85 | 0.99 | 120 → 91 |
  | C5 | 1.02 | 1.16 | 177 → 162 |
  | A5 | 0.69 | 0.83 | 229 → 206 |
  | N5M8 | 0.62 | 0.81 | 173 → 126 |
  | N5M1, $k=1$ | 1.02 | 1.28 | 198 → 161 |
  | N5M1, $k=2$ | 0.72 | 1.08 | 410 → 332 |

* 15 of 28 circuits saved rollouts by more than three standard errors. By variant this is 9 of 12
  relative-phase, 5 of 12 reduced and 1 of 4 standard circuits. The 16 circuits of the November scans gave
  6 of 16, against 8 of 16 in scan A and 4 of 16 in scan B, so the higher count comes from the relative-phase
  circuits. The five-move
  relative-phase circuits of C5 and N5M1 are among them.
* The predicted gain was off by 0.05 on average for the 24 circuits with one iteration, and by 0.08 over
  all 28. Prediction and measurement fell on the same side of 1 for 27 of 28 circuits. The model is too
  pessimistic for two iterations. N5M1 with two relative-phase iterations was predicted at 0.70 and
  measured at 1.08.
* The device was slightly better than on November 27: the fitted error per two-qubit gate is 0.55%,
  against 0.60% and 0.70% then. Part of the improvement over November is therefore the device. The
  comparison between reduced and relative-phase circuits is not affected, because both ran in one job.
* The accepted samples are less uniform than on November 27. The test rejects uniformity for 10 of 15
  circuits, and the largest distance from uniform is 0.061 (N5M8, relative phase, against 0.016 for the
  reduced circuit). The update of A5 is biased: 0.067 ± 0.018 for the reduced circuit where the exact
  value is 0.002. A higher acceptance does not guarantee a less biased sample.

**Controller pools, horizon 3.** The same 18-step task, planned 3 moves ahead, has 38 reachable pairs of
position and time and 24 distinct circuits with 10 to 62 two-qubit gates. Violations over 500 replayed
episodes, in percent:

| Budget $B$ | Classical | Device, $k=1$ | Device, adaptive | Predicted, $k=1$ | Predicted, adaptive |
|---:|---:|---:|---:|---:|---:|
| 6 | 42.6 ± 2.2 | 14.8 ± 1.6 | 19.8 ± 1.8 | 16.2 | 23.6 |
| 9 | 25.6 ± 2.0 | 4.4 ± 0.9 | 7.6 ± 1.2 | 6.8 | 10.0 |
| 12 | 21.0 ± 1.8 | 1.8 ± 0.6 | 3.8 ± 0.9 | 2.8 | 4.0 |
| 18 | 6.0 ± 1.1 | 0.2 ± 0.2 | 0.2 ± 0.2 | 0.4 | 1.2 |
| 24 | 3.0 ± 0.8 | 0.0 | 0.0 | 0.0 | 0.0 |

Mean cost of the episodes without a violation:

| Budget $B$ | Classical | Device, $k=1$ | Device, adaptive |
|---:|---:|---:|---:|
| 6 | 11.66 | 14.69 | 11.47 |
| 12 | 10.71 | 13.41 | 10.75 |
| 24 | 10.52 | 12.61 | 10.54 |

* Device samples gave fewer violations than classical sampling at every budget.
* Every measured rate is within two standard errors of its prediction, and slightly better.
* One iteration everywhere comes at a cost. Its safe episodes cost about 20% more, and its moves agree less
  often with the exact MPPI update (0.80 against 0.87 at six rollouts). The adaptive sampler keeps the cost
  of classical sampling and agrees more often with the exact update (0.90).

**Why the controller improves although most circuits lose.** Only 4 of the 20 feasible circuits of this
run save rollouts. The violations come from a few places. Two planning problems have one feasible plan
among eight: position 2 at time 2 and position 5 at time 7. There only one move sequence avoids the next
obstacle. Random sampling with six rollouts misses it with probability $0.875^6=0.45$, and the controller
then follows a stored plan that was made before the obstacle came into view and later runs into a
position from which no plan is safe. The circuits of these two problems reached gains of 1.65 and 1.66. At
the many problems where most plans are feasible, one iteration overshoots (gains down to 0.04) and the
controller often falls back to its stored plan. That raised the cost of the episodes without a violation,
and in the 500 replayed episodes it did not raise the violations. The adaptive sampler uses the circuit
only where classical draws fail, so it reduces the exposure to the overshoot while keeping the benefit at
the bottlenecks.

### December 3: pre-registered repeat of the horizon-3 pools

The horizon-3 result rested on one set of samples, and most of it comes from one circuit, the problem at
position 2 and time 2. The pools were therefore collected again with the same 24 circuits, compilation seeds,
masks and shots. The protocol, the analysis and five hypotheses with their pass criteria were written in
[`prereg/E2_ibm_repeat.md`](prereg/E2_ibm_repeat.md) and committed (`25629d4`) before the job was
submitted. The run used

```bash
python hardware/run_study.py loop --horizon 3 --variant leanrp --dry-run   # estimate only, submits nothing
python hardware/run_study.py loop --horizon 3 --variant leanrp             # asks before submitting
```

and produced job `dc8gkmfm9nnc73d91ol0` with 104,000 shots, stored as
`results/hardware/loop_ibm_kingston_20261203_012105.json`.

**State of the device.** The device was noisier than on December 1. The fitted error per two-qubit gate is
0.79% for these 24 circuits, against 0.61% for the same circuits on December 1. The circuit of position 2 at
time 2 accepted 50.9% of its shots instead of 62%.

Violations over 500 replayed episodes as printed by `run_study.py`, in percent, with binomial standard errors.
The classical sampler draws with replacement.

| Budget $B$ | Classical | Device, $k=1$, Dec 1 | Device, $k=1$, Dec 3 | Device, adaptive, Dec 1 | Device, adaptive, Dec 3 |
|---:|---:|---:|---:|---:|---:|
| 6 | 42.6 ± 2.2 | 14.8 ± 1.6 | 15.6 ± 1.6 | 19.8 ± 1.8 | 25.0 ± 1.9 |
| 9 | 25.6 ± 2.0 | 4.4 ± 0.9 | 10.0 ± 1.3 | 7.6 ± 1.2 | 11.6 ± 1.4 |
| 12 | 21.0 ± 1.8 | 1.8 ± 0.6 | 3.2 ± 0.8 | 3.8 ± 0.9 | 7.2 ± 1.2 |
| 18 | 6.0 ± 1.1 | 0.2 ± 0.2 | 0.2 ± 0.2 | 0.2 ± 0.2 | 1.4 ± 0.5 |
| 24 | 3.0 ± 0.8 | 0.0 | 0.0 | 0.0 | 0.2 ± 0.2 |

**Registered hypotheses.** Each passes if the upper end of the 95% Clopper–Pearson interval of the replay
lies below the classical reference, which was computed with 200,000 episodes. The *hybrid rule* uses one
iteration and spends the one or two rollouts that a budget leaves over after its three-rollout shots on
classical draws. The analysis ran on a copy of the record with the scripts of the accompanying article, which
reproduce the rows above at $B=6$, 9 and 12 exactly.

| | Hypothesis | Result | Reference | Outcome |
|---|---|---:|---:|---|
| H1 | device, $k=1$, below sampling without replacement at $B=6$ | 15.6% [12.5, 19.1] | 23.35% | supported |
| H2 | hybrid rule below sampling without replacement at $B=4$ | 28.4% [24.5, 32.6] | 43.54% | supported |
| H3 | hybrid rule below sampling without replacement at $B=5$ | 27.4% [23.5, 31.5] | 33.87% | supported |
| H4 | device, $k=1$, below sampling with replacement at $B=6$ | 15.6% [12.5, 19.1] | 39.72% | supported |
| H5 | sampling without replacement still better at $B=8$, where it enumerates all plans | hybrid 11.8% | 0% | holds |

* **Prediction.** The sensitivity analysis written before the run predicted 18.8% violations at six rollouts
  for an acceptance of 50% at position 2 and time 2. Drawing 200,000 episodes from the measured histograms gave
  19.2%. The change between the two days comes mainly from this one circuit. The 500-episode replay in the
  table (15.6%) lies at the lower end of what resampling the pools gives for such a replay (15.6% to 22.9%),
  so the 200,000-episode value is the better estimate.
* **Smaller margin.** With 200,000 episodes, the margin over sampling without replacement at six rollouts fell
  from 10 to 4 points. At seven rollouts the hybrid rule no longer beats sampling without replacement (14.1%
  against 12.1%), so
  the device helps at three to six rollouts per step. From eight rollouts on, sampling without replacement
  enumerates all plans and has no violations.
* **Adaptive sampler.** At six rollouts it had 25.0% violations, no better than sampling without
  replacement (23.3%).
* Two days show that the result survived a noisier calibration. They do not describe how much it varies
  from day to day.

### What the controller experiment is

It is a classical replay. The shots of every circuit were collected first. The closed loop then runs on a
classical computer and takes, at each control step, the next unused shots of the circuit that belongs to the
current state and time. Every shot is used at most once within a run of 500 episodes, and the pools are
reused across the budgets and samplers. It is not a real-time loop with the processor, and it does not
measure latency. Replay episode counts do not add independent hardware measurements. Uncertainty
conditional on the stored pools does not include uncertainty from collecting new device samples.

### Standard and reduced circuits

`full` in the code is the standard circuit of `qmppi/circuits.py`. `lean` is the reduced circuit built in
`run_study.py`. It removes flags that no path through allowed positions can set, uses the cheapest flag
condition that is correct on the reachable register values, starts from the known register value, and
uses the returned flag qubits as work qubits in the reflection. Before anything is submitted, every
circuit is checked on an ideal simulator to give exactly the ideal amplified distribution and the ideal
final state, with the position and flag qubits back in their initial values.

`leanrp` is the reduced circuit with every Toffoli gate of the rollout replaced by a relative-phase
Toffoli gate (three CNOT gates instead of six). The result is exact, because the rollout is always
followed by a diagonal operation and by its own inverse, where the extra phases cancel. Compiled for
`ibm_kingston` on December 1, the ten scan circuits with one iteration need 12 to 206 two-qubit gates,
against 21 to 229 for `lean`. They were first run on the device in scan C.

The [circuit catalogue](docs/circuits/README.md) has a drawing of every circuit and a table with
its size and its measured acceptance and gain. The [worked example](#part-worked-example) follows
one reduced circuit gate by gate.

### Draw the circuits and the animation (no IBM account needed)

```bash
python hardware/draw_circuits.py                      # all drawings and the catalogue, about one minute
python hardware/make_walkthrough.py --frames          # the animation of one shot for N3M1
python hardware/make_walkthrough.py --problem C5      # the same for another problem of the scan
```

`draw_circuits.py` rewrites `docs/circuits/`. `make_walkthrough.py` writes `figures/circuit_walkthrough*.gif`
and, with `--frames`, one picture per step in `figures/walkthrough/`. Both scripts compare what they
draw with the circuit that the study uses and stop if they differ.

### Reproduce the analysis (no IBM account needed)

Run from the repository root after installing `requirements.txt`. The `report` command rewrites the selected JSON files and regenerates their figures. Use copies to preserve the archived results:

```bash
report_dir=$(mktemp -d)
cp results/hardware/scan_*.json results/hardware/loop_*.json "$report_dir/"
python hardware/run_study.py report "$report_dir"/*.json
python -m pytest tests/test_hardware.py
```

The recomputed files and figures are saved in the temporary directory. Acceptance, gain, and distances are deterministic for fixed counts. Resampling-based statistics can differ from the archived values when the code or numerical environment changes.

To regenerate the combined figure from the stored analyses, run `python hardware/make_figure.py`. This writes `figures/hardware.pdf` and `figures/hardware.png`.

### Run on a device (IBM Quantum account needed)

Setup and commands that submit nothing and use no processor time:

```bash
pip install -r hardware/requirements.txt
python hardware/run_ibm.py --save-account          # stores the API key in your home folder, hidden input
python hardware/run_study.py usage                 # processor time used so far
python hardware/run_study.py scan --fake model     # instant stand-in, shows the output format
python hardware/run_study.py scan --dry-run        # compile and estimate
python hardware/run_study.py scan --variant both --dry-run                 # lean and leanrp in one job
python hardware/run_study.py loop --horizon 3 --variant leanrp --dry-run   # shorter horizon, leanrp circuits
python hardware/predict.py --horizon 3 --variant leanrp --scan-variant both   # predictions before a run
python hardware/run_study.py collect <job id>      # retrieve the results of a job submitted earlier
```

Commands that submit a job and use processor time. Each prints an estimate and asks before it submits:

```bash
python hardware/run_study.py scan
python hardware/run_study.py loop
python hardware/run_study.py scan --suppress       # dynamical decoupling and gate twirling
python hardware/run_study.py scan --variant both
python hardware/run_study.py loop --horizon 3 --variant leanrp
```

`predict.py` compiles the circuits of the next run exactly as `run_study.py` will, and predicts their
acceptance, gain and controller violation rates from the error per gate fitted to the stored scans. Run it
on the day of the device run, before submitting, and commit the file it writes. The run then uses the same
compiled circuits, so the comparison tests the noise model on circuits that it was not fitted to.
The model is a global white-noise approximation with one fitted number per scan. Its derivation and its limits are in the [FAQ](#what-is-the-noise-model-behind-the-predictions-and-where-does-it-come-from).
Compiled circuits are cached for one day, so run the prediction and the device run on the same day.

After the run, compare the two:

```bash
python hardware/compare_prediction.py results/hardware/prediction_ibm_kingston_20261201_031413.json results/hardware/scan_ibm_kingston_20261201_031758.json
python hardware/compare_prediction.py results/hardware/prediction_ibm_kingston_20261201_031413.json results/hardware/loop_ibm_kingston_20261201_032216.json
```

On November 27 the scan used 60 s and the controller pools 32 s of processor time. On December 1 scan C
used about 100 s. Each real run prints an estimate, asks before it submits, and caps the job. The API key is never written into this repository.

`scan --variant` selects the reduced circuits (`lean`, `leanrp` or `both`). `loop --horizon` sets the
planning horizon of the controller (2 to 5) and `loop --variant` its circuit. The defaults reproduce the
November runs. The December runs used `scan --variant both` and `loop --horizon 3 --variant leanrp`. A shorter horizon is a different control problem, so its results compare with classical
sampling at the same horizon only.

### Files

| File | Purpose |
|---|---|
| `run_study.py` | the scan, the controller pools, the analysis and the replay |
| `run_ibm.py` | the pilot run of two standard circuits, and `--save-account` |
| `make_figure.py` | the two figures above, `figures/hardware.png` and `figures/hardware_dec1.png` |
| `draw_circuits.py` | drawings of every circuit and the circuit catalogue in `docs/circuits/` |
| `make_walkthrough.py` | the animation of one shot, stage by stage |
| `predict.py` | predictions for the next device run, written before the run |
| `compare_prediction.py` | the predictions of a file against the results that followed |
| `../results/hardware/scan_*.json`, `loop_*.json` | plan, raw counts per execution, and analysis of each job |
| `../results/hardware/job_*.json` | what was submitted (circuits, masks, gate counts, options) |
| `../results/hardware/prediction_*.json` | predictions written before a run, with the commit and the noise fit used |
| `../prereg/E2_ibm_repeat.md` | protocol and hypotheses of the December 3 repeat, committed before the job, with its results |

---

<a id="part-faq"></a>

## Questions and answers

[Overview](#part-overview) · [How it works](#part-how-it-works) · [Worked example](#part-worked-example) · [Circuit catalogue](docs/circuits/README.md) · [Code guide](#part-code-guide) · [Experiments](#part-experiments)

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

### The idea

#### What is a plan, and is it the same as a trajectory?

A plan is a list of $N$ moves, each $+1$ or $-1$. Its trajectory is the list of positions that these moves visit from the current position. One determines the other, and the repository uses both words for the same object. With $N$ moves there are $2^N$ plans. A plan is feasible if its trajectory never touches a wall or an obstacle.

#### How are plans found without a quantum computer, and what changes here?

Classical MPPI draws plans at random, simulates each one with the model, discards the infeasible ones, and averages the first moves of the rest with cost weights. If a fraction $p$ of all plans is feasible, then $B$ random plans contain no feasible plan with probability $(1-p)^B$. With $p=0.094$ and $B=6$ this is 55%.

Here, only the first step changes. Plans are drawn from a quantum circuit that makes feasible plans more likely. The check, the weights and the average stay classical.

| Step | Classical MPPI | This repository |
|---|---|---|
| Draw candidate plans | uniformly at random | measure the amplified circuit |
| Check feasibility | classical rollout | classical rollout |
| Weight by cost | $w=e^{-S/\lambda}$ | $w=e^{-S/\lambda}$ |
| Choose the move | sign of the weighted average | sign of the weighted average |

#### How does the circuit know which plans are feasible?

It simulates every plan inside the circuit. The rollout gates compute the position after each move and set a flag qubit when that position is blocked. A plan is feasible exactly when all its flags are 0. The circuit does not hold a list of feasible plans. It applies the same test to all plans at once. See the [worked example](#rollout).

#### How does amplification raise only the feasible plans?

In two steps. The *mark* step multiplies the amplitude by $-1$ when all flags are 0. This is the only step that looks at feasibility. The *reflect* step then replaces every amplitude $a$ by $2\bar a-a$, where $\bar a$ is the average amplitude. It treats all plans alike. The marked plans lie far below the average, so the reflection moves them far above it.

For eight plans with one feasible plan, all amplitudes start at 0.354. After the mark step the feasible plan has $-0.354$ and the average is 0.265. After the reflection the feasible plan has $2(0.265)+0.354=0.884$ and each other plan has $2(0.265)-0.354=0.177$. The probabilities are $0.884^2=0.78$ and $0.177^2=0.03$.

#### What is the angle θ?

It is a compact way to state how rare the feasible plans are,

$$\sin^2\theta=p=\frac{M}{2^N},$$

with $M$ feasible plans among $2^N$. One Grover iteration (mark, uncompute, reflect) rotates the state by $2\theta$. After $k$ iterations a measurement returns a feasible plan with probability

$$q_k=\sin^2\big((2k+1)\,\theta\big).$$

For $p=1/8$, $\theta=0.361$ rad and $q_1=0.781$.

#### Does the circuit need to know the number of feasible plans?

No. The circuit only needs the test "is this plan feasible", which is the rollout. The number $M$ is used in two places outside the circuit. It predicts the ideal acceptance $q_k$, and it tells which number of iterations $k$ would be best. In the test problems, $M$ is found by listing all plans on a classical computer. A controller does not have $M$, which is one reason for the adaptive sampler described [below](#can-amplification-make-things-worse).

#### Which plan comes out when several are feasible?

One of them at random. On an ideal device every feasible plan has the same probability $q_k/M$. Amplification does not prefer cheap plans. The preference for low cost comes afterwards from the classical weights $e^{-S/\lambda}$.

A useful picture is a loaded die with one face per plan. Random sampling rolls a fair die. The circuit loads the die towards the feasible faces, all by the same amount.

#### Is feasibility checked twice?

Yes, for two different purposes. The check inside the circuit steers the probabilities, so that fewer shots are wasted. The classical check after the measurement decides whether a plan may be used. A real device is noisy and returns infeasible plans in a sizeable share of the shots. Because of the classical check, noise costs shots and does not let an infeasible plan through.

The classical check does not protect against everything. Noise can also make some feasible plans come out more often than others, and that biases the weighted update even when every accepted plan is feasible. The measured bias is small but not zero; see [how often the device returned a feasible plan](#how-often-did-the-device-return-a-feasible-plan).

#### Can amplification make things worse?

Yes, when feasible plans are common. The rotation by $2\theta$ can pass the best point. One planning problem of the controller has 23 feasible plans among 32, so $p=0.72$. One ideal iteration gives $q_1=0.011$, far below the 0.72 of a random draw. With a horizon of 3, several problems have 6 of 8 feasible plans. Then $\theta=60^\circ$, $3\theta=180^\circ$ and $q_1=0$: an ideal iteration never returns a feasible plan. On the device these circuits returned one in 10% to 13% of the shots, only because of noise.

The adaptive sampler handles this. It first draws three plans classically. Only if none of them is feasible does it spend the rest of its budget on circuit shots. Feasible plans then look rare, which is the case where one iteration helps.

---

### The circuits

#### What do the names N3M1, C5 and A5 mean?

A name $\mathrm{N}x\mathrm{M}y$ is a test problem with a horizon of $x$ moves and $y$ feasible plans. N3M1 has three moves and one feasible plan among eight. C5 and A5 are five-move problems with 3 and 5 feasible plans that kept their earlier names. All problems use the same corridor and differ in the start position and in the blocked positions. The [circuit catalogue](docs/circuits/README.md#planning-problems-of-the-scan) lists them.

#### How do walls and obstacles enter the circuit?

Through the flags. For each planning step, the problem states which positions are allowed. Walls and obstacles are treated the same way, as positions that are not allowed at that step. After the rollout has applied a move, a flag qubit is set if the position register holds a value that is not allowed. The gates that set the flag are chosen from the blocked positions when the circuit is built. A different obstacle pattern therefore gives different gates.

#### What is uncomputation, and why is it needed?

After the mark step, the circuit applies the rollout gates again in reverse order. This returns the position register and the flags to their start values for every plan. The minus sign from the mark step is not affected, because it sits on the move qubits.

The reflection only works if the amplitudes of different plans can interfere, and they can only interfere if the work qubits hold the same value for all plans. Without uncomputation the flags would still tell the plans apart and the reflection would not change the probabilities. The reversed rollout is the reason that one iteration costs two rollouts.

#### What are the standard, reduced and relative-phase circuits?

They are three circuits for the same problem with the same ideal output.

| Circuit | Name in the code | What it does | Run on the device |
|---|---|---|---|
| Standard | `full` | One flag per planning step, general gates for every flag. $2N+2$ qubits. | yes |
| Reduced | `lean` | A flag only for a step where a position can be blocked, and the cheapest gates for each flag. The first move uses the known start position. | yes |
| Reduced, relative-phase Toffoli | `leanrp` | The reduced circuit with every Toffoli gate of the rollout replaced by a cheaper gate that is correct up to a phase. The phases cancel, because the rollout is followed by the mark step and by its own inverse. | yes, from December 1 |

For the five-move problem C5, the compiled circuits have 327 two-qubit gates (standard) and 177 (reduced) on `ibm_kingston`. Before any circuit is used, the code checks on an ideal simulator that it gives exactly the ideal output distribution and that the work qubits end in their start values.

#### Why are there so many circuits?

Because the obstacles are written into the gates. Each planning problem, meaning a start position and a pattern of blocked positions ahead, has its own circuit. The scan has ten problems, some in several versions, and the controller task has 28 distinct problems. All circuits come from the same code and have the same stages. Only the flag gates and the first move differ. Drawings of all of them are in the [circuit catalogue](docs/circuits/README.md).

#### Could one general circuit handle unknown obstacles?

In principle, yes. The obstacle map would become an input of the circuit, held in extra qubits or set by classically controlled gates, and the rollout would look up at every step whether the new position is blocked. This costs more qubits and many more gates. Gate count is what limits the present device, so this repository writes the known obstacles into the gates and keeps each circuit as short as possible. No general circuit is implemented here.

A controller that learns its map while it runs does not need one either. It knows the map before each planning step and can build the circuit for that map at that moment, as the code here does. The open question in that case is the time needed to compile and to reach the device.

#### Which parts are standard Qiskit, and which were written for this project?

Qiskit provides the gates, the simulator, the compiler and the connection to the device. Each circuit was compiled eight times with different seeds and the version with the fewest two-qubit gates was kept. Dynamical decoupling and gate twirling are built-in options of Qiskit Runtime. Amplitude amplification itself is a textbook method.

Written for this project are the reversible rollout of the corridor, the flag gates, the reduced circuits, the checks that the reduced circuits are exact, the readout masks, the analysis, and the controller replay. The reduced circuits are tailored to this task by hand. They are not the output of a general optimiser.

---

### Shots, batches and budgets

#### What is a shot?

One run of the whole circuit, from the start state to the measurement. A shot returns one plan. The outcome is random, so a single shot says little about the probabilities. Repeating the shot many times and counting the outcomes gives the probabilities. For N3M1 in scan A, the feasible plan appeared in 5,169 of 12,000 shots, so the acceptance is 0.431.

#### What is a batch, and what are the masks?

A batch is one submission of a circuit with a fixed number of shots. The code calls it a row. In the scan, each amplified circuit ran in 8 batches of 1,500 shots in scan A and 1,536 shots in scan B. For the controller, each circuit ran in 2 to 20 batches of 500 shots, depending on how often the controller needs that circuit.

Batches differ by a *readout mask*. A mask flips a chosen subset of the move qubits with X gates just before the measurement, and the analysis flips the measured bits back. A device typically misreads a 1 more often than a 0. Masks spread this error evenly over the outcomes, so that no plan is favoured by the readout. In the scan, four batches of each circuit used no mask and four used masks. The controller batches all used masks. All batches of a job are sent to the device together.

#### Were only the good batches used?

No. All batches of a circuit are added into one histogram, and every number is computed from that histogram. For N3M1 in scan A, the batches without masks gave 0.436, the batches with masks gave 0.425, and all batches together gave 0.431.

#### What is the budget, and why does a shot cost three rollouts?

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

### The hardware results

#### What was run on the device, and when?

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

#### How often did the device return a feasible plan?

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

The device beats a random draw in every row. It saves rollouts only when it also exceeds the break-even value $3p$ in the last column. The full table with all three scans and all circuits is in the [circuit catalogue](docs/circuits/README.md#circuits-of-the-scan).

The feasible plans that come out are close to equally likely, but not exactly. For C5 on November 27 the three feasible plans came out 33.0%, 34.3% and 32.7% of the accepted shots. On December 1 the uniformity test rejected for 10 of 15 circuits. The largest distance from uniform was 0.061, and the update of A5 came out 0.067 ± 0.018 where the exact value is 0.002.

#### Did the device save rollouts?

For the smallest circuits, yes. Four circuits have a gain above 1 by more than three standard errors in both scans. They are the reduced circuits of N2M1, N3M1 and N3M2 and the standard circuit of N3M1, with gains from 1.02 to 1.43. Several larger reduced circuits are above 1 in one scan and below in the other. The standard five-move circuits are below 1 in both scans, with gains from 0.56 to 0.75.

On December 1 the relative-phase circuits saved rollouts much more often. In scan C, 15 of 28 circuits had a gain above 1 by more than three standard errors (9 of 12 relative-phase, 5 of 12 reduced and 1 of 4 standard circuits). The 16 circuits of the November scans gave 6 of 16 in scan C, against 8 of 16 in scan A and 4 of 16 in scan B, so the higher count comes from the relative-phase circuits. The five-move problems C5 and N5M1 had already passed 1 with the reduced circuit on November 27 (1.07 and 1.10) and reached 1.16 and 1.28 with relative-phase gates.

The loss grows with the number of gates on average. A fit of all circuits gives an effective error of about 0.60% per two-qubit gate in scan A, 0.70% in scan B and 0.55% in scan C. This is a fitted average over a whole circuit, not a measured property of single gates, and the fit is only approximate: in scan C the chi-squared is about 1685 for 27 degrees of freedom, so the circuits scatter far more around the fitted line than their counting errors allow. The 0.55% is an effective decay parameter. There is no sharp gate count at which the gain drops below 1. The feasible fraction, the number of iterations and the layout of the circuit on the chip matter as well. For example, the 143-gate standard circuit of N3M1 saved rollouts in every scan, while the 113-gate reduced circuit of N4M2 did not in scan B.

#### Would more iterations help?

Only for short circuits. A second iteration raises the ideal acceptance when feasible plans are rare, but it costs 5 rollouts in place of 3 and roughly doubles the number of gates.

| Problem | Circuit | Gain with $k=1$, scans A, B, C | Gain with $k=2$, scans A, B, C | Two-qubit gates, $k=1$ and $k=2$ |
|---|---|---:|---:|---:|
| N4M1 | reduced | 0.96, 0.81, 1.34 | 1.09, 0.88, 0.99 | 127, 260 |
| N4M1 | relative phase | 1.78 (C only) | 1.36 (C only) | 91, 179 |
| N5M1 | reduced | 1.10, 1.03, 1.02 | 0.85, 0.52, 0.72 | 198, 410 |
| N5M1 | relative phase | 1.28 (C only) | 1.08 (C only) | 161, 332 |

On November 27 the second iteration helped for the four-move problem in one scan and hurt for the five-move problem. On December 1 one iteration was better than two for every circuit. The second iteration did better than the noise model predicted, so the model is too pessimistic for deeper circuits.

#### Is one iteration enough when feasible plans are rare?

No. For small $p$, one iteration multiplies the acceptance by about 9, since $\sin^2 3\theta\approx 9\theta^2$. With $p=0.001$ the acceptance becomes 0.009. Reaching an acceptance near 1 needs about

$$k\approx\frac{\pi}{4\,\theta}-\frac12$$

iterations, which is 24 for $p=10^{-3}$ and 785 for $p=10^{-6}$. With about 150 CNOT gates per iteration and 0.6% error per gate, 24 iterations leave essentially no signal on the present device. Shallow amplification therefore gives a constant factor of at most about 3 in rollouts. A large gain for rare events needs an error-corrected device.

#### Why amplitude amplification and not amplitude estimation?

The earlier paper, [*Model Predictive Path Integral Control as a Quantum Query Problem*](https://arxiv.org/abs/2607.28851), uses amplitude estimation to estimate the MPPI update with a quadratic saving in queries. This repository uses a different primitive for three reasons.

1. Amplitude estimation applies the Grover iteration many times in one coherent run, on the order of $1/\varepsilon$ times for accuracy $\varepsilon$. On the present device, a single iteration already loses about half of its ideal acceptance for circuits of three or more moves.
2. Amplitude estimation returns a number. Amplification returns plans, and every plan can be checked on a classical computer before it is used. Noise then reduces efficiency and cannot make an infeasible plan pass.
3. The controller works with a handful of rollouts per step. The advantage of amplitude estimation appears at high accuracy and large budgets.

The price is that the saving is a constant factor and not a quadratic one.

#### Which error mitigation was used, and what else could help?

| Technique | Where | Effect seen |
|---|---|---|
| Readout masks | half of the scan batches, all controller batches | acceptance changed by 0.4 percentage points on average, 2.5 at most |
| Dynamical decoupling and gate twirling | scan B only | fitted error per gate 0.70%, against 0.60% in scan A without them |
| Best of eight compilations | all circuits | not measured separately |

Neither technique gave a consistent improvement. The two scans also ran at different times, so their difference does not isolate the effect of the settings.

The clearest lever was fewer gates. On December 1 the relative-phase circuits needed 12 to 206 two-qubit gates where the reduced circuits needed 21 to 229 for the ten one-iteration scan circuits, and they raised the gain in 11 of 12 problems measured in the same job. Other options are a correction of the readout with a measured confusion matrix, the choice of the best qubits on the day of the run, and extra check qubits with post-selection. Zero-noise extrapolation and probabilistic error cancellation correct expectation values and do not apply directly to single sampled plans.

#### Would another IBM device give better results?

It depends on its gate errors, and it cannot be told without a run. The circuits would have the same length, and a device with a lower two-qubit error would lose less per gate. The ranking of devices also changes with their calibration. All stored results are from `ibm_kingston`. Even there, the fitted error per gate changed from 0.60% (November 27) to 0.55% (December 1).

#### What is the noise model behind the predictions, and where does it come from?

It is a modelling choice made for this study. It is not taken from a paper, and it is the simplest standard approximation, a global white-noise (global depolarizing) model.

1. If each two-qubit gate fails independently with a small probability $\varepsilon$, a circuit with $G$ two-qubit gates runs without any failure with probability $(1-\varepsilon)^G\approx e^{-\varepsilon G}$. Call this $r$.
2. When a failure happens, the output is assumed to be scrambled into a uniformly random plan. A random plan is feasible with probability $p$, the classical acceptance.
3. The acceptance of the device is therefore
$$\tilde q = r\,q + (1-r)\,p,\qquad r=e^{-\varepsilon G},$$
where $q$ is the ideal amplified acceptance from an exact simulation.
4. The gain follows by dividing by the cost of one shot, $\Gamma_k=\tilde q/\big((2k+1)\,p\big)$. The controller predictions replay the episodes with a sampler that accepts with probability $\tilde q$ and uses the same budgets as the device run.

The only fitted number is $\varepsilon$, the same for every circuit, so the model cannot be tuned circuit by circuit. This is deliberate: a prediction made in advance can then fail. It was fitted to the two November 27 scans (0.60% and 0.70%) and fixed before the December 1 run. $G$ is the two-qubit gate count after compilation for the device, which `predict.py` obtains by compiling the circuits as `run_study.py` will.

The model is an approximation. Real errors are not all scrambling and not independent per gate, and readout error, crosstalk and the choice of qubits matter. The fit of December 1 has a chi-squared of about 1685 for 27 degrees of freedom, so the circuits scatter far more than counting error allows. The model captures the average trend, and the fitted $\varepsilon$ is an effective decay parameter. The fit is made by `fit_decay` in `hardware/run_study.py`.

#### Were the results predicted before the run?

For December 1, yes. `hardware/predict.py` compiled the circuits of both jobs and predicted their results with the noise model fitted on November 27, in which a circuit with $G$ two-qubit gates returns the ideal output with probability $e^{-0.006\,G}$ and a uniformly random plan otherwise. The prediction file was committed to the repository before the jobs were submitted, and the device ran the same compiled circuits.

- **Scan.** The predicted gain was off by 0.05 on average for one-iteration circuits. Prediction and measurement fell on the same side of 1 for 27 of 28 circuits.
- **Controller.** All measured violation rates were within two standard errors of the prediction, and slightly better.

`hardware/compare_prediction.py` prints the comparison. On November 27 there was no prediction: the model was fitted to the same data that it was then compared with, so that agreement only shows that the model describes the data.

---

### The controller experiment

#### What is the difference between the scan and the controller experiment?

The scan measures single planning problems. Each circuit is run for thousands of shots, and the result is an acceptance, a gain, and a test of how uniform the accepted plans are. Nothing moves.

The controller experiment runs the control task. A point crosses an 18-step corridor with moving obstacles. At each step the controller plans five moves (November 27) or three moves (December 1), executes one, and plans again. The result is how often an episode ends in a constraint violation.

#### How can the experiment be closed loop if the device ran beforehand?

The circuit of a planning step depends only on the current position and the current time. The shots of every such circuit were collected on the device first and stored in one pool per circuit. The controller then runs on a classical computer. At each step it looks up the pool of its current position and time, takes the next unused shots, checks them, and chooses its move. That move decides which pool it needs at the next step.

The feedback through the state is therefore real, and the samples have the noise of the device. What the replay leaves out is time. The device is not queried during the episode, and no delay is measured. Each stored shot is used at most once within a run of 500 episodes.

#### How are the future planning problems known in advance?

The corridor, the obstacle schedule and the dynamics are known and contain no randomness. A short classical recursion lists every position that a safe sequence of moves can reach at every time (`reachable_problems` in `hardware/run_study.py`). This gives 38 pairs of position and time. Pairs with the same blocked positions ahead share a circuit, which leaves 28 circuits when the controller plans 5 moves ahead and 24 when it plans 3 moves ahead. Four of them have no feasible plan at all in either case.

This works because the task is small and fully known. It is a property of the experiment and not of the method.

#### What exactly was stored?

Every measured bit string of every shot, feasible or not. Nothing was filtered. On November 27 the pools held 1,000 to 10,000 shots per circuit and 105,000 shots in total, and on December 1 they held 104,000. The size of each pool follows from a trial run of the controller with a simulated sampler, plus a margin of 30%.

The pools contain amplified samples. Amplification happens inside each shot before the measurement, so feasible plans are already over-represented in the stored data. The classical check during the replay removes the remaining infeasible plans.

#### What happens when no sampled plan is feasible?

The budget of that step is spent, and the controller falls back. If it still holds a verified plan from an earlier step, it executes the next move of that plan. If no stored move remains, it chooses a random move. A sampled move and a stored move both lead to a position that a classical rollout has verified, so a violation can only follow a random move.

With two shots and an acceptance of 0.431, both shots fail with probability $0.569^2=0.32$.

#### What did the controller experiment show?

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

#### Why does the controller improve at horizon 3 although most of its circuits lose?

Because the violations come from a few planning problems, and those are the ones where amplification works best.

At position 2 at time 2, an obstacle will block positions 1, 2 and 3 three steps later. Only one of the eight plans, $+\,+\,+$, gets out of the way in time. The same happens at position 5 at time 7. Six random plans miss the one feasible plan with probability $0.875^6=0.45$. The controller then follows its stored plan, which was made before the obstacle came into view, and later reaches a position from which no plan is safe. On the device, the circuits of these two problems returned the feasible plan in 62% of the shots, a gain of about 1.65.

At most other problems, most plans are feasible, and one iteration overshoots. The gains there go down to 0.04. When this happens the controller falls back to its stored plan, which did not raise the violations in the 500 replayed episodes but is not optimised. That is where the higher cost comes from. The adaptive sampler only calls the circuit when three classical draws find nothing, so it keeps the benefit at the hard problems and reduces the exposure to the overshoot at the easy ones.

#### Is the horizon-3 result a fair comparison?

It is a fair comparison of samplers: same task, same horizon, same rollout budget, and the same classical check and update. It is not a comparison with the best controller. Classical sampling with a horizon of 5 had 11.4% violations at six rollouts on November 27, fewer than the device with a horizon of 3 (14.8%). A rollout over 5 moves also does more work than one over 3, so even that comparison is not exact. The claim is limited to: at the same horizon and budget, device samples from short circuits made the controller safer than random samples.

#### Why collect the controller samples again on another day?

The device changes between calibrations. The fitted error per gate was 0.60% and 0.70% in the two November scans and 0.55% on December 1. All 500 replayed episodes draw from one set of stored samples, so more episodes do not show how much the result varies between device runs. A second collection on another day gives fresh samples under a different calibration. The horizon-3 pools were collected again on December 3, with the hypotheses and the analysis committed before the job ([pre-registration](prereg/E2_ibm_repeat.md)). The device was noisier, and the circuit of the hardest planning problem accepted 51% of its shots instead of 62%. The device samples still had fewer violations than both classical samplers at six rollouts (15.6% against 23.3% without and 39.7% with replacement), and the smaller margin matched the sensitivity analysis written before the run.

#### Does this show a quantum advantage?

No. Every problem here has at most 32 plans and is solved exactly by a classical computer. The experiments show that the circuits are correct, that the classical check keeps the controller from using infeasible plans, and for which circuits the present device saves rollouts. The comparisons count model evaluations, not time. They do not show a speed-up, and they do not measure a real-time loop.

#### So what is the verdict?

- **What works.** On `ibm_kingston`, amplified sampling with a classical check saves model evaluations against random sampling when the circuit is short and feasible plans are rare. With relative-phase circuits this reaches five-move problems. In a controller whose circuits are short (horizon 3), device samples cut violations to about a third at the smallest budget, as predicted before the run.
- **What does not.** Long circuits (the horizon-5 controller, the standard five-move circuits) lose to random sampling. Where most plans are feasible, one iteration overshoots, and the adaptive sampler is needed to avoid paying in cost.
- **What stays open.** The accepted samples are slightly biased. Each configuration has been measured on one day. The horizon-3 controller is compared at equal horizon only, and classical sampling with a longer horizon still does better. There is no evidence of a computational advantage.

---

<a id="part-results"></a>

## Results

Everything in this folder is written by the scripts in `examples/`. `python run_all.py` regenerates it.
The random seeds are fixed, so a rerun with the same package versions reproduces the numbers.

| File | Written by | Content |
|---|---|---|
| `01_show_circuit.txt`, `circuit.json` | `01_show_circuit.py` | The planning problem, the rollout circuit as text, gate counts before and after compilation |
| `02_single_update.txt`, `single_update.json` | `02_single_update.py` | Amplitudes after each stage, acceptance against theory, shot counts on the feasible plans, error of one MPPI update |
| `03_closed_loop.txt`, `closed_loop_episode.json` | `03_closed_loop.py` | One episode printed step by step for the classical and the quantum sampler |
| `04_benchmark.txt`, `benchmark.json` | `04_benchmark.py` | Violation rate, steps without a verified sample, and mean cost, for six samplers and five budgets |
| `05_noise_study.txt`, `noise_study.json` | `05_noise_study.py` | Acceptance and saving against the gate error, for depth 1 and depth 2 |

The pictures are in [`../figures`](figures).

### How to read `benchmark.json`

```
episodes               episodes per entry
budgets                rollout evaluations per control step
samplers.<name>.failed                 fraction of episodes with a constraint violation, one value per budget
samplers.<name>.failed_se              its standard error
samplers.<name>.steps_without_sample   fraction of control steps in which no proposal passed the check
samplers.<name>.mean_cost              mean cost of the episodes without violation
```

### hardware/

Raw counts and analysis of the runs on `ibm_kingston`, written by `hardware/run_study.py`. See `hardware/README.md`.

| File | Content |
|---|---|
| `scan_ibm_kingston_20261127_012725.json` | scan A, November 27 |
| `scan_ibm_kingston_20261127_013741.json` | scan B, November 27, with dynamical decoupling and gate twirling |
| `loop_ibm_kingston_20261127_013153.json` | controller pools, horizon 5, November 27 |
| `prediction_ibm_kingston_20261201_031413.json` | predictions for the two runs of December 1, committed before they ran |
| `scan_ibm_kingston_20261201_031758.json` | scan C, December 1, reduced and relative-phase circuits |
| `loop_ibm_kingston_20261201_032216.json` | controller pools, horizon 3, relative-phase circuits, December 1 |
| `loop_ibm_kingston_20261203_012105.json` | pre-registered repeat of the horizon-3 pools, December 3 ([pre-registration](prereg/E2_ibm_repeat.md)) |
| `job_*.json` | what was submitted in each job |
| `pilot_ibm_kingston_20261127_005138.json` | the pilot run of two standard circuits |
