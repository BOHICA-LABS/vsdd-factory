"""The round co-final-product-71's own pins, in its own file (the notes'
law: a product line the round changes is guarded from the round's own
file's tests and from a table of breaks of its own).

Two majors on one wall:

- ORCH-847: the loader of ``factory.toml`` refuses a ``[paths]`` value that
  is no glob relative to the project's root — an absolute path, an empty or
  blank one, one led by a blank, a variable, a tilde, a scheme, a ``..``
  segment — by the one predicate co-final-product-62 wrote in
  ``vsdd/config.py``, widened in its one home; the file is refused whole,
  the sentence naming the key, the value's kind and the remedy, never the
  value (the orchestrating session's ruling of 08:15 on 2026-12-06, way
  (x)). A leading ``./`` is read away at the load (ORCH-915 (ii)).
- ORCH-915 (iii): the application holds the line that would replace init's
  catch-all back while the planned ``[paths]`` as a whole, with the
  precedence of ``[_product]``, classes no file ``source`` — the catch-all
  stands, nothing is refused, and the first survey after a file of the
  class exists applies the line.

Red first on the base 7c5396f7: there the loader took every absolute shape
(measured: the preparing fork's play ``own-before.json`` answers
``loads=True`` for every person-typed spelling), the leading ``./`` classes
no file, and the application applied a class that classes no file over the
catch-all (``walls-before.json``: sixteen spellings open the wall).

The break rows of this round live beside this file, in
``co_final_product_71_breaks.json``.
"""

from __future__ import annotations

import json
import shlex
import subprocess
import tomllib
from pathlib import Path

import pytest

from . import survey_plan_project as spp
from . import survey_upkeep_project as sup
from ._fresh_repo import LAUNCHER
from ._repo import make_project
from .state_fixtures import git_env
from .test_fix_toolchain_source_catch_all import (
    COMMANDS_ONLY,
    EVALUATOR,
    SCENARIO,
    _fire,
    _ingest_world,
    _source,
    _write_toolchain,
)
from .test_packet_sections_units import _spec_close

PLACEHOLDER_NOTE = (
    "[paths].source waits: it classes no file of the project "
    "yet; the catch-all init wrote stands until one exists"
)

#: The note the held-back row carries where the packets read the plan
#: (:func:`vsdd.state.toolchain.planned_lines`), written out word for word
#: (the confirm's finding (a) on ORCH-915 (X3)).
WAITS_NOTE = (
    "waits: it classes no file of the project yet; the catch-all "
    "init wrote stands until one exists"
)


def _sentence(kind: str, key: str = "[paths].source") -> str:
    from vsdd.config import paths_sentence

    return paths_sentence(key, kind)


_KIND_OF = (
    ("/tally/**", "an absolute path"),
    ("\\tally\\**", "an absolute path"),
    ("//srv/share/**", "an absolute path"),
    ("~/notes/**", "a path that begins with a tilde"),
    ("~amy/notes/**", "a path that begins with a tilde"),
    ("C:/tally/**", "a drive letter"),
    ("C:\\tally\\**", "a drive letter"),
    ("C:x", "a drive letter"),
    ("1:x", "a drive letter"),
    ("", "an empty value"),
    ("   ", "an empty value"),
    (" /x/**", "a value led by a blank"),
    ("\t/x/**", "a value led by a blank"),
    ("$HOME/**", "a variable"),
    ("${HOME}/**", "a variable"),
    ("$PWD/tally/**", "a variable"),
    ("{~,x}/tally/**", "a tilde"),
    ("*~/tally/**", "a tilde"),
    ("**/~/tally/**", "a tilde"),
    ("file:///srv/tally/**", "a scheme"),
    ("../**", "a path that climbs out of the project"),
    ("../sub/tally/**", "a path that climbs out of the project"),
    ("./../tally/**", "a path that climbs out of the project"),
)


# ------------------------------------------------- the loader's [paths] seat ---


@pytest.mark.parametrize("value,kind", _KIND_OF)
def test_the_loader_refuses_each_non_project_relative_kind_top_level(
    tmp_path, value, kind
):
    """ORCH-847, the ruling's way (x), and ORCH-915 (i): each kind of
    ``[paths]`` value that is no glob relative to the project's root refuses
    the file whole at the load. The sentence names the key, the value's kind
    and the remedy; never the value as typed."""
    from vsdd.config import ConfigError, load

    path = tmp_path / "factory.toml"
    path.write_text(
        f"schema = 1\n[paths]\nsource = ['tally/**', '{value}']\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigError) as refuse:
        load(path)
    message = str(refuse.value)
    assert message == _sentence(kind), message
    assert "[paths].source" in message
    assert "globs relative to the project's root" in message
    if value.strip():
        assert value not in message, message


def test_the_loader_refuses_the_absolute_in_a_member_entry(tmp_path):
    """ORCH-847 at the override: a ``[[repo]]`` entry's ``[paths]`` value is
    refused by the same sentence, the entry named, the value not."""
    from vsdd.config import ConfigError, load

    path = tmp_path / "factory.toml"
    path.write_text(
        "schema = 1\nproject = { layout = 'hub' }\n"
        "[[repo]]\nname = 'api'\npath = 'api'\nurl = 'u'\n"
        "[repo.paths]\nsource = ['~/tally/**']\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigError) as refuse:
        load(path)
    assert str(refuse.value) == _sentence(
        "a path that begins with a tilde", "[[repo]] api: [paths].source"
    ), refuse


@pytest.mark.parametrize(
    "value",
    ("tally/**", "**", "**/*", "./tally/**", "././tally/**",
     "xy:z", "ta\\lly/**", "ta:lle/**", "docs/*.md"),
)
def test_the_loader_takes_the_relative_controls(tmp_path, value):
    """The bound: no relative glob is refused. A name whose first letter is
    followed by letters and then a colon (``xy:z``) is taken — only the
    colon as the SECOND character is the drive letter's form. A backslash
    after the first character is taken: the predicate does not judge it
    (pinned, as the ruling asks). A leading ``./`` loads read away to the
    plain form (ORCH-915 (ii))."""
    from vsdd.config import load

    path = tmp_path / "factory.toml"
    path.write_text(
        f"schema = 1\n[paths]\nsource = ['{value}']\n",
        encoding="utf-8",
    )
    config = load(path)
    wanted = value
    while wanted.startswith("./"):
        wanted = wanted[2:]
    assert config.get("paths", "source") == [wanted], value


def test_the_loader_reads_the_dot_slash_away_in_a_member_entry_too(tmp_path):
    """ORCH-915 (ii): the plain form is what every reader of the loaded
    ``[paths]`` sees — a member's override included."""
    from tests.unit._repo import set_keys
    from vsdd.config import load

    root = make_project(tmp_path)
    factory = root / ".factory" / "factory.toml"
    set_keys(root, "project", layout="hub")
    set_keys(root, "paths", source=["./x/**"])
    text = factory.read_text(encoding="utf-8")
    text += ("[[repo]]\nname = 'api'\npath = 'api'\nurl = 'u'\n"
             "[repo.paths]\nharness = ['././h/**']\n")
    factory.write_text(text, encoding="utf-8")
    config = load(factory)
    assert config.get("paths", "source") == ["x/**"], config.data.get("paths")
    member = config.data["repo"][0]
    assert member["paths"]["harness"] == ["h/**"], member


# ----------------------------------------------------- the one predicate ---


@pytest.mark.parametrize("value,kind", _KIND_OF)
def test_the_one_predicate_answers_the_kind(value, kind):
    """The one widened predicate in ``config.py`` answers the kind; both
    seats read it and there is no second one (ORCH-915 (i))."""
    from vsdd.config import path_class_fault

    assert path_class_fault(value) == kind, value


def test_the_predicate_leaves_the_shapes_of_other_checks():
    """A non-string is no fault of the predicate's (the shape is another
    check's), and the relative glob is faultless."""
    from vsdd.config import path_class_fault

    assert path_class_fault(None) == ""
    assert path_class_fault(5) == ""
    assert path_class_fault("tally/**") == ""


def test_the_file_check_widens_with_the_one_predicate():
    """The toolchain file's own check reads the same widened predicate: a
    value of each new kind refuses the file, the sentence of one shape at
    both seats."""
    from vsdd.state.toolchain import file_refusal

    for value, kind in (
        ("$HOME/**", "a variable"),
        ("   ", "an empty value"),
        ("../**", "a path that climbs out of the project"),
        ("file:///x/**", "a scheme"),
        ("~/notes/**", "a path that begins with a tilde"),
    ):
        body = COMMANDS_ONLY + f"\n[paths]\nsource = ['{value}']\n"
        answer = file_refusal(body)
        assert answer == _sentence(kind), (value, answer)
    for value in ("tally/**", "**", "./tally/**"):
        body = COMMANDS_ONLY + f"\n[paths]\nsource = ['{value}']\n"
        assert file_refusal(body) == "", (value, file_refusal(body))


# -------------------------------------------- the application's hold-back ---


def test_the_application_holds_the_source_line_back(tmp_path):
    """ORCH-915 (iii), the greenfield world whole: applied before a file of
    the class exists, the plan's source line waits, the catch-all init
    wrote stands and both callers denied source are still refused; a file
    written where the glob does not say keeps the wait; a file where the
    glob says is picked up by the next application, and the plan then
    reads current. A plan that only waits reads current, never pending."""
    from tests.unit._repo import set_keys
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = sup.make(tmp_path / "green")
    # init's catch-all world (sup.make's detection wrote a real class)
    set_keys(root, "paths", source=["**"])
    (root / "README.md").write_text("# r\n", encoding="utf-8")
    _write_toolchain(root, '[paths]\nsource = ["tally/**"]\n')
    spp.approve_spec(root, standing=True)

    plan = toolchain_plan(root)
    assert plan["state"] == "current", plan
    assert plan.get("waited") == [PLACEHOLDER_NOTE], plan
    applied = toolchain_apply(root)
    assert applied["state"] == "current", applied
    assert _source(root) == ["**"], "the catch-all must stand"

    # a file where the glob does not say: the wait holds
    (root / "lib").mkdir()
    (root / "lib" / "core.py").write_text("X = 1\n", encoding="utf-8")
    again = toolchain_plan(root)
    assert again["state"] == "current", again
    assert _source(root) == ["**"], _source(root)

    # a file where the glob says: the next survey's application sets the
    # class
    (root / "tally").mkdir()
    (root / "tally" / "stats.py").write_text("X = 1\n", encoding="utf-8")
    due = toolchain_plan(root)
    assert due["state"] == "pending", due
    assert "waited" not in due, due
    done = toolchain_apply(root)
    assert done["state"] == "applied", done
    assert _source(root) == ["tally/**"], done
    final = toolchain_plan(root)
    assert final["state"] == "current", final

    # the wall: the class's file refused, a file outside it read — never
    # wider than the ruling
    for agent in (EVALUATOR, SCENARIO):
        kept = _fire(root, agent, f"cat {root}/tally/stats.py")
        assert kept["exit"] != 0, (agent, kept)
        stranger = _fire(root, agent, f"cat {root}/lib/core.py")
        assert stranger["exit"] == 0, (agent, stranger)


def test_the_hold_back_asks_the_precedence(tmp_path):
    """The ruling's ask: the class is asked as the judgment reads it — the
    planned ``[paths]`` as a whole, with the precedence of ``[_product]``.
    A source glob whose files a class of higher precedence claims classes
    no file: the line waits (a source glob that matches test files alone)."""
    from tests.unit._repo import set_keys
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = sup.make(tmp_path / "precedence")
    set_keys(root, "paths", source=["**"])
    (root / "tests").mkdir(exist_ok=True)
    (root / "tests" / "test_a.py").write_text("X = 1\n", encoding="utf-8")
    _write_toolchain(
        root,
        '[paths]\ntests = ["tests/**"]\nsource = ["tests/**"]\n')
    spp.approve_spec(root, standing=True)

    config_path = root / ".factory" / "factory.toml"
    plan = toolchain_plan(root)
    assert all(row.get("key") != "source" for row in plan["lines"]), plan
    assert plan.get("waited"), plan
    applied = toolchain_apply(root)
    # a plan that only waits reads current: nothing is applied
    assert applied["state"] in ("applied", "current"), applied
    answer = tomllib.loads(config_path.read_text(encoding="utf-8"))
    assert (answer.get("paths") or {}).get("source") == ["**"], answer
    assert (answer.get("paths") or {}).get("tests") == ["tests/**"], answer


def test_the_dot_catch_all_is_replaced_in_place(tmp_path):
    """ORCH-915 (ii), the ruling's added play: the application's write in
    place over a catch-all that a person spelled ``./**`` — after it the
    file holds the new source line once and the old line is gone, through
    the real commands."""
    from tests.unit._repo import set_keys
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = sup.make(tmp_path / "dotc")
    (root / "tally").mkdir()
    (root / "tally" / "stats.py").write_text("X = 1\n", encoding="utf-8")
    set_keys(root, "paths", source=["./**"])
    _write_toolchain(root, '[paths]\nsource = ["./tally/**"]\n')
    spp.approve_spec(root, standing=True)
    plan = toolchain_plan(root)
    rows = [(row["value"], row.get("note"))
            for row in plan["lines"] if row.get("key") == "source"]
    # the file's own leading ./ is read away: the planned value is the
    # plain form the loader itself would read (ORCH-915 (ii))
    assert rows == [(["tally/**"], "replaces the catch-all init wrote")], plan
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    text = (root / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert text.count('source = ["tally/**"]') == 1, text
    assert "./**" not in text, text


# ---------------------------------------------- the real bin/vsdd, the wall ---


def test_status_doctor_and_config_set_with_an_absolute_value(tmp_path):
    """The measure the ruling names, through the real ``bin/vsdd``: with a
    person-typed absolute ``[paths].source`` the file does not load, and
    ``config set paths.source`` with an absolute value is refused with the
    same sentence — the command judges its result through the loader, so
    the loader's refusal is the command's. The wall never fails open: the
    hook's answer once the configuration does not load is the closed
    ``read-walls/config_invalid`` for a caller denied source."""
    from tests.hooks import runner_helpers
    from tests.hooks.test_runner import base_env
    from tests.unit._repo import set_keys

    root = make_project(tmp_path / "ready")
    (root / "tally").mkdir()
    (root / "tally" / "stats.py").write_text("X = 1\n", encoding="utf-8")
    absolute = f"{root}/tally/**"
    set_keys(root, "paths", source=[absolute])

    env = git_env()
    env["HOME"] = str(tmp_path / "home")
    Path(env["HOME"]).mkdir(exist_ok=True)

    def run(*args):
        # config set is person-only (decision 2): a terminal's standard
        # input is part of that, so the call runs under a pty
        argv = [str(LAUNCHER), "-C", str(root), *args]
        if args and args[0] == "config":
            return subprocess.run(
                ["script", "-qec", " ".join(shlex.quote(a) for a in argv),
                 "/dev/null"],
                capture_output=True, text=True, env=env,
            )
        return subprocess.run(argv, capture_output=True, text=True, env=env)

    status = run("status")
    assert status.returncode == 0, (status.stdout, status.stderr)
    run("doctor")

    # the command's own seat: the value is judged through the loader (a
    # list-kind key takes one TOML value: the person writes the list)
    setter = run("config", "set", "paths.source", json.dumps([absolute]))
    assert setter.returncode == 2, (setter.stdout, setter.stderr)
    text = setter.stdout + setter.stderr
    assert "[paths].source holds an absolute path" in text, text
    assert "a path class holds globs relative to the project's root" in text, text
    assert absolute not in text, text

    # the control: a relative glob is set as on the base
    setter = run("config", "set", "paths.source", '["tally/**"]')
    assert setter.returncode == 0, (setter.stdout, setter.stderr)

    # the hook once the configuration does not load: the wall fails closed
    factory = root / ".factory" / "factory.toml"
    factory.write_text(
        factory.read_text(encoding="utf-8") + "\n[paths\noops = (\n",
        encoding="utf-8",
    )
    payload = {
        "hook_event_name": "PreToolUse", "tool_name": "Bash",
        "tool_input": {"command": f"cat {root}/tally/stats.py"},
        "agent_type": EVALUATOR, "agent_id": "agent-71",
        "permission_mode": "default", "session_id": "sess_r71",
        "cwd": str(root),
    }
    hook_env = base_env(root)
    hook_env["HOME"] = str(tmp_path / "home")
    hook_env.setdefault("CLAUDE_PLUGIN_ROOT", str(runner_helpers.PLUGIN))
    code, _out, err = runner_helpers.run_hook(payload, "gate", env=hook_env)
    first = (err.strip().split("\n") or [""])[0]
    assert code != 0, (code, first)
    assert "read-walls/config_invalid" in first, first


def test_the_named_limit_stands_said(tmp_path):
    """The named limit of the ruling, in its words: a well-formed
    ``[paths].source`` that classes no file of the project opens the source
    wall of the two callers where no application passes — a value a person
    typed into their own ``factory.toml``. It is said on the page
    (rewrite/spec/config/paths.md is read through ``design_path``); this
    pin measures it: the person's ``nothing/**`` loads, and the wall of the
    two callers is open for it until the judgment's own rule is built
    (ORCH-915 (X4), a round of its own)."""
    from tests.design import design_path
    from tests.unit._repo import set_keys
    from vsdd.config import load

    page = design_path("config/paths.md").read_text(encoding="utf-8")
    assert "classes no file" in page, page

    root = sup.make(tmp_path / "limit")
    (root / "tally").mkdir()
    (root / "tally" / "stats.py").write_text("X = 1\n", encoding="utf-8")
    set_keys(root, "paths", source=["nothing/**"])
    load(root / ".factory" / "factory.toml")
    for agent in (EVALUATOR, SCENARIO):
        opened = _fire(root, agent, f"cat {root}/tally/stats.py")
        assert opened["exit"] == 0, (agent, opened)


# ------------------------- the packets say that the line waits (the confirm) ---


def test_the_greenfield_spec_close_packet_prints_the_waits_line(
        tmp_path, monkeypatch):
    """ORCH-915 (X3), the confirm's finding (a): in the greenfield world the
    application holds the source line back and the spec close's packet —
    the thing a person approves by — says so, the planned row with its
    waits note. OLD: the held-back row vanished, the plan read current and
    the frame printed 'the toolchain file sets nothing that is unset'. The
    plan holds the line back still, while the packet's reading
    (:func:`vsdd.state.toolchain.planned_lines`) carries the row; a plan
    that only waits reads current, pinned in
    test_the_application_holds_the_source_line_back."""
    from tests.unit._repo import set_keys
    from vsdd.state.toolchain import planned_lines, toolchain_plan

    def ready(root):
        set_keys(root, "paths", source=["**"])

    root, data = _spec_close(
        tmp_path, monkeypatch,
        toolchain=COMMANDS_ONLY + '\n[paths]\nsource = ["tally/**"]\n',
        ready=ready)
    assert data["ok"] is True, data
    assert data["status"] == "needs_human", data
    packet = (root / ".factory" / "cycles" / spp.CYCLE / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    assert f"- [paths] source = ['tally/**'] ({WAITS_NOTE})" in packet, packet
    assert "the toolchain file sets nothing that is unset" not in packet, (
        packet)

    # the plan still holds the line back (a plan that only waits reads
    # current — pinned in test_the_application_holds_the_source_line_back),
    # while the packet's reading carries the row
    from vsdd.state.decisions import settle_decision

    settle_decision(root, f"spec@{spp.CYCLE}", "approve", [], "",
                    spp.SESSION_ID)
    plan = toolchain_plan(root)
    assert all(row.get("key") != "source" for row in plan["lines"]), (
        plan["lines"])
    assert plan.get("waited") == [PLACEHOLDER_NOTE], plan
    reading = planned_lines(root)
    assert reading["state"] == "pending", reading
    assert [(row["value"], row.get("note"))
            for row in reading["lines"]
            if row.get("key") == "source"] == [
        (["tally/**"], WAITS_NOTE)], reading["lines"]


def test_the_ingest_packet_prints_the_waits_line(tmp_path):
    """ORCH-915 (X3), the confirm's finding (a) at the ingest frame: in the
    greenfield world the recovered source line waits and the packet a
    person approves by prints it with its waits note. OLD: the row
    vanished and the commands' lines stood alone."""
    _root, _run_id, lines = _ingest_world(
        tmp_path, source=["**"], plants=(),
        body='[paths]\nsource = ["tally/**"]\n')
    assert lines == [
        f"- [paths] source = ['tally/**'] ({WAITS_NOTE})",
    ], lines


# --------------------- the hold-back's walk (the confirm's C1-1, a major) ---


@pytest.mark.parametrize("target", ("app.py", "src/main.py",
                                    "tally/stats.py"))
def test_the_literal_stem_file_is_judged(tmp_path, target):
    """co-final-product-71-C1-1 (1): a glob with no wildcard part is its
    own literal stem — when that names an existing file, the file is judged
    (the regex pre-filter, then the class under the planned table) and the
    class is planned and applied, as on the base. OLD: the walk skipped the
    file with ``if not start.is_dir()``, so a class that classes an
    existing file was held back for ever while the waited line said it
    classes no file yet."""
    from tests.unit._repo import set_keys
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = sup.make(tmp_path / target.replace("/", "_"))
    set_keys(root, "paths", source=["**"])
    plant = root / target
    plant.parent.mkdir(parents=True, exist_ok=True)
    plant.write_text("X = 1\n", encoding="utf-8")
    _write_toolchain(root, f'[paths]\nsource = ["{target}"]\n')
    spp.approve_spec(root, standing=True)

    plan = toolchain_plan(root)
    rows = [(row["value"], row.get("note"))
            for row in plan["lines"] if row.get("key") == "source"]
    assert rows == [([target], "replaces the catch-all init wrote")], plan
    assert not plan.get("waited"), plan
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    assert _source(root) == [target], _source(root)


def test_an_unreadable_folder_is_skipped_not_refused(tmp_path):
    """co-final-product-71-C1-1 (2): a folder under the stem that cannot be
    read is skipped — the class waits, the plan reads current with the
    waited line, nothing is refused, and no path of the machine rides into
    the answer. OLD: the OSError rose out of the walk and plan and apply
    answered 'refused' with ``[Errno 13] Permission denied: <the project's
    path>``."""
    import os
    import stat

    from tests.unit._repo import set_keys
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    if hasattr(os, "geteuid") and os.geteuid() == 0:
        pytest.skip("an unreadable folder cannot be arranged as root")

    root = sup.make(tmp_path / "locked")
    set_keys(root, "paths", source=["**"])
    (root / "README.md").write_text("# r\n", encoding="utf-8")
    (root / "tally").mkdir()
    locked = root / "tally" / "locked"
    locked.mkdir()
    locked.chmod(0)
    _write_toolchain(root, '[paths]\nsource = ["tally/**"]\n')
    spp.approve_spec(root, standing=True)
    try:
        plan = toolchain_plan(root)
        assert plan["state"] == "current", plan
        assert plan.get("waited") == [PLACEHOLDER_NOTE], plan
        assert "Errno" not in plan["error"], plan
        assert str(root) not in plan["error"], plan
        applied = toolchain_apply(root)
        assert applied["state"] == "current", applied
        assert _source(root) == ["**"], _source(root)
    finally:
        locked.chmod(stat.S_IRWXU)


def test_the_dot_slash_is_read_away_in_a_member_row_too(tmp_path):
    """co-final-product-71-C1-2 (1): the toolchain file's own ``./``
    reading (``_read_dot_slash_of_given``) reaches a ``[[repo]]`` entry's
    ``[paths]`` — the plan's member row carries the plain form, so a hub
    file spelled ``./x/**`` applies ``x/**``. OLD: the member branch of the
    reading had no test, and taken out both suites stayed green."""
    from tests.unit._repo import set_keys
    from vsdd.state.toolchain import toolchain_plan

    root = make_project(tmp_path)
    set_keys(root, "project", layout="hub")
    factory = root / ".factory" / "factory.toml"
    factory.write_text(
        factory.read_text(encoding="utf-8")
        + '[[repo]]\nname = "api"\npath = "api"\nurl = "u"\n',
        encoding="utf-8",
    )
    _write_toolchain(
        root,
        COMMANDS_ONLY + '\n[[repo]]\nname = "api"\n[repo.paths]\n'
        'source = ["./x/**"]\n')
    spp.approve_spec(root, standing=True)

    plan = toolchain_plan(root)
    members = [(row["table"], row["key"], row["value"])
               for row in plan["lines"] if row.get("repo") == "api"]
    assert members == [("paths", "source", ["x/**"])], plan["lines"]
