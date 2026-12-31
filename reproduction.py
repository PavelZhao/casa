"""Input guards for CASA notebook runs. Never infer historical run settings."""
import hashlib
from itertools import product
import re
from pathlib import Path

PUBLIC_DATA_REVISION = '986daa7f90fa558876db78ba4303fd274e86dd26'
PUBLIC_DATA_BLAKE2B = 'debce34129da0c6bb0eb7eb6c3b47fc11e71a7fa726210f9dd0222de621c2db50db495ba5ed642aaa4832a5f50a19f5e9fe984dbecdc824afc43e86e04045f41'


def configure(synthetic_seed, public_seed, revision, digest):
    for seed in (synthetic_seed, public_seed):
        if type(seed) is not int or not 0 <= seed < 2**64:
            raise ValueError("Both master seeds must be explicit nonnegative integers below 2**64")
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Pin the public dataset to a full upstream commit ID")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{128}", digest):
        raise ValueError("Provide the BLAKE2b digest of the intended public input bytes")
    return ("https://raw.githubusercontent.com/orsiszocs/global-vs-local-ai-advice/"
            + revision + "/analysis/data/ColourCombo_101_flagged.json")


def verify_dataset(path, expected):
    actual = hashlib.blake2b(Path(path).read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError("Public dataset content does not match the configured version")
    return actual


def holm_adjust(p_values):
    """Holm step-down adjustment, with results in the original order."""
    values = [float(p) for p in p_values]
    if any(not 0 <= p <= 1 for p in values):
        raise ValueError("p-values must be finite and between zero and one")
    adjusted = [0.0] * len(values)
    cumulative_max = 0.0
    for rank, index in enumerate(sorted(range(len(values)), key=values.__getitem__)):
        cumulative_max = max(cumulative_max, min(1.0, (len(values) - rank) * values[index]))
        adjusted[index] = cumulative_max
    return adjusted


def validate_seed_batch(seeds, expected_count=None):
    """Validate distinct RNG seeds in a single repetition batch."""
    if (not isinstance(seeds, (list, tuple)) or not seeds
            or any(type(seed) is not int or not 0 <= seed < 2**32 for seed in seeds)):
        raise ValueError("CASA repetition seeds must be nonempty 32-bit integer IDs")
    if expected_count is not None and len(seeds) != expected_count:
        raise ValueError(f"Expected {expected_count} repetition seeds, got {len(seeds)}")
    if len(set(seeds)) != len(seeds):
        raise ValueError("Duplicate CASA repetition seeds are not independent repetitions")
    return tuple(seeds)


MAIN_POLICIES = ("Behavior", "CASA-V8-Deployed",
                 "V8-Proposed-Before-Fallback", "Naive-FQE-Utility-Only")


def validate_main_seed_results(seeds, selection, exact, *, require_all_policies=False):
    """Check one selection and one required policy row per planned seed.

    Exact results are paired by seed: distinct policies may legitimately share
    a seed. Proposal/naive rows may be absent only for non-PAPER workloads.
    """
    expected = set(validate_seed_batch(seeds))

    def seed_id(value):
        if isinstance(value, str) and re.fullmatch(r"(?:0|[1-9][0-9]*)", value):
            value = int(value)
        if type(value) is not int or value not in expected:
            raise ValueError("Missing, invalid or unplanned seed in CASA main results")
        return value

    selected = [seed_id(row.get("seed")) for row in selection]
    if len(selected) != len(expected) or set(selected) != expected:
        raise ValueError("CASA main selection must contain each planned seed exactly once")
    keys = set()
    for row in exact:
        key = (seed_id(row.get("seed")), row.get("policy"))
        if key[1] not in MAIN_POLICIES:
            raise ValueError("Unknown policy in CASA main exact results")
        if key in keys:
            raise ValueError("Duplicate seed-policy row in CASA main exact results")
        keys.add(key)
    required = set(product(expected, MAIN_POLICIES if require_all_policies else MAIN_POLICIES[:2]))
    if not required.issubset(keys):
        raise ValueError("CASA main exact results omit a required policy or seed")


SEMI_SCENARIOS = ("beneficial", "zero_effect", "overreliance_trap", "burden_trap")
EFFECT_GRID = (0.00, 0.01, 0.02, 0.04, 0.06, 0.08, 0.10)
EFFECT_N = 1600
PUBLIC_CHALLENGES = ("protected_group_harm", "overreliance_only", "burden_only")


def public_workload(mode):
    # (sample-size grid, semi-synthetic repetitions, split-stability repetitions)
    return {
        "SMOKE": ((100, 400), 2, 2),
        "ITERATION": ((100, 200, 400, 800, 1600, 3200), 10, 5),
        "PAPER": ((100, 200, 400, 800, 1600, 3200, 6400), 25, 20),
    }[mode]


PUBLIC_RUN_FILES = {
    "main": ("SEMISYNTHETIC_AUTHORIZATION_RUNS.csv", ("n", "scenario", "rep")),
    "effect": ("SEMISYNTHETIC_EFFECT_RUNS.csv", ("n", "effect", "rep")),
    "challenge": ("SEMISYNTHETIC_FORCED_AUDITOR_CHALLENGES.csv", ("challenge", "rep")),
    "split": ("PUBLIC_CASA_SPLIT_STABILITY_NON_AUTHORITATIVE.csv", ("cohort", "rep")),
}


def public_job_keys(mode, stage):
    sizes, repetitions, splits = public_workload(mode)
    return {
        "main": lambda: product(sizes, SEMI_SCENARIOS, range(repetitions)),
        "effect": lambda: product((EFFECT_N,), EFFECT_GRID, range(repetitions)),
        "challenge": lambda: product(PUBLIC_CHALLENGES, range(repetitions)),
        "split": lambda: product(("PAPER97",), range(splits)),
    }[stage]()


def validate_public_job_rows(mode, stage, rows):
    expected = {tuple(map(str, key)) for key in public_job_keys(mode, stage)}
    _, cols = PUBLIC_RUN_FILES[stage]
    keys, seeds = set(), set()
    for row in rows:
        key = tuple(str(row.get(col)) for col in cols)
        if key not in expected or key in keys:
            raise ValueError(f"Public {stage}: duplicate or unplanned job {key}")
        seed = str(row.get("seed"))
        # Challenge generation adds up to 202 to the generated 32-bit seed.
        if not re.fullmatch(r"(?:0|[1-9][0-9]{0,9})", seed) or int(seed) >= 2**32 + 202:
            raise ValueError(f"Public {stage}: invalid repetition seed")
        if seed in seeds:
            raise ValueError(f"Public {stage}: duplicate repetition seed")
        keys.add(key)
        seeds.add(seed)
    if keys != expected:
        raise ValueError(f"Public {stage}: missing planned jobs")
    return len(keys)


def _read_seed_rows(path, columns):
    import csv
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if (not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames)
                or not set(columns).issubset(reader.fieldnames)):
            raise ValueError(f"Invalid seed table: {path.name}")
        rows = list(reader)
        if any(None in row or any(row.get(column) is None for column in columns) for row in rows):
            raise ValueError(f"Invalid seed row: {path.name}")
        return rows


def accept_runs(session, expected, runs, required):
    """Check actual workload identities and required files, never current labels alone."""
    import json

    def read(path):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise RuntimeError(f"Missing or invalid CASA record: {path.name}") from exc

    result = {}
    for suite, sentinel, provenance, hashes_key in (
        ("synthetic", ".CASA_FINAL_SENTINEL.json", "STANDALONE_PROVENANCE.json", "file_hashes"),
        ("public", "RUN_SENTINEL.json", "PROVENANCE.json", "output_hashes"),
    ):
        if suite not in runs:
            raise RuntimeError("Run both suites after the configuration cell; legacy runs are not eligible")
        directory, started = runs[suite]
        mode, seed = expected[suite]
        if mode not in {"SMOKE", "ITERATION", "PAPER"} or type(seed) is not int:
            raise RuntimeError("Invalid CASA workload settings")
        run_id = started["run_id"]
        identity = dict(acceptance_session=session, suite=suite, run_id=run_id,
                        run_mode=mode, master_seed=seed)
        if not directory.name.endswith("_" + run_id):
            raise RuntimeError(f"{suite}: directory does not match run")
        prov = read(directory / provenance)
        for record in (started, read(directory / sentinel), prov):
            if not isinstance(record, dict) or any(
                type(record.get(key)) is not type(value) or record[key] != value
                for key, value in identity.items()
            ):
                raise RuntimeError(f"{suite}: stale run, mode or seed; restart and run all cells")
        hashes = prov.get(hashes_key)
        extra = (("main/selection.csv", "main/exact.csv") if suite == "synthetic"
                 else tuple("tables/" + name for name, _ in PUBLIC_RUN_FILES.values()))
        for name in (*required[suite], *extra, sentinel):
            if name == provenance:
                continue
            path = directory / name
            if (not path.is_file() or path.is_symlink() or not isinstance(hashes, dict)
                    or hashlib.blake2b(path.read_bytes()).hexdigest() != hashes.get(name)):
                raise RuntimeError(f"{suite}: output does not match completed run: {name}")
        if suite == "synthetic":
            plan = read(directory / "EXPERIMENT_PLAN.json")
            cfg = read(directory / "final_config.json")
            expected_count = {"SMOKE": 1, "ITERATION": 8, "PAPER": 20}[mode]
            try:
                planned = validate_seed_batch(plan.get("main_seeds"), expected_count)
                configured = validate_seed_batch(cfg.get("seeds"), expected_count)
                if configured != planned:
                    raise ValueError("Configured seeds do not match planned seeds")
                validate_main_seed_results(
                    planned, _read_seed_rows(directory / "main/selection.csv", ("seed",)),
                    _read_seed_rows(directory / "main/exact.csv", ("seed", "policy")),
                    require_all_policies=(mode == "PAPER"),
                )
            except (OSError, TypeError, ValueError) as exc:
                raise RuntimeError(f"Synthetic seed validation failed: {exc}") from exc
            if (prov.get("freshness_check") != "PASS"
                    or plan.get("run_mode") != mode
                    or type(plan.get("master_seed")) is not int or plan.get("master_seed") != seed
                    or cfg.get("n_episodes") != plan.get("plan", {}).get("main_n")
                    or (mode == "PAPER" and cfg.get("n_episodes") != 20000)):
                raise RuntimeError("Synthetic experiment plan does not match the completed run")
        else:
            integrity = read(directory / "EXPERIMENT_INTEGRITY.json")
            if (integrity != prov.get("experiment_integrity") or
                    integrity.get("run_id") != run_id or integrity.get("master_seed") != seed or
                    integrity.get("integrity_status") != "PASS"):
                raise RuntimeError("Public integrity record does not match the completed run")
            counts = ("semi_main_jobs", "effect_jobs", "challenge_jobs", "total_audit_jobs",
                      "synthetic_rows", "split_stability_jobs")
            for name in counts:
                actual, planned = (integrity.get(name + suffix) for suffix in ("_actual", "_expected"))
                if type(actual) is not int or type(planned) is not int or not 0 < actual == planned:
                    raise RuntimeError(f"Public workload incomplete: {name}")
            try:
                actual_counts = {}
                for stage, (name, columns) in PUBLIC_RUN_FILES.items():
                    rows = _read_seed_rows(directory / "tables" / name, (*columns, "seed"))
                    actual_counts[stage] = validate_public_job_rows(mode, stage, rows)
                sizes, reps, _ = public_workload(mode)
                generated = (sum(sizes) * len(SEMI_SCENARIOS) * reps
                             + EFFECT_N * (actual_counts["effect"] + actual_counts["challenge"]))
                observed = [actual_counts["main"], actual_counts["effect"],
                            actual_counts["challenge"], sum(actual_counts.values()) - actual_counts["split"],
                            generated, actual_counts["split"]]
                if [integrity[name + "_actual"] for name in counts] != observed:
                    raise ValueError("Public integrity counts disagree with the scheduled job records")
            except (OSError, ValueError) as exc:
                raise RuntimeError(f"Public workload validation failed: {exc}") from exc
        result[suite] = dict(mode=mode, master_seed=seed, run_id=run_id, output=str(directory))
    return result
