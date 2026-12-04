#!/usr/bin/env python3
# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Require trusted validation of the exact revision before deploying SIPI docs.

Run from a full checkout with ``origin/main`` and the selected tag available.
GitHub CLI reads its token from the environment; this tool neither creates a
release nor publishes a package. The caller separately requires a public repo.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tomllib


ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "fieldalgo/sipi"
WORKFLOWS = ("validate.yml", "docs.yml")
SHA_PATTERN = re.compile(r"[0-9a-f]{40}")
TAG_PATTERN = re.compile(r"refs/tags/v[0-9]+\.[0-9]+\.[0-9]+(?:(?:a|b|rc)[0-9]+)?")


class GateError(RuntimeError):
    """The requested revision has not met the documentation publication rules."""


def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if result.returncode:
        raise GateError(f"Cannot verify Git revision: {result.stderr.strip() or 'git failed'}")
    return result.stdout.strip()


def check_checkout(root: Path, *, sha: str, ref: str) -> None:
    """Require the selected main/tag commit and its main ancestry locally."""
    if not SHA_PATTERN.fullmatch(sha):
        raise GateError("--sha must be a full lowercase 40-character commit SHA")
    is_tag = TAG_PATTERN.fullmatch(ref) is not None
    if ref != "refs/heads/main" and not is_tag:
        raise GateError("Only refs/heads/main or a versioned vX.Y.Z[aN|bN|rcN] tag can deploy")
    head = git(root, "rev-parse", "--verify", "HEAD^{commit}")
    if head != sha:
        raise GateError(f"Checkout HEAD {head} differs from requested commit {sha}")
    if is_tag:
        version = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
        if ref != f"refs/tags/v{version}":
            raise GateError(f"Tag {ref} does not match pyproject version {version}")
        if git(root, "cat-file", "-t", ref) != "tag":
            raise GateError(f"Release tag {ref} must be annotated")
        if git(root, "rev-parse", "--verify", ref + "^{commit}") != sha:
            raise GateError(f"Release tag {ref} does not point to requested commit {sha}")
    try:
        git(root, "rev-parse", "--verify", "refs/remotes/origin/main^{commit}")
    except GateError as error:
        raise GateError("origin/main is unavailable; fetch full history and tags before deployment") from error
    ancestry = subprocess.run(
        ["git", "merge-base", "--is-ancestor", sha, "refs/remotes/origin/main"],
        cwd=root, capture_output=True, text=True,
    )
    if ancestry.returncode:
        raise GateError(f"Commit {sha} is not verified as an ancestor of origin/main")


def select_run(runs: list[dict], *, repository: str, sha: str) -> dict | None:
    """Select an exact-commit successful run that actually executes validation.

    Draft pull requests can report an overall success with all validation jobs
    skipped. Only main pushes or explicit dispatches are eligible here.
    """
    for run in runs:
        trusted_event = (
            run.get("event") == "workflow_dispatch"
            or (run.get("event") == "push" and run.get("head_branch") == "main")
        )
        if (
            run.get("head_sha") == sha
            and (run.get("head_repository") or {}).get("full_name") == repository
            and run.get("status") == "completed"
            and run.get("conclusion") == "success"
            and trusted_event
        ):
            return run
    return None


def fetch_runs(repository: str, workflow: str, sha: str) -> list[dict]:
    """Read all matching workflow-run pages; never infer success from job names."""
    endpoint = f"repos/{repository}/actions/workflows/{workflow}/runs?head_sha={sha}&per_page=100"
    result = subprocess.run(
        ["gh", "api", "--paginate", "--slurp", endpoint],
        capture_output=True, text=True,
    )
    if result.returncode:
        raise GateError(f"Cannot read {workflow} runs: {result.stderr.strip() or 'GitHub CLI failed'}")
    try:
        pages = json.loads(result.stdout)
        if not isinstance(pages, list):
            raise ValueError("expected paginated API response")
        runs = []
        for page in pages:
            if not isinstance(page, dict) or not isinstance(page.get("workflow_runs"), list):
                raise ValueError("missing workflow_runs")
            if any(not isinstance(run, dict) for run in page["workflow_runs"]):
                raise ValueError("invalid workflow run")
            runs.extend(page["workflow_runs"])
        return runs
    except (json.JSONDecodeError, ValueError) as error:
        raise GateError(f"Cannot read {workflow} runs: invalid GitHub response ({error})") from error


def require_workflow(repository: str, workflow: str, sha: str) -> dict:
    runs = fetch_runs(repository, workflow, sha)
    selected = select_run(runs, repository=repository, sha=sha)
    if selected is not None:
        return selected
    exact = [run for run in runs if run.get("head_sha") == sha]
    if exact:
        latest = exact[0]
        status = f"{latest.get('status', 'unknown')}/{latest.get('conclusion') or '-'}"
        details = f"event={latest.get('event', 'unknown')}, branch={latest.get('head_branch') or '-'}"
        last = f"{status}, {details}, {latest.get('html_url') or 'URL unavailable'}"
    else:
        last = "none"
    raise GateError(
        f"No eligible successful {workflow} run on {sha}. Latest: {last}. "
        "Require a completed successful main push or workflow_dispatch in this repository; "
        "run the workflow on this commit and retry after it passes."
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--ref", required=True)
    args = parser.parse_args(argv)
    try:
        if args.repository != REPOSITORY:
            raise GateError(f"Documentation deployment is configured only for {REPOSITORY}")
        check_checkout(ROOT, sha=args.sha, ref=args.ref)
        for workflow in WORKFLOWS:
            run = require_workflow(args.repository, workflow, args.sha)
            print(f"{workflow} passed on {args.sha}: {run.get('html_url') or 'verified run'}")
    except (GateError, OSError, KeyError, tomllib.TOMLDecodeError) as error:
        print(f"Documentation deployment refused: {error}", file=sys.stderr)
        return 1
    print(f"Documentation deployment checks passed for {args.ref} at {args.sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
