"""Package K3b unit: the lines of the two ``sh`` blocks run as printed, and
the retire command the research skill's message names (plan
``rewrite/plans/widen/wave-3/skills-tools.md`` sections 2, 7, c1 to c3).

- c1: each observe block line, read from the file, is one ``sh -c`` call in a
  project whose root holds a space and ``é``, against the docker double; one
  JSON object comes back, the keys of the file's own step-4 relay are on it,
  and the exit codes are the ones steps 5 and 6 say. The relay keys are read
  from the file, so a renamed key is a failing test; the stack's own foreign
  message names the person-only ``vsdd obs up --adopt``.
- c2: the export block lines against the engine doubles: the ``--css`` line
  renders the source named with a space, ``é`` and ``[v1]*`` with a css path
  of its own; the not-set-up refusal whose text after ``again: `` is corpus
  entry 17; the out line without ``--replace`` refuses an existing target
  with its bytes unchanged, and the same line with ``--replace`` replaces.
- c3: the retire line of M1, run as printed through ``sh -c`` with its single
  quotes: a research report goes, a story file does not.

No test starts Docker, Node or a session, and no test reads ``rewrite/spec``.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

from tests.hooks.test_ordinary_commands import corpus
from tests.unit import test_export_support as export_support
from tests.unit import test_observe_support as observe_support
from tests.unit.test_registers_ideas_support import BIN_VSDD, environ_for, project as rooted_project
from vsdd.observe import stack

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
SKILLS = PLUGIN / "skills"

SOURCE_NAME = "my docs/rapport é [v1]*.md"


# ---------------------------------------------------------------------------
# the one reader of the shipped skill files in this file: the fenced blocks


def _skill_text(name: str, skills: Path | None = None) -> str:
    return ((skills or SKILLS) / name / "SKILL.md").read_text(encoding="utf-8")


def _block_lines(name: str, skills: Path | None = None) -> list[str]:
    text = _skill_text(name, skills)
    lines = text.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        if lines[i].lstrip().startswith("```sh"):
            i += 1
            while i < len(lines) and not lines[i].lstrip().startswith("```"):
                out.append(lines[i])
                i += 1
        i += 1
    return [line for line in out if line.strip()]


def _m1_command(skills: Path | None = None) -> str:
    line = [ln for ln in _skill_text("research", skills).split("\n") if ln.startswith("If the `SUPERSEDED`")]
    assert line, "the research skill carries no M1 line"
    found = re.search(r"vsdd retire '<path>'", line[0])
    assert found, "M1 does not carry the retire command"
    return line[0].split("terminal: ", 1)[1]


def _relay_groups(skills: Path | None = None) -> dict[str, tuple[tuple[str, ...], tuple[str, ...]]]:
    """The relay of the observe file's step 4, read from the file: for each
    command word, the key spans of its segment. ``register`` and
    ``unregister`` share a segment, as do ``down`` and ``reset``."""
    text = _skill_text("observe", skills)
    line = [ln for ln in text.split("\n") if ln.startswith("4. Relay:")][0]
    body = line.split("Relay:", 1)[1]  # `command`: `key`, `key`; ... -- the colon of each segment stays
    alternates = {"added", "removed"}
    groups: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {}
    for segment in body.split(";"):
        left, _, right = segment.partition(":")
        commands = re.findall(r"`([^`]+)`", left)
        keys = re.findall(r"`([^`]+)`", right)
        for command in commands:
            groups[command] = (
                tuple(k for k in keys if k not in alternates),
                tuple(k for k in keys if k in alternates),
            )
    return groups


# ---------------------------------------------------------------------------
# c1: the observe block


def _obs_envelope(code: int, stdout: str) -> dict:
    """One JSON object: the whole standard output of an ``obs`` call."""
    objects = stdout.strip()
    assert objects, f"no JSON on stdout (exit {code})"
    return json.loads(objects)


@pytest.fixture()
def obs(tmp_path):
    """A project at ``pro j é``; the template environment with the plugin's
    ``bin`` first on ``PATH``, then the support's wrappers and the docker
    double."""
    root = tmp_path / "pro j é"
    (root / ".factory").mkdir(parents=True)
    (root / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    tool = observe_support.tool_dir(tmp_path / "tools")
    env = observe_support.make_environ(tmp_path / "home")
    env["PATH"] = f"{PLUGIN / 'bin'}:{tool}"  # the plugin's bin, then the support's
    env["DOUBLE_LOG"] = str(tmp_path / "double.log")
    env["DOUBLE_LS"] = str(tmp_path / "ls.json")
    env["DOUBLE_PS"] = str(tmp_path / "ps.txt")
    Path(env["DOUBLE_LOG"]).touch()
    return root, env


def _obs_run(root: Path, env: dict, line: str, path: str | None = None) -> tuple[int, dict, str]:
    run_line = line.replace("'<path>'", f"'{path}'") if path is not None else line
    proc = subprocess.run(["sh", "-c", run_line], cwd=str(root), env=env,
                          capture_output=True, text=True, timeout=120)
    return proc.returncode, _obs_envelope(proc.returncode, proc.stdout), proc.stderr


def test_observe_lines(tmp_path, obs):
    """c1: every block line, run as printed, answers one JSON object with
    the relay keys of the file's own step 4; the exit codes of steps 5 and
    6; the telemetry conflict and its ``--replace`` second run."""
    root, env = obs
    lines = _block_lines("observe")
    assert len(lines) == 12, lines
    relay = _relay_groups()

    def assert_relay(command: str, payload: dict) -> None:
        keys, alternates = relay[command]
        missing = [key for key in keys if key not in payload]
        assert not missing, (command, missing, payload)
        if alternates:
            assert any(key in payload for key in alternates), (command, payload)

    # line 1, nothing running: exit 1 is an answer (step 5)
    code, payload, err = _obs_run(root, env, lines[0])
    assert code == 1, (payload, err)
    assert_relay("status", payload)
    # line 2, up: ok true, projects with state (steps 3 and 4)
    code, payload, err = _obs_run(root, env, lines[1])
    assert code == 0, (payload, err)
    assert payload["ok"] is True, (payload, err)
    assert payload["projects"] and all("state" in project for project in payload["projects"]), payload
    # step 3: the dashboard line follows, and its url is given -- the relay
    # of the file's own step 4, which names `dashboard`: `url`
    code, payload, err = _obs_run(root, env, lines[4])
    assert code == 0, (payload, err)
    assert_relay("dashboard", payload)
    # line 3, down: compose_exit (step 4)
    code, payload, err = _obs_run(root, env, lines[2])
    assert code == 0, (payload, err)
    assert_relay("down", payload)
    # line 4, logs: lines
    code, payload, err = _obs_run(root, env, lines[3])
    assert code == 0, (payload, err)
    assert_relay("logs", payload)
    # line 6, list: projects
    code, payload, err = _obs_run(root, env, lines[5])
    assert code == 0, (payload, err)
    assert_relay("list", payload)
    # lines 7 and 8, register and unregister of the project's own path
    code, payload, err = _obs_run(root, env, lines[6], path=str(root))
    assert code == 0, (payload, err)
    assert_relay("register", payload)
    code, payload, err = _obs_run(root, env, lines[7], path=str(root))
    assert code == 0, (payload, err)
    assert_relay("unregister", payload)
    # line 9, telemetry: a differing value stands; exit 1 with conflicts, the
    # settings file byte for byte what it was (step 5); then the --replace
    # line runs on the person's behalf: exit 0
    settings = root / ".claude" / "settings.local.json"
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(json.dumps({"env": {"CLAUDE_CODE_ENABLE_TELEMETRY": "0"}}), encoding="utf-8")
    before = settings.read_bytes()
    code, payload, err = _obs_run(root, env, lines[8])
    assert code == 1, (payload, err)
    assert payload["conflicts"] and all("key" in row and "found" in row for row in payload["conflicts"]), payload
    assert settings.read_bytes() == before
    code, payload, err = _obs_run(root, env, lines[10])
    assert code == 0, (payload, err)
    assert_relay("telemetry", payload)
    # line 10, --off after the replace: exit 0
    code, payload, err = _obs_run(root, env, lines[9])
    assert code == 0, (payload, err)
    assert_relay("telemetry", payload)
    # line 12, reset, the record present from up: exit 0
    code, payload, err = _obs_run(root, env, lines[11])
    assert code == 0, (payload, err)
    assert_relay("reset", payload)
    # step 6: exit 2 shows error
    env2 = dict(env, DOUBLE_EXIT="5")
    code, payload, err = _obs_run(root, env2, lines[0])
    assert code == 2, (payload, err)
    assert "error" in payload, payload
    # the break's own guard: the relay map was read from the file, so a
    # renamed key in step 4 shifts the expectation and fails the test
    statuses = _relay_groups()
    assert "owner" in statuses["status"][0], statuses
    # step 7 relays the stack's own message, and the stack's M1 names the
    # person-only form: a rewording that drops it fails here
    assert "vsdd obs up --adopt" in stack.foreign_message({"ConfigFiles": "legacy.yml"}), (
        stack.M1_FOREIGN,
    )
    assert "vsdd obs up --adopt" in stack.M1_FOREIGN, stack.M1_FOREIGN


def test_observe_relay_read_from_file_breaks_when_renamed(tmp_path):
    """The break of c1, applied in a scratch copy of the skill file: step 4
    with ``owner`` renamed demands a key no answer carries, so the c1
    assertion fails."""
    skills = tmp_path / "skills"
    shutil_copy_skill("observe", skills)
    text = (skills / "observe" / "SKILL.md").read_text(encoding="utf-8")
    assert "`owner`" in text
    (skills / "observe" / "SKILL.md").write_text(text.replace("`owner`", "`owmer`", 1), encoding="utf-8")
    groups = _relay_groups(skills)
    assert "owmer" in groups["status"][0] and "owner" not in groups["status"][0]


def shutil_copy_skill(name: str, skills: Path) -> None:
    """One skill folder copied under ``skills``."""
    import shutil

    shutil.copytree(SKILLS / name, skills / name)


# ---------------------------------------------------------------------------
# c2: the export block


def _corpus_entry_17() -> str:
    for entry in corpus():
        if entry["name"] == "skills-tools-17":
            return entry["command"]
    raise AssertionError("corpus entry skills-tools-17 is absent")


def _export_project(tmp_path: Path) -> Path:
    root = tmp_path / "ex pört"
    (root / ".factory").mkdir(parents=True)
    (root / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    (root / "my docs").mkdir()
    (root / SOURCE_NAME).write_text("# Rapport é\n\nTexte à imprimer.\n", encoding="utf-8")
    return root


def _export_env(tmp: Path) -> dict:
    """The export support's launcher environment with the plugin's ``bin``
    first, so the bare ``vsdd`` of a block line resolves."""
    env = export_support.launcher_env(tmp)
    env["PATH"] = f"{PLUGIN / 'bin'}:{env['PATH']}"
    return env


def _export_run(root: Path, env: dict, line: str) -> tuple[int, dict, str]:
    proc = subprocess.run(["sh", "-c", line], cwd=str(root), env=env,
                          capture_output=True, text=True, timeout=120)
    payload = json.loads(proc.stdout.strip()) if proc.stdout.strip() else {}
    return proc.returncode, payload, proc.stderr


def test_export_lines(tmp_path):
    """c2: the block lines run as printed. The ``--css`` line meets the
    not-set-up refusal: exit 2, step 4's phrase, the remedy of corpus entry
    17; after the set-up the same command runs again, exit 0 and rendered
    (1.4 W6, step 4's ``then the first command again``) -- the rerun's
    environment follows the double's installed marker, which only the
    set-up form writes, so the set-up line is what the rerun measures
    (WR-skills-tools-C1-2). The out line
    without ``--replace`` refuses an existing target with its bytes
    unchanged, and the same line with ``--replace`` replaces."""
    root = _export_project(tmp_path)
    env = _export_env(tmp_path)
    lines = _block_lines("export-pdf")
    assert len(lines) == 3, lines
    plain_line, css_line, out_line = lines
    first = plain_line.replace("<markdown file>", SOURCE_NAME)

    # not set up, on the css line: exit 2, step 4's phrase; the text after
    # `again: ` is entry 17
    (root / "my docs" / "house é.css").write_text("body { color: black; }\n", encoding="utf-8")
    second = css_line.replace("<markdown file>", SOURCE_NAME).replace(
        "<css file>", "my docs/house é.css"
    )
    env_setup = dict(_export_env(tmp_path), DOUBLE_MODE="not_setup")
    code, payload, err = _export_run(root, env_setup, second)
    assert code == 2, (payload, err)
    error = payload.get("error", "")
    assert "is not set up on this machine" in error, (payload, err)
    after_again = error.split("again: ", 1)[1] if "again: " in error else ""
    assert after_again.strip() == _corpus_entry_17(), (after_again, _corpus_entry_17())

    # the double's not-set-up state is not the environment's choice: its
    # set-up form (`npx -y`) alone writes the installed marker, and a render
    # runs `npx --no --`, so after the refusal the marker is absent
    # (WR-skills-tools-C1-2)
    installed = Path(env_setup["DOUBLE_STATE"]) / "installed"
    assert not installed.exists(), installed

    # the set-up command (entry 17) runs, then the refused command again:
    # exit 0, rendered, the default target there. The rerun's environment
    # follows the marker, not a mode of its own: with the set-up line
    # dropped the marker stays absent, the rerun is refused again, and the
    # assertion under this comment fails -- the break.
    env_ok = _export_env(tmp_path)
    setup_line = _corpus_entry_17()
    proc = subprocess.run(["sh", "-c", setup_line], cwd=str(root), env=env_ok,
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    rerun_env = env_ok if installed.exists() else env_setup
    code, payload, err = _export_run(root, rerun_env, second)
    assert code == 0, (payload, err)
    assert payload["rendered"] is True, (payload, err)
    target = Path(payload["output"])
    assert target.is_file(), payload

    # the plain line on the existing target, no --replace: exit 2, its
    # phrase, bytes unchanged
    bytes_before = target.read_bytes()
    code, payload, err = _export_run(root, env, first)
    assert code == 2, (payload, err)
    assert "exists; nothing was written" in payload.get("error", ""), (payload, err)
    assert target.read_bytes() == bytes_before

    # the out line without --replace renders the new target; on the existing
    # target again it refuses with the bytes unchanged; with --replace it
    # replaces
    (root / "build").mkdir(exist_ok=True)
    third = out_line.replace("<markdown file>", SOURCE_NAME).replace("<pdf file>", "build/r.pdf")
    code, payload, err = _export_run(root, env, third)
    assert code == 0, (payload, err)
    assert payload["rendered"] is True, (payload, err)
    replaced = Path(payload["output"])
    assert replaced.is_file() and replaced.parent.name == "build" and replaced.name == "r.pdf", payload
    bytes_before = replaced.read_bytes()
    code, payload, err = _export_run(root, env, third)
    assert code == 2, (payload, err)
    assert "exists; nothing was written" in payload.get("error", ""), (payload, err)
    assert replaced.read_bytes() == bytes_before
    with_replace = third.replace(" --json", " --replace --json")
    code, payload, err = _export_run(root, env, with_replace)
    assert code == 0, (payload, err)
    assert payload["rendered"] is True, (payload, err)


# ---------------------------------------------------------------------------
# c3: the retire command of M1


def test_retire_line(tmp_path):
    """c3: M1's line, run as printed through ``sh -c`` with its single
    quotes, deletes a research report and refuses a story file untouched."""
    root = rooted_project(tmp_path)
    report = root / ".factory" / "research" / "2026-11-01-old report é.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("# old\n", encoding="utf-8")
    command = _m1_command()
    assert command == "vsdd retire '<path>'", command
    story = root / ".factory" / "stories" / "S-9.01.md"
    story.parent.mkdir(parents=True, exist_ok=True)
    story.write_text("# S-9.01\n", encoding="utf-8")

    def retire(path: str):
        line = command.replace("<path>", path)
        env = environ_for(root)
        env["PATH"] = f"{BIN_VSDD.parent}:{env['PATH']}"  # the bare vsdd of the printed line
        proc = subprocess.run(
            ["sh", "-c", line],
            cwd=str(root), env=env, capture_output=True, text=True, timeout=120,
        )
        payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
        return proc.returncode, payload, proc.stderr

    code, payload, err = retire(str(report))
    assert code == 0, (payload, err)
    assert payload["class"] == "research", (payload, err)
    assert not report.exists(), payload
    code, payload, err = retire(str(story))
    assert code == 1, (payload, err)
    assert payload["code"] == "not_deletable", (payload, err)
    assert story.exists() and story.read_text(encoding="utf-8") == "# S-9.01\n"
