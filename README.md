# CASA

Install `requirements.txt`, then open `CASA_All_Experiments.ipynb` in Jupyter.

Select `EXPLORE` and set the simulation seed, public-audit seed, full upstream
data commit and BLAKE2b digest in the first code cell. Supply the local input
path or enable download. Input bytes are checked before parsing.

Run tests with `python -m unittest discover -s tests -v`.
