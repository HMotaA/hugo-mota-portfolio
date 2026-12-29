"""What the GitHub workflows must keep doing: read every commit for secrets, and test the site when it changes."""

import re
from fnmatch import fnmatch
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
STUDY = "projects/guatemala-emigration"
SITE = "guatemala-emigration-site.yml"
MINE = ("secrets.yml", "guatemala-emigration.yml", SITE)


def workflow(name: str) -> dict:
    return yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8"))


def paths(name: str, event: str) -> list[str]:
    return workflow(name)[True][event]["paths"]  # YAML reads the key `on` as true


def matches(path: str, patterns: list[str]) -> bool:
    """Match as GitHub does for the patterns used here: `*` stops at a slash, `**` does not."""
    return any(fnmatch(path, p) and ("**" in p or path.count("/") == p.count("/")) for p in patterns)


def switched_off(job: dict) -> list[str]:
    """Return what would let a job pass without its checks: a condition, or an error that is ignored."""
    parts = {"job": job} | {s.get("name", s.get("uses")): s for s in job["steps"]}
    out = [f"{name}: {key}" for name, part in parts.items() for key in ("if", "continue-on-error") if key in part]
    always = job["steps"][-1].get("if") == "${{ !cancelled() }}"  # runs even when the action's own step failed
    return [x for x in out if not (always and x == f"{job['steps'][-1].get('name')}: if")]


@pytest.mark.parametrize(("name", "job"), [("secrets.yml", "gitleaks"), (SITE, "site")])
def test_no_check_is_switched_off(name: str, job: str) -> None:
    assert switched_off(workflow(name)["jobs"][job]) == []


@pytest.mark.parametrize("planted", [{"if": False}, {"if": "false"}, {"continue-on-error": True}])
def test_a_check_that_is_switched_off_is_seen(planted: dict) -> None:
    job = workflow("secrets.yml")["jobs"]["gitleaks"]
    assert switched_off(job | planted)
    assert switched_off(job | {"steps": [*job["steps"][:-1], job["steps"][-1] | planted]})


@pytest.mark.parametrize("name", MINE)
def test_actions_are_pinned_and_the_token_can_only_read(name: str) -> None:
    flow = workflow(name)
    assert set(flow["permissions"].values()) == {"read"}
    for job in flow["jobs"].values():
        assert "permissions" not in job
        for step in job["steps"]:
            assert "uses" not in step or re.search(r"@[0-9a-f]{40}$", step["uses"]), step


def test_the_secret_scan_has_the_whole_history_and_its_last_step_reads_every_commit() -> None:
    steps = workflow("secrets.yml")["jobs"]["gitleaks"]["steps"]
    assert steps[0]["with"]["fetch-depth"] == 0
    assert steps[1]["uses"].startswith("gitleaks/gitleaks-action@")
    assert steps[-1]["run"] == "python3 scripts/scan_secrets.py"
    assert steps[-1]["if"] == "${{ !cancelled() }}"


def test_the_site_is_installed_from_the_lockfile_and_checked() -> None:
    steps = workflow(SITE)["jobs"]["site"]["steps"]
    commands = [s["run"] for s in steps if "run" in s]
    assert commands == ["npm ci", "npm run typecheck", "npm run lint", "npm run test", "npm run build"]


@pytest.mark.parametrize("event", ["push", "pull_request"])
def test_the_site_workflow_runs_when_a_file_it_reads_changes(event: str) -> None:
    tests = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / STUDY / "site" / "tests").glob("*.ts*"))
    limits = (ROOT / STUDY / "site" / "src" / "limits" / "Limits.tsx").read_text(encoding="utf-8")
    read = set(re.findall(r'new URL\("\.\./\.\./([^"]+)"', tests))
    read |= set(re.findall(r'"\.\./((?:docs/)?[\w-]+\.md)"', tests))
    read |= {f"docs/{d}" for d in re.findall(r'doc\("(.+?)"', tests)}
    read |= set(re.findall(r'\{ path: "([^"]+)"', limits))
    read |= set(re.findall(r'"(reports/[\w./-]+\.csv)"', tests))
    known = {"README.md", "data/derived/geo_2002.csv", "docs/results-prediction.md", "src/suppress.py"}
    assert known | {"reports/gap_map.csv"} <= read
    read |= {"site/package.json", "site/package-lock.json", "site/src/App.tsx"}
    assert [f for f in sorted(read) if not matches(f"{STUDY}/{f}", paths(SITE, event))] == []
    assert not matches(f"{STUDY}/src/part2.py", paths(SITE, event))
    assert not matches(f"{STUDY}/docs/checks/x/README.md", paths(SITE, event))


@pytest.mark.parametrize("event", ["push", "pull_request"])
def test_these_tests_run_when_a_file_they_check_changes(event: str) -> None:
    files = ["scripts/scan_secrets.py", *(f".github/workflows/{n}" for n in MINE)]
    assert [f for f in files if not matches(f, paths("guatemala-emigration.yml", event))] == []
