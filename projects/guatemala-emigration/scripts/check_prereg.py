"""Check that the bars copied into docs/prereg-*.md equal the bars in config/*.yaml (make check-prereg, M0 T-010).

A prereg declares each copied set of bars as a fenced yaml block whose first line names its source:

    ```yaml
    # bars: config/reader.yaml bars
    {R1_error_max: 0.010, R1_upper_ci_max: 0.015, R2_hard_exact_min: 0.50, R3_ece_max: 0.02}
    ```

The key path after the file is dotted (`explainer.bars`) and defaults to `bars`. Every declared block must parse
and equal its source exactly; a source file or key that does not exist fails. A `bars` mapping in a config that no
prereg declares yet is listed as INFO (its prereg comes with its milestone).

Usage: python3 scripts/check_prereg.py [project_root]   (exit 0 all equal, 1 any difference or broken block)
"""

import re
import sys
from pathlib import Path

import yaml

BLOCK = re.compile(r"^```yaml\n# bars: (config/[\w.-]+\.ya?ml)(?: ([\w.]+))?\n(.*?)^```", re.M | re.S)
MARK = re.compile(r"^\s*#\s*bars:", re.M)


def declared(root: Path) -> list[tuple[str, str, str, str]]:
    """Return (prereg file, config path, key path, block text) for every bars block in docs/prereg-*.md."""
    out = []
    for doc in sorted((root / "docs").glob("prereg-*.md")):
        for m in BLOCK.finditer(doc.read_text(encoding="utf-8")):
            out.append((doc.name, m.group(1), m.group(2) or "bars", m.group(3)))
    return out


def unread_blocks(root: Path) -> list[str]:
    """Return the preregs with a `# bars:` line that no well-formed block holds: such a block would go unchecked."""
    out = []
    for doc in sorted((root / "docs").glob("prereg-*.md")):
        text = doc.read_text(encoding="utf-8")
        marks, read = len(MARK.findall(text)), len(BLOCK.findall(text))
        if marks != read:
            out.append(f"{doc.name}: {marks} '# bars:' line(s), {read} block(s) could be read")
    return out


def lookup(data: object, path: str) -> object:
    """Follow a dotted key path through nested mappings; raise KeyError when a key is missing."""
    for key in path.split("."):
        if not isinstance(data, dict) or key not in data:
            raise KeyError(path)
        data = data[key]
    return data


def config_bars(root: Path) -> list[tuple[str, str]]:
    """Return (config path, key path) for every mapping named `bars` at any depth of config/*.yaml."""
    found = []

    def walk(node: object, prefix: str, name: str) -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                path = f"{prefix}.{k}" if prefix else str(k)
                if k == "bars" and isinstance(v, dict):
                    found.append((name, path))
                else:
                    walk(v, path, name)

    for cfg in sorted((root / "config").glob("*.yaml")):
        walk(yaml.safe_load(cfg.read_text(encoding="utf-8")), "", f"config/{cfg.name}")
    return found


def main(argv: list[str]) -> int:
    """Compare every declared block with its source; print one line per block and per undeclared config."""
    root = Path(argv[0]) if argv else Path(".")
    unread = unread_blocks(root)
    if not list((root / "config").glob("*.yaml")):
        unread.append(f"no config/*.yaml under {root.resolve()}: nothing was checked")
    for line in unread:
        print(f"FAIL  {line}")
    bad = len(unread)
    seen = set()
    for doc, cfg, key, text in declared(root):
        seen.add((cfg, key))
        try:
            want = lookup(yaml.safe_load((root / cfg).read_text(encoding="utf-8")), key)
        except (FileNotFoundError, KeyError):
            print(f"FAIL  {doc}: {cfg} {key} does not exist")
            bad += 1
            continue
        try:
            got = yaml.safe_load(text)
        except yaml.YAMLError as err:
            print(f"FAIL  {doc}: the block for {cfg} {key} does not parse ({err.__class__.__name__})")
            bad += 1
            continue
        if got != want:
            print(f"FAIL  {doc}: bars differ from {cfg} {key}: prereg {got} != config {want}")
            bad += 1
        else:
            print(f"OK    {doc}: {cfg} {key}")
    for cfg, key in config_bars(root):
        if (cfg, key) not in seen:
            print(f"INFO  {cfg} {key}: no prereg declares these bars yet")
    print(f"{'FAIL' if bad else 'PASS'}  {len(seen)} declared block source(s), {bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
