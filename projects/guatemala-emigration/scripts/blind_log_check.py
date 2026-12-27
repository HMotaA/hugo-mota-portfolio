"""Decide from each blind reader's tool log whether its sheet counts as blind (Claude run plan, Amendment 1).

Usage: python scripts/blind_log_check.py <manifest.tsv>
The manifest has a header and one row per reader: sheet, log (the subagent's JSONL transcript), folder, sheet_png,
answer. A sheet is blind when every tool call is Read, Write, Edit or Bash; every file path those calls name is the
sheet image, a path inside the reader's own folder, its answer file
or that file's folder (exactly); and no shell command lists or searches
(a bare `ls` after `cd` into the reader's own folder is allowed, Amendment 2). A `~` counts as the home folder
when it starts a path (`~/`, `~user`) or is a whole argument; a bare `~` inside a `#` comment with no shell
separator after it does not (Amendment 4). Paths
of programs (python, sips) are allowed. Prints one TSV row per sheet: sheet, tool_uses, blind, reason.
"""

import csv
import json
import re
import sys
from pathlib import Path

FILE_TOOLS = {"Read", "Write", "Edit"}
ALLOWED_TOOLS = FILE_TOOLS | {"Bash", "SubagentHandback"}
PROGRAM_DIRS = ("/opt/anaconda3/bin/", "/usr/bin/", "/bin/", "/usr/local/bin/", "/opt/homebrew/bin/")
UNREADABLE = "call hidden by an unreadable log line"
UP = re.compile(r"(?:^|/)\.\.(?:/|$)")  # a step to the folder above
LISTING = re.compile(r"(^|[\s;&|(])(ls|find|grep|rg|fd|tree|locate|mdfind|glob)(\s|$)")
PATHLIKE = re.compile(
    r"(?:/(?:Users|private|tmp|var|Volumes|home|etc|opt))[^\s'\"<>|;&)]*|gtm-private|data/eval|sheet-keys"
)


def tool_calls(log: Path) -> list[tuple[str, dict[str, object]]]:
    """Return (tool name, input) for every tool call in a subagent's JSONL transcript.

    A line that is not JSON may hide a call, so it comes back as the tool UNREADABLE, which no reader may use.
    """
    calls, seen = [], set()
    for line in log.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            calls.append((UNREADABLE, {}))
            continue
        content = (row.get("message") or {}).get("content")
        if isinstance(content, list):
            for c in content:
                key = c.get("id") or id(c)
                if c.get("type") == "tool_use" and key not in seen:
                    seen.add(key)
                    calls.append((c["name"], c.get("input", {})))
    return calls


ASSIGN = re.compile(r"(?:^|[;&|]\s*)([A-Za-z_]\w*)=(\"[^\"]*\"|'[^']*'|[^\s;&|]+)")


def expand_vars(cmd: str) -> str:
    """Return cmd with $NAME and ${NAME} replaced by plain NAME=value assignments made in it (Amendment 3)."""
    for name, raw in ASSIGN.findall(cmd):
        value = raw.strip("\"'")
        cmd = re.sub(r"\$\{" + name + r"\}|\$" + name + r"\b", lambda _m, v=value: v, cmd)
    return cmd


def own_ls(cmd: str, folder: str) -> str:
    """Return cmd without bare `ls` runs that follow a `cd` into the reader's own folder (Amendment 2)."""
    cd = re.search(r"cd\s+[\"']?" + re.escape(folder.rstrip("/")) + r"/?[\"']?(?=[\s;&|]|$)", cmd)
    if not cd:
        return cmd
    head, tail = cmd[: cd.end()], cmd[cd.end() :]
    if re.search(r"(^|[;&|(]\s*)(cd|pushd)\b", tail):
        return cmd  # a later `cd` may leave the folder
    return head + re.sub(r"(^|[;&|]\s*)ls(?=\s*(?:[;&|]|$))", r"\1", tail)


HOME = re.compile(r"(?<![\w/~$.-])~([A-Za-z_][\w.-]*)?(?=[/\s'\";&|)]|$)")
COMMENT = re.compile(r"(?m)(?:^|(?<=\s))#[^\n]*$")


def home_refs(cmd: str) -> list[str]:
    """Return each `~` that can mean the home folder (Amendment 4).

    Path forms (`~/x`, `~user`) always count, comments included. A bare `~` is ignored only inside a `#` comment
    whose rest of line holds no `;`, `&`, `|`, backtick or `$(`, so no shell command can hide after it.
    """
    safe = [m.span() for m in COMMENT.finditer(cmd) if not re.search(r"[;&|`]|\$\(", m.group(0))]
    out = []
    for m in HOME.finditer(cmd):
        bare = m.group(1) is None and not cmd.startswith("/", m.end())
        if bare and any(a <= m.start() < b for a, b in safe):
            continue
        out.append(m.group(0))
    return out


def bash_problems(cmd: str, folder: str, allowed: tuple[str, ...]) -> list[str]:
    """Return what one shell command does outside the reader's own folder and the allowed paths."""
    out = ["lists or searches files"] if LISTING.search(own_ls(cmd, folder)) else []
    if re.search(re.escape(folder) + r"(?:[^\s'\"]*/)?\.\.(?:[/\s'\";&|)]|$)", cmd):
        out.append("Bash leaves its own folder through ..")
    rest = re.sub(re.escape(folder.rstrip("/")) + r"(?=[/\s'\"]|$)", " ", cmd)
    for a in sorted(allowed, key=len, reverse=True):
        rest = re.sub(re.escape(a) + r"(?=[\s'\";&|)]|$)", " ", rest)
    out += [f"Bash names {p}" for p in PATHLIKE.findall(rest) if not p.startswith(PROGRAM_DIRS)]
    return out + [f"Bash names {h}" for h in home_refs(rest)]


def problems(calls: list[tuple[str, dict[str, object]]], folder: str, sheet_png: str, answer: str) -> list[str]:
    """Return a list of reasons the reader is not blind (empty when it is)."""
    folder = folder.rstrip("/") + "/"
    allowed = (sheet_png, answer, folder.rstrip("/"), str(Path(answer).parent))  # the parent: `mkdir -p` before writing
    out = []
    for name, inp in calls:
        if name not in ALLOWED_TOOLS:
            out.append(f"tool {name}")
        elif name in FILE_TOOLS:
            path = str(inp.get("file_path", ""))
            if path not in allowed and (UP.search(path) or not path.startswith(folder)):
                out.append(f"{name} {path}")
        elif name == "Bash":
            out += bash_problems(expand_vars(str(inp.get("command", ""))), folder, allowed)
    return out if calls else ["the log holds no tool call"]


def main(argv: list[str]) -> int:
    """Print sheet, tool_uses, blind, reason for each manifest row; exit 0."""
    with Path(argv[0]).open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    for r in rows:
        calls = tool_calls(Path(r["log"]))
        bad = problems(calls, r["folder"], r["sheet_png"], r["answer"])
        uses = sum(n not in ("SubagentHandback", UNREADABLE) for n, _ in calls)
        print(f"{r['sheet']}\t{uses}\t{'yes' if not bad else 'no'}\t{'; '.join(bad)[:300]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
