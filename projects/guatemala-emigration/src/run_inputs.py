"""Refuse to resume a run whose inputs changed since its saved parts were made (final review, F24)."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


def digest(value: object) -> str:
    """Return the SHA-256 of a table or array (types, shape, values, order), a file's bytes, or another value's repr."""
    if isinstance(value, pd.DataFrame):
        head = repr([(str(c), str(t)) for c, t in value.dtypes.items()]).encode()
        rows = pd.util.hash_pandas_object(value, index=False).to_numpy().tobytes()
        return hashlib.sha256(head + rows).hexdigest()
    if isinstance(value, Path):
        return hashlib.sha256(value.read_bytes()).hexdigest()
    if isinstance(value, pd.Series):
        return digest(value.to_frame())
    if isinstance(value, np.ndarray):  # the repr of a long array leaves its middle out
        if value.dtype.hasobject:
            raise TypeError("an array of Python objects has no stable digest")
        return hashlib.sha256(repr((value.dtype.str, value.shape)).encode() + value.tobytes()).hexdigest()
    return hashlib.sha256(repr(value).encode()).hexdigest()


def guard(folder: Path, parts: str, record: str = "inputs.json", **inputs: object) -> None:
    """Record the inputs' hashes in folder/record; raise ValueError if saved parts were made from other inputs.

    parts is the glob of the finished files a run would reuse; unfinished ones (".part.") do not count. Saved parts
    with no record are refused too: nothing says what they were made from.
    """
    stamp = folder / record
    now = {name: digest(value) for name, value in inputs.items()}
    saved = [p for p in folder.glob(parts) if ".part." not in p.name]
    if saved and not stamp.exists():
        raise ValueError(f"{folder}: {len(saved)} saved parts with no {record}; use an empty folder")
    if saved:
        before = json.loads(stamp.read_text(encoding="utf-8"))
        changed = sorted(k for k in before.keys() | now.keys() if before.get(k) != now.get(k))
        if changed:
            raise ValueError(f"{folder}: saved parts were made from other inputs ({', '.join(changed)})")
    folder.mkdir(parents=True, exist_ok=True)
    stamp.write_text(json.dumps(now, indent=1, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
