# Results

**View:** **Folder pages** | [Everything on one page](../ONE_PAGE.md#part-results)

Everything in this folder is written by the scripts in `examples/`. `python run_all.py` regenerates it.
The random seeds are fixed, so a rerun with the same package versions reproduces the numbers.

| File | Written by | Content |
|---|---|---|
| `01_show_circuit.txt`, `circuit.json` | `01_show_circuit.py` | The planning problem, the rollout circuit as text, gate counts before and after compilation |
| `02_single_update.txt`, `single_update.json` | `02_single_update.py` | Amplitudes after each stage, acceptance against theory, shot counts on the feasible plans, error of one MPPI update |
| `03_closed_loop.txt`, `closed_loop_episode.json` | `03_closed_loop.py` | One episode printed step by step for the classical and the quantum sampler |
| `04_benchmark.txt`, `benchmark.json` | `04_benchmark.py` | Violation rate, steps without a verified sample, and mean cost, for six samplers and five budgets |
| `05_noise_study.txt`, `noise_study.json` | `05_noise_study.py` | Acceptance and saving against the gate error, for depth 1 and depth 2 |

The pictures are in [`../figures`](../figures).

## How to read `benchmark.json`

```
episodes               episodes per entry
budgets                rollout evaluations per control step
samplers.<name>.failed                 fraction of episodes with a constraint violation, one value per budget
samplers.<name>.failed_se              its standard error
samplers.<name>.steps_without_sample   fraction of control steps in which no proposal passed the check
samplers.<name>.mean_cost              mean cost of the episodes without violation
```

## hardware/

Raw counts and analysis of the runs on `ibm_kingston`, written by `hardware/run_study.py`. See `hardware/README.md`.

| File | Content |
|---|---|
| `scan_ibm_kingston_20261127_012725.json` | scan A, November 27 |
| `scan_ibm_kingston_20261127_013741.json` | scan B, November 27, with dynamical decoupling and gate twirling |
| `loop_ibm_kingston_20261127_013153.json` | controller pools, horizon 5, November 27 |
| `prediction_ibm_kingston_20261201_031413.json` | predictions for the two runs of December 1, committed before they ran |
| `scan_ibm_kingston_20261201_031758.json` | scan C, December 1, reduced and relative-phase circuits |
| `loop_ibm_kingston_20261201_032216.json` | controller pools, horizon 3, relative-phase circuits, December 1 |
| `loop_ibm_kingston_20261203_012105.json` | pre-registered repeat of the horizon-3 pools, December 3 ([pre-registration](../prereg/E2_ibm_repeat.md)) |
| `job_*.json` | what was submitted in each job |
| `pilot_ibm_kingston_20261127_005138.json` | the pilot run of two standard circuits |
