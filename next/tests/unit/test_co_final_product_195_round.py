"""The round co-final-product-195's own tests: the maintain survey's
report-only guard at a hub reads the member's commands, not the hub root's
(fix-upkeep-riders-C1-5). Both worlds through the real
``vsdd survey maintain --repo <member>``. On a plain project and at a
hub's root without ``--repo`` the answers are the base's — those are the
landed tests of test_fix_upkeep_riders.py.
"""

from __future__ import annotations

import json

from tests.unit.hub_project import make_hub
from tests.unit.story_ready import run_vsdd, write_caller

LINES_START = "the lines to add to factory.toml: [commands] "


def _member_commands(hub, name: str, commands: dict) -> None:
    """Add a ``commands`` override table to the named member's ``[[repo]]``
    entry, while factory.toml still stands in its multiline form."""
    path = hub / ".factory" / "factory.toml"
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    out, inside = [], False
    for line in lines:
        if line.strip() == f'name = "{name}"':
            inside = True
        elif line.startswith("[[") and inside:
            items = ", ".join(f'{k} = "{v}"' for k, v in commands.items())
            out.append(f"commands = {{ {items} }}\n")
            inside = False
        out.append(line)
    if inside:
        items = ", ".join(f'{k} = "{v}"' for k, v in commands.items())
        out.append(f"commands = {{ {items} }}\n")
    path.write_text("".join(out), encoding="utf-8")


def _survey(tmp_path, hub, key, *extra):
    code, out, err = run_vsdd(hub, "survey", "maintain", *extra, "--json", environ={
        "HOME": str(tmp_path), "VSDD_CALLER": key,
        "PYTHONDONTWRITEBYTECODE": "1",
    })
    return code, (json.loads(out) if out.strip() else {}), err


def test_hub_report_only_false_when_the_members_commands_stand(tmp_path):
    """The hub's ``[commands]`` empty and the member's set: the run reads
    the member's view, so the survey is not report-only and names no lines
    (fix-upkeep-riders-C1-5; measured red on the base — it answered
    report-only true with the lines naming the root's table)."""
    hub = make_hub(tmp_path)
    _member_commands(hub, "api", {"test": "true",
                                  "test_report": "junit:report.xml"})
    key = write_caller(hub, session_id="c195-hub-a")
    code, data, err = _survey(tmp_path, hub, key, "--repo", "api")
    assert code == 0, err
    frame = data["config"]["frame"]
    assert frame["report_only"] is False
    assert frame["report_only_lines"] == ""


def test_hub_report_only_true_when_the_members_override_holds_no_test(tmp_path):
    """The hub's ``[commands]`` set and the member's override without a
    test: the run reads the member's view, so the survey is report-only
    and names the lines — and, round 2 of fix-upkeep-riders-C1-5 (the
    member naming, measured red before it was made: the lines pointed at
    the root's table, which already holds both keys), the lines and the
    reason name the member's own ``[[repo]]`` commands table, the one
    ``hub.view`` puts in place of ``[commands]`` whole for this member."""
    hub = make_hub(tmp_path)
    _member_commands(hub, "api", {"test": "", "test_report": ""})
    from tests.unit._repo import set_keys

    set_keys(hub, "commands", test="true", test_report="junit:report.xml")
    key = write_caller(hub, session_id="c195-hub-b")
    code, data, err = _survey(tmp_path, hub, key, "--repo", "api")
    assert code == 0, err
    frame = data["config"]["frame"]
    assert frame["report_only"] is True
    assert "no test" in frame["report_only_reason"]
    lines = frame["report_only_lines"]
    assert lines.startswith(LINES_START), lines
    assert "test = <the project's test command>" in lines
    assert "test_report = <the project's test_report command>" in lines
    # the member naming (round 2): the lines and the reason name the
    # entry whose own commands table stands in for [commands] here
    assert "[[repo]] entry api" in lines, lines
    assert "its commands table replaces [commands] for this member" in lines
    assert "[[repo]] entry api" in frame["report_only_reason"], frame


def test_hub_member_without_its_own_commands_answers_the_base_lines(tmp_path):
    """A member whose ``[[repo]]`` entry carries no ``commands`` of its
    own (world C, measured): the member's view keeps the root's
    ``[commands]``, so the survey answers report-only with the base's
    reason and lines, word for word, and names no member clause."""
    hub = make_hub(tmp_path)
    key = write_caller(hub, session_id="c195-hub-c")
    code, data, err = _survey(tmp_path, hub, key, "--repo", "api")
    assert code == 0, err
    frame = data["config"]["frame"]
    assert frame["report_only"] is True
    assert frame["report_only_reason"] == (
        "[commands] holds no test or no test_report command")
    lines = frame["report_only_lines"]
    assert lines.startswith(LINES_START), lines
    assert "test = <the project's test command>" in lines
    assert "test_report = <the project's test_report command>" in lines
    assert "[[repo]]" not in lines
