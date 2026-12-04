"""The run of a clone: the three ends of ``run``, the closed environment,
the three callers and the limit (plan team-harness 7, ``tr`` rows)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

from tests.team.harness import (
    ADA,
    B_SKEW,
    GRACE,
    PLUGIN,
    HarnessError,
    make_team,
    marker,
    pid_live,
)
from vsdd.schema import load_registry, validate

_SCHEMAS = load_registry(PLUGIN / "schemas")


def _real_home() -> str:
    return os.environ.get("HOME", "")


def test_tr_paths(tmp_path: Path):
    """3.1's three ends: exited (``data`` the one JSON object), the limit
    passed (the group killed, ``code`` None), refused (``bad_argv``)."""
    team = make_team(tmp_path)
    try:
        exited = team.a.vsdd("status", "--json", who="none")
        assert exited.code == 0
        assert isinstance(exited.data, dict) and exited.data
        assert exited.timed_out is False

        sleeper = team.a.start(["/bin/sh", "-c", "sleep 30"], who="none")
        limited = sleeper.finish(timeout=1.5)
        assert limited.timed_out is True
        assert limited.code is None
        assert limited.data == {}
        assert limited.out == "" and limited.err == ""

        with pytest.raises(HarnessError) as taken:
            team.a.run([], who="none")
        assert taken.value.code == "bad_argv"
        with pytest.raises(HarnessError) as taken:
            team.a.run(["git", "status"], who="ghost")
        assert taken.value.code == "bad_who"
    finally:
        team.close()


def test_tr_env(tmp_path: Path):
    """The closed environment: exactly the harness's keys, none of the
    test's own, no path into the person's real home (Q14's rule 3)."""
    team = make_team(tmp_path)
    try:
        from tests.team.harness import CLOCKPATH, BINS

        seen = team.b.run(
            [sys.executable, "-B", "-c",
             "import json, os; print(json.dumps(dict(os.environ)))"],
            who="none", timeout=30,
        )
        assert seen.code == 0, seen.err
        env = json.loads(seen.out)
        expected = {
            "PATH", "HOME", "LC_ALL", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM",
            "XDG_CONFIG_HOME", "PYTHONPATH", "PYTHONDONTWRITEBYTECODE",
            "TEAM_GIT_LOG", "TEAM_REAL_GIT", "TEAM_HOOK_PYTHON", "TEAM_GH",
            "GH_DOUBLE_STATE", "GH_DOUBLE_PYTHON", "TEAM_CLOCK_SKEW",
        }
        if team.real_ssh:
            expected |= {"TEAM_REAL_SSH", "TEAM_SSH_KNOWN"}
        # macOS stamps its own process annotation onto every child; nothing
        # else of the runner's environment may leak
        extra_keys = {
            key for key in env if key not in expected
        }
        assert extra_keys <= {"__CF_USER_TEXT_ENCODING"}, sorted(extra_keys)
        assert expected <= set(env), sorted(expected - set(env))
        assert env["TEAM_CLOCK_SKEW"] == str(B_SKEW)  # B's only; A's is absent
        assert env["HOME"] == str(team.b.home)
        assert env["PYTHONPATH"] == str(CLOCKPATH)
        assert str(BINS) in env["PATH"].split(os.pathsep)[0]
        assert _real_home() not in env.values(), "the real HOME reaches a child"
        # a clone's git reads the marker of its own scratch configuration: a
        # key the repositories set nothing for
        config = team.b.home / ".gitconfig"
        config.write_text("[scratch]\n\tmarker = from-the-scratch-home\n", encoding="utf-8")
        assert team.b.git("config", "scratch.marker").strip() == "from-the-scratch-home"
        # an extra of the run wins over the base
        extra = team.b.env(extra={"TEAM_REAL_GIT": "/chosen/git"})
        assert extra["TEAM_REAL_GIT"] == "/chosen/git"
        assert extra["LC_ALL"] == "C"
    finally:
        team.close()


def test_tr_who(tmp_path: Path):
    """A probe sees the three callers: ``config set`` runs as a person and
    exits 2 otherwise (its T18); the marker fits its schema, measured with
    the product's own loader — no fallback branch when it cannot measure
    (Q13, WR-team-harness-4)."""
    team = make_team(tmp_path)
    try:
        person = team.a.vsdd("config", "set", "team.enabled", "true", who="person")
        assert person.code == 0, person.err

        key = marker(team.a, session="probe-session", agent_type="reviewer")
        schema = json.loads(
            (team.a.root / ".factory" / "local" / "hooks" / "calls" / f"{key}.json")
            .read_text(encoding="utf-8")
        )
        errors = validate(schema, _SCHEMAS["caller-marker.schema.json"], _SCHEMAS)
        assert not errors, errors
        assert len(schema["key"]) == 32, "the key is 32 characters, token_hex(16)"
        assert schema["session_id"] == "probe-session"
        assert schema["agent_type"] == "reviewer"

        agent = team.a.vsdd(
            "config", "set", "team.enabled", "false", who="agent",
            session="probe-session", agent_type="reviewer",
        )
        assert agent.code == 2, (agent.out, agent.err)

        neither = team.a.vsdd("config", "set", "team.enabled", "false", who="none")
        assert neither.code == 2, (neither.out, neither.err)

        # the person can set it back: the probe saw person and non-persons
        back = team.a.vsdd("config", "set", "team.enabled", "true", who="person")
        assert back.code == 0, back.err
    finally:
        team.close()


def test_tr_at_once(tmp_path: Path):
    """Row 3: two children of one clone run at once — each writes its own
    marker at its start and then waits, bounded, for the other's, so a
    start that waits for its child fails here."""
    team = make_team(tmp_path)
    try:
        marks = tmp_path / "overlap"
        marks.mkdir()

        def waiter(mine: str, other: str, word: str) -> list:
            script = (
                ': > "$1"; n=0;'
                'until [ -f "$2" ]; do sleep 0.05; n=$((n+1)); [ $n -lt 400 ] || exit 9; done;'
                'echo "$3"'
            )
            return [
                "/bin/sh", "-c", script, "sh",
                str(marks / mine), str(marks / other), word,
            ]

        first = team.a.start(waiter("one", "two", "one"), who="none")
        second = team.a.start(waiter("two", "one", "two"), who="none")
        one, two = first.finish(timeout=45), second.finish(timeout=45)
        assert one.code == two.code == 0, (one.out, one.err, two.out, two.err)
        assert (one.out.strip(), two.out.strip()) == ("one", "two"), (one.out, two.out)
    finally:
        team.close()


@pytest.mark.parametrize("layout", ["suite-global", "caller-home"])
def test_tr_own_config(tmp_path: Path, monkeypatch, layout: str):
    """The harness's own git runs closed: a stand-in ``HOME`` whose global
    git configuration lays a template with a marker file and its own user
    is seen by no repository of the team and no commit of one
    (WR-team-harness-5). Both arrangements a caller's git configuration can
    have are held — the suite's, where ``GIT_CONFIG_GLOBAL`` stands in the
    runner's environment, and a person's and a proof driver's, where it does
    not and git reads ``HOME`` — because outside pytest the harness's closed
    environment is the only thing that keeps a stand-in configuration out of
    the team."""
    standin = tmp_path / "standin-home"
    template = standin / "template"
    (template / "info").mkdir(parents=True)
    (template / "info" / "standin").write_text(
        "laid by the stand-in template\n", encoding="utf-8"
    )
    (standin / ".gitconfig").write_text(
        f"[init]\n\ttemplateDir = {template}\n"
        "[user]\n\tname = Stand-In\n\temail = stand-in@example.test\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("HOME", str(standin))
    if layout == "suite-global":
        # the suite's tests/conftest.py points GIT_CONFIG_GLOBAL at a file
        # of its own, so the stand-in sits where the suite's git looks
        monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(standin / ".gitconfig"))
    else:
        # a person's and a proof driver's arrangement: no GIT_CONFIG_GLOBAL
        # anywhere, and git reads HOME alone, which the stand-in occupies
        monkeypatch.delenv("GIT_CONFIG_GLOBAL", raising=False)
    team = make_team(tmp_path / "own")
    try:
        # the bare repository's hooks are the harness's own stubs, not the
        # stand-in template's absence (a git init run in the runner's own
        # environment fails here: no hooks directory is laid at all)
        hook = (team.bare / "hooks" / "pre-receive").read_text(encoding="utf-8")
        assert "receive-hook" in hook, hook
        # the identity came from the clone's own configuration, Ada's
        assert team.a.git("config", "user.name").strip() == ADA.name
        # no git of the team saw the stand-in's configuration
        assert team.a.git("config", "init.templateDir", check=False).strip() == ""
        # no repository of the team holds the template's marker: the bare
        # repository, B, C, a further clone and a long-history target
        late = team.clone("late", "upstream", person=GRACE, init=False)
        from tests.team.history import long_history

        long_history(team.bare, "wide", 2)
        spots = [
            ("the bare repository", team.bare / "info" / "standin"),
            ("B", team.b.root / ".git" / "info" / "standin"),
            ("C", team.c.root / ".git" / "info" / "standin"),
            ("the further clone", late.root / ".git" / "info" / "standin"),
        ]
        for name, marker_path in spots:
            assert not marker_path.exists(), f"the stand-in template reached {name}"
        # the stand-in's identity is in no commit of the team
        for repo in (team.bare, team.b.root, team.c.root, late.root):
            names = set(
                team.a.git("-C", str(repo), "log", "--all", "--format=%an")
                .strip().splitlines()
            )
            assert names <= {"Factory Test", "Ada", "Grace", "Hand"}, (repo, names)
        # a commit B makes is authored by the identity the harness pinned on
        # B, read through the clone's closed environment — never by the
        # stand-in configuration's own user (WR-team-harness-5)
        team.b.git("commit", "--allow-empty", "-qm", "authored by B")
        authors = set(team.b.git("log", "-1", "--format=%an|%cn").strip().splitlines())
        assert authors == {"Grace|Grace"}, authors
    finally:
        team.close()
        monkeypatch.undo()


def test_tr_limit(tmp_path: Path):
    """At the limit the child and its child are gone (5.3: the group of the
    harness's own Popen, not yet reaped); the reap after the kill is
    bounded, so a leader that is killed alone is ``not_reaped``, not a
    wait for an orphan."""
    team = make_team(tmp_path)
    try:
        note = tmp_path / "inner.pid"
        script = (
            'sleep 30 & echo $! > "$1"; wait'
        )
        child = team.a.start(
            ["/bin/sh", "-c", script, "sh", str(note)], who="none"
        )
        limited = child.finish(timeout=1.5)
        assert limited.timed_out is True
        inner = int(note.read_text().strip())
        # the kill lands on both processes; under load the kernel may need a
        # moment to finish the group kill (a bounded wait, never a sleep).
        # Gone reads by the harness's one liveness reader: in the hosted
        # container's PID 1, which reaps no orphan, a killed process stays
        # a zombie and the plain probe would read it as one that survived.
        import time as _time

        for pid in (child._proc.pid, inner):
            end = _time.monotonic() + 5.0
            while _time.monotonic() < end:
                if not pid_live(pid):
                    break
                _time.sleep(0.05)
            else:
                raise AssertionError(f"process {pid} survived the group kill")
    finally:
        team.close()


def test_tr_start_vsdd(tmp_path: Path):
    """``start_vsdd`` defaults to the agent's caller: one caller marker is
    written before the child starts, and the command answers 0
    (WR-team-harness-12)."""
    team = make_team(tmp_path)
    try:
        calls = team.a.root / ".factory" / "local" / "hooks" / "calls"
        before = set(calls.glob("*.json")) if calls.is_dir() else set()
        run = team.a.start_vsdd("status", "--json")
        after = set(calls.glob("*.json")) if calls.is_dir() else set()
        assert len(after - before) == 1, "start_vsdd wrote one caller marker"
        done = run.finish(timeout=60)
        assert done.code == 0 and not done.timed_out, done.err
        assert done.data, "the real vsdd answered"
    finally:
        team.close()


def test_tr_finish_default_limit(tmp_path: Path):
    """``finish`` without a timeout uses the limit the start was given
    (WR-team-harness-12): a 1.5 s start is capped by that limit, never by
    a general 120 s default. The call is direct, with no thread joined
    against the clock (WR-team-harness-C2-2)."""
    team = make_team(tmp_path)
    try:
        child = team.a.start(["/bin/sh", "-c", "sleep 30"], who="none", timeout=1.5)
        done = child.finish()
        assert done.timed_out is True
        assert done.code is None
        assert done.data == {}
    finally:
        team.close()
