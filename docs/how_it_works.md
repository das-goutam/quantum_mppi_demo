# How it works

**View:** **Folder pages** | [Everything on one page](../ONE_PAGE.md#part-how-it-works)

[Overview](../README.md) · [Worked example](worked_example.md) · [Questions and answers](faq.md) · [Circuit catalogue](circuits/README.md) · [Code guide](code_guide.md) · [Tutorial notebook](../tutorial.ipynb) · [Experiment results](experiments.md) · [Hardware instructions](../hardware/README.md)

## 1. Plan five moves and execute one

A point moves up or down by one cell at each time step:

$$x_{t+1}=x_t+u_t,\qquad u_t\in\{-1,+1\}.$$

Here, $x_t$ is its position and $u_t$ is its move. Positions 0 and 7 are walls. Positions 1 through 6 are available unless blocked by a time-dependent obstacle. An episode lasts 18 steps.

At each step, the controller considers plans for the next $N=5$ moves. A *rollout* simulates one plan using the model. A plan is *feasible* if it avoids every wall and obstacle over that horizon. The controller applies one move and plans again from the new state.

## 2. Obtain feasible plans

Classical sampling draws plans uniformly. If the fraction of feasible plans is $p$, then $B$ independent proposals contain no feasible plan with probability $(1-p)^B$. At the initial state, five of 32 plans are feasible. Six classical proposals therefore have about a 36% chance of finding none.

The quantum circuit uses *amplitude amplification* to change the sampling probabilities. It evaluates the dynamics and constraints within the circuit. After measurement, the classical computer checks the returned plan again, because hardware noise can produce an infeasible result.

| Quantum circuit | Classical computer |
|---|---|
| Prepare possible move sequences | Check each measured plan against the model |
| Evaluate feasibility and amplify feasible sequences | Compute costs and weights for accepted plans |
| Measure one candidate plan | Calculate the control update and execute one move |

The quantum circuit does not compute the cost weights. Verification rejects infeasible plans, but noise can still change the relative frequencies of accepted plans and bias the update.

## 3. Encode the moves and position

Each move uses one bit, with 1 for up and 0 for down. Five move qubits represent the 32 possible plans. Hadamard gates prepare an equal superposition of these plans. Measuring immediately would return a uniformly random plan.

The standard circuit uses these registers:

| Register | Qubits for five steps | Purpose |
|---|---:|---|
| Moves `z` | 5 | One up-or-down choice per step |
| Position `y` | 2 | Store $\lfloor x/2\rfloor$ |
| Violation flags `f` | 5 | Record whether each predicted position is unsafe |

Two position qubits suffice because the parity of the position is known from the starting position and the number of moves. Only $\lfloor x/2\rfloor$ needs to be stored. The walls are flagged before a trajectory could wrap around the finite position register.

The standard circuit has $2N+2$ qubits. The reduced hardware circuits can use fewer flags by removing checks that are unnecessary for the particular planning case. See [standard and reduced circuits](../hardware/README.md#standard-and-reduced-circuits).

The one-cell move is a model choice. Changing its physical scale does not itself need more move qubits. More action choices or a finer position representation can require additional qubits and gates.

## 4. Amplify feasible plans

One Grover iteration performs four operations:

1. Run the reversible rollout and record constraint violations.
2. Change the sign of the amplitude of each plan whose flags are all zero.
3. Reverse the rollout to restore the position and flag registers.
4. Reflect the move amplitudes about their mean.

![Reversible rollout and constraint flags](../figures/rollout_circuit.png)

The [worked example](worked_example.md) follows these four operations gate by gate for a three-move problem and gives the amplitude of every plan after each of them.

On an ideal device, the probability of accepting a measurement after $k$ iterations is

$$q_k=\sin^2\!\left((2k+1)\arcsin\sqrt p\right).$$

At the initial state, one iteration raises this probability from 15.6% to 88.1%. A second iteration lowers it to 80.2%. More iterations are therefore not always better. Ideal amplification preserves equal probabilities among the feasible plans.

A *shot* is one circuit execution and measurement. It returns one candidate sequence. In the code, `depth` means the number of Grover iterations, not the number of sequential gate layers after compilation.

## 5. Check, weight, and apply a move

The classical computer rolls out every measured sequence and rejects infeasible ones. For accepted plans indexed by $i$, it computes

$$\widehat\nu=\frac{\sum_i w_i u_{i,0}}{\sum_i w_i},\qquad w_i=\exp(-S_i/\lambda).$$

Here, $u_{i,0}$ is the first move of plan $i$, $S_i$ is its cost, and $\lambda>0$ controls the preference for lower costs. The example uses stage cost $0.5|x-2|$ and $\lambda=1$.

The lattice controller executes the sign of $\widehat\nu$ and stores the cheapest accepted plan that starts with that move. If the estimate is zero, it uses the first move of the cheapest accepted plan. If no plan is accepted, it follows its stored plan. If no stored move remains, it chooses a random move.

The adaptive sampler first tries three classical proposals. If none is feasible, it uses the remaining budget for one-iteration quantum proposals. This can reduce the effect of amplification overshooting when feasible plans are common, but it does not guarantee an accepted sample.

## 6. Count the work and account for noise

A classical proposal costs one rollout evaluation. A quantum proposal with $k$ iterations is charged $2k+1$ evaluations, for the forward and inverse rollouts plus the classical check. Thus, one iteration must raise acceptance above $3p$ to reduce the expected rollout count per accepted plan.

This compares model queries, not elapsed time. Quantum gates, compilation, device access, and measurement also have costs.

The simulator applies depolarizing noise with parameter `eta` after each CNOT gate and `eta/10` after each single-qubit gate. It also flips each measured bit with probability `eta`. Exact uniformity of accepted samples holds under the stated global depolarizing model, but local gate noise and device errors can distort their distribution.

Longer horizons and additional amplification iterations require more operations. Accumulated errors can offset the increase in ideal acceptance even when enough qubits are available.

## 7. Distinguish simulation from hardware replay

The `examples/` scripts run quantum-circuit simulations on a classical computer. The IBM study ran circuits on a physical processor and stored the measurements for every planning case of the controller: 28 cases with a horizon of 5 moves on November 27, and 24 cases with a horizon of 3 moves on December 1. The controller then drew from the corresponding sample pools during classical replay. It did not call the processor at each control step.

The small task allows exact classical comparison. The experiments establish neither computational advantage nor continued safety. Verification certifies accepted model trajectories over the prediction horizon. It does not guarantee that a feasible plan will be available later, and a weighted mean of safe inputs need not be safe under general nonconvex constraints.

See [experiment results](experiments.md) for the measured comparisons and [hardware experiments](../hardware/README.md) for compilation, sample collection, and replay details.
