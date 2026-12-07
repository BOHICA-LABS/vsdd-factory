"""The eight scenarios of tree ``T0`` (plan proof-team-1 1.1, 7; spec
proof-team.md "Scenarios"): s08, s10 to s13, s16, s18 and s22, each ending
as its paragraph of the page says, clause by clause, and asserting what it
counted. The 36 others are ``proof-team-2``'s (``l:complete`` holds the
eight alone while that part's delivery file is absent).

No scenario starts a session; every command runs through the harness's
real ``vsdd`` in a clone, or through C's plain git. Every wait is bounded
(D5), no scenario asserts seconds by the harness's clock, and a failing
clause is a finding on the package of its first check -- never a loosened
assertion (D6)."""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

import pytest

from tests.team import gitread as GR
from tests.team import walk as W
from tests.team import harness as H
from tests.team.mirror import mirror

F = W.F

#: The records the scenarios edit by hand: the plan closure of the cycle
#: the harness's project holds, and the configuration page.
_CYCLE = "c-1"
_CLOSURE = f"cycles/{_CYCLE}/units/plan.json"
_CYCLE_RECORD = f"cycles/{_CYCLE}/cycle.json"
_GUIDANCE = "specs/architecture/conventions.md"

#: The prelude a person's command runs behind in s16: it takes the pty as
#: its controlling terminal (TIOCSCTTY) and then execs the command, so ssh
#'s own prompts behave as they do at a person's terminal.
_CTTY_PRELUDE = (
    "import fcntl, os, sys, termios\n"
    "fcntl.ioctl(0, termios.TIOCSCTTY, 0)\n"
    "os.execvp(sys.argv[1], sys.argv[1:])\n"
)


def loopback_problem() -> str:
    """Why this process cannot bind a loopback port, or "" when it can
    (platform item 80; the sshd's own bind is s16's one outside wait). One
    home: the harness's own probe."""
    return "" if H.loopback_bindable() else "no loopback bind"


def require_loopback(daemon_output: str = "") -> None:
    """The one skip of the eight (5.1): where ``CI`` is unset, a failed
    bind skips with the bind's error, for no other reason; where it is
    set, a failed bind fails the scenario with the daemon's output."""
    problem = loopback_problem()
    if not problem:
        return
    if os.environ.get("CI"):
        raise AssertionError(
            "no loopback bind, and CI is set: the sshd would not serve "
            f"({problem}); the daemon said: {daemon_output}"
        )
    pytest.skip(f"no loopback bind on this machine: {problem}")


def _synced_team(tmp_path: Path, **kwargs):
    """The proof's premise: team use is on (PT is the team proof; every
    scenario of the page but the ones that name `team.enabled` false runs
    with it on, and a sync with team use off publishes no record of the
    mount). The five shared-fixtures scenarios of T0 (s10 to s13, s22) all
    want it on."""
    kwargs.setdefault("team", True)
    team = _patient_team(tmp_path, **kwargs)
    W.synced(team.a)
    W.synced(team.b)
    return team


def _patient_team(tmp_path: Path, **kwargs):
    """The team, built once on a fresh directory. No retry hides a race:
    a ``make_team`` refusal of the first build is the finding it is
    (D6), named with its code."""
    from tests.team.harness import make_team

    return make_team(tmp_path / "t0", **kwargs)


_FLUSH_PROGRAM = (
    "import json, sys\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "from vsdd.state.commits import flush\n"
    "print(json.dumps(flush(sys.argv[2], sys.argv[3])))\n"
)


def _flush_in(clone, message: str) -> dict:
    """The state's own flush, run by the product's code inside the clone:
    a child of ``Clone.run``, in the clone's closed environment -- the same
    door a person's command takes, and no name of another module's
    privates."""
    answer = clone.run(
        [
            sys.executable, "-B", "-c", _FLUSH_PROGRAM,
            str(H.CLI.parent), str(clone.root), message,
        ],
        who="none",
        timeout=300,
    )
    assert answer.code == 0, answer.err or answer.out
    return json.loads(answer.out)


def _publish(clone, message: str) -> dict:
    """Flush the clone's tracked state and sync it to the remote: the two
    calls a clone's own run makes."""
    flushed = _flush_in(clone, message)
    assert flushed.get("state") in ("committed", "clean"), flushed
    return W.synced(clone)


def _hand_commit(team, edit, message: str) -> str:
    """C edits the state branch by hand: fetch, commit on it, push. C is
    the outsider: plain git, no plugin, and C's pushes pass the hooks."""
    team.c.git("fetch", "origin")
    team.c.git("checkout", "-q", "-B", F, f"origin/{F}")
    edit(team.c.root)
    # -f: the state branch's own .gitignore hides .factory/local/, and the
    # hand commit is how a tracked local path sneaks out at all
    team.c.git("add", "-A", "-f")
    team.c.git("commit", "-qm", message)
    pushed = team.c.push(F)
    assert pushed.code == 0, pushed.err
    return pushed.out


def _bare_text(team, rel: str) -> str:
    return W.bare_git(team.bare, "show", f"{F}:{rel}")


def _status_of(clone) -> dict:
    answer = clone.vsdd("status", "--json", who="person", timeout=120)
    assert answer.code == 0, answer.err or answer.out
    return answer.data


# --------------------------------------------------------------------------
# 8. The state branch deleted.


def test_s08_the_state_branch_deleted(tmp_path: Path):
    """``missing``; no sync creates it again; after a person restores it
    with the plain push the sync names, the sync goes on [T-HISTORY]."""
    team = _patient_team(tmp_path, team=True)
    try:
        W.synced(team.a)
        W.synced(team.b)
        done = team.c.push(F, delete=True)
        assert done.code == 0, done.err
        assert team.remote.head(F) is None

        result = W.synced(team.a)
        assert result.get("state") == "missing", result
        remedy = str(result.get("remedy", ""))
        assert "push" in remedy and f"refs/heads/{F}" in remedy, remedy

        # no sync creates it again: a push would undo a deletion
        again = W.synced(team.a)
        assert again.get("state") == "missing", again
        assert team.remote.head(F) is None

        # the remedy as a person: the plain push the message names
        person = team.a.run(["sh", "-c", remedy], who="person", timeout=120)
        assert person.code == 0, person.err or person.out
        assert team.remote.head(F) is not None

        restored = W.synced(team.a)
        assert restored.get("state") == "synced", restored
        also = W.synced(team.b)
        assert also.get("state") == "synced", also
    finally:
        team.close()


# --------------------------------------------------------------------------
# 10. A record edited by hand.


def test_s10_a_record_edited_by_hand(tmp_path: Path):
    """A commit that breaks a closure stops its unit on both clones, with
    the path, commit and author, until a repair arrives; a valid one is
    listed as made outside the factory [T-INCOMING]."""
    team = _synced_team(tmp_path)
    try:
        original = _bare_text(team, _CLOSURE)
        head = team.c.git("rev-parse", "HEAD").strip()
        _hand_commit(
            team,
            lambda root: (root / _CLOSURE).write_text(
                json.dumps({"stage": 123, "state": "closed"}), encoding="utf-8"
            ),
            "hand: a closure that fails its schema",
        )
        broken = team.c.git("rev-parse", "HEAD").strip()
        assert broken != head
        # the broken record is named on both clones, path, commit and author
        for clone in (team.a, team.b):
            answer = W.synced(clone)
            named = _named_failing(answer)
            assert named, f"the sync of {clone.name} does not name the broken record"
            assert named.get("path") == _CLOSURE, named
            assert named.get("commit") == broken, (named, broken)
            assert named.get("author") == "Hand", named
            seen = _status_of(clone)
            problems = json.dumps(seen.get("problems", []))
            assert _CLOSURE in problems, seen.get("problems")
            assert "fails closure-record" in problems, seen.get("problems")
            # the unit is stopped: the route answers human until the repair
            assert (seen.get("next") or {}).get("kind") == "human", seen.get("next")

        # a valid one is listed as made outside the factory
        _hand_commit(
            team,
            lambda root: (root / "cycles" / _CYCLE / "units" / "hand-note.md").write_text(
                "a valid record no check refuses", encoding="utf-8"
            ),
            "hand: a valid record",
        )
        answer = W.synced(team.a)
        outside = [
            entry
            for entry in answer.get("hand_edits", [])
            if entry.get("path") == f"cycles/{_CYCLE}/units/hand-note.md"
        ]
        assert outside, answer

        # the repair arrives: the unit stops no more. A hand repair is
        # still named as made outside the factory; what stops is the
        # refusal, and the record reads whole again.
        _hand_commit(
            team,
            lambda root: (root / _CLOSURE).write_text(original, encoding="utf-8"),
            "hand: the repair",
        )
        answer = W.synced(team.a)
        assert _named_failing(answer).get("path") == _CLOSURE, answer
        seen = _status_of(team.a)
        assert "fails closure-record" not in json.dumps(seen.get("problems", [])), seen.get(
            "problems"
        )
        assert (seen.get("next") or {}).get("kind") != "human", seen.get("next")
    finally:
        team.close()


def _named_failing(answer: dict) -> dict:
    for entry in answer.get("hand_edits", []):
        if entry.get("path") == _CLOSURE:
            return entry
    return {}


# --------------------------------------------------------------------------
# 11. One record changed on two clones.


def test_s11_one_record_changed_on_two_clones(tmp_path: Path):
    """One ``code`` record no scope covers, changed on both clones in lines
    far apart (A's ``title``, B's ``request``): the remote's version stands
    whole, the other is set aside and named, and no record exists that
    neither clone wrote [T-COMBINE]."""
    team = _synced_team(tmp_path)
    try:
        # both edit before either publishes: two commits the other lacks,
        # four lines apart in the written record
        a_record = _CycleRecord(team.a, title="A's title, of A's line one")
        a_record.stage()
        b_record = _CycleRecord(team.b, request="brief, kept whole on B's side")
        b_record.stage()
        published = W.synced(team.a)
        assert published.get("state") == "synced", published
        answer = W.synced(team.b)
        aside = [e for e in answer.get("aside", []) if e.get("path") == _CYCLE_RECORD]
        assert aside, answer
        assert answer.get("state") in ("synced", "refused"), answer

        # the remote's version stands whole: it is A's record, every field
        # of it, in the mount of B
        mine = json.loads(_bare_text(team, _CYCLE_RECORD))
        assert mine == a_record.written, (mine, a_record.written)
        taken = W.tracked(team.b, _CYCLE_RECORD)
        assert taken == mine, taken

        # this clone's version is set aside under .factory/local/aside/,
        # and it is B's whole record, every field of it
        kept = team.b.root / ".factory" / "local" / "aside"
        bodies = [
            json.loads(one.read_text(encoding="utf-8"))
            for one in sorted(kept.rglob("*.json"))
        ]
        assert b_record.written in bodies, (bodies, b_record.written)
    finally:
        team.close()


class _CycleRecord:
    """One valid edit of the cycle record, written into the clone's mount
    and flushed; ``push`` publishes it through the sync. ``written`` is
    the record as the clone wrote it, the whole dict the combine is judged
    against."""

    def __init__(self, clone, title: "str | None" = None,
                 request: "str | None" = None):
        self.clone = clone
        self.title = title
        self.request = request
        self.written: dict = {}

    def stage(self) -> dict:
        target = self.clone.root / ".factory" / _CYCLE_RECORD
        record = json.loads(target.read_text(encoding="utf-8"))
        if self.title is not None:
            record["title"] = self.title
        if self.request is not None:
            record["request"] = self.request
        self.written = dict(record)
        # the record's own layout on disk (indent=2): the edit stays the
        # one line the scenario's paragraph names, not a rewrite of every
        # line of the record
        target.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        return _flush_in(self.clone, f"proof: {self.title or self.request}")

    def push(self) -> dict:
        return W.synced(self.clone)


# --------------------------------------------------------------------------
# 12. Text edited on both sides.


def test_s12_text_edited_on_both_sides(tmp_path: Path):
    """Different parts of ``conventions.md`` combine; the same line ends
    ``diverged`` with nothing pushed or lost, and after a merge by hand
    ``vsdd sync`` publishes [T-COMBINE]."""
    tracked_rel = _GUIDANCE
    team = _synced_team(tmp_path)
    try:
        # the file exists first: one clone plants it, the other takes it in
        _write_guidance(team.a, "## Conventions\n\nthe shared opening\n")
        _publish(team.a, "proof: the guidance file")
        assert W.synced(team.b).get("state") == "synced"
        # apart: A's heading at the top, B's closing line at the end; both
        # edit before either publishes
        _prepend_line(team.a, tracked_rel, "A's own heading\n")
        _append_line(team.b, tracked_rel, "\nB's closing line\n")
        _publish(team.a, "proof: A's heading")
        assert W.synced(team.b).get("state") == "synced"
        combined = _bare_text(team, tracked_rel)
        assert "A's own heading" in combined and "B's closing line" in combined, combined

        # the same line, on both sides: diverged
        _replace_once(team.a, "A's own heading", "A's one line")
        a_version = _publish(team.a, "proof: A's one line")
        assert a_version.get("state") == "synced", a_version
        a_version = _bare_text(team, tracked_rel)
        _replace_once(team.b, "A's own heading", "B's one line")
        from tests.unit._repo import set_keys

        set_keys(team.b.root, "team", enabled=True)
        flushed = _flush_in(team.b, "proof: B's one line")
        assert flushed.get("state") in ("committed", "clean"), flushed
        answer = W.synced(team.b)
        assert answer.get("state") == "diverged", answer
        assert "conventions.md" in str(answer.get("error", "")), answer
        # nothing pushed or lost: the remote still holds A's version
        assert _bare_text(team, tracked_rel) == a_version
        # B's own line survives the divergence in B's mount
        kept = (team.b.root / ".factory" / tracked_rel).read_text(encoding="utf-8")
        assert "B's one line" in kept, kept

        # a person's merge in .factory, then the sync publishes: the merge
        # conflicts (the same line, both sides), the person resolves it for
        # real, and every git exit of the resolution is checked
        merged = team.b.root / ".factory" / tracked_rel
        person = team.b.run(
            ["sh", "-c", f"git -C .factory merge --no-edit refs/remotes/upstream/{F}"],
            who="person",
            timeout=120,
        )
        assert person.code != 0, person.out  # the same line: a real conflict
        conflicted = merged.read_text(encoding="utf-8")
        for marker in ("<<<<<<<", "=======", ">>>>>>>"):
            assert marker in conflicted, conflicted
        resolved = "\n".join(
            line.replace("A's one line", "the person's merge").replace(
                "B's one line", "the person's merge"
            )
            for line in conflicted.splitlines()
            if not line.startswith(("<<<<<<<", "=======", ">>>>>>>"))
        ) + "\n"
        merged.write_text(resolved, encoding="utf-8")
        for words in (
            "git -C .factory add -A",
            "git -C .factory commit --no-edit -qm 'merged by hand'",
        ):
            done = team.b.run(["sh", "-c", words], who="person", timeout=120)
            assert done.code == 0, done.err or done.out
        published = W.synced(team.b)
        assert published.get("state") == "synced", published
        after = _bare_text(team, tracked_rel)
        assert "the person's merge" in after, after
        for marker in ("<<<<<<<", "=======", ">>>>>>>"):
            assert marker not in after, after
    finally:
        team.close()


def _append_line(clone, rel: str, text: str) -> None:
    target = clone.root / ".factory" / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    body = target.read_text(encoding="utf-8") if target.exists() else ""
    target.write_text(body + text, encoding="utf-8")


def _prepend_line(clone, rel: str, text: str) -> None:
    target = clone.root / ".factory" / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    body = target.read_text(encoding="utf-8") if target.exists() else ""
    target.write_text(text + body, encoding="utf-8")


def _write_guidance(clone, text: str) -> None:
    target = clone.root / ".factory" / _GUIDANCE
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def _replace_once(clone, old: str, new: str) -> None:
    target = clone.root / ".factory" / _GUIDANCE
    body = target.read_text(encoding="utf-8")
    assert old in body, body
    target.write_text(body.replace(old, new, 1), encoding="utf-8")


# --------------------------------------------------------------------------
# 13. Two notes.


def test_s13_two_notes(tmp_path: Path):
    """Each clone adds one; both are in ``notes.json`` on both clones
    [T-COMBINE]."""
    team = _synced_team(tmp_path)
    try:
        first = team.a.vsdd("note", "A's note, added on A", "--json", who="person")
        assert first.code == 0, first.err or first.out
        assert W.synced(team.a).get("state") == "synced"
        second = team.b.vsdd("note", "B's note, added on B", "--json", who="person")
        assert second.code == 0, second.err or second.out
        assert W.synced(team.b).get("state") == "synced"
        W.synced(team.a)
        for clone in (team.a, team.b):
            notes = W.tracked(clone, "notes.json")
            body = json.dumps(notes)
            assert "A's note, added on A" in body, notes
            assert "B's note, added on B" in body, notes
    finally:
        team.close()


# --------------------------------------------------------------------------
# 16. Prompts.


def test_s16_prompts_over_ssh(tmp_path: Path):
    """A fetch over ssh to a local sshd with an unknown host key, started
    from a pseudo-terminal, fails at once and leaves no process
    [T-REMOTE] (D5: "at once" is the cause -- ssh's own line and no
    limit's). The person's sync runs behind the controlling-terminal
    prelude, so the prompt's behaviour is ssh's own: a failed bind is
    read from the sshd's start failure, the daemon's output. On the sync's
    own path, though, the job worker's detachment and the network form
    hold together: with team use on the sync is a job, whose worker is
    started in a session of its own with standard input from the null
    device, so the sync's ssh never has the terminal -- the form's part
    (no askpass, no interactive helper) is what ``k:network_form`` holds,
    and this scenario's ssh's line is the message the form leaves."""
    team = _patient_team(tmp_path, team=True)
    try:
        try:
            sshd = team.sshd()
        except H.HarnessError as exc:
            require_loopback(str(exc))
            raise
        assert sshd.alive
        # the sync's own remote now speaks ssh; its address is no rewrite
        # of the team's, so the clone's insteadOf leaves it alone
        address = sshd.address(team.bare)
        team.a.git("remote", "set-url", "shared", address)
        before = len(team.a.git_calls())
        answer = team.a.run(
            [
                sys.executable, "-B", "-c", _CTTY_PRELUDE,
                sys.executable, "-B", str(H.CLI), "-C", str(team.a.root),
                "sync", "--json",
            ],
            who="person",
            timeout=120,
        )
        assert answer.code != 0, answer.out
        # not the limit: the failure is ssh's own, at once
        assert not answer.timed_out, answer.err or answer.out
        # ssh's own line: the unknown host key, not a hang, not a limit
        text = (answer.err + answer.out + json.dumps(answer.data)).lower()
        assert "host key" in text or "authenticity" in text, answer.err
        # the sync's reach over ssh is on the record (the listing and the
        # fetch), every call readable, and no client is left serving it
        calls = team.a.git_calls()[before:]
        nets = GR.network(calls)
        assert any(net.verb in ("fetch", "ls-remote") for net in nets), nets
        GR.assert_read(calls)
        assert sshd.clients() == [], sshd.clients()
    finally:
        team.close()


# --------------------------------------------------------------------------
# 18. Two remotes.


def test_s18_two_remotes(tmp_path: Path):
    """``vsdd init`` on a clone whose two remotes both hold the state
    branch mounts nothing until ``--remote`` names one; where B's remote
    is a mirror, ``vsdd doctor`` on A and B prints two addresses
    [T-JOIN, T-REMOTE]."""
    team = _patient_team(tmp_path, team=True)
    try:
        joined = team.clone("d", "shared", person=team.a.person, init=False)
        joined.git("remote", "add", "second", team.address)
        # both remotes hold the state branch: the listing of each is in the
        # clone, so the choice of one is the person's
        joined.git("fetch", "second")
        unnamed = joined.vsdd("init", "--json", who="person")
        reply = unnamed.err + unnamed.out + json.dumps(unnamed.data or {})
        assert "shared" in reply and "second" in reply, reply
        assert "unmounted" in reply, reply
        assert "--remote shared" in reply and "--remote second" in reply, reply
        mounted = joined.vsdd("init", "--remote", "shared", "--json", who="person")
        assert mounted.code == 0, mounted.err or mounted.out
        assert (mounted.data or {}).get("state") == "ready" or (mounted.data or {}).get(
            "mounted"
        ), mounted.data

        # where B's remote is a mirror, doctor prints two addresses
        looked = mirror(team)
        looked.serve(team.b)
        looked.refresh()
        his = _doctor_addresses(team.a)
        hers = _doctor_addresses(team.b)
        assert team.address in json.dumps(his), his
        assert looked.address in json.dumps(hers), hers
        assert json.dumps(his) != json.dumps(hers), (his, hers)
    finally:
        team.close()


def _doctor_uv_extra(clone) -> dict:
    """The machine's uv directory, first on the clone's closed PATH: the
    hook launcher refuses `uv_missing` without it, and a person's doctor on
    this machine finds uv (the runtime's own tool; the clone's closed PATH
    leaves it out). Empty when this machine has no uv, so the clone's env
    stays as the harness built it."""
    uv = shutil.which("uv")
    if uv is None:
        return {}
    return {"PATH": os.pathsep.join([str(Path(uv).resolve().parent), clone.env()["PATH"]])}


def _doctor_addresses(clone) -> dict:
    answer = clone.vsdd(
        "doctor", "--json", who="person", timeout=300, extra=_doctor_uv_extra(clone)
    )
    assert answer.code == 0, answer.err or answer.out
    return answer.data


# --------------------------------------------------------------------------
# 22. One machine's data.


def test_s22_one_machines_data(tmp_path: Path):
    """A ``factory.toml`` with an absolute path is not pushed and the key
    is named; a path under ``local/`` in a commit C pushed is refused
    [T-LOCAL]. The absolute path has two homes of refusal (ORCH-847): a
    ``[paths]`` value stops at the configuration's loader -- ``config set``
    refuses it and writes nothing, and typed into the file by hand it
    fails the sync before any push -- and a path key the loader does not
    judge (``delivery.protected_paths``) is refused at the push by
    T-LOCAL."""
    team = _synced_team(tmp_path)
    try:
        absolute = tmp_path / "elsewhere" / "tests"
        absolute.mkdir(parents=True, exist_ok=True)
        config = team.a.root / ".factory" / "factory.toml"
        stood = config.read_text(encoding="utf-8")

        # a [paths] value: `config set` refuses it and names the key, the
        # file stands as it was, and nothing of it is pushed
        named = team.a.vsdd(
            "config", "set", "paths.tests", json.dumps([str(absolute)]), "--json", who="person"
        )
        assert named.code == 2, named.err or named.out
        said = named.out + named.err
        assert "[paths].tests" in said and "an absolute path" in said, said
        assert str(absolute) not in said, said
        assert config.read_text(encoding="utf-8") == stood
        assert W.synced(team.a).get("state") == "synced"
        assert str(absolute) not in _bare_text(team, "factory.toml")

        # the same value typed into the file by hand and committed: the
        # sync fails at the load and names the key, the remote unmoved
        remote_head = W.bare_git(team.bare, "rev-parse", F)
        typed = 'tests = ["tests/**"]'
        assert stood.count(typed) == 1, stood
        config.write_text(
            stood.replace(typed, "tests = " + json.dumps([str(absolute)])), encoding="utf-8"
        )
        team.a.git("-C", str(config.parent), "add", "factory.toml")
        team.a.git("-C", str(config.parent), "commit", "-qm", "hand: an absolute path class")
        failed = W.synced(team.a)
        assert failed.get("state") == "failed", failed
        error = str(failed.get("error", ""))
        assert "does not load" in error and "[paths].tests" in error, failed
        assert str(absolute) not in error, failed
        assert W.bare_git(team.bare, "rev-parse", F) == remote_head

        # the key set right again, the sync publishes
        clear = team.a.vsdd(
            "config", "set", "paths.tests", json.dumps(["tests"]), "--json", who="person"
        )
        assert clear.code == 0, clear.err or clear.out
        assert W.synced(team.a).get("state") == "synced"
        assert str(absolute) not in _bare_text(team, "factory.toml")

        # a path key the loader does not judge: `config set` takes it, and
        # T-LOCAL refuses it at the push and names the key
        named = team.a.vsdd(
            "config", "set", "delivery.protected_paths", json.dumps([str(absolute)]),
            "--json", who="person",
        )
        assert named.code == 0, named.err or named.out
        answer = W.synced(team.a)
        assert answer.get("state") == "refused", answer
        assert "T-LOCAL" in str(answer.get("error", "")), answer
        assert "delivery.protected_paths" in str(answer.get("error", "")), answer
        remote = _bare_text(team, "factory.toml")
        assert str(absolute) not in remote, remote

        # the key set right again, the sync publishes
        clear = team.a.vsdd(
            "config", "set", "delivery.protected_paths", json.dumps([]), "--json", who="person"
        )
        assert clear.code == 0, clear.err or clear.out
        assert W.synced(team.a).get("state") == "synced"

        # a path under local/ in a commit C pushed is refused: the sync
        # answers refused, names the rule and the path, and nothing of the
        # commit reaches A's mount
        _hand_commit(
            team,
            lambda root: (root / "local").mkdir(parents=True, exist_ok=True)
            or (root / "local" / "x").write_text("one machine's", encoding="utf-8"),
            "hand: a local path leaves the clone",
        )
        result = W.synced(team.a)
        body = json.dumps(result)
        assert result.get("state") == "refused", result
        assert "T-LOCAL" in body, result
        assert "local/x" in body, result
        assert not (team.a.root / ".factory" / "local" / "x").exists(), body
        # and it stays refused: no sync papers over the pushed path
        again = W.synced(team.a)
        assert again.get("state") == "refused", again
    finally:
        team.close()
