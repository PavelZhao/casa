import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace

from reproduction import (accept_runs, MAIN_POLICIES, PUBLIC_RUN_FILES,
                          public_job_keys, public_workload, SEMI_SCENARIOS, EFFECT_N)


ROOT = Path(__file__).resolve().parents[1]
NB = json.loads((ROOT / "CASA_All_Experiments.ipynb").read_text())
FINAL = "".join(NB["cells"][-1]["source"])
# Pull the exact input names from the notebook, without running experiments.
names = {}
exec(FINAL[FINAL.index("synthetic_required ="):FINAL.index("if RUN_LOCAL_ACCEPTANCE:")], names)
REQUIRED = {suite: names[suite + "_required"] for suite in ("synthetic", "public")}


class FinalAcceptanceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.session = "current"
        self.modes = ("SMOKE", "SMOKE")
        self.seeds = (10, 1024)
        self.runs = {}

    def suite(self, name, mode, seed, *, session=None):
        rid = "run_" + name
        directory = self.root / f"CASA_{mode}_{rid}"
        directory.mkdir()
        stamp = dict(acceptance_session=session or self.session, suite=name, run_mode=mode,
                     run_id=rid, master_seed=seed)

        def put(file, obj):
            path = directory / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(obj))

        for file in REQUIRED[name]:
            put(file, {"dummy_artifact": file})
        if name == "synthetic":
            sentinel, prov, key = ".CASA_FINAL_SENTINEL.json", "STANDALONE_PROVENANCE.json", "file_hashes"
            seeds = list(range({"SMOKE": 1, "ITERATION": 8, "PAPER": 20}[mode]))
            episodes = 20000 if mode == "PAPER" else 1000
            put("EXPERIMENT_PLAN.json", dict(run_mode=mode, master_seed=seed, main_seeds=seeds,
                                            plan={"main_n": episodes}))
            put("final_config.json", dict(seeds=seeds, n_episodes=episodes))
            (directory / "main").mkdir()
            with (directory / "main/selection.csv").open("w", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(["seed"])
                writer.writerows((seed,) for seed in seeds)
            with (directory / "main/exact.csv").open("w", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(["seed", "policy"])
                writer.writerows((seed, policy) for seed in seeds
                                 for policy in (MAIN_POLICIES if mode == "PAPER" else MAIN_POLICIES[:2]))
            checks = {"freshness_check": "PASS"}
        else:
            sentinel, prov, key = "RUN_SENTINEL.json", "PROVENANCE.json", "output_hashes"
            integrity = dict(run_id=rid, master_seed=seed, integrity_status="PASS")
            counts = {}
            for stage, (filename, columns) in PUBLIC_RUN_FILES.items():
                keys = list(public_job_keys(mode, stage))
                counts[stage] = len(keys)
                with (directory / "tables" / filename).open("w", newline="") as handle:
                    writer = csv.writer(handle)
                    writer.writerow([*columns, "seed"])
                    writer.writerows((*key, seed) for seed, key in enumerate(keys))
            sizes, reps, _ = public_workload(mode)
            generated = sum(sizes) * len(SEMI_SCENARIOS) * reps + EFFECT_N * (counts["challenge"] + counts["effect"])
            for field, count in zip(
                ("semi_main_jobs","effect_jobs","challenge_jobs","total_audit_jobs","synthetic_rows",
                 "split_stability_jobs"), (counts["main"], counts["effect"], counts["challenge"],
                                          sum(counts.values()) - counts["split"], generated, counts["split"])
            ):
                for suffix in ("_actual", "_expected"):
                    integrity[field + suffix] = count
            put("EXPERIMENT_INTEGRITY.json", integrity)
            checks = {"experiment_integrity": integrity}
        put(sentinel, stamp)
        put(prov, {**stamp, **checks, key: {
            p.relative_to(directory).as_posix(): hashlib.blake2b(p.read_bytes()).hexdigest()
            for p in directory.rglob("*") if p.is_file() and p.name != prov}})
        self.runs[name] = (directory, stamp)
        return directory

    def final(self):
        scope = dict(RUN_LOCAL_ACCEPTANCE=True, OPEN_SOURCE_OUTPUT_ROOT=self.root, _CASA_SESSION=self.session,
                     _CASA_COMPLETED=self.runs, accept_runs=accept_runs,
                     SYNTHETIC_RUN_MODE=self.modes[0], PUBLIC_RUN_MODE=self.modes[1],
                     SYNTHETIC_MASTER_SEED=self.seeds[0], PUBLIC_MASTER_SEED=self.seeds[1],
                     display=lambda *_: None, pd=SimpleNamespace(
                        DataFrame=SimpleNamespace(from_dict=lambda data, **_: data)))
        exec(FINAL, scope)
        return json.loads(scope["manifest_path"].read_text())

    def test_default_final_cell_skips_acceptance(self):
        scope = {"RUN_LOCAL_ACCEPTANCE": False}
        exec(FINAL, scope)
        self.assertNotIn("manifest_path", scope)

    def test_both_smoke_complete_but_are_not_paper(self):
        self.suite("synthetic", "SMOKE", 10)
        self.suite("public", "SMOKE", 1024)
        result = self.final()
        self.assertFalse(result["paper_workload_eligible"])
        self.assertEqual(result["suites"]["public"]["mode"], "SMOKE")

    def test_full_paper_fixture_accepted(self):
        self.modes = ("PAPER", "PAPER")
        self.suite("synthetic", "PAPER", 10)
        self.suite("public", "PAPER", 1024)
        self.assertTrue(self.final()["paper_workload_eligible"])

    def test_mixed_workload_not_paper(self):
        self.modes = ("PAPER", "ITERATION")
        self.suite("synthetic", "PAPER", 10)
        self.suite("public", "ITERATION", 1024)
        self.assertFalse(self.final()["paper_workload_eligible"])

    def test_relabeling_smoke_via_final_cell_rejected(self):
        self.suite("synthetic", "SMOKE", 10)
        self.suite("public", "SMOKE", 1024)
        self.modes = ("PAPER", "PAPER")
        with self.assertRaisesRegex(RuntimeError, "stale run"):
            self.final()
        self.assertFalse(list(self.root.glob("CASA_ACCEPTANCE_*")))

    def test_old_directory_after_new_run_all_rejected(self):
        self.suite("synthetic", "SMOKE", 10, session="old")
        self.suite("public", "SMOKE", 1024)
        with self.assertRaisesRegex(RuntimeError, "stale run"):
            self.final()

    def test_legacy_and_missing_suite_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "Run both suites"):
            self.final()
        p = self.suite("synthetic", "SMOKE", 10)
        self.suite("public", "SMOKE", 1024)
        legacy = p / ".CASA_FINAL_SENTINEL.json"
        legacy.write_text(json.dumps({"run_id": "run_synthetic"}))
        with self.assertRaisesRegex(RuntimeError, "stale run"):
            self.final()

    def test_mutated_csv_and_changed_master_seed_rejected(self):
        p = self.suite("synthetic", "SMOKE", 10)
        self.suite("public", "SMOKE", 1024)
        self.seeds = (99, 1024)
        with self.assertRaisesRegex(RuntimeError, "stale run"):
            self.final()
        self.seeds = (10, 1024)
        (p / "main_exact_aggregate.csv").write_text("from another run")
        with self.assertRaisesRegex(RuntimeError, "output does not match"):
            self.final()

    def refresh_fixture_hashes(self, directory, *names):
        path = directory / "STANDALONE_PROVENANCE.json"
        prov = json.loads(path.read_text())
        for name in names:
            prov["file_hashes"][name] = hashlib.blake2b((directory / name).read_bytes()).hexdigest()
        path.write_text(json.dumps(prov))

    def paper_fixture(self):
        self.modes = ("PAPER", "PAPER")
        p = self.suite("synthetic", "PAPER", 10)
        self.suite("public", "PAPER", 1024)
        return p

    def replace_seeds(self, directory, seeds):
        for name, key in (("EXPERIMENT_PLAN.json", "main_seeds"), ("final_config.json", "seeds")):
            p = directory / name
            data = json.loads(p.read_text())
            data[key] = seeds
            p.write_text(json.dumps(data))
        self.refresh_fixture_hashes(directory, "EXPERIMENT_PLAN.json", "final_config.json")

    def test_twenty_identical_seeds_rejected(self):
        p = self.paper_fixture()
        self.replace_seeds(p, [123] * 20)
        with self.assertRaisesRegex(RuntimeError, "Duplicate CASA repetition seeds"):
            self.final()

    def test_distinct_count_but_invalid_seed_ids_rejected(self):
        p = self.paper_fixture()
        for bad in (True, 1.0, "123", -1, 2**32):
            with self.subTest(seed=bad):
                self.replace_seeds(p, list(range(19)) + [bad])
                with self.assertRaisesRegex(RuntimeError, "32-bit integer IDs"):
                    self.final()

    def test_valid_plan_but_duplicate_actual_selection_rejected(self):
        p = self.paper_fixture()
        file = p / "main/selection.csv"
        file.write_text("seed\n" + "0\n" * 20)
        self.refresh_fixture_hashes(p, "main/selection.csv")
        with self.assertRaisesRegex(RuntimeError, "each planned seed exactly once"):
            self.final()

    def test_valid_plan_but_missing_required_policy_rejected(self):
        p = self.paper_fixture()
        file = p / "main/exact.csv"
        txt = file.read_text().replace("19,CASA-V8-Deployed\n", "")
        file.write_text(txt)
        self.refresh_fixture_hashes(p, "main/exact.csv")
        with self.assertRaisesRegex(RuntimeError, "omit a required policy or seed"):
            self.final()

    def test_valid_plan_but_duplicate_exact_seed_policy_rejected(self):
        p = self.paper_fixture()
        file = p / "main/exact.csv"
        with file.open("a") as handle:
            handle.write("0,Behavior\n")
        self.refresh_fixture_hashes(p, "main/exact.csv")
        with self.assertRaisesRegex(RuntimeError, "Duplicate seed-policy"):
            self.final()

    def test_optional_policy_rows_and_paired_seeds_are_valid_in_smoke(self):
        p = self.suite("synthetic", "SMOKE", 10)
        self.suite("public", "SMOKE", 1024)
        file = p / "main/exact.csv"
        with file.open("a") as handle:
            handle.write("0,V8-Proposed-Before-Fallback\n0,Naive-FQE-Utility-Only\n")
        self.refresh_fixture_hashes(p, "main/exact.csv")
        self.assertFalse(self.final()["paper_workload_eligible"])

    def test_both_proposal_and_naive_are_required_for_every_paper_seed(self):
        p = self.paper_fixture()
        file = p / "main/exact.csv"
        original = file.read_text()
        for policy in MAIN_POLICIES[2:]:
            with self.subTest(policy=policy):
                file.write_text(original.replace(f"19,{policy}\n", ""))
                self.refresh_fixture_hashes(p, "main/exact.csv")
                with self.assertRaisesRegex(RuntimeError, "omit a required policy or seed"):
                    self.final()

    def test_public_job_rows_not_just_matching_totals(self):
        self.suite("synthetic", "SMOKE", 10)
        directory = self.suite("public", "SMOKE", 1024)
        provpath = directory / "PROVENANCE.json"
        prov = json.loads(provpath.read_text())
        for stage, (name, _) in PUBLIC_RUN_FILES.items():
            path = directory / "tables" / name
            original = path.read_text()
            data = list(csv.reader(original.splitlines()))
            for reason, row in (
                ("duplicate or unplanned job", [*data[1][:-1], data[2][-1]]),
                ("duplicate repetition seed", [*data[2][:-1], data[1][-1]]),
            ):
                with self.subTest(stage=stage, reason=reason):
                    with path.open("w", newline="") as handle:
                        csv.writer(handle).writerows([*data[:2], row, *data[3:]])
                    prov["output_hashes"]["tables/" + name] = hashlib.blake2b(path.read_bytes()).hexdigest()
                    provpath.write_text(json.dumps(prov))
                    with self.assertRaisesRegex(RuntimeError, reason):
                        self.final()
            path.write_text(original)
            prov["output_hashes"]["tables/" + name] = hashlib.blake2b(path.read_bytes()).hexdigest()
            provpath.write_text(json.dumps(prov))
        self.assertFalse(self.final()["paper_workload_eligible"])

    def test_original_paper_schedule_and_duplicate_generator(self):
        import ast
        import numpy as np
        from unittest.mock import Mock
        from typing import Tuple
        from reproduction import validate_seed_batch
        wrapper = ast.parse("".join(NB["cells"][14]["source"]))
        func = next(n for n in wrapper.body if isinstance(n, ast.FunctionDef)
                    and n.name == "_seed_schedule")
        context = dict(np=np, Tuple=Tuple, validate_seed_batch=validate_seed_batch)
        exec(compile(ast.Module(body=[func], type_ignores=[]), "<schedule>", "exec"), context)
        # Main + ablation + power + matrix + challenge + propensity + reserve.
        n = 20 + 10 + 10 + 10 + 20 + 10 + 20
        original = tuple(int(x) for x in np.random.default_rng(10).integers(
            1, 2**32 - 1, size=n, dtype=np.uint64))
        self.assertEqual(context["_seed_schedule"](10, n), original)
        self.assertEqual(len(set(original)), n)
        context["np"] = SimpleNamespace(uint64=np.uint64,
                                        random=SimpleNamespace(default_rng=lambda _: Mock(
                                            integers=lambda *a, **k: [7] * n)))
        with self.assertRaisesRegex(ValueError, "Duplicate CASA repetition seeds"):
            context["_seed_schedule"](10, n)

    def test_batch_rejects_duplicates_before_starting_any_run(self):
        import ast
        import __future__
        from unittest.mock import Mock
        from reproduction import validate_seed_batch
        wrapper = ast.parse("".join(NB["cells"][14]["source"]))
        func = next(n for n in wrapper.body if isinstance(n, ast.FunctionDef)
                    and n.name == "run_seed_batch")
        context = dict(validate_seed_batch=validate_seed_batch, Path=Path, v8=Mock())
        exec(compile(ast.Module(body=[func], type_ignores=[]), "<batch>", "exec",
                     flags=__future__.annotations.compiler_flag), context)
        cfg = SimpleNamespace(seeds=(7, 7), validate=lambda: None)
        with self.assertRaisesRegex(ValueError, "Duplicate CASA repetition seeds"):
            context["run_seed_batch"]("main", cfg, self.root, full_detail=True)
        context["v8"].run_one_seed_v8.assert_not_called()
        self.assertFalse((self.root / "main").exists())
