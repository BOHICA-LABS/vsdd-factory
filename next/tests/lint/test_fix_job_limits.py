"""The round ``fix-job-limits`` holds its three findings (2026-12-04).

- ORCH-325: the ``unit`` job of ``ci.yml`` stands at a limit of 75 minutes
  (the hosted macOS leg was cancelled at 89 per cent of the old 45), and the
  lint rule G1 keeps its ceiling of 60 for every job but ``unit`` (75),
  ``verify`` (120) and ``team`` (90, ORCH-2432), by job id.
- ORCH-319: the ``verify`` job of ``release.yml`` runs the whole check under
  a limit of 120 minutes. Measured on the hosted run of the pushed trunk of
  2026-12-04 (47292202895, Ubuntu, Python 3.11): the whole check took 55 to
  58 minutes on a hosted Linux runner -- the four unit legs 625, 843, 903 and
  1,015 seconds, the static job 119, the node job 15.
- ORCH-323 parts (2) and (3): ``fill.py --check`` answers a state of its own,
  ``lost`` (exit 1, a remedy that names the commit that last held the spec),
  when neither home of the design stands; and no usage line of
  ``tools/release.py`` or ``tests/design/fill.py`` names the staging folder.

The breaks these tests guard are the rows of ``fix_job_limits_breaks.json``,
held to their files by ``test_breaks_rows_stand_exactly_once``.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import tomllib
import types
from pathlib import Path

import yaml

# The tree's own root: the folder that holds tests/, plugins/ and tools/ --
# next/ while the tree is staged, the repository's root once it is promoted.
NEXT = Path(__file__).resolve().parents[2]
LINT = NEXT / "tests" / "lint"
if str(LINT) not in sys.path:
    sys.path.insert(0, str(LINT))

CI_PATH = NEXT / ".github" / "workflows" / "ci.yml"
E2E_PATH = NEXT / ".github" / "workflows" / "e2e.yml"
RELEASE_PATH = NEXT / ".github" / "workflows" / "release.yml"
FILL_PATH = NEXT / "tests" / "design" / "fill.py"
RELEASE_TOOL_PATH = NEXT / "tools" / "release.py"
TABLE_PATH = NEXT / "tests" / "lint" / "fix_job_limits_breaks.json"


def _module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


CI = _module("vsdd_ci_workflow_fjl", LINT / "test_ci_workflow.py")
RT = _module("vsdd_release_tools_workflow_fjl", LINT / "test_release_tools_workflow.py")

MANIFEST_DIRS = tomllib.loads(
    (NEXT / "tests" / "design" / "MANIFEST.toml").read_text(encoding="utf-8")
)["dirs"]

_fill_counter = 0


def fresh_fill():
    """fill.py loaded once more, so a test's patch of its spec-home resolver
    leaks into no other test."""
    global _fill_counter
    _fill_counter += 1
    return _module(f"vsdd_fill_fjl_{_fill_counter}", FILL_PATH)


def _small_source(root: Path) -> Path:
    """A source of the test's own under its temp folder: every directory the
    manifest lists, one file in each (ORCH-418: the tree's own rewrite/spec
    stands no more after the cutover's X8, so a state of the fill tool is
    arranged on a source the test built)."""
    source = root / "the-test's-own-spec"
    for name in MANIFEST_DIRS:
        directory = source / name
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "the-specs-one-file.md").write_text(
            "the spec's bytes\n", encoding="utf-8")
    return source


def release_doc() -> dict:
    doc = yaml.safe_load(RELEASE_PATH.read_text(encoding="utf-8"))
    assert isinstance(doc, dict)
    return doc


# ---------------------------------------------------------------- ORCH-325


def test_unit_limit_is_75():
    """ORCH-325: the job unit's limit of 75 minutes (one line of ci.yml)."""
    assert CI.load_ci()["jobs"]["unit"]["timeout-minutes"] == 75


def test_no_ci_job_but_unit_and_team_above_60():
    """Every job of ci.yml but `unit` and `team` keeps G1's ceiling of 60:
    only `unit` (75) and `team` (90) may pass above it."""
    for job_id, job in CI.load_ci()["jobs"].items():
        if job_id == "team":
            assert job["timeout-minutes"] == 90, f"job {job_id}"
        elif job_id != "unit":
            assert job["timeout-minutes"] <= 60, f"job {job_id}"


def test_real_workflows_lint_clean():
    """general_problems on the real ci.yml, e2e.yml and release.yml (but the
    reusable call) is empty, as on the base."""
    assert CI.general_problems(CI.load_ci()) == []
    assert CI.general_problems(CI.load_ci(E2E_PATH)) == []
    assert RT.general_problems_without_the_call(release_doc()) == []


def test_g1_ceiling_by_job_id():
    """A copy of ci.yml with unit at 76 is caught by G1, at 75 it is not; a
    job of another id at 61 is caught at the ceiling that kept."""
    doc = CI.load_ci()
    doc["jobs"]["unit"]["timeout-minutes"] = 76
    problems = CI.general_problems(doc)
    assert any("G1" in p and "at most 75" in p for p in problems), problems

    doc["jobs"]["unit"]["timeout-minutes"] = 75
    assert CI.general_problems(doc) == []

    other = CI.load_ci()
    other["jobs"]["static"]["timeout-minutes"] = 61
    problems = CI.general_problems(other)
    assert any("G1" in p and "at most 60" in p for p in problems), problems


# ---------------------------------------------------------------- ORCH-319


def test_verify_limit_is_120():
    """ORCH-319: the release's verify job stands at a limit of 120 minutes
    (one line of release.yml)."""
    assert release_doc()["jobs"]["verify"]["timeout-minutes"] == 120


def test_g1_catches_verify_at_121():
    """A copy of release.yml with verify at 121 is caught by G1; at 120 the
    workflow is clean."""
    doc = release_doc()
    doc["jobs"]["verify"]["timeout-minutes"] = 121
    problems = RT.general_problems_without_the_call(doc)
    assert any("G1" in p and "at most 120" in p for p in problems), problems

    doc["jobs"]["verify"]["timeout-minutes"] = 120
    assert RT.general_problems_without_the_call(doc) == []


# ------------------------------------------------- ORCH-323 parts (2) and (3)


def test_lost_state_neither_home_stands(tmp_path, capsys):
    """Neither home stands: `--check` answers `lost`, exit 1, and the remedy
    names in words how to find the commit that last held the spec."""
    fill = fresh_fill()
    fill._check_tool = lambda: types.SimpleNamespace(SPEC_DIR=tmp_path / "no-spec-here")
    dest = tmp_path / "design"
    dest.mkdir()
    code = fill.main(["--check", "--to", str(dest)])
    out = capsys.readouterr().out
    assert "fill: lost" in out
    assert code == 1
    assert "git log -1 --format=%H -- rewrite/spec" in out
    assert "git checkout" in out and "rewrite/spec" in out
    # The state through the plan's 3.5 table as well.
    again = fresh_fill()
    again._check_tool = lambda: types.SimpleNamespace(SPEC_DIR=tmp_path / "no-spec-here")
    result = again.check(None, dest, MANIFEST_DIRS)
    assert result["state"] == "lost" and result["problems"] == []


_IDENTITY = ("-c", "user.name=fix-job-limits-owed", "-c", "user.email=fjo@example.invalid")


def _isolated() -> dict:
    """A git environment isolated from the person's configuration, the way
    the layout commits its trees (no global read, no signing)."""
    environment = dict(os.environ)
    environment["GIT_CONFIG_GLOBAL"] = os.devnull
    environment["GIT_CONFIG_SYSTEM"] = os.devnull
    return environment


def _git(repo: Path, *arguments: str) -> subprocess.CompletedProcess:
    """A git command of the scratch repository: an identity of its own."""
    return subprocess.run(
        ["git", *arguments], cwd=str(repo), check=True, capture_output=True, text=True,
        env=_isolated(),
    )


def _remedy_git(repo: Path, command: str) -> subprocess.CompletedProcess:
    """A command the remedy words (`git ...`), run as it stands."""
    return subprocess.run(
        [*command.split()], cwd=str(repo), check=True, capture_output=True, text=True,
        env=_isolated(),
    )


def _scratch_spec_repository(root: Path) -> Path:
    """A git repository that holds rewrite/spec/x.md in a first commit."""
    repo = root / "tree"
    (repo / "rewrite" / "spec").mkdir(parents=True)
    (repo / "rewrite" / "spec" / "x.md").write_text("the spec's bytes\n", encoding="utf-8")
    _git(repo, "init", "-q")
    _git(repo, *_IDENTITY, "add", "-A")
    _git(repo, *_IDENTITY, "commit", "-q", "--no-gpg-sign", "-m", "the spec")
    return repo


def test_lost_remedy_takes_the_spec_from_the_parents_commit(tmp_path):
    """ORCH-323 (2), the remedy played out: with the removal of rewrite/spec
    committed, the checkout of the removal commit itself answers
    `pathspec ... did not match` and the checkout of its parent brings
    rewrite/spec/x.md back with its bytes; with the removal not committed,
    the checkout of HEAD does."""
    remedy = fresh_fill().LOST_REMEDY
    log_command = re.search(r" -- (git log .*?) names the commit", remedy).group(1)
    parent_command = re.search(
        r"its parent: (git checkout <that commit>[^;]*)", remedy
    ).group(1)
    head_command = re.search(r"not committed: (git checkout HEAD[^;]*)", remedy).group(1)

    # The removal committed: the log names the removing commit, and the spec
    # is taken from its parent.
    committed = _scratch_spec_repository(tmp_path / "committed")
    _git(committed, "rm", "-rq", "rewrite/spec")
    _git(committed, *_IDENTITY, "commit", "-q", "--no-gpg-sign",
         "-m", "X8: remove rewrite/spec")
    removal = _remedy_git(committed, log_command).stdout.strip()
    assert removal == _git(committed, "rev-parse", "HEAD").stdout.strip()
    direct = subprocess.run(
        ["git", "checkout", removal, "--", "rewrite/spec"],
        cwd=str(committed), capture_output=True, text=True, env=_isolated(),
    )
    assert direct.returncode != 0 and "pathspec" in direct.stderr, direct.stderr
    _remedy_git(committed, parent_command.replace("<that commit>", removal))
    restored = committed / "rewrite" / "spec" / "x.md"
    assert restored.read_text(encoding="utf-8") == "the spec's bytes\n"

    # The removal not committed: the checkout of HEAD restores the folder.
    uncommitted = _scratch_spec_repository(tmp_path / "uncommitted")
    _git(uncommitted, "rm", "-rq", "rewrite/spec")
    _remedy_git(uncommitted, head_command)
    restored = uncommitted / "rewrite" / "spec" / "x.md"
    assert restored.read_text(encoding="utf-8") == "the spec's bytes\n"


def test_unfilled_when_a_source_stands(tmp_path, capsys):
    """A source stands and no copy does: `unfilled`, exit 0, as today."""
    fill = fresh_fill()
    fill._check_tool = lambda: types.SimpleNamespace(SPEC_DIR=_small_source(tmp_path))
    dest = tmp_path / "design"
    dest.mkdir()
    code = fill.main(["--check", "--to", str(dest)])
    out = capsys.readouterr().out
    assert "fill: unfilled" in out
    assert code == 0


def test_filled_when_a_copy_stands(tmp_path, capsys):
    """A copy stands and the source is gone: `filled`, exit 0."""
    fill = fresh_fill()
    dest = tmp_path / "design"
    dest.mkdir()
    source = _small_source(tmp_path)
    assert fill.main(["--write", "--from", str(source), "--to", str(dest)]) == 0
    fill = fresh_fill()
    fill._check_tool = lambda: types.SimpleNamespace(SPEC_DIR=tmp_path / "no-spec-here")
    code = fill.main(["--check", "--to", str(dest)])
    out = capsys.readouterr().out
    assert "fill: filled" in out
    assert code == 0


def test_partial_and_unmeasured_as_on_base(tmp_path, capsys):
    """Two of the four states that stood answer as they did: a drifted copy
    is `partial` (exit 1, the remedy), a nested copy `unmeasured` (exit 2)."""
    fill = fresh_fill()
    dest = tmp_path / "design"
    dest.mkdir()
    source = _small_source(tmp_path)
    assert fill.main(["--write", "--from", str(source), "--to", str(dest)]) == 0
    drifted = dest / MANIFEST_DIRS[0] / "zz-drifted.md"
    drifted.write_text("drifted\n", encoding="utf-8")
    code = fill.main(["--check", "--from", str(source), "--to", str(dest)])
    out = capsys.readouterr().out
    assert "fill: partial" in out and code == 1

    nested_parent = dest / MANIFEST_DIRS[0] / "nested"
    nested_parent.mkdir()
    (nested_parent / "inner.md").write_text("inner\n", encoding="utf-8")
    code = fill.main(["--check", "--from", str(source), "--to", str(dest)])
    out = capsys.readouterr().out
    assert "fill: unmeasured" in out and code == 2


def test_usage_lines_do_not_name_the_staging_folder():
    """ORCH-323 (3): no line of release.py or fill.py that runs the tool
    names the staging folder, so the words hold after the promotion too."""
    for path in (RELEASE_TOOL_PATH, FILL_PATH):
        for line in path.read_text(encoding="utf-8").splitlines():
            if "uv run" in line:
                assert "cd next" not in line, f"{path.relative_to(NEXT)}: {line.strip()}"


# ---------------------------------------------------------- the table of breaks


def test_breaks_rows_stand_exactly_once():
    """Every row's `old` stands exactly once in its file, resolved by the
    tree's own root, so the breaks tool applies it where it means."""
    rows = json.loads(TABLE_PATH.read_text(encoding="utf-8"))
    assert rows, "the table of breaks is read"
    for row in rows:
        assert row["file"].startswith("next/"), f'{row["id"]}: a row outside the tree'
        text = (NEXT / row["file"].removeprefix("next/")).read_text(encoding="utf-8")
        assert text.count(row["old"]) == 1, f'{row["id"]}: {row["file"]}'
