"""Input guards for CASA notebook runs. Never infer historical run settings."""
import hashlib
import re
from pathlib import Path


def configure(mode, synthetic_seed, public_seed, revision, digest):
    if mode == "EXACT":
        raise RuntimeError(
            "Exact CSCWD reproduction is blocked: recover the submitted-run "
            "EXPERIMENT_PLAN.json, final_config.json, public PROVENANCE.json, "
            "dependency versions and original data revision/bytes. The available "
            "historical snapshot is not established as the submitted run. "
            "Do not substitute exploration seeds or tune to table values.")
    if mode != "EXPLORE":
        raise ValueError("Choose EXACT or EXPLORE explicitly")
    for seed in (synthetic_seed, public_seed):
        if type(seed) is not int or not 0 <= seed < 2**64:
            raise ValueError("Both exploration seeds must be explicit nonnegative integers below 2**64")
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
