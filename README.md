# CASA

CASA evaluates whether a candidate policy can replace a baseline in human–AI decision support. It freezes the candidate and its audit plan on one data split, then checks outcomes and intervention opportunity on the held-out split before authorizing deployment.

This repository ships code, experiment settings, and instructions, not datasets, model weights, logs, or experimental results.

## Run the notebook

From the repository root:

```bash
python -m pip install -r requirements.txt
python -m jupyterlab CASA_All_Experiments.ipynb
```

The first code cell sets the run modes and seeds. Both suites default to `PAPER` mode, with seed `10` for controlled simulation and `1024` for the public-data suite. Use `SMOKE` for a smaller run or `ITERATION` for an intermediate workload.

For the public-data suite, place `ColourCombo_101_flagged.json` beside the notebook, in `data/` or `public_data/`, or set `PUBLIC_DATA_LOCAL_PATH_OVERRIDE`. To retrieve the pinned upstream file instead, set `OPEN_SOURCE_AUTO_DOWNLOAD_PUBLIC_DATA = True`. Restart the kernel and run all cells in order. The notebook writes a separate output directory for each suite under `outputs/` by default. Results are written directly to those folders. The cross-suite manifest is optional (`RUN_LOCAL_ACCEPTANCE = True`); it is not required to run the experiments.

## Experiments

- **Controlled simulation.** Run the policy comparison, component ablations, sample-size and coverage sweeps, endpoint tests, and logging-propensity stress tests.
- **Public-data analysis.** Run randomized-assignment comparisons, two-direction audits, and the screening-only diagnostic. The diagnostic fits preprocessing on the screening split and applies it to the held-out split.
- **Semi-synthetic validation.** Vary sample size and injected effect, and run endpoint tests on generated participants.

