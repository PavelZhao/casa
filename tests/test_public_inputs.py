import ast
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import __future__
import pandas as pd
from typing import Mapping

from reproduction import verify_dataset


def cell(index, functions, **kwargs):
    source = json.loads((Path(__file__).resolve().parents[1] /
                         "CASA_All_Experiments.ipynb").read_text())["cells"][index]["source"]
    tree = ast.parse("".join(source))
    nodes = [stmt for stmt in tree.body if isinstance(stmt, ast.FunctionDef)
             and stmt.name in functions]
    context = dict(globals(), **kwargs)
    exec(compile(ast.Module(body=nodes,type_ignores=[]), "<public notebook cell>", "exec",
                 flags=__future__.annotations.compiler_flag), context)
    return context


class PublicInputsTest(unittest.TestCase):
    def test_counts_are_not_enough_for_full_task_structure(self):
        inspect = cell(20, ("inspect_record",))["inspect_record"]
        types = ["tutorial"] + ["individual"] * 3 + ["assisted"] * 6 + ["individual"] * 3
        rounds = [dict(roundType=t, trials=[None] * 20) for t in types]
        record = dict(id="trial", experimentData=dict(roundsData=rounds, recommendationType="high"))
        self.assertTrue(inspect(record)["full_task_structure"])
        rounds[1], rounds[4] = rounds[4], rounds[1]
        self.assertFalse(inspect(record)["full_task_structure"])
        rounds[1], rounds[4] = rounds[4], rounds[1]
        rounds[4]["trials"].append(rounds[5]["trials"].pop())
        self.assertFalse(inspect(record)["full_task_structure"])

    def test_duplicate_participants_rejected_before_flow_output(self):
        def unexpected_output(*args):
            self.fail("Wrote flow for duplicate participant IDs")
        parse = cell(20, ("inspect_record", "parse_public_human_records"),
                     save_csv=unexpected_output)["parse_public_human_records"]
        with self.assertRaisesRegex(ValueError, "unique, nonempty participant IDs"):
            parse([dict(id="p0"), dict(id="p0")])

    def test_current_notebook_cache_is_an_offline_input(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            artifact = Path("data_cache/ColourCombo_101_flagged.json")
            cached = root / "CASA_PUBLIC_HUMAN_SMOKE_previous" / artifact
            cached.parent.mkdir(parents=True)
            cached.write_bytes(b"[]")
            output = root / "CASA_PUBLIC_HUMAN_SMOKE_current"
            (output / artifact.parent).mkdir(parents=True)
            args = dict(PUBLIC_DATA_LOCAL_PATH=None, OPEN_SOURCE_OUTPUT_ROOT=root,
                        OUTPUT_DIR=output, AUTO_DOWNLOAD_PUBLIC_DATA=False, progress=lambda msg: None)
            digest = hashlib.blake2b(b"[]").hexdigest()
            acquire = cell(19, ("acquire_public_dataset",), **args,
                           PUBLIC_DATA_BLAKE2B=digest)["acquire_public_dataset"]
            path, source = acquire()
            self.assertEqual(path, output / artifact)
            self.assertEqual(path.read_bytes(), b"[]")
            self.assertIn("LOCAL_OR_CACHED_PUBLIC_DATA:", source)
            cached.write_bytes(b"[0]")
            with self.assertRaisesRegex(ValueError, "does not match"):
                acquire()
