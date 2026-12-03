# CASA

Install `requirements.txt`, then open `CASA_All_Experiments.ipynb` in Jupyter.
The first code cell defaults to seed `10` for the synthetic suite and `1024`
for the public-data suite. Both can be overridden. Supply the published input JSON
locally or enable download from the pinned upstream revision. Run all cells in a fresh kernel. `PAPER` uses the full workload;
`SMOKE` is smaller.

For synthetic cross-screen runs, freeze the candidate policies and test plans in both directions before either held-out audit; then apply them to the opposite halves. The endpoint challenges use the same freeze-before-audit order. Seeds, thresholds and output fields are unchanged.

Run tests with `python -m unittest discover -s tests -v`.
