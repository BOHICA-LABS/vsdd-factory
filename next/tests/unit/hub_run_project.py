"""The hub-run project builder (plan widen/wave-5 hub-run.md, "Test
support"): :func:`make` is the hub of ``tests.unit.hub_project`` with an
open cycle, a run, an approved ``topology=split`` decision and the
subsystem and contract files the two hub gates read. ``hub-deliver``
appends :func:`release_hub` to this file.

The hub's own repository holds no branch or commit of a member: git at the
wrong root fails (F3, RESOLUTIONS-hub.md T5).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tests.unit.hub_project import (
    IDENTITY,
    SESSION,
    make_hub,
)
from tests.unit.story_ready import write_caller

__all__ = ["make", "make_with_split", "subsystem_and_contract_files", "run_id_of",
           "git_identity", "write_cycle_story"]


@pytest.fixture(autouse=True)
def git_identity(monkeypatch):
    """The git identity of every commit any of the unit's tests makes or
    causes (WR-hub-run-12): ``GIT_AUTHOR_*`` and ``GIT_COMMITTER_*`` in
    ``os.environ``, which git subprocesses — test-side and the tool's own —
    inherit, and the same pair again as git's configuration environment
    (``GIT_CONFIG_COUNT`` and its keys; git 2.43 reads them as
    configuration), so ``git config user.email`` / ``user.name`` answer
    without the machine's own global or system configuration. Autouse in
    every test file that imports it: a machine without a git identity of
    its own runs the whole set green."""
    monkeypatch.setenv("GIT_AUTHOR_NAME", "Factory Test")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "factory@example.test")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "Factory Test")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "factory@example.test")
    monkeypatch.setenv("GIT_CONFIG_COUNT", "2")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "user.name")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "Factory Test")
    monkeypatch.setenv("GIT_CONFIG_KEY_1", "user.email")
    monkeypatch.setenv("GIT_CONFIG_VALUE_1", "factory@example.test")

#: The identity the fixtures commit with (``hub_project.IDENTITY``), written
#: into each member's local configuration by ``release_hub``
#: (WR-hub-deliver-16).
IDENTITY_EMAIL = "factory@example.test"
IDENTITY_NAME = "Factory Test"

#: The path of each member a hub of this file may hold: the base's two of
#: ``hub_project.MEMBERS`` and the third member's of the unit's real-release
#: world of three (ORCH-1577's ruling), ``make_hub`` taking the pairs as
#: ``members``.
_MEMBER_PATH = {"api": "repos/api", "web": "repos/web é",
                "docs": "elsewhere/documentation"}


def _git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *IDENTITY[1], *args], cwd=str(root), check=check,
        capture_output=True, text=True,
    )


_KEYS: dict[tuple[str, str], str] = {}


def vsdd(root, *args: str, key: str = "", session: str = SESSION,
         tmp: Path | None = None, environ_extra: dict | None = None) -> tuple[int, str, str]:
    """One run of ``vsdd`` with a caller marker in the environment: one
    marker per (project, key) pair, written once through the suite's one
    writer, its returned key passed as ``VSDD_CALLER``. The runs are in
    process: the git identity is the test process's ``os.environ`` (the
    autouse ``git_identity`` fixture), never a mapping handed to the
    dispatcher."""
    environ = {
        "HOME": str(tmp or root),
    }
    if key:
        where = _KEYS.get((str(root), key))
        if where is None:
            from tests.unit.caller_markers import write

            where = write(root, session_id=session)
            _KEYS[(str(root), key)] = where
        environ["VSDD_CALLER"] = where
    environ.update(environ_extra or {})
    from tests.unit.story_ready import run_vsdd

    return run_vsdd(root, *args, environ=environ)


def make(tmp_path, *, cycles: bool = True, members=None) -> Path:
    """The hub of ``hub_project.make_hub``, with the product cycle ``c-1``
    open when ``cycles`` holds. ``members`` is ``make_hub``'s own
    ``(name, path)`` pairs, the base's two when it is left out."""
    if members is None:
        hub = make_hub(tmp_path)
    else:
        hub = make_hub(tmp_path, members=members)
    write_caller(hub, session_id=SESSION)
    if not cycles:
        return hub
    from vsdd.state.cycles import cycle_open

    record = cycle_open(hub, kind="product", title="Hub cycle", request="brief",
                        id="c-1")
    assert record["id"] == "c-1"
    return hub


def run_id_of(hub: Path) -> str:
    """The run id of a fresh hub-level run record, opened for real."""
    from vsdd.state import locks
    from vsdd.state.hub import scopes, site

    begun = locks.run_begin(
        hub, scope=scopes(hub, site(hub, ""))[0], workflow="multi",
        subject="", session=SESSION, cycle="c-1",
    )
    return str(begun["run"]["id"])


def make_with_split(tmp_path, *, third: bool = False) -> Path:
    """The hub with the approved ``topology=split`` decision and the
    subsystem and contract files already written (3.2's decision stands).
    The files come first, so the approved digest covers them; ``third``
    adds the memberless subsystem ``SS-03`` of ``app``."""
    hub = make(tmp_path)
    subsystem_and_contract_files(hub)
    if third:
        _write_third_subsystem(hub)
    decide_topology_split(hub)
    return hub


def _write_third_subsystem(hub: Path) -> None:
    """The active subsystem ``SS-03`` of ``app``, with no contract: the
    pair it would join is ``skipped`` (a provider with no contract)."""
    architecture = hub / ".factory" / "specs" / "architecture"
    architecture.mkdir(parents=True, exist_ok=True)
    (architecture / "SS-03.md").write_text(
        "\n".join([
            "---",
            "id: SS-03",
            'title: "The app subsystem"',
            "status: active",
            "repo: app",
            "depends_on: [SS-01]",
            "---",
            "",
            "## Behavior",
            "",
            "The app subsystem holds.",
            "",
        ]),
        encoding="utf-8",
    )


def write_cycle_story(hub: Path, ident: str, criticality: str, repo: str) -> None:
    """One story of the cycle, its ``criticality`` frontmatter as given: the
    artifact file and the cycle's story closure admitting it, so the story
    readers (``cycle_units``, the wave's plan read) count it."""
    path = hub / ".factory" / "stories" / f"E-{ident[2:].split('.', 1)[0]}"
    path.mkdir(parents=True, exist_ok=True)
    (path / f"{ident}.md").write_text("\n".join([
        "---",
        f"id: {ident}",
        "title: Member story",
        "status: draft",
        "cycle: c-1",
        "kind: fix",
        "priority: P1",
        f"criticality: {criticality}",
        "contracts: [BC-1.00.001]",
        "demo: false",
        f"repo: {repo}",
        "---",
        "",
        "## Acceptance criteria",
        "",
        "### AC-1 (BC-1.00.001)",
        "",
        "The member story holds.",
        "",
    ]) + "\n", encoding="utf-8")
    from vsdd.state.cycles import closure_update

    def admit(record: dict) -> None:
        record["admitted_by"] = "plan"

    closure_update(hub, "c-1", "story", ident, admit)


def decide_topology_split(hub: Path, tmp: Path | None = None) -> dict:
    """The approved `spec` decision whose ``values.topology`` is ``split``,
    opened and settled through the real decisions store."""
    del tmp
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.digests import spec_digest

    digest, files = spec_digest(hub)
    decision_open(hub, cycle="c-1", kind="spec", packet="spec", digest=digest,
                  files=files, reason="the hub is split into members")
    return settle_decision(hub, "spec", "approve", {"topology": "split"},
                           "split the hub", SESSION)


def subsystem_and_contract_files(hub: Path) -> None:
    """Two active subsystems, ``SS-01`` of ``api`` and ``SS-02`` of ``web``,
    the second depending on the first, and one non-retired contract each:
    the files the contracts gate digests (3.1)."""
    architecture = hub / ".factory" / "specs" / "architecture"
    architecture.mkdir(parents=True, exist_ok=True)
    (architecture / "SS-01.md").write_text(
        "\n".join([
            "---",
            "id: SS-01",
            'title: "The api subsystem"',
            "status: active",
            "repo: api",
            "---",
            "",
            "## Behavior",
            "",
            "The api subsystem holds.",
            "",
        ]),
        encoding="utf-8",
    )
    (architecture / "SS-02.md").write_text(
        "\n".join([
            "---",
            "id: SS-02",
            'title: "The web subsystem"',
            "status: active",
            "repo: web",
            "depends_on: [SS-01]",
            "---",
            "",
            "## Behavior",
            "",
            "The web subsystem holds.",
            "",
        ]),
        encoding="utf-8",
    )
    contracts = hub / ".factory" / "specs" / "product" / "contracts" / "1.00"
    contracts.mkdir(parents=True, exist_ok=True)
    (contracts / "BC-1.00.001.md").write_text(
        "\n".join([
            "---",
            "id: BC-1.00.001",
            'title: "The api contract"',
            "status: draft",
            "subsystem: SS-01",
            "capability: CAP-001",
            "origin: new",
            "---",
            "",
            "## Behavior",
            "",
            "The api contract holds.",
            "",
            "## Preconditions",
            "",
            "None.",
            "",
            "## Postconditions",
            "",
            "None.",
            "",
            "## Invariants",
            "",
            "None.",
            "",
            "## Edge cases",
            "",
            "None.",
            "",
            "## Test vectors",
            "",
            "None.",
            "",
        ]),
        encoding="utf-8",
    )
    (contracts / "BC-1.00.002.md").write_text(
        "\n".join([
            "---",
            "id: BC-1.00.002",
            'title: "The web contract"',
            "status: draft",
            "subsystem: SS-02",
            "capability: CAP-002",
            "origin: new",
            "---",
            "",
            "## Behavior",
            "",
            "The web contract holds.",
            "",
            "## Preconditions",
            "",
            "None.",
            "",
            "## Postconditions",
            "",
            "None.",
            "",
            "## Invariants",
            "",
            "None.",
            "",
            "## Edge cases",
            "",
            "None.",
            "",
            "## Test vectors",
            "",
            "None.",
            "",
        ]),
        encoding="utf-8",
    )
    # the specs stand committed, as the workers' git discipline leaves them:
    # the survey's readiness refuses changed files the flush does not commit
    _commit_specs(hub)


def _commit_specs(hub: Path) -> None:
    """The spec and contract files committed, as the workers' git
    discipline leaves them: `.factory` sits in the hub's `.git/info/exclude`,
    so a worker's add is forced, and the survey's readiness then reads the
    tree clean (the survey answers, exit 0)."""
    subprocess.run(["git", *IDENTITY[1], "add", "-f", "-A", "--", ".factory"],
                   cwd=str(hub), check=True, capture_output=True, text=True)
    subprocess.run(["git", *IDENTITY[1], "commit", "-qm", "the hub's specs"],
                   cwd=str(hub), check=False, capture_output=True, text=True)


def release_hub(tmp_path, *, broken: str = "", members=None,
                extra_stories: tuple = ()) -> tuple[Path, str]:
    """The hub of ``api`` and ``web``, a delivered story each — ``web``'s
    depending on ``api``'s — and ``release@<cycle>`` approved at the hub
    head (RESOLUTIONS-hub.md P11). ``members`` is the hub's
    ``((number, name), ...)`` pairs in the manifest's order, api and web as
    on the base when it is left out; a further member brings its own story
    ``S-<number>.01`` with no dependency. ``extra_stories`` is
    ``((story, name, depends_on), ...)``: a further delivered story merged
    into a member before the approval, as the world of three's second story
    of api is. ``broken="web"`` gives ``web``'s view a ``release.publish``
    command that exits 1. Answers ``(root, cycle)`` and opens no run: the
    caller opens its own (RESOLUTIONS-hub.md P11, WR-hub-deliver-9)."""
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.hub import head_of, hub_heads, site

    cycle = "c-1"
    if members is None:
        members = ((1, "api"), (2, "web"))
    hub = make(tmp_path, members=[(name, _MEMBER_PATH[name])
                                  for _, name in members])
    _configure_release_world(hub)
    for number, name in members:
        story = f"S-{number}.01"
        member = site(hub, name)
        # web's story carries the dependency on api's its docstring names
        # (ORCH-1577): the landed order test holds an order a dependency gives
        depends = ["S-1.01"] if (number, name) == (2, "web") else None
        # a local git identity of the member's own: the release commits in
        # the member's repositories under a bare global configuration
        # (WR-hub-deliver-16)
        _git(member.git, "config", "user.email", IDENTITY_EMAIL)
        _git(member.git, "config", "user.name", IDENTITY_NAME)
        _git(member.git, "checkout", "-qB", member.branch)
        target = member.git / "delivered.txt"
        target.write_text(f"the delivered work of {story}\n", encoding="utf-8")
        _git(member.git, "add", "delivered.txt")
        _git(member.git, "commit", "-qm", f"{story}: the delivered work")
        head = _git(member.git, "rev-parse", "HEAD").stdout.strip()
        _write_story_file(hub, story, name, cycle, depends_on=depends)
        def mutate(record, _head=head):
            delivery = record.setdefault("delivery", {})
            delivery.update({"state": "merged", "merged_sha": _head,
                             "head": _head})
            record["state"] = "closed"

        closure_update(hub, cycle, "story", story, mutate)
    for story, name, depends in extra_stories:
        member = site(hub, name)
        target = member.git / f"delivered-{story}.txt"
        target.write_text(f"the delivered work of {story}\n", encoding="utf-8")
        _git(member.git, "add", target.name)
        _git(member.git, "commit", "-qm", f"{story}: the delivered work")
        head = _git(member.git, "rev-parse", "HEAD").stdout.strip()
        _write_story_file(hub, story, name, cycle, depends_on=depends)
        def mutate(record, _head=head):
            delivery = record.setdefault("delivery", {})
            delivery.update({"state": "merged", "merged_sha": _head,
                             "head": _head})
            record["state"] = "closed"

        closure_update(hub, cycle, "story", story, mutate)
    digest_input = head_of(hub_heads(hub))
    decision_open(hub, cycle=cycle, kind="release", packet="release",
                  ref=f"refs/heads/{site(hub, 'api').branch}", digest=digest_input,
                  reason="the hub release")
    settle_decision(hub, "release", "approve", {}, "release the hub", SESSION)
    if broken:
        _break_member_publish(hub, broken)
    return hub, cycle


def _configure_release_world(hub: Path) -> None:
    """The release world of P11: the members deliver local — no pull
    request of a release branch, no CI wait — and no release page is
    asked for. The members' views carry their own ``delivery`` table; the
    hub's ``[release]`` stands for every member that does not override it."""
    config = hub / ".factory" / "factory.toml"
    text = config.read_text(encoding="utf-8")
    text = text.replace("github_release = true", "github_release = false")
    text = text.replace('delivery = {ci = "none", mode = "pr"}',
                        'delivery = {ci = "none", mode = "local"}')
    config.write_text(text, encoding="utf-8")


def _write_story_file(hub: Path, story: str, name: str, cycle: str,
                      depends_on: list[str] | None = None) -> None:
    """The story file of one delivered story: its ``repo`` frontmatter names
    the member the closure's work was merged into; ``depends_on`` names the
    delivered stories it was built upon."""
    from vsdd.state.artifacts import path_for

    hit = path_for(story)
    assert hit is not None, story
    rel = hub / hit[1]
    rel.parent.mkdir(parents=True, exist_ok=True)
    front = [
        "---",
        f"id: {story}",
        'title: "The delivered story"',
        "status: draft",
        f"cycle: {cycle}",
        "kind: feature",
        f"repo: {name}",
    ]
    if depends_on:
        front.append(f"depends_on: [{', '.join(depends_on)}]")
    front += [
        "priority: P1",
        "criticality: medium",
        "contracts: []",
        f'source: "wb-{story}"',
        "---",
        "",
        "## Acceptance criteria",
        "",
        "- holds.",
        "",
    ]
    rel.write_text("\n".join(front), encoding="utf-8")


def _break_member_publish(hub: Path, name: str) -> None:
    """The member's [[repo]] entry gains a ``release.publish`` command that
    exits 1 — the member's view carries the release table whole."""
    config = hub / ".factory" / "factory.toml"
    lines = config.read_text(encoding="utf-8").splitlines(keepends=True)
    out: list[str] = []
    in_entry = False
    for line in lines:
        if line.startswith("[[repo]]"):
            in_entry = False
        if line.strip() == f'name = "{name}"':
            in_entry = True
        out.append(line)
        if in_entry and line.strip().startswith("path ="):
            out.append('release = { publish = ["false"] }\n')
            in_entry = False
    config.write_text("".join(out), encoding="utf-8")


def _release_run(hub: Path, cycle: str) -> str:
    """A fresh hub-level ``release`` run record, opened for real."""
    from vsdd.state import locks
    from vsdd.state.hub import scopes, site

    begun = locks.run_begin(
        hub, scope=scopes(hub, site(hub, ""))[0], workflow="release",
        subject="", session=SESSION, cycle=cycle,
    )
    return str(begun["run"]["id"])
