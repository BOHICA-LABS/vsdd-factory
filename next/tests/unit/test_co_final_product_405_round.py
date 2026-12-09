"""The close-out round co-final-product-405, through the real commands.

- co-final-product-63-r2-O1 (with co-final-product-63-r2-C2-O1): the
  survey's ``reference_present`` row asks ``reference_run`` — the member
  rule's one home (``state/surveys/ingest.py``) — with ``unread=False``,
  instead of keeping its own configuration load and hub lookup. Where the
  configuration loads the answers do not move (a member's run by
  ``--subject`` keeps its precondition; a single project's run by
  ``--subject`` still names its missing reference). Where the
  configuration does not load the row holds and the survey's opening
  answers the configuration's own line, as ``--repo`` does — measured on
  the base cbde78a2 (2026-12-09): ``survey ingest --subject web --wait 0
  --json`` at a hub whose ``factory.toml`` was made invalid answered
  exit 1 ``reference_present: .reference/web is not there``, the folder
  to make that the next survey stops at the configuration for.

Breaks: next/tests/unit/co_final_product_405_breaks.json.
"""

from __future__ import annotations

import json

from tests.unit._repo import make_project
from tests.unit.hub_project import make_hub
from tests.unit.story_ready import run_vsdd, write_caller


def _ingest(root, *extra: str, home) -> tuple[int, dict]:
    key = write_caller(root, session_id="co-final-product-405")
    environ = {"HOME": str(home), "VSDD_CALLER": key}
    code, out, _err = run_vsdd(root, "survey", "ingest", *extra, "--json",
                               environ=environ)
    return code, json.loads(out)


def test_a_member_by_subject_keeps_its_precondition(tmp_path):
    """A subject naming a hub's member is that member's project run
    (WR-hub-state-C1-2): the row holds as before and the run starts —
    the one-home reading answers what the row's own lookup answered."""
    hub = make_hub(tmp_path / "valid")
    code, data = _ingest(hub, "--subject", "web", "--wait", "0",
                         home=tmp_path / "valid-home")
    assert code == 0, data
    assert ".reference/web" not in json.dumps(data), data


def test_an_invalid_configuration_answers_the_configuration_line(tmp_path):
    """At a hub whose ``factory.toml`` does not load the row holds (a run
    whose configuration does not read is no known reference run) and the
    opening flush answers with the configuration's own line, as ``--repo``
    does — never again the '.reference/web is not there' that sends a
    person to make a folder the next survey stops at the configuration
    for (co-final-product-63-r2-C2-O1)."""
    hub = make_hub(tmp_path / "invalid")
    (hub / ".factory" / "factory.toml").write_text("{ no toml [", encoding="utf-8")
    home = tmp_path / "invalid-home"
    subject_code, subject = _ingest(hub, "--subject", "web", "--wait", "0",
                                    home=home)
    repo_code, repo = _ingest(hub, "--repo", "web", "--wait", "0", home=home)
    assert subject_code == 1, subject
    assert "factory.toml" in subject["error"], subject
    assert ".reference/web" not in subject["error"], subject
    assert subject["error"] == repo["error"], (subject, repo)


def test_a_single_project_by_subject_still_needs_its_reference(tmp_path):
    """The row is no broader than it was: a subject that is no hub
    member's name still reads ``.reference/<subject>``, and a single
    project's run without it names the folder (measured on the base
    cbde78a2, the same answer)."""
    single = make_project(tmp_path / "single")
    code, data = _ingest(single, "--subject", "S-1", "--wait", "0",
                         home=tmp_path / "single-home")
    assert code == 1, data
    assert "reference_present" in data["error"], data
    assert ".reference/S-1 is not there" in data["error"], data
