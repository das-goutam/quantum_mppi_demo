# Experiments on IBM Quantum hardware

**View:** **Folder pages** | [Everything on one page](../ONE_PAGE.md#part-hardware)

[Overview](../README.md) · [Method](../docs/how_it_works.md) · [Worked example](../docs/worked_example.md) · [Questions and answers](../docs/faq.md) · [Circuit catalogue](../docs/circuits/README.md) · [Code guide](../docs/code_guide.md) · [All experiment results](../docs/experiments.md)

The sampler was run on `ibm_kingston` (156 qubits) in two sessions, on November 27 and December 1, 2026.
This folder holds the scripts, and `results/hardware/` holds the raw measurement counts and the analysis.
Five jobs make up the study, 978,968 shots in total.

| Date | Record | IBM job | Shots | Content |
|---|---|---|---:|---|
| Nov 27 | Scan A | `dc4i5llhdvas73bpq700` | 207,000 | 16 amplified circuits, horizons 2 to 5, 21 to 410 two-qubit gates |
| Nov 27 | Scan B | `dc4iajanj2vs73dk6qbg` | 211,968 | the same circuits with dynamical decoupling and gate twirling |
| Nov 27 | Controller pools, horizon 5 | `dc4i7u6q4uuc73a8tp0g` | 105,000 | the circuit of every planning problem of the 18-step task |
| Dec 1 | Predictions | none | none | written and committed before the two jobs below |
| Dec 1 | Scan C | `dc785h5hdvas73btl180` | 351,000 | the circuits of scan A plus their relative-phase versions, 12 to 410 two-qubit gates |
| Dec 1 | Controller pools, horizon 3 | `dc787finj2vs73do0m00` | 104,000 | relative-phase circuits of every planning problem at horizon 3 |

An earlier pilot job (`dc4hkmdhdvas73bppe1g`, 24,000 shots, two circuits) is stored as `pilot_ibm_kingston_*.json`.

## Verdict

* **Rollout savings.** Amplified sampling with a classical check saves rollouts against uniform classical
  sampling for short circuits. On November 27 this held for four circuits of up to three moves. On
  December 1 the relative-phase circuits raised the gain of 11 of 12 problems measured in the same job. The
  five-move problems C5 and N5M1 had already passed 1 with the reduced circuit on November 27 (1.07 and
  1.10) and reached 1.16 and 1.28 with relative-phase gates. Problems where most plans are feasible did not
  gain.
* **Controller.** At a planning horizon of 5 (November 27), device samples gave more constraint violations
  than classical sampling. At a horizon of 3 (December 1), they gave fewer at every budget, for example
  14.8% against 42.6% at six rollouts per step. The predictions written before the run matched within
  two standard errors. The adaptive sampler reached its lower violation rate at the cost of classical sampling.
* **Limits.** The horizon-3 result compares samplers at the same horizon and budget. Classical sampling with
  horizon 5 (11.4% at six rollouts) still did better than the device with horizon 3. The accepted samples
  are close to, but not exactly, uniform, and the update of one problem is measurably biased. Each
  configuration was measured on one day so far. All problems are small enough to solve exactly on a
  classical computer, and the comparisons count model evaluations, not time. No computational advantage
  is shown.

## November 27: the first study

![Device results of November 27](../figures/hardware.png)

(a) Measured gain of the 16 circuits in both scans against an ideal device, ordered by two-qubit gate count.
(b) Distance of the accepted samples from uniform against the bound for arbitrary noise.
(c) Constraint violations of the controller replay with stored device samples.

## What the measurements show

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

## December 1: relative-phase circuits and a shorter horizon

![Device results of December 1](../figures/hardware_dec1.png)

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

* 15 of 28 circuits saved rollouts by more than three standard errors, against 4 of 16 on November 27.
  By variant this is 9 of 12 relative-phase, 5 of 12 reduced and 1 of 4 standard circuits. The five-move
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

**Still to do.** The horizon-3 controller pools will be collected again on another day. The model is then
fitted on one day and evaluated on the other.

## What the controller experiment is

It is a classical replay. The shots of every circuit were collected first. The closed loop then runs on a
classical computer and takes, at each control step, the next unused shots of the circuit that belongs to the
current state and time. Every shot is used at most once within a run of 500 episodes, and the pools are
reused across the budgets and samplers. It is not a real-time loop with the processor, and it does not
measure latency. Replay episode counts do not add independent hardware measurements. Uncertainty
conditional on the stored pools does not include uncertainty from collecting new device samples.

## Standard and reduced circuits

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

The [circuit catalogue](../docs/circuits/README.md) has a drawing of every circuit and a table with
its size and its measured acceptance and gain. The [worked example](../docs/worked_example.md) follows
one reduced circuit gate by gate.

## Draw the circuits and the animation (no IBM account needed)

```bash
python hardware/draw_circuits.py                      # all drawings and the catalogue, about one minute
python hardware/make_walkthrough.py --frames          # the animation of one shot for N3M1
python hardware/make_walkthrough.py --problem C5      # the same for another problem of the scan
```

`draw_circuits.py` rewrites `docs/circuits/`. `make_walkthrough.py` writes `figures/circuit_walkthrough*.gif`
and, with `--frames`, one picture per step in `figures/walkthrough/`. Both scripts compare what they
draw with the circuit that the study uses and stop if they differ.

## Reproduce the analysis (no IBM account needed)

Run from the repository root after installing `requirements.txt`. The `report` command rewrites the selected JSON files and regenerates their figures. Use copies to preserve the archived results:

```bash
report_dir=$(mktemp -d)
cp results/hardware/scan_*.json results/hardware/loop_*.json "$report_dir/"
python hardware/run_study.py report "$report_dir"/*.json
python -m pytest tests/test_hardware.py
```

The recomputed files and figures are saved in the temporary directory. Acceptance, gain, and distances are deterministic for fixed counts. Resampling-based statistics can differ from the archived values when the code or numerical environment changes.

To regenerate the combined figure from the stored analyses, run `python hardware/make_figure.py`. This writes `figures/hardware.pdf` and `figures/hardware.png`.

## Run on a device (IBM Quantum account needed)

```bash
pip install -r hardware/requirements.txt
python hardware/run_ibm.py --save-account          # stores the API key in your home folder, hidden input
python hardware/run_study.py usage                 # processor time used so far
python hardware/run_study.py scan --fake model     # instant stand-in, shows the output format
python hardware/run_study.py scan --dry-run        # compile and estimate, submit nothing
python hardware/run_study.py scan                  # asks before submitting
python hardware/run_study.py loop
python hardware/run_study.py scan --suppress       # dynamical decoupling and gate twirling
python hardware/run_study.py scan --variant both --dry-run                 # lean and leanrp in one job
python hardware/run_study.py loop --horizon 3 --variant leanrp --dry-run   # shorter horizon, leanrp circuits
python hardware/run_study.py collect <job id>      # collect a job submitted earlier
python hardware/predict.py --horizon 3 --variant leanrp --scan-variant both   # predictions before a run
```

`predict.py` compiles the circuits of the next run exactly as `run_study.py` will, and predicts their
acceptance, gain and controller violation rates from the error per gate fitted to the stored scans. Run it
on the day of the device run, before submitting, and commit the file it writes. The run then uses the same
compiled circuits, so the comparison tests the noise model on circuits that it was not fitted to.
The model is a global white-noise approximation with one fitted number per scan. Its derivation and its limits are in the [FAQ](../docs/faq.md#what-is-the-noise-model-behind-the-predictions-and-where-does-it-come-from).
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

## Files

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

