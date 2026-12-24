# CASA

## Environment and installation

Use a Python environment with JupyterLab. From the repository root:

~~~sh
python -m pip install -r requirements.txt
python -m jupyterlab CASA_All_Experiments.ipynb
~~~

For the public-data experiments, put `ColourCombo_101_flagged.json` beside the notebook or set `PUBLIC_DATA_LOCAL_PATH_OVERRIDE` to the local file. To fetch the upstream dataset from the notebook, set `OPEN_SOURCE_AUTO_DOWNLOAD_PUBLIC_DATA = True`.

## Run experiments

Open the notebook with the environment you installed above, restart the kernel, and run all cells. The notebook contains:

- **Controlled simulation:** Policy comparisons, component ablations, sample-size and coverage sweeps, endpoint tests, and logging-propensity stress tests.
- **Public-data analysis:** Randomized-assignment comparisons, two-direction audits, and a screening-only diagnostic.
- **Semi-synthetic validation:** Sample-size and injected-effect sweeps and endpoint tests on generated participants.

For the paper settings, leave `SYNTHETIC_RUN_MODE` and `PUBLIC_RUN_MODE` at `"PAPER"`, with master seeds 10 and 1024 respectively. `"SMOKE"` runs a smaller example and is not the paper configuration.
