"""The worktree library at a hub (plan widen/wave-4/hub-state.md 3.4; the
``t`` rows of section 7): the branch and worktree are the member's (fact
F1), ``unit_tree`` and ``integration_path`` with and without ``repo``,
the destructive-action proofs (5.3), the quick spike's limit, and M8 from
``gate red``, ``gate green`` and ``story deliver`` through ``bin/vsdd`` —
no ref moved."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tests.unit.hub_project import SESSION, make_hub, vsdd
from tests.unit.story_ready import write_caller

API = "repos/api"
WEB = "repos/web é"


def _git(root, *args: str, check: bool = True) -> str:
    done = subprocess.run(
        ["git", "-c", "user.email=factory@example.test",
         "-c", "user.name=Factory Test", *args],
        cwd=root, capture_output=True, text=True, check=check,
    )
    return done.stdout


def _worktree_of(hub, member_rel: str, story: str) -> str:
    return _git(hub / member_rel, "worktree", "list").strip()


def test_t_story(tmp_path):
    """The story's branch and worktree stand in the member (F1); the hub's
    own git status is clean with both paths excluded."""
    hub = make_hub(tmp_path)
    from vsdd.state import worktrees as WT

    head = _git(hub / API, "rev-parse", "HEAD").strip()
    path = WT.create_story(hub, "S-1.01", "story/S-1.01", head, repo="api")
    assert path == hub / ".worktrees" / "S-1.01"
    branches = _git(hub / API, "branch", "--list", "story/S-1.01")
    assert "story/S-1.01" in branches
    assert "story/S-1.01" not in _git(hub, "branch", "--list")
    wt_lines = _worktree_of(hub, API, "S-1.01")
    assert f"{hub}/.worktrees/S-1.01" in wt_lines
    # the exclusion keeps the hub's own status clean
    status = _git(hub, "status", "--porcelain").strip()
    assert status == "", status


def test_t_trees_hub_level_roots(tmp_path):
    """WR-hub-state-9 (plan section 2), re-pointed by the widening (RH P6,
    this unit's 1.3): ``unit_tree`` of a hub-level ``verify`` unit is
    ``.worktrees/_integration`` — the reviewed tree that holds each
    member's integration tree at ``<name>/`` — and a hub-level ``release``
    unit's tree is the root; ``wave`` with no member keeps the hub refusal;
    and ``integration_path`` keeps its raise. The break: calling
    ``integration_path`` for verify and release."""
    hub = make_hub(tmp_path)
    from vsdd.state import worktrees as WT

    # a hub-level verify unit reads the integration tree, once it stands
    for name, relpath in (("api", API), ("web", "repos/web é")):
        WT.set_integration(hub, _git(hub / relpath, "rev-parse", "HEAD").strip(),
                           repo=name)
    tree = WT.unit_tree(hub, "verify", "")
    assert Path(tree).name == "_integration", tree
    assert (Path(tree) / "api").is_dir(), tree
    assert WT.unit_tree(hub, "release", "", repo="") == hub
    with pytest.raises(WT.WorktreeError) as excinfo:
        WT.unit_tree(hub, "wave", "")
    assert excinfo.value.code == "hub"
    with pytest.raises(WT.WorktreeError) as excinfo:
        WT.integration_path(hub, "")
    assert excinfo.value.code == "hub"


def test_t_proof_stranger_linked(tmp_path):
    """WR-hub-state-2 (5.3): a stranger's linked worktree at a tool path is
    ``occupied`` for ``remove_story``, ``set_integration`` and ``detached``
    — with and without ``repo``, at a hub and in a single project — and the
    stranger's file and branch are kept. The break: the stranger check
    dropped from ``_git_root``."""
    hub = make_hub(tmp_path)
    from vsdd.state import worktrees as WT

    stranger_main = tmp_path / "stranger-main"
    stranger_main.mkdir()
    _git(stranger_main, "init", "-b", "story/S-9.88")
    _git(stranger_main, "commit", "-qm", "stranger", "--allow-empty")
    _git(stranger_main, "branch", "stranger-kept")
    _git(stranger_main, "branch", "wt-checked")  # the worktree's own branch

    def stranger_worktree(at) -> None:
        at.parent.mkdir(parents=True, exist_ok=True)
        _git(stranger_main, "worktree", "add", str(at), "wt-checked")
        (at / "mine.md").write_text("mine", encoding="utf-8")

    head = _git(hub / API, "rev-parse", "HEAD").strip()

    # remove_story, hub, with and without repo
    stranger_worktree(hub / ".worktrees" / "S-9.88")
    for kwargs in ({"repo": "api"}, {}):
        with pytest.raises(WT.WorktreeError) as excinfo:
            WT.remove_story(hub, "S-9.88", delete_branch=True, **kwargs)
        assert excinfo.value.code == "occupied"
    assert (hub / ".worktrees" / "S-9.88" / "mine.md").read_text() == "mine"
    assert "stranger-kept" in _git(stranger_main, "branch", "--list")
    _git(stranger_main, "worktree", "remove", "--force",
         str(hub / ".worktrees" / "S-9.88"))

    # set_integration at the integration paths: the member's own first, then
    # the hub level's
    stranger_worktree(hub / ".worktrees" / "_integration" / "api")
    with pytest.raises(WT.WorktreeError) as excinfo:
        WT.set_integration(hub, head, repo="api")
    assert excinfo.value.code == "occupied"
    assert (hub / ".worktrees" / "_integration" / "api" / "mine.md").read_text() == "mine"
    _git(stranger_main, "worktree", "remove", "--force",
         str(hub / ".worktrees" / "_integration" / "api"))
    stranger_worktree(hub / ".worktrees" / "_integration")
    # without a member the hub refusal stands first (3.4's changed promise)
    with pytest.raises(WT.WorktreeError) as excinfo:
        WT.set_integration(hub, head)
    assert excinfo.value.code == "hub"
    _git(stranger_main, "worktree", "remove", "--force",
         str(hub / ".worktrees" / "_integration"))

    # detached at the temporary path
    stranger_worktree(hub / ".worktrees" / "_tmp-probe")
    with pytest.raises(WT.WorktreeError) as excinfo:
        with WT.detached(hub, head, "probe"):
            pass  # pragma: no cover - the add refuses first
    assert excinfo.value.code == "occupied"
    assert (hub / ".worktrees" / "_tmp-probe" / "mine.md").read_text() == "mine"
    _git(stranger_main, "worktree", "remove", "--force",
         str(hub / ".worktrees" / "_tmp-probe"))

    # a single project answers occupied the same way
    from tests.unit._repo import make_project

    single = make_project(tmp_path)
    stranger_worktree(single / ".worktrees" / "S-9.77")
    with pytest.raises(WT.WorktreeError) as excinfo:
        WT.remove_story(single, "S-9.77", delete_branch=True)
    assert excinfo.value.code == "occupied"
    assert (single / ".worktrees" / "S-9.77" / "mine.md").read_text() == "mine"
    _git(stranger_main, "worktree", "remove", "--force",
         str(single / ".worktrees" / "S-9.77"))
    single_head = _git(single, "rev-parse", "HEAD").strip()
    stranger_worktree(single / ".worktrees" / "_integration")
    with pytest.raises(WT.WorktreeError) as excinfo:
        WT.set_integration(single, single_head)
    assert excinfo.value.code == "occupied"
    _git(stranger_main, "worktree", "remove", "--force",
         str(single / ".worktrees" / "_integration"))


def test_t_story_member_branch_pattern(tmp_path):
    """WR-hub-state-25: with ``repo``, the branch name is read from the
    member's view, not the hub's top-level ``[branches]`` — a top-level
    ``feature/{id}`` pattern leaves the member's ``story/{id}`` branch
    deleted. The break: the top-level read."""
    hub = make_hub(tmp_path)
    from tests.unit.story_ready import run_vsdd

    code, out, err = run_vsdd(
        hub, "config", "set", "branches.story", "feature/{id}",
        environ={"HOME": str(tmp_path)},
    )
    assert code == 0, (out, err)
    from vsdd.state import worktrees as WT

    head = _git(hub / API, "rev-parse", "HEAD").strip()
    WT.create_story(hub, "S-1.02", "story/S-1.02", head, repo="api")
    assert "story/S-1.02" in _git(hub / API, "branch", "--list")
    WT.remove_story(hub, "S-1.02", delete_branch=True, repo="api")
    assert "story/S-1.02" not in _git(hub / API, "branch", "--list")
    assert "feature/S-1.02" not in _git(hub / API, "branch", "--list")


def test_t_trees(tmp_path):
    """``unit_tree`` and ``integration_path`` with and without ``repo``,
    by hand."""
    hub = make_hub(tmp_path)
    from vsdd.state import worktrees as WT

    # wave, a part's subject: the member's integration tree, missing until
    # it is set
    subject = "W-01.api"
    with pytest.raises(WT.WorktreeError) as excinfo:
        WT.unit_tree(hub, "wave", subject)
    assert excinfo.value.code == "missing"
    head = _git(hub / API, "rev-parse", "HEAD").strip()
    WT.set_integration(hub, head, repo="api")
    tree = WT.unit_tree(hub, "wave", subject)
    assert tree == hub / ".worktrees" / "_integration" / "api"
    # a member's tree at the hub level of the frame: repo kw
    assert WT.unit_tree(hub, "wave", "", repo="api") == tree
    # in a single project the base answer stands
    from tests.unit._repo import make_project

    single = make_project(tmp_path)
    single_head = _git(single, "rev-parse", "HEAD").strip()
    WT.set_integration(single, single_head)
    assert WT.unit_tree(single, "wave", "W-01") == (
        single / ".worktrees" / "_integration")
    # maintain with repo: the member's integration tree (9.2), `missing`
    # while that member's worktree was never set
    with pytest.raises(WT.WorktreeError) as excinfo:
        WT.unit_tree(hub, "maintain", "", repo="web")
    assert excinfo.value.code == "missing"
    assert WT.unit_tree(hub, "maintain", "", repo="api") == tree


def test_t_proofs(tmp_path):
    """5.3: a worktree is removed or reset only where its main checkout is
    the root or a member's directory; a stranger repository's worktree at
    that path is ``occupied``, untouched."""
    hub = make_hub(tmp_path)
    from vsdd.state import worktrees as WT

    head = _git(hub / API, "rev-parse", "HEAD").strip()
    # a stranger repository occupies the story path
    stranger = hub / ".worktrees" / "S-9.99"
    stranger.mkdir(parents=True)
    _git(stranger, "init", "-b", "main")
    (stranger / "x").write_text("x", encoding="utf-8")
    _git(stranger, "add", "-A")
    _git(stranger, "commit", "-qm", "stranger")
    with pytest.raises(WT.WorktreeError) as excinfo:
        WT.create_story(hub, "S-9.99", "story/S-9.99", head, repo="api")
    # loud either way: the stranger's checkout is named occupied (no usable
    # worktree) or branch_mismatch (its HEAD is not the story's branch)
    assert excinfo.value.code in ("occupied", "branch_mismatch")
    assert (stranger / "x").read_text(encoding="utf-8") == "x"


def test_t_spike_tree(tmp_path):
    """A quick spike's worktree is the hub repository's: no member code
    (HS-4). ``create_spike`` with no ``repo`` runs the hub's git."""
    hub = make_hub(tmp_path)
    from vsdd.state import worktrees as WT

    head = _git(hub, "rev-parse", "HEAD").strip()
    path = WT.create_spike(hub, "probe", "spike/probe", head)
    assert path == hub / ".worktrees" / "spike-probe"
    assert "spike/probe" in _git(hub, "branch", "--list", "spike/probe")


def _admitted(hub, tmp) -> str:
    """One story of the ``api`` member admitted the tool's way."""
    from tests.unit.hub_project import admitted_story

    return admitted_story(hub, tmp)


def _passing_records(hub) -> str:
    """A passing red record at the story's head, written by the tool's own
    evidence writer — red's own measure at a hub ends not attempted (M8 in
    its job, `t::hub_refused[red]`), so green's integration and the
    delivery's checks are reached with the record arranged by hand."""
    from vsdd.state.gate_evidence import evidence_write

    head = _git(hub / ".worktrees" / "S-1.01", "rev-parse", "HEAD").strip()
    report = hub / ".worktrees" / "S-1.01" / "report.xml"
    report.write_text("<testsuite failures='0'></testsuite>\n", encoding="utf-8")
    for gate in ("red", "green"):
        evidence_write(
            hub,
            {
                "gate": gate,
                "subject": "S-1.01",
                "sha": head,
                "passed": True,
                "frozen": [],
                "tests": [],
                "criteria": {},
            },
            report=report,
        )

    def converged(record: dict) -> None:
        record["verdict"] = {"outcome": "converged", "head": head}

    from vsdd.state.cycles import closure_update

    closure_update(hub, "c-1", "story", "S-1.01", converged)
    return head


def test_t_hub_refused(tmp_path):
    """Since the widening's hub-gates, ``gate red`` at a hub measures the
    member (the story gate's half is ``g::story`` of test_hub_gates.py): the
    command answers a gate result for the member's story, never the M8
    not-attempted the base answered — exit 0, the gate named, the story the
    subject, and the member's worktree the tree the answer's tree names
    (the widening's WR-hub-gates-10)."""
    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    run_id = _admitted(hub, tmp_path)
    # the story branch adds its own failing test, so red freezes it and
    # passes: the same command at the base writes no report (the file is not
    # there), the base set is empty, and the case is new
    cfg_code, cfg_out, cfg_err = vsdd(
        hub, "config", "set", "commands.test", "python3 test_new.py",
        tmp=tmp_path,
    )
    assert cfg_code == 0, (cfg_out, cfg_err)
    tree = hub / ".worktrees" / "S-1.01"
    (tree / "test_new.py").write_text(
        "import sys\n"
        "open('report.xml', 'w').write('<testsuite><testcase name=\"new-one\""
        " classname=\"c\"><failure message=\"y\"/></testcase></testsuite>')\n"
        "sys.exit(1)\n",
        encoding="utf-8",
    )
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "the story's failing test")
    code, out, err = _bin_vsdd(
        hub, "gate", "red", "--story", "S-1.01", "--run", run_id,
        "--json", caller=key, home=tmp_path,
    )
    text = out + err
    assert "not attempted" not in text and "not built in this release" not in text
    assert '"gate"' in text or "gate" in text
    import json

    result = json.loads(out)
    assert code == 0, (out, err)
    assert result["gate"] == "red"
    assert result["subject"] == "S-1.01"
    assert result["passed"] is True, result
    # the member's worktree under the hub is the tree the gate measured: the
    # answer's sha is that worktree's HEAD, the member's own commit (the
    # widening's WR-hub-gates-10)
    assert (hub / ".worktrees" / "S-1.01").is_dir()
    member_head = _git(hub / ".worktrees" / "S-1.01", "rev-parse", "HEAD").strip()
    assert result["sha"] == member_head, result


def test_t_hub_green(tmp_path):
    """``gate green`` at a hub answers without pinning the gate's answer:
    this unit does not hold what the green gate measures at a hub — the
    story gates take ``SH.unit_site`` and the member's view when
    ``hub-gates`` builds them (WR-hub-state-17, recorded in
    extra-widen-hub-state-fix.json). Green runs and answers one object."""
    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id=SESSION)
    run_id = _admitted(hub, tmp_path)
    _passing_records(hub)
    code, out, err = _bin_vsdd(
        hub, "gate", "green", "--story", "S-1.01", "--run", run_id,
        "--json", caller=key, home=tmp_path,
    )
    assert code in (0, 1), (out, err)
    data = json.loads(out)
    if data.get("passed") is True:
        assert data["subject"] == "S-1.01"


def test_t_deliver_refused(tmp_path):
    """HS-6, built here (``hub-deliver``): ``story deliver`` through
    ``bin/vsdd`` delivers in the member's home — merged in ``api``; no ref
    of the hub's own repository moves."""
    hub = make_hub(tmp_path)
    # the child's HOME is tmp_path: the git identity the merge commit in the
    # member's integration worktree takes is the home's own
    (tmp_path / ".gitconfig").write_text(
        "[user]\n\temail = factory@example.test\n\tname = Factory Test\n",
        encoding="utf-8")
    key = write_caller(hub, session_id=SESSION)
    run_id = _admitted(hub, tmp_path)
    # the delivery is local: the members' remotes are the fixture's seed
    # paths, which no host module serves; the hub's [delivery] table is
    # what every member's view carries (D6)
    hub_toml = hub / ".factory" / "factory.toml"
    hub_toml.write_text(
        hub_toml.read_text(encoding="utf-8").replace(
            'mode = "pr"', 'mode = "local"'), encoding="utf-8")
    # deliver checks a passing red record between the base and the head
    _passing_records(hub)
    # the delivery's demo check reads the newest green record's report copy
    # (D6: the git calls run in the member's home): the records stand at the
    # member's own integration head beside the story worktree's, each with
    # its report copy
    import subprocess as _sp

    from vsdd.state.gate_evidence import evidence_write

    report = tmp_path / "green.xml"
    report.write_text(
        "<?xml version='1.0' encoding='utf-8'?>\n"
        "<testsuite name='green' tests='1' failures='0'>\n"
        "  <testcase name='holds'/>\n</testsuite>\n", encoding="utf-8")
    member_head = _sp.run(
        ["git", "rev-parse", "HEAD"], cwd=str(hub / API),
        capture_output=True, text=True, check=True).stdout.strip()
    for sha in dict.fromkeys([_passing_records(hub), member_head]):
        for gate in ("red", "green"):
            evidence_write(
                hub,
                {"gate": gate, "subject": "S-1.01", "sha": sha,
                 "passed": True, "frozen": [], "tests": [], "criteria": {}},
                report=report,
            )
    before = _git(hub / API, "rev-parse", "HEAD").strip()
    hub_before = _git(hub, "rev-parse", "HEAD").strip()
    code, out, err = _bin_vsdd(
        hub, "story", "deliver", "--story", "S-1.01", "--run", run_id,
        "--json", caller=key, home=tmp_path,
    )
    text = out + err
    assert code == 0, text
    # the member's integration branch moved; the hub's own repository did not
    assert _git(hub / API, "rev-parse", "HEAD").strip() != before
    assert _git(hub, "rev-parse", "HEAD").strip() == hub_before
    # the other member is untouched
    assert _git(hub / WEB, "rev-parse", "HEAD").strip()


def test_t_at_hub_no_project_quiet(tmp_path):
    """ORCH-328 (d), the quiet half: a root that holds no factory.toml is no
    hub — ``_at_hub`` answers False and nothing raises, so a lint that reads
    another unit's tree from the plugin's own folder ties. (The loud half —
    a configuration there that does not load — is
    frames' ``test_f_worktree_corrupt_config_loud``, held by hs-at-hub-silent.)"""
    from vsdd.state import worktrees

    assert worktrees._at_hub(tmp_path) is False
    # a state directory that is there but empty is no hub either
    (tmp_path / ".factory").mkdir()
    assert worktrees._at_hub(tmp_path) is False


def _bin_vsdd(root, *args: str, caller: str, home=None) -> tuple[int, str, str]:
    """One run of ``bin/vsdd`` in a subprocess with the shipped launcher."""
    import os

    launcher = _launcher()
    environ = dict(os.environ)
    environ["HOME"] = str(home or root)
    environ["VSDD_CALLER"] = caller
    done = subprocess.run(
        [launcher, "-C", str(root), *args],
        capture_output=True, text=True, env=environ, timeout=120,
    )
    return done.returncode, done.stdout, done.stderr


def _launcher() -> str:
    from pathlib import Path

    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "plugins" / "vsdd-factory" / "bin" / "vsdd"
        if candidate.is_file():
            return str(candidate)
    raise AssertionError("bin/vsdd not found above the tests")
