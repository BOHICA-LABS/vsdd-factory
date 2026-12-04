"""The tools of the team proof: the reader of the recorded git calls, the
mirror, the scenario support and the overlay (plan proof-team-1 3.1 to 3.4,
7; spec proof-team.md "The harness").

No test here starts a session; every command runs through the harness's
real ``vsdd`` in a clone, as the product writes its own records.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tests.team import gitread as GR
from tests.team import harness as H
from tests.team import walk as W
from tests.team.gitlog import Call
from tests.team.harness import HarnessError
from tests.team.mirror import mirror
from tests.team.test_proof_team_base import _hand_commit, _patient_team

F = W.F


def call(*argv) -> Call:
    return Call("/repo", argv)


# --------------------------------------------------------------------------
# k:reader (K16) -- the grammar, by hand from T-REMOTE and T-PUSH


class TestReader:
    def test_both_forms_of_each_verb(self):
        """T-REMOTE's own two forms, read whole: the state branch's fetch
        into its remote-tracking ref, and the push of a story branch with
        its lease."""
        nets = GR.network(
            [
                call(
                    "fetch",
                    "shared",
                    "+refs/heads/factory-artifacts:refs/remotes/shared/factory-artifacts",
                ),
                call(
                    "push",
                    "--force-with-lease=refs/heads/factory-artifacts:" + "a" * 40,
                    "shared",
                    "refs/heads/factory-artifacts:refs/heads/factory-artifacts",
                ),
                call("ls-remote", "--exit-code", "--heads", "shared", "refs/heads/main"),
            ]
        )
        assert [net.verb for net in nets] == ["fetch", "push", "ls-remote"]
        assert nets[0].remote == "shared"
        assert nets[0].refspecs == (
            "+refs/heads/factory-artifacts:refs/remotes/shared/factory-artifacts",
        )
        assert nets[1].lease == ("refs/heads/factory-artifacts:" + "a" * 40,)
        assert nets[2].refspecs == ("refs/heads/main",)

    def test_a_fetch_into_refs_heads_is_named(self):
        nets = GR.network([call("fetch", "shared", "+main:refs/heads/x")])
        assert [net.refspecs for net in GR.into_heads(nets)] == [("+main:refs/heads/x",)]

    def test_a_bare_fetch_is_named(self):
        nets = GR.network([call("fetch", "--depth=1", "shared")])
        assert GR.bare_fetches(nets) == nets

    def test_pull_remote_update_and_clone_are_unread(self):
        unread = GR.unread(
            [
                call("pull", "shared"),
                call("remote", "update"),
                call("clone", "--mirror", "somewhere", "elsewhere"),
                call("remote", "prune", "shared"),
                call("archive", "--remote=shared", "HEAD"),
                call("submodule", "update"),
                call("send-pack", "shared"),
                call("fetch-pack", "shared"),
            ]
        )
        assert len(unread) == 8, unread
        assert GR.unread([call("remote", "show", "shared")])

    def test_a_plain_git_remote_is_no_call(self):
        assert GR.unread(
            [
                call("remote"),
                call("remote", "get-url", "origin"),
                call("remote", "-v"),
                call("status"),
                call("log", "--oneline", "-3"),
            ]
        ) == []

    def test_a_push_without_the_lease_is_named(self):
        nets = GR.network(
            [call("push", "shared", "refs/heads/x:refs/heads/factory-artifacts")]
        )
        assert GR.unleased(nets, "factory-artifacts") == nets

    def test_a_lease_of_thirty_nine_hex_is_unread(self):
        assert GR.unread(
            [
                call(
                    "push",
                    "--force-with-lease=refs/heads/factory-artifacts:" + "a" * 39,
                    "shared",
                    "refs/heads/x:refs/heads/x",
                )
            ]
        )

    def test_a_lease_on_another_ref_does_not_lease_this_branch(self):
        nets = GR.network(
            [
                call(
                    "push",
                    "--force-with-lease=refs/heads/other:" + "a" * 40,
                    "shared",
                    "refs/heads/x:refs/heads/x",
                )
            ]
        )
        assert GR.unleased(nets, "x") == nets
        assert GR.unleased(nets, "other") == []

    def test_two_leases_are_examined_each_for_its_own_ref(self):
        """A push that leases two refs holds this branch by the lease that
        names it, whichever order the leases stand in."""
        both = [
            call(
                "push",
                "--force-with-lease=refs/heads/factory-artifacts:" + "a" * 40,
                "--force-with-lease=refs/heads/other:" + "b" * 40,
                "shared",
                "refs/heads/x:refs/heads/factory-artifacts",
            ),
            call(
                "push",
                "--force-with-lease=refs/heads/other:" + "b" * 40,
                "--force-with-lease=refs/heads/factory-artifacts:" + "a" * 40,
                "shared",
                "refs/heads/x:refs/heads/factory-artifacts",
            ),
        ]
        assert GR.unleased(GR.network(both), "factory-artifacts") == []
        leased_other = [
            call(
                "push",
                "--force-with-lease=refs/heads/other:" + "b" * 40,
                "shared",
                "refs/heads/x:refs/heads/factory-artifacts",
            )
        ]
        assert GR.unleased(GR.network(leased_other), "factory-artifacts")

    def test_a_lease_before_or_after_the_remote_is_read(self):
        """A lease is an option wherever it stands before the refspec, as
        git reads one (ORCH-276): the product's push names the remote
        first and the lease after it, and the reader reads the two orders
        the same. A lease after the refspec is no order the grammar
        reads."""
        lease = "refs/heads/factory-artifacts:" + "a" * 40
        refspec = "refs/heads/factory-artifacts:refs/heads/factory-artifacts"
        first = GR.network(
            [call("push", "--force-with-lease=" + lease, "shared", refspec)]
        )
        second = GR.network(
            [call("push", "shared", "--force-with-lease=" + lease, refspec)]
        )
        assert first and second, (first, second)
        assert second[0].lease == (lease,) and second[0].remote == "shared"
        assert GR.unread(
            [call("push", "shared", refspec, "--force-with-lease=" + lease)]
        )

    def test_minus_c_and_minus_c_come_first(self):
        nets = GR.network(
            [
                call(
                    "-C",
                    "/elsewhere",
                    "-c",
                    "core.askPass=",
                    "-c",
                    "credential.interactive=false",
                    "fetch",
                    "--quiet",
                    "shared",
                )
            ]
        )
        assert nets and nets[0].remote == "shared" and nets[0].verb == "fetch"

    def test_an_option_the_grammar_lacks_is_unread(self):
        assert GR.unread([call("fetch", "--tags", "shared")])
        assert GR.unread([call("push", "--force", "shared", "x:refs/heads/x")])

    def test_a_push_with_no_refspec_is_unread(self):
        """5.4: a push names its refspec; every other form is outside the
        grammar (D4: the reader fails what it cannot read)."""
        assert GR.unread([call("push", "shared")])
        assert GR.unread([call("push", "HEAD")])
        assert GR.unread([call("push", "shared", "factory-artifacts")])
        assert GR.unread(
            [
                call(
                    "push",
                    "shared",
                    "refs/heads/x:refs/heads/x",
                    "refs/heads/y:refs/heads/y",
                )
            ]
        )

    def test_a_push_with_no_remote_is_unread(self):
        assert GR.unread([call("push")])
        assert GR.unread([call("ls-remote")])

    def test_a_fetch_refspec_without_a_colon_is_unread(self):
        assert GR.unread([call("fetch", "shared", "main")])
        assert not GR.unread(
            [call("fetch", "shared", "main:refs/remotes/shared/main")]
        )

    def test_an_option_after_the_remote_is_unread(self):
        assert GR.unread([call("fetch", "shared", "--quiet")])
        assert GR.unread([call("ls-remote", "shared", "--heads")])

    def test_a_pair_value_without_equals_is_unread(self):
        assert GR.unread([call("-c", "core.askPass", "fetch", "shared")])
        assert not GR.unread([call("-c", "core.askPass=", "fetch", "shared")])

    def test_global_pairs_with_separate_values_are_read(self):
        """``--git-dir <d>``, ``--work-tree <w>`` and ``--namespace <n>``
        given as separate words: git runs the verb, so the reader reads
        past the option's value and names it."""
        nets = GR.network(
            [call("--git-dir", "/srv/git/x.git", "ls-remote", "shared")]
        )
        assert nets and nets[0].verb == "ls-remote" and nets[0].remote == "shared"
        assert GR.unread([call("--git-dir", "/srv/git/x.git", "pull", "shared")])

    def test_a_remote_add_that_fetches_is_unread(self):
        """The reader denies by default: ``remote add -f`` and its long form
        ``--fetch`` fetch, so both are unread; a plain ``remote add`` takes
        no host and is no call."""
        assert GR.unread([call("remote", "add", "-f", "shared", "/srv/x.git")])
        assert GR.unread([call("remote", "add", "--fetch", "shared", "/srv/x.git")])
        assert not GR.unread([call("remote", "add", "shared", "/srv/x.git")])

    def test_the_offline_forms_of_remote_are_no_call(self):
        """The closed grammar of ``remote``: plain, -v, get-url, set-url,
        rename, remove -- no call of them contacts a host."""
        assert GR.unread(
            [
                call("remote"),
                call("remote", "-v"),
                call("remote", "--verbose"),
                call("remote", "get-url", "origin"),
                call("remote", "set-url", "shared", "ssh://host/tally.git"),
                call("remote", "rename", "shared", "renamed"),
                call("remote", "remove", "renamed"),
            ]
        ) == []

    def test_an_alias_call_is_unread(self):
        """``-c alias.p=push``: the verb names no builtin, and an alias may
        resolve to anything -- unread, never read."""
        assert GR.unread(
            [call("-c", "alias.p=push", "p", "origin", "a:refs/heads/a")]
        )
        assert GR.unread(
            [call("-c", "alias.f=fetch", "--no-pager", "f", "shared")]
        )

    def test_an_unknown_leading_word_is_unread(self):
        """A word where an option or the verb stands that the locator does
        not know is unread, not read past (D4: deny by default)."""
        assert GR.unread([call("--nightly", "status")])
        assert GR.unread([call("--answer=yesterday", "status")])

    def test_a_flags_only_call_is_no_call(self):
        """A call that spells no subcommand at all -- known global flags
        only -- runs nothing remote (the product's ``git --version`` in a
        clone is on every reading scenario's record)."""
        assert GR.unread([call("--version")]) == []
        assert GR.unread([call("--no-pager", "--bare")]) == []

    def test_assert_read_raises_unread_call(self):
        with pytest.raises(HarnessError) as taken:
            GR.assert_read([call("pull", "shared")])
        assert taken.value.code == "unread_call"
        GR.assert_read([call("remote"), call("fetch", "shared", "x:refs/remotes/shared/x")])

    def test_the_products_network_commands_are_a_subset(self):
        """One home (plan 3.1): the product's table is read, never retyped;
        k:reader ties it to be a subset of the reader's set."""
        from vsdd.state.gitrun import NETWORK_COMMANDS

        assert set(NETWORK_COMMANDS) <= set(GR.REMOTE_COMMANDS)

    def test_the_offline_set_and_the_remote_set_are_disjoint(self):
        """One home, the other side (WR-proof-team-1-C2-1): ``unread``
        decides by ``REMOTE_COMMANDS`` and by ``_OFFLINE_BUILTINS``, so a
        verb no member of the first is judged by the second alone."""
        assert GR._OFFLINE_BUILTINS.isdisjoint(GR.REMOTE_COMMANDS)

    def test_a_remote_add_by_allow_list(self):
        """The closed grammar of ``remote add`` (WR-proof-team-1-11): only
        the options of the allow-list, spelled whole, are read; git
        matches a long option by its prefix and bundles its shorts, so
        ``-ft`` and ``--fet`` name the ``--fetch`` that fetches — unread,
        never offline."""
        assert GR.unread([call("remote", "add", "-ft", "main", "x", "/srv/x.git")])
        assert GR.unread([call("remote", "add", "--fet", "x", "/srv/x.git")])
        assert GR.unread([call("remote", "add", "--fetc", "x", "/srv/x.git")])
        for words in (
            ["x", "/srv/x.git"],
            ["-t", "main", "x", "/srv/x.git"],
            ["-m", "master", "x", "/srv/x.git"],
            ["--mirror=fetch", "x", "/srv/x.git"],
            ["--mirror=push", "x", "/srv/x.git"],
            ["--tags", "x", "/srv/x.git"],
            ["--no-tags", "x", "/srv/x.git"],
            ["--no-fetch", "x", "/srv/x.git"],
        ):
            assert not GR.unread([call("remote", "add", *words)]), words

    def test_the_maintenance_tasks_are_unread(self):
        """``maintenance`` is no offline builtin (WR-proof-team-1-11): a
        task of it runs git's own fetch per remote, and a verb the offline
        set does not hold is unread."""
        assert GR.unread([call("maintenance", "run", "--task=prefetch")])
        assert GR.unread([call("maintenance", "run")])

    def test_differential_against_real_git(self, tmp_path: Path):
        """The reader against the real git (WR-proof-team-1-11): a corpus
        of ``remote add`` option forms, a pull, the product's leased push
        and the maintenance tasks, each run against a local bare
        repository under GIT_TRACE=1; every form whose trace shows a
        transport child (git fetch, upload-pack, receive-pack, remote-*)
        is read as a call or as unread — the reader may refuse too much,
        never too little."""
        import os as _os
        import shutil as _shutil
        import subprocess as _sp

        bare = tmp_path / "differential.git"
        template = tmp_path / "template"
        identity = ["-c", "user.name=d", "-c", "user.email=d@e.invalid"]
        done = _sp.run(
            ["git", "init", "--quiet", "--initial-branch", "main", str(template)],
            capture_output=True,
        )
        assert done.returncode == 0, done.stderr
        done = _sp.run(
            ["git", "-C", str(template), *identity, "commit", "--allow-empty", "-qm", "d"],
            capture_output=True,
        )
        assert done.returncode == 0, done.stderr
        done = _sp.run(
            ["git", "clone", "--quiet", "--mirror", str(template), str(bare)],
            capture_output=True,
        )
        assert done.returncode == 0, done.stderr
        head = _sp.run(
            ["git", "-C", str(template), "rev-parse", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        leased = [
            "push", str(bare),
            f"--force-with-lease=refs/heads/main:{head}",
            f"{head}:refs/heads/differential",
        ]
        # each form carries what the reader answers where git's own trace
        # shows the transport: the deny-by-default forms (the options of
        # ``remote add`` git may match as the fetching ``--fetch``, the
        # maintenance tasks) are unread; the product's leased push is read
        # whole, its lease in the Net a scenario's judgement looks at
        corpus = [
            (["remote", "add", *options, "peer", str(bare)], "unread")
            for options in (
                [], ["-f"], ["--fetch"], ["-ft", "main"], ["--fet", "peer"],
                ["--fetc", "peer"], ["-t", "main"], ["-m", "master"],
                ["--mirror=fetch"], ["--mirror=push"], ["--tags"],
                ["--no-tags"], ["--no-fetch"],
            )
        ] + [
            (["pull", str(bare), "main"], "unread"),
            (leased, "call"),
            (["maintenance", "run", "--task=prefetch"], "unread"),
        ]
        environment = dict(_os.environ)
        environment["GIT_TRACE"] = "1"
        for index, (argv, want) in enumerate(corpus):
            work = tmp_path / f"work-{index}"
            _shutil.copytree(template, work)
            done = _sp.run(
                ["git", "-C", str(work), *argv],
                capture_output=True, text=True, env=environment,
            )
            if not _transport_children(done.stderr):
                continue
            named = GR.network([Call(str(work), tuple(argv))])
            verdict = GR.unread([Call(str(work), tuple(argv))])
            if want == "call":
                assert named, f"the reader leaves a form git transported unread: {argv}"
            else:
                assert verdict, (
                    f"the reader reads a form git transported as an offline"
                    f" call: {argv}"
                )
        # the product's leased push, the exact shape of
        # state/sync_push.py::push_commit's call, is read whole: its lease
        # stands in the Net, where a scenario's judgement looks for it
        nets = GR.network([Call(str(template), tuple(leased))])
        assert nets and nets[0].verb == "push" and nets[0].lease, leased
        assert nets[0].lease == (f"refs/heads/main:{head}",), nets[0]


def _transport_children(trace: str) -> bool:
    """Whether git's own trace (GIT_TRACE=1) shows a transport child: the
    ``run_command`` lines of a fetch, an upload-pack, a receive-pack or a
    remote- connection."""
    words = ("fetch", "upload-pack", "receive-pack", "remote-")
    return any(
        "run_command" in line and any(word in line for word in words)
        for line in trace.splitlines()
    )


# --------------------------------------------------------------------------
# The reader over a clone's real record: k:unread, first accepted


def test_k_unread_after_a_sync(tmp_path: Path):
    """A sync's own calls are all readable (5.4: what the reader cannot
    read fails the scenario); a sync with a state change of its own
    pushes, and the push of the state branch -- the product's own leased
    form, the remote first and the lease after it -- is on the record
    readable (ORCH-276); a planted call of another member is named."""
    team = _patient_team(tmp_path, team=True)
    try:
        before = len(team.a.git_calls())
        answer = W.synced(team.a)
        assert answer.get("state") == "synced", answer
        # a state change of this clone's own: the next sync publishes it,
        # and the push is the product's, spelled as
        # state/sync_push.py::push_commit spells it
        named = team.a.vsdd(
            "config", "set", "paths.tests", json.dumps(["tests"]),
            "--json", who="person",
        )
        assert named.code == 0, named.err or named.out
        before_push = len(team.a.git_calls())
        answer = W.synced(team.a)
        assert answer.get("state") == "synced", answer
        push_window = team.a.git_calls()[before_push:]
        GR.assert_read(push_window)
        pushed = [one for one in GR.network(push_window) if one.verb == "push"]
        assert pushed and pushed[0].lease, push_window
        calls = team.a.git_calls()[before:]
        GR.assert_read(calls)
        nets = GR.network(calls)
        assert nets, "a team sync makes network calls"
        assert GR.into_heads(nets) == []  # no fetch writes refs/heads/
        assert GR.bare_fetches(nets) == []
        assert GR.unleased(nets, F) == []
        # a sync with something to take in fetches: C commits a state change
        team.c.git("fetch", "origin")
        team.c.git("checkout", "-q", "-B", F, "origin/" + F)
        note = team.c.root / "cycles" / "c-1" / "units" / "hand-note.md"
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text("a valid record, outside the factory", encoding="utf-8")
        team.c.git("add", "-A")
        team.c.git("commit", "-qm", "hand: a record for the next sync")
        pushed = team.c.push(F)
        assert pushed.code == 0, pushed.err
        before2 = len(team.a.git_calls())
        second = W.synced(team.a)
        assert second.get("state") == "synced", second
        fetch_calls = team.a.git_calls()[before2:]
        fetched = GR.network(fetch_calls)
        assert any(net.verb == "fetch" for net in fetched), fetch_calls
        GR.assert_read(fetch_calls)
        with pytest.raises(HarnessError) as taken:
            GR.assert_read([*calls, call("pull", "shared")])
        assert taken.value.code == "unread_call"
    finally:
        team.close()


# --------------------------------------------------------------------------
# k:network_form -- the product's network form behind a controlling terminal


def test_k_network_form(tmp_path: Path):
    """T-REMOTE's form, as a person: ``gitrun``'s network form runs
    ``ls-remote`` over ssh with no askpass program and no interactive
    credential helper, so an unknown host key fails at once with ssh's own
    line, and never waits for a person at a prompt. (The sync's own path
    holds the job worker's detachment together with this form -- s16; this
    row is the form's alone, in a short child behind the same prelude.)"""
    from tests.team.test_proof_team_base import _CTTY_PRELUDE, require_loopback

    team = _patient_team(tmp_path, team=True)
    try:
        try:
            sshd = team.sshd()
        except H.HarnessError as exc:
            require_loopback(str(exc))
            raise
        assert sshd.alive
        address = sshd.address(team.bare)
        program = (
            "import sys\n"
            f"sys.path.insert(0, {str(H.CLI.parent)!r})\n"
            "from vsdd.state import gitrun\n"
            "try:\n"
            f"    gitrun.git({str(team.a.root)!r}, 'ls-remote', '--exit-code', "
            f"{address!r}, timeout=20)\n"
            "except gitrun.GitError as err:\n"
            "    print('giterror', err.returncode, str(err).replace(chr(10), ' '))\n"
            "else:\n"
            "    print('ran clean')\n"
        )
        done = team.a.run(
            [
                sys.executable, "-B", "-c", _CTTY_PRELUDE,
                sys.executable, "-B", "-c", program,
            ],
            who="person",
            timeout=90,
        )
        assert not done.timed_out, done.out + done.err
        text = (done.out + done.err).lower()
        assert "giterror" in text, done.out + done.err
        # not the limit: the failure is ssh's own, at once
        code = int(text.split("giterror", 1)[1].split()[0])
        assert code != 124, text
        assert "host key" in text or "authenticity" in text, text
    finally:
        team.close()


# --------------------------------------------------------------------------
# k:mirror and k:mirror_proof


def test_k_mirror_follows_the_remote(tmp_path: Path):
    team = _patient_team(tmp_path)
    try:
        looked = mirror(team)
        assert looked.path.is_dir()
        assert looked.address == "https://github.com/acme/mirror.git"
        head = team.remote.head(F)
        assert head
        # a push the mirror has not seen, then one refresh
        commit = team.c.commit_on(head, "hand: the mirror follows")
        team.c.push(F, commit)
        assert team.remote.head(F) != head
        looked.refresh()
        seen = subprocess.run(
            ["git", "rev-parse", f"refs/heads/{F}"],
            cwd=str(looked.path),
            env=W.bare_env(looked.path),
            capture_output=True,
            text=True,
        )
        assert seen.stdout.strip() == team.remote.head(F)
    finally:
        team.close()


def test_k_mirror_proof_serves_only_the_teams_address(tmp_path: Path):
    """5.3: ``serve`` points the clone's remote at the mirror's address
    through an ``insteadOf``, and only while that remote's URL is the
    team's."""
    team = _patient_team(tmp_path)
    try:
        looked = mirror(team)
        looked.serve(team.b)
        # the configured URL is the mirror's address; a get-url would show
        # the insteadOf rewrite of it
        assert team.b.git("config", "--get", "remote.upstream.url").strip() == looked.address
        rewritten = team.b.git(
            "config", "--get", f"url.{looked.path}.insteadOf"
        ).strip()
        assert rewritten == looked.address
        team.b.git("config", "remote.upstream.url", "https://github.com/other/repo.git")
        with pytest.raises(HarnessError) as taken:
            looked.serve(team.b)
        assert taken.value.code == "not_ours"
    finally:
        team.close()


# --------------------------------------------------------------------------
# k:synced -- the pending retry, and the bound


def test_k_synced_returns_the_outcome(tmp_path: Path):
    team = _patient_team(tmp_path, team=True)
    try:
        answer = W.synced(team.b)
        assert answer.get("state") == "synced", answer
        assert answer.get("ok") is True
    finally:
        team.close()


def test_k_synced_names_a_pending_bound(tmp_path: Path, monkeypatch):
    """A sync that stays ``pending`` at the bound is the ``sync_pending``
    refusal (5.1): the answer never arrives, and the reader says so."""
    from types import SimpleNamespace

    class FakeClone:
        name = "b"

        def vsdd(self, *args, **kwargs):
            return SimpleNamespace(data={"ok": True, "state": "pending"})

    monkeypatch.setattr(W, "_SYNC_STEP", 0.01)
    with pytest.raises(HarnessError) as taken:
        W.synced(FakeClone(), bound=0.05)
    assert taken.value.code == "sync_pending"


def test_k_synced_names_an_unanswered_call():
    """A call that timed out or printed no JSON is no outcome:
    ``sync_unanswered``, never a quiet ``{}`` (5.1)."""
    from types import SimpleNamespace

    def make(code, data):
        clone = SimpleNamespace(
            name="b", code=code, data=data,
            vsdd=lambda *args, **kwargs: SimpleNamespace(
                code=code, data=data
            ),
        )
        return clone

    class TimedOut:
        """A sync whose call timed out: the harness answers data None."""
        def __init__(self):
            self.inner = make(None, None)
            self.name = self.inner.name

        def vsdd(self, *args, **kwargs):
            return self.inner.vsdd(*args, **kwargs)

    class NotJson:
        """A sync whose answer is no JSON object of its own."""
        def __init__(self):
            self.inner = make(1, "refused: no such state")
            self.name = self.inner.name

        def vsdd(self, *args, **kwargs):
            return self.inner.vsdd(*args, **kwargs)

    for clone in (TimedOut(), NotJson()):
        with pytest.raises(HarnessError) as taken:
            W.synced(clone, bound=1.0)
        assert taken.value.code == "sync_unanswered"


# --------------------------------------------------------------------------
# k:tracked


def test_k_tracked_reads_and_names(tmp_path: Path):
    team = _patient_team(tmp_path, team=True)
    try:
        record = W.tracked(team.a, "notes.json")
        assert isinstance(record, dict)
        assert W.tracked(team.a, "no/such/record.json") is None
        # a record that holds no JSON object is unreadable, never a pass:
        # one ref of the clone's own, planted to hold a plain word
        done = subprocess.run(
            ["git", "hash-object", "-w", "--stdin"],
            input="not json at all",
            cwd=str(team.a.root),
            env=team.a.env(),
            capture_output=True,
            text=True,
            check=True,
        )
        blob = done.stdout.strip()
        tree = subprocess.run(
            ["git", "mktree"],
            input=f"100644 blob {blob}\tnot-json.json\n",
            cwd=str(team.a.root),
            env=team.a.env(),
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        commit = subprocess.run(
            ["git", "commit-tree", tree, "-m", "probe: not a record"],
            cwd=str(team.a.root),
            env=team.a.env(),
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        team.a.git("update-ref", "refs/heads/tracked-probe", commit)
        with pytest.raises(HarnessError) as taken:
            W.tracked(team.a, "not-json.json", ref="refs/heads/tracked-probe")
        assert taken.value.code == "unreadable"
        assert W.tracked(team.a, "gone.json", ref="refs/heads/tracked-probe") is None
    finally:
        team.close()


# --------------------------------------------------------------------------
# k:skip_reason -- the two branches of scenario 16's bind (5.1)


def test_k_skip_reason(monkeypatch):
    """Platform item 80: where ``CI`` is unset a failed loopback bind skips,
    with the bind's error and no other reason; where it is set, a failed
    bind fails the scenario with the daemon's output."""
    from tests.team import test_proof_team_base as base

    monkeypatch.setattr(base, "loopback_problem", lambda: "errno 1, operation not permitted")
    monkeypatch.setenv("CI", "")
    with pytest.raises(pytest.skip.Exception) as unsettled:
        base.require_loopback("the daemon said: errno 1, operation not permitted")
    assert "operation not permitted" in str(unsettled.value)
    monkeypatch.setenv("CI", "1")
    with pytest.raises(AssertionError) as held:
        base.require_loopback("the daemon said: errno 1, operation not permitted")
    assert "daemon" in str(held.value)


# --------------------------------------------------------------------------
# k:overlay and k:walk


class TestOverlay:
    def test_the_overlay_loads_with_story_ready_s_files(self, tmp_path: Path):
        """3.4: the overlay loads, shares ``story-ready``'s files byte for
        byte, holds both stories in ``W-01``, and carries no settings
        file."""
        import tomllib

        from tests.e2e.fixtures.load import FIXTURES

        ready = FIXTURES / "story-ready"
        overlay = W.TWO_STORIES
        assert (overlay / "overlay.toml").is_file()
        spec = tomllib.loads((overlay / "overlay.toml").read_text(encoding="utf-8"))
        assert spec["plan"]["waves"]["W-01"] == ["S-1.01", "S-1.02"]
        shared = [
            "factory/specs/architecture/SS-01.md",
            "factory/specs/product/domain/capabilities.md",
            "factory/specs/product/contracts/1.01/BC-1.01.001.md",
            "factory/stories/E-1/epic.md",
            "factory/stories/E-1/S-1.01.md",
        ]
        for rel in shared:
            assert (overlay / rel).read_bytes() == (ready / rel).read_bytes(), rel
        assert (overlay / "factory/stories/E-1/S-1.02.md").is_file()
        assert (overlay / "factory/specs/product/contracts/1.01/BC-1.01.002.md").is_file()
        assert (overlay / "oracle.py").is_file()
        assert not list(overlay.rglob(".claude/settings*.json"))
        assert not list(overlay.rglob("settings*.json"))

    def test_two_roots_and_bad_root(self, tmp_path: Path):
        """H1: the builder's root is a direct child of ``<directory>/a``,
        named as asked; a builder's root outside it is refused, the remote
        not made; B's root is ``b/<root_name>``."""
        from functools import partial

        team = _patient_team(
            tmp_path,
            project=partial(W.two_stories, root_name="project"),
            root_name="project",
        )
        try:
            assert (team.directory / "a" / "project").is_dir()
            assert team.b.root == team.directory / "b" / "project"
            assert team.b.root.is_dir()
            # neither root is its clone's HOME (RT 2.2)
            assert team.a.home == team.directory / "a"
            assert team.a.root != team.a.home
            assert team.b.home == team.directory / "b"
            assert team.b.root != team.b.home
        finally:
            team.close()

        def wandering_builder(directory):
            other = directory / "deeper" / "project"
            other.mkdir(parents=True)
            (other / "stub").write_text("not the named root", encoding="utf-8")
            return other

        with pytest.raises(HarnessError) as taken:
            _patient_team(
                tmp_path / "second",
                project=wandering_builder,
                root_name="project",
            )
        assert taken.value.code == "bad_root"
        assert not (tmp_path / "second" / "remote").exists()

    def test_at_once_joins_and_names(self, tmp_path: Path):
        answers = W.at_once(lambda: "one", lambda: "two")
        assert answers == ["one", "two"]

        def slow():
            import time

            time.sleep(30)

        with pytest.raises(HarnessError) as taken:
            W.at_once(slow, bound=1.0)
        assert taken.value.code == "not_joined"

    def test_the_oracle_judges_both_stories(self, tmp_path: Path):
        """The one oracle of both stories runs green on a checkout that
        holds both delivered changes, and misses on a checkout that holds
        neither."""
        oracle = W.TWO_STORIES / "oracle.py"
        empty = tmp_path / "empty"
        empty.mkdir()
        done = subprocess.run(
            [sys.executable, "-B", str(oracle)],
            cwd=str(empty),
            capture_output=True,
            text=True,
        )
        assert done.returncode == 1
        assert "miss: median: import" in done.stdout
        assert "miss: value_range: import" in done.stdout
        # the green side: both changes delivered, every vector holds
        delivered = tmp_path / "delivered"
        (delivered / "tally").mkdir(parents=True)
        (delivered / "tally" / "__init__.py").write_text("", encoding="utf-8")
        (delivered / "tally" / "stats.py").write_text(
            "def median(values):\n"
            "    items = sorted(values)\n"
            "    if not items:\n"
            "        raise ValueError('median() requires at least one value')\n"
            "    middle = len(items) // 2\n"
            "    if len(items) % 2:\n"
            "        return items[middle]\n"
            "    return (items[middle - 1] + items[middle]) / 2\n",
            encoding="utf-8",
        )
        (delivered / "tally" / "spread.py").write_text(
            "def value_range(values):\n"
            "    items = list(values)\n"
            "    if not items:\n"
            "        raise ValueError('value_range() requires at least one value')\n"
            "    return max(items) - min(items)\n",
            encoding="utf-8",
        )
        green = subprocess.run(
            [sys.executable, "-B", str(oracle)],
            cwd=str(delivered),
            capture_output=True,
            text=True,
        )
        assert green.returncode == 0, green.stdout + green.stderr
        assert "oracle: every vector holds" in green.stdout


# --------------------------------------------------------------------------
# k:claims -- the claim files of one cycle on the remote's state branch


def test_k_claims(tmp_path: Path):
    """The claim files of one cycle (team-claims 3's layout,
    ``cycles/<cycle>/claims/<scope>.json``): none on a fresh team -- an
    empty dict, not a fault; one planted, read by its scope's name; a file
    that is not JSON is ``unreadable``."""
    team = _patient_team(tmp_path, team=True)
    try:
        W.synced(team.a)
        W.synced(team.b)
        # a cycle has no claim at every scenario's start: {}
        assert W.claims(team, "c-1") == {}
        # one planted claim
        _hand_commit(
            team,
            lambda root: (root / "cycles" / "c-1" / "claims").mkdir(
                parents=True, exist_ok=True
            )
            or (root / "cycles" / "c-1" / "claims" / "story.S-9.json").write_text(
                json.dumps({"story": "S-9", "holder": "c"}), encoding="utf-8"
            ),
            "hand: one claim file",
        )
        found = W.claims(team, "c-1")
        assert found == {"story.S-9": {"story": "S-9", "holder": "c"}}, found
        # a file that holds no JSON object is unreadable
        _hand_commit(
            team,
            lambda root: (root / "cycles" / "c-1" / "claims" / "broken.json").write_text(
                "not json at all", encoding="utf-8"
            ),
            "hand: a claim file that is not JSON",
        )
        with pytest.raises(HarnessError) as taken:
            W.claims(team, "c-1")
        assert taken.value.code == "unreadable"
    finally:
        team.close()
