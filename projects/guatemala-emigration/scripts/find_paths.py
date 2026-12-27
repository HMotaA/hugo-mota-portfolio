"""Resolve the study's outside inputs (T-002, `make paths`) and write config/paths.yaml.

Looks only under the search roots of config/paths.example.yaml, to depth 4, without following symlinks. It records
file names, sizes and the 2002 PDF's SHA-256; it never opens a CSV. Exit 0 when every key resolves; exit 2 (stop S2)
when a key finds no candidate or more than one (extraction_work may be absent: it is then written as null).
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

DEPTH = 4
PDF_PREFIX = "5ecb14a493961466"
VERIFIED = "muni_verified.json"
SKIP_DIRS = {"Library", "node_modules", "__pycache__", ".git", ".venv", "venv"}
CONFLICT = re.compile(r" \d+(\.[^.]+)?$")  # iCloud conflict copies: "name 2.ext", "folder 2"


def sha256(path: Path) -> str:
    """Return the SHA-256 hex digest of a file, read in 1 MiB blocks."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def subfolders(dirs: list[str]) -> list[str]:
    """Return the folder names to search: no hidden, skipped or iCloud conflict folders."""
    return sorted(d for d in dirs if not d.startswith(".") and d not in SKIP_DIRS and not CONFLICT.search(d))


def walk(roots: list[Path], depth: int = DEPTH) -> list[tuple[Path, list[str]]]:
    """List (folder, file names) under each existing root down to `depth` levels, deduplicated by real path."""
    seen: set[str] = set()
    out: list[tuple[Path, list[str]]] = []
    for root in roots:
        if not root.is_dir():
            continue
        base = len(root.parts)
        for cur, dirs, files in os.walk(root, followlinks=False):
            here = Path(cur)
            level = len(here.parts) - base
            dirs[:] = subfolders(dirs) if level < depth else []
            real = os.path.realpath(here)
            if real in seen:
                dirs[:] = []
                continue
            seen.add(real)
            out.append((here, sorted(f for f in files if not CONFLICT.search(f))))
    return out


def candidates(tree: list[tuple[Path, list[str]]], csvs: list[str],
               prefix: str = PDF_PREFIX) -> dict[str, list[Path]]:
    """Return the candidate paths for pdf_2002, microdata_2018 (folders) and extraction_work (folders)."""
    found: dict[str, list[Path]] = {"pdf_2002": [], "microdata_2018": [], "extraction_work": []}
    for folder, files in tree:
        names = set(files)
        if all(c in names for c in csvs):
            found["microdata_2018"].append(folder)
        if VERIFIED in names:
            found["extraction_work"].append(folder)
        for f in files:
            p = folder / f
            if f.lower().endswith(".pdf") and not p.is_symlink() and sha256(p).startswith(prefix):
                found["pdf_2002"].append(p)
    return found


def ambiguous(found: dict[str, list[Path]]) -> list[str]:
    """Return the S2 problems: every key without exactly one candidate (extraction_work may have none)."""
    problems = []
    for key in ("pdf_2002", "microdata_2018", "extraction_work"):
        n = len(found[key])
        if n != 1 and (n, key) != (0, "extraction_work"):
            problems.append(f"{key}: {n} candidates ({', '.join(str(p) for p in found[key]) or 'none'})")
    return problems


def head_commit(folder: Path) -> str | None:
    """Return the commit checked out in folder, None when it is not a git checkout; raise when git fails."""
    if not (folder / ".git").exists():
        return None
    r = subprocess.run(["git", "-C", str(folder), "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
    if r.returncode != 0:
        raise RuntimeError(f"git could not read {folder}: {r.stderr.strip()[:200]}")
    return r.stdout.strip()


def resolve(example: dict, home: Path, prefix: str = PDF_PREFIX) -> tuple[dict, list[str]]:
    """Fill a copy of the example config; return it and the S2 problems (keys with 0 or 2+ candidates)."""
    cfg = yaml.safe_load(yaml.safe_dump(example))
    roots = [Path(str(r).replace("~", str(home), 1)) for r in example["search_roots"]]
    csvs = list(example["microdata_2018"]["files"])
    found = candidates(walk(roots), csvs, prefix)
    if len(found["pdf_2002"]) == 1:
        p = found["pdf_2002"][0]
        cfg["pdf_2002"] = {"path": str(p), "sha256": sha256(p)}
    if len(found["microdata_2018"]) == 1:
        d = found["microdata_2018"][0]
        cfg["microdata_2018"] = {"dir": str(d), "files": csvs,
                                 "sizes": {c: (d / c).stat().st_size for c in csvs}}
    cfg["extraction_work"] = {"path": str(found["extraction_work"][0])} if len(found["extraction_work"]) == 1 \
        else {"path": None}
    wt = Path(str(example["extraction_worktree"]["path"]).replace("~", str(home), 1))
    cfg["extraction_worktree"] = {"path": str(wt) if wt.exists() else None, "commit": head_commit(wt)}
    return cfg, ambiguous(found)


def main(argv: list[str]) -> int:
    """Usage: find_paths.py <paths.example.yaml> <paths.yaml>. Exit 2 when a key is missing or ambiguous."""
    if len(argv) != 2:
        print("usage: find_paths.py <paths.example.yaml> <paths.yaml>", file=sys.stderr)
        return 1
    example = yaml.safe_load(Path(argv[0]).read_text(encoding="utf-8"))
    cfg, problems = resolve(example, Path.home())
    for p in problems:
        print(f"STOP S2  {p}", file=sys.stderr)
    if problems:
        return 2
    out = Path(argv[1])
    out.write_text("# Written by `make paths` (scripts/find_paths.py). Git-ignored; never commit.\n"
                   + yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8")
    for key in ("pdf_2002", "microdata_2018", "extraction_work", "extraction_worktree"):
        print(f"OK  {key}: {cfg[key]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
