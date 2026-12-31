"""What the GitHub workflows must keep doing: read every commit for secrets, and test the site when it changes."""

import os
import re
import subprocess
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


BY_HAND = "github.event_name == 'workflow_dispatch' && github.ref == 'refs/heads/main'"
ON_PUSH = "github.event_name == 'push' && github.ref == 'refs/heads/main'"  # the first version: a merge would upload
# Word for word on purpose: any edit of this step, also a harmless one, must be looked at again here. What the step does
# is tested by running it, below.
MAIN_IS_NAMED = (
    '[ -n "$COMMIT" ]\n'
    '[ "$COMMIT" = "$GITHUB_SHA" ]\n'
    'now="$(git ls-remote --exit-code "$GITHUB_SERVER_URL/$GITHUB_REPOSITORY" refs/heads/main)"\n'
    '[ "$now" = "$COMMIT"$\'\\t\'refs/heads/main ]\n'
)
EVENTS = [(e, f"refs/{r}") for e in ("push", "pull_request", "workflow_dispatch") for r in ("heads/main", "heads/x")]
UPLOAD = "pages deploy dist --project-name=guatemala-emigration --branch=main --commit-hash=${{ github.sha }}"


def reaches_the_upload(condition: str, event: str, ref: str) -> bool:
    """Work out a condition of the form `github.a == 'x' && github.b == 'y'` as GitHub would; refuse any other."""
    parts = [re.fullmatch(r"github\.(event_name|ref) == '([^']*)'", c) for c in condition.split(" && ")]
    assert all(parts), condition
    now = {"event_name": event, "ref": ref}
    return all(now[m[1]] == m[2] for m in parts if m)


def test_only_a_start_by_hand_on_main_reaches_the_upload() -> None:
    condition = workflow(SITE)["jobs"]["upload"]["if"]
    assert [e for e in EVENTS if reaches_the_upload(condition, *e)] == [("workflow_dispatch", "refs/heads/main")]
    # The planted old version: a merge into main reaches the upload, and that is seen.
    assert [e for e in EVENTS if reaches_the_upload(ON_PUSH, *e)] == [("push", "refs/heads/main")]


def repository(folder: Path) -> tuple[str, str]:
    """Make a repository with an old and a new commit on main, where the upload's step looks; return the two commits."""
    where = folder / "owner" / "repo"
    where.mkdir(parents=True)
    git = ["git", "-C", str(where), "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True)  # noqa: S603
    commits = []
    for message in ("old", "new"):
        subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", message], check=True)  # noqa: S603
        found = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True)  # noqa: S603
        commits.append(found.stdout.strip())
    return commits[0], commits[1]


@pytest.mark.parametrize(
    ("named", "ran", "server", "passes"),
    [
        ("new", "new", True, True),
        ("old", "old", True, False),  # an old run started again: it keeps its own commit and its own named commit
        ("old", "new", True, False),
        ("new", "old", True, False),
        ("short", "new", True, False),
        ("", "new", True, False),
        ('" = "" ] || [ "', "new", True, False),
        ("new", "new", False, False),  # GitHub does not answer, so nobody knows where main is
    ],
)
def test_the_upload_stops_unless_main_is_still_at_the_named_commit(
    tmp_path: Path, named: str, ran: str, server: bool, passes: bool
) -> None:
    """Run the step's own command, as GitHub does: the name comes in as a variable, so it is never read as code."""
    old, new = repository(tmp_path)
    commit = {"old": old, "new": new, "short": new[:8]}
    env = {
        "PATH": os.environ["PATH"],
        "COMMIT": commit.get(named, named),
        "GITHUB_SHA": commit.get(ran, ran),
        "GITHUB_SERVER_URL": str(tmp_path if server else tmp_path / "nowhere"),
        "GITHUB_REPOSITORY": "owner/repo",
    }
    command = workflow(SITE)["jobs"]["upload"]["steps"][1]["run"]
    done = subprocess.run(["/bin/bash", "-e", "-c", command], env=env, check=False)  # noqa: S603
    assert (done.returncode == 0) is passes


@pytest.mark.parametrize(
    ("says", "status", "passes"),
    [
        ("{sha}\\trefs/heads/main\\n", 0, True),
        ("", 0, False),  # git answers with nothing
        ("", 2, False),  # no branch main at that address
        ("", 128, False),  # GitHub can't be reached
        ("{sha}\\trefs/heads/main\\n", 128, False),  # the right commit, and then git fails
        ("\\trefs/heads/main\\n", 0, False),
        ("{sha}\\trefs/heads/x/refs/heads/main\\n", 0, False),  # another branch, whose name ends like main's
    ],
)
@pytest.mark.parametrize("sha", ["a" * 40, ""])
def test_the_upload_stops_when_git_fails_or_says_nothing(
    tmp_path: Path, sha: str, says: str, status: int, passes: bool
) -> None:
    """Put a planted git first on the path. With no commit at all (`sha` empty) nothing passes, whatever git says."""
    git = tmp_path / "git"
    git.write_text(f"#!/bin/sh\nprintf '{says.format(sha=sha)}'\nexit {status}\n", encoding="utf-8")
    git.chmod(0o755)
    env = {"PATH": f"{tmp_path}:{os.environ['PATH']}", "COMMIT": sha, "GITHUB_SHA": sha}
    env |= {"GITHUB_SERVER_URL": "https://example.invalid", "GITHUB_REPOSITORY": "owner/repo"}
    command = workflow(SITE)["jobs"]["upload"]["steps"][1]["run"]
    done = subprocess.run(["/bin/bash", "-e", "-c", command], env=env, check=False)  # noqa: S603
    assert (done.returncode == 0) is (passes and sha != "")


def test_the_checks_still_run_on_a_push_and_a_pull_request() -> None:
    flow = workflow(SITE)
    assert set(flow[True]) == {"push", "pull_request", "workflow_dispatch"}  # no timer, no call from another workflow
    assert "if" not in flow["jobs"]["site"]


def upload_problems(flow: dict) -> list[str]:
    """Return what would let the site go online unchecked, unapproved, from another branch, or in another project."""
    job = flow["jobs"]["upload"]
    steps = job["steps"]
    last = steps[-1]
    rules = {
        "waits for the checks": job.get("needs") == ["site"],
        "only by hand, on main": job.get("if") == BY_HAND,
        "waits for approval": (job.get("environment") or {}).get("name") == "guatemala-site-live",
        "stops first without the environment's token": steps[0].get("run") == 'test -n "$TOKEN"'
        and steps[0]["env"] == {"TOKEN": "${{ secrets.GUATEMALA_PAGES_TOKEN }}"},
        "stops when main is not the commit that was named, asked first and right before the upload": all(
            s.get("run") == MAIN_IS_NAMED and s.get("env") == {"COMMIT": "${{ inputs.commit }}"}
            for s in (steps[1], steps[-2])
        )
        and flow[True]["workflow_dispatch"]["inputs"]["commit"]["required"] is True,
        "no ignored error or skipped step": not [s for s in [job, *steps] if "continue-on-error" in s]
        and not [s for s in steps if "if" in s],
        "builds from the lockfile": [s["run"] for s in steps[2:-2] if "run" in s] == ["npm ci", "npm run build"],
        "uploads last, to its own project": last.get("with", {}).get("command") == UPLOAD
        and last["with"]["workingDirectory"] == f"{STUDY}/site",
        "no run can cancel another": "concurrency" not in job and "concurrency" not in flow,
        "a fixed version of the tool": bool(re.fullmatch(r"\d+\.\d+\.\d+", last["with"].get("wranglerVersion", ""))),
        "its own token": last["with"].get("apiToken") == "${{ secrets.GUATEMALA_PAGES_TOKEN }}",
    }
    others = {k: v for k, v in flow["jobs"].items() if k != "upload"}
    rules["no other job sees a secret or uploads"] = not re.search(r"secrets\.|wrangler|pages deploy", str(others))
    return [name for name, kept in rules.items() if not kept]


def test_the_site_goes_online_only_by_hand_after_the_checks_and_from_main() -> None:
    assert upload_problems(workflow(SITE)) == []


CLOUD = {
    "preview": {"command": UPLOAD.replace("--branch=main", "--branch=${{ github.ref_name }}")},
    "the other project": {"command": UPLOAD.replace("=guatemala-emigration", "=customer-behavior-lab")},
    "the shared token": {"apiToken": "${{ secrets.CLOUDFLARE_API_TOKEN }}"},
    "any version of the tool": {"wranglerVersion": "latest"},
}
JOB = {
    "no checks": {"needs": []},
    "a push to main": {"if": ON_PUSH},
    "any branch": {"if": "github.event_name == 'workflow_dispatch'"},
    "every event on main": {"if": "github.ref == 'refs/heads/main'"},
    "even when the checks fail": {"if": f"always() && {BY_HAND}"},
    "no approval": {"environment": None},
    "ignored error": {"continue-on-error": True},
    "an old run cancels a newer one": {"concurrency": {"group": "x", "cancel-in-progress": True}},
}


@pytest.mark.parametrize(
    "change", [*CLOUD, *JOB, "no token check", "any commit", "main moves during the build", "a second upload"]
)
def test_a_planted_way_to_go_online_wrongly_is_seen(change: str) -> None:
    flow = workflow(SITE)
    job = flow["jobs"]["upload"]
    job["steps"][-1]["with"].update(CLOUD.get(change, {}))
    job.update(JOB.get(change, {}))
    if change == "no token check":
        job["steps"][0]["run"] = "true"
    if change == "any commit":
        job["steps"][1]["run"] = "true"
    if change == "main moves during the build":
        job["steps"][-2]["run"] = "true"
    if change == "a second upload":
        flow["jobs"]["site"]["steps"].append(job["steps"][-1])
    assert len(upload_problems(flow)) == 1


# The Customer Behavior Lab uploads its own site, to its own project, from this job and with this command only.
LAB = ("customer-behavior-lab.yml", "deploy")
LAB_UPLOAD = "pages deploy dist --project-name=customer-behavior-lab --branch=${{ github.ref_name }}"
UPLOADS = r"wrangler|pages deploy|deploy-pages|pages-action|api\.cloudflare"
STARTS = r"gh workflow|gh api|/dispatches|workflow-dispatch|guatemala-emigration-site\.yml"


def other_ways_online(flows: dict[str, dict]) -> list[str]:
    """Return each job, besides the site's `upload`, that could put this site online or start the workflow that does."""
    out = []
    for name, flow in flows.items():
        for key, job in flow["jobs"].items():
            if (name, key) == (SITE, "upload"):
                continue
            steps = job.get("steps", [])
            commands = [s["with"]["command"] for s in steps if "command" in s.get("with", {})]
            own = (name, key) == LAB and [c.split(" --commit-hash")[0] for c in commands] == [LAB_UPLOAD]
            runs = " ".join(str(s.get("run", "")) for s in steps)
            text = runs if own else str(job)
            rights = str([flow.get("permissions", "write-all"), job.get("permissions")])
            if (
                re.search(f"{UPLOADS}|{STARTS}", text)
                or re.search(r"GUATEMALA_PAGES|guatemala-site-live|project-name=guatemala", str(job))
                or re.search(r"write-all|'actions': 'write'", rights)
                or job.get("secrets") == "inherit"
            ):
                out.append(f"{name}: {key}")
    return out


def all_workflows() -> dict[str, dict]:
    return {p.name: workflow(p.name) for p in (ROOT / ".github" / "workflows").glob("*.y*ml")}


def test_no_other_workflow_can_put_this_site_online() -> None:
    flows = all_workflows()
    assert {*MINE, LAB[0]} <= set(flows)
    assert other_ways_online(flows) == []


@pytest.mark.parametrize(
    ("name", "job", "planted"),
    [
        ("secrets.yml", "gitleaks", {"run": f"npx wrangler {UPLOAD}"}),
        ("guatemala-emigration.yml", "checks", {"uses": "actions/deploy-pages@v4"}),
        ("guatemala-emigration.yml", "checks", {"run": "gh workflow run guatemala-emigration-site.yml"}),
        (SITE, "site", {"run": f"npx wrangler {UPLOAD}"}),
        (*LAB, {"with": {"command": UPLOAD}}),
        (*LAB, {"run": f"npx wrangler {UPLOAD}"}),
        (*LAB, {"env": {"T": "${{ secrets.GUATEMALA_PAGES_TOKEN }}"}}),
    ],
)
def test_a_planted_second_way_online_is_seen(name: str, job: str, planted: dict) -> None:
    flows = all_workflows()
    flows[name]["jobs"][job]["steps"].append(planted)
    assert other_ways_online(flows) == [f"{name}: {job}"]


@pytest.mark.parametrize("rights", [{"permissions": {"actions": "write"}}, {"secrets": "inherit"}])
def test_a_job_that_could_start_the_upload_is_seen(rights: dict) -> None:
    flows = all_workflows()
    flows["secrets.yml"]["jobs"]["gitleaks"].update(rights)
    assert other_ways_online(flows) == ["secrets.yml: gitleaks"]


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
    files = ["scripts/scan_secrets.py", *(f".github/workflows/{n}" for n in (*MINE, LAB[0], "new.yml"))]
    assert [f for f in files if not matches(f, paths("guatemala-emigration.yml", event))] == []
