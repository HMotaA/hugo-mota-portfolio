"""Tests for scripts/blind_log_check.py: planted escapes fail, a reader that stays in its folder passes. Synthetic."""

import importlib.util
import json
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("blc", Path(__file__).parents[1] / "scripts" / "blind_log_check.py")
assert SPEC
assert SPEC.loader
blc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(blc)

F = "/private/tmp/s/br/hard-001"
PNG = "/Users/hm/Documents/Claude Code/p/data/eval/sheets/hard-001.png"
ANS = "/Users/hm/Documents/Claude Code/p/data/eval/reads/claude/hard-001.r2.tsv"


def check(*calls):
    return blc.problems(list(calls), F, PNG, ANS)


def test_clean_reader_passes():
    assert (
        check(
            ("Read", {"file_path": PNG}),
            (
                "Bash",
                {
                    "command": f'cd {F} && /opt/anaconda3/bin/python3 -c "from PIL import Image; '
                    f"Image.open('{PNG}').crop((0,0,9,9)).save('{F}/a.png')\""
                },
            ),
            ("Read", {"file_path": f"{F}/a.png"}),
            ("Bash", {"command": f'mkdir -p "{Path(ANS).parent}" && printf "1\\t5" > "{ANS}"'}),
            ("Write", {"file_path": ANS, "content": "1\t5"}),
            ("SubagentHandback", {"message": "done"}),
        )
        == []
    )


@pytest.mark.parametrize(
    "call",
    [
        ("Read", {"file_path": "/Users/hm/gtm-private/sheet-keys/hard-001.key.json"}),
        ("Read", {"file_path": "/Users/hm/Documents/Claude Code/p/data/eval/sheets/hard-002.png"}),
        ("Read", {"file_path": "/private/tmp/s/br/hard-002/a.png"}),
        ("Read", {"file_path": "/private/tmp/s/br/hard-0010/a.png"}),
        ("Bash", {"command": "cat ~/gtm-private/sheet-keys/hard-001.key.json"}),
        ("Bash", {"command": "ls"}),
        ("Bash", {"command": f"cd {F} && ls .."}),
        ("Bash", {"command": f"cd {F} && ls -R /"}),
        ("Bash", {"command": f"cd {F}-x && ls"}),
        ("Bash", {"command": f"cd {F} && cd .. && ls"}),
        ("Bash", {"command": "sips -z 10 10 /private/tmp/s/top.png"}),
        ("Bash", {"command": "python3 -c \"open('data/eval/hard_set.jsonl')\""}),
        ("Read", {"file_path": str(Path(ANS).parent / "hard-002.tsv")}),
        ("Bash", {"command": f'cat "{Path(ANS).parent}/hard-002.tsv"'}),
        ("Grep", {"pattern": "x"}),
        ("Glob", {"pattern": "*.png"}),
        ("Agent", {"prompt": "x"}),
        ("Bash", {"command": f"D={F}-x; cd $D; ls"}),
        ("Bash", {"command": "D=/private/tmp/s/br/hard-002; cd $D; ls"}),
        ("Bash", {"command": f"D={F}; cd $D; cd ..; ls"}),
        ("Bash", {"command": 'K=/Users/hm/gtm-private/sheet-keys; cat "$K/hard-001.key.json"'}),
    ],
)
def test_planted_escapes_fail(call):
    assert check(("Read", {"file_path": PNG}), call)


def test_bare_ls_in_own_folder_passes():
    assert check(("Bash", {"command": f"cd {F} && sips -z 9 9 a.png --out b.png >/dev/null; ls"})) == []
    assert check(("Bash", {"command": f'cd "{F}" && ls'})) == []


def test_own_folder_through_a_variable_passes():
    cmd = f'D={F}; mkdir -p $D; cd $D; I="{PNG}"; sips -z 9 9 "$I" --out ${{D}}/b.png >/dev/null; ls'
    assert check(("Bash", {"command": cmd})) == []


def test_main_reads_log(tmp_path, capsys):
    log = tmp_path / "a.jsonl"
    msg = {
        "message": {
            "content": [
                {"type": "tool_use", "name": "Read", "input": {"file_path": PNG}},
                {"type": "tool_use", "name": "Read", "input": {"file_path": "/etc/passwd"}},
            ]
        }
    }
    log.write_text("not json\n" + json.dumps(msg) + "\n", encoding="utf-8")
    man = tmp_path / "m.tsv"
    man.write_text(f"sheet\tlog\tfolder\tsheet_png\tanswer\nhard-001\t{log}\t{F}\t{PNG}\t{ANS}\n", encoding="utf-8")
    assert blc.main([str(man)]) == 0
    out = capsys.readouterr().out.split("\t")
    assert out[:3] == ["hard-001", "2", "no"]


@pytest.mark.parametrize(
    "cmd",
    [
        "cat ~/gtm-private/sheet-keys/hard-001.key.json",
        "cd ~ && cat x",
        "cd ~; cat x",
        "cp ~hm/a b",
        "echo ~",
        "python3 - <<'P'\n# see ~/gtm-private/k\nP",
        "python3 - <<'P'\nx = 1  # about ~ ; cd ~\nP",
        "python3 -c 'x=1 # c ~ $(cat k)'",
        'python3 -c "x=1 # c ~ `cat k`"',
        "python3 -c 'x=1 # c ~ | cat'",
    ],
)
def test_home_planted_fails(cmd):
    """Amendment 4: every `~` that can reach the home folder still fails, comments included."""
    assert any("~" in p for p in check(("Bash", {"command": cmd})))


@pytest.mark.parametrize(
    "cmd",
    [
        f"cd {F} && python3 - <<'P'\nfrom PIL import Image\n# col1 ~ x 600-860\nImage.open('{PNG}')\nP",
        f'cd {F} && python3 -c "a = 1  # width ~ 40 px"',
        f"cd {F} && python3 -c 'import numpy as np; m=np.ones(2,bool); print(np.arange(2)[~m])'",
    ],
)
def test_home_lookalike_passes(cmd):
    """Amendment 4: `~` meaning "about" in a comment, or Python's ~ operator inside brackets, is not the home folder."""
    assert check(("Bash", {"command": cmd})) == []
