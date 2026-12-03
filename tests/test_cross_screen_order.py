import ast
import json
from pathlib import Path
import unittest


class CrossScreenOrderTest(unittest.TestCase):
    def test_both_plans_freeze_before_either_audit(self):
        notebook = Path(__file__).resolve().parents[1] / "CASA_All_Experiments.ipynb"
        cells = json.loads(notebook.read_text(encoding="utf-8"))["cells"]
        cell = next("".join(c["source"]) for c in cells
                    if "".join(c["source"]).startswith("# Embedded CASA-V8 implementation"))
        assignment = next(n for n in ast.parse(cell).body
                          if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "_V8_SOURCE" for t in n.targets))
        module = ast.parse(ast.literal_eval(assignment.value))
        cross = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == "audit_cross_screen_v8")
        log = []

        def freeze(screen, cfg, seed, direction):
            log.append(("freeze", screen, direction))

            def apply(audit):
                log.append(("audit", audit, direction))
                return (screen, audit)
            return apply

        namespace = {"freeze_direction_v8": freeze}
        exec(compile(ast.Module(body=[cross], type_ignores=[]), "<cross-screen>", "exec"), namespace)
        self.assertEqual(namespace["audit_cross_screen_v8"]("A", "B", {}, 10), [("A", "B"), ("B", "A")])
        self.assertEqual(log, [("freeze", "A", "A_to_B"), ("freeze", "B", "B_to_A"),
                               ("audit", "B", "A_to_B"), ("audit", "A", "B_to_A")])
