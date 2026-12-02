"""Input guards for CASA notebook runs. Never infer historical run settings."""
import hashlib
import re
from pathlib import Path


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
