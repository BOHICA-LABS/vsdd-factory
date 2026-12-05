"""The maintain frame row (plan widen/wave-4/wf-maintain.md 3.5, rows
``mr::``): the due examples through the real survey, the faults of 5.1, the
other frames' no-op, and the site reading of ORDER.md 9.2 with ``unit_tree``
stood in. Every ``vsdd`` call runs in this process with HOME outside the
project; every answer is the parsed JSON object.
"""

from __future__ import annotations

import json

import pytest

from tests.unit import wf_maintain_project as wfmp
from tests.unit.survey_plan_project import caller_key

NAMES = [
    "measured-sweeps", "dependency-triage", "docs-drift", "pattern-consistency",
    "scenario-freshness", "accessibility", "design-drift",
    "risks-and-assumptions", "post-release-signals",
]


def _frame(root):
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    return data["config"]["frame"]


def test_mr_due(tmp_path):
    """Nine due, none asked: nine, in the table's order, each with its
    inputs; the tree the integration worktree's. The project starts
    something (``[commands] run`` set), so the freshness sweep is due with
    the rest."""
    from tests.unit._repo import set_keys

    root = wfmp.make(tmp_path)
    set_keys(root, "commands", run="true")
    frame = _frame(root)
    assert [one["name"] for one in frame["sweeps"]] == NAMES
    assert frame["skipped"] == {}, frame["skipped"]
    from vsdd.state import worktrees

    assert frame["tree"] == str(worktrees.unit_tree(root, "maintain", ""))
    by_name = {one["name"]: one["inputs"] for one in frame["sweeps"]}
    assert by_name["docs-drift"]["docs"] == [str(root / "docs")]
    assert "conventions" in by_name["pattern-consistency"]
    assert by_name["scenario-freshness"]["batches"] == [["HS-001"]]
    assert by_name["accessibility"]["design_system"]
    assert by_name["risks-and-assumptions"]["domain"]
    assert by_name["post-release-signals"]["brief"]
    # The inputs are absolute paths.
    for one in by_name["accessibility"]["ux"]:
        assert one.startswith(str(root))


def test_mr_due_scenario_sets(tmp_path):
    """No scenario; one retired; one active: not, not, due. 13 active,
    holdout.batch 12: two batches. The projects start something (``[commands]
    run`` set), so the sets are what decides; the same projects without the
    key answer ``nothing to start`` whatever their scenarios -- the
    predicate is read before the catalogue (fix-demo-story-C1-7)."""
    from tests.unit._repo import set_keys

    root = wfmp.make(tmp_path, scenarios="none")
    set_keys(root, "commands", run="true")
    frame = _frame(root)
    due = [one["name"] for one in frame["sweeps"]]
    assert "scenario-freshness" not in due
    assert frame["skipped"]["scenario-freshness"] == "no active holdout scenario"

    root = wfmp.make(tmp_path, scenarios="one-retired")
    set_keys(root, "commands", run="true")
    frame = _frame(root)
    due = [one["name"] for one in frame["sweeps"]]
    assert "scenario-freshness" not in due
    assert "accessibility" in due

    root = wfmp.make(tmp_path, scenarios="many")
    set_keys(root, "commands", run="true")
    frame = _frame(root)
    by_name = {one["name"]: one["inputs"] for one in frame["sweeps"]}
    batches = by_name["scenario-freshness"]["batches"]
    assert [len(one) for one in batches] == [12, 1], batches

    # The same projects without the run key: the predicate is read before
    # the catalogue, so none, one retired and one active all answer
    # `nothing to start` (fix-demo-story-C1-7).
    for scenarios in ("none", "one-retired", "one-active"):
        root = wfmp.make(tmp_path, scenarios=scenarios)
        frame = _frame(root)
        due = [one["name"] for one in frame["sweeps"]]
        assert "scenario-freshness" not in due
        assert frame["skipped"]["scenario-freshness"] == "nothing to start", scenarios


def test_mr_due_narrowed(tmp_path):
    """`maintain.sweeps`: the named rows alone; the rest `not in
    maintain.sweeps`; a name of no row `not a sweep`, once."""
    root = wfmp.make(tmp_path, sweeps=["docs-drift", "nosuch"])
    frame = _frame(root)
    assert [one["name"] for one in frame["sweeps"]] == ["docs-drift"]
    assert frame["skipped"]["nosuch"] == "not a sweep"
    for name in NAMES:
        if name != "docs-drift":
            assert frame["skipped"][name] == "not in maintain.sweeps", name


def test_mr_faults(tmp_path):
    """A configured spelling that is no sweep name is the survey's Stop,
    named; a corrupt configuration is loud, never an empty list."""
    root = wfmp.make(tmp_path, sweeps=["../x"])
    code, data, err = wfmp.survey(root)
    assert code == 1, (code, err)
    assert "no sweep name" in str(data.get("error", "")) + err

    root = wfmp.make(tmp_path, sweeps=["é"])
    code, data, err = wfmp.survey(root)
    assert code == 1, (code, err)

    root = wfmp.make(tmp_path, sweeps=["docs-drift", "docs-drift"])
    frame = _frame(root)
    assert len([one for one in frame["sweeps"] if one["name"] == "docs-drift"]) == 1

    # A configuration the store cannot read: the survey is loud (5.1).
    root = wfmp.make(tmp_path)
    (root / ".factory" / "factory.toml").write_text("[ broken\n", encoding="utf-8")
    code, data, err = wfmp.survey(root)
    assert code == 1, (code, err)
    assert str(data.get("error", "")) != ""


def test_mr_other_frames(tmp_path, monkeypatch):
    """The rows run in every frame: a story survey's frame carries no
    maintain keys, and the row's own functions return at once."""
    from vsdd.config import load

    root = wfmp.make(tmp_path)
    code, out, err = wfmp._sbp_vsdd(
        root, "survey", "story", "--subject", wfmp.STORY, "--json",
        key=caller_key(root))
    data = json.loads(out) if out else {}
    assert code in (0, 1), err
    frame = (data.get("config") or {}).get("frame") or {}
    assert "sweeps" not in frame, frame
    assert "tree" not in frame

    # The row functions themselves: another frame's context, no work.
    from types import SimpleNamespace

    from vsdd.state.surveys import FRAMES, row_maintain

    ctx = SimpleNamespace(root=root, frame=FRAMES["story"], cycle=wfmp.CYCLE,
                          output={"config": {"frame": {}}})
    row_maintain.frame_row(ctx)
    assert ctx.output["config"]["frame"] == {}
    cfg = load(root / ".factory" / "factory.toml")
    assert row_maintain.due(root, cfg)[0], "the real frame is due"


def test_mr_hub(tmp_path, monkeypatch):
    """The site reading (ORDER.md 9.2): no site and a site named ``""`` give
    the root's tree and sweeps; a site named ``api`` its view's and the
    stand-in's answer for ``repo="api"``."""
    from types import SimpleNamespace

    from vsdd.config import load
    from vsdd.state import worktrees
    from vsdd.state.surveys import FRAMES

    root = wfmp.make(tmp_path)
    from tests.unit._repo import set_keys

    set_keys(root, "commands", run="true")  # the hub's nine, freshness among them
    seen = []

    def fake_unit_tree(project, workflow, subject, repo=""):
        seen.append(repo)
        return project / ".worktrees" / f"member-{repo or 'root'}"

    monkeypatch.setattr(worktrees, "unit_tree", fake_unit_tree)

    class Ctx:
        pass

    ctx = Ctx()
    ctx.root = root
    ctx.frame = FRAMES["maintain"]
    ctx.cycle = wfmp.CYCLE
    ctx.output = {"config": {"frame": {}}}

    real = load(root / ".factory" / "factory.toml")

    class View:
        """The member's view: everything the root's is, but no UI."""

        def __init__(self, ui):
            self.ui = ui

        def get(self, section, key):
            if (section, key) == ("project", "ui"):
                return self.ui
            return real.get(section, key)

    # No site: the root's tree, all nine due.
    row_maintain_run(ctx)
    assert seen == [""], seen
    assert ctx.output["config"]["frame"]["tree"].endswith("member-root")
    assert len(ctx.output["config"]["frame"]["sweeps"]) == 9

    # A site named "": the same.
    ctx.output = {"config": {"frame": {}}}
    ctx.site = SimpleNamespace(name="", root=root, config=View(True))
    row_maintain_run(ctx)
    assert seen[-1] == ""
    assert ctx.output["config"]["frame"]["tree"].endswith("member-root")

    # A site named "api": its view's due list, and repo="api".
    ctx.output = {"config": {"frame": {}}}
    ctx.site = SimpleNamespace(name="api", root=root, config=View(False))
    row_maintain_run(ctx)
    assert seen[-1] == "api"
    frame = ctx.output["config"]["frame"]
    assert frame["tree"].endswith("member-api")
    due = [one["name"] for one in frame["sweeps"]]
    assert "accessibility" not in due, "the member's view hid the UI product"
    assert "docs-drift" in due


def row_maintain_run(ctx):
    from vsdd.state.surveys import row_maintain

    row_maintain.frame_row(ctx)


@pytest.mark.parametrize("batch_size,count,parts", [(12, 13, [12, 1]), (12, 12, [12])])
def test_mr_batches_of(tmp_path, batch_size, count, parts):
    """The batches of the worked example, by the gate's own splitter."""
    from vsdd.gates import gate_wave

    ids = [f"HS-{n:03d}" for n in range(1, count + 1)]
    assert [len(one) for one in gate_wave.batches_of(ids, batch_size)] == parts


def test_mr_truncated(tmp_path):
    """201 input entries of one list stand as 200, with `truncated` the
    count of the entries not listed; at the cap exactly, no key (3.5,
    RV-truncated)."""
    root = wfmp.make(tmp_path)
    for n in range(2, 200):  # populate made SCR-001; 198 more make 199
        wfmp.artifact(root, f".factory/specs/ux/screens/SCR-{n:03d}.md",
                      "screen", f"SCR-{n:03d}", title=f"The screen {n}")
    frame = _frame(root)
    by_name = {one["name"]: one["inputs"] for one in frame["sweeps"]}
    acc = by_name["accessibility"]
    assert len(acc["ux"]) == 200, len(acc["ux"])
    assert "truncated" not in acc, acc.get("truncated")

    wfmp.artifact(root, ".factory/specs/ux/screens/SCR-200.md", "screen",
                  "SCR-200", title="The screen 200")
    frame = _frame(root)
    by_name = {one["name"]: one["inputs"] for one in frame["sweeps"]}
    acc = by_name["accessibility"]
    assert len(acc["ux"]) == 200, len(acc["ux"])
    assert acc["truncated"] == 1, acc
