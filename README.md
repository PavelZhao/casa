# CASA experiments

Install `requirements.txt`, then open `CASA_All_Experiments.ipynb` with Jupyter.
Run tests with `python -m unittest discover -s tests -v`.

The default `EXACT` mode stops before installing packages, downloading inputs or
running experiments. Exact reproduction of CSCWD #2165 is not yet established:
the historical seed/configuration records recovered so far are not verified as
those producing the submitted tables. Do not replace them with new seeds.

For a new experiment, explicitly select `EXPLORE`, set both integer seeds, pin the
[upstream public dataset](https://github.com/orsiszocs/global-vs-local-ai-advice)
to a full commit ID and set its expected BLAKE2b digest. Set the local input path
or explicitly enable download. Both downloaded and local/cached bytes are checked
before parsing. `SMOKE` checks execution; `PAPER` selects workload size only and
does not claim historical table reproduction. Use a fresh kernel.

No input data or saved results are distributed. Runtime outputs stay in the
ignored `outputs/` directory. Dataset terms belong to the upstream authors.
