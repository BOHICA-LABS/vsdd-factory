"""The close-out round co-final-product-16's own tests.

Two entries, each with the test that fails without its fix:

co-final-product-13-C1-3  ORCH-638's class on another surface: after a
                          release, the doctor's ``path-classes`` line still
                          warned on the factory's own files — the change log
                          and the configured version files — and sent the
                          person to ``factory.toml``, while ``vsdd status``
                          named a person's file alone. The rule ``the files
                          the factory itself writes at a release are no
                          person's unclassed files`` has one home now,
                          ``state/detection.py::unclassed_person_files``, and
                          ``check_fields`` (doctor and init) and
                          ``state/status_checks.py::_check_unclassed`` both
                          read it. Measured before the fix (this tree,
                          2026-12-06): ``vsdd doctor --json`` answered warn,
                          ``3 tracked file(s) fall in no path class
                          (CHANGELOG.md, VERSION, notes/tally.md)`` with the
                          fix ``name the files in [paths] in
                          .factory/factory.toml``.
co-final-product-8-r2-O1  the status line ``validate_failed`` printed each
                          problem as the dataclass's repr and counted
                          problems as files. Measured before the fix (this
                          tree, 2026-12-06): one hand-written story with two
                          problems answered ``2 changed file(s) fail their
                          checks: Problem(rel='.factory/stories/E-9/
                          S-9.01.md', ...``; after the fix, ``1 changed
                          file(s)`` with each problem printed as
                          ``<path>: <code>: <message>`` — the form ``vsdd
                          validate`` prints.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

#: An empty greenfield project's configuration: the docs class the
#: specification's toolchain writes, the project's own configuration keyed,
#: and the release's own files configured.
FACTORY = (
    "schema = 1\n\n[paths]\ndocs = [\"README.md\", \"CLAUDE.md\"]\n"
    "repo_config = [\".gitignore\", \".factory/factory.toml\"]\n\n"
    "[release]\nversion_files = [{path = \"VERSION\"}]\nchangelog = \"CHANGELOG.md\"\n"
)

#: The same configuration with the release's own files spelt ``./NAME`` — the
#: report's world w5, the one the normalised comparison is measured by.
FACTORY_SPELLED = (
    "schema = 1\n\n[paths]\ndocs = [\"README.md\", \"CLAUDE.md\"]\n"
    "repo_config = [\".gitignore\", \".factory/factory.toml\"]\n\n"
    "[release]\nversion_files = [{path = \"./VERSION\"}]\n"
    "changelog = \"./CHANGELOG.md\"\n"
)


def _commit_all(root: Path, message: str) -> None:
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", message], cwd=root, check=True, capture_output=True)


def _released_project(base: Path, *, person: bool, spelled: bool = False) -> Path:
    """A scripted release on an empty project, committed as a release lands
    it (the landed writer, not a hand edit), then a person's
    ``notes/tally.md`` when ``person`` asks. With ``spelled``, the release's
    own files are configured as ``./VERSION`` and ``./CHANGELOG.md`` (world
    w5 of the report's play). The tool's own ``.factory``
    state rides untracked behind a ``.gitignore``, as a real project holds
    one: ``path_class`` classes nothing under ``.factory/``."""
    root = base / "proj"
    root.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "develop", str(root)], check=True,
                   capture_output=True)
    subprocess.run(["git", "config", "user.email", "factory@example.test"],
                   cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Factory Test"],
                   cwd=root, check=True, capture_output=True)
    (root / "README.md").write_text("# scratch\n", encoding="utf-8")
    factory = root / ".factory"
    factory.mkdir()
    (factory / "factory.toml").write_text(FACTORY_SPELLED if spelled else FACTORY,
                                          encoding="utf-8")
    (root / ".gitignore").write_text(".factory/\n", encoding="utf-8")
    _commit_all(root, "the project's configuration")
    from vsdd.config import load
    from vsdd.gates.release import _write_release_files

    config = load(factory / "factory.toml")
    touched = _write_release_files(
        SimpleNamespace(config=config, version="1.2.3", day="2026-12-05",
                        root=root, cycle="c1", repo=""),
        root,
    )
    assert sorted(touched) == (["./CHANGELOG.md", "./VERSION"] if spelled
                               else ["CHANGELOG.md", "VERSION"])
    _commit_all(root, "the release")
    if person:
        notes = root / "notes"
        notes.mkdir()
        (notes / "tally.md").write_text("# tally\n", encoding="utf-8")
        _commit_all(root, "the person's note")
    return root


def _story_problem_project(base: Path, *, second_story: bool = False,
                           third_story: bool = False,
                           passing_epic: bool = False) -> Path:
    """A story-ready project whose hand-written story carries two problems of
    one file: the unknown ``impl_method`` (``frontmatter_invalid``) and the
    story's own ``contracts`` reference no target names
    (``dangling_reference``); with ``second_story``, a twin story beside it,
    so two files are changed; with ``third_story``, a third changed story with
    the same two problems; with ``passing_epic``, the epic artifact of the
    story's directory beside it, which passes its checks."""
    from tests.unit import story_ready

    root = story_ready.make_project(base / "proj-story", story="S-9.01")
    story = root / ".factory" / "stories" / "E-9" / "S-9.01.md"
    lines = []
    for line in story.read_text(encoding="utf-8").splitlines():
        if line == "kind: fix":
            lines.append("kind: chore")
            lines.append("impl_method: no-such-method")
        else:
            lines.append(line)
    story.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if second_story:
        twin = root / ".factory" / "stories" / "E-9" / "S-9.02.md"
        twin.write_text("\n".join(lines).replace("id: S-9.01", "id: S-9.02") + "\n",
                        encoding="utf-8")
    if third_story:
        third = root / ".factory" / "stories" / "E-9" / "S-9.03.md"
        third.write_text("\n".join(lines).replace("id: S-9.01", "id: S-9.03") + "\n",
                         encoding="utf-8")
    if passing_epic:
        epic = root / ".factory" / "stories" / "E-9" / "epic.md"
        epic.write_text(
            "---\nid: E-9\ntitle: Sample epic\ncycle: c-1\nstatus: open\n"
            "---\n\nThe sample epic's body.\n",
            encoding="utf-8",
        )
    return root


# --- co-final-product-13-C1-3: the doctor names the release's own files ----


def _check_fields(root):
    from vsdd.state import detection

    return detection.check_fields(root)


def test_doctors_path_classes_names_a_persons_file_alone(tmp_path):
    """After a release and a person's note, the doctor's ``path-classes`` line
    (check_fields is its reader) names the person's file alone, as the status
    check does since ORCH-638: no CHANGELOG.md, no VERSION."""
    root = _released_project(tmp_path, person=True)
    report = _check_fields(root)
    by_id = {one["id"]: one for one in report["checks"]}
    assert by_id["path-classes"]["status"] == "unclassed"
    assert report["unclassed"] == ["notes/tally.md"]

    from tests.unit._doctor_support import doctor, find_line, make_home, standins

    home = make_home(tmp_path)
    # the round's notes: a doctor test never leaves the person's real claude
    # or gh on the PATH it hands the run (ORCH-417's class) — the stand-ins
    # directory sits first on base_environ's PATH
    gh = "#!/bin/sh\nprintf 'HTTP/2.0 200\\n\\n{\"login\": \"octo\"}\\n'\n"
    standins(home, claude="#!/bin/sh\necho '2.1.332 (Claude Code)'\n", gh=gh)
    _code, out, err = doctor(root, "doctor", "--json", home=home)
    assert out.strip(), err
    claude_line = find_line(json.loads(out), "machine.claude")
    assert "claude is not on PATH" not in claude_line["summary"], claude_line
    # co-final-product-16-C2-1: the stand-in answered — outside the queue the
    # person's real claude would satisfy the line above were the stand-in lost
    assert "2.1.332" in claude_line["summary"], claude_line
    line = find_line(json.loads(out), "project.detect.path-classes")
    assert line["status"] == "warn", line
    assert "notes/tally.md" in line["summary"], line
    assert "CHANGELOG.md" not in line["summary"] and "VERSION" not in line["summary"], line
    assert line["fix"] == "name the files in [paths] in .factory/factory.toml", line


def test_doctors_path_classes_is_ok_without_a_persons_file(tmp_path):
    """The same release with no person's file at all: the doctor's line is
    ok, where the unfixed tree still warned on two of the factory's own
    files."""
    root = _released_project(tmp_path, person=False)
    report = _check_fields(root)
    by_id = {one["id"]: one for one in report["checks"]}
    assert by_id["path-classes"]["status"] == "ok", by_id["path-classes"]
    assert report["unclassed"] == []

    from tests.unit._doctor_support import doctor, find_line, make_home, standins

    home = make_home(tmp_path)
    gh = "#!/bin/sh\nprintf 'HTTP/2.0 200\\n\\n{\"login\": \"octo\"}\\n'\n"
    standins(home, claude="#!/bin/sh\necho '2.1.332 (Claude Code)'\n", gh=gh)
    _code, out, err = doctor(root, "doctor", "--json", home=home)
    assert out.strip(), err
    claude_line = find_line(json.loads(out), "machine.claude")
    assert "claude is not on PATH" not in claude_line["summary"], claude_line
    # co-final-product-16-C2-1: the stand-in answered — outside the queue the
    # person's real claude would satisfy the line above were the stand-in lost
    assert "2.1.332" in claude_line["summary"], claude_line
    line = find_line(json.loads(out), "project.detect.path-classes")
    assert line["status"] == "ok", line


def test_status_unclassed_leaves_the_releases_own_files_out(tmp_path):
    """The status check reads the shared answer too: no problem for a
    released empty project, the person's file alone beside it — the
    delegation is the check's whole subtraction."""
    from vsdd.state.status_checks import _check_unclassed

    root = _released_project(tmp_path, person=False)
    assert _check_unclassed(root, {}, None) == []

    person_root = _released_project(tmp_path / "with-person", person=True)
    problems = _check_unclassed(person_root, {}, None)
    assert len(problems) == 1, problems
    text = problems[0]["text"]
    assert "notes/tally.md" in text, text
    assert "CHANGELOG.md" not in text and "VERSION" not in text, text


def test_a_dotted_spelling_release_leaves_no_unclassed_problem(tmp_path):
    """The release's own files configured as ``./VERSION`` and
    ``./CHANGELOG.md`` (world w5 of the report's play of 2026-12-06): the
    comparison in ``unclassed_person_files`` is of normalised posix paths, so
    the released project still reads ok with no unclassed file and the status
    check agrees — the day the comparison loses the normalisation, the two
    files of the release are unclassed problems again and this test fails."""
    from vsdd.state.status_checks import _check_unclassed

    root = _released_project(tmp_path, person=False, spelled=True)
    report = _check_fields(root)
    by_id = {one["id"]: one for one in report["checks"]}
    assert by_id["path-classes"]["status"] == "ok", by_id["path-classes"]
    assert report["unclassed"] == []
    assert _check_unclassed(root, {}, None) == []


# --- co-final-product-8-r2-O1: the validate_failed line ---------------------


def test_validate_failed_counts_files_and_prints_each_problem(tmp_path):
    """One changed story, two problems: the line counts the file once and
    prints each problem as ``<path>: <code>: <message>``, never the
    dataclass's repr."""
    from vsdd.state.status_checks import _check_validate

    root = _story_problem_project(tmp_path)
    problems = _check_validate(root, {}, None)
    assert len(problems) == 1, problems
    assert problems[0]["code"] == "validate_failed"
    text = problems[0]["text"]
    assert text.startswith("1 changed file(s) fail their checks: "), text
    assert "Problem(" not in text, text
    assert ".factory/stories/E-9/S-9.01.md: frontmatter_invalid: impl_method " in text, text
    assert "no-such-method" in text, text
    assert ".factory/stories/E-9/S-9.01.md: dangling_reference: contracts: " in text, text
    assert problems[0]["fix"] == "vsdd validate names each one; fix or waive the files, then flush"


def test_validate_failed_counts_two_files_as_two(tmp_path):
    """Two changed stories with a problem each: two files are counted, and
    the problems' texts carry each file's path."""
    from vsdd.state.status_checks import _check_validate

    root = _story_problem_project(tmp_path, second_story=True)
    problems = _check_validate(root, {}, None)
    assert len(problems) == 1, problems
    text = problems[0]["text"]
    assert text.startswith("2 changed file(s) fail their checks: "), text
    assert "Problem(" not in text, text
    assert "S-9.01.md: frontmatter_invalid" in text, text
    assert "S-9.02.md: frontmatter_invalid" in text, text


def test_validate_failed_holds_the_problems_inside_the_line_bound(tmp_path):
    """Three changed stories with two problems each — six problems, more
    than the line's own length bound of five: the line starts with the three
    files' count and holds exactly five problem items (measured on this
    tree, 2026-12-06: the sixth problem is held back)."""
    import re

    from vsdd.state.status_checks import _check_validate

    root = _story_problem_project(tmp_path, second_story=True, third_story=True)
    problems = _check_validate(root, {}, None)
    assert len(problems) == 1, problems
    text = problems[0]["text"]
    assert text.startswith("3 changed file(s) fail their checks: "), text
    assert "Problem(" not in text, text
    items = re.findall(r"\.factory/stories/E-9/S-9\.0\d\.md: "
                       r"(frontmatter_invalid|dangling_reference): ", text)
    assert len(items) == 5, text
    assert items.count("frontmatter_invalid") == 3, text
    assert items.count("dangling_reference") == 2, text


def test_validate_failed_counts_a_passing_changed_file_out(tmp_path):
    """One failing story beside one changed artifact that passes its checks
    (the epic file of the story's directory): the count is of the files that
    fail, one, never of every changed file."""
    from vsdd.state.status_checks import _check_validate

    root = _story_problem_project(tmp_path, passing_epic=True)
    problems = _check_validate(root, {}, None)
    assert len(problems) == 1, problems
    text = problems[0]["text"]
    assert text.startswith("1 changed file(s) fail their checks: "), text
    assert "Problem(" not in text, text
    assert "S-9.01.md: frontmatter_invalid" in text, text
