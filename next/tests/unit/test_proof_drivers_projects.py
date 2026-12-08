"""The recipe tests (plan 7, ``pj``): each recipe builds its shape (RD
3.2), the refusals of 5.1 answer before anything is made, the loader ties
of 4.2 hold, and the import's dry run plans the legacy state.

``pj::hub`` holds the hub commands as they stand, against their pages:
``repos scan --list`` answers the person's list and the plain form the
edge by path (commands/repos-scan.md), ``init --hub --member
<name>=<path>`` takes each member (commands/init.md), and the
``delivery.mode`` row the brown-hub script types reads back from the
hub's own configuration (config/repo.md). Nothing skips: the
hub commands stand on every tree from hub-run below.
"""

from __future__ import annotations

import json
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.e2e.fixtures.load import E2E as LOAD_E2E
from tests.e2e.proofs import projects as PJ
from tests.e2e.proofs import script as SC

# widen-proof-drivers-r2-C2-2: the PATH stand-ins around every test here
from tests.unit.proof_drivers_world import claude_stand_ins_on_path  # noqa: F401

RECIPES = PJ.RECIPES

#: a finding line as the sample's tools print it: ``path:line: message``
FINDING_LINE = re.compile(r"^\S+:\d+: ")


def test_each_recipe_builds_its_shape(tmp_path):
    for name in ("empty", "brownfield", "no-tests", "legacy-tally"):
        run_dir = tmp_path / name
        run_dir.mkdir()
        summary = PJ.build(name, run_dir)
        assert summary["recipe"] == name
        assert summary["directory"] == str(run_dir / "project")
        assert summary["slug"] == PJ._slug(run_dir / "project")
        assert Path(summary["double"]).is_dir()
        base = summary["base"]
        assert base and all(len(sha) == 40 for sha in base.values())
        if name == "empty":
            assert summary["remote"] == ""  # D5: the empty recipe has none
            assert (run_dir / "project" / "notes" / "tally.md").is_file()
            brief = (LOAD_E2E / "briefs" / "tally.md").read_text(encoding="utf-8")
            assert (run_dir / "project" / "notes" / "tally.md").read_text(
                encoding="utf-8") == brief
        else:
            assert summary["remote"] == PJ.REMOTE_ADDRESS
            assert (run_dir / "origin.git").is_dir()
            # the tie of 4.2 (WR-22): what the loader's own remote step
            # leaves in git's configuration, PJ.add_remote leaves too
            built = Path(summary["directory"])
            instead = subprocess.run(
                ["git", "config", "--get",
                 f"url.{run_dir / 'origin.git'}.insteadOf"],
                cwd=built, capture_output=True, text=True,
            )
            assert instead.returncode == 0, instead.stderr
            assert instead.stdout.strip() == PJ.REMOTE_ADDRESS
            origin_url = subprocess.run(
                ["git", "config", "--get", "remote.origin.url"],
                cwd=built, capture_output=True, text=True,
            )
            assert origin_url.stdout.strip() == PJ.REMOTE_ADDRESS
            state = json.loads((run_dir / "gh-double" / "state.json").read_text())
            assert state["repo"] == str(run_dir / "origin.git")


def test_the_laid_brief_names_the_machines_tools(tmp_path):
    """ORCH-463: the brief's Constraints, read in the project the recipe
    ``empty`` lays, tells the architect which tools the machine holds --
    Python and uv only, tests pytest brought by uv writing a JUnit report
    under ``build/``, and no linter, no format check, no build step and no
    coverage command this cycle."""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    PJ.build("empty", run_dir)
    laid = (run_dir / "project" / "notes" / "tally.md").read_text(
        encoding="utf-8")
    constraints = laid.split("## Constraints", 1)[1].split("## Notes", 1)[0]
    # one line, so each sentence reads whole however the brief wraps it
    constraints = " ".join(constraints.split())
    # the machine and the one way tests run, as the architect has a ground
    # for commands that run on it -- the sentence whole, not a word of it
    assert ("has Python and uv installed and nothing else: no pytest, "
            "no linter, no build tool.") in constraints
    assert "uv run --no-project --with pytest" in constraints
    assert "JUnit" in constraints and "`build/`" in constraints
    # what this cycle holds no command for: the sentence whole, so a word
    # turned (a linter, a build step) is the break it is (r3-C1-1)
    assert ("This cycle has no linter, no format check, no build step and "
            "no coverage command.") in constraints


def test_brownfield_shape(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    PJ.build("brownfield", run_dir)
    project = run_dir / "project"
    assert (project / "tally" / "spread.py").is_file()
    assert (project / "tally" / "units.py").is_file()
    assert (project / "tools" / "junit_runner.py").is_file()
    assert (project / ".github" / "workflows" / "ci.yml").is_file()
    # the audit source is NOT laid by [files]; the commit act lays it
    assert not (project / "tally" / "audit.py").exists()
    assert (PJ.RECIPES["brownfield"] / "audit.txt").is_file()
    done = subprocess.run(
        ["uv", "run", "--no-project", "python", "tools/lint_sarif.py"],
        cwd=project, capture_output=True, text=True,
    )
    assert done.returncode == 1  # one known finding
    from vsdd.gates.baseline import read_sarif

    findings = read_sarif(project / "build" / "lint.sarif", project)
    assert len(findings) == 1
    first = findings[0]
    path = getattr(first, "path", "") or first.get("path", "")
    assert str(path).endswith("tally/units.py")


@pytest.mark.parametrize("name", ["brownfield", "no-tests"])
def test_the_recipe_sentence_matches_the_samples_commands(name, tmp_path):
    """ORCH-492: the recipe's head sentence says what the sample's own
    commands find on the laid project, so a laid sample can answer as the
    recipe reads. The two commands are read from the laid README (never a
    command of this test's own spelling) and run with the laid project as
    their working directory: the format check exits 0 and names nothing,
    and the lint reports exactly the one known failure the recipe names.
    The commands are judged before the recipe's sentence, so a fixture
    defect shows as the command's own failure."""
    run_dir = tmp_path / name
    run_dir.mkdir()
    PJ.build(name, run_dir)
    project = run_dir / "project"
    commands = {}
    for line in (project / "README.md").read_text(encoding="utf-8").splitlines():
        spoken = line.split("#", 1)[0].strip()
        if spoken.startswith("uv run ") and "tools/lint.py" in spoken:
            commands["format" if spoken.endswith("--format") else "lint"] = spoken
    assert set(commands) == {"lint", "format"}, sorted(commands)

    checked = subprocess.run(shlex.split(commands["format"]), cwd=project,
                             capture_output=True, text=True)
    assert checked.returncode == 0, checked.stdout + checked.stderr
    named = [line for line in checked.stdout.splitlines()
             if FINDING_LINE.match(line)]
    assert not named, checked.stdout

    linted = subprocess.run(shlex.split(commands["lint"]), cwd=project,
                            capture_output=True, text=True)
    assert linted.returncode == 1, linted.stdout + linted.stderr
    found = [line for line in linted.stdout.splitlines()
             if FINDING_LINE.match(line)]
    assert found == ["tally/units.py:3: unused import: os"], linted.stdout

    head = " ".join(
        line.strip().lstrip("#").strip()
        for line in (PJ.RECIPES[name] / "recipe.toml")
        .read_text(encoding="utf-8").splitlines()
        if line.startswith("#"))
    assert "one known lint failure" in head, head
    assert "format check" in head and "finds none" in head, head


def test_detection_leaves_the_sample_commands_unset(tmp_path):
    """(the launch, item 3): `init`'s detection lists every `commands.*` key
    as undetected on `brownfield`, and an `ingest` recovers them -- through
    `detection.detect_values`, as `init` calls it."""
    from vsdd.state.detection import detect_values

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    PJ.build("brownfield", run_dir)
    detected, undetected = detect_values(run_dir / "project")
    # detect_values answers dotted keys (WR-16): the test turns red when
    # detection learns the sample's commands.
    assert "commands.test" not in detected
    assert "commands.test_report" not in detected
    assert "commands.test" in undetected
    assert "commands.test_report" in undetected


def test_pl_lacks_after_init(tmp_path):
    """What `PL.lacks` answers on each recipe after the real `init --fresh`
    (the launch, item 3's closing question, answered here and in the
    builder's return)."""
    from io import StringIO

    from vsdd.cli import dispatch
    from vsdd.config import load as config_load
    from vsdd.gates.planlib import lacks

    answers = {}
    for name in ("brownfield", "no-tests"):
        run_dir = tmp_path / name
        run_dir.mkdir()
        PJ.build(name, run_dir)
        project = run_dir / "project"
        code = dispatch.main(["-C", str(project), "init", "--fresh"],
                             stdout=StringIO(), stderr=StringIO(), stdin_tty=True,
                             environ={"HOME": str(run_dir)})
        assert code == 0
        config = config_load(project / ".factory" / "factory.toml")
        answers[name] = lacks(project, config)
    assert answers["brownfield"] == ["harness"]
    assert answers["no-tests"] == ["harness", "ci"]


def test_no_tests_recipe_has_no_test_command(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    PJ.build("no-tests", run_dir)
    project = run_dir / "project"
    assert not (project / "tests").exists()
    assert not (project / ".github").exists()
    assert (project / "tools" / "lint_sarif.py").is_file()


def test_legacy_tally_state_branch(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    PJ.build("legacy-tally", run_dir)
    project = run_dir / "project"
    mounted = project / ".factory"
    assert mounted.is_dir()
    assert (mounted / "STATE.md").is_file()
    assert (mounted / "specs" / "behavioral-contracts" / "1.03" /
            "BC-1.03.001.md").is_file()
    done = subprocess.run(
        ["git", "rev-parse", "refs/heads/factory-artifacts"],
        cwd=project, capture_output=True, text=True,
    )
    assert done.returncode == 0
    parents = subprocess.run(
        ["git", "rev-list", "--count", "refs/heads/factory-artifacts"],
        cwd=project, capture_output=True, text=True,
    )
    assert parents.stdout.strip() == "1"  # one parentless commit


def test_hub_members(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    summary = PJ.build("hub", run_dir)
    assert summary["remote"] == ""  # PD-3: the double is seeded on no repository
    names = [member["name"] for member in summary["members"]]
    assert names == ["api", "web"]
    project = run_dir / "project"
    assert (project / "repos" / "api" / "tally" / "summary.py").is_file()
    assert (project / "repos" / "web" / "report" / "render.py").is_file()
    assert not (project / "repos" / "web" / "tally").exists()
    web = project / "repos" / "web" / "pyproject.toml"
    assert 'dependencies = ["tally"]' in web.read_text(encoding="utf-8")
    excluded = (project / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    assert "repos/" in excluded
    seeded = json.loads((run_dir / "gh-double" / "state.json").read_text())
    assert seeded["repo"] == ""


def test_a_recipe_builds_under_a_space_and_an_accent(tmp_path):
    run_dir = tmp_path / "a space é"
    run_dir.mkdir()
    summary = PJ.build("brownfield", run_dir)
    assert Path(summary["directory"]).is_dir()


# --------------------------------------------------------------------------
# Refusals (5.1): exit 2, nothing made


def _copied_recipe(tmp_path, monkeypatch, name="brownfield"):
    """A scratch copy of a shipped recipe (WR-15): the shipped
    ``recipe.toml`` is never edited in place -- a kill mid-test would leave
    it corrupt, and parallel builds read the edited file."""
    copy = tmp_path / "recipe-copy" / name
    copy.mkdir(parents=True)
    for source in PJ.RECIPES[name].iterdir():
        shutil.copyfile(source, copy / source.name)
    monkeypatch.setitem(PJ.RECIPES, name, copy)
    return copy


def test_refused_unknown_recipe_and_keys(tmp_path, monkeypatch):
    with pytest.raises(PJ.Refused):
        PJ.build("nowhere", tmp_path)
    bad = _copied_recipe(tmp_path, monkeypatch) / "recipe.toml"
    original = bad.read_text(encoding="utf-8")
    bad.write_text('wat = 1\n' + original, encoding="utf-8")
    try:
        run_dir = tmp_path / "run"
        run_dir.mkdir()
        with pytest.raises(PJ.Refused) as raised:
            PJ.build("brownfield", run_dir)
        assert "unknown key" in str(raised.value)
        assert not (run_dir / "project").exists()
    finally:
        bad.write_text(original, encoding="utf-8")


def test_refused_destinations_and_sources(tmp_path, monkeypatch):
    destination = _copied_recipe(tmp_path, monkeypatch) / "recipe.toml"
    original = destination.read_text(encoding="utf-8")
    cases = {
        "absolute": '"[files.x"] = "spread.txt"'.replace("[files.x", "/abs/x"),
        "dots": '"../x.py" = "spread.txt"',
        "factory": '".factory/x.py" = "spread.txt"',
        "git": '".git/x.py" = "spread.txt"',
        "nosource": '"tally/other.py" = "no-such.txt"',
    }
    for key, line in cases.items():
        destination.write_text(original + f"\n{line}\n", encoding="utf-8")
        run_dir = tmp_path / key
        run_dir.mkdir()
        with pytest.raises(PJ.Refused):
            PJ.build("brownfield", run_dir)
        assert not (run_dir / "project").exists()
    destination.write_text(original, encoding="utf-8")


def test_directory_problem_and_the_loader_tie(tmp_path):
    """4.2's first tie: what `PJ.directory_problem` names, `LD.main` answers
    exit 2 for."""
    held = tmp_path / "held"
    held.mkdir()
    (held / "file.txt").write_text("x", encoding="utf-8")
    problem = PJ.directory_problem(held)
    assert problem and "not empty" in problem
    output = tmp_path / "out.txt"
    done = subprocess.run(
        [sys.executable, "-B", str(LOAD_E2E / "fixtures" / "load.py"),
         "story-ready", str(held), "--local"],
        capture_output=True, text=True,
    )
    assert done.returncode == 2, done.stderr
    assert "not empty" in done.stderr
    _ = output


def test_the_loader_refuses_a_recipe(tmp_path):
    """`pj::ties`: a recipe holds no `overlay.toml`, so the loader refuses
    it by its own rule -- exit 2, nothing made."""
    run_dir = tmp_path / "project"
    done = subprocess.run(
        [sys.executable, "-B", str(LOAD_E2E / "fixtures" / "load.py"),
         str(PJ.RECIPES["brownfield"]), str(run_dir), "--local"],
        capture_output=True, text=True,
    )
    assert done.returncode == 2
    assert "overlay.toml" in done.stderr
    assert not run_dir.exists()


def test_failed_build_leaves_the_directory(tmp_path, monkeypatch):
    """A build step that fails is `PJ.Failed` (3.4): exit 1, and the
    directory is left for the person to read. A recipe whose base already
    carries `.factory` and that lays its own `[state]` makes the state step
    fail for real."""
    copy = tmp_path / "recipe-copy" / "failing"
    copy.mkdir(parents=True)
    (copy / "state.txt").write_text("STATE.md\n", encoding="utf-8")
    (copy / "recipe.toml").write_text(
        'base = "legacy-tally"\n\n[state]\n"extra.md" = "state.txt"\n',
        encoding="utf-8")
    monkeypatch.setitem(PJ.RECIPES, "failing", copy)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    with pytest.raises(PJ.Failed) as raised:
        PJ.build("failing", run_dir)
    assert raised.value.step == "state"
    assert (run_dir / "project").is_dir(), "the directory is left (3.4)"
    assert (run_dir / "project" / ".factory").is_dir()


def test_remove_precedes_files(tmp_path, monkeypatch):
    """A recipe's `remove` runs before `[files]` is laid: a file a recipe
    lays where the base holds one stands (RD 3.2's order)."""
    source = tmp_path / "src"
    source.mkdir()
    (source / "hello.txt").write_text("hello", encoding="utf-8")
    (source / "recipe.toml").write_text(
        'base = ""\nremove = ["README.md"]\n\n[files]\n"README.md" = "hello.txt"\n',
        encoding="utf-8")
    monkeypatch.setitem(PJ.RECIPES, "temp", source)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    PJ.build("temp", run_dir)
    assert (run_dir / "project" / "README.md").read_text(
        encoding="utf-8") == "hello"


# --------------------------------------------------------------------------
# The import's dry run (pj::import_dry_run) and the hub's commands


def _run_import(project: Path, *args: str):
    from vsdd.cli import dispatch
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(project), "import", *args, "--json"],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ={"HOME": str(project.parent)})
    data = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, data, err.getvalue()


def _run_validate(project: Path, home: Path) -> tuple[int, dict, str]:
    """``vsdd validate --json``, dispatched in process exactly as
    ``_run_import`` dispatches the import."""
    from vsdd.cli import dispatch
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(project), "validate", "--json"],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ={"HOME": str(home)})
    data = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, data, err.getvalue()


def test_import_dry_run_plans_the_legacy_state(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    PJ.build("legacy-tally", run_dir)
    code, planned, err = _run_import(run_dir / "project", "--dry-run")
    assert code == 0, err
    assert planned["state"] == "planned"
    assert planned["counts"]["requests"] == 1
    assert planned["counts"]["nonconforming"] == 0
    assert planned["dry_run"] is True


def test_import_the_real_command_imports(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    PJ.build("legacy-tally", run_dir)
    code, imported, err = _run_import(run_dir / "project", "--auto-allow", "extended")
    assert code == 0, err
    assert imported["state"] != "planned"
    # ORCH-455 (a): the fixture is level with the old layout the importer's
    # rules read, so the import leaves a whole state -- `vsdd validate`
    # answers ok on it -- and the report passes no file over beyond
    # STATE.md, whose digest the page keeps for the person.
    checked, verdict, v_err = _run_validate(run_dir / "project", run_dir)
    assert checked == 0, (v_err, json.dumps(verdict, indent=1))
    assert imported["not_imported"] == ["STATE.md"], imported["not_imported"]


def _brown_hub_terminal_words() -> list[str]:
    """The words of the one terminal row of brown-hub's ``ingest`` phase,
    ``vsdd`` dropped: the row the driver types after SETUP (D8). The row
    is read from the shipped script itself, never copied here."""
    script = SC.load(
        Path(SC.__file__).resolve().parent / "scripts" / "brown-hub.toml")
    (phase,) = [phase for phase in script.phases if phase.name == "ingest"]
    (terminal,) = [row for row in phase.open if row.act == "terminal"]
    words = shlex.split(terminal.text)
    assert words[0] == "vsdd", words
    return words[1:]


def _relative_member_words(summary, project):
    """Each member as the list types it, ``--member <name>=<path relative
    to the project>``: the summary's ``path`` is absolute (the driver's
    snapshot needs it so), and the init refuses an absolute word
    (hub-state's bad_path), so the relative form is computed here, once."""
    return [word for member in summary["members"]
            for word in ("--member", "{}={}".format(
                member["name"],
                Path(member["path"]).relative_to(project)))]


def _hub_built(tmp_path):
    """The hub recipe built, and every command of this file's hub tests
    dispatched the way the file's other tests dispatch theirs."""
    from io import StringIO

    from vsdd.cli import dispatch

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    summary = PJ.build("hub", run_dir)
    project = run_dir / "project"

    def vsdd(*words):
        out, err = StringIO(), StringIO()
        code = dispatch.main(["-C", str(project), *words], stdout=out,
                             stderr=err, stdin_tty=True,
                             environ={"HOME": str(run_dir)})
        return code, out.getvalue(), err.getvalue()

    return run_dir, project, summary, vsdd


def test_pj_hub_holds_the_hub_commands(tmp_path):
    """``pj::hub`` (4.3), against hub-state 3.3 and hub-run 1.4 as the
    commands stand and their pages say (commands/repos-scan.md,
    commands/init.md, config/repo.md): the person's list is a
    refusal to confirm (exit 2, the report on standard error), the plain
    form's reply answers the edge by path -- never a package's name --
    the hub init takes each member as ``--member <name>=<a relative
    path>``, and the row brown-hub types leaves the hub's own
    ``delivery.mode`` ``local``."""
    run_dir, project, summary, vsdd = _hub_built(tmp_path)
    # the person's list: both forms ask to be confirmed (repos-scan.md)
    code, out, err = vsdd("repos", "scan", "--list")
    assert code == 2 and out == "", (code, out, err)
    for member in summary["members"]:
        # a line a repository: the --member word as typed, then the url
        # ('<name>=repos/<name>'  <remote>)
        word = f"{member['name']}=repos/{member['name']}"
        assert f"'{word}'  {member['remote']}" in err, err
    # the edge stands in the plain form's reply, by path: the reply names
    # paths and never a package's name, so the edge is api <- web's
    # manifest naming the package tally builds into repos/api
    code, out, err = vsdd("repos", "scan")
    assert code == 0, err
    reply = json.loads(out)
    rows = {row["name"]: row for row in reply["repos"]}
    assert sorted(rows) == ["api", "web"]
    assert reply["unread"] == []
    by_name = {member["name"]: member for member in summary["members"]}
    assert rows["api"]["path"] == "repos/api"
    assert rows["api"]["url"] == by_name["api"]["remote"]
    assert rows["api"]["depends_on"] == []
    assert rows["web"]["path"] == "repos/web"
    assert rows["web"]["url"] == by_name["web"]["remote"]
    assert rows["web"]["depends_on"] == ["repos/api"]
    # the summary's path is absolute and the init takes a member at or
    # under the project root only (hub-state's bad_path,
    # vsdd/hub.py::member_dir: an absolute word is refused; init.md says
    # only 'at or under the root')
    absolutes = [word for member in summary["members"]
                 for word in ("--member", f"{member['name']}={member['path']}")]
    code, out, err = vsdd("init", "--hub", *absolutes)
    assert code == 2, (code, err)
    assert "relative path" in err, err
    # the hub init takes each member as the list types it (init.md)
    relatives = _relative_member_words(summary, project)
    code, out, err = vsdd("init", "--hub", *relatives)
    assert code == 0, err
    hub = json.loads(out)["hub"]
    assert hub["written"] is True
    assert [(row["name"], row["path"], row["url"])
            for row in hub["members"]] == [
        (member["name"], f"repos/{member['name']}", member["remote"])
        for member in summary["members"]]
    # the row brown-hub types after SETUP, at the hub's root
    code, out, err = vsdd(*_brown_hub_terminal_words())
    assert code == 0, err
    from vsdd.config import load as config_load

    config = config_load(project / ".factory" / "factory.toml")
    assert config.get("project", "layout") == "hub"
    from vsdd import hub as VH

    assert VH.names(config) == ("api", "web")
    assert config.get("delivery", "mode") == "local"


def test_pj_hub_members_deliver_locally(tmp_path):
    """D8's sentence: after the rows brown-hub types -- the person's edit
    of the members' entries, performed by the driver's editor act exactly
    as the shipped script's ``edit`` row reads it (ORCH-632, row 61's
    answer (a)), and the terminal delivery row of the hub's own -- each
    member's view delivers ``local``."""
    from tests.e2e.proofs.driver import Driver

    run_dir, project, summary, vsdd = _hub_built(tmp_path)
    relatives = _relative_member_words(summary, project)
    code, out, err = vsdd("init", "--hub", *relatives)
    assert code == 0, err
    script = SC.load(
        Path(SC.__file__).resolve().parent / "scripts" / "brown-hub.toml")
    (phase,) = [one for one in script.phases if one.name == "ingest"]
    (edit_row,) = [one for one in phase.open if one.act == "edit"]
    # the stand-in named, as every Driver a test of these files builds
    # (test_the_tests_always_name_a_stand_in): the edit starts no session
    driver = Driver(script=script, run_dir=run_dir, project=project,
                    claude_bin=tmp_path / "stub-claude")
    turn = driver._edit_turn(edit_row.text, row_id=edit_row.id,
                             times=edit_row.times)
    assert turn["act"] == "edit" and turn["attempt"] is None
    assert turn["exit_code"] == 0, turn
    code, out, err = vsdd(*_brown_hub_terminal_words())
    assert code == 0, err
    from vsdd import hub as VH
    from vsdd.config import load as config_load

    config = config_load(project / ".factory" / "factory.toml")
    for member in summary["members"]:
        view = VH.view(config, member["name"])
        assert view.get("delivery", "mode") == "local", (
            member["name"], view.get("delivery", "mode"))


def test_build_refuses_a_filled_project_directory(tmp_path):
    """3.4's Refused beside the Failed case (WR-C2-2): a ``<run>/project``
    that holds a file makes ``PJ.build`` refuse before anything is made,
    and the file stands."""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "project").mkdir()
    (run_dir / "project" / "keep.txt").write_text("x", encoding="utf-8")
    with pytest.raises(PJ.Refused) as raised:
        PJ.build("brownfield", run_dir)
    assert "not empty" in str(raised.value)
    assert (run_dir / "project" / "keep.txt").is_file(), "the file stands"
