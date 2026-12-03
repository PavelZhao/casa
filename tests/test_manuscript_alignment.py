import ast
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

import numpy as np
import pandas as pd


def functions(marker, names, namespace):
    nb = Path(__file__).resolve().parents[1] / "CASA_All_Experiments.ipynb"
    cells = json.loads(nb.read_text(encoding="utf-8"))["cells"]
    cell = next("".join(c["source"]) for c in cells if "".join(c["source"]).startswith(marker))
    assignment = next(n for n in ast.parse(cell).body if isinstance(n, ast.Assign))
    definitions = ast.parse(ast.literal_eval(assignment.value)).body
    keep = [n for n in definitions if isinstance(n, ast.FunctionDef) and n.name in names]
    if len(keep) != len(names):
        raise AssertionError(names)
    import __future__
    exec(compile(ast.Module(body=keep, type_ignores=[]), "<CASA subset>", "exec", flags=__future__.annotations.compiler_flag, dont_inherit=True), namespace)
    return namespace


class ManuscriptAlignmentTest(unittest.TestCase):
    def test_equation_nine_includes_all_discounted_remaining_ranges(self):
        v3 = SimpleNamespace(discount_sum=lambda n, gamma: sum(gamma ** j for j in range(n)))
        ns = functions("# Embedded CASA-V8 implementation", {"manuscript_propensity_bias_v8"}, {"v3": v3})
        fn = ns["manuscript_propensity_bias_v8"]
        cfg = SimpleNamespace(horizon=3, gamma=0.5, gate_max=0.25, signal_step_bounds={"u": (-1.0, 1.0)})
        self.assertAlmostEqual(fn("u", cfg, 0.2), 0.275)
        self.assertEqual(fn("u", cfg, 0.0), 0.0)

    def test_both_proposal_and_deployed_require_true_opportunity(self):
        def behavior(env, cfg, group=None):
            return {"utility": 0.0, "overreliance": 0.0, "burden": 0.0}

        def values(env, candidate, cfg, group=None):
            # Same acceptable outcomes for both, but one selected group has no access.
            opportunity = {"proposal": 0.04, "selected": 0.04}[candidate]
            if candidate == "selected" and group == 1:
                opportunity = 0.0
            return {"utility": 0.03, "overreliance": 0.0, "burden": 0.0,
                    "intervention_probability": opportunity}

        def outcome_truth(overall, groups, cfg):
            return True

        v3 = SimpleNamespace(exact_behavior_values=behavior)
        oracle_ns = functions("# Embedded CASA-V6 implementation", {"exact_full_authorization_truth"},
                              {"v3": v3, "pd": pd, "np": np,
                               "v5": SimpleNamespace(exact_safety_truth_v5=outcome_truth),
                               "exact_one_intervention_values_v6": values})
        v6 = SimpleNamespace(exact_one_intervention_values_v6=values,
                             exact_full_authorization_truth=oracle_ns["exact_full_authorization_truth"])
        ns = functions("# Embedded CASA-V8 implementation", {"_exact_tables_v8"}, {"v3": v3, "v6": v6, "pd": pd})
        cfg = SimpleNamespace(signal_cols=("utility", "overreliance", "burden"),
                              scenario="fixture", min_intervention_probability=0.02,
                              min_group_intervention_probability=0.002, max_group_opportunity_gap=0.08)
        proposal = {"candidate": "proposal", "model": None}
        selected = {"candidate": "selected", "model": None}
        _, _, truth = ns["_exact_tables_v8"](None, proposal, selected, cfg, 10)
        self.assertTrue(truth["oracle_proposed_safe"])
        self.assertFalse(truth["oracle_selected_safe"])
