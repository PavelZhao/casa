"""Input guards for CASA notebook runs. Never infer historical run settings."""
import hashlib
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
        for name in (*required[suite], sentinel):
            if name == provenance:
                continue
            path = directory / name
            if (not path.is_file() or path.is_symlink() or not isinstance(hashes, dict)
                    or hashlib.blake2b(path.read_bytes()).hexdigest() != hashes.get(name)):
                raise RuntimeError(f"{suite}: output does not match completed run: {name}")
        if suite == "synthetic":
            plan = read(directory / "EXPERIMENT_PLAN.json")
            cfg = read(directory / "final_config.json")
            if (prov.get("freshness_check") != "PASS"
                    or plan.get("run_mode") != mode or plan.get("master_seed") != seed
                    or cfg.get("seeds") != plan.get("main_seeds")
                    or cfg.get("n_episodes") != plan.get("plan", {}).get("main_n")
                    or (mode == "PAPER" and (len(cfg.get("seeds", [])) != 20
                                            or cfg.get("n_episodes") != 20000))):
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
            if mode == "PAPER" and [integrity[name + "_actual"] for name in counts] != [
                700, 175, 75, 950, 1670000, 20
            ]:
                raise RuntimeError("Public execution does not have the PAPER workload")
        result[suite] = dict(mode=mode, master_seed=seed, run_id=run_id, output=str(directory))
    return result
