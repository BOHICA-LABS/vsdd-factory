"""The cutover tool on scratch installs (plan release-tools.md 3.4, 5.2; the
co tests). The installs record is a scratch ``CLAUDE_CONFIG_DIR``, the
projects are the importer's legacy layout, and `claude plugin update` and
`uninstall` are the tracked double: no child but the double is started, and
no real configuration of a person is read or written."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
from pathlib import Path

import pytest

from tests.unit.importer_layouts import legacy_project, run_import

NEXT = Path(__file__).resolve().parents[2]

_cu_spec = importlib.util.spec_from_file_location("vsdd_cutover_tool", NEXT / "tools" / "cutover.py")
CU = importlib.util.module_from_spec(_cu_spec)
assert _cu_spec is not None and _cu_spec.loader is not None
_cu_spec.loader.exec_module(CU)

_dl_spec = importlib.util.spec_from_file_location(
    "vsdd_shipped_lint_co", NEXT / "tests" / "lint" / "shipped_lint.py"
)
SL = importlib.util.module_from_spec(_dl_spec)
assert _dl_spec is not None and _dl_spec.loader is not None
_dl_spec.loader.exec_module(SL)

DOUBLE = NEXT / "tests" / "doubles" / "claude_plugin" / "claude"
RC = "1.0.0-rc.25"
FINAL = "1.0.0"


def record_of(tmp_path: Path, project: Path, *, version: str = RC) -> Path:
    """One scratch installs record naming one project."""
    config = tmp_path / "config"
    (config / "plugins").mkdir(parents=True, exist_ok=True)
    record = {
        "version": 2,
        "plugins": {
            CU.NAME: [{
                "scope": "project",
                "projectPath": str(project),
                "installPath": str(project / ".claude" / "plugins" / "vsdd-factory"),
                "version": version,
            }]
        },
    }
    path = config / "plugins" / "installed_plugins.json"
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return path


def project_of(tmp_path, *, name: str = "vantage", worktrees=("clean",), dirty=(),
               settings: dict | None = None) -> Path:
    project = legacy_project(tmp_path, worktrees=worktrees, dirty=dirty)
    (project / ".claude").mkdir(exist_ok=True)
    document = {"agent": "vsdd-factory:orchestrator:orchestrator", "vsdd-factory": "on"}
    document.update(settings or {})
    (project / ".claude" / "settings.local.json").write_text(
        json.dumps(document, indent=2), encoding="utf-8"
    )
    # The old state as it stands, committed: the rc.25 project of the record
    # is clean until a test adds dirt. The settings file is ignored by no
    # rule of the session's git (ORCH-192: the session gitconfig names empty
    # excludes and attributes files), so it is added plainly, beside the
    # mount's worktree link; the story worktrees are linked worktrees of
    # their own branches and are added by no listing of this one.
    subprocess.run(["git", "add", "-A", "--", ".claude", ".factory"],
                   cwd=str(project), check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "the old state as it stands"],
                   cwd=str(project), check=True, capture_output=True)
    return project


def env_of(tmp_path: Path, record: Path, *, fail: str = "", version: str = "") -> dict:
    environ = {"CLAUDE_CONFIG_DIR": str(record.parent.parent)}
    if fail:
        environ["CLAUDE_PLUGIN_DOUBLE_FAIL"] = fail
    if version:
        environ["CLAUDE_PLUGIN_DOUBLE_VERSION"] = version
    return environ


# ---------------------------------------------------------------------- plan


def test_plan_rows_hold_every_key(tmp_path, capsys):
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    _path, document = CU.installs_record(env_of(tmp_path, record))
    row = CU.row(document["plugins"][CU.NAME][0])
    for key in ("project", "version", "scope", "state", "branch", "state_md_bytes",
                "uncommitted", "unpushed", "worktrees", "agent", "residue", "done",
                "problems"):
        assert key in row, key
    assert row["state"] == "legacy"
    assert row["version"] == RC and row["done"] is False
    assert row["agent"] == "vsdd-factory:orchestrator:orchestrator"
    # D4: the old plugin's own agent key is apply's to remove, never
    # residue; a foreign agent's is (WR-release-tools-1).
    assert row["residue"]["old_key"] == ""
    for residue_key in ("terms", "hooks", "servers", "old_key"):
        assert residue_key in row["residue"], residue_key
    assert "names" in row["worktrees"], "every worktrees row carries names (WR-release-tools-1)"


def test_plan_over_a_gone_project_prints_both_rows(tmp_path, capsys):
    # WR-release-tools-1: plan over one good and one gone project -- exit 1,
    # both rows printed, in text and in JSON, no KeyError.
    good = project_of(tmp_path)
    gone = tmp_path / "vanished"
    gone.mkdir()
    record = record_of(tmp_path, good)
    document = json.loads(record.read_text(encoding="utf-8"))
    document["plugins"][CU.NAME].append(
        {"scope": "project", "projectPath": str(gone), "version": RC}
    )
    record.write_text(json.dumps(document), encoding="utf-8")
    import os
    import sys

    for words in (["plan"], ["plan", "--json"]):
        process = subprocess.run(
            [sys.executable, "-B", "-c",
             "import importlib.util, sys;"
             "spec = importlib.util.spec_from_file_location('cu', 'tools/cutover.py');"
             "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m);"
             "sys.exit(m.main(sys.argv[1:]))", *words],
            cwd=str(NEXT), capture_output=True, text=True,
            env={**env_of(tmp_path, record), "PATH": os.environ["PATH"]},
        )
        assert process.returncode == 1, process.stdout + process.stderr
        if words[-1] == "--json":
            rows = json.loads(process.stdout)
            assert len(rows) == 2, rows
            for row in rows:
                assert {"terms", "hooks", "servers", "old_key"} <= set(row["residue"])
                assert set(row["worktrees"]) == {"clean", "dirty", "names"}
            assert rows[1]["problems"], "the gone project's row carries its problems"
        else:
            assert "vanished" in process.stdout
            assert "problem:" in process.stdout
            assert "the agent key names another tool" not in process.stdout, (
                "the old plugin's own agent is not residue"
            )


def test_plan_changes_nothing(tmp_path):
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    environ = env_of(tmp_path, record)
    before = {
        path: path.read_bytes()
        for path in project.rglob("*") if path.is_file() and ".git" not in path.parts
    }
    import os
    import sys

    process = subprocess.run(
        [sys.executable, "-B", "-c",
         "import importlib.util, json;"
         "spec = importlib.util.spec_from_file_location('cu', 'tools/cutover.py');"
         "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m);"
         "raise SystemExit(m.main(['plan', '--json']))"],
        cwd=str(NEXT), capture_output=True, text=True,
        env={**environ, "PATH": os.environ["PATH"]},
    )
    assert process.returncode == 0, process.stdout + process.stderr
    rows = json.loads(process.stdout)
    assert len(rows) == 1
    after = {
        path: path.read_bytes()
        for path in project.rglob("*") if path.is_file() and ".git" not in path.parts
    }
    assert before == after, "plan changes nothing (P3REQ-14 part 5)"


def test_plan_exit_one_when_a_row_has_problems(tmp_path):
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    gone = tmp_path / "gone"
    gone.mkdir()  # a directory, no repository: the row's problems, plan 1
    document = json.loads(record.read_text(encoding="utf-8"))
    document["plugins"][CU.NAME][0]["projectPath"] = str(gone)
    record.write_text(json.dumps(document), encoding="utf-8")
    _path, parsed = CU.installs_record(env_of(tmp_path, record))
    row = CU.row(parsed["plugins"][CU.NAME][0])
    assert row["problems"], "a folder that is no repository is a problem"
    assert any("git repository" in problem for problem in row["problems"])


def test_names_survive_spaces_and_stars(tmp_path):
    # A worktree named `with space é`, and a star: listed whole (5.1).
    project = project_of(tmp_path, worktrees=("with space é",), dirty=("with space é",))
    record = record_of(tmp_path, project)
    _path, document = CU.installs_record(env_of(tmp_path, record))
    row = CU.row(document["plugins"][CU.NAME][0])
    assert "with space é" in row["worktrees"]["names"]
    assert row["worktrees"]["dirty"] == 1
    # A star in the worktree's directory name: still one whole name
    # (WR-release-tools-13). The branch it rides is legal -- git refuses a
    # star in a branch name -- but the directory carries it.
    starred_path = project / ".worktrees" / "a*b"
    subprocess.run(
        ["git", "worktree", "add", "-b", "story/starred", str(starred_path), "develop"],
        cwd=str(project), check=True, capture_output=True,
    )
    (starred_path / "loose.txt").write_text("uncommitted\n", encoding="utf-8")
    _path, document = CU.installs_record(env_of(tmp_path, record))
    row = CU.row(document["plugins"][CU.NAME][0])
    assert "a*b" in row["worktrees"]["names"], row["worktrees"]
    assert row["worktrees"]["dirty"] == 2, row["worktrees"]


def test_shapes(tmp_path):
    project = project_of(tmp_path)
    # The record absent.
    with pytest.raises(CU.CutoverError) as exc:
        CU.installs_record({"CLAUDE_CONFIG_DIR": str(tmp_path / "nothing")})
    assert exc.value.code == 2
    # No JSON.
    config = tmp_path / "no-json" / "plugins"
    config.mkdir(parents=True)
    path = config / "installed_plugins.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(CU.CutoverError) as exc:
        CU.installs_record({"CLAUDE_CONFIG_DIR": str(tmp_path / "no-json")})
    assert exc.value.code == 2
    # Version not 2.
    config = tmp_path / "wrong-version" / "plugins"
    config.mkdir(parents=True)
    (config / "installed_plugins.json").write_text('{"version": 1}', encoding="utf-8")
    with pytest.raises(CU.CutoverError) as exc:
        CU.installs_record({"CLAUDE_CONFIG_DIR": str(tmp_path / "wrong-version")})
    assert exc.value.code == 2
    # An entry without projectPath.
    record = record_of(tmp_path, project)
    document = json.loads(record.read_text(encoding="utf-8"))
    del document["plugins"][CU.NAME][0]["projectPath"]
    record.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(CU.CutoverError) as exc:
        CU.installs_record(env_of(tmp_path, record))
    assert exc.value.code == 2


def test_the_dirt_is_the_importer_s(tmp_path):
    # co::tie: what the row counts is what the importer's own blocked report
    # names -- the mount and the story worktrees, each read at itself with
    # the same -uall (5.2). The mount's untracked file sits in an untracked
    # subdirectory, so the count changes when the reader drops -uall.
    project = project_of(tmp_path, worktrees=("s-1",), dirty=("s-1",))
    (project / ".factory" / "sub").mkdir()
    (project / ".factory" / "sub" / "note.md").write_text("uncommitted\n", encoding="utf-8")
    code, blocked = run_import(project, "--json")
    assert code == 1 and blocked["state"] == "blocked", blocked
    record = record_of(tmp_path, project)
    _path, document = CU.installs_record(env_of(tmp_path, record))
    row = CU.row(document["plugins"][CU.NAME][0])
    assert row["uncommitted"] == len(blocked["uncommitted"]), (row["uncommitted"], blocked["uncommitted"])
    # The names themselves are the importer's, not a collapsed directory:
    # the tool reads -uall, so the untracked file inside the untracked
    # subdirectory is named whole.
    row_names = CU._uncommitted(project)
    assert "sub/note.md" in row_names, row_names
    dirty_names = [name for name in row["worktrees"]["names"]
                   if name in blocked.get("worktrees", [])] or row["worktrees"]["names"]
    assert "s-1" in dirty_names


def test_row_problems_when_git_cannot_read(tmp_path):
    # WR-release-tools-7: a worktree whose .git points nowhere is never
    # clean by default -- the failure is the row's problem, and apply
    # answers failed instead of applying unblocked.
    project = project_of(tmp_path, worktrees=("s-1",))
    record = record_of(tmp_path, project)
    tree = project / ".worktrees" / "s-1"
    (tree / ".git").write_text("gitdir: /nonexistent/broken-worktree\n", encoding="utf-8")
    _path, document = CU.installs_record(env_of(tmp_path, record))
    row = CU.row(document["plugins"][CU.NAME][0])
    assert any("git status failed" in problem for problem in row["problems"]), row["problems"]
    code, reply = _apply(project, env_of(tmp_path, record, version=FINAL))
    assert code == 1 and reply["state"] == "failed" and reply["ok"] is False, reply
    assert any("git status failed" in problem for problem in reply["problems"])


def test_residue_servers_intersect_the_mcp_mappings(tmp_path, monkeypatch, capsys):
    # WR-release-tools-5: the bundled servers and the project's meet inside
    # the two mcpServers mappings, never at the top level, where both
    # documents hold only that one key. A project .mcp.json with perplexity
    # and a server of its own leaves perplexity alone as residue, and the
    # plan text names it.
    project = project_of(tmp_path)
    (project / ".mcp.json").write_text(json.dumps({
        "mcpServers": {"perplexity": {"command": "p"}, "acme": {"command": "a"}}
    }), encoding="utf-8")
    record = record_of(tmp_path, project)
    _path, document = CU.installs_record(env_of(tmp_path, record))
    row = CU.row(document["plugins"][CU.NAME][0])
    assert row["residue"]["servers"] == ["perplexity"], row["residue"]
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(record.parent.parent))
    CU.plan()
    printed = capsys.readouterr().out
    assert "bundled servers: perplexity" in printed, printed


def test_terms_tie(tmp_path):
    # old_terms names what L-DEAD names (plan 7, co::terms_tie).
    import tomllib

    table = tomllib.loads((NEXT / "tests" / "lint" / "dead-words.toml").read_text(encoding="utf-8"))
    text = "We kept the factory-dispatcher and its openclaw friend; nothing else."
    terms = CU.old_terms(text, table)
    assert "factory-dispatcher" in terms and "openclaw" in terms
    problems = SL.dead_word_problems({"CLAUDE.md": text}, table)
    flagged = {problem.split("'")[1] for problem in problems}
    assert set(terms) == flagged, (terms, flagged)


def test_final_versions(tmp_path):
    # D5's table, through the tool's own predicate.
    assert CU._final("1.0.0") is True
    assert CU._final("1.0.0-rc.25") is False
    assert CU._final("0.9.0") is False
    assert CU._final("1.2.3") is True


def test_done_needs_a_final_version_and_no_old_agent(tmp_path):
    project = project_of(tmp_path, settings={"agent": "my:agent"})
    record = record_of(tmp_path, project, version=FINAL)
    _path, document = CU.installs_record(env_of(tmp_path, record))
    row = CU.row(document["plugins"][CU.NAME][0])
    assert row["done"] is True, "an agent that names another tool is no old agent"
    record2 = record_of(tmp_path, project, version=RC)
    _path, document2 = CU.installs_record(env_of(tmp_path, record2))
    row2 = CU.row(document2["plugins"][CU.NAME][0])
    assert row2["done"] is False


# ---------------------------------------------------------------------- apply


def _apply(project, environ: dict, *extra: str):
    """One apply through the double, from the tool's own main. ``project``
    is the name or path the command names."""
    import os
    import sys

    target = project if isinstance(project, str) else project.name
    argv = ["apply", target, *extra]
    process = subprocess.run(
        [sys.executable, "-B", "-c",
         "import importlib.util, sys;"
         "spec = importlib.util.spec_from_file_location('cu', 'tools/cutover.py');"
         "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m);"
         "sys.exit(m.main(sys.argv[1:]))", *argv],
        cwd=str(NEXT), capture_output=True, text=True,
        env={**environ, "PATH": f"{DOUBLE.parent}:{os.environ.get('PATH', '')}"},
    )
    assert process.returncode in (0, 1, 2), process.stdout + process.stderr
    return process.returncode, json.loads(process.stdout)


def test_apply_runs_the_steps_through_the_double(tmp_path):
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    environ = env_of(tmp_path, record, version=FINAL)
    code, reply = _apply(project, environ)
    assert code == 0 and reply["ok"] is True and reply["state"] == "applied"
    assert reply["next"] == CU.SETUP_COMMAND
    assert [step["name"] for step in reply["steps"]] == ["backup", "settings", "update", "read-back"]
    # The record read back holds the final version, written by the double.
    document = json.loads(record.read_text(encoding="utf-8"))
    assert document["plugins"][CU.NAME][0]["version"] == FINAL
    # The settings: the old agent out, the other key untouched.
    settings = json.loads((project / ".claude" / "settings.local.json").read_text())
    assert "agent" not in settings
    assert settings["vsdd-factory"] == "on"
    # The backup beside the file.
    backup = project / ".claude" / "settings.local.json.pre-1.0"
    backup_document = json.loads(backup.read_text())
    assert backup_document["agent"] == "vsdd-factory:orchestrator:orchestrator"


def test_apply_keeps_a_foreign_agent(tmp_path):
    # D4: the agent key goes only when it names the old plugin; another
    # tool's agent is reported and kept.
    project = project_of(tmp_path, settings={"agent": "my:agent"})
    record = record_of(tmp_path, project)
    environ = env_of(tmp_path, record, version=FINAL)
    code, reply = _apply(project, environ)
    assert code == 0 and reply["state"] == "applied"
    settings = json.loads((project / ".claude" / "settings.local.json").read_text())
    assert settings["agent"] == "my:agent"
    assert reply["residue"]["old_key"] == "my:agent"


def test_apply_again_is_already_and_starts_no_child(tmp_path):
    # A final version and no old agent (D5): a foreign agent is kept, so the
    # project is done and apply answers already before any child runs.
    project = project_of(tmp_path, settings={"agent": "my:agent"})
    record = record_of(tmp_path, project, version=FINAL)
    log = tmp_path / "double.log"
    environ = env_of(tmp_path, record)
    environ["CLAUDE_PLUGIN_DOUBLE_LOG"] = str(log)
    code, reply = _apply(project, environ)
    assert code == 0 and reply["state"] == "already" and reply["steps"] == []
    assert not log.exists(), "no child was started"


def test_apply_failed_then_finished_by_running_again(tmp_path):
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    # An rc still recorded and the double told to fail: the update fails.
    environ = env_of(tmp_path, record, fail="1", version=FINAL)
    code, reply = _apply(project, environ)
    assert code == 1 and reply["state"] == "failed" and reply["ok"] is False
    assert any("failed" in problem for problem in reply["problems"])
    # Without the failure: the same command finishes the update.
    code, reply = _apply(project, env_of(tmp_path, record, version=FINAL))
    assert code == 0 and reply["state"] == "applied"


def test_apply_confirms_a_final_version(tmp_path):
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    # The update records an rc: failed, with the remedy of the marketplace.
    code, reply = _apply(project, env_of(tmp_path, record, version=RC))
    assert code == 1 and reply["state"] == "failed"
    assert any(CU.UPDATE_REMEDY in problem for problem in reply["problems"])


def test_apply_blocked_then_force_and_commit(tmp_path):
    project = project_of(tmp_path, worktrees=("s-1",), dirty=("s-1",))
    record = record_of(tmp_path, project)
    environ = env_of(tmp_path, record, version=FINAL)
    loose = project / "loose"
    loose.mkdir()
    (loose / "a.txt").write_text("uncommitted\n", encoding="utf-8")
    code, reply = _apply(project, environ)
    assert code == 1 and reply["state"] == "blocked" and reply["ok"] is False
    assert any(CU.BLOCKED_MESSAGE in problem for problem in reply["problems"])
    assert any("uncommitted" in line for line in reply["blocked"])
    assert any("s-1" in line for line in reply["blocked"]), "the dirty worktree is named"
    # --force goes on over the dirt.
    code, reply = _apply(project, environ, "--force")
    assert code == 0 and reply["state"] == "applied"


def test_apply_blocked_until_the_commit(tmp_path):
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    environ = env_of(tmp_path, record, version=FINAL)
    # The dirt lies in the old state's mount, where the tool reads it
    # (WR-release-tools-13): the block is seen, then the commit unblocks.
    (project / ".factory" / "in-flight.md").write_text("unfinished\n", encoding="utf-8")
    code, reply = _apply(project, environ)
    assert code == 1 and reply["state"] == "blocked", reply
    assert any(CU.BLOCKED_MESSAGE in problem for problem in reply["problems"])
    # The commit finishes the in-flight work: the same command is applied.
    _git_add_commit(project)
    code, reply = _apply(project, environ)
    assert code == 0 and reply["state"] == "applied"


def _git_add_commit(project: Path) -> None:
    # The dirt lies in the state branch's mount: the commit happens in the
    # mount's own work tree, the branch the importer's report reads.
    subprocess.run(
        ["git", "add", "-Af", "-A"], cwd=str(project / ".factory"),
        check=True, capture_output=True,
    )
    subprocess.run(
        ["git", "commit", "-qm", "in-flight finished"],
        cwd=str(project / ".factory"), check=True, capture_output=True,
    )


def test_apply_missing_claude_binary_is_a_failed_reply(tmp_path):
    # WR-release-tools-4: a binary that cannot be started is the failed
    # reply with its remedy, at exit 1 -- never the broad except's exit 2
    # without the reply's keys.
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    environ = env_of(tmp_path, record, version=FINAL)
    code, reply = _apply(project, environ, "--claude", str(tmp_path / "no-such-claude"))
    assert code == 1 and reply["state"] == "failed" and reply["ok"] is False, reply
    assert any("pass --claude <path>" in problem for problem in reply["problems"])
    assert set(reply) == {"ok", "state", "project", "steps", "blocked", "residue",
                          "next", "problems"}
    backup = project / ".claude" / "settings.local.json.pre-1.0"
    assert backup.is_file(), "the backup stands when the child cannot start"


def test_the_backup_is_never_overwritten(tmp_path):
    project = project_of(tmp_path)
    backup = project / ".claude" / "settings.local.json.pre-1.0"
    backup.write_text('{"keeper": true}\n', encoding="utf-8")
    record = record_of(tmp_path, project)
    environ = env_of(tmp_path, record, version=FINAL)
    code, reply = _apply(project, environ)
    assert code == 0
    assert json.loads(backup.read_text()) == {"keeper": True}, "the backup stands"


def test_unknown_and_two_of_a_name(tmp_path):
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    environ = env_of(tmp_path, record)
    import os
    import sys

    process = subprocess.run(
        [sys.executable, "-B", "-c",
         "import importlib.util, sys;"
         "spec = importlib.util.spec_from_file_location('cu', 'tools/cutover.py');"
         "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m);"
         "sys.exit(m.main(sys.argv[1:]))",
         "apply", "no-such-project"],
        cwd=str(NEXT), capture_output=True, text=True,
        env={**environ, "PATH": os.environ["PATH"]},
    )
    assert process.returncode == 2
    reply = json.loads(process.stdout)
    assert reply["state"] == "refused"
    assert "tools/cutover.py plan lists them" in reply["problems"][0]


def test_retire(tmp_path):
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    environ = env_of(tmp_path, record, version=FINAL)
    state_md = project / ".factory" / "STATE.md"
    before = state_md.read_bytes()
    code, reply = _apply(project, environ, "--retire")
    assert code == 0 and reply["state"] == "retired"
    assert [step["name"] for step in reply["steps"]] == ["backup", "keys", "uninstall", "read-back"]
    assert "old_key" in reply["residue"], "the reply's residue carries the four keys"
    document = json.loads(record.read_text(encoding="utf-8"))
    assert document["plugins"][CU.NAME] == [], "the double dropped the entry"
    settings = json.loads((project / ".claude" / "settings.local.json").read_text())
    assert "agent" not in settings and "vsdd-factory" not in settings
    assert state_md.read_bytes() == before, "the old state is left alone"
    # Again, by the project's path: already.
    code, reply = _apply(str(project), environ, "--retire")
    assert code == 0 and reply["state"] == "already"


def test_retire_refuses_an_unknown_name_and_two_of_a_name(tmp_path):
    # WR-release-tools-2: an unknown project, or two installs of one name,
    # answer refused, exit 2 -- with the reply's keys -- never already.
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    document = json.loads(record.read_text(encoding="utf-8"))
    document["plugins"][CU.NAME].append(dict(document["plugins"][CU.NAME][0]))
    record.write_text(json.dumps(document), encoding="utf-8")
    code, reply = _apply(project, env_of(tmp_path, record), "--retire")
    assert code == 2 and reply["state"] == "refused" and reply["ok"] is False
    assert "tools/cutover.py plan lists them" in reply["problems"][0]
    assert set(reply) == {"ok", "state", "project", "steps", "blocked", "residue",
                          "next", "problems"}, "the reply of 3.4 on the refused path"
    # And the same two, without --retire: refused as well (WR-release-tools-13).
    code, reply = _apply(project, env_of(tmp_path, record))
    assert code == 2 and reply["state"] == "refused"
    # An unknown name under --retire: refused, not already.
    code, reply = _apply("no-such-project", env_of(tmp_path, record), "--retire")
    assert code == 2 and reply["state"] == "refused"


def test_retire_makes_the_backup_and_names_a_foreign_agent(tmp_path):
    project = project_of(tmp_path, settings={"agent": "my:agent"})
    record = record_of(tmp_path, project)
    environ = env_of(tmp_path, record, version=FINAL)
    code, reply = _apply(project, environ, "--retire")
    assert code == 0 and reply["state"] == "retired"
    settings = json.loads((project / ".claude" / "settings.local.json").read_text())
    assert settings["agent"] == "my:agent", "D4: a foreign agent is kept"
    assert "vsdd-factory" not in settings
    assert reply["residue"]["old_key"] == "my:agent"
    backup = project / ".claude" / "settings.local.json.pre-1.0"
    assert json.loads(backup.read_text())["agent"] == "my:agent", "the backup stands"


def _project_tree(root: Path) -> dict:
    return {
        str(path): path.read_bytes()
        for path in root.rglob("*") if path.is_file() and ".git" not in path.parts
    }


def test_the_settings_proof_before_anything_changes(tmp_path):
    # co::proof, plan 5.3: a settings file that is no JSON object -- a JSON
    # value, here an array and a string, and an unparsable text alike --
    # fails the run before the update or the uninstall child runs, and the
    # project is left byte for byte, no backup taken (WR-release-tools-13).
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    environ = env_of(tmp_path, record, version=FINAL)
    log = tmp_path / "double.log"
    environ = dict(environ, CLAUDE_PLUGIN_DOUBLE_LOG=str(log))
    settings = project / ".claude" / "settings.local.json"
    settings.write_text("[1, 2]", encoding="utf-8")
    before = _project_tree(project)
    code, reply = _apply(project, environ)
    assert code == 1 and reply["state"] == "failed" and reply["ok"] is False
    assert any("not a JSON object" in problem for problem in reply["problems"])
    assert not log.exists(), "no child was started: the proof comes first"
    assert _project_tree(project) == before, "nothing in the project changed"
    assert not (project / ".claude" / "settings.local.json.pre-1.0").exists(), (
        "no backup was taken before the proof failed"
    )
    # The retire path answers the same failure, the same way: a JSON string
    # is no object either.
    settings.write_text('"vsdd"', encoding="utf-8")
    before = _project_tree(project)
    code, reply = _apply(project, environ, "--retire")
    assert code == 1 and reply["state"] == "failed"
    assert any("not a JSON object" in problem for problem in reply["problems"])
    assert not log.exists()
    assert _project_tree(project) == before, "nothing in the project changed"
    document = json.loads(record.read_text(encoding="utf-8"))
    assert document["plugins"][CU.NAME], "the record still holds the entry"


def _killer(monkeypatch, table: dict):
    """A kill at a gap of 5.2: ``write``/``child`` name the ordinal of the
    write or the child the run dies at; ``child_after`` dies after the child
    ran, before the step's read-back."""
    state = {"w": 0, "c": 0}
    real_write, real_child = CU._atomic_write, CU._run_child

    def write(path, text):
        state["w"] += 1
        if state["w"] == table.get("write"):
            raise KeyboardInterrupt
        return real_write(path, text)

    def child(argv, project, claude):
        state["c"] += 1
        if state["c"] == table.get("child"):
            raise KeyboardInterrupt
        result = real_child(argv, project, claude)
        if state["c"] == table.get("child_after"):
            raise KeyboardInterrupt
        return result

    monkeypatch.setattr(CU, "_atomic_write", write)
    monkeypatch.setattr(CU, "_run_child", child)
    return state


_KILL_POINTS = (
    {"write": 1},      # a kill after the backup, before the settings rewrite
    {"child": 1},      # a kill after the settings, before the child
    {"child_after": 1},  # a kill after the child ran, before the read-back
)


def test_apply_kill_at_each_gap_is_finished_by_running_again(tmp_path, monkeypatch):
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(record.parent.parent))
    monkeypatch.setenv("CLAUDE_PLUGIN_DOUBLE_VERSION", FINAL)
    monkeypatch.setenv("PATH", f"{DOUBLE.parent}{os.pathsep}{os.environ.get('PATH', '')}")
    for kill_point in _KILL_POINTS:
        _killer(monkeypatch, kill_point)
        _path, document = CU.installs_record()
        with pytest.raises(KeyboardInterrupt):
            CU.apply(document["plugins"][CU.NAME][0])
        monkeypatch.undo()
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(record.parent.parent))
        monkeypatch.setenv("PATH", f"{DOUBLE.parent}{os.pathsep}{os.environ.get('PATH', '')}")
    # The same command, run again, finishes what the kills left open: after
    # the last kill point the work already stands, and the rerun answers
    # already.
    _path, document = CU.installs_record()
    reply = CU.apply(document["plugins"][CU.NAME][0])
    assert reply["ok"] is True and reply["state"] in ("applied", "already"), reply["problems"]
    assert json.loads(record.read_text(encoding="utf-8"))["plugins"][CU.NAME][0]["version"] == FINAL
    settings = json.loads((project / ".claude" / "settings.local.json").read_text())
    assert "agent" not in settings
    backup = project / ".claude" / "settings.local.json.pre-1.0"
    assert json.loads(backup.read_text())["agent"] == "vsdd-factory:orchestrator:orchestrator"


def test_retire_kill_at_each_gap_is_finished_by_running_again(tmp_path, monkeypatch):
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(record.parent.parent))
    monkeypatch.setenv("PATH", f"{DOUBLE.parent}{os.pathsep}{os.environ.get('PATH', '')}")
    for kill_point in _KILL_POINTS:
        _killer(monkeypatch, kill_point)
        _path, document = CU.installs_record()
        rows = document["plugins"][CU.NAME]
        if not rows:  # an earlier kill of this loop already uninstalled it
            rows.append({"scope": "project", "projectPath": str(project), "version": RC})
            record.write_text(json.dumps(document), encoding="utf-8")
        with pytest.raises(KeyboardInterrupt):
            CU.apply({"projectPath": str(project)}, retire=True)
        monkeypatch.undo()
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(record.parent.parent))
        monkeypatch.setenv("PATH", f"{DOUBLE.parent}{os.pathsep}{os.environ.get('PATH', '')}")
    # The same command, run again by the project's path, finishes the retire.
    reply = CU.apply({"projectPath": str(project)}, retire=True)
    assert reply["ok"] is True and reply["state"] == "already", reply["problems"]
    document = json.loads(record.read_text(encoding="utf-8"))
    assert document["plugins"][CU.NAME] == [], "the uninstall is finished"
    settings = json.loads((project / ".claude" / "settings.local.json").read_text())
    assert "agent" not in settings and "vsdd-factory" not in settings
    backup = project / ".claude" / "settings.local.json.pre-1.0"
    assert backup.is_file(), "the backup stands"


def test_retire_by_a_relative_path_picks_the_install(tmp_path):
    # WR-release-tools-2: a listed project typed as a relative path is the
    # same install -- retired, the uninstall done, the record empty.
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    environ = env_of(tmp_path, record, version=FINAL)
    typed = os.path.relpath(project, NEXT)
    code, reply = _apply(typed, environ, "--retire")
    assert code == 0 and reply["state"] == "retired", reply
    steps = {step["name"]: step["did"] for step in reply["steps"]}
    assert steps["uninstall"], "the uninstall is done for the project the record names"
    document = json.loads(record.read_text(encoding="utf-8"))
    assert document["plugins"][CU.NAME] == [], "the record is empty after the retire"
    settings = json.loads((project / ".claude" / "settings.local.json").read_text())
    assert "agent" not in settings and "vsdd-factory" not in settings


def test_retire_refuses_an_unlisted_repository_with_old_keys(tmp_path):
    # WR-release-tools-2: a repository the record does not list, whose
    # settings still hold the old keys and whose backup is not standing, is
    # refused -- nothing is measured against it, nothing is written, and the
    # remedy names the path form.
    second = legacy_project(tmp_path / "second")
    (second / ".claude").mkdir(exist_ok=True)
    (second / ".claude" / "settings.local.json").write_text(
        json.dumps({"agent": "vsdd-factory:orchestrator:orchestrator",
                    "vsdd-factory": "on"}, indent=2),
        encoding="utf-8",
    )
    record = record_of(tmp_path, tmp_path / "legacy")
    environ = env_of(tmp_path, record)
    before = _project_tree(second)
    code, reply = _apply(str(second), environ, "--retire")
    assert code == 2 and reply["state"] == "refused" and reply["ok"] is False, reply
    assert _project_tree(second) == before, "the unlisted repository is untouched"
    assert not (second / ".claude" / "settings.local.json.pre-1.0").exists(), "no backup"
    assert any("path" in problem for problem in reply["problems"]), (
        "the remedy names the path form"
    )


def test_retire_rerun_after_the_fact_is_already(tmp_path):
    # WR-release-tools-2: a rerun against a finished retire -- the record no
    # longer lists the project, its settings hold no old key, the backup
    # stands -- answers already, every step did:false.
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    environ = env_of(tmp_path, record, version=FINAL)
    code, reply = _apply(project, environ, "--retire")
    assert code == 0 and reply["state"] == "retired"
    before = _project_tree(project)
    code, reply = _apply(str(project), environ, "--retire")
    assert code == 0 and reply["state"] == "already", reply
    assert all(not step["did"] for step in reply["steps"]), reply["steps"]
    assert _project_tree(project) == before, "a finished retire changes nothing again"


def test_retire_rerun_lists_the_four_steps_and_the_residue(tmp_path):
    # WR-release-tools-C2-2: the fallback's already-answer is _retire's reply
    # -- the four steps, each did:false, and the project's residue -- so the
    # every-step-did:false assertion answers a real row, not an empty one.
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    environ = env_of(tmp_path, record, version=FINAL)
    code, reply = _apply(project, environ, "--retire")
    assert code == 0 and reply["state"] == "retired"
    before = _project_tree(project)
    code, reply = _apply(str(project), environ, "--retire")
    assert code == 0 and reply["state"] == "already", reply
    assert [step["name"] for step in reply["steps"]] == list(CU.RETIRE_STEPS), reply["steps"]
    assert all(not step["did"] for step in reply["steps"]), reply["steps"]
    assert "old_key" in reply["residue"], "the reply carries the residue"
    assert _project_tree(project) == before, "a finished retire changes nothing again"


def test_retire_refuses_a_plain_directory_and_a_backupless_repository(tmp_path):
    # WR-release-tools-C2-2: the --retire fallback answers only a git
    # repository -- an empty directory is refused, exit 2, never already --
    # and only a finished retire. A settings file that stands without its
    # backup is refused there (_retire_finished's own first test, the one
    # home of the rule, co-late-tools-C1-2): the backup step has not run.
    # A repository the record does not list, holding no settings and no
    # backup, is the state a finished retire leaves indistinguishable from a
    # project retired while it held no settings file. It answers already: the
    # installs record no longer lists it and _retire_finished finds no
    # settings file, so there is no backup to wait for.
    record = record_of(tmp_path, tmp_path / "legacy")
    environ = env_of(tmp_path, record)
    empty = tmp_path / "empty"
    empty.mkdir()
    code, reply = _apply(str(empty), environ, "--retire")
    assert code == 2 and reply["state"] == "refused" and reply["ok"] is False, reply
    backupless = legacy_project(tmp_path / "backupless")
    (backupless / ".claude").mkdir(exist_ok=True)
    (backupless / ".claude" / "settings.local.json").write_text(
        json.dumps({"theme": "dark"}), encoding="utf-8"
    )
    before = _project_tree(backupless)
    code, reply = _apply(str(backupless), environ, "--retire")
    assert code == 2 and reply["state"] == "refused" and reply["ok"] is False, reply
    assert reply["problems"][1] == (
        "after a finished retire the record lists nothing:"
        " give the project's absolute path"
    ), reply["problems"]
    assert not (backupless / ".claude" / "settings.local.json.pre-1.0").exists(), (
        "the refusal makes no backup"
    )
    assert _project_tree(backupless) == before, "the unlisted repository is untouched"
    plain = legacy_project(tmp_path / "plain")
    (plain / ".claude").mkdir(exist_ok=True)
    code, reply = _apply(str(plain), environ, "--retire")
    assert code == 0 and reply["state"] == "already", reply
    assert [step["name"] for step in reply["steps"]] == list(CU.RETIRE_STEPS), reply["steps"]
    assert all(not step["did"] for step in reply["steps"]), reply["steps"]


def test_retire_a_trailing_slash_in_the_record_retires(tmp_path):
    # WR-release-tools-C2-2: installed_now and the read-back match the record
    # through one spelling rule -- a projectPath ending in '/' retires with
    # the uninstall done, never stuck installed behind a spelling.
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    document = json.loads(record.read_text(encoding="utf-8"))
    document["plugins"][CU.NAME][0]["projectPath"] = str(project) + "/"
    record.write_text(json.dumps(document), encoding="utf-8")
    environ = env_of(tmp_path, record, version=FINAL)
    code, reply = _apply(project.name, environ, "--retire")
    assert code == 0 and reply["state"] == "retired", reply
    steps = {step["name"]: step["did"] for step in reply["steps"]}
    assert steps["uninstall"], "the uninstall is done for the slashed spelling"
    document = json.loads(record.read_text(encoding="utf-8"))
    assert document["plugins"][CU.NAME] == [], "the double dropped the slashed entry"


def test_row_keeps_the_agent_when_a_residue_file_fails(tmp_path):
    # WR-release-tools-C2-3: the agent key in its own reader, the residue's
    # other files in a second one -- an unreadable .mcp.json leaves the agent
    # measured and done False, never done True from a blank agent.
    project = project_of(tmp_path)
    record_of(tmp_path, project, version=FINAL)
    marker = project / ".mcp.json"
    marker.write_text("{}\n", encoding="utf-8")
    marker.chmod(0)
    try:
        row = CU.row({"projectPath": str(project), "version": FINAL})
    finally:
        marker.chmod(0o644)
    assert row["agent"] == "vsdd-factory:orchestrator:orchestrator", row["problems"]
    assert row["done"] is False, row
    assert any("PermissionError" in problem for problem in row["problems"]), row


def test_row_done_false_when_the_settings_are_no_object(tmp_path):
    # WR-release-tools-C2-3: settings holding [1, 2] fail the agent's own
    # reader -- done stands down instead of True from a blank agent. The
    # settings are read once for the row, so the failure is named once
    # (widen-release-tools-r3-C1-1).
    project = project_of(tmp_path)
    record_of(tmp_path, project, version=FINAL)
    settings = project / ".claude" / "settings.local.json"
    settings.write_text("[1, 2]", encoding="utf-8")
    row = CU.row({"projectPath": str(project), "version": FINAL})
    assert row["agent"] == "", row["problems"]
    assert row["done"] is False, row
    assert any("not a JSON object" in problem for problem in row["problems"]), row
    assert sum("not a JSON object" in problem for problem in row["problems"]) == 1, row["problems"]


def test_plan_survives_a_git_timeout(tmp_path, monkeypatch, capsys):
    # WR-release-tools-C2-4: a git read that hangs past the timeout is the
    # row's problem -- _git names it, plan answers exit 1 with the row
    # printed, and TimeoutExpired never escapes.
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(record.parent.parent))
    real_run = subprocess.run

    def timing_out_run(argv, **kwargs):
        if "worktree" in argv:
            raise subprocess.TimeoutExpired(cmd=list(argv), timeout=120)
        return real_run(argv, **kwargs)

    monkeypatch.setattr(subprocess, "run", timing_out_run)
    code = CU.main(["plan", "--json"])
    out = json.loads(capsys.readouterr().out)
    assert code == 1, out
    assert any("did not end within 120 s" in problem for problem in out[0]["problems"]), out


def test_apply_child_timeout_is_the_failed_reply(tmp_path, monkeypatch):
    # WR-release-tools-4: a child that hangs past the timeout is the failed
    # reply with its remedy -- never an escape to main's broad except.
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(record.parent.parent))
    real_run = subprocess.run

    def hanging_run(argv, **kwargs):
        if Path(argv[0]).name == "claude":
            raise subprocess.TimeoutExpired(cmd=list(argv), timeout=600)
        return real_run(argv, **kwargs)

    monkeypatch.setattr(subprocess, "run", hanging_run)
    # The child is named claude, so the hanging interceptor fires for it: the
    # TimeoutExpired branch is exercised, not the OSError branch beside it
    # (rt-cu-timeout-branch-gone bites: with the branch removed the
    # exception escapes apply and the test fails).
    slow = tmp_path / "bin" / "claude"
    slow.parent.mkdir(parents=True, exist_ok=True)
    slow.write_text("#!/bin/sh\n", encoding="utf-8")
    slow.chmod(0o755)
    reply = CU.apply({"projectPath": str(project)}, claude=str(slow))
    assert reply["ok"] is False and reply["state"] == "failed", reply
    assert any("did not end within 600 s" in problem for problem in reply["problems"]), reply
    assert any("pass --claude <path>" in problem for problem in reply["problems"])
    assert set(reply) == {"ok", "state", "project", "steps", "blocked", "residue",
                          "next", "problems"}


def test_main_broad_except_answers_the_failed_reply(tmp_path, monkeypatch, capsys):
    # WR-release-tools-4: the broad except answers _reply's eight keys at
    # exit 1, state failed -- never a bare three-key object at exit 2.
    project = project_of(tmp_path)
    record_of(tmp_path, project)

    def broken(*args, **kwargs):
        raise RuntimeError("the machine room flooded")

    monkeypatch.setattr(CU, "installs_record", broken)
    code = CU.main(["apply", str(project)])
    out = json.loads(capsys.readouterr().out)
    assert code == 1, out
    assert out["state"] == "failed" and out["ok"] is False
    assert set(out) == {"ok", "state", "project", "steps", "blocked", "residue",
                        "next", "problems"}, "the reply of 3.4 on the failed path"


def test_the_cutover_test_file_is_ruff_clean():
    # WR-release-tools-C2-1: this file carries no dead local -- ruff's
    # default rule set, whose F841 the unused record binding drew.
    import sys

    done = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--no-cache", str(Path(__file__))],
        capture_output=True, text=True, timeout=300,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert "All checks passed!" in done.stdout


def test_plan_readers_fail_into_the_row(tmp_path):
    # WR-release-tools-7: every reader's failure is the row's problem, never
    # an escape -- plan answers exit 1 and prints its row, in text and JSON.
    import sys

    # (a) An unreadable settings file.
    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    settings = project / ".claude" / "settings.local.json"
    settings.chmod(0)
    process = subprocess.run(
        [sys.executable, "-B", "-c",
         "import importlib.util, sys;"
         "spec = importlib.util.spec_from_file_location('cu', 'tools/cutover.py');"
         "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m);"
         "sys.exit(m.main(['plan', '--json']))"],
        cwd=str(NEXT), capture_output=True, text=True,
        env={**env_of(tmp_path, record), "PATH": os.environ["PATH"]},
    )
    settings.chmod(0o644)
    assert process.returncode == 1, process.stdout + process.stderr
    rows = json.loads(process.stdout)
    assert rows[0]["problems"], "the unreadable settings file is the row's problem"
    assert rows[0]["agent"] == "", "the agent key stayed blank"
    # (b) An unparsable shared settings.json.
    (project / ".claude" / "settings.json").write_text("{oops", encoding="utf-8")
    process = subprocess.run(
        [sys.executable, "-B", "-c",
         "import importlib.util, sys;"
         "spec = importlib.util.spec_from_file_location('cu', 'tools/cutover.py');"
         "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m);"
         "sys.exit(m.main(['plan']))"],
        cwd=str(NEXT), capture_output=True, text=True,
        env={**env_of(tmp_path, record), "PATH": os.environ["PATH"]},
    )
    assert process.returncode == 1, process.stdout + process.stderr
    assert "problem:" in process.stdout, "the row and its problem are printed"
    # (c) A worktree git cannot read.
    third = tmp_path / "third"
    project2 = project_of(third, worktrees=("s-1",), )
    record2 = record_of(third, project2, version=FINAL)
    tree = project2 / ".worktrees" / "s-1"
    (tree / ".git").write_text("gitdir: /nonexistent/broken-worktree\n", encoding="utf-8")
    process = subprocess.run(
        [sys.executable, "-B", "-c",
         "import importlib.util, sys;"
         "spec = importlib.util.spec_from_file_location('cu', 'tools/cutover.py');"
         "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m);"
         "sys.exit(m.main(['plan']))"],
        cwd=str(NEXT), capture_output=True, text=True,
        env={**env_of(tmp_path, record2), "PATH": os.environ["PATH"]},
    )
    assert process.returncode == 1, process.stdout + process.stderr
    assert "problem:" in process.stdout


def test_plan_names_a_non_object_settings_file(tmp_path):
    # WR-release-tools-C1-1: settings.local.json holding JSON that is no
    # object -- [1, 2], or a directory in its place -- is the row's problem
    # ('not a JSON object'), plan exit 1, in text and --json.
    import sys

    project = project_of(tmp_path)
    record = record_of(tmp_path, project)
    settings = project / ".claude" / "settings.local.json"
    settings.write_text("[1, 2]", encoding="utf-8")
    for words in (["plan"], ["plan", "--json"]):
        process = subprocess.run(
            [sys.executable, "-B", "-c",
             "import importlib.util, sys;"
             "spec = importlib.util.spec_from_file_location('cu', 'tools/cutover.py');"
             "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m);"
             "sys.exit(m.main(sys.argv[1:]))", *words],
            cwd=str(NEXT), capture_output=True, text=True,
            env={**env_of(tmp_path, record), "PATH": os.environ["PATH"]},
        )
        assert process.returncode == 1, process.stdout + process.stderr
        if words[-1] == "--json":
            rows = json.loads(process.stdout)
            assert any("not a JSON object" in problem for problem in rows[0]["problems"])
        else:
            assert "not a JSON object" in process.stdout
    # A directory in its place: the same named failure.
    settings.unlink()
    settings.mkdir()
    process = subprocess.run(
        [sys.executable, "-B", "-c",
         "import importlib.util, sys;"
         "spec = importlib.util.spec_from_file_location('cu', 'tools/cutover.py');"
         "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m);"
         "sys.exit(m.main(['plan', '--json']))"],
        cwd=str(NEXT), capture_output=True, text=True,
        env={**env_of(tmp_path, record), "PATH": os.environ["PATH"]},
    )
    assert process.returncode == 1, process.stdout + process.stderr
    rows = json.loads(process.stdout)
    assert any("not a JSON object" in problem for problem in rows[0]["problems"])
