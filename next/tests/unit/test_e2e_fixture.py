"""The story-ready fixture, its loader and the sample it builds on
(plan first-run.md sections 2, 3.1, 3.2 and 7).

Every load goes through the real ``make_sample_repo.sh``, the real ``init``
and the real stores; the loads are shared where a test only reads, and every
test that mutates the project takes a fresh copy.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.e2e.fixtures.load import LoadFailed, LoadRefused, load, main as load_main
from vsdd.cli import dispatch

NEXT = Path(__file__).resolve().parents[2]
OVERLAY = "story-ready"
ORACLE = NEXT / "tests" / "e2e" / "fixtures" / "story-ready" / "oracle.py"

# The reference change (plan section 7: "commits a stub with reference tests"
# and "a reference median"); it is the change the scripted story delivers.
REFERENCE_MEDIAN = '''"""Small statistical helpers. Pure standard library, no I/O, no state."""


def _check_non_empty(items, name):
    if not items:
        raise ValueError(f"{name}() requires at least one value")


def mean(values):
    """Return the arithmetic mean of a non-empty sequence of numbers."""
    items = list(values)
    _check_non_empty(items, "mean")
    return sum(items) / len(items)


def variance(values):
    """Return the population variance of a non-empty sequence of numbers."""
    items = list(values)
    _check_non_empty(items, "variance")
    average = mean(items)
    return sum((value - average) ** 2 for value in items) / len(items)


def median(values):
    """Return the median of a non-empty sequence of numbers.

    Any iterable read once; a list passed in is unchanged. An odd count
    gives the middle element of the ascending values; an even count the
    mean of the two middle ones.
    """
    items = sorted(values)
    _check_non_empty(items, "median")
    middle = len(items) // 2
    if len(items) % 2:
        return items[middle]
    return (items[middle - 1] + items[middle]) / 2
'''

REFERENCE_EXPORT = '''"""tally — the sample project for the vsdd-factory end-to-end test tiers."""

from .stats import mean, median, variance

__all__ = ["mean", "median", "variance"]
'''

REFERENCE_TESTS = '''"""The story's new tests, red first; this file is frozen at the red gate."""

import unittest

from tally import median


class TestMedian(unittest.TestCase):
    def test_ac1_odd_count_gives_the_middle_element(self):
        self.assertEqual(median([3, 1, 2]), 2)
        self.assertEqual(median([5]), 5)

    def test_ac2_even_count_gives_the_mean_of_the_middle_two(self):
        self.assertEqual(median([4, 1, 3, 2]), 2.5)

    def test_ac3_no_value_raises_the_reserved_ValueError(self):
        with self.assertRaises(ValueError) as caught:
            median([])
        self.assertEqual(str(caught.exception), "median() requires at least one value")

    def test_ac4_any_iterable_and_the_list_is_unchanged(self):
        source = [4, 1, 3, 2]
        self.assertEqual(median(iter(source)), 2.5)
        self.assertEqual(source, [4, 1, 3, 2])
        self.assertEqual(median(value for value in [2, 2, 3, 9]), 2.5)


if __name__ == "__main__":
    unittest.main()
'''


# ---------------------------------------------------------------- loading ---


@pytest.fixture(scope="module")
def project(tmp_path_factory) -> Path:
    """One loaded project, read-only; a test that writes takes `copy_of`."""
    directory = tmp_path_factory.mktemp("story-ready")
    summary = load(OVERLAY, directory / "proj", local=True)
    assert summary["ok"] is True
    return Path(summary["directory"])


def copy_of(project: Path, tmp_path: Path) -> Path:
    """A fresh copy of the loaded project, for a test that mutates it."""
    target = tmp_path / "proj"
    shutil.copytree(project, target, symlinks=True)
    return target


def run_vsdd(root, *args: str, environ=None, home_parent: Path | None = None):
    out, err = io.StringIO(), io.StringIO()
    if environ is None:
        environ = {"HOME": str(home_parent or root.parent)}
    code = dispatch.main(
        ["-C", str(root), *args],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ=environ,
    )
    return code, out.getvalue(), err.getvalue()


def test_overlay_artifacts_validate(project):
    """`vsdd validate` holds on the loaded project; the subsystem and the
    capability file are present and `artifacts.check_paths` is empty
    (first-run.md 3.2, the overlay test of 2026-11-25)."""
    code, out, err = run_vsdd(project, "validate", "--json")
    assert code == 0, err or out
    from vsdd.config import load as config_load
    from vsdd.state.artifacts import check_paths

    problems = check_paths(project, config=config_load(project / ".factory" / "factory.toml"))
    assert not problems, [f"{p.rel}: {p.problem}" for p in problems[:5]]
    assert (project / ".factory" / "specs" / "architecture" / "SS-01.md").is_file()
    assert (project / ".factory" / "specs" / "product" / "domain" / "capabilities.md").is_file()


def test_loader_builds_a_ready_project(project, tmp_path):
    """One commit on main, the state branch committed, every precondition
    met, and the checkout clean."""
    root = copy_of(project, tmp_path)
    commits = _git(root, "rev-list", "--count", "main").strip()
    assert commits == "1"
    assert _git(root, "rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
    assert _git(root, "status", "--porcelain").strip() == ""
    code, out, err = run_vsdd(root, "validate", "--json")
    assert code == 0, err or out
    summary = _summary_file(root)
    assert summary["branch"] == "main"
    assert summary["state_commit"] == _git(root, "rev-parse", "refs/heads/factory-artifacts").strip()

    from vsdd.state.preconditions import check as preconditions_check

    rows = preconditions_check(root, "story", subject=summary["story"], cycle=summary["cycle"])
    unmet = [f"{row['name']}: {row['detail']}" for row in rows if not row["met"]]
    assert not unmet, unmet


def test_loader_writes_no_attribution_settings(project):
    """The story-ready project carries no settings file that names an
    attribution key: the driver gives the session the two empty attribution
    keys through `--settings` (platform item 93), and a project's
    `.claude/settings.local.json` outranks the project's file, so the
    loader must write none."""
    assert not (project / ".claude" / "settings.local.json").exists()
    claude = project / ".claude"
    if claude.is_dir():
        for path in sorted(claude.rglob("*")):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            assert "attribution" not in text, f"{path} names an attribution key"


def test_survey_admits_the_fixture_story(project, tmp_path):
    """The real survey admits the fixture story: its unit is `feature` with
    four criteria, and with `VSDD_TEST_TIER` in its environment the answer
    carries the override."""
    root = copy_of(project, tmp_path)
    from tests.unit import story_ready

    key = story_ready.write_caller(root)
    code, out, err = run_vsdd(
        root, "survey", "story", "--subject", "S-1.01", "--json",
        environ={"HOME": str(root.parent), "VSDD_CALLER": key, "VSDD_TEST_TIER": "sonnet:low"},
    )
    assert code == 0, err or out
    answer = json.loads(out)
    unit = answer["units"][0]
    assert unit["kind"] == "feature"
    assert list(unit["acs"]) == ["AC-1", "AC-2", "AC-3", "AC-4"]
    assert answer["config"]["tier_override"] == {"model": "sonnet", "effort": "low"}


def test_spec_digest_is_computed_not_stored(project, tmp_path):
    """The overlay stores no digest: the loader computes it (decision D3), so
    editing the contract makes `spec_approved` false."""
    root = copy_of(project, tmp_path)
    contract = root / ".factory" / "specs" / "product" / "contracts" / "1.01" / "BC-1.01.001.md"
    contract.write_text(
        contract.read_text(encoding="utf-8").replace("median(values)", "median(values) "),
        encoding="utf-8",
    )
    from vsdd.state.decisions import spec_approved

    ok, _detail = spec_approved(root)
    assert ok is False


# ------------------------------------------------------------- the five keys


def test_loader_sets_its_five_keys(project, tmp_path):
    """The loader's five keys over the sample's own file: local delivery, no
    CI, no push (VSA-15) and both spike limits at 0 (decision D34); with
    --local `delivery.mode` is `local` and `delivery.ci` is `none`. Without
    it the sample's own `pr` and `none` would stay."""
    root = copy_of(project, tmp_path)
    from vsdd.config import load as config_load

    config = config_load(root / ".factory" / "factory.toml")
    assert config.get("delivery", "mode") == "local"
    assert config.get("delivery", "ci") == "none"
    assert config.get("state", "push") is False
    assert config.get("spikes", "per_step") == 0
    assert config.get("spikes", "per_run") == 0
    assert config.get("paths", "tests") == ["tests/**"]
    assert config.get("paths", "source") == ["tally/**", "tools/**"]


def test_loader_refuses_without_local(tmp_path):
    with pytest.raises(LoadRefused, match="--local"):
        load(OVERLAY, tmp_path / "proj", local=False)
    assert not (tmp_path / "proj").exists()


def test_loader_refuses_nonempty_repo_and_unsafe_directories(tmp_path):
    # The refused characters are the caller grammar's -- an apostrophe, or a
    # control character (widen-prelude-r5-C1-3): a space and accented
    # letters are carried, quoted, and the positive case is a test of the
    # story tier's loader file.
    unsafe = tmp_path / "unsafe'dir"
    unsafe.mkdir()
    with pytest.raises(LoadRefused, match="apostrophe"):
        load(OVERLAY, unsafe, local=True)
    assert not any(unsafe.iterdir())

    full = tmp_path / "full"
    full.mkdir()
    (full / "taken.txt").write_text("x", encoding="utf-8")
    with pytest.raises(LoadRefused, match="not empty"):
        load(OVERLAY, full, local=True)

    inner = tmp_path / "repo"
    inner.mkdir()
    _git(inner, "init", "-q", "-b", "main")
    with pytest.raises(LoadRefused, match="git work tree"):
        load(OVERLAY, inner / "sub" / "site", local=True)

    # A relative directory is resolved before the walk (S6R-first-run-19):
    # from inside this repository, a relative target lies in a work tree.
    saved_cwd = os.getcwd()
    os.chdir(NEXT)
    try:
        with pytest.raises(LoadRefused, match="git work tree"):
            load(OVERLAY, "tmp-x/proj-rel", local=True)
    finally:
        os.chdir(saved_cwd)
    assert not (NEXT / "tmp-x" / "proj-rel").exists()


def test_set_key_refuses_a_duplicate_key(tmp_path):
    """`set_key` slices the section and counts the ``^key =`` lines
    (S6R-first-run-20): a duplicate key inside one section is refused here,
    by name, not later by tomllib under the wrong reason."""
    from tests.e2e.fixtures.load import LoadFailed, set_key

    text = "[a]\nx = 1\ny = 2\n\n[b]\nx = 3\n"
    assert set_key(text, "a", "x", "9") == "[a]\nx = 9\ny = 2\n\n[b]\nx = 3\n"
    with pytest.raises(LoadFailed) as caught:
        set_key("[a]\nx = 1\n\n[b]\nx = 2\nx = 3\n", "b", "x", "9")
    assert "exactly one" in str(caught.value)
    with pytest.raises(LoadFailed):
        set_key(text, "c", "x", "9")  # no such section


def test_loader_failure_is_loud(project, tmp_path, capsys):
    """A story naming a missing contract exits 1 naming the step, and the
    directory is left for reading."""
    overlay = tmp_path / "broken-overlay"
    shutil.copytree(NEXT / "tests" / "e2e" / "fixtures" / "story-ready", overlay)
    story = overlay / "factory" / "stories" / "E-1" / "S-1.01.md"
    story.write_text(
        story.read_text(encoding="utf-8").replace("[BC-1.01.001]", "[BC-9.99.999]"),
        encoding="utf-8",
    )
    code = load_main([str(overlay), str(tmp_path / "proj"), "--local"])
    assert code == 1
    printed = capsys.readouterr().err.strip()
    assert printed.startswith("load: "), printed
    assert printed.count(": ") >= 2  # `load: <step>: <reason>`
    with pytest.raises(LoadFailed) as caught:
        load(str(overlay), tmp_path / "proj2", local=True)
    assert caught.value.step
    assert (tmp_path / "proj2" / ".git").exists()  # left for reading


# ------------------------------------------------------------------ sample ---


def test_sample_commands_run_offline_and_leave_nothing(tmp_path):
    """The sample's configured test, lint and format_check commands -- read
    from the sample's own ``[commands]``, so a drift of the configured form
    fails here too (SL1-26; S6R-first-run-26) -- run offline in a fresh copy
    and leave the worktree clean, even with the three cache directories
    made (findings P3BLD-22, P3COV-14)."""
    done = subprocess.run(
        ["sh", str(NEXT / "tests" / "e2e" / "make_sample_repo.sh"), "-n", str(tmp_path / "repo")],
        capture_output=True, text=True,
    )
    assert done.returncode == 0, done.stderr
    from vsdd.config import load as config_load

    config = config_load(NEXT / "tests" / "e2e" / "sample-project" / ".factory" / "factory.toml")
    env = dict(os.environ, UV_OFFLINE="1", HOME=str(tmp_path))
    for name in ("test", "lint", "format_check"):
        command = config.command(name)
        assert command, f"the sample's [commands] names no {name}"
        ran = subprocess.run(
            command, shell=True, cwd=tmp_path / "repo", env=env, capture_output=True, text=True
        )
        assert ran.returncode == 0, f"{name}: {ran.stdout} {ran.stderr}"
    assert (tmp_path / "repo" / "build" / "junit.xml").is_file()
    for cache in (".pytest_cache", ".ruff_cache", ".mypy_cache"):
        (tmp_path / "repo" / cache).mkdir()
    assert _git(tmp_path / "repo", "status", "--porcelain").strip() == ""


def test_sample_report_is_read_by_the_gate_reader(tmp_path):
    """The junit runner's report is the pytest-style wrapper, and the gates'
    reader reads it (finding SL1-28)."""
    from vsdd.gates.junit import read_report

    done = subprocess.run(
        ["sh", str(NEXT / "tests" / "e2e" / "make_sample_repo.sh"), "-n", str(tmp_path / "repo")],
        capture_output=True, text=True,
    )
    assert done.returncode == 0, done.stderr
    env = dict(os.environ, UV_OFFLINE="1", HOME=str(tmp_path))
    ran = subprocess.run(
        ["uv", "run", "--no-project", "python", "tools/junit_runner.py"],
        cwd=tmp_path / "repo", env=env, capture_output=True, text=True,
    )
    assert ran.returncode == 0, ran.stderr
    cases = read_report(tmp_path / "repo" / "build" / "junit.xml")
    assert cases, "the reader saw no case"
    assert any("mean" in case.identity for case in cases.values())


def test_sample_config_states_every_key():
    """The shipped sample factory.toml illustrates the whole key table: every
    section the loader accepts is present with every leaf key (finding
    S3B-state-core-1)."""
    import tomllib

    from vsdd.config import SPECS

    shipped = tomllib.loads(
        (NEXT / "tests" / "e2e" / "sample-project" / ".factory" / "factory.toml").read_text(
            encoding="utf-8"
        )
    )
    for section, keys in SPECS.items():
        assert section in shipped, f"the sample's factory.toml omits [{section}]"
        for key, spec in keys.items():
            if isinstance(spec[0], dict):
                continue  # a composite key ([hooks] rules, kill_rate) may ride its default
            assert key in shipped[section], f"[{section}] {key} is missing from the sample"


# ------------------------------------------------------------------ oracle ---


def test_contract_is_self_consistent():
    """The fixture contract says one thing about errors (S6R-first-run-17):
    the postcondition carries the empty-values ValueError word for word, the
    preconditions add no existence sentence, and the `[]` test vector
    matches. A contradiction here can cost the first paid run a review
    loop."""
    text = (
        NEXT / "tests" / "e2e" / "fixtures" / "story-ready" / "factory" / "specs" /
        "product" / "contracts" / "1.01" / "BC-1.01.001.md"
    ).read_text(encoding="utf-8")
    sections = {}
    for chunk in text.split("\n## ")[1:]:
        heading, _, body = chunk.partition("\n")
        sections[heading.strip()] = body
    postconditions = sections["Postconditions"]
    assert 'ValueError("median() requires at least one value")' in postconditions
    assert "as `mean` and" in postconditions  # the wording mean and variance use
    assert "at least one" not in sections["Preconditions"]
    assert "no value for which" not in postconditions  # the contradictory sentence is gone
    vectors = sections["Test vectors"]
    assert "`[]` raises" in vectors  # the vector agrees with the postcondition
    assert "Repeated values each count" in sections["Edge cases"]


def _reference_checkout(tmp_path: Path) -> Path:
    """The sample with the reference change already in: the oracle passes."""
    root = tmp_path / "reference"
    shutil.copytree(NEXT / "tests" / "e2e" / "sample-project", root)
    (root / ".gitignore").touch(exist_ok=True)
    (root / "tally" / "stats.py").write_text(REFERENCE_MEDIAN, encoding="utf-8")
    (root / "tally" / "__init__.py").write_text(REFERENCE_EXPORT, encoding="utf-8")
    (root / "tests" / "test_median.py").write_text(REFERENCE_TESTS, encoding="utf-8")
    return root


def _run_oracle(root: Path) -> int:
    done = subprocess.run(
        [sys.executable, "-B", str(ORACLE)], cwd=root, capture_output=True, text=True,
        env=dict(os.environ, UV_OFFLINE="1"),
    )
    return done.returncode


def test_oracle_holds_every_contract_vector(tmp_path):
    assert _run_oracle(_reference_checkout(tmp_path)) == 0


def test_oracle_fails_on_the_sample_and_passes_on_the_reference(tmp_path):
    """On the sample as shipped -- no `median` yet -- the oracle is red, and
    it is green on the reference change (decision D12: a check that cannot
    measure fails)."""
    sample = tmp_path / "sample"
    shutil.copytree(NEXT / "tests" / "e2e" / "sample-project", sample)
    assert _run_oracle(sample) == 1
    assert _run_oracle(_reference_checkout(tmp_path)) == 0


# --------------------------------------------------------- the loader recipe


def test_story_ready_uses_the_loader_recipe():
    """`story_ready.py` calls the loader's `make_ready` and writes no record
    itself (decision D1): the three record writers are gone from it."""
    source = (NEXT / "tests" / "unit" / "story_ready.py").read_text(encoding="utf-8")
    assert "make_ready(" in source
    for writer in ("cycle_write", "decision_open", "settle_decision", "closure_update"):
        assert writer not in source, f"story_ready.py still calls {writer} itself"


def test_scripted_delivery_passes_the_real_gates(tmp_path):
    """The scripted delivery: the real survey admits the story, the real red
    and green gates pass, the real delivery merges and the real checkpoint
    closes (plan first-run.md section 7, `deliver_scripted`)."""
    from tests.unit import e2e_scripted

    scripted = e2e_scripted.deliver_scripted(tmp_path)
    assert scripted.head, "the story head is missing"
    assert scripted.merged_sha, "the story never merged"
    closure = _summary_file_closure(scripted.project)
    assert closure["state"] == "closed" and closure["position"] == "delivered"
    assert closure["stages"]["tests"]["sha"]
    assert closure["stages"]["implement"]["sha"]


def _summary_file_closure(project: Path) -> dict:
    import json

    path = next((project / ".factory" / "cycles" / "c-1" / "units").glob("story.*.json"))
    return json.loads(path.read_text(encoding="utf-8"))


def test_story_touches_nothing_delivery_refuses(tmp_path):
    """`needs_person` is empty for the reference change: the story touches
    only `tally/` and `tests/`, no manifest, changelog or protected path."""
    from tests.unit import e2e_scripted

    scripted = e2e_scripted.deliver_scripted(tmp_path)
    assert not scripted.needs_person, scripted.needs_person


def _summary_file(root: Path) -> dict:
    """The loader's printed summary, re-derived for an existing project."""
    from vsdd.config import load as config_load
    from vsdd.state.digests import spec_digest

    digest, _files = spec_digest(root)
    config = config_load(root / ".factory" / "factory.toml")
    return {
        "story": "S-1.01",
        "cycle": "c-1",
        "branch": _git(root, "rev-parse", "--abbrev-ref", "HEAD").strip(),
        "state_commit": _git(root, "rev-parse", "refs/heads/factory-artifacts").strip(),
        "spec_digest": digest,
        "mode": config.get("delivery", "mode"),
    }


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done.stdout
