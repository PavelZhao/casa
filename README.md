# CASA

Install `requirements.txt`, then open `CASA_All_Experiments.ipynb` in Jupyter.
The first code cell defaults to seed `10` for the synthetic suite and `1024`
for the public-data suite. Both can be overridden. Supply the published input JSON
locally or enable download from the pinned upstream revision. Run all cells in a fresh kernel. `PAPER` uses the full workload;
`SMOKE` is smaller.

Run tests with `python -m unittest discover -s tests -v`.
