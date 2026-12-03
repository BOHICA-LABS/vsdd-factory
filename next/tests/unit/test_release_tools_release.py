"""The release tool on scratch repositories (plan release-tools.md 3.1, 3.2,
5.2; the rl tests). Every scratch repository is a git work tree of its own
under ``tmp_path``, with the real ``plugin.json``, the real
``checks_origin.py`` and a changelog the test writes; the Claude Code the
tool asks for is the tracked double, printed at ``9.9.9``. No tag, push or
release leaves ``tmp_path``."""

from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]

_spec = importlib.util.spec_from_file_location("vsdd_release_tool", NEXT / "tools" / "release.py")
RL = importlib.util.module_from_spec(_spec)
assert _spec is not None and _spec.loader is not None
_spec.loader.exec_module(RL)

_sl_spec = importlib.util.spec_from_file_location(
    "vsdd_shipped_lint_rl", NEXT / "tests" / "lint" / "shipped_lint.py"
)
SL = importlib.util.module_from_spec(_sl_spec)
assert _sl_spec is not None and _sl_spec.loader is not None
_sl_spec.loader.exec_module(SL)

DOUBLE = NEXT / "tests" / "doubles" / "claude_plugin" / "claude"
NEW = "9.9.9"  # a version no release has (RP 2.5)
OLD = "0.9.9"
CURRENT = "1.0.0"

CHANGELOG = """\
# Changelog

## [Unreleased]
- fixed the widget

## 0.9.9 — 2026-01-01
- the last of the candidate line
"""


def _git(root: Path, *arguments: str) -> None:
    subprocess.run(["git", *arguments], cwd=str(root), check=True, capture_output=True)


def _double(tmp_path: Path, version: str = NEW) -> str:
    """The tracked double, told to answer ``--version`` with ``version``."""
    wrapper = tmp_path / "bin" / "claude"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        "#!/bin/sh\n"
        f'if [ "$1" = "--version" ]; then echo "{version} (Claude Code)"; exit 0; fi\n'
        f'exec "{DOUBLE}" "$@"\n',
        encoding="utf-8",
    )
    wrapper.chmod(0o755)
    return str(wrapper)


def repo(tmp_path: Path, *, changelog: str = CHANGELOG, version: str = CURRENT,
         name: str = "repo") -> Path:
    """One scratch release repository: git, plugin.json, changelog, the real CO."""
    root = tmp_path / name
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "release@example.test")
    _git(root, "config", "user.name", "Release Test")
    manifest = NEXT / "plugins" / "vsdd-factory" / ".claude-plugin" / "plugin.json"
    text = manifest.read_text(encoding="utf-8")
    import re

    text = re.sub(r'(?m)^(\s*"version": )"([^"]+)"', fr'\g<1>"{version}"', text, count=1)
    target = root / "plugins" / "vsdd-factory" / ".claude-plugin"
    target.mkdir(parents=True)
    (target / "plugin.json").write_text(text, encoding="utf-8")
    (root / "CHANGELOG.md").write_text(changelog, encoding="utf-8")
    origin = NEXT / "plugins" / "vsdd-factory" / "py" / "vsdd" / "doctor" / "checks_origin.py"
    doctor = root / "plugins" / "vsdd-factory" / "py" / "vsdd" / "doctor"
    doctor.mkdir(parents=True)
    (doctor / "checks_origin.py").write_text(origin.read_text(encoding="utf-8"), encoding="utf-8")
    (root / "README.md").write_text("# scratch\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "scratch release repository")
    return root


def run(root: Path, *argv: str):
    return RL.main([*argv, "--root", str(root)])


def _current_version(root: Path) -> str:
    import re

    text = (root / "plugins" / "vsdd-factory" / ".claude-plugin" / "plugin.json").read_text()
    return re.search(r'"version": "([^"]+)"', text).group(1)  # type: ignore[union-attr]


def _tested(root: Path) -> str:
    text = (root / "plugins" / "vsdd-factory" / "py" / "vsdd" / "doctor" / "checks_origin.py").read_text()
    return RL.TESTED_RE.search(text).group(1)  # type: ignore[union-attr]


# ------------------------------------------------------------------- prepare


RESULT_KEYS = {"ok", "state", "version", "tag", "date", "tested_through", "files", "problems"}


def test_prepare_writes_the_three_files(tmp_path, capsys):
    root = repo(tmp_path)
    code = run(root, "prepare", "1.0.1", "--claude", _double(tmp_path), "--date", "2026-12-02")
    out = json.loads(capsys.readouterr().out)
    assert code == 0 and out["ok"] is True and out["state"] == "prepared"
    assert set(out) == RESULT_KEYS, "the interface of 3.1 on the prepared path"
    assert out["version"] == "1.0.1" and out["tag"] == "vsdd-factory--v1.0.1"
    assert out["date"] == "2026-12-02" and out["tested_through"] == NEW
    assert out["files"] == {"plugin_json": "written", "changelog": "written",
                            "tested_through": "written"}
    assert _current_version(root) == "1.0.1"
    text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    unreleased = lines.index("## [Unreleased]")
    heading = lines.index("## 1.0.1 — 2026-12-02")
    assert heading == unreleased + 1, "the version heading goes under '## [Unreleased]'"
    assert lines[heading + 1] == "", "the Keep a Changelog blank line under the new heading"
    assert "- fixed the widget" in lines[heading + 2:], "the entries stand under the new heading"
    assert _tested(root) == NEW
    # The written heading passes the shipped lint (rl::heading_tie).
    assert SL.changelog_problems(text, "1.0.1", tagged=True, complete=True) == []


def test_prepare_takes_the_date_keyword_of_the_plan(tmp_path, capsys):
    # The interface of 3.1: prepare(root, version, *, claude, date=None).
    root = repo(tmp_path)
    result = RL.prepare(root, "1.0.1", claude=_double(tmp_path), date="2026-12-02")
    assert result["ok"] is True and result["date"] == "2026-12-02"
    text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## 1.0.1 — 2026-12-02" in text


def test_prepare_rerun_is_already_and_rewrites_the_line_alone(tmp_path, capsys):
    root = repo(tmp_path)
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 0
    first = json.loads(capsys.readouterr().out)
    assert first["files"] == {"plugin_json": "written", "changelog": "written",
                              "tested_through": "written"}
    # Again, the same Claude Code: the other two already, the line already,
    # and the state is 'already' (WR-release-tools-3).
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 0
    again = json.loads(capsys.readouterr().out)
    assert again["state"] == "already"
    assert set(again) == RESULT_KEYS
    assert again["files"] == {"plugin_json": "already", "changelog": "already",
                              "tested_through": "already"}
    # Again, another Claude Code: the line alone is rewritten (RP 2.3 (b)).
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path, "8.8.8")) == 0
    third = json.loads(capsys.readouterr().out)
    assert third["state"] == "prepared", "a file written is a prepared run"
    assert third["files"] == {"plugin_json": "already", "changelog": "already",
                              "tested_through": "written"}
    assert _tested(root) == "8.8.8" and _current_version(root) == "1.0.1"


def test_prepare_when_nothing_is_released_yet(tmp_path, capsys):
    # D6: 1.0.0, nothing released, one entry: written, plugin_json already.
    root = repo(tmp_path, changelog="# Changelog\n\n## [Unreleased]\n- fixed the widget\n")
    assert run(root, "prepare", "1.0.0", "--claude", _double(tmp_path)) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True and out["state"] == "prepared"
    assert out["files"]["changelog"] == "written"
    assert out["files"]["plugin_json"] == "already"


_RELEASED = (
    "# Changelog\n\n## [Unreleased]\n- fixed the widget\n\n"
    "## 1.0.0 — 2026-11-01\n- the 1.0.0 release\n"
)
_RELEASED_09 = (
    "# Changelog\n\n## [Unreleased]\n- fixed the widget\n\n"
    "## 0.9.9 — 2026-10-01\n- the last of the candidate line\n"
)
_RELEASED_109 = (
    "# Changelog\n\n## [Unreleased]\n- fixed the widget\n\n"
    "## 1.0.9 — 2026-11-09\n- the nine\n"
)
_RELEASED_1010 = (
    "# Changelog\n\n## [Unreleased]\n- fixed the widget\n\n"
    "## 1.0.10 — 2026-11-10\n- the ten\n"
)
_RELEASED_1010_09 = (
    "# Changelog\n\n## [Unreleased]\n- fixed the widget\n\n"
    "## 1.0.10 — 2026-11-10\n- the ten\n\n## 1.0.9 — 2026-11-09\n- the nine\n"
)
_STAGED_101 = (
    "# Changelog\n\n## [Unreleased]\n- fixed the widget\n\n"
    "## 1.0.1 — 2026-12-01\n- the staged section\n\n## 1.0.0 — 2026-11-01\n- the 1.0.0 release\n"
)


@pytest.mark.parametrize(
    "changelog,plugin,version,expect",
    [
        # D6's seven rows on a fixture with 1.0.0 released.
        ("_RELEASED", "1.0.0", "1.0.1", "written"),        # 1.0.1 over one entry
        ("_STAGED_101", "1.0.1", "1.0.1", "already"),      # with ## 1.0.1 there
        ("# Changelog\n\n## [Unreleased]\n\n## 1.0.0 — 2026-11-01\n", "1.0.0", "1.0.1", "R4"),
        ("# Changelog\n\nno headings at all\n", "1.0.0", "1.0.1", "R3"),
        ("_RELEASED", "0.9.9", "1.0.0", "R1"),             # 1.0.0 over released 1.0.0
        ("_RELEASED", "1.0.0", "0.9.9", "R1"),             # 0.9.9 over released 1.0.0
        ("_RELEASED_09", "0.9.9", "1.0.10", "written"),    # 1.0.10 over 1.0.9
        ("_RELEASED_109", "1.0.9", "1.0.10", "written"),   # 1.0.10 over 1.0.9, as versions
        ("_RELEASED_1010", "1.0.9", "1.0.9", "R1"),        # 1.0.9 over a released 1.0.10
        # WR-release-tools-C2-5: the newest released heading is picked by
        # version order, not by the strings -- '1.0.9' sorts above '1.0.10'.
        ("_RELEASED_1010_09", "1.0.9", "1.0.10", "R1"),    # 1.0.10 over the released 1.0.10
        ("_RELEASED_1010_09", "1.0.9", "1.0.11", "written"),  # the remedy: 1.0.11 over 1.0.10
        ("# Changelog\n\n## [Unreleased]\n- fixed the widget\n", "1.0.0", "1.0.0", "written"),
        # The other R1 branch of 3.1: below the version plugin.json holds.
        ("# Changelog\n\n## [Unreleased]\n- fixed the widget\n", "1.2.3", "1.0.0", "R1"),
    ],
)
def test_changelog_rules_d6(tmp_path, capsys, changelog, plugin, version, expect):
    """D6's changelog rule, one parametrised table (WR-release-tools-12).
    The 1.0.0-over-released-1.0.0 row is the checkout whose changelog carries
    the released heading while the promotion stands behind it: plugin.json
    holds 0.9.9, and no tag is local here."""
    named = globals().get(changelog)
    changelog = named if named is not None else changelog
    root = repo(tmp_path, changelog=changelog, version=plugin)
    code = run(root, "prepare", version, "--claude", _double(tmp_path))
    out = json.loads(capsys.readouterr().out)
    assert set(out) == RESULT_KEYS
    if expect in ("R1", "R3", "R4"):
        assert code == 1 and out["state"] == "refused"
        assert any(expect in line for line in out["problems"]), out["problems"]
        assert all(value == "unchanged" for value in out["files"].values())
    else:
        assert code == 0 and out["ok"] is True, out["problems"]
        assert out["files"]["changelog"] == expect, out["files"]


def test_releasing_a_released_version_again_is_R1(tmp_path, capsys):
    # WR-release-tools-12 (b): the version's own heading is dropped from the
    # newest comparison only while plugin.json holds the version and its tag
    # does not exist. With the tag standing the version is released: prepare
    # <v> again is R1, not prepared.
    root = repo(tmp_path, changelog=_RELEASED, version="1.0.0")
    _git(root, "tag", "-a", "vsdd-factory--v1.0.0", "-m", "released")
    assert run(root, "prepare", "1.0.0", "--claude", _double(tmp_path)) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["state"] == "refused"
    assert any("R1" in line for line in out["problems"]), out["problems"]
    assert all(value == "unchanged" for value in out["files"].values())


def test_prepare_rewrites_only_the_version_line(tmp_path, capsys):
    # Plan 7's 'a second line of plugin.json rewritten', reworded to a form
    # that can bite (WR-release-tools-20): _plugin_version's one-version-line
    # refusal bars a second version line before the edit, so the planted
    # offence is another line that merely carries the key's name -- the
    # anchored rewrite must leave it standing.
    root = repo(tmp_path)
    manifest = root / "plugins" / "vsdd-factory" / ".claude-plugin" / "plugin.json"
    manifest.write_text('  // "version": "8.8.8",\n' + manifest.read_text(encoding="utf-8"),
                        encoding="utf-8")
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["files"]["plugin_json"] == "written", out["files"]
    text = manifest.read_text(encoding="utf-8")
    assert '"version": "1.0.1"' in text, "the version line is rewritten"
    assert '// "version": "8.8.8",' in text, "no other line is rewritten"


def test_prepare_refusals_carry_their_remedy(tmp_path, capsys):
    # R1: below the newest released heading.
    root = repo(tmp_path, name="r1")
    assert run(root, "prepare", OLD, "--claude", _double(tmp_path)) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["state"] == "refused" and out["files"]["changelog"] == "unchanged"
    assert any("R1" in line and "choose a higher version" in line for line in out["problems"])
    # The remedy of R1: a higher version is accepted.
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 0
    capsys.readouterr()

    # R2: the tag exists; the remedy is a higher version.
    root = repo(tmp_path, name="r2")
    _git(root, "tag", "-a", "vsdd-factory--v1.0.1", "-m", "taken")
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 1
    out = json.loads(capsys.readouterr().out)
    assert any("R2" in line for line in out["problems"])
    assert run(root, "prepare", "1.0.2", "--claude", _double(tmp_path)) == 0
    capsys.readouterr()

    # R3: neither heading; the remedy writes the entries under Unreleased.
    root = repo(tmp_path, changelog="# Changelog\n\nno headings at all\n", name="r3")
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 1
    out = json.loads(capsys.readouterr().out)
    assert any("R3" in line for line in out["problems"])
    (root / "CHANGELOG.md").write_text(
        "## [Unreleased]\n- fixed the widget\n", encoding="utf-8"
    )
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 0
    capsys.readouterr()

    # R4: the heading without an entry; the remedy writes one.
    root = repo(tmp_path, changelog="## [Unreleased]\n## 0.9.9 — 2026-01-01\n", name="r4")
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 1
    out = json.loads(capsys.readouterr().out)
    assert any("R4" in line for line in out["problems"])
    (root / "CHANGELOG.md").write_text(
        "## [Unreleased]\n- fixed the widget\n## 0.9.9 — 2026-01-01\n", encoding="utf-8"
    )
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 0
    capsys.readouterr()

    # R5: no version from the binary; the remedy passes --claude <path>.
    root = repo(tmp_path, name="r5")
    assert run(root, "prepare", "1.0.1", "--claude", str(tmp_path / "no-such-claude")) == 1
    out = json.loads(capsys.readouterr().out)
    assert any("R5" in line and "--claude" in line for line in out["problems"])
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 0
    capsys.readouterr()

    # R6: below the roster's floor; the remedy updates Claude Code.
    root = repo(tmp_path, name="r6")
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path, "0.1.2")) == 1
    out = json.loads(capsys.readouterr().out)
    assert any("R6" in line and "update Claude Code" in line for line in out["problems"])
    floor = RL._min_claude_code()
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path, floor)) == 0


def test_prepare_refused_changes_nothing(tmp_path, capsys):
    root = repo(tmp_path)

    def work():
        return {
            path: path.read_bytes()
            for path in root.rglob("*")
            if path.is_file() and ".git" not in path.parts
        }

    before = work()
    run(root, "prepare", OLD, "--claude", _double(tmp_path))
    capsys.readouterr()
    assert before == work(), "a refusal leaves every file unchanged"


def test_prepare_survives_a_kill_between_writes(tmp_path, capsys, monkeypatch):
    root = repo(tmp_path)
    good = RL._atomic_write
    state = {"writes": 0, "paths": []}

    def dying_write(path, text):
        state["writes"] += 1
        state["paths"].append(str(path))
        if state["writes"] == 2:  # a kill after the second of the three writes
            raise KeyboardInterrupt
        good(path, text)

    monkeypatch.setattr(RL, "_atomic_write", dying_write)
    with pytest.raises(KeyboardInterrupt):
        run(root, "prepare", "1.0.1", "--claude", _double(tmp_path))
    assert state["writes"] == 2
    # Each of the three products is written through the temporary file and
    # the rename: plugin.json's write is among those the kill interrupted.
    assert any(p.endswith("plugin.json") for p in state["paths"]), state["paths"]
    monkeypatch.undo()

    # The same command, run again, finishes what the kill left open.
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["state"] == "prepared"
    assert _current_version(root) == "1.0.1"
    assert _tested(root) == NEW
    text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## 1.0.1" in text and "## [Unreleased]" in text
    assert text.count("## 1.0.1 —") == 1, "the heading is written once, not twice"


def test_the_line_replace_is_exactly_one(tmp_path, capsys):
    # rl::corrupt: a second TESTED_THROUGH line is unmeasured, and main
    # answers an object and never raises.
    root = repo(tmp_path)
    origin = root / "plugins" / "vsdd-factory" / "py" / "vsdd" / "doctor" / "checks_origin.py"
    origin.write_text(origin.read_text(encoding="utf-8") + '\nTESTED_THROUGH = "2.0.0"\n',
                      encoding="utf-8")
    code = run(root, "prepare", "1.0.1", "--claude", _double(tmp_path))
    out = json.loads(capsys.readouterr().out)
    assert code == 2 and out["state"] == "unmeasured"
    assert _current_version(root) == CURRENT, "nothing was written"


def test_the_commented_line_is_not_the_constant(tmp_path, capsys):
    # WR-release-tools-16: a comment holding the line's text is not the line.
    # The real line stays empty, so the constant is still written; 'already'
    # is decided by the matched group, never by a substring.
    root = repo(tmp_path)
    origin = root / "plugins" / "vsdd-factory" / "py" / "vsdd" / "doctor" / "checks_origin.py"
    origin.write_text(
        '# The line, by way of example: TESTED_THROUGH = "%s"\n'
        'TESTED_THROUGH = ""\n' % NEW,
        encoding="utf-8",
    )
    code = run(root, "prepare", "1.0.1", "--claude", _double(tmp_path))
    out = json.loads(capsys.readouterr().out)
    assert code == 0, out["problems"]
    assert out["files"]["tested_through"] == "written"
    assert _tested(root) == NEW
    # And once the real line holds the version: already, the file untouched.
    before = origin.read_bytes()
    code = run(root, "prepare", "1.0.1", "--claude", _double(tmp_path))
    out = json.loads(capsys.readouterr().out)
    assert code == 0 and out["files"]["tested_through"] == "already"
    assert origin.read_bytes() == before


def test_unmeasured_rows(tmp_path, capsys):
    # A file absent; no work tree; not exactly one version line.
    root = repo(tmp_path, name="absent")
    (root / "CHANGELOG.md").unlink()
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 2
    out = json.loads(capsys.readouterr().out)
    assert out["state"] == "unmeasured"
    assert set(out) == RESULT_KEYS, "the unmeasured answer carries the interface's keys"
    assert "CHANGELOG" in out["problems"][0]

    plain = tmp_path / "plain"
    plain.mkdir()
    assert run(plain, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 2
    out = json.loads(capsys.readouterr().out)
    assert out["state"] == "unmeasured"

    root = repo(tmp_path, name="twice")
    manifest = root / "plugins" / "vsdd-factory" / ".claude-plugin" / "plugin.json"
    manifest.write_text(
        manifest.read_text(encoding="utf-8") + '\n  "version": "0.0.1",\n', encoding="utf-8"
    )
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 2
    out = json.loads(capsys.readouterr().out)
    assert out["state"] == "unmeasured" and "version line" in out["problems"][0]


def test_main_never_raises(tmp_path, capsys):
    # A version that is not \d+.\d+.\d+: the usage line, no object, exit 2.
    root = repo(tmp_path)
    code = RL.main(["prepare", "1.0", "--root", str(root)])
    assert code == 2
    captured = capsys.readouterr()
    assert "usage:" in captured.err and "{" not in captured.out


# -------------------------------------------------------------------- status


def test_status_answers_full_finish_none(tmp_path, capsys):
    root = repo(tmp_path)
    output = tmp_path / "gh-output.txt"
    assert run(root, "status", "--github-output", str(output)) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True and out["mode"] == "full"
    assert out["version"] == CURRENT and out["tag"] == "vsdd-factory--v1.0.0"
    assert out["tag_commit"] == ""
    text = output.read_text(encoding="utf-8")
    assert f"mode=full\nversion={CURRENT}\ntag=vsdd-factory--v1.0.0\n" == text

    # A scratch tag at HEAD: finish.
    _git(root, "tag", "-a", "vsdd-factory--v1.0.0", "-m", "at head")
    assert run(root, "status") == 0
    out = json.loads(capsys.readouterr().out)
    assert out["mode"] == "finish" and out["tag_commit"] == out["head"]

    # A commit more: none.
    (root / "README.md").write_text("# scratch\n\nmore\n", encoding="utf-8")
    _git(root, "commit", "-aqm", "more")
    assert run(root, "status") == 0
    out = json.loads(capsys.readouterr().out)
    assert out["mode"] == "none" and out["tag_commit"] != out["head"]


def test_status_refuses_a_shallow_clone_and_runs_the_remedy(tmp_path, capsys):
    real = repo(tmp_path)
    shallow = tmp_path / "shallow"
    subprocess.run(
        ["git", "clone", "--depth", "1", "--quiet", f"file://{real}", str(shallow)],
        check=True, capture_output=True,
    )
    output = tmp_path / "gh-output.txt"
    output.write_text("untouched\n", encoding="utf-8")
    code = run(shallow, "status", "--github-output", str(output))
    assert code == 2
    out = json.loads(capsys.readouterr().out)
    assert out["state"] == "unmeasured"
    assert any("fetch-depth: 0" in line and "git fetch --tags --unshallow" in line
               for line in out["problems"])
    assert output.read_text(encoding="utf-8") == "untouched\n", "FILE untouched"
    # The remedy, run as a person would type it.
    subprocess.run(["git", "fetch", "--tags", "--unshallow"], cwd=str(shallow),
                   check=True, capture_output=True)
    assert run(shallow, "status", "--github-output", str(output)) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True and out["mode"] in ("full", "finish", "none")


def test_status_unmeasured(tmp_path, capsys):
    root = repo(tmp_path)
    assert run(root, "status") == 0
    full = json.loads(capsys.readouterr().out)
    manifest = root / "plugins" / "vsdd-factory" / ".claude-plugin" / "plugin.json"
    manifest.write_text('{"version": "x"}\n', encoding="utf-8")
    assert run(root, "status") == 2
    out = json.loads(capsys.readouterr().out)
    assert out["state"] == "unmeasured"
    assert out["mode"] == "unmeasured", "status's answer carries mode on every path"
    assert set(out) == set(full), (
        "the unmeasured answer carries the full answer's keys, head and "
        "tag_commit among them (WR-release-tools-C1-3)"
    )


def test_status_unmeasured_through_the_broad_except(tmp_path, capsys, monkeypatch):
    # WR-release-tools-C1-3: an unexpected failure of status reaches main's
    # broad except, and its answer carries the full answer's keys too, mode
    # 'unmeasured', head and tag_commit as ''.
    root = repo(tmp_path)
    assert run(root, "status") == 0
    full = json.loads(capsys.readouterr().out)

    def bomb(*args, **kwargs):
        raise RuntimeError("the release read exploded")

    monkeypatch.setattr(RL, "status", bomb)
    assert RL.main(["status", "--root", str(root)]) == 2
    out = json.loads(capsys.readouterr().out)
    assert out["state"] == "unmeasured"
    assert out["mode"] == "unmeasured", "status's answer carries mode on every path"
    assert out["head"] == "" and out["tag_commit"] == ""
    assert set(out) == set(full), (
        "the broad-except answer carries the full answer's keys "
        "(WR-release-tools-C1-3)"
    )


def test_main_answers_an_unknown_option_with_the_usage_line(tmp_path, capsys):
    # An option argparse does not know: exit 2 and the usage line, no object,
    # no SystemExit out of main (WR-release-tools-3).
    root = repo(tmp_path)
    code = RL.main(["status", "--no-such-option", "--root", str(root)])
    assert code == 2
    captured = capsys.readouterr()
    assert "usage:" in captured.err
    assert "{" not in captured.out


# --------------------------------------------------------------------- notes


def test_notes_cut_none_unreadable(tmp_path, capsys):
    root = repo(tmp_path)
    assert run(root, "prepare", "1.0.1", "--claude", _double(tmp_path)) == 0
    capsys.readouterr()
    out_file = tmp_path / "notes.md"
    assert run(root, "notes", "--out", str(out_file)) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True
    assert "- fixed the widget" in out["notes"]
    assert "## " not in out["notes"], "the section is the text between the headings"
    assert "fixed the widget" in out_file.read_text(encoding="utf-8")
    # A version given, whose section is missing: exit 1, the remedy named,
    # the state 'none' -- never 'unmeasured' (WR-release-tools-3).
    assert run(root, "notes", "9.9.9") == 1
    out = json.loads(capsys.readouterr().out)
    assert out["state"] == "none"
    assert set(out) == RESULT_KEYS
    assert "run tools/release.py prepare 9.9.9" in out["problems"][0]
    # The changelog unreadable: exit 2.
    (root / "CHANGELOG.md").unlink()
    assert run(root, "notes", "1.0.1") == 2
    out = json.loads(capsys.readouterr().out)
    assert out["state"] == "unmeasured"


def test_tag_name():
    assert RL.tag_name("1.0.1") == "vsdd-factory--v1.0.1"
    assert RL.tag_name("0.9.9") == "vsdd-factory--v0.9.9"
