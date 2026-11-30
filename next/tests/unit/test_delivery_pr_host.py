"""The host module (plan delivery-pr.md 3.4, 5.4, D33-18; ``th``)."""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from tests.doubles.gh import control
from tests.unit import delivery_pr_fixtures as fp
from vsdd.delivery import host
from vsdd.delivery.host import HostError

PLUGIN_PY = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "vsdd"
REPO = ("github.com", "acme", "tally")


@pytest.fixture()
def world(tmp_path, monkeypatch):
    """The pr fixture with the double seeded and no pull request yet."""
    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    return ns


def _gh(world, *args: str, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(fp.DOUBLE_DIR / "gh"), *args], capture_output=True, text=True,
        env={**os.environ, "GH_DOUBLE_STATE": str(world.state_dir)}, **kw,
    )


def _make_pull(world) -> None:
    seed = world.root
    subprocess.run(["git", "branch", "story/x", "develop"], cwd=seed, check=True)
    subprocess.run(["git", "push", "-q", "up", "story/x"], cwd=seed, check=True)
    body = world.root / ".factory" / "local" / "tmp" / "body.txt"
    body.parent.mkdir(parents=True, exist_ok=True)
    body.write_text("a body\n\nFactory-Story: S-9.01\n", encoding="utf-8")
    done = _gh(world, "pr", "create", "--head", "story/x", "--base", "develop",
               "--title", "t", "--body-file", str(body))
    assert done.returncode == 0, done.stderr


def _runner(world):
    from tests.unit import delivery_fixtures as fx

    return host.job_run(fx.job_context(world.root, world.story, world.run))


# ---------------------------------------------------------------- serving ---


def test_serves_table():
    """The grammar of 5.4 (1): served or ``None``, and no credentials shown."""
    assert host.serves("https://github.com/acme/tally.git") == REPO
    assert host.serves("https://github.com/acme/tally") == REPO
    assert host.serves("https://github.com/acme/tally/") == REPO
    assert host.serves("https://jane:pw@github.com/acme/tally.git") == REPO
    assert host.serves("https://token@github.com/A_FILE.PROJECT/x.y.git") == (
        "github.com", "A_FILE.PROJECT", "x.y")
    assert host.serves("git@github.com:acme/tally.git") == REPO
    assert host.serves("git@github.com:acme/tally") == REPO
    assert host.serves("ssh://git@github.com/acme/tally.git") == REPO
    assert host.serves("https://gitlab.com/acme/tally.git") is None
    assert host.serves("some/path") is None
    assert host.serves("") is None
    assert host.shown("https://jane:pw@github.com/acme/tally.git") == \
        "https://github.com/acme/tally.git"
    assert "pw" not in host.shown("https://jane:pw@github.com/acme/tally.git")
    assert host.shown("git@github.com:acme/tally.git") == "github.com:acme/tally.git"


def test_serves_diff():
    """A second checker, written from the grammar's sentence (5.4 (1)) alone,
    agrees with ``serves`` over generated addresses. The sentence: owner and
    name of ``[A-Za-z0-9._-]``, the trailing ``/`` on the https form only,
    nothing stripped."""
    def checker(address: str) -> tuple | None:
        https = re.match(
            r"^https://(?:[A-Za-z0-9._~%-]+(?::[A-Za-z0-9._~%-]*)?@)?"
            r"github\.com/([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+?)(?:\.git)?(?:/)?$",
            address)
        scp = re.match(
            r"^git@github\.com:([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+?)(?:\.git)?$",
            address)
        ssh = re.match(
            r"^ssh://git@github\.com/([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+?)(?:\.git)?$",
            address)
        found = https or scp or ssh
        return ("github.com", found.group(1), found.group(2)) if found else None

    for user in ("", "jane@", "jane:pw@"):
        for owner in ("acme", "a-b.c", "A_B", "acmé"):
            for name in ("tally", "ta.ll.y", "t1", "tälly"):
                for tail in ("", ".git", "/", ".git/", "//"):
                    yield_case = [
                        f"https://{user}github.com/{owner}/{name}{tail}",
                        f"git@github.com:{owner}/{name}{tail}",
                        f"ssh://git@github.com/{owner}/{name}{tail}",
                    ]
                    for address in yield_case:
                        assert host.serves(address) == checker(address), address

    # the same over the awkward answers: leading spaces are not stripped, a
    # name on another host stays unserved (WR-delivery-pr-20)
    for address in (" https://github.com/acme/tally",
                    "\thttps://github.com/acme/tally",
                    "https://evilgithub.com/acme/tally",
                    "https://github.com/acmé/tally",
                    "git@github.com:acme/tälly.git",
                    "git@github.com:acme/tally.git/"):
        assert host.serves(address) is None, address


def test_trailer_diff():
    """The body's grant (5.4 (2)) read through ``pr`` itself: the line equal
    to ``Factory-Story: <id>`` among generated bodies, judged by
    ``pr._trailer_ok`` (WR-delivery-pr-10)."""
    from vsdd.delivery import pr

    story = "S-9.01"
    line = f"Factory-Story: {story}"
    cases = [
        (f"{line}\n", True), (f"x\n{line}\ny\n", True), (line, True),
        (f"pre {line}\n", False), (f"{line} trailing\n", False),
        ("Factory-Stories: S-9.01\n", False), ("Factory-Story: S-9.02\n", False),
        ("", False), ("\n\n", False),
    ]
    for generated, ok in cases:
        assert pr._trailer_ok(generated, story) is ok, generated
    assert pr._trailer_ok(None, story) is False


# ------------------------------------------------------- errors, and values ---


def test_errors(world):
    """Each code of ``HostError`` answers (3.4): ``unreadable``, ``login``,
    ``failed``; ``missing`` and ``timeout`` below."""
    _make_pull(world)
    runner = _runner(world)

    control.force(world.state_dir, number=1, mergeable="MAYBE")
    with pytest.raises(HostError) as unreadable:
        host.read(runner, host.Repo(*REPO), 1)
    assert unreadable.value.code == "unreadable"

    control.fail(world.state_dir, ["pr view"], 4, "gh is not logged in")
    with pytest.raises(HostError) as login:
        host.read(runner, host.Repo(*REPO), 1)
    assert login.value.code == "login"
    assert "gh auth login" in login.value.message

    control.fail(world.state_dir, ["pr list"], 1, "the tool said no")
    with pytest.raises(HostError) as failed:
        host.find(runner, host.Repo(*REPO), "story/x", "develop")
    assert failed.value.code == "failed"


def test_unknown_values(world):
    """An unknown value is never read as ``pass``, ``yes`` or ``merged``
    (5.1): every field is typed, and a value outside the tables is
    ``unreadable`` (5.4 (3), WR-delivery-pr-11)."""
    _make_pull(world)
    runner = _runner(world)

    control.force(world.state_dir, number=1, state="WAITING")
    with pytest.raises(HostError) as unreadable:
        host.read(runner, host.Repo(*REPO), 1)
    assert unreadable.value.code == "unreadable"

    # the merge commit as gh's export form, read through the object
    control.force(world.state_dir, number=1, state="MERGED", merged="c" * 40)
    merged = host.read(runner, host.Repo(*REPO), 1)
    assert merged.merged == "c" * 40, "the {oid} form is read as the commit"

    # a merged pull request without a merge commit is unreadable, never ''
    control.force(world.state_dir, number=1, state="MERGED", merged="")
    with pytest.raises(HostError) as missing:
        host.read(runner, host.Repo(*REPO), 1)
    assert missing.value.code == "unreadable"

    # a merge commit of another shape is not the tables'
    control.force(world.state_dir, number=1, state="MERGED", merged="d" * 40)
    state_path = Path(world.state_dir) / "state.json"
    state_data = json.loads(state_path.read_text(encoding="utf-8"))
    state_data["pulls"][0]["merged"] = {"sha": "d" * 40}  # not the tables' key
    state_path.write_text(json.dumps(state_data), encoding="utf-8")
    with pytest.raises(HostError) as shape:
        host.read(runner, host.Repo(*REPO), 1)
    assert shape.value.code == "unreadable"

    # the fields are typed at the tables (5.4 (3)): a number that is not one,
    # a head that is not a string; ``null`` stays empty and never reads as
    # the text "None"
    base_raw = {"number": 1, "url": "https://github.com/acme/tally/pull/1",
                "state": "OPEN", "headRefOid": "a" * 40, "headRefName": "story/x",
                "baseRefName": "develop", "mergeable": "MERGEABLE",
                "mergeCommit": None, "body": "b", "isCrossRepository": False}
    for fields, raises in (
        ({"number": "one"}, True),
        ({"headRefOid": 123}, True),
        ({"url": None}, True),
        ({"state": "WAITING"}, True),
        ({"mergeable": "MAYBE"}, True),
        ({"state": "MERGED"}, True),
        ({"headRefOid": None}, False),
        ({"body": None}, False),
        ({"state": "MERGED", "mergeCommit": {"oid": "c" * 40}}, False),
    ):
        raw = dict(base_raw)
        raw.update(fields)
        if raises:
            with pytest.raises(HostError) as typed:
                host._pull_of(raw)
            assert typed.value.code == "unreadable", typed.value.message
        else:
            pull = host._pull_of(raw)
            assert pull.head != "None" and pull.body != "None"


def test_find_own(world):
    """3.4: ``find`` answers this repository's own pull requests — a fork's
    pull request of the same branch name is not adopted (WR-delivery-pr-15)."""
    _make_pull(world)
    runner = _runner(world)
    pulls = host.find(runner, host.Repo(*REPO), "story/x", "develop")
    assert [one.number for one in pulls] == [1]

    control.force(world.state_dir, number=1, isCrossRepository=True)
    assert host.find(runner, host.Repo(*REPO), "story/x", "develop") == []


def test_create_lost_answer(world):
    """D2: only the exits 4 and 127 decide anything; after a create, a close
    or a checks call that exits non-zero the state is read again (F3,
    WR-delivery-pr-19)."""
    subprocess.run(["git", "branch", "story/x", "develop"], cwd=world.root, check=True)
    subprocess.run(["git", "push", "-q", "up", "story/x"], cwd=world.root, check=True,
                   capture_output=True)
    body_file = world.root / "body.txt"
    body_file.write_text("a body\n\nFactory-Story: S-9.01\n", encoding="utf-8")
    real = _runner(world)
    lost = {"done": False}

    def losing(argv):
        result = real(argv)
        first = tuple(argv[1:3])
        if first in (("pr", "create"), ("pr", "close"), ("pr", "checks")) \
                and not lost["done"]:
            lost["done"] = True
            return 1, result[1], "the answer was lost"
        return result

    made = host.open_pull(losing, host.Repo(*REPO), "story/x", "develop", "t",
                          str(body_file))
    assert made.state == "open" and made.number == 1, "the lost create is read again"

    lost["done"] = False
    closed = host.close(losing, host.Repo(*REPO), 1)
    assert closed.state == "closed", "the lost close is read again"

    lost["done"] = False
    control.set_checks(world.state_dir, {1: [{"name": "ci", "bucket": "pass",
                                              "link": "c"}]})
    answered = host.checks(losing, host.Repo(*REPO), 1)
    assert answered.state == "pass", "the checks' JSON answers over the exit"


def test_run_timeout(world):
    """A host call at the limit raises ``timeout``: the bound is 5 s and the
    double sleeps 30 (5.1)."""
    run = host.plain_run(world.root, timeout=5.0)
    with pytest.raises(HostError) as slow:
        run(["gh", "test", "sleep", "30"])
    assert slow.value.code == "timeout"


def test_only_hosterror(world, monkeypatch):
    """Every function raises ``HostError`` and nothing else: a tool that is
    not on the path of the run answers ``missing`` (3.4)."""
    empty_path = world.root / "no-bin"
    empty_path.mkdir(exist_ok=True)
    monkeypatch.setenv("PATH", str(empty_path))
    runner = _runner(world)
    with pytest.raises(HostError) as absent:
        host.read(runner, host.Repo(*REPO), 1)
    assert absent.value.code == "missing"


def test_tool_named_once():
    """D33-18 (2): no module but the host module spells the tool as a command,
    over the plugin's Python; ``merge_guard.py`` stays exempt until
    ``rules-bash``, and ``rules/secrets.py`` is exempt by its path below the
    scanned root, not by its bare name, so a second ``secrets.py`` elsewhere
    is still held; ``rules/secrets.py`` itself is held to the one spelling
    counted below. The exemption is of one statement: the host-tool rows of
    the secrets rule are a fail-closed gate's and stay (wave 3's
    RESOLUTIONS-rules.md 1.1); their move to the host module is the
    close-out's."""
    spelled = re.compile(r"[\"']gh[\"']")
    sec = PLUGIN_PY / "rules" / "secrets.py"
    offenders = []
    for path in PLUGIN_PY.rglob("*.py"):
        if path.name == "host.py" or path.name == "merge_guard.py":
            continue
        if path == sec:
            continue
        if spelled.search(path.read_text(encoding="utf-8")):
            offenders.append(path)
    assert not offenders, offenders
    # The exemption above is of one statement, not of the file: the
    # program-name comparison of _credential_block ("gh" auth, the rows X6).
    # A second spelling goes through the host module (D33-18, RES 1.1).
    hits = spelled.findall(sec.read_text(encoding="utf-8"))
    assert len(hits) == 1, (
        f"rules/secrets.py holds the quoted tool {len(hits)} times; the one "
        "allowed spelling is the program-name comparison of _credential_block "
        "(the rows X6): a second spelling goes through the host module"
    )
