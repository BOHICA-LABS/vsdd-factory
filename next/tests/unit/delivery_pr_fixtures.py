"""Test support for ``pr`` mode (plan delivery-pr.md 2, 3.6, section 7).

``deliverable_pr`` builds on ``delivery_fixtures.deliverable``: a bare
repository as the remote ``up``, addressed ``https://github.com/acme/tally.git``
through ``url.<bare>.insteadOf``; ``develop`` pushed with its upstream;
``delivery.mode = "pr"``; the ``gh`` double first on ``PATH`` with
``GH_DOUBLE_STATE`` naming the double's state. One project carries a file
name with a space and a non-ASCII letter, and no fixture file is ignored by
git.

The stand-ins of the two promises: ``remote_choice`` (P10, team-core's
``branch_remote``, patched as the one attribute of the real module) and
``red_by_patch`` (P9, verdicts-rest's red lookup by patch id). Both live here,
never in product code.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from types import SimpleNamespace

from . import delivery_fixtures as fx
from . import _repo

STORY = fx.STORY
DOUBLE_DIR = Path(__file__).resolve().parents[1] / "doubles" / "gh"
ADDRESS = "https://github.com/acme/tally.git"


def _git(root, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if check and done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done.stdout


# ------------------------------------------------------------- the stand-ins ---


#: The module's own function, taken the first time a test stands an answer in
#: and never again: a test that stands a second answer in (``refusals`` does)
#: must not wrap the first test's stand-in, which is still installed until the
#: monkeypatch undoes it.
_PRISTINE: dict = {}


def remote_choice(monkeypatch, *, status: str = "upstream", remote: str = "up",
                  message: str = "", branch: str = "develop") -> None:
    """A chosen answer of team-core's ``branch_remote`` (P10): the one
    attribute of the real module is patched, so every other name of
    ``vsdd.state.remotes`` stays and a project initialised while the answer
    stands — a second ``make_project`` in the same test — reads the real
    module (STACK-delivery-pr-2). The answer is built with the module's own
    ``Choice``; every other state of the repository is answered by the real
    function, so a test reads what pr mode answers in fact: ``none`` for no
    remote, ``single`` for one remote with no upstream, ``ambiguous`` for
    several, ``other_ref`` for an upstream on another ref."""
    from vsdd.state import remotes

    if "branch_remote" not in _PRISTINE:
        _PRISTINE["branch_remote"] = remotes.branch_remote
    real = _PRISTINE["branch_remote"]

    def branch_remote(root, target: str):
        choice = real(root, target)
        if target == branch and choice.status == "upstream":
            return remotes.Choice(branch=target, status=status, remote=remote,
                                  message=message)
        return choice

    monkeypatch.setattr(remotes, "branch_remote", branch_remote)


def red_by_patch(monkeypatch) -> None:
    """Stand in the red lookup of promise P9 (verdicts-rest's D5): after
    ``record_base(N)`` the red record is found by its patch id along
    ``git rev-list --first-parent base..head``."""
    from vsdd.state import gate_evidence

    original = gate_evidence.evidence

    def evidence(project, gate: str, subject: str) -> dict | None:
        if gate != "red":
            return original(project, gate, subject)
        found = original(project, gate, subject)
        if found is not None:
            return found
        from vsdd.state.cycles import closure_find
        from vsdd.state.gate_evidence import patch_id
        from vsdd.state.store import root_of
        from vsdd.state.worktrees import head as tree_head

        root = root_of(project)
        closure = closure_find(root, "story", subject) or {}
        delivery = closure.get("delivery") or {}
        base = str(delivery.get("base", "") or "")
        if not base:
            return None
        tree = root / ".worktrees" / subject
        if not tree.is_dir():
            return None
        try:
            head = tree_head(tree)
            revs = _git(root, "rev-list", "--first-parent", f"{base}..{head}").splitlines()
        except Exception:  # noqa: BLE001 - the stand-in answers the promise alone
            return None
        marks = {patch_id(tree, base, one) for one in revs[:30]}
        for record in gate_evidence._evidence_records(project, subject, "red"):
            if not (record.get("passed") or record.get("refreeze")):
                continue
            mark = str(record.get("patch_id", "") or "")
            if mark and mark in marks:
                return record
        return None

    monkeypatch.setattr(gate_evidence, "evidence", evidence)
    # the demo gate binds the lookup by name at import time, so the stand-in
    # takes its binding as well: after record_base(N) its red lookup must find
    # the record by its patch id, whoever imported the lookup first
    from vsdd.gates import gate_demo

    monkeypatch.setattr(gate_demo, "evidence", evidence)


# ---------------------------------------------------------------- the fixture ---


def deliverable_pr(tmp_path, monkeypatch, *, ci: str = "required", story: str = STORY,
                   **kw) -> SimpleNamespace:
    """A project ready to deliver in ``pr`` mode: the local delivery's sample
    with a remote, the double and the mode set."""
    ns = fx.deliverable(tmp_path, story=story, **kw)
    root = Path(ns.root)

    bare = tmp_path / "remote.git"
    _git(root, "init", "--bare", "-b", "develop", str(bare))
    # The remote's configured address is the github one; the transport is
    # rewritten to the bare repository (plan delivery-pr.md 2, D3's fact).
    _git(root, "config", f"url.{bare}.insteadOf", ADDRESS)
    _git(root, "remote", "add", "up", ADDRESS)
    _git(root, "push", "-u", "up", "develop")

    _repo.set_keys(root, "delivery", mode="pr", ci=ci)
    _repo.set_keys(root, "state", push=False)

    state_dir = tmp_path / "gh-double"
    from tests.doubles.gh import control

    control.seed(state_dir, bare)

    monkeypatch.setenv("PATH", f"{DOUBLE_DIR}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("GH_DOUBLE_STATE", str(state_dir))
    return SimpleNamespace(
        **{**vars(ns), "bare": bare, "state_dir": state_dir, "address": ADDRESS}
    )


def set_checks(ns, number: int, rows: list) -> None:
    """The checks the double answers for one pull request."""
    from tests.doubles.gh import control

    control.set_checks(ns.state_dir, {number: rows})


def one_check(bucket: str, name: str = "ci", link: str = "https://ci/1") -> dict:
    return {"name": name, "bucket": bucket, "link": link}


def pull_link(number: int, name: str = "acme/tally") -> str:
    return f"https://github.com/{name}/pull/{number}"


def event_log(root) -> list:
    """Every event line of the project's log, parsed."""
    import json

    out = []
    for day in sorted((Path(root) / ".factory" / "local" / "events").glob("*.jsonl")):
        for line in day.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(json.loads(line))
    return out


def work(root, *, story: str = STORY, run: str = "",
         session: str = fx.story_ready.SESSION, seconds: float = 7200.0) -> dict:
    """One in-process run of the delivery work function, as
    ``delivery_fixtures.work`` builds it, with the job's budget sized for
    ``pr`` mode: the sequence makes hundreds of git calls before the first
    host call, and the slice fixture's 600 s default expires mid-call on a
    loaded machine (the limit reads as ``ran longer than 0 seconds``)."""
    from vsdd.delivery import deliver

    ctx = fx.job_context(root, story, run, session=session, seconds=seconds)
    return deliver.work(ctx)

def stamp_red_patch(root, story: str = STORY) -> None:
    """Stamp the story's red record with the patch id of the story's diff
    (the promise P9's lookup matches a record by its own ``patch_id``)."""
    from vsdd.state.gate_evidence import evidence_dir, patch_id

    tree = Path(fx.story_tree(root, story))
    base = fx.base_of(root, story)
    head = fx.commit_story_change and subprocess.run(
        ["git", "-C", str(tree), "rev-parse", "HEAD"],
        capture_output=True, text=True).stdout.strip()
    mark = patch_id(tree, base, head)
    directory = evidence_dir(root, story)
    for path in sorted(directory.glob("red.*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if not record.get("passed") and not record.get("refreeze"):
            continue
        record.setdefault("patch_id", mark)
        path.write_text(json.dumps(record, sort_keys=True), encoding="utf-8")
