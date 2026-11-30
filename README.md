# CASA: Coverage-Aware Authorization of Adaptive AI Assistance

This repository contains the executable experiment notebook for **Coverage-Aware Authorization of Adaptive AI Assistance for Human–AI Decision Support** (CASA). CASA fits candidate assistance policies on one half of the logged episodes and audits them on the other before deciding whether to replace the baseline policy.

## Run the experiments

```bash
python -m pip install -r requirements.txt
jupyter lab CASA_All_Experiments.ipynb
```

Use a fresh Python kernel and run all cells. The first configuration cell selects the controlled and public-data suites. Both default to `PAPER`. Set both to `SMOKE` for a short pipeline check, and set the two master seeds explicitly for repeatable reruns. Each run writes its own output directories, tables, plots, and manifest.

| Notebook section | Outputs |
| --- | --- |
| Controlled simulation | Main comparison, ablations, safety challenges, coverage and power sweeps, and propensity stress tests |
| Retrospective human-data audit | Participant-level advice comparison, primary and sensitivity cohorts, and held-out authorization |
| Semi-synthetic experiments | Sample-size and effect sweeps, plus targeted violation challenges |

The notebook obtains the public-data input from the [original study repository](https://github.com/orsiszocs/global-vs-local-ai-advice), or reads a local copy specified in the configuration. The upstream dataset is not redistributed here and remains subject to its source terms.
