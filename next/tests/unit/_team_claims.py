"""Test support for the claims unit (plan widen/wave-4/team-claims.md, section 2).

On ``_team_sync``'s ``pair`` (the origin and a second clone of one bare
repository) and ``survey_build_project`` (the story-ready project).
``stories(pair, n)`` makes ``n`` story files and lists them in the plan
closure's wave; ``caller(root)`` is the one maker of a caller marker in
this unit's tests; ``person(root, *args)`` runs ``bin/vsdd`` under a pty,
as a person's terminal is. Claims in the tests are made by the real
``claims.take``.
"""

from __future__ import annotations

import json
import os
import pty
import subprocess
from pathlib import Path

from tests.unit._team_sync import IDENTITY_EMAIL, IDENTITY_NAME, F, hook, pair  # noqa: F401

__all__ = [
    "CYCLE", "IDENTITY_EMAIL", "IDENTITY_NAME", "SESSION", "SERVED", "caller",
    "hook", "pair", "person", "catch_up", "served_pair", "stories", "take",
    "wave_story",
]

SESSION = "sess-team-claims"
CYCLE = "1.0"


def caller(root, session: str = SESSION) -> str:
    """The one maker of a caller marker this unit's tests use (the wave's
    rule 4: one maker, so the replay above origin-refusals changes it
    once)."""
    from tests.unit.survey_plan_project import caller_key as make

    return make(root, session=session)


def person(root, *args: str, timeout: int = 120,
           env: dict | None = None) -> tuple[int, str]:
    """``bin/vsdd`` under a pty: the person's terminal, no caller marker
    and a standard input that is a tty. ``env`` adds environment (a
    caller marker the survey rows read, say). Answers ``(exit, output)``."""
    master, slave = pty.openpty()
    environment = dict(os.environ)
    if env:
        environment.update(env)
    try:
        done = subprocess.run(
            [str(_launcher()), "-C", str(root), *args],
            stdin=slave, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=timeout, env=environment,
        )
        out = done.stdout.decode("utf-8", "replace")
        return done.returncode, out
    finally:
        os.close(master)
        os.close(slave)


def _launcher() -> Path:
    from tests.unit._fresh_repo import LAUNCHER

    return LAUNCHER


def wave_story(root, story: str, wave: str = "W-01", cycle: str = CYCLE) -> None:
    """One story file in the plan closure's ``wave``, as the wave survey's
    ``cycle_units`` lists them. The file is a real story artifact the
    registry validates at flush, in the epic directory the id's grammar
    names."""
    epic = f"E-{story[2:].split('.', 1)[0]}" if story.startswith("S-") else "E-1"
    rel = Path(root) / ".factory" / "stories" / epic / f"{story}.md"
    rel.parent.mkdir(parents=True, exist_ok=True)
    rel.write_text(
        "\n".join(
            [
                "---",
                f"id: {story}",
                "title: Sample story",
                "status: draft",
                f"cycle: \"{cycle}\"",
                "kind: fix",
                "priority: P1",
                "criticality: medium",
                "contracts: [BC-1.00.001]",
                "demo: false",
                "---",
                "",
                "## Acceptance criteria",
                "",
                "### AC-1 (BC-1.00.001)",
                "",
                "The sample behaves as the contract says.",
                "",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        waves = record.setdefault("waves", {})
        waves.setdefault(wave, [])
        if story not in waves[wave]:
            waves[wave].append(story)

    closure_update(root, cycle, "plan", "", mutate)


def stories(pair, n: int, *, wave: str = "W-01") -> list[str]:
    """``n`` story files on both clones of ``pair``, listed in the wave;
    the ids, ``S-1.01`` on."""
    ids = []
    for index in range(n):
        story = f"S-1.{index + 1:02d}"
        wave_story(pair.origin, story, wave=wave)
        wave_story(pair.clone, story, wave=wave)
        _sync_story_pair(pair, story)
        ids.append(story)
    return ids


def _sync_story_pair(pair, story: str) -> None:
    """Commit the story file on the origin and let the clone take it, so
    both mounts hold the same plan closure."""
    for root in (pair.origin, pair.clone):
        _commit_state(root, f"story {story}")


def _commit_state(root: Path, message: str) -> None:
    subprocess.run(["git", "-C", str(Path(root) / ".factory"), "add", "-A"],
                   check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(Path(root) / ".factory"), "commit", "-qm", message],
        check=False, capture_output=True,
    )


#: The address a team's delivery host serves (the pair's own spelling);
#: git's insteadOf rewrite puts the bare repository under it, so no test
#: reaches a network host.
SERVED = "git@github.com:vsdd-factory/pair.git"


def served_pair(tmp_path, project, *, caller_writer):
    """The story-ready ``project`` made the origin of a pair: a bare
    repository under ``tmp_path`` carries the state branch, the origin's
    remote is addressed the way a team's host serves it (``SERVED``,
    insteadOf-rewritten to the bare), and the second clone ``B`` is
    mounted by the real ``vsdd init`` and joined. Answers the namespace
    the ``pair`` fixture answers (``origin``, ``clone``, ``bare``,
    ``remote``), with the caller marker's key as ``key``."""
    import subprocess as sp
    from types import SimpleNamespace

    tmp_path = Path(tmp_path)
    bare = tmp_path / "bare.git"
    sp.run(["git", "clone", "--bare", str(project), str(bare)],
           check=True, capture_output=True)
    sp.run(["git", "-C", str(project), "remote", "add", "shared", str(bare)],
           check=True, capture_output=True)
    sp.run(["git", "-C", str(project / ".factory"), "push", "shared", F],
           check=True, capture_output=True)
    sp.run(["git", "-C", str(project), "remote", "set-url", "shared", SERVED],
           check=True, capture_output=True)
    sp.run(["git", "-C", str(project), "config", f"url.{bare}.insteadOf", SERVED],
           check=True, capture_output=True)
    clone = tmp_path / "clone-b"
    sp.run(["git", "clone", "-o", "upstream", str(bare), str(clone)],
           check=True, capture_output=True)
    sp.run(["git", "-C", str(clone), "remote", "set-url", "upstream", SERVED],
           check=True, capture_output=True)
    sp.run(["git", "-C", str(clone), "config", f"url.{bare}.insteadOf", SERVED],
           check=True, capture_output=True)
    sp.run(["git", "-C", str(clone), "config", "user.name", f"{IDENTITY_NAME} 2"],
           check=True, capture_output=True)
    sp.run(["git", "-C", str(clone), "config", "user.email",
            f"{IDENTITY_EMAIL}.2"], check=True, capture_output=True)
    from tests.unit._repo import set_keys

    set_keys(project, "delivery", mode="pr", ci="required")
    set_keys(project, "team", enabled=True)
    key = caller_writer(project)
    # B joins: the real init mounts the state branch the switch carried
    from vsdd.cli import dispatch
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(clone), "init"], stdout=out, stderr=err,
                         stdin_tty=True, environ={"HOME": str(tmp_path)})
    assert code == 0, err.getvalue()
    from vsdd.state.clone import clone_new, clone_read, clone_update
    from vsdd.state.store import StoreRefused

    head = subprocess.run(
        ["git", "-C", str(bare), "rev-parse", F],
        check=True, capture_output=True, text=True).stdout.strip()

    def _named_record(root, how, label):
        record = clone_read(root)
        if record is None:
            try:
                clone_new(root, how=how, label=label, remote_head=head)
            except StoreRefused as exc:
                if exc.code != "clone_exists":
                    raise
        elif not str((record.get("sync") or {}).get("remote_head", "")):
            # the record the init's own path left names no head; the take's
            # push lease reads it, and a placeholder zeroes lease is refused
            # by the mount's own descent check
            def _name_head(rec: dict) -> None:
                rec.setdefault("sync", {})["remote_head"] = head

            clone_update(root, _name_head)

    _named_record(project, "switched", "clone-a")
    _named_record(clone, "joined", "clone-b")
    # B mounted the state branch as it was pushed: team use off. The join
    # is the person's own line in the clone's factory.toml, as the switch
    # was on the origin (the pair's own shape). The first sync settles the
    # record's remote head, so a claim take of B's is leased truly.
    from vsdd.state.sync import sync as run_sync

    first = run_sync(clone, "sync")
    assert first["ok"] is True, first.get("error")
    set_keys(clone, "team", enabled=True)
    return SimpleNamespace(origin=project, clone=clone, bare=bare,
                           remote=str(bare), key=key)


def take(root, wants, **keyword) -> dict:
    """The real ``claims.take``, with the result's ``ok`` asserted here —
    ``assert taken["ok"] is True, taken``, so a test that forgot to look
    still fails. No importer of this helper expects a failed take; one
    that does calls ``claims.take`` and manages the budget itself. Each
    call is one tool invocation: a fresh process, so T-FRESH's budget
    starts here. The take budget is one deadline a process and is never
    renewed (finding ORCH-159): the helper sets ``claims._budget_until``
    back to ``0.0`` before each take, and a test of another unit that
    takes a claim uses this helper for the same reason."""
    from vsdd.state import claims
    from vsdd.state.claims import take as claim_take

    claims._budget_until = 0.0
    answer = claim_take(root, wants, **keyword)
    assert answer["ok"] is True, answer
    return answer


def catch_up(clone) -> dict:
    """A clone mounted before the remote moved: the first sync answers
    refused naming the commits it lacks, and the remedy it names — merge
    the state branch, then sync — brings the remote's work in (the remedy
    printed with the refusal, run as a person runs it). An untracked
    claim file is moved aside for the merge (fact F2) and set back if the
    merge did not bring it."""
    from vsdd.state import mount
    from vsdd.state.gitrun import git
    from vsdd.state.sync import sync as run_sync

    first = run_sync(clone, "sync")
    if first["state"] == "synced":
        return first
    moved = None
    for path in Path(clone / ".factory").glob("cycles/*/claims/*.json"):
        moved = (path.with_suffix(".json.behind"), path)
        path.rename(moved[0])
    git(clone / ".factory", "merge", "refs/remotes/upstream/" + mount.STATE_BRANCH)
    answer = run_sync(clone, "sync")
    if moved and moved[0].is_file() and not moved[1].is_file():
        moved[0].rename(moved[1])
    return answer


def dump(root, path: str, record: dict) -> None:
    """Write one JSON file under ``.factory`` with the tracked form."""
    target = Path(root) / ".factory" / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                      encoding="utf-8")
