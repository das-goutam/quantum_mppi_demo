# MPPI with a quantum sampler

**View:** **Folder pages** | [Everything on one page](ONE_PAGE.md#part-overview)

This experiment asks whether a quantum sampler can help a controller find plans that avoid obstacles. It combines **model predictive path integral (MPPI) control**, which chooses a move from cost-weighted candidate plans, with a quantum circuit that makes feasible plans more likely to be sampled.

## The example

A point moves one cell up or down in a corridor with moving obstacles. The controller plans five moves ahead, executes one move, and plans again. There are 32 possible five-move plans, so we can also calculate the exact control update for comparison.

![Illustration of sampling, trajectory checks, and control in the corridor](figures/demo.gif)

## What runs where

1. **Quantum circuit:** prepare candidate move sequences, evaluate their feasibility, and increase the probability of measuring a feasible sequence using amplitude amplification.
2. **Classical computer:** check each measured sequence against the model, discard infeasible plans, and give lower-cost plans more weight.
3. **Controller:** use the weighted estimate to choose one move, then repeat from the new state. If no plan is accepted, it follows a stored plan when one is available.

![One circuit run, stage by stage, for a three-move planning problem](figures/circuit_walkthrough.gif)

The animation follows one circuit run for a small planning problem with three moves and one feasible plan. The [worked example](docs/worked_example.md) explains every stage with its numbers.

We implemented the circuits in Qiskit and tested them in simulation and on IBM hardware. For the hardware controller experiment, samples were collected first and then used in a **classical replay**. The processor was not called at every control step.

## What we found

- In simulation, amplification reduced constraint violations at small sampling budgets.
- **IBM hardware, November 27.** Some small circuits needed fewer counted model evaluations per accepted plan. The standard five-step circuits did not. In controller replay with a five-step horizon, the hardware samples gave more constraint violations than classical sampling at the smallest tested budget (17.4% against 11.4%).
- **IBM hardware, December 1.** Circuits with cheaper relative-phase Toffoli gates saved model evaluations in 15 of 28 circuits (9 of 12 relative-phase, 5 of 12 reduced and 1 of 4 standard circuits). With a three-step horizon, whose circuits are much shorter, the hardware samples gave fewer constraint violations than classical sampling at every budget (14.8% against 42.6% for classical sampling with replacement at the smallest). Both results had been predicted, and the predictions committed, before the run.
- **IBM hardware, December 3, pre-registered repeat.** The horizon-3 controller pools were collected again, with the protocol and the pass criteria committed before the job ([pre-registration](prereg/E2_ibm_repeat.md)). The device was noisier (0.79% effective error per two-qubit gate against 0.61% for the same circuits on December 1). All registered hypotheses held: at six rollouts the device samples gave 15.6% violations (95% interval 12.5% to 19.1%), against 23.3% for classical sampling without replacement and 39.7% with replacement. The margin over sampling without replacement shrank, as the pre-registered sensitivity analysis predicted.

**Verdict.** On today's hardware, amplified sampling with a classical check helps where the circuits are short and feasible plans are rare. It loses where circuits are long or feasible plans are common. The December 1 controller result compares samplers at the same horizon: classical sampling with the longer horizon still had fewer violations. Accepted samples are close to uniform but measurably biased for some circuits, and only the horizon-3 controller result has been measured twice (December 1 and 3). Classical sampling without replacement, which never draws the same plan twice, is a stronger baseline than sampling with replacement and removes all violations at eight rollouts, where it enumerates all eight plans. These results do not establish a runtime advantage or guaranteed safety, and the example is small enough to solve exactly on a classical computer. [Detailed results and comparisons](docs/experiments.md).

## Try it

Use Python 3.10 or newer. No IBM account is needed for this simulation.

```bash
git clone https://github.com/das-goutam/quantum_mppi_demo.git
cd quantum_mppi_demo
python -m pip install -r requirements.txt
python examples/03_closed_loop.py
```

The script compares classical sampling with an ideal quantum-circuit simulation over an 18-step episode. It prints the proposed and accepted sample counts at each step and saves the trajectories in `figures/closed_loop.png` and `figures/episode_storyboard.png`. It also writes `results/closed_loop_episode.json`.

To read without installing anything, open the [tutorial notebook with saved outputs](tutorial.ipynb). It builds the sampler step by step in simulation and ends with the stored IBM hardware results.

## Further details

| To understand or run | Start here |
|---|---|
| The circuit and control update, step by step | [How it works](docs/how_it_works.md) |
| One circuit run followed gate by gate, with all numbers | [Worked example](docs/worked_example.md) |
| Short answers to common questions | [Questions and answers](docs/faq.md) |
| Drawings and measured results of every circuit | [Circuit catalogue](docs/circuits/README.md) |
| How the code is organised and how to change it | [Code guide](docs/code_guide.md) |
| Simulation examples, equations, and result tables | [Experiments](docs/experiments.md) |
| IBM measurements, replay, and device instructions | [Hardware experiments](hardware/README.md) |
| Recorded outputs and data | [Results](results/README.md) |

The earlier formulation is described in G. Das and T. Tanaka, [*Model Predictive Path Integral Control as a Quantum Query Problem*](https://arxiv.org/abs/2607.28851), IEEE Control Systems Letters, 2026. This implementation uses amplitude amplification to generate samples and computes the weighted update classically. See [CITATION.cff](CITATION.cff) for citation metadata.
