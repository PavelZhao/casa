# CASA

CASA evaluates whether a candidate policy can replace a baseline in human–AI decision support. It freezes the candidate and its audit plan on one data split, then checks outcomes and intervention opportunity on the held-out split before authorizing deployment.

## Run the notebook

From the repository root:

```bash
python -m pip install -r requirements.txt
python -m jupyterlab CASA_All_Experiments.ipynb
```

The first code cell sets the run modes and seeds. Both suites default to `PAPER` mode, with seed `10` for controlled simulation and `1024` for the public-data suite. Use `SMOKE` for a smaller run or `ITERATION` for an intermediate workload.

For the public-data suite, place `ColourCombo_101_flagged.json` beside the notebook, in `data/` or `public_data/`, or set `PUBLIC_DATA_LOCAL_PATH_OVERRIDE`. To retrieve the pinned upstream file instead, set `OPEN_SOURCE_AUTO_DOWNLOAD_PUBLIC_DATA = True`. Restart the kernel and run all cells in order. The notebook writes a separate output directory for each suite under `outputs/` by default.

## Experiments

- **Controlled simulation (Part I).** Runs the main policy comparison, ablations, sample-size and coverage sweeps, endpoint challenges, and logging-propensity stress tests. Both candidates and their test plans are frozen before either held-out audit. Outputs include `main_exact_aggregate.csv`, `ablation_summary.csv`, `paired_power.csv`, the parameter-sweep CSVs, `endpoint_challenge_summary.csv`, and `propensity_claim_ladder.csv`.
- **Public-data retrospective analysis (Part II).** Runs randomized-assignment comparisons and two-direction audits on the primary and sensitivity cohorts. The separate screening-only diagnostic fits the burden scale, group cutoffs, and missing-value fills on each screening half and applies them unchanged to its audit half. Group cutoffs can differ by direction. Outputs are in `tables/` under `PUBLIC_*`, including `PUBLIC_*_SCREEN_ONLY_DIRECTIONS.csv` and `PUBLIC_*_SCREEN_ONLY_ENDPOINTS.csv`.
- **Semi-synthetic validation (Part II).** Varies sample size and injected effect, and runs forced endpoint challenges on generated participants. Outputs are in `tables/` under `SEMISYNTHETIC_*` and in `figures/SEMISYNTHETIC_POWER_V4.png`.

Run the unit tests with `python -m unittest discover -s tests -v`.
