"""The preflight: lines, floors, remedies, the listing (plan 3.5, 5.1)."""

from __future__ import annotations

import json
import socket
import subprocess
from pathlib import Path

from tests.unit._fresh_repo import tool
from tests.unit._team_repo import no_person_environment  # noqa: F401 - autouse, finding WR-team-core-6
from vsdd.config import loads
from vsdd.state import preflight as pf
from vsdd.state.gitrun import GitError, git

TEXT = "schema = 1\n[team]\nenabled = true\n"


def _config(text: str = TEXT):
    return loads(text)


def _repo(tmp_path: Path, name: str = "proj") -> Path:
    root = tmp_path / name
    root.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "develop", str(root)], check=True,
                   capture_output=True)
    (root / "README.md").write_text("# scratch\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "-c", "user.email=factory@example.test", "-c", "user.name=Factory Test",
        "commit", "-qm", "initial")
    git(root, "config", "user.email", "factory@example.test")
    git(root, "config", "user.name", "Factory Test")
    return root


def _healthy(tmp_path: Path):
    """A project with one remote shared, state branch on it, everything set."""
    root = _repo(tmp_path)
    bare = tmp_path / "shared.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    git(root, "remote", "add", "shared", str(bare))
    git(root, "push", "-q", "shared", "develop")
    git(root, "update-ref", "refs/remotes/shared/factory-artifacts",
        git(root, "rev-parse", "develop"))
    git(root, "push", "-q", "shared",
        f"{git(root, 'rev-parse', 'develop')}:refs/heads/factory-artifacts")
    git(root, "config", "branch.develop.remote", "shared")
    git(root, "config", "branch.develop.merge", "refs/heads/develop")
    return root, bare


def _statuses(report):
    return {line["id"]: line["status"] for line in report["lines"]}


def test_paths_healthy(tmp_path):
    root, _bare = _healthy(tmp_path)
    report = pf.run(root, _config(), remote="shared")
    assert set(report) == {"ok", "lines", "remote", "listed"}
    assert [line["id"] for line in report["lines"]] == list(pf.LINE_IDS)
    assert all(
        set(line) == {"id", "status", "message"} for line in report["lines"]
    )
    statuses = _statuses(report)
    assert statuses == {
        "git-floor": "ok",
        "plugin-floor": "ok",
        "shallow": "ok",
        "identity": "ok",
        "upstream-state": "ok",
        "upstream-target": "ok",
        "remote": "ok",
    }
    assert report["ok"] is True
    assert report["remote"] == "shared"
    assert len(report["listed"]) == 40
    assert report["listed"] == git(root, "rev-parse", "develop")


def test_paths_without_a_chosen_remote(tmp_path):
    root, _bare = _healthy(tmp_path)
    report = pf.run(root, _config())
    statuses = _statuses(report)
    assert report["remote"] == "shared"  # the branch's own upstream
    assert statuses["upstream-state"] == "ok"
    assert statuses["remote"] == "ok"


def test_paths_network_false_starts_no_git_naming_the_remote(tmp_path, monkeypatch):
    root, _bare = _healthy(tmp_path)
    calls: list[tuple] = []
    real = pf.git

    def recording(*args, **kwargs):
        calls.append(args)
        return real(*args, **kwargs)

    monkeypatch.setattr(pf, "git", recording)
    report = pf.run(root, _config(), network=False)
    statuses = _statuses(report)
    assert statuses["remote"] == "not_asked"
    assert report["listed"] == ""
    assert not any("shared" in str(args) for args in calls)


def test_paths_each_refusal(tmp_path):
    root, _bare = _healthy(tmp_path)
    git(root, "config", "--unset", "branch.develop.remote")
    git(root, "config", "--unset", "branch.develop.merge")
    git(root, "remote", "add", "pool", "../pool.git")  # two remotes: no single answer
    report = pf.run(root, _config(), remote="shared")
    statuses = _statuses(report)
    assert statuses["upstream-state"] == "ok"  # the join will set it: remote= given
    assert statuses["upstream-target"] == "refused"
    assert report["ok"] is False


def _manifest(tmp_path: Path, version: str | None) -> Path:
    """A plugin root whose manifest carries ``version``; ``None`` writes no
    readable version at all."""
    root = tmp_path / "plugin"
    node = root / ".claude-plugin"
    node.mkdir(parents=True, exist_ok=True)
    text = "{}" if version is None else json.dumps({"name": "p", "version": version})
    (node / "plugin.json").write_text(text, encoding="utf-8")
    return root


def test_plugin_floor_cases(tmp_path):
    """The floor is judged against the manifest of the ``plugin_root`` the
    caller passes (finding WR-team-core-2: the argument was accepted and
    ignored), and a floor that is not a version is refused."""
    root = _repo(tmp_path)
    for mine, floor, want in (
        ("1.0.0", "", "ok"),
        ("1.0.0", "1.0.0", "ok"),
        ("0.1.0", "1.0.0", "refused"),  # the passed manifest, not the shipped one
        ("1.0.0", "1.0.1", "refused"),
        ("1.10.0", "1.2.0", "ok"),
        ("1.1.0-rc.1", "1.1.0", "refused"),
        ("1.1.0-rc.2", "1.1.0-rc.10", "refused"),
        ("1.0.0", "v1", "refused"),
        ("1.0.0", "1", "refused"),  # finding WR-team-core-3: no two-number floors
        ("1.0.0", "1.0", "refused"),
        ("1.0.0", "01.0.0", "refused"),  # no leading zeros
        (None, "1.0.0", "unmeasured"),  # a floor set, the manifest unread
    ):
        plugin_root = _manifest(tmp_path, mine)
        text = TEXT + f"min_plugin = '{floor}'\n"
        line = _statuses(pf.run(root, _config(text), plugin_root=plugin_root))["plugin-floor"]
        assert line == want, (mine, floor, want)


def test_floors_stand_in_git(tmp_path):
    root = _repo(tmp_path)
    bin_dir = tmp_path / "fakebin"
    bin_dir.mkdir()
    saved = __import__("os").environ["PATH"]
    try:
        for version, want in (
            ("2.34.0", "ok"),
            ("2.50.1 (Apple Git-155)", "ok"),
            ("2.33.8", "refused"),
            ("2.9.5", "refused"),
            ("x", "unmeasured"),
        ):
            tool(bin_dir, "git", f'echo "git version {version}"')
            __import__("os").environ["PATH"] = f"{bin_dir}{__import__('os').pathsep}{saved}"
            line = _statuses(pf.run(root, _config()))["git-floor"]
            assert line == want, (version, want)
    finally:
        __import__("os").environ["PATH"] = saved


def _key(text: str):
    return pf.version_key(text)


class _SentenceComparer:
    """The test's own comparer, written from T-VERSION's sentence and semver
    precedence: three numbers, an optional pre-release whose identifiers
    compare numerically when numeric and lexically otherwise, a numeric
    identifier before an alphanumeric one, a pre-release before the release
    it belongs to, a shorter identifier list before a longer prefix."""

    @staticmethod
    def key(text: str):
        if not isinstance(text, str):
            return None
        core, sep, pre = text.partition("-")
        parts = core.split(".")
        if len(parts) != 3:
            return None
        numbers = []
        for part in parts:
            if not part.isascii() or not part.isdigit():
                return None
            if len(part) > 1 and part[0] == "0":
                return None
            numbers.append(int(part))
        if not sep:
            return (numbers, None)
        if pre == "":
            return None
        identifiers: list[tuple] = []
        for piece in pre.split("."):
            if piece.isascii() and piece.isdigit():
                if len(piece) > 1 and piece[0] == "0":
                    return None
                identifiers.append((0, int(piece), ""))
            elif piece and piece.isascii() and all(c.isalnum() or c == "-" for c in piece):
                identifiers.append((1, 0, piece))
            else:
                return None
        return (numbers, identifiers)

    @classmethod
    def cmp(cls, one: str, two: str) -> int:
        first, second = cls.key(one), cls.key(two)
        assert first is not None and second is not None, (one, two)
        numbers, pre = first
        other_numbers, other_pre = second
        if numbers != other_numbers:
            return -1 if numbers < other_numbers else 1
        if pre is None and other_pre is None:
            return 0
        if pre is None:
            return 1  # the release comes after every pre-release of its own
        if other_pre is None:
            return -1
        for mine, theirs in zip(pre, other_pre):
            if mine != theirs:
                return -1 if mine < theirs else 1
        if len(pre) != len(other_pre):
            return -1 if len(pre) < len(other_pre) else 1
        return 0


def test_differential_agreement():
    versions = [
        "1.0.0", "1.0.1", "1.2.0", "1.10.0", "2.0.0", "2.34.0", "2.34.1", "2.9.5",
        "1.1.0", "1.1.0-rc.1", "1.1.0-rc.2", "1.1.0-rc.10", "1.1.0-rc-1", "1.1.0-rc.2.1",
        "0.9.9",
    ]
    # Every text T-VERSION refuses: one or two numbers, leading zeros,
    # blanks, a bare hyphen, non-ASCII, empty identifiers, words (finding
    # WR-team-core-3).
    others = [
        "", "v1", "x", "1", "1.0", "2.34", "01.0.0", " 1.0.0 ", "1.0.0-", "1.0.0-é",
        "1.0.0-rc..1", "1.².0", "1.0.0-rc.01", "1.0.0 (Apple)", "beta", "1.2.3.4",
        "1.-.0", "1.0.0- ",
    ]
    for one in versions + others:
        assert (_key(one) is None) == (_SentenceComparer.key(one) is None), one
    for one in versions + others:
        for two in versions + others:
            first_mine, first_theirs = _key(one), _SentenceComparer.key(one)
            second_mine, second_theirs = _key(two), _SentenceComparer.key(two)
            if first_mine is None or second_mine is None:
                assert None in (first_theirs, second_theirs), (one, two)
                continue
            mine = _cmp(first_mine, second_mine)
            theirs = _SentenceComparer.cmp(one, two)
            assert mine == theirs, (one, two)
    # The sentence's own pair order, twice over.
    for first, second in (
        ("1.1.0-rc.1", "1.1.0"), ("1.1.0-rc.2", "1.1.0-rc.10"), ("1.2.0", "1.10.0"),
        ("2.9.5", "2.34.0"), ("0.9.9", "1.0.0"), ("1.1.0-rc-1", "1.1.0"),
    ):
        assert _key(first) < _key(second), (first, second)


def _cmp(first: tuple, second: tuple) -> int:
    """Sign of comparing two order keys of :func:`pf.version_key`."""
    if first == second:
        return 0
    return -1 if first < second else 1


def test_differential_would_fail_without_the_pre_release_rule():
    assert _key("1.1.0-rc.1") < _key("1.1.0")


def test_remedies_shallow(tmp_path):
    source = _repo(tmp_path, "source")
    (source / "MORE.md").write_text("more\n", encoding="utf-8")
    git(source, "add", "-A")
    git(source, "commit", "-qm", "second")
    bare = tmp_path / "shared.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    git(source, "remote", "add", "shared", str(bare))
    git(source, "push", "-q", "shared", "develop")
    clone = tmp_path / "clone"
    subprocess.run(
        ["git", "clone", "-q", "--depth", "1", "--no-single-branch", "--no-local",
         str(bare), str(clone)],
        check=True, capture_output=True,
    )
    git(clone, "remote", "rename", "origin", "shared")
    git(clone, "config", "user.email", "factory@example.test")
    git(clone, "config", "user.name", "Factory Test")
    assert git(clone, "rev-parse", "--is-shallow-repository").strip() == "true"
    line = _statuses(pf.run(clone, _config(), remote="shared"))["shallow"]
    assert line == "refused"
    # With no remote given, the refusal names the remote the state branch's
    # own reading learned, not the <remote> placeholder (finding
    # WR-team-core-17).
    report = pf.run(clone, _config())
    shallow = [one for one in report["lines"] if one["id"] == "shallow"][0]
    assert "run git fetch --unshallow shared" in shallow["message"]
    assert "<remote>" not in shallow["message"]
    git(clone, "fetch", "--unshallow", "shared")
    line = _statuses(pf.run(clone, _config(), remote="shared"))["shallow"]
    assert line == "ok"


def test_remedies_identity(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    _isolate_identity(tmp_path, monkeypatch)
    line = _statuses(pf.run(root, _config()))["identity"]
    assert line == "ok"
    git(root, "config", "--unset", "user.name")
    git(root, "config", "--unset", "user.email")
    monkeypatch.delenv("GIT_AUTHOR_NAME", raising=False)
    monkeypatch.delenv("GIT_AUTHOR_EMAIL", raising=False)
    monkeypatch.delenv("GIT_COMMITTER_NAME", raising=False)
    monkeypatch.delenv("GIT_COMMITTER_EMAIL", raising=False)
    report = pf.run(root, _config())
    identity = [line for line in report["lines"] if line["id"] == "identity"][0]
    assert identity["status"] == "refused"
    assert 'git config user.name "<name>" and git config user.email <email>' in identity["message"]
    git(root, "config", "user.name", "Ada Lovelace")
    git(root, "config", "user.email", "ada@example.test")
    report = pf.run(root, _config())
    identity = [line for line in report["lines"] if line["id"] == "identity"][0]
    assert identity["status"] == "ok"
    assert identity["message"] == "Ada Lovelace <ada@example.test>"


def _isolate_identity(tmp_path, monkeypatch) -> None:
    """Keep the person's own git configuration out of the identity."""
    empty = tmp_path / "empty-global-gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))


def test_remedies_identity_author_only_in_the_environment(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    _isolate_identity(tmp_path, monkeypatch)
    git(root, "config", "--unset", "user.name")
    git(root, "config", "--unset", "user.email")
    monkeypatch.setenv("GIT_AUTHOR_NAME", "Ada Lovelace")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "ada@example.test")
    line = _statuses(pf.run(root, _config()))["identity"]
    assert line == "refused"


def test_remedies_identity_environment_and_configuration_disagree(tmp_path, monkeypatch):
    """The identity is git's ``git var`` answer: with the environment and the
    configuration set to different persons, the environment's is the one
    measured (finding WR-team-core-5: a reading of ``git config user.name``
    alone passed every test)."""
    root = _repo(tmp_path)
    _isolate_identity(tmp_path, monkeypatch)
    git(root, "config", "user.name", "Conf Figure")
    git(root, "config", "user.email", "conf@example.test")
    monkeypatch.setenv("GIT_AUTHOR_NAME", "Env Author")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "env@example.test")
    report = pf.run(root, _config())
    identity = [line for line in report["lines"] if line["id"] == "identity"][0]
    assert identity["status"] == "ok"
    assert identity["message"] == "Env Author <env@example.test>"
    # And the other way: no environment, the configuration's person.
    monkeypatch.delenv("GIT_AUTHOR_NAME")
    monkeypatch.delenv("GIT_AUTHOR_EMAIL")
    report = pf.run(root, _config())
    identity = [line for line in report["lines"] if line["id"] == "identity"][0]
    assert identity["status"] == "ok"
    assert identity["message"] == "Conf Figure <conf@example.test>"


def test_upstream_lines_follow_branch_remote(tmp_path):
    root = _repo(tmp_path)
    bare = tmp_path / "shared.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    git(root, "remote", "add", "shared", str(bare))
    git(root, "remote", "add", "pool", "../pool.git")  # two remotes: no single answer
    report = pf.run(root, _config(), remote="shared")
    statuses = _statuses(report)
    # No upstream anywhere: the state line passes for the chosen remote only.
    assert statuses["upstream-state"] == "ok"
    assert statuses["upstream-target"] == "refused"
    assert report["ok"] is False
    # And without the choice both refuse.
    report = pf.run(root, _config())
    statuses = _statuses(report)
    assert statuses["upstream-state"] == "refused"
    assert statuses["upstream-target"] == "refused"


def test_upstream_lines_judge_each_branch_alone(tmp_path):
    """Each of the two lines reads its own branch: the state branch's
    upstream and the integration branch's are two readings (finding
    WR-team-core-5: one reading for both passed every test)."""
    bare = tmp_path / "shared.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    # F has an upstream and the integration branch does not: with two
    # remotes, an unset upstream is ambiguous and refuses.
    first = _repo(tmp_path, "first")
    git(first, "remote", "add", "shared", str(bare))
    git(first, "remote", "add", "pool", "../pool.git")
    git(first, "config", "branch.factory-artifacts.remote", "shared")
    git(first, "config", "branch.factory-artifacts.merge", "refs/heads/factory-artifacts")
    statuses = _statuses(pf.run(first, _config()))
    assert statuses["upstream-state"] == "ok"
    assert statuses["upstream-target"] == "refused"
    # The reverse.
    second = _repo(tmp_path, "second")
    git(second, "remote", "add", "shared", str(bare))
    git(second, "remote", "add", "pool", "../pool.git")
    git(second, "config", "branch.develop.remote", "shared")
    git(second, "config", "branch.develop.merge", "refs/heads/develop")
    statuses = _statuses(pf.run(second, _config()))
    assert statuses["upstream-state"] == "refused"
    assert statuses["upstream-target"] == "ok"


def test_listing_real_remote_head(tmp_path):
    root, bare = _healthy(tmp_path)
    report = pf.run(root, _config(), remote="shared")
    assert report["listed"] == git(bare, "rev-parse", "develop")
    # No F on the remote: refused.
    git(bare, "update-ref", "-d", "refs/heads/factory-artifacts")
    statuses = _statuses(pf.run(root, _config(), remote="shared"))
    assert statuses["remote"] == "refused"


def test_listing_a_remote_leading_nowhere(tmp_path):
    root = _repo(tmp_path)
    git(root, "remote", "add", "shared", str(tmp_path / "not-there.git"))
    report = pf.run(root, _config(), remote="shared")
    statuses = _statuses(report)
    assert statuses["remote"] == "unmeasured"
    line = [one for one in report["lines"] if one["id"] == "remote"][0]
    # Git's own line and the P4 remedy, never the bare repr of the error
    # (finding WR-team-core-1).
    assert "does not appear to be a git repository" in line["message"]
    assert "restore the network or the credential and run it again" in line["message"]
    assert "GitError" not in line["message"]


def test_listing_a_silent_remote_reaches_the_time_limit(tmp_path, monkeypatch):
    """A remote that accepts the connection and never answers: the listing
    spends LISTING_SECONDS and answers ``unmeasured`` with the remedy
    (finding WR-team-core-17)."""
    root = _repo(tmp_path)
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    try:
        port = server.getsockname()[1]
        git(root, "remote", "add", "slow", f"git://127.0.0.1:{port}/repo")
        monkeypatch.setattr(pf, "LISTING_SECONDS", 1)
        report = pf.run(root, _config(), remote="slow")
        statuses = _statuses(report)
        assert statuses["remote"] == "unmeasured"
        line = [one for one in report["lines"] if one["id"] == "remote"][0]
        # The listing is made with the patched limit: gitrun's GitError text
        # names the timeout, and _listing uses it while the silent git://
        # remote leaves stderr empty. A fixed timeout in _listing would read
        # any other number here (finding WR-team-core-17).
        assert "timed out after 1 s" in line["message"]
        assert "restore the network or the credential and run it again" in line["message"]
    finally:
        server.close()


def test_never_raises_and_writes_nothing(tmp_path, monkeypatch):
    root, _bare = _healthy(tmp_path)
    config = root / ".git" / "config"
    packed = root / ".git" / "packed-refs"
    factory = root / ".factory"
    before_config = config.read_bytes()
    before_packed = packed.read_bytes() if packed.exists() else b""
    refs = sorted(str(p.relative_to(root / ".git")) +
                  p.read_bytes().decode("utf-8", "replace")
                  for p in (root / ".git" / "refs").rglob("*") if p.is_file())

    def blow_up(*args, **kwargs):
        raise RuntimeError("the measurement is out")

    monkeypatch.setattr(pf, "git", blow_up)
    monkeypatch.setattr(
        pf, "plugin_version", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("v"))
    )
    import vsdd.state.remotes as remotes_module

    monkeypatch.setattr(remotes_module, "git", blow_up)
    import vsdd.state.commits as commits_module

    monkeypatch.setattr(
        commits_module, "remote_head", lambda *a, **k: (_ for _ in ()).throw(GitError("x", 1, "x"))
    )
    report = pf.run(root, _config(), remote="shared")
    assert report["ok"] is False
    statuses = _statuses(report)
    assert statuses["plugin-floor"] == "ok"  # no floor is set: nothing to read
    del statuses["plugin-floor"]
    assert set(statuses.values()) == {"unmeasured"}
    assert config.read_bytes() == before_config
    assert (packed.read_bytes() if packed.exists() else b"") == before_packed
    after_refs = sorted(str(p.relative_to(root / ".git")) +
                        p.read_bytes().decode("utf-8", "replace")
                        for p in (root / ".git" / "refs").rglob("*") if p.is_file())
    assert after_refs == refs
    assert not factory.exists()
