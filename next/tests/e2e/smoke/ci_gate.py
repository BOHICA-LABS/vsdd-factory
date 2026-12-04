#!/usr/bin/env python3
"""The smoke job's gate (plan widen/wave-4/e2e-smoke.md 3.4): the one step
that decides whether the tier runs on this pull request.

    uv run --no-sync python -B tests/e2e/smoke/ci_gate.py >> "$GITHUB_OUTPUT"

The decision is :func:`decide`: ``run`` -- the changed paths touch
``plugins/``, ``workflow-lib/`` or ``tests/e2e/``; ``skip_paths`` -- they
do not; ``skip_fork`` -- no key and another head repository: a notice; and
``fail_secret`` -- no key here: the job fails with exit 1. A skip is the
grant (5.4): an unread diff runs the tier.
"""

from __future__ import annotations

import os
import subprocess
import sys

PREFIXES = ("plugins/", "workflow-lib/", "tests/e2e/")
GATE = "tests/e2e/smoke/ci_gate.py"


def decide(changed: list[str], has_key: bool, head_repo: str, base_repo: str) -> tuple[str, str]:
    """The decision over the changed paths and the secret: the answer and
    its notice. ``changed`` is the NUL-split list of
    ``git diff --name-only --relative -z origin/$BASE_REF...HEAD``. The
    paths are read first: a pull request whose paths do not call for the
    tier is skipped whatever the key's state (ci.md; a docs-only pull
    request with no key is a ``skip_paths``, never a ``fail_secret``)."""
    touched = [one for one in changed if one.startswith(PREFIXES)]
    if not touched:
        return "skip_paths", "no changed path touches plugins/, workflow-lib/ or tests/e2e/"
    if not has_key:
        if head_repo and base_repo and head_repo != base_repo:
            return "skip_fork", (
                "the pull request comes from another repository and carries no "
                "ANTHROPIC_API_KEY: the smoke tier runs on the merged branch."
            )
        return "fail_secret", (
            "the secret ANTHROPIC_API_KEY is empty: the owner sets it in the "
            "repository's settings, in their own terminal."
        )
    return "run", ""


def main() -> int:
    has_key = bool(os.environ.get("ANTHROPIC_API_KEY", ""))
    head_repo = os.environ.get("HEAD_REPO", "")
    base_repo = os.environ.get("BASE_REPO", "")
    base_ref = os.environ.get("BASE_REF", "main")
    changed = _changed(base_ref)
    answer, notice = decide(changed, has_key, head_repo, base_repo)
    if notice:
        # A notice the runner's own log shows as a banner, not a buried line.
        print(f"::notice::{notice}", file=sys.stderr)
    print(f"run={'true' if answer == 'run' else 'false'}")
    print(f"answer={answer}")
    if answer == "fail_secret":
        return 1
    return 0


def _changed(base_ref: str) -> list[str]:
    """The pull request's changed paths, NUL-separated names read as the
    diff prints them; a diff that cannot be read grants the run (5.4)."""
    try:
        done = subprocess.run(
            ["git", "diff", "--name-only", "--relative", "-z", f"origin/{base_ref}...HEAD"],
            capture_output=True, timeout=120,
        )
    except (OSError, subprocess.SubprocessError):
        return ["plugins/"]
    if done.returncode != 0:
        return ["plugins/"]
    return [one for one in done.stdout.decode("utf-8", "replace").split("\0") if one]


if __name__ == "__main__":
    sys.exit(main())
