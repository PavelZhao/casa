# CASA

Install `requirements.txt`, then open `CASA_All_Experiments.ipynb` in Jupyter.
In the first code cell, set both integer seeds, the full upstream data commit,
and the BLAKE2b digest of the intended JSON. Supply a local input path or enable
download. Run all cells in a fresh kernel. `PAPER` uses the full workload;
`SMOKE` is smaller.

Run tests with `python -m unittest discover -s tests -v`.
