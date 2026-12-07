# CASA

Install `requirements.txt`, then open `CASA_All_Experiments.ipynb` in Jupyter.
The first code cell defaults to seed `10` for the synthetic suite and `1024`
for the public-data suite. Both can be overridden. Supply the published input JSON
locally or enable download from the pinned upstream revision. Run all cells in a fresh kernel. `PAPER` uses the full workload;
`SMOKE` is smaller.

For synthetic cross-screen runs, freeze the candidate policies and test plans in both directions before either held-out audit; then apply them to the opposite halves. The endpoint challenges use the same freeze-before-audit order. Seeds, thresholds and output fields are unchanged.

### Manuscript experiments

| Manuscript item | Notebook entry and generated files |
| --- | --- |
| Table I, controlled simulation | Part I main study: `main_exact_aggregate.csv` and `main/exact.csv` |
| Table II, ablations | Part I ablations: `ablation_summary.csv`; compliance uses exact outcome and opportunity criteria for each variant |
| Table III, sample size, effect and coverage | Part I nested power and parameter sweeps: `paired_power.csv`, `effect_scale_matrix.csv`, `behavior_skew_matrix.csv`, `group_prevalence_matrix.csv`, `minority_action_support_matrix.csv` |
| Sec. VI-B, falsification and propensity error | Part I endpoint challenges and propensity ladder: `endpoint_challenge_summary.csv`, `propensity_claim_ladder.csv`; the bounded-error legacy AIPW audit applies Eq. (9) |
| Table IV and strict retrospective audit | Part II: `tables/PUBLIC_{PAPER97,STATUS1_92}_RANDOMIZED_COMPARISONS.csv`, each cohort's `CASA_DIRECTION_SUMMARY` and `CASA_ENDPOINTS` exports |
| Fig. 2 and Sec. VI-D, semi-synthetic validation | Part II: `figures/SEMISYNTHETIC_POWER_V4.png`, `tables/SEMISYNTHETIC_AUTHORIZATION_SUMMARY.csv`, `tables/SEMISYNTHETIC_EFFECT_SUMMARY.csv`, `tables/SEMISYNTHETIC_FORCED_AUDITOR_CHALLENGE_SUMMARY.csv` |

Part II also exports `PUBLIC_*_SCREEN_ONLY_{DIRECTIONS,ENDPOINTS}.csv`.
This separate diagnostic fits the burden scale, grouping cutoffs, and missing-value
fills on each screening half and applies them unchanged to its audit half.
Grouping cutoffs can differ by direction. The original manuscript-protocol files
keep their existing names. The public-data summaries are retrospective under
nominal assignment probabilities.

Within each half, CASA ranks candidates using the screening data. If both frozen candidates pass, a separate prespecified screen-only tie-break selects the deployment direction.

Run tests with `python -m unittest discover -s tests -v`.
