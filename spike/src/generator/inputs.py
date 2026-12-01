"""Generator input selection, parameter loading and metadata helpers."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from spike.src.profile import NEVER_CONTACTED_PDAYS

SEALED_PARAMS = Path(__file__).resolve().parents[3] / "sealed" / "params.json"

ALLOWED_COLUMNS = [
    "customer_id", "age", "job", "marital", "education", "default",
    "housing", "loan", "previous", "poutcome", "never_contacted",
]

STREAMS = {"traits": 1, "calendar": 2, "history": 3, "responses": 4, "finance": 5, "caution": 6, "notes": 7}

GENERATOR_VERSION = "0.5.0"


def select_inputs(raw: pd.DataFrame) -> pd.DataFrame:
    """Return a new frame with exactly ALLOWED_COLUMNS derived from raw.

    The row index becomes customer_id (int64). Raises ValueError if the
    index has duplicates or is not integer-like.
    """
    if not raw.index.is_unique:
        raise ValueError("customer_id index contains duplicates")
    if raw.index.dtype.kind not in ("i", "u"):
        raise ValueError("customer_id index is not integer")

    return pd.DataFrame(
        {
            "customer_id": pd.Index(raw.index).astype("int64"),
            "age": raw["age"],
            "job": raw["job"].astype(str),
            "marital": raw["marital"].astype(str),
            "education": raw["education"].astype(str),
            "default": raw["default"].astype(str),
            "housing": raw["housing"].astype(str),
            "loan": raw["loan"].astype(str),
            "previous": raw["previous"],
            "poutcome": raw["poutcome"].astype(str),
            "never_contacted": (raw["pdays"] == NEVER_CONTACTED_PDAYS),
        },
    )[ALLOWED_COLUMNS]


def load_params(path: str | Path = SEALED_PARAMS) -> dict:
    """Load and return the sealed parameters JSON as a dict."""
    with open(path) as f:
        return json.load(f)


def params_sha256(path: str | Path = SEALED_PARAMS) -> str:
    """Return the SHA-256 hex digest of the sealed parameters file bytes."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def customer_rng(
    customer_id: int, stream: str, global_seed: int,
) -> np.random.Generator:
    """Return a deterministic numpy Generator seeded for one customer and stream."""
    return np.random.default_rng(
        np.random.SeedSequence([global_seed, int(customer_id), STREAMS[stream]])
    )


def write_meta(
    out_dir: str | Path, params_path: str | Path, noise_scale: float,
    n_customers: int, global_seed: int,
) -> dict:
    """Write meta.json to out_dir and return the written dict."""
    meta = {
        "synthetic": True,
        "params_sha256": params_sha256(params_path),
        "noise_scale": noise_scale,
        "n_customers": n_customers,
        "global_seed": global_seed,
        "generator_version": GENERATOR_VERSION,
    }
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    Path(out_dir).joinpath("meta.json").write_text(json.dumps(meta, indent=2))
    return meta


def require_synthetic(out_dir: str | Path) -> dict:
    """Read and return meta.json, asserting the output is synthetic."""
    path = Path(out_dir) / "meta.json"
    if not path.exists():
        raise ValueError(f"Missing meta.json in {out_dir}")
    meta = json.loads(path.read_text())
    if not meta.get("synthetic"):
        raise ValueError(f"Data in {out_dir} is not marked synthetic")
    return meta
