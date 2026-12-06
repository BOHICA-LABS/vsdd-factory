"""The wf-verify seam (RH P5, P6, by T6; WR-hub-deliver-13): ``verify.js``
reviews the joined release answer of ``GH.joined_release`` unedited — its
``usable()`` holds for WV-7's keys, and a finding grounds in the member's
tree through the ``<name>/`` prefix of its path — and the reviewed tree of
the hub-level ``verify`` unit is the integration directory.

The scenario is reached by node (``dump``), the way
``tests/cross/test_hub_state__wf_verify.py`` reaches it. The answers stand
in run order (WR-hub-deliver-13): the survey's answer first — the dump form
gives the first unused answer to any call whose command no answer names —
then the gate's, shaped as ``gate_release._measure_joined`` prints it
(``gate`` and ``subject`` stand; ``usable()`` refuses an answer whose gate
is not ``release``, M4), then the close's. The review is asserted reached:
no ``unusable`` and no ``answered for a hub`` in the run's summary, and a
reviewer call at the joined answer's head. The differential: the same
answer with ``metrics.repos`` added ends blocked with the hub line. The
test that drives the tree skips, naming wf-verify and WV-7, while
``tests/workflows/verify_scenario.mjs`` is absent from the tree."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tests.unit.hub_run_project import release_hub

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "verify_scenario.mjs"
PROMISE = "hub-deliver 3.4 (WV-7): verify.js reviews the joined release answer unedited"


def _dump(tmp_path, answers: dict) -> dict:
    """One run of the scenario's ``dump`` form over the answers file."""
    if not SCENARIO.is_file():
        pytest.skip(f"wf-verify is not on this tree: {SCENARIO.name} is absent "
                    "(WV-7, hub-deliver 3.4)")
    answers_file = tmp_path / "answers.json"
    dump_file = tmp_path / "dump.json"
    answers_file.write_text(json.dumps(answers), encoding="utf-8")
    proc = subprocess.run(
        ["node", str(SCENARIO), "dump", str(answers_file), str(dump_file)],
        cwd=NEXT, capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(dump_file.read_text(encoding="utf-8"))


def _survey_answer() -> dict:
    """The survey's answer, the scenario's ``surveyAnswer`` shape: ``run_id``
    and ``config.frame`` with its ``required`` list and ``first_release``
    boolean, which the script reads (3.4)."""
    return {
        "ok": True, "error": "", "run_id": "r1", "workflow": "verify",
        "subject": "", "cycle": "c-1", "scope": "delta",
        "project_dir": "/proj", "plugin_root": "/plugin", "head": "h1",
        "preconditions": [], "done": [], "units": [],
        "config": {
            "tier_override": None, "review_rules": "",
            "holdout": {"mean_min": 0.85, "must_pass_min": 0.6,
                        "stddev_max": 0.15},
            "notes": [], "revise": {}, "guidance": "",
            "frame": {"route": "standard", "first_release": False,
                      "required": ["baseline", "adversarial"]},
        },
        "limits": {}, "leftovers": [], "spikes_used": 0, "rounds_used": 0,
        "decisions": [], "waived": [],
        "next": {"kind": "workflow", "command": "vsdd-factory:verify",
                 "args": {}},
    }


def _finding() -> dict:
    """One member's finding, its path in the member's own spelling — the
    ``<name>/`` prefix is the join's to make."""
    return {"key": "code:src/x.py:0.5:1", "category": "code",
            "scope": "system", "severity": "high", "owner": "implementer",
            "title": "A defect", "spec_ref": "s", "repro": "read it",
            "observed": "wrong", "expected": "right",
            "location": {"path": "src/x.py"}}


def _close_answer() -> dict:
    return {"ok": True, "error": "", "status": "needs_human",
            "progress": True, "decisions": [],
            "next": {"kind": "human", "command": "vsdd decide", "args": {}}}


def _ordered_answers(*gate_answers: dict) -> dict:
    """The answers in run order: survey, then the gate's, then the close's."""
    return {"answers": [
        {"command": "survey verify", "result": _survey_answer()},
        *[{"command": "gate release", "result": one} for one in gate_answers],
        {"command": "checkpoint verify", "result": _close_answer()},
    ]}


def _joined_answer(hub):
    """The joined release answer of the hub (3.4), as the gate's hub path
    prints it: ``GH.joined_release`` over a real delta of each member —
    ``base`` the member's ``HEAD~1``, ``sha`` its ``HEAD``, the delta's
    diff a real patch — with a member's finding in its own spelling, the
    ``<name>/`` prefix the join's to make."""
    from vsdd.gates import hubgate as GH
    from vsdd.state.hub import head_of, hub_heads, site

    head = head_of(hub_heads(hub))
    sites = [site(hub, "api"), site(hub, "web")]

    def _rev_at(which, depth: int) -> str:
        import subprocess

        return subprocess.run(
            ["git", "rev-parse", f"HEAD~{depth}" if depth else "HEAD"],
            cwd=str(which.git), check=True, capture_output=True,
            text=True).stdout.strip()
    results = [
        {"repo": "api", "ok": True, "passed": True,
         "base": _rev_at(sites[0], 1), "sha": _rev_at(sites[0], 0),
         "metrics": {"required": ["unit"], "needs": {"unit": True},
                     "repos": ["api"]},
         "findings": [_finding()]},
        {"repo": "web", "ok": True, "passed": True,
         "base": _rev_at(sites[1], 1), "sha": _rev_at(sites[1], 0),
         "metrics": {"required": [], "needs": {}},
         "findings": []},
    ]
    joined = GH.joined_release(sites, results, head)
    joined["gate"] = "release"
    joined["subject"] = "c-1"
    joined["evidence"] = ""
    joined["test_output"] = ""
    return joined


def test_verify_reviews_the_joined_release_answer(tmp_path):
    """RH P5 by T6: the scenario's dump runs verify.js over the joined
    release answer; the review is reached — no ``unusable`` and no
    ``answered for a hub`` in the summary, a reviewer call at the joined
    answer's head — and the finding the run keeps is the join's own: its
    path carries the member's ``api/`` prefix, grounded in the member's
    tree."""
    hub, _run = release_hub(tmp_path)
    answer = _joined_answer(hub)
    dump = _dump(tmp_path, _ordered_answers(answer, answer))
    assert dump["error"] is None, dump["error"]
    summary = str(dump["result"].get("summary", ""))
    assert "unusable" not in summary, summary
    assert "answered for a hub" not in summary, summary
    # the join's own patch is what the review reads: a join whose
    # ``diff_patch`` is emptied answers 'named no diff patch' and the run
    # reviews nothing (WR-hub-deliver-13)
    assert "named no diff patch" not in summary, summary
    reviewers = [one for one in dump.get("calls", [])
                 if one.get("agent_type") == "vsdd-factory:adversary"]
    assert reviewers, dump.get("calls")
    assert reviewers[0]["result"]["data"]["reviewed_sha"] == answer["sha"], \
        reviewers[0]
    relays = [one for one in dump.get("relays", [])
              if "baseline" in str(one.get("label", ""))]
    assert relays, dump.get("relays")
    kept = (relays[0].get("result") or {}).get("findings") or []
    assert kept, relays[0]
    paths = [str((one.get("location") or {}).get("path", "")) for one in kept]
    assert "api/src/x.py" in paths, (kept, paths)


def test_usable_passes_the_join(tmp_path):
    """RH P5: ``usable()`` holds for WV-7's answer — the required union and
    no ``metrics.repos`` — seen through the scenario's dump of a second
    ask; the review it starts reads the joined answer's own head."""
    hub, _run = release_hub(tmp_path)
    answer = _joined_answer(hub)
    assert "repos" not in (answer.get("metrics") or {})
    dump = _dump(tmp_path, _ordered_answers(answer, answer))
    assert dump["error"] is None, dump["error"]
    summary = str(dump["result"].get("summary", ""))
    assert "unusable" not in summary, summary
    reviewers = [one for one in dump.get("calls", [])
                 if one.get("agent_type") == "vsdd-factory:adversary"]
    assert reviewers, dump.get("calls")
    assert reviewers[0]["result"]["data"]["reviewed_sha"] == answer["sha"], \
        reviewers[0]


def test_usable_refuses_a_repos_metric(tmp_path):
    """WR-hub-deliver-13, the differential: the same answer with
    ``metrics.repos`` added ends blocked with the hub line (M4)."""
    hub, _run = release_hub(tmp_path)
    answer = _joined_answer(hub)
    hoarded = dict(answer)
    hoarded["metrics"] = {**answer["metrics"], "repos": []}
    dump = _dump(tmp_path, _ordered_answers(hoarded, hoarded))
    assert dump["error"] is None, dump["error"]
    # the blocked word is the close's to keep or to lose; the why stands in
    # the summary either way
    assert dump["result"]["status"] != "done", dump["result"]
    assert "The release gate answered for a hub" in dump["result"]["summary"], \
        dump["result"]["summary"]


def test_the_reviewed_tree_is_the_integration_directory(tmp_path):
    """RH P6: with each member's integration tree set, ``WT.unit_tree(hub,
    "verify", "")`` is the integration directory itself, which holds each
    member's tree at ``<name>/``."""
    from tests.unit.hub_run_project import _git
    from vsdd.state import worktrees as WT
    from vsdd.state.hub import site

    hub, _run = release_hub(tmp_path)
    for name in ("api", "web"):
        member = site(hub, name)
        _git(member.git, "checkout", "-qB", member.branch)
        WT.set_integration(hub, _rev(member.git), repo=name)
    tree = WT.unit_tree(hub, "verify", "")
    assert Path(tree).name == "_integration" or (
        Path(tree) / "api").is_dir(), tree
    for name in ("api", "web"):
        member_tree = WT.integration_path(hub, repo=name)
        assert Path(member_tree).is_dir(), member_tree


def _rev(git_at):
    import subprocess

    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(git_at),
                          check=True, capture_output=True,
                          text=True).stdout.strip()
