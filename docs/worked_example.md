# Worked example: one shot, gate by gate

**View:** **Folder pages** | [Everything on one page](../ONE_PAGE.md#part-worked-example)

[Overview](../README.md) · [How it works](how_it_works.md) · [Questions and answers](faq.md) · [Circuit catalogue](circuits/README.md) · [Code guide](code_guide.md)

This page follows one planning problem through the whole circuit, with the numbers at every stage. It then shows how the measured plans become a control move. The problem is small enough that every amplitude can be written down.

- [The planning problem](#1-the-planning-problem)
- [The registers](#2-the-registers)
- [The circuit in motion](#3-the-circuit-in-motion)
- [Stage by stage](#4-stage-by-stage)
- [The same result from one angle](#5-the-same-result-from-one-angle)
- [From shots to a control move](#6-from-shots-to-a-control-move)
- [What the device returned](#7-what-the-device-returned)
- [Other problems](#8-other-problems)

## 1. The planning problem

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

## 2. The registers

The reduced circuit of this problem uses seven qubits.

| Register | Qubits | Content |
|---|---|---|
| Moves $z_0,z_1,z_2$ | 3 | One move per qubit. $z_t=1$ means $+1$ and $z_t=0$ means $-1$. |
| Position $y_0,y_1$ | 2 | The number $y=\lfloor x/2\rfloor$ in binary. |
| Flags $f_0,f_1$ | 2 | $f_j=1$ records that the plan has reached a blocked position. |

Two position qubits are enough for eight positions. The start position and the number of moves fix whether the current position is even or odd, so the circuit only needs to store $\lfloor x/2\rfloor$. The start position $x_0=2$ gives $y=1$.

Only the move qubits are measured. The position and flag qubits are work space. They are filled during the rollout and emptied again before the measurement.

The complete circuit has five stages, separated by the grey bars in the drawing.

![Reduced circuit of the problem N3M1](circuits/preview/N3M1_lean_k1.png)

## 3. The circuit in motion

![One shot of the amplified sampler for the problem N3M1](../figures/circuit_walkthrough.gif)

Each frame shows the state after the highlighted gates have run.

- **Top.** The circuit. Dark gates have run, faded gates are still to come.
- **Left.** The corridor. A solid line shows how much of each plan the position register currently holds. A cross marks the step at which a plan becomes infeasible.
- **Right.** The amplitude of each of the eight plans. The numbers under the bars are the values of the position register $y$ and of the flags $f$ that belong to that plan.

All values come from an exact simulation of the circuit that the hardware study uses. The script `hardware/make_walkthrough.py` builds the animation and stops if its circuit or its final probabilities differ from the ones of the study. The single frames are in [`figures/walkthrough/`](../figures/walkthrough).

## 4. Stage by stage

Write the state of the move qubits as $\sum_z a_z\lvert z\rangle$, with one amplitude $a_z$ per plan. The probability of measuring plan $z$ is $a_z^2$.

### Start and Hadamard gates

An X gate on $y_0$ loads $y=1$. Hadamard gates on the three move qubits then create all plans at once,

$$\lvert\psi_0\rangle=\frac{1}{\sqrt 8}\sum_{z}\lvert z\rangle\,\lvert y=1\rangle\,\lvert f=00\rangle,\qquad a_z=\frac{1}{\sqrt 8}=0.354 .$$

A measurement at this point would return a uniformly random plan. This is what classical sampling does.

### Rollout

The rollout applies the three moves to the position register, one after another. The gates of move $t$ are controlled by $z_{t-1}$, so every plan updates its own copy of $y$. Nothing is measured, and all eight plans are processed in the same pass.

After a move, a flag qubit is set if the new position is blocked.

- Move 1 cannot reach a blocked position, so it needs no flag.
- After move 2, flag $f_0$ is set for the two plans that are at position 0, which is a wall.
- After move 3, flag $f_1$ is set for the plans at positions 1 and 3, which the obstacle blocks.

<p align="center"><img src="../figures/walkthrough/step_05.png" width="820" alt="State after the rollout"></p>

After the rollout, each plan carries its own flags.

| Plan | $-\,-\,-$ | $-\,-\,+$ | $-\,+\,-$ | $-\,+\,+$ | $+\,-\,-$ | $+\,-\,+$ | $+\,+\,-$ | $+\,+\,+$ |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| $f_0f_1$ | 10 | 11 | 01 | 01 | 01 | 01 | 01 | **00** |

A plan is feasible exactly when all its flags are 0. Once a flag is set, the later values of that plan no longer matter.

The amplitudes have not changed yet. The rollout only writes information into the work qubits.

### Mark

The mark step multiplies the amplitude by $-1$ when all flags are 0. It is a controlled-Z gate on the flag qubits, surrounded by X gates. Only $+\,+\,+$ has both flags equal to 0, so

$$a_{+++}=-0.354,\qquad a_z=+0.354\ \text{ for the other seven plans}.$$

This is the only place where feasibility enters the amplitudes. The average amplitude is now

$$\bar a=\frac{7(0.354)-0.354}{8}=0.265 .$$

<p align="center"><img src="../figures/walkthrough/step_06.png" width="820" alt="State after the mark step"></p>

A sign change alone has no effect on a measurement, since probabilities are squares of amplitudes. The next two stages turn the sign into a larger probability.

### Uncompute

The rollout now runs backwards. The X, CNOT and Toffoli gates of this rollout are each their own inverse, so applying the same gates in reverse order undoes them. Move 3 is undone first, then move 2, then move 1. The flags return to 0 and the position register returns to $y=1$ for every plan.

<p align="center"><img src="../figures/walkthrough/step_09.png" width="820" alt="State after the rollout has been undone"></p>

The mark step changed a sign and no bit value, so the reversed rollout finds the work qubits exactly as the forward rollout left them and can empty them. The minus sign stays on the move qubits,

$$\lvert\psi_2\rangle=\Big(\sum_z a_z\lvert z\rangle\Big)\,\lvert y=1\rangle\,\lvert f=00\rangle .$$

This step is necessary. The next stage lets the amplitudes of different plans interfere. Plans can only interfere if the work qubits hold the same value for all of them. If the flags still stored which plan is which, the reflection would have no effect on the probabilities.

### Reflect

The last stage replaces every amplitude by its mirror image about the average,

$$a_z\ \longmapsto\ 2\bar a-a_z .$$

The circuit builds this from Hadamard gates on the move qubits, a sign flip of the state $z=000$, and Hadamard gates again. The result is

$$a_{+++}=2(0.265)-(-0.354)=0.884,\qquad a_z=2(0.265)-0.354=0.177\ \text{ for the others}.$$

The marked plan was below the average by a large amount, so the reflection moves it far above. The other plans were slightly above the average and move slightly below it.

<p align="center"><img src="../figures/walkthrough/step_12.png" width="820" alt="State after the reflection"></p>

The circuit produces these amplitudes with an overall minus sign. A common sign of all amplitudes has no effect on any measurement, so the pictures drop it.

### Measure

Measuring the move qubits returns one plan. The probabilities are the squares of the amplitudes,

$$\Pr(+\,+\,+)=0.884^2=0.781,\qquad \Pr(z)=0.177^2=0.031\ \text{ for each other plan}.$$

<p align="center"><img src="../figures/walkthrough/step_13.png" width="820" alt="Measurement probabilities"></p>

One run of the circuit with one measurement is called a *shot*. A shot returns one plan. It returns the feasible plan with probability 0.781, against 0.125 for a random draw.

## 5. The same result from one angle

The stages mark, uncompute and reflect together form one *Grover iteration*. Its effect has a closed form. Define the angle $\theta$ by

$$\sin^2\theta=p=\frac{M}{2^N}.$$

After the Hadamard gates, the total amplitude on feasible plans is $\sin\theta$. Each Grover iteration rotates the state by $2\theta$. After $k$ iterations the probability of measuring a feasible plan is

$$q_k=\sin^2\big((2k+1)\,\theta\big).$$

For this example $\theta=\arcsin\sqrt{1/8}=0.361$ rad, and one iteration gives $q_1=\sin^2(1.084)=0.781$, the value found above. A second iteration would give $q_2=\sin^2(1.807)=0.945$.

The angle $\theta$ depends on $M$, the number of feasible plans. The circuit never uses $M$ or $\theta$. They are only needed to predict what the circuit will do. For the test problems, $M$ is found by listing all plans on a classical computer.

Too many iterations rotate the state past its best point. If feasible plans are common, even one iteration can lower the acceptance. The [questions and answers](faq.md#can-amplification-make-things-worse) give an example.

## 6. From shots to a control move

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

## 7. What the device returned

The ideal acceptance for N3M1 is 0.781. On `ibm_kingston` the reduced circuit returned the feasible plan in 43.1% of 12,000 shots in scan A and in 53.5% of 12,288 shots in scan B, which used error suppression, both on November 27. On December 1 it returned it in 56.6% of 12,000 shots, and the relative-phase version of the same circuit in 60.8%. Random sampling gives 12.5%. The gap to the ideal value comes from gate errors. The reduced circuit has 72 two-qubit gates after compilation for the device, and the relative-phase circuit 62.

The comparison with classical sampling counts rollouts. A shot with $k$ iterations is charged $2k+1$ rollouts. Each iteration contains a forward and a reversed rollout, and the measured plan needs one classical check. A shot with one iteration therefore costs 3. The *gain* is

$$\Gamma_k=\frac{\widehat q_k}{(2k+1)\,p},$$

where $\widehat q_k$ is the measured acceptance. For N3M1 in scan A, $\Gamma_1=0.431/(3\times 0.125)=1.15$. A budget of six rollouts buys six random plans with $6\times0.125=0.75$ feasible plans on average, or two shots with $2\times0.431=0.86$. With the relative-phase circuit of December 1 the gain is $0.608/0.375=1.62$, and two shots give $1.22$ feasible plans on average.

The [circuit catalogue](circuits/README.md) lists these numbers for every circuit. Longer circuits lose more to noise. Most five-move circuits have a gain below 1, but the relative-phase circuits of C5 and N5M1 saved rollouts on December 1.

## 8. Other problems

The same animation can be built for any problem of the scan.

```bash
python hardware/make_walkthrough.py --problem N2M1
python hardware/make_walkthrough.py --problem C5 --frames
```

The five-move problem C5 has three feasible plans among 32. Its animation is [`figures/circuit_walkthrough_C5.gif`](../figures/circuit_walkthrough_C5.gif). Drawings of all circuits are in the [circuit catalogue](circuits/README.md).
