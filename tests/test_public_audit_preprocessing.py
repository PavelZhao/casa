import itertools
import json
import math
from pathlib import Path
from typing import Any, Dict, Iterable, Mapping, Optional, Sequence
import unittest

import numpy as np
import pandas as pd


def load_implementation():
    notebook = Path(__file__).resolve().parents[1] / "CASA_All_Experiments.ipynb"
    cells = json.loads(notebook.read_text(encoding="utf-8"))["cells"]
    code = next("".join(c["source"]) for c in cells
                if "def fit_public_audit_preprocessing" in "".join(c["source"]))
    namespace = dict(globals(), GATE_GRID=[0.25], SHRINKAGE=1.0, UTILITY_MARGIN=0.0,
                     OVERRELIANCE_TOL=0.12, BURDEN_TOL=0.12, GROUP_UTILITY_TOL=0.04,
                     BETTING_C=0.95, E_MIXTURE_SIZE=16)
    exec(compile(code, "<CASA public-audit cell>", "exec"), namespace)
    return namespace


class PublicAuditPreprocessingTest(unittest.TestCase):
    def setUp(self):
        self.impl = load_implementation()
        self.df = pd.DataFrame({
            "pre_score": np.linspace(.1,.9,80),
            "age": np.linspace(23,63,80)[np.random.default_rng(13).permutation(80)],
            "time_per_trial_seconds": np.tile([4, 5, 6, 7], 20).astype(float),
            "usefulness": .8,
            "utility": np.tile([.2, .8, .2, .8], 20),
            "overreliance_proxy": .2,
            "action": np.tile([0, 1, 0, 1], 20),
            "burden_proxy": np.nan,
        })

    def test_direction_plan_does_not_depend_on_held_out_rows(self):
        seed=29
        perm=np.random.default_rng(seed).permutation(len(self.df))
        half=len(perm)//2
        run=self.impl["screen_only_public_audit"]
        original=run(self.df,seed)
        for direction,opposite,held in [
            ("A_to_B","B_to_A",perm[half:]),("B_to_A","A_to_B",perm[:half]),
        ]:
            edited=self.df.copy()
            edited.loc[held,"pre_score"]+=.05
            edited.loc[held,"age"]+=7
            edited.loc[held,"time_per_trial_seconds"]=100.0
            edited.loc[held[::3],"utility"]=np.nan
            edited.loc[held,"burden_proxy"]=.99
            changed=run(edited,seed)
            orig=original[direction]
            got=changed[direction]
            self.assertTrue(orig["candidate_found"])
            for key in ("screen_preprocessing","candidate_found","mode","gate","mapping","screen_rank"):
                self.assertEqual(orig[key],got[key])
            self.assertNotEqual(original[opposite]["screen_preprocessing"],
                                changed[opposite]["screen_preprocessing"])
            self.assertFalse(got["prospective_authorization_validated"])

    def test_held_out_missingness_uses_frozen_fills(self):
        fit=self.impl["fit_public_audit_preprocessing"](self.df)
        held=self.df.head(2).copy()
        held[["utility","overreliance_proxy","time_per_trial_seconds","usefulness"]]=np.nan
        projected=self.impl["apply_public_audit_preprocessing"](held,fit)
        for col,value in fit["fills"].items():
            self.assertTrue(np.allclose(projected[col],value))

    def test_missing_screen_inputs_abstain(self):
        self.df["time_per_trial_seconds"]=np.nan
        for direction in self.impl["screen_only_public_audit"](self.df,29).values():
            self.assertFalse(direction["authorized"])
            self.assertEqual(direction["failure"],"missing screen preprocessing inputs")


if __name__=="__main__":
    unittest.main()
