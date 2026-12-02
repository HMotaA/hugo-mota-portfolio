"""Galaxy data for the site (chapter 1): re-encodes design/story/galaxy.json losslessly into site-data/v1.

Point i is row i of generated/simulator/memberships.csv.gz. Positions stay the prototype's 0..9999 integers (M3-5:
re-encode, don't rebuild), stored as little-endian int16; type and outcome as uint8. Schema:
site/schemas/galaxy.schema.json. Run from the repo root:  .venv/bin/python -m spike.src.site_export.galaxy
"""

import base64
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

REPO = Path(__file__).resolve().parents[3]
SOURCE = REPO / "design" / "story" / "galaxy.json"
OUT = REPO / "site" / "public" / "data" / "v1" / "galaxy.json"
CONTRACT = "site-data/v1"
N_POINTS = 31294
Q_MAX = 9999
RECORD = 14  # characters per point: x, y, z as 4 digits each, then the type digit (0-9), then the yes digit (0/1)


def decode_points(points: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Split the prototype's digit string into positions (n, 3) int16, type index (n,) uint8 0-9, yes (n,) uint8."""
    if len(points) % RECORD != 0 or not points.isdigit():
        raise ValueError(f"points must be a digit string with length multiple of {RECORD}")

    digits = np.frombuffer(points.encode("ascii"), dtype=np.uint8).reshape(-1, RECORD) - ord("0")
    weights = np.array([1000, 100, 10, 1])
    positions = np.stack([digits[:, 4 * k : 4 * k + 4] @ weights for k in range(3)], axis=1).astype(np.int16)
    types = digits[:, 12].astype(np.uint8)
    yes = digits[:, 13].astype(np.uint8)

    if yes.max(initial=0) > 1:
        raise ValueError("yes digit must be 0 or 1")

    return positions, types, yes


def _b64(array: np.ndarray, dtype: str) -> str:
    """Base64 of the array's bytes in the given little-endian dtype."""
    return base64.b64encode(np.ascontiguousarray(array, dtype=dtype).tobytes()).decode("ascii")


def to_site(galaxy: dict[str, Any]) -> dict[str, Any]:
    """The site-data/v1 galaxy document built from the prototype's galaxy.json."""
    positions, types, yes = decode_points(galaxy["points"])

    if len(yes) != N_POINTS:
        raise ValueError(f"expected {N_POINTS} points, got {len(yes)}")

    return {
        "contract": CONTRACT,
        "n": N_POINTS,
        "scale": {"min": galaxy["scale"]["min"], "span": galaxy["scale"]["span"], "q_max": Q_MAX},
        "layout": {
            "anchors": galaxy["anchors"],
            "order": galaxy["order"],
            "height": galaxy["height"],
            "mixed_share": galaxy["mixed_share"],
        },
        "positions": _b64(positions, "<i2"),
        "type_id": _b64(types + 1, "u1"),
        "said_yes": _b64(yes, "u1"),
    }


def from_site(doc: dict[str, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Decode a site galaxy document: positions (n, 3) int16, type_id (n,) uint8 1-10, said_yes (n,) uint8."""
    positions = np.frombuffer(base64.b64decode(doc["positions"]), dtype="<i2").reshape(-1, 3)
    type_id = np.frombuffer(base64.b64decode(doc["type_id"]), dtype="u1")
    said_yes = np.frombuffer(base64.b64decode(doc["said_yes"]), dtype="u1")
    return positions, type_id, said_yes


def main(argv: list[str]) -> int:
    """Write site/public/data/v1/galaxy.json (compact JSON, one trailing newline)."""
    doc = to_site(json.loads(SOURCE.read_text()))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
