"""The round fix-release-seam's own: the checkpoint's retire of a release
run's ``data.superseded`` (ORCH-241). A path that is not absolute is read
against the project the command names (``-C``), never against the directory
the command was typed in; a path that resolves outside the project is still
refused by its class, with the close standing; an absolute path retires as
before. Every command runs through the real dispatcher with ``-C``, from a
directory that is not the project's.
"""

from __future__ import annotations

from tests.unit import story_progress
from tests.unit import survey_build_project as sbp

CYCLE = story_progress.CYCLE

REPORT_REL = ".factory/research/2026-11-30-the-earlier-report.md"
#: The frontmatter the artifact registry gives the research class.
FRONTMATTER = ('---\ntitle: "The earlier report"\nkind: "retrospective"\n'
               'question: "What did the earlier cycle teach?"\n---\nThe earlier report.\n')


def _published(tmp_path):
    """The release-close project: the decision approved and the release
    closure written (fr::release's shape), so the checkpoint closes."""
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open, settle_decision

    root = sbp.make(tmp_path)
    decision_open(root, cycle=CYCLE, kind="release", packet="# release",
                  ref="refs/heads/develop", digest=sbp.head_of(root))
    settle_decision(root, f"release@{CYCLE}", "approve", [], "", "sess-x")
    closure_update(root, CYCLE, "release", "",
                   lambda record: record.update({"version": "1.2.1",
                                                 "tag": "v1.2.1"}))
    return root


def _retro_record(root, run_id, superseded):
    """One done retro record naming ``superseded`` through the real store."""
    from vsdd.state import steps as steps_mod

    record = {
        "step": {"run": run_id, "name": "retro", "workflow": "release",
                 "subject": "", "attempt": 1, "method": "tdd"},
        "status": "done", "summary": "retro", "head": sbp.head_of(root),
        "artifacts": [], "gates": [],
        "data": {"superseded": superseded},
    }
    steps_mod.store_step(root, record, "clerk", record["head"])


def _survey(root):
    from tests.unit.test_survey_build_units import _survey as survey

    return survey(root, "release")


def _checkpoint_elsewhere(root, run_id, elsewhere, monkeypatch):
    """The real checkpoint, typed with ``-C`` from a directory that is not
    the project's."""
    from tests.unit.test_survey_build_units import _checkpoint as checkpoint

    monkeypatch.chdir(elsewhere)
    return checkpoint(root, "release", run_id)


def _write_report(root):
    report = root / ".factory" / "research" / "2026-11-30-the-earlier-report.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(FRONTMATTER, encoding="utf-8")
    return report


def test_a_relative_superseded_path_is_read_against_the_project(tmp_path, monkeypatch):
    """The record names the report relatively; the command is typed with
    ``-C`` from another directory: the path is read against the project, the
    report is retired and the answer is ok. A file of the same relative name
    in the directory the command was typed in stands untouched."""
    root = _published(tmp_path)
    code, data, err = _survey(root)
    assert code == 0, err
    run_id = data["run_id"]
    report = _write_report(root)
    _retro_record(root, run_id, [REPORT_REL])

    elsewhere = tmp_path / "away"
    decoy = elsewhere / ".factory" / "research" / "2026-11-30-the-earlier-report.md"
    decoy.parent.mkdir(parents=True, exist_ok=True)
    decoy.write_text(FRONTMATTER, encoding="utf-8")

    code, data, err = _checkpoint_elsewhere(root, run_id, elsewhere, monkeypatch)
    assert code == 0, (data, err)
    assert data["ok"] is True and data["status"] == "done", data
    assert not report.exists(), "the superseded report was not retired"
    assert decoy.exists(), "the retire took the typing directory's file"


def test_a_path_that_leaves_the_project_is_still_refused(tmp_path, monkeypatch):
    """A relative path whose resolution leaves the project (``../x.md``) is
    still refused by its class, and the close stands."""
    root = _published(tmp_path)
    code, data, err = _survey(root)
    run_id = data["run_id"]
    escape = root / ".." / "x.md"
    escape.write_text("# out of reach\n", encoding="utf-8")
    _retro_record(root, run_id, ["../x.md"])

    elsewhere = tmp_path / "away"
    elsewhere.mkdir(parents=True, exist_ok=True)
    code, data, err = _checkpoint_elsewhere(root, run_id, elsewhere, monkeypatch)
    assert data["status"] == "done", data
    assert "could not be retired" in str(data.get("error", "")), data
    assert "../x.md" in str(data.get("error", "")), data
    assert escape.exists(), "the file outside the project was deleted"
    from vsdd.state.cycles import closure_read, cycle_read

    assert (cycle_read(root, CYCLE) or {}).get("closed"), data
    assert (closure_read(root, CYCLE, "release", "") or {}).get("state") == "closed"


def test_an_absolute_superseded_path_retires_as_before(tmp_path, monkeypatch):
    """The record names the report absolutely: the retire reads it as it
    stands, whichever directory the command was typed in."""
    root = _published(tmp_path)
    code, data, err = _survey(root)
    run_id = data["run_id"]
    report = _write_report(root)
    _retro_record(root, run_id, [str(report)])

    elsewhere = tmp_path / "away"
    elsewhere.mkdir(parents=True, exist_ok=True)
    code, data, err = _checkpoint_elsewhere(root, run_id, elsewhere, monkeypatch)
    assert code == 0, (data, err)
    assert data["ok"] is True and data["status"] == "done", data
    assert not report.exists(), "the absolute path was not retired"
