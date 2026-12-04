# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Publishing requires the intended commit and real validation, without network."""
import importlib.util
import json
from pathlib import Path
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("check_docs_deploy", ROOT / "tools/check_docs_deploy.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
SHA = "a" * 40
REPO = "fieldalgo/sipi"


def run_record(**changes):
    record = dict(head_sha=SHA, head_repository={"full_name": REPO}, status="completed",
                  conclusion="success", event="push", head_branch="main",
                  html_url="https://github.com/fieldalgo/sipi/actions/runs/12")
    record.update(changes)
    return record


@pytest.mark.parametrize("changes", [
    {"event": "pull_request"},
    {"event": "pull_request_target"},
    {"event": "push", "head_branch": "codex/topic"},
    {"head_sha": "b" * 40},
    {"head_repository": {"full_name": "other/sipi"}},
    {"head_repository": None},
    {"status": "in_progress", "conclusion": None},
    {"conclusion": "failure"},
    {"conclusion": "skipped"},
    {"conclusion": "cancelled"},
])
def test_success_is_not_enough_without_exact_trusted_run(changes):
    assert gate.select_run([run_record(**changes)], repository=REPO, sha=SHA) is None


def test_selects_main_push_or_dispatch_and_keeps_prior_success():
    passed = run_record()
    assert gate.select_run([run_record(conclusion="failure"), passed], repository=REPO, sha=SHA) is passed
    dispatch = run_record(event="workflow_dispatch", head_branch="v0.1.0")
    assert gate.select_run([dispatch], repository=REPO, sha=SHA) is dispatch


@pytest.fixture
def checkout(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True).strip()
    git("init", "-b", "main")
    git("config", "user.name", "Docs test")
    git("config", "user.email", "docs@example.invalid")
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "sipi"\nversion = "0.1.0"\n')
    git("add", "pyproject.toml")
    git("commit", "-m", "initial")
    sha = git("rev-parse", "HEAD")
    git("update-ref", "refs/remotes/origin/main", sha)
    return tmp_path, git, sha


def test_main_and_matching_annotated_tag_are_checked(checkout):
    root, git, sha = checkout
    gate.check_checkout(root, sha=sha, ref="refs/heads/main")
    git("tag", "-a", "v0.1.0", "-m", "release")
    gate.check_checkout(root, sha=sha, ref="refs/tags/v0.1.0")


@pytest.mark.parametrize("ref", ["main", "refs/heads/topic", "refs/tags/latest", "refs/tags/v0.1.0;echo unsafe"])
def test_unapproved_ref_is_refused_before_running_git(tmp_path, monkeypatch, ref):
    monkeypatch.setattr(gate.subprocess, "run", lambda *a, **k: pytest.fail("Git should not run"))
    with pytest.raises(gate.GateError, match="Only refs/heads/main"):
        gate.check_checkout(tmp_path, sha=SHA, ref=ref)


def test_checkout_and_tag_must_match_requested_commit(checkout):
    root, git, sha = checkout
    with pytest.raises(gate.GateError, match="differs from requested"):
        gate.check_checkout(root, sha="b" * 40, ref="refs/heads/main")
    git("tag", "v0.1.0")
    with pytest.raises(gate.GateError, match="must be annotated"):
        gate.check_checkout(root, sha=sha, ref="refs/tags/v0.1.0")
    git("tag", "-d", "v0.1.0")
    git("tag", "-a", "v0.1.0", "-m", "release")
    git("commit", "--allow-empty", "-m", "next")
    next_sha = git("rev-parse", "HEAD")
    with pytest.raises(gate.GateError, match="does not point to requested"):
        gate.check_checkout(root, sha=next_sha, ref="refs/tags/v0.1.0")


def test_tag_version_must_match_project(checkout):
    root, git, sha = checkout
    git("tag", "-a", "v0.2.0", "-m", "wrong version")
    with pytest.raises(gate.GateError, match="does not match pyproject"):
        gate.check_checkout(root, sha=sha, ref="refs/tags/v0.2.0")


def test_main_ancestry_is_required_and_missing_history_fails_closed(checkout):
    root, git, sha = checkout
    git("commit", "--allow-empty", "-m", "unmerged work")
    new_sha = git("rev-parse", "HEAD")
    with pytest.raises(gate.GateError, match="not verified as an ancestor"):
        gate.check_checkout(root, sha=new_sha, ref="refs/heads/main")
    git("update-ref", "-d", "refs/remotes/origin/main")
    with pytest.raises(gate.GateError, match="fetch full history"):
        gate.check_checkout(root, sha=new_sha, ref="refs/heads/main")


def test_fetches_all_pages_with_argument_list_and_no_shell(monkeypatch):
    calls = []
    pages = [{"workflow_runs": [run_record(event="pull_request")]}, {"workflow_runs": [run_record()]}]
    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0, json.dumps(pages), "")
    monkeypatch.setattr(gate.subprocess, "run", fake_run)
    runs = gate.fetch_runs(REPO, "validate.yml", SHA)
    assert len(runs) == 2
    assert gate.select_run(runs, repository=REPO, sha=SHA)["event"] == "push"
    assert calls[0][0] == ["gh", "api", "--paginate", "--slurp",
        f"repos/{REPO}/actions/workflows/validate.yml/runs?head_sha={SHA}&per_page=100"]
    assert "shell" not in calls[0][1]


@pytest.mark.parametrize("stdout", ["not JSON", '{}', '[{}]', '[{"workflow_runs":[null]}]'])
def test_invalid_api_response_is_refused(monkeypatch, stdout):
    monkeypatch.setattr(gate.subprocess, "run", lambda command, **kw:
        subprocess.CompletedProcess(command, 0, stdout, ""))
    with pytest.raises(gate.GateError, match="invalid GitHub response"):
        gate.fetch_runs(REPO, "docs.yml", SHA)


def test_failed_api_request_does_not_look_like_absent_or_successful_run(monkeypatch):
    monkeypatch.setattr(gate.subprocess, "run", lambda command, **kw:
        subprocess.CompletedProcess(command, 1, "", "HTTP 403: Resource not accessible"))
    with pytest.raises(gate.GateError, match="HTTP 403"):
        gate.fetch_runs(REPO, "docs.yml", SHA)


def test_refusal_reports_actual_latest_status(monkeypatch):
    monkeypatch.setattr(gate, "fetch_runs", lambda *args: [run_record(status="in_progress", conclusion=None)])
    with pytest.raises(gate.GateError, match="in_progress/-.*event=push"):
        gate.require_workflow(REPO, "validate.yml", SHA)
    monkeypatch.setattr(gate, "fetch_runs", lambda *args: [run_record(event="pull_request")])
    with pytest.raises(gate.GateError, match="completed/success.*event=pull_request"):
        gate.require_workflow(REPO, "validate.yml", SHA)


def test_cli_requires_both_workflows_and_rejects_other_repositories(monkeypatch, capsys):
    checked = []
    monkeypatch.setattr(gate, "check_checkout", lambda *args, **kwargs: None)
    def require(repository, workflow, sha):
        checked.append(workflow)
        if workflow == "docs.yml":
            raise gate.GateError("docs.yml still running")
        return run_record()
    monkeypatch.setattr(gate, "require_workflow", require)
    args = ["--repository", REPO, "--sha", SHA, "--ref", "refs/heads/main"]
    assert gate.main(args) == 1
    assert checked == ["validate.yml", "docs.yml"]
    assert "docs.yml still running" in capsys.readouterr().err
    checked.clear()
    assert gate.main(["--repository", "other/sipi", "--sha", SHA, "--ref", "refs/heads/main"]) == 1
    assert checked == []
