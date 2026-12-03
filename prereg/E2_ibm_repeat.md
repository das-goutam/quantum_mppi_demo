# E2 pre-registration: repeat of the horizon-3 pool on IBM hardware

Status: **draft, fixed on 2026-12-02 before any new hardware data.** It becomes binding when you commit it to the repository
and push it, before the job is submitted. The commit time is the time of registration. Nothing below may change after
that except fields marked "filled in after the run".

## 1. Question

Does the reduction in constraint violations at horizon 3 replicate on a second acquisition, and does the hybrid rule beat
classical sampling without replacement at budgets 4 and 5? The original pool (job `dc787finj2vs73do0m00`, Dec 1, 2026) is
the only evidence so far, and the sensitivity analysis showed that the result depends on the acceptance of one circuit
(planning problem x2t2).

## 2. What is run (fixed)

| Item | Value |
|---|---|
| Device | `ibm_kingston`. If it is unavailable for more than 7 days, the least busy Heron device, named in the results before analysis |
| Circuits | the 24 relative-phase circuits of the horizon-3 controller, one iteration, as in pool H3 |
| Command | `python hardware/run_study.py loop --horizon 3 --variant leanrp` (default seed 2026, 8 compilation seeds, default shots, default error suppression off) |
| Dry run first | `python hardware/run_study.py loop --horizon 3 --variant leanrp --dry-run` (prints the processor-time estimate; submits nothing) |
| Expected size | 24 circuits, 208 executions, about 104000 shots, as in the original job |
| Repetitions | one job. A second job on another day is allowed only if registered here before the first job is analyzed |

The repository code is frozen at the commit that contains this file.

## 3. Analysis (fixed)

All analyses use the scripts of the TQE package without modification, on a copy of the new record.

* **Each-shot-once replay**, 500 episodes per sampler and budget, seeds as in `replay_lib.repo_seed`, 95% Clopper-Pearson
  intervals under the stationary model.
* **Plug-in replay**, 2x10^5 episodes per sampler and budget.
* **Bootstrap over the pool**, 100 resamples, as in `replay_analysis.py bootstrap`.
* Samplers: classical with and without replacement (from `baselines.json`, unchanged), device k = 1, device adaptive,
  hybrid (`hybrid_budget.py`). Budgets 3 to 9 and 12.
* Acceptance and uniformity of every circuit as in `report`.

## 4. Hypotheses and decision rules (fixed)

Reference values of classical sampling (2x10^5 episodes): without replacement 53.94, 43.54, 33.87, 23.35, 12.11 % at
B = 3, 4, 5, 6, 7. With replacement 39.72 % at B = 6.

| ID | Hypothesis | Endpoint | Supported if |
|---|---|---|---|
| H1 (primary) | Device k = 1 has fewer violations than sampling without replacement at B = 6 | each-shot-once replay, B = 6 | upper end of the 95% Clopper-Pearson interval < 23.35 % |
| H2 | Hybrid rule beats sampling without replacement at B = 4 | each-shot-once replay, B = 4 | upper end < 43.54 % |
| H3 | Hybrid rule beats sampling without replacement at B = 5 | each-shot-once replay, B = 5 | upper end < 33.87 % |
| H4 | Device k = 1 beats sampling with replacement at B = 6 | each-shot-once replay, B = 6 | upper end < 39.72 % |
| H5 (secondary) | Sampling without replacement wins at B = 8 (enumeration) | plug-in, hybrid at B = 8 | rate > 0 (expected to hold, recorded for completeness) |

H2 and H3 are tested only if H1 is supported (fixed sequence, so no multiplicity correction is needed for H1 to H3).
H4 is reported regardless.

Each result is reported as supported, not supported, or inconclusive (interval contains the reference value).

## 5. Predictions (fixed)

From the original pool (plug-in replay, 2x10^5 episodes): device k = 1 at B = 6: 13.2 %. Hybrid at B = 4, 5: 25.2 %, 21.2 %.
From the sensitivity analysis: if the acceptance of the x2t2 circuit is a, the predicted rate at B = 6 is 13.1 % (a = 0.62),
15.3 % (0.57), 18.8 % (0.50), 23.0 % (0.43). H1 is therefore expected to fail if a falls below about 0.45.

## 6. Results (filled in after the run, analysis of Dec 3, 2026)

| Field | Value |
|---|---|
| Commit of this file | `25629d4`, pushed before submission |
| Job identifier, submission time | `dc8gkmfm9nnc73d91ol0`, submitted 2026-12-03 01:21 (local), `ibm_kingston`, 24 circuits, 104000 shots |
| Analysis | `scripts/e2_analysis.py` of the Working Note 3 package, on a copy of the record. Each-shot-once rows at B = 6, 9, 12 reproduce the job's printed rows exactly |
| Device state | effective error 0.79 % per two-qubit gate, fit to the 24 circuits of the job (same fit for pool H3 on Dec 1: 0.61 %; scan C on Dec 1: 0.55 %). Four of 20 circuits with gain above one by 3 SE (Dec 1: four) |
| Acceptance of x2t2 | 0.509 +- 0.005 (Dec 1: 0.62). Gain 1.36 |
| H1 (primary) | **Supported.** Device k = 1, B = 6: 15.6 % [12.5, 19.1] < 23.35 % |
| H2 | **Supported.** Hybrid, B = 4: 28.4 % [24.5, 32.6] < 43.54 % |
| H3 | **Supported.** Hybrid, B = 5: 27.4 % [23.5, 31.5] < 33.87 % |
| H4 | **Supported.** Device k = 1, B = 6: 15.6 % [12.5, 19.1] < 39.72 % |
| H5 | **Holds as expected.** Hybrid at B = 8: 11.8 % [9.1, 15.0] each-shot-once, 13.1 % plug-in, against 0 % for enumeration |
| Prediction check | Sensitivity analysis predicted 18.8 % at an x2t2 acceptance of 0.50. Observed plug-in rate at 0.51: 19.2 % (bootstrap 95 % range 18.0 to 20.3) |
| Deviations from this plan | None. Additional, not registered: hybrid at B = 7 is now worse than sampling without replacement (plug-in 14.1 % against 12.1 %); on Dec 1 it was better (9.1 %) |
