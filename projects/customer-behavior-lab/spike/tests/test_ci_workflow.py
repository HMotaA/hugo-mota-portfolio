"""Process fix (2026-12-15): GitHub CI runs the interaction sweep, so a change that never ran the local gate (PR #9, made
in a cloud session, reached main failing the sweep's 11 px floor) is caught before it is merged. The sweep script lives in
the private studio repo, so CI reads it at a pinned commit with a read-only deploy key, and fails loudly when the key is
missing instead of skipping. Also: the run_coder.sh test runs in both the local gate and CI. Written before the change;
the coder may not edit them."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = (ROOT.parents[1] / ".github" / "workflows" / "customer-behavior-lab.yml").read_text()
GATES = (ROOT / ".gates").read_text()


def job(name: str) -> str:
    """The text of one top-level job: from its `  name:` line to the next job or the end."""
    match = re.search(rf"^  {name}:\n(.*?)(?=^  \w[\w-]*:\n|\Z)", WORKFLOW, re.MULTILINE | re.DOTALL)
    assert match, f"no job {name!r} in the workflow"
    return match.group(1)


def sweep_args(text: str) -> list[str]:
    """The arguments after interaction_sweep.mjs, up to --out (the routes, the base URL and the content rules)."""
    match = re.search(r"interaction_sweep\.mjs\"? (.*?) --out", text)   # CI quotes the script's path
    assert match, "no interaction_sweep.mjs command"
    return match.group(1).split()


def test_ci_has_a_sweep_job_that_reads_the_studio_at_a_pinned_commit():
    sweep = job("sweep")
    assert "repository: HMotaA/portfolio-studio" in sweep
    assert re.search(r"^\s+ref: [0-9a-f]{40}$", sweep, re.MULTILINE), "the studio commit must be pinned by its full hash"
    assert "ssh-key: ${{ secrets.STUDIO_READ_KEY }}" in sweep
    assert "persist-credentials: false" in sweep


def test_the_sweep_job_fails_when_the_key_is_missing():
    sweep = job("sweep")
    check = re.search(r"- name: The studio read key is set\n(.*?)(?=\n\s+- )", sweep, re.DOTALL)
    assert check, "a step named 'The studio read key is set' must come before the studio checkout"
    assert sweep.index("The studio read key is set") < sweep.index("repository: HMotaA/portfolio-studio")
    assert "STUDIO_READ_KEY: ${{ secrets.STUDIO_READ_KEY }}" in check.group(1)
    assert 'test -n "$STUDIO_READ_KEY"' in check.group(1) and "exit 1" in check.group(1)


def test_ci_sweeps_the_same_routes_and_rules_as_the_local_gate():
    gate_line = next(line for line in GATES.splitlines() if "interaction_sweep.mjs" in line)
    assert sweep_args(job("sweep")) == sweep_args(gate_line)
    assert "--content audit/content_check.mjs" in job("sweep")


def test_the_sweep_runs_on_the_built_site_and_blocks_the_deploy():
    sweep = job("sweep")
    assert "npm ci" in sweep and "npm run build" in sweep and "playwright install --with-deps chromium" in sweep
    assert "node scripts/serve-dist.mjs 4191" in sweep
    assert re.search(r"needs: \[gates, site, sweep\]", job("deploy"))


def test_the_run_coder_test_runs_locally_and_in_ci():
    assert "bash scripts/tests/test_run_coder.sh" in GATES
    assert "bash scripts/tests/test_run_coder.sh" in job("gates")
