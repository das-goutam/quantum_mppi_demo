# Code guide

**View:** **Folder pages** | [Everything on one page](../ONE_PAGE.md#part-code-guide)

[Overview](../README.md) · [How it works](how_it_works.md) · [Worked example](worked_example.md) · [Questions and answers](faq.md) · [Circuit catalogue](circuits/README.md) · [Experiments](experiments.md)

This page explains how the code is organised, what each file does, and where every reported number comes from. Read [how it works](how_it_works.md) first for the method.

- [The process in one picture](#the-process-in-one-picture)
- [A first session](#a-first-session)
- [The package `qmppi`](#the-package-qmppi)
- [The simulation examples](#the-simulation-examples)
- [The hardware study](#the-hardware-study)
- [Conventions](#conventions)
- [The stored hardware results](#the-stored-hardware-results)
- [Changing the experiment](#changing-the-experiment)
- [Tests](#tests)

## The process in one picture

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

## A first session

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

## The package `qmppi`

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

## The simulation examples

Each script in `examples/` is one experiment. It prints its result, writes a JSON file to `results/` and saves figures to `figures/`. `python run_all.py` runs all five.

| Script | Question | Output |
|---|---|---|
| `01_show_circuit.py` | What does the circuit of one planning problem look like? | qubits, gate counts, a text drawing |
| `02_single_update.py` | Does the circuit follow the formula $q_k=\sin^2((2k+1)\theta)$? How good is one update? | acceptance for $k=0,1,2$, shot counts, update error |
| `03_closed_loop.py` | What happens in one 18-step episode? | step-by-step log, trajectory figures |
| `04_benchmark.py` | How often does each sampler violate a constraint at equal budget? | violation rates for six samplers and five budgets |
| `05_noise_study.py` | How much gate noise can the gain tolerate? | acceptance and gain against the noise parameter |

## The hardware study

All files are in `hardware/`. The stored measurements are in `results/hardware/`.

| File | Purpose | Needs an IBM account |
|---|---|---|
| `run_study.py` | Builds the reduced circuits, compiles them, submits the jobs, analyses the counts and replays the controller. | only to submit |
| `draw_circuits.py` | Draws every circuit and writes the [circuit catalogue](circuits/README.md). | no |
| `make_walkthrough.py` | Builds the animation of one shot used in the [worked example](worked_example.md). | no |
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

The commands are listed in the [hardware instructions](../hardware/README.md).

## Conventions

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

## The stored hardware results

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

## Changing the experiment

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

## Tests

`python -m pytest` runs all tests in about ten seconds. No IBM account is needed.

| File | What is checked |
|---|---|
| `tests/test_qmppi.py` | The rollout circuit agrees with the classical rollout for every plan. The circuit output follows the ideal formula. Only verified plans enter the update. The estimate converges to the exact update. |
| `tests/test_hardware.py` | Every reduced and relative-phase circuit gives the ideal distribution and the ideal final state, for the scan and for every planning problem of the controller. The stored analysis follows from the raw counts. The shot totals and the headline results match the documentation. The drawings and the animation show the circuits of the study. |
