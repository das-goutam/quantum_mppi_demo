# Experiments on IBM Quantum hardware

[Overview](../README.md) · [Method](../docs/how_it_works.md) · [Worked example](../docs/worked_example.md) · [Questions and answers](../docs/faq.md) · [Circuit catalogue](../docs/circuits/README.md) · [Code guide](../docs/code_guide.md) · [All experiment results](../docs/experiments.md)

The sampler was run on `ibm_kingston` (156 qubits) on November 27, 2026.
This folder holds the scripts, and `results/hardware/` holds the raw measurement counts and the analysis.
Three jobs make up the study, 523,968 shots in total.

| Record | IBM job | Shots | Content |
|---|---|---:|---|
| Scan A | `dc4i5llhdvas73bpq700` | 207,000 | 16 amplified circuits, horizons 2 to 5, 21 to 410 two-qubit gates |
| Scan B | `dc4iajanj2vs73dk6qbg` | 211,968 | the same circuits with dynamical decoupling and gate twirling |
| Controller pools | `dc4i7u6q4uuc73a8tp0g` | 105,000 | the circuit of every planning problem of the 18-step task |

An earlier pilot job (`dc4hkmdhdvas73bppe1g`, 24,000 shots, two circuits) is stored as `pilot_ibm_kingston_*.json`.

![Device results](../figures/hardware.png)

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
  uses a fitted acceptance parameter for each circuit to compare predicted and observed replay performance.

No computational advantage is shown. Every instance here is solved exactly by a classical recursion.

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
the device model of `ibm_kingston`, the ten scan circuits with one iteration need 12 to 202 two-qubit
gates, against 21 to 229 for `lean`. **These circuits have not been run on a device.** All stored
results use `lean` and `full`.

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
on the day of the device run, before submitting, and keep the file it writes. The run then uses the same
compiled circuits, so the comparison tests the noise model on circuits that it was not fitted to.

The scan used 60 s and the controller pools 32 s of processor time. Each real run prints an estimate,
asks before it submits, and caps the job. The API key is never written into this repository.

`scan --variant` selects the reduced circuits (`lean`, `leanrp` or `both`). `loop --horizon` sets the
planning horizon of the controller (2 to 5) and `loop --variant` its circuit. The defaults reproduce the
stored runs. A shorter horizon is a different control problem, so its results compare with classical
sampling at the same horizon only.

## Files

| File | Purpose |
|---|---|
| `run_study.py` | the scan, the controller pools, the analysis and the replay |
| `run_ibm.py` | the pilot run of two standard circuits, and `--save-account` |
| `make_figure.py` | the figure above |
| `draw_circuits.py` | drawings of every circuit and the circuit catalogue in `docs/circuits/` |
| `make_walkthrough.py` | the animation of one shot, stage by stage |
| `predict.py` | predictions for the next device run, written before the run |
| `../results/hardware/scan_*.json`, `loop_*.json` | plan, raw counts per execution, and analysis of each job |
| `../results/hardware/job_*.json` | what was submitted (circuits, masks, gate counts, options) |

