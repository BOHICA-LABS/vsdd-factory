"""The table's own laws (plan doctor.md 7, ``tt:loop``).

Ids unique, every ``run`` pointer imports, the loop cases of 5.1 on a
fixture table — a crash, an unknown status, an id outside the grammar — and
the section order. Breaks: a duplicate id, and the loop's ``except``
removed, each applied to a scratch copy of ``table.py``.
"""

from __future__ import annotations

import importlib
import time

import pytest

from tests.unit import _doctor_support as sup
from vsdd.doctor import proc, table

FIXTURE = "tests.unit._doctor_support"


@pytest.fixture
def make_home(tmp_path):
    return sup.make_home(tmp_path)


def test_ids_are_unique_and_sections_known():
    seen = set()
    for check in table.CHECKS:
        assert check.id not in seen, f"duplicate check id {check.id}"
        seen.add(check.id)
        assert check.section in table.SECTIONS, check.id
        assert check.needs in ("none", "project", "config", "ready"), check.id


def test_every_run_pointer_imports():
    for check in table.CHECKS:
        module, _, function = check.run.partition(":")
        assert module and function, check.run
        loaded = importlib.import_module(module)
        assert callable(getattr(loaded, function)), check.run


def test_section_order_beats_tuple_order(make_home):
    fixture = (
        table.Check("project.second", "project", f"{FIXTURE}:row_two"),
        table.Check("machine.first", "machine", f"{FIXTURE}:row_first"),
    )
    lines = table.run_checks(sup.env_of(None, home=make_home), checks=fixture)
    assert [one.id for one in lines] == ["machine.first", "project.second.one",
                                         "project.second.two"]


def test_loop_cases_of_5_1(make_home):
    home = make_home
    fixture = (
        table.Check("machine.fine", "machine", f"{FIXTURE}:row_line"),
        table.Check("machine.crash", "machine", f"{FIXTURE}:row_crashes"),
        table.Check("machine.bad", "machine", f"{FIXTURE}:row_bad_status"),
        table.Check("machine.badid", "machine", f"{FIXTURE}:row_bad_id"),
        table.Check("machine.absent", "machine", "no.such.module:nowhere"),
    )
    env = sup.env_of(None, home=home)
    lines = table.run_checks(env, checks=fixture)
    by_id = {one.id: one for one in lines}
    assert by_id["machine.fine"].status == "ok"
    assert by_id["machine.crash"].status == "fail"
    assert "the check crashed: RuntimeError" in by_id["machine.crash"].summary
    assert by_id["machine.bad"].status == "fail"
    assert "the check crashed" in by_id["machine.bad"].summary
    assert by_id["machine.badid"].status == "fail"
    assert by_id["machine.absent"].status == "fail"
    assert "ModuleNotFoundError" in by_id["machine.absent"].summary


def test_past_deadline_the_rows_left_are_unmeasured(make_home):
    fixture = (
        table.Check("machine.a", "machine", f"{FIXTURE}:row_ok"),
        table.Check("project.b", "project", f"{FIXTURE}:row_ok"),
    )
    env = sup.env_of(None, home=make_home)
    env.deadline = time.monotonic() - 1
    lines = table.run_checks(env, checks=fixture)
    assert [one.status for one in lines] == ["unmeasured", "unmeasured"]


HERE = "tests.unit.test_doctor_table"


def row_none(env):
    from vsdd.doctor.table import Line

    return (Line("machine.okline", "ok", ""),)


def row_proj(env):
    from vsdd.doctor.table import Line

    return (Line("m.proj", "ok", ""),)


def row_conf(env):
    from vsdd.doctor.table import Line

    return (Line("m.conf", "ok", ""),)


def row_ready(env):
    from vsdd.doctor.table import Line

    return (Line("m.ready", "ok", ""),)


def test_unmet_needs_skip_or_unmeasure(make_home):
    fixture = (
        table.Check("machine.okline", "machine", f"{HERE}:row_none", needs="none"),
        table.Check("m.proj", "machine", f"{HERE}:row_proj", needs="project"),
        table.Check("m.conf", "machine", f"{HERE}:row_conf", needs="config"),
        table.Check("m.ready", "machine", f"{HERE}:row_ready", needs="ready"),
    )
    env = sup.env_of(None, home=make_home)
    lines = table.run_checks(env, checks=fixture)
    # needs unmet: skipped with no project, else unmeasured (3.2)
    assert [one.status for one in lines] == ["ok", "skipped", "skipped", "skipped"]
    assert "no project" in lines[1].summary

    project = make_home / "proj"
    project.mkdir()
    (project / ".factory").mkdir()
    (project / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    env = sup.env_of(project, home=make_home)
    lines = table.run_checks(env, checks=fixture)
    assert [one.status for one in lines] == ["ok", "ok", "ok", "unmeasured"]


def test_config_error_reaches_the_env(make_home):
    project = make_home / "proj"
    (project / ".factory").mkdir(parents=True)
    (project / ".factory" / "factory.toml").write_text("schema = 99\n", encoding="utf-8")
    env = sup.env_of(project, home=make_home)
    assert env.config is None
    assert "schema" in env.config_error


def test_terminal_is_d4s_test(make_home):
    env = sup.env_of(None, home=make_home, tty=True)
    assert env.terminal is True
    env = sup.env_of(None, home=make_home, tty=False, caller_key="abcd1234abcd")
    assert env.terminal is False


def test_version_grammar_is_anchored():
    assert proc.VERSION_RE.search("vsdd 2.1.331 (Claude Code)").group(1) == "2.1.331"
    assert proc.VERSION_RE.search("2.1.4").group(1) == "2.1.4"
    assert proc.VERSION_RE.search("x2.1.4x") is None
    assert proc.VERSION_RE.search("2.1") is None
