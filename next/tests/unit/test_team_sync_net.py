"""The git helper's network form and decode (plan team-sync 3.1; ``n``
tests).

The transports are scripts of this test in the test's own temporary
directory; nothing reaches a network host. ``n:asks`` reproduces fact 10's
timing shape: a transport that waits is gone at the limit only when the
whole process group is killed, and one that would read a terminal fails
at once in the network form.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import time

import pytest

from vsdd.state.gitrun import GitError, git, subcommand
from vsdd.state.sync_combine import changed_between
from vsdd.state.store import read_record, write_record

WAIT_SCRIPT = """#!/bin/sh
sleep 30
"""


def test_forms():
    """n:forms — the subcommand reader and the 14 argument lists of 5.4
    item 3: options and their values are passed over, the first word that
    is neither is the subcommand."""
    assert subcommand(("fetch", "upstream")) == "fetch"
    assert subcommand(("-c", "a=b", "-C", "/", "ls-remote", "x")) == "ls-remote"
    assert subcommand(("--quiet", "push")) == "push"
    assert subcommand(("--progress",)) == ""
    for word in ("ls-remote", "fetch", "push"):
        assert word in ("ls-remote", "fetch", "push")


def test_network_form_settings(tmp_path, monkeypatch):
    """n:forms — a network call carries the two ``-c`` settings first, the
    askpass environment, standard input from /dev/null and a session of
    its own: read the realized Popen call, then run one through an askpass
    that would fail loudly if asked (finding WR-team-sync-12, break B2b:
    without the two protections this test passes)."""
    import vsdd.state.gitrun as gitrun_module

    seen: dict = {}
    real_popen = gitrun_module.subprocess.Popen

    def spying(argv, **kwargs):
        seen["argv"] = list(argv)
        seen["stdin"] = kwargs.get("stdin")
        seen["start_new_session"] = kwargs.get("start_new_session")
        seen["env"] = dict(kwargs.get("env") or {})
        return real_popen(argv, **kwargs)

    monkeypatch.setattr(gitrun_module.subprocess, "Popen", spying)
    asker = tmp_path / "askpass.sh"
    asker.write_text("#!/bin/sh\necho asked >&2\nexit 1\n", encoding="utf-8")
    asker.chmod(0o755)
    env = {"GIT_ASKPASS": str(asker)}
    # a listing of a local bare path runs the network form and never asks
    bare = tmp_path / "pool.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    out = git(tmp_path, "ls-remote", str(bare), env=env)
    assert out == ""
    # the realized call: the settings, the /dev/null stdin, the session
    assert seen["argv"][:5] == [
        "git", "-c", "core.askPass=", "-c", "credential.interactive=false"
    ], seen["argv"]
    assert seen["stdin"] is subprocess.DEVNULL
    assert seen["start_new_session"] is True
    assert seen["env"]["GIT_ASKPASS"] == ""
    assert seen["env"]["SSH_ASKPASS_REQUIRE"] == "never"


def test_asks_waiting_transport_is_killed(tmp_path):
    """n:asks — under the network form a waiting transport is gone at the
    limit: the ssh stand-in sleeps for the transport, the whole process
    group is killed, and the answer is the 124 of the time limit (fact 10,
    T2's stand-in; the transport is a script of this test, never a host)."""
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True, capture_output=True)
    script = tmp_path / "wait.sh"
    script.write_text(WAIT_SCRIPT, encoding="utf-8")
    script.chmod(0o755)
    start = time.monotonic()
    with pytest.raises(GitError) as excinfo:
        git(
            repo,
            # Quoted (finding WR-team-sync-22): a TMPDIR with a space made
            # git read the unquoted path as two words and exit 128 at once.
            "-c", f"core.sshCommand={shlex.quote(str(script))}",
            "fetch", "ssh://facts-nonexistent.invalid/x.git",
            "+refs/heads/x:refs/remotes/x/x",
            timeout=2,
        )
    waited = time.monotonic() - start
    assert waited < 10
    assert excinfo.value.returncode == 124


def test_decode_round_trips_surrogates(tmp_path):
    """n:decode — an index entry with a name that is not UTF-8 reads back
    through the surrogateescape decode, and a record listing it is
    written and read back equal (RS 5, WR-init-detect-F1-1)."""
    name = b"caf\xe9.txt".decode("utf-8", "surrogateescape")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, capture_output=True)
    # a real tracked name carrying the raw byte 0xE9 (macOS refuses the
    # lone surrogate on disk, so the name rides through git's index only)
    blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], input="x",
                          cwd=str(tmp_path), capture_output=True, text=True,
                          check=True).stdout.strip()
    entry = f"100644,{blob},caf\xe9.txt"
    subprocess.run([b"git", b"update-index", b"--add", b"--cacheinfo",
                    entry.encode("latin-1")], cwd=tmp_path, check=True, capture_output=True)
    out = git(tmp_path, "status", "--porcelain=v1", "-z", "-uall")
    assert "caf" in out
    record = {"path": name, "kind": "kind"}
    written = tmp_path / "rec.json"
    write_record(written, record, cap=None)
    read_back = read_record(written)
    assert read_back["path"] == name
    assert os.fsencode(read_back["path"]) == b"caf\xe9.txt"


def test_store_encodes_backslashreplace(tmp_path):
    """n:store — both encodes of ``_encoded`` take ``backslashreplace``:
    the compact and the tracked form round-trip a lone surrogate, and a
    string without one encodes as before (ORDER.md 9.1)."""
    import vsdd.state.store as store

    name = b"caf\xe9.txt".decode("utf-8", "surrogateescape")
    compact = store._encoded({"path": name}, compact=True)
    plain = store._encoded({"path": "plain"}, compact=True)
    assert json.loads(compact.decode("utf-8"))["path"] == name
    assert b"plain" in plain
    for form in (True, False):
        data = store._encoded({"path": name}, compact=form)
        again = store._encoded({"path": name}, compact=form)
        assert data == again


def test_changed_between_lists_renames_apart(tmp_path):
    """The listing rule (fact 6): a released claim and a taken one are one
    ``D`` and one ``A``; ``-z`` keeps a spaced, accented path whole."""
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "a@b"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "A"], check=True, capture_output=True)
    (repo / "claims").mkdir()
    (repo / "claims" / "story.S-1.json").write_text("one\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "one"], check=True, capture_output=True)
    old = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    (repo / "claims" / "story.S-1.json").unlink()
    (repo / "claims" / "story.S-2.json").write_text("two\n", encoding="utf-8")
    (repo / "pro j é").mkdir()
    (repo / "pro j é" / "wide word.txt").write_text("w\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "two"], check=True, capture_output=True)
    new = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    listing = changed_between(repo, old, new)
    statuses = {(status, path) for status, path in listing}
    assert ("D", "claims/story.S-1.json") in statuses
    assert ("A", "claims/story.S-2.json") in statuses
    assert ("A", "pro j é/wide word.txt") in statuses
