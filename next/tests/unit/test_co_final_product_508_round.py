"""ORCH-523's cells through the real commands, in worlds the landed builders
lay (the table of twins of the round): a project whose ``[paths].tests``
holds no glob behind its approved specification is told so by the status
(``readiness_class_empty``), by the route's row 13 — the ``[paths]`` line
named beside the commands it asks for, and only there — and by the surveys
of ``story`` and ``wave``: a story whose kind has a tests stage is refused
before a run is opened, a chore is never refused, and a world whose class
holds a glob, whose plan supplies one, that stands before the approval, at
a hub, or whose commands stand, meets no new word anywhere (the ruling's
(Q1) to (Q3)).

Builders imported, never copied: ``test_fix_property_method_commands``
::_seeded and ``test_fix_feature_baseline_resurvey`` ::_standing_ingest (the
brownfield world the sweep measured), ``story_ready``/``survey_plan_project``
(the open-cycle worlds), ``test_fix_route_toolchain`` (the pending plan's
world and its landed steps for a refused file and a closed plan), the hub
builders of ``hub_project`` and ``test_hub_state_frames``. Every command
runs in process through the dispatcher.
"""

from __future__ import annotations

import json

from tests.unit import survey_plan_project as spp
from tests.unit import story_ready
from tests.unit._repo import set_keys

ROUTE_OPENING = "the lines to add to factory.toml: [commands] "
PATHS_ASK = "[paths] tests = <the globs of the tests class>"
ASK_FIX = "name the globs of the tests class under [paths].tests"
STORY = "S-9.01"
CYCLE = "c-1"

#: The base's rows of the story survey in the story-ready world (the cell
#: p03 measured): the names, in order, no ``tests_class`` among them.
STORY_ROWS = [
    "project_ready",
    "hooks_alive",
    "shipped_script",
    "spec_approved",
    "story_admitted",
    "dependencies_delivered",
    "commands_configured",
]

#: The base's rows of the wave survey in the story-ready world (p04).
WAVE_ROWS = [
    "project_ready",
    "hooks_alive",
    "shipped_script",
    "spec_approved",
    "plan_ready",
    "baseline_check",
    "earlier_waves_closed",
    "commands_configured",
]

#: The base's rows of the story survey before the approval (p16): the two
#: unmet rows stand as the base's refusal stands.
BEFORE_APPROVAL_ROWS = [
    "project_ready",
    "hooks_alive",
    "shipped_script",
    "spec_approved",
    "story_admitted",
    "dependencies_delivered",
    "commands_configured",
]

MAINTAIN_LINE = (
    ROUTE_OPENING
    + "test = <the project's test command>"
    + " and test_report = <the project's test_report command>"
)

TOOLCHAIN_WITH_TESTS = (
    '[commands]\ntest = "pytest -q"\ntest_report = "junit:build/junit.xml"\n'
    "\n[paths]\ntests = [\"tests/**\"]\n"
)

TOOLCHAIN_REFUSED = (
    '[commands]\ntest_report = "python -m pytest --tb=short"\n'
    "\n[paths]\npackage = \"tally\"\ntests = \"tests\"\n"
)

TOOLCHAIN_PATHS_ONLY = '\n[paths]\ntests = ["tests/**"]\n'


def _brownfield(tmp_path, name, *, ingest=True):
    """The sweep's brownfield world: two source files and no tests
    directory, the real ``vsdd init``, the standing ingest standing the
    baseline and approving the specification."""
    root = _seeded(tmp_path, name)
    if ingest:
        _standing_ingest(root)
    return root


def _seeded(tmp_path, name):
    from tests.unit import test_fix_property_method_commands as tp

    return tp._seeded(tmp_path / name, name,
                      files={"tally/units.py": "value = 1\n",
                             "tally/__init__.py": ""})


def _standing_ingest(root):
    from tests.unit import test_fix_feature_baseline_resurvey as tb

    tb._standing_ingest(root)


def _problems(root, tmp_path):
    code, out, err = spp.vsdd(root, "status", "--json", tmp=tmp_path)
    assert code == 0, err
    return json.loads(out)


def _readiness_rows(data):
    return [p for p in data.get("problems", [])
            if p.get("code") == "readiness_class_empty"]


def _row_names(data):
    return [row["name"] for row in data.get("preconditions", [])]


def test_status_names_the_empty_tests_class_behind_the_approval(tmp_path):
    """Behind the approved specification, the status names the tests class
    and the fix is the person's line — the ask, where no witness names a
    glob (the test command names no folder of the project)."""
    root = _brownfield(tmp_path, "brown", ingest=True)
    set_keys(root, "commands", test="true", test_report="report.xml")
    data = _problems(root, tmp_path)
    rows = _readiness_rows(data)
    assert rows, data
    assert "the class source" in rows[0]["text"]
    assert "the red gate freezes nothing" in rows[0]["text"]
    assert "the plan lacks the harness until a glob stands" in rows[0]["text"]
    assert rows[0]["fix"] == ASK_FIX


def test_status_is_silent_before_the_approval(tmp_path):
    """Before the specification is approved the row is silent, as the two
    rows beside it are where their openness cannot stand."""
    root = _brownfield(tmp_path, "young", ingest=False)
    set_keys(root, "commands", test="true", test_report="report.xml")
    data = _problems(root, tmp_path)
    assert _readiness_rows(data) == []


def test_status_is_silent_while_the_planned_lines_supply_the_class(tmp_path):
    """The class counts as held where the toolchain file's plan supplies
    one (the reading ::_planned makes): the row is silent even where the
    configuration's own table holds no glob — the pending plan's world of
    the landed round, the person having emptied the class after."""
    from tests.unit import test_fix_route_toolchain as tf

    root = tf._project(tmp_path, TOOLCHAIN_WITH_TESTS)
    set_keys(root, "paths", tests=[])
    data = _problems(root, tmp_path)
    assert _readiness_rows(data) == []


def test_status_is_silent_at_a_hub(tmp_path):
    """At a hub the tests row is not built: the real ``init --hub`` writes
    each member's own ``paths`` table into its ``[[repo]]`` entry, so the
    hub root's empty class is no member's word (the landed frames' world;
    red on the first pass's cure, which named the row there)."""
    from tests.unit import hub_project as hp
    from tests.unit.test_hub_state_frames import _hub_story_ready

    hub = hp.make_hub(tmp_path)
    _hub_story_ready(hub, tmp_path)
    data = _problems(hub, tmp_path)
    assert _readiness_rows(data) == [], data


def test_status_fix_names_a_witnessed_glob(tmp_path):
    """A glob is written out only where a witness names one: a word of the
    test command naming a folder of the project whose compiled glob classes
    a standing file of it. Never a guessed folder; the first pass's ``pytest
    suite`` cell, a file laid into the folder."""
    root = _brownfield(tmp_path, "witness", ingest=True)
    (root / "suite").mkdir()
    (root / "suite" / "test_x.py").write_text("def test_x():\n    pass\n",
                                              encoding="utf-8")
    set_keys(root, "commands", test="pytest suite", test_report="report.xml")
    data = _problems(root, tmp_path)
    rows = _readiness_rows(data)
    assert rows, data
    assert rows[0]["fix"] == "vsdd config set paths.tests '[\"suite/**\"]'"


def test_the_witness_names_the_witnessed_folder(tmp_path):
    """``pytest tests/``, ``pytest ./tests/`` and ``pytest tests`` name the
    same folder: the fix is ``tests/**``, and typed as given the file of
    that folder classes ``tests`` while the source and a read-me class as
    the base classes them (red on the first pass's cure, whose word was
    taken raw: ``tests//**``)."""
    from vsdd.project import path_class

    root = _brownfield(tmp_path, "wit2", ingest=True)
    (root / "tests").mkdir()
    (root / "tests" / "test_x.py").write_text("def test_x():\n    pass\n",
                                              encoding="utf-8")
    for command in ("pytest tests/", "pytest ./tests/", "pytest tests"):
        set_keys(root, "commands", test=command, test_report="report.xml")
        data = _problems(root, tmp_path)
        rows = _readiness_rows(data)
        assert rows, (command, data)
        assert rows[0]["fix"] == "vsdd config set paths.tests '[\"tests/**\"]'", (
            command, rows[0]["fix"])
    set_keys(root, "commands", test="pytest tests/",
             test_report="report.xml")
    code, out, err = spp.vsdd(root, "config", "set", "paths.tests",
                              '["tests/**"]', tmp=tmp_path)
    assert code == 0, out or err
    probe = root / "tests" / "test_probe.py"
    probe.write_text("def test_probe():\n    pass\n", encoding="utf-8")
    assert path_class(probe, root=root) == "tests", probe
    assert path_class(root / "tally" / "units.py", root=root) == "source"
    assert path_class(root / "README.md", root=root) == "docs"


def test_the_witness_ask_for_the_root_word(tmp_path):
    """``pytest .`` and ``pytest -q`` name no folder of the project: the
    ask, never a glob of the whole tree (red on the first pass's cure,
    which wrote ``./**`` for the root word)."""
    root = _brownfield(tmp_path, "wit3", ingest=True)
    for command in ("pytest .", "pytest -q"):
        set_keys(root, "commands", test=command, test_report="report.xml")
        data = _problems(root, tmp_path)
        rows = _readiness_rows(data)
        assert rows, (command, data)
        assert rows[0]["fix"] == ASK_FIX, (command, rows[0]["fix"])


def test_the_witness_ask_for_an_empty_folder(tmp_path):
    """A word whose folder stands and holds no file witnesses nothing: the
    ask (red on the first pass's cure, which wrote the folder's glob
    nonetheless)."""
    root = _brownfield(tmp_path, "wit4", ingest=True)
    (root / "tests").mkdir()
    set_keys(root, "commands", test="pytest tests", test_report="report.xml")
    data = _problems(root, tmp_path)
    rows = _readiness_rows(data)
    assert rows, data
    assert rows[0]["fix"] == ASK_FIX, rows[0]["fix"]


def test_the_route_names_the_paths_line_beside_the_commands(tmp_path):
    """Row 13's line names the ``[paths]`` line beside the commands it asks
    for, in a world whose commands are unset and whose tests class is
    empty."""
    root = story_ready.make_project(tmp_path)
    set_keys(root, "commands", test="", test_report="")
    set_keys(root, "paths", tests=[])
    data = _problems(root, tmp_path)
    answer = data.get("next") or {}
    assert answer.get("kind") == "human", answer
    reason = answer.get("args", {}).get("reason", "")
    assert reason == (
        ROUTE_OPENING
        + "test = <the project's test command>"
        + " and test_report = <the project's test_report command>"
        + " and " + PATHS_ASK
    ), reason


def test_the_route_answers_as_on_the_base_where_the_commands_stand(tmp_path):
    """Where the commands stand the route answers as on the base, every
    byte: no human line for the empty tests class alone — the route reads
    the new row through its could-run test, and the wave's survey refuses
    with the person's line (red on the first pass's cure, whose row 13
    answered with the paths line alone)."""
    root = story_ready.make_project(tmp_path)
    set_keys(root, "paths", tests=[])
    data = _problems(root, tmp_path)
    answer = data.get("next") or {}
    assert answer == {"kind": "workflow", "command": "wave", "args": {}}, answer


def test_row_13_names_the_refusal_behind_the_paths_words(tmp_path):
    """A refused toolchain file is named behind the ``[paths]`` words, on
    the line that asks for the commands: the words sit behind the commands'
    words and before the refusal clause."""
    from tests.unit import test_fix_route_toolchain as tf

    root = tf._project(tmp_path, TOOLCHAIN_REFUSED)
    set_keys(root, "paths", tests=[])
    data = _problems(root, tmp_path)
    answer = data.get("next") or {}
    assert answer.get("kind") == "human", answer
    reason = answer.get("args", {}).get("reason", "")
    opening = (ROUTE_OPENING
               + "test = <the project's test command>"
               + " and test_report = <the project's test_report command>")
    assert reason.startswith(opening + " and " + PATHS_ASK
                             + " (the toolchain file supplies none of "), (
        reason)
    assert reason.count("toolchain.toml") == 1, reason
    assert "[paths].package is not a key of the project configuration" in reason


def test_row_13_asks_the_tests_key_when_the_plan_row_does_not_answer(tmp_path):
    """The plan closed and the amendment in flight: the plan row does not
    answer next, so the pending plan stands for nothing and the ``tests``
    key is asked with the commands (the supply bound; red under the break
    that reads the bound everywhere)."""
    from tests.unit import test_fix_route_toolchain as tf
    from tests.unit.test_survey_story_routes import (
        _settle_amend,
        _stamp_plan_closure,
        _survey_run,
    )

    root = story_ready.make_project(tmp_path)
    _survey_run(root)
    _stamp_plan_closure(root, "2026-11-25T08:00:00Z")
    set_keys(root, "commands", test="", test_report="")
    tf.spec_file(root, "specs/architecture/toolchain.toml",
                 TOOLCHAIN_WITH_TESTS)
    spp.approve_spec(root, CYCLE)
    _settle_amend(root, CYCLE)
    set_keys(root, "paths", tests=[])
    data = _problems(root, tmp_path)
    answer = data.get("next") or {}
    assert answer.get("kind") == "human", answer
    reason = answer.get("args", {}).get("reason", "")
    assert reason == (
        ROUTE_OPENING
        + "test = <the project's test command>"
        + " and test_report = <the project's test_report command>"
        + " and " + PATHS_ASK
    ), reason


def test_the_surveys_refuse_a_story_with_a_tests_stage(tmp_path):
    """Before a run is opened, the surveys of ``story`` and ``wave`` refuse
    a story whose kind has a tests stage while the class holds no glob and
    the plan supplies none — the person's line as the detail."""
    root = story_ready.make_project(tmp_path)
    set_keys(root, "paths", tests=[])
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "story", "--subject", STORY,
                              "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    data = json.loads(out if out.strip() else err)
    assert data["ok"] is False
    assert data["error"].startswith("tests_class: "), data["error"]
    code, out, err = spp.vsdd(root, "survey", "wave", "--json",
                              key=key, tmp=tmp_path)
    assert code != 0, out
    data = json.loads(out if out.strip() else err)
    assert data["ok"] is False
    assert data["error"].startswith("tests_class: "), data["error"]


def test_a_chore_is_not_refused(tmp_path):
    """A kind whose shipped story-kind row carries no tests stage — a
    chore — is never refused by the row, and the row is not listed: the
    survey's rows are the base's, byte for byte."""
    root = story_ready.make_project(tmp_path)
    set_keys(root, "paths", tests=[])
    from vsdd.state.commits import flush

    for path in (root / ".factory" / "stories").rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        if "kind: fix" in text:
            path.write_text(text.replace("kind: fix", "kind: chore"),
                            encoding="utf-8")
    flush(root, "the story is a chore")
    code, out, err = spp.vsdd(root, "survey", "story", "--subject", STORY,
                              "--json", key=spp.caller_key(root), tmp=tmp_path)
    assert code == 0, out or err
    data = json.loads(out)
    assert _row_names(data) == STORY_ROWS, data.get("preconditions")


def test_the_wave_seat_passes_a_wave_of_chores(tmp_path):
    """A wave of one chore passes while the class is empty, its rows the
    base's (red on the first pass's cure, which listed one met row
    more)."""
    from vsdd.state.commits import flush

    root = story_ready.make_project(tmp_path)
    set_keys(root, "paths", tests=[])
    for path in (root / ".factory" / "stories").rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        if "kind: fix" in text:
            path.write_text(text.replace("kind: fix", "kind: chore"),
                            encoding="utf-8")
    flush(root, "the story is a chore")
    code, out, err = spp.vsdd(root, "survey", "wave", "--json",
                              key=spp.caller_key(root), tmp=tmp_path)
    assert code == 0, out or err
    data = json.loads(out)
    assert _row_names(data) == WAVE_ROWS, data.get("preconditions")


def test_the_wave_seat_passes_a_wave_whose_story_is_delivered(tmp_path):
    """A wave whose every story with a tests stage is delivered passes: the
    wave's own seat reads the story's position (red on the first pass's
    cure, which listed one met row more)."""
    from vsdd.state.cycles import closure_update

    root = story_ready.make_project(tmp_path)
    set_keys(root, "paths", tests=[])
    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.setdefault("delivery", {}).update(
            {"merged_sha": "a" * 40}),
    )
    code, out, err = spp.vsdd(root, "survey", "wave", "--json",
                              key=spp.caller_key(root), tmp=tmp_path)
    assert code == 0, out or err
    data = json.loads(out)
    assert _row_names(data) == WAVE_ROWS, data.get("preconditions")


def test_the_story_seat_answers_the_base_s_rows_where_the_class_holds_a_glob(
        tmp_path):
    """Where the class holds a glob the story survey's rows are the base's,
    their names written as words: no row named ``tests_class`` stands among
    them (red on the first pass's cure, which listed one met row more)."""
    root = story_ready.make_project(tmp_path)
    code, out, err = spp.vsdd(root, "survey", "story", "--subject", STORY,
                              "--json", key=spp.caller_key(root), tmp=tmp_path)
    assert code == 0, out or err
    data = json.loads(out)
    assert _row_names(data) == STORY_ROWS, data.get("preconditions")


def test_the_wave_seat_answers_the_base_s_rows_where_the_class_holds_a_glob(
        tmp_path):
    """Where the class holds a glob the wave survey's rows are the base's,
    no row named ``tests_class`` among them (red on the first pass's
    cure)."""
    root = story_ready.make_project(tmp_path)
    code, out, err = spp.vsdd(root, "survey", "wave", "--json",
                              key=spp.caller_key(root), tmp=tmp_path)
    assert code == 0, out or err
    data = json.loads(out)
    assert _row_names(data) == WAVE_ROWS, data.get("preconditions")


def test_the_surveys_answer_the_base_s_rows_before_the_approval(tmp_path):
    """Before the specification is approved both seats of the row are
    silent: the story survey answers the base's rows, its own base refusal
    standing (red on the first pass's cure, which listed one row more)."""
    from tests.unit.survey_plan_project import make

    root = make(tmp_path)
    set_keys(root, "paths", tests=[])
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "story", "--subject", STORY,
                              "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    data = json.loads(out if out.strip() else err)
    assert data["ok"] is False
    assert not data["error"].startswith("tests_class: "), data["error"]
    assert _row_names(data) == BEFORE_APPROVAL_ROWS, data.get("preconditions")
    code, out, err = spp.vsdd(root, "survey", "wave", "--json",
                              key=key, tmp=tmp_path)
    data = json.loads(out if out.strip() else err)
    assert "tests_class" not in _row_names(data), data.get("preconditions")


def test_the_surveys_pass_where_the_pending_plan_supplies_the_class(tmp_path):
    """Where the approved toolchain file's pending lines supply the class,
    neither seat refuses: the surveys' rows are the base's (red on the
    first pass's cure, which listed one met row more). The wave survey
    runs first, before any settle step of a run applies the file."""
    from tests.unit.state_fixtures import spec_file

    root = story_ready.make_project(tmp_path)
    spec_file(root, "specs/architecture/toolchain.toml",
              TOOLCHAIN_WITH_TESTS)
    spp.approve_spec(root, CYCLE)
    set_keys(root, "paths", tests=[])
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "wave", "--json",
                              key=key, tmp=tmp_path)
    assert code == 0, out or err
    data = json.loads(out)
    assert _row_names(data) == WAVE_ROWS, data.get("preconditions")
    from vsdd.state.locks import lock_release

    lock_release(root, force=True)
    code, out, err = spp.vsdd(root, "survey", "story", "--subject", STORY,
                              "--json", key=key, tmp=tmp_path)
    assert code == 0, out or err
    data = json.loads(out)
    assert _row_names(data) == STORY_ROWS, data.get("preconditions")


def test_the_maintain_frame_answers_as_on_the_base_with_the_commands_set(
        tmp_path):
    """The maintain frame reads nothing of the tests class: in a single
    project with the class emptied and the commands set, the survey is no
    report-only state (red on the first pass's cure, whose predicate read
    the route's paths words)."""
    from tests.unit import wf_maintain_project as wfmp

    root = wfmp.make(tmp_path / "m1", product_cycle=False)
    set_keys(root, "paths", tests=[])
    set_keys(root, "commands", test="true", test_report="junit:report.xml")
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    frame = (data.get("config") or {}).get("frame") or {}
    assert frame["report_only"] is False, frame
    assert not frame.get("report_only_lines"), frame
    assert not frame.get("report_only_reason"), frame


def test_the_maintain_frame_line_carries_no_paths_words(tmp_path):
    """With the commands unset the frame's report-only line is the base's:
    no ``[paths]`` words ride it (red on the first pass's cure)."""
    from tests.unit import wf_maintain_project as wfmp

    root = wfmp.make(tmp_path / "m2", product_cycle=False)
    set_keys(root, "paths", tests=[])
    set_keys(root, "commands", test="", test_report="")
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    frame = (data.get("config") or {}).get("frame") or {}
    assert frame["report_only"] is True, frame
    assert frame["report_only_lines"] == MAINTAIN_LINE, frame
    assert frame["report_only_reason"] == (
        "[commands] holds no test or no test_report command"), frame
    assert "[paths]" not in str(frame["report_only_lines"]), frame


def test_the_pending_plans_supply_holds_the_route_and_the_row(tmp_path):
    """A tests key the approved toolchain file's pending lines supply is
    not asked while the plan row answers next — the route's bound: the
    commands are asked, the ``[paths]`` words are not. The status's row is
    silent: the class counts as held. The world: the plan pending over the
    file's lines (a ``[paths]`` file alone, which supplies no command), the
    configuration's class emptied by hand after the approval."""
    from tests.unit import test_fix_route_toolchain as tf

    root = tf._project(tmp_path, TOOLCHAIN_PATHS_ONLY)
    set_keys(root, "paths", tests=[])
    data = _problems(root, tmp_path)
    answer = data.get("next") or {}
    assert answer.get("kind") == "human", answer
    reason = answer.get("args", {}).get("reason", "")
    assert reason == (
        ROUTE_OPENING
        + "test = <the project's test command>"
        + " and test_report = <the project's test_report command>"
    ), reason
    assert _readiness_rows(data) == []


def test_the_story_surveyed_first_passes_on_the_pending_plan_s_supply(tmp_path):
    """The story survey runs FIRST, before any wave survey, where the
    approved toolchain file's pending lines supply the class: exit 0 with
    the base's seven rows, no row named ``tests_class`` (the branch of
    ``_row_tests_class`` that reads the plan's supply; the wave-first
    order of the supply test above never reaches it)."""
    from tests.unit.state_fixtures import spec_file

    root = story_ready.make_project(tmp_path)
    spec_file(root, "specs/architecture/toolchain.toml",
              TOOLCHAIN_WITH_TESTS)
    spp.approve_spec(root, CYCLE)
    set_keys(root, "paths", tests=[])
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "story", "--subject", STORY,
                              "--json", key=key, tmp=tmp_path)
    assert code == 0, out or err
    data = json.loads(out)
    assert _row_names(data) == STORY_ROWS, data.get("preconditions")


def test_the_story_survey_answers_the_base_s_rows_where_the_spec_reads_stale(
        tmp_path):
    """Where the specification reads stale behind its approval the story
    survey refuses as the base refuses it: the seven rows with
    ``spec_approved`` unmet and no row named ``tests_class`` (the approval
    half of ``_tests_class_applies``; under its break the answer gains the
    unmet row and the error turns to ``spec_approved: stale; ``
    beside the ask)."""
    from tests.unit.state_fixtures import spec_file

    root = story_ready.make_project(tmp_path)
    set_keys(root, "paths", tests=[])
    spec_file(root, "specs/architecture/written-after-the-approval.md",
              "# written after the approval\n")
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "story", "--subject", STORY,
                              "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    data = json.loads(out if out.strip() else err)
    assert data["ok"] is False
    assert data["error"].startswith(
        "the approved specification reads stale: "), data["error"]
    names = _row_names(data)
    assert names == STORY_ROWS, data.get("preconditions")
    assert "tests_class" not in names


def test_the_status_ask_when_the_walk_s_bound_bites(tmp_path, monkeypatch):
    """Three files under tests and the walk's bound made small through the
    module's own name (``_SCAN_LIMIT`` set to 2, for the length of the
    test alone): the ask, the bound standing between the tree and the
    witness (its row takes the bound off)."""
    import vsdd.state.status_readiness as sr

    root = _brownfield(tmp_path, "bound", ingest=True)
    (root / "tests").mkdir()
    (root / "tests" / "test_x.py").write_text("def test_x():\n    pass\n",
                                              encoding="utf-8")
    for name in ("test_y.py", "test_z.py"):
        (root / "tests" / name).write_text("def test_more():\n    pass\n",
                                           encoding="utf-8")
    set_keys(root, "commands", test="pytest tests",
             test_report="junit:build/junit.xml")
    monkeypatch.setattr(sr, "_SCAN_LIMIT", 2, raising=False)
    data = _problems(root, tmp_path)
    rows = _readiness_rows(data)
    assert rows, data
    assert rows[0]["fix"] == ASK_FIX, rows[0]["fix"]


def test_the_status_gives_the_glob_while_the_skipped_folders_are_not_counted(
        tmp_path, monkeypatch):
    """Files under ``.factory`` do not count toward the walk's bound: with
    ``_SCAN_LIMIT`` set to the count of the world's files outside
    ``.git``, ``.factory`` and ``.worktrees``, the fix is still the glob of
    the witnessed folder (its row empties ``_SCAN_SKIPPED``)."""
    import os

    import vsdd.state.status_readiness as sr

    root = _brownfield(tmp_path, "skipped", ingest=True)
    (root / "tests").mkdir()
    (root / "tests" / "test_x.py").write_text("def test_x():\n    pass\n",
                                              encoding="utf-8")
    set_keys(root, "commands", test="pytest tests",
             test_report="junit:build/junit.xml")
    counted = 0
    for _dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [one for one in dirnames
                       if one not in (".git", ".factory", ".worktrees")]
        counted += len(filenames)
    monkeypatch.setattr(sr, "_SCAN_LIMIT", counted, raising=False)
    data = _problems(root, tmp_path)
    rows = _readiness_rows(data)
    assert rows, data
    assert rows[0]["fix"] == 'vsdd config set paths.tests \'["tests/**"]\'', \
        rows[0]["fix"]


def test_the_status_ask_when_a_match_falls_outside_the_folder(tmp_path):
    """A folder named ``t*`` beside tests, each holding a file, the command
    ``pytest t*``: the ask — the glob ``t*/**`` would class standing files
    outside the folder too (its row passes such a match over)."""
    root = _brownfield(tmp_path, "globchar", ingest=True)
    (root / "tests").mkdir()
    (root / "tests" / "test_x.py").write_text("def test_x():\n    pass\n",
                                              encoding="utf-8")
    (root / "t*").mkdir()
    (root / "t*" / "test_y.py").write_text("def test_y():\n    pass\n",
                                           encoding="utf-8")
    set_keys(root, "commands", test="pytest t*",
             test_report="junit:build/junit.xml")
    data = _problems(root, tmp_path)
    rows = _readiness_rows(data)
    assert rows, data
    assert rows[0]["fix"] == ASK_FIX, rows[0]["fix"]


def test_the_status_witness_takes_the_planned_command(tmp_path):
    """``[commands].test`` unset and the approved toolchain file's pending
    lines holding ``test = "pytest tests"``: the planned command is the
    witness and the fix names ``tests/**`` (its row drops the planned
    command)."""
    from tests.unit import test_fix_route_toolchain as tf

    root = tf._project(
        tmp_path,
        '[commands]\ntest = "pytest tests"\n'
        'test_report = "junit:build/junit.xml"\n')
    set_keys(root, "paths", tests=[])
    (root / "tests").mkdir(exist_ok=True)
    (root / "tests" / "test_x.py").write_text("def test_x():\n    pass\n",
                                              encoding="utf-8")
    data = _problems(root, tmp_path)
    rows = _readiness_rows(data)
    assert rows, data
    assert rows[0]["fix"] == 'vsdd config set paths.tests \'["tests/**"]\'', \
        rows[0]["fix"]


def test_check_answers_the_base_s_rows_where_a_read_raises(tmp_path,
                                                           monkeypatch):
    """A world whose class holds a glob answers as on the base whatever a
    member's closure holds: with one read standing in as raising, the
    wave's seat answers met before the plan closure, the wave's units or a
    member are read, and the story's seat before the story's kind — the
    base's rows, each met, no row named ``tests_class`` (red on `since`,
    where each seat judges through the raise)."""
    from vsdd.state import preconditions as pre
    from vsdd.state import story_unit

    def _boom(*_a, **_k):
        raise RuntimeError("the read stands in as raising")

    root = story_ready.make_project(tmp_path)
    monkeypatch.setattr(story_unit, "position", _boom)
    rows = pre.check(root, "wave", subject="w1", cycle=CYCLE)
    names = [row["name"] for row in rows]
    assert names == [
        "project_ready",
        "spec_approved",
        "plan_ready",
        "baseline_check",
        "earlier_waves_closed",
        "commands_configured",
    ], rows
    assert all(row["met"] for row in rows), rows
    monkeypatch.setattr(story_unit, "story_kind", _boom)
    rows = pre.check(root, "story", subject=STORY, cycle=CYCLE)
    names = [row["name"] for row in rows]
    assert names == [
        "project_ready",
        "spec_approved",
        "story_admitted",
        "dependencies_delivered",
        "commands_configured",
    ], rows
    assert all(row["met"] for row in rows), rows


def test_the_story_seat_reads_the_plan_s_supply_before_the_story_s_kind(
        tmp_path, monkeypatch):
    """The approved toolchain file's pending lines supply the class, the
    class set empty, and the story's kind standing in as raising: the
    story's seat answers met on the plan's supply before the kind is read,
    and ``check`` lists the base's rows, each met, and no row named
    ``tests_class`` (red on the second pass's mark, where the kind was read
    first; its row lays the kind's read between the class and the plan's
    supply)."""
    from tests.unit.state_fixtures import spec_file
    from vsdd.state import preconditions as pre
    from vsdd.state import story_unit

    def _boom(*_a, **_k):
        raise RuntimeError("the read stands in as raising")

    root = story_ready.make_project(tmp_path)
    spec_file(root, "specs/architecture/toolchain.toml",
              TOOLCHAIN_WITH_TESTS)
    spp.approve_spec(root, CYCLE)
    set_keys(root, "paths", tests=[])
    monkeypatch.setattr(story_unit, "story_kind", _boom)
    rows = pre.check(root, "story", subject=STORY, cycle=CYCLE)
    names = [row["name"] for row in rows]
    assert names == [
        "project_ready",
        "spec_approved",
        "story_admitted",
        "dependencies_delivered",
        "commands_configured",
    ], rows
    assert "tests_class" not in names
    assert all(row["met"] for row in rows), rows


def test_the_wave_seat_answers_before_the_plan_closure_and_the_wave_s_units(
        tmp_path, monkeypatch):
    """A world whose class holds a glob, the wave seat's reads standing in
    as raising one at a time (a member's position, the plan closure's read
    and the wave's units): ``check`` lists the base's rows and no row named
    ``tests_class``. The base's rows stand met under the position and the
    wave's units; under the plan closure's read the base's own plan rows
    turn unmet as on the base, and the names stand. Red on the second
    pass's mark, where the seat read the plan closure and the wave's units
    before the class; its row lays the met answer behind those two reads."""
    from vsdd.state import cycles
    from vsdd.state import preconditions as pre
    from vsdd.state import story_unit
    from vsdd.state.surveys import units

    def _boom(*_a, **_k):
        raise RuntimeError("the read stands in as raising")

    wave_rows = [
        "project_ready",
        "spec_approved",
        "plan_ready",
        "baseline_check",
        "earlier_waves_closed",
        "commands_configured",
    ]
    root = story_ready.make_project(tmp_path)
    for module, name, each_met in ((story_unit, "position", True),
                                   (cycles, "closure_read", False),
                                   (units, "cycle_units", True)):
        with monkeypatch.context() as patch:
            patch.setattr(module, name, _boom)
            rows = pre.check(root, "wave", subject="w1", cycle=CYCLE)
        names = [row["name"] for row in rows]
        assert names == wave_rows, (name, rows)
        assert "tests_class" not in names, (name, rows)
        if each_met:
            assert all(row["met"] for row in rows), (name, rows)
