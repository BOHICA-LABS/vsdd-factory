# staging-only: the promotion commit deletes this file
"""The proof in a copy laid out as after cutover steps X3 and X8 (plan
release-tools.md 1.1, the x3 tests; ``LY`` = ``release_tools_layout.py``).

One tree a session, phases in definition order: as after X3 the registered
checks, the design-reading python tests and the reading ``.mjs`` pass; then
``fill.py --write`` and the removal of ``rewrite/`` (X8), and the checks and
the reads pass on the copies alone. A planted read by a path built from
``rewrite/spec`` fails there, and the tie names a table gone from both
homes. A second tree holds the run of ``prepare`` with the double: its one
failing registered checks are the two pins of ``1.0.0`` -- ``plugin_manifest``
and ``launcher_modes_on_a_live_project`` (RT-F7, whose hunk is
``lint-close``'s).

One registered check needs a program that is no part of the tree:
``shell_lint`` (L-SH) runs shellcheck and, by its own rule, fails where
shellcheck is absent. A hosted macOS runner has none. The proof says so and
nothing more (``_tool_absent``): on such a machine the registry's one failure
is that check's own sentence, and on a machine that has shellcheck the
registry passes whole. A hosted Linux leg must have it, so the layout's
launcher sources are linted on at least one leg of every run."""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.unit.release_tools_layout import fill_and_remove, lay_out, readers, run_node, run_pytest

NEXT = Path(__file__).resolve().parents[2]
DS = NEXT / "tests" / "design"
MANIFEST = DS / "MANIFEST.toml"
DIRS = ("tables", "schemas", "commands", "topics", "packaging", "workflows")

DOUBLE = NEXT / "tests" / "doubles" / "claude_plugin" / "claude"
NEW = "9.9.9"

_tool_spec = importlib.util.spec_from_file_location(
    "vsdd_release_tool_x3", NEXT / "tools" / "release.py"
)
RL = importlib.util.module_from_spec(_tool_spec)
assert _tool_spec is not None and _tool_spec.loader is not None
_tool_spec.loader.exec_module(RL)


_PHASE: dict = {}


def _advance_to_x8(tree: Path) -> None:
    """Cutover step X8, once a module: the copies are made and ``rewrite/``
    is removed, by the layout's own step (one home, the command's and the
    proof's, WR-release-tools-C1-4). Every phase-two test calls this; the
    phase order of the file's definition is then incidental, and a test runs
    alone as it runs after its neighbours (the breaks' control run)."""
    if _PHASE.get("x8") is tree:
        return
    fill_and_remove(tree)
    _PHASE["x8"] = tree


@pytest.fixture(scope="module")
def tree(tmp_path_factory) -> Path:
    """One tree a session, laid out as after X3."""
    root = tmp_path_factory.mktemp("x3-tree")
    return lay_out(root / "promoted")


def _load_checker(root: Path):
    spec = importlib.util.spec_from_file_location(
        f"vsdd_check_x3_{abs(hash(str(root)))}", root / "tools" / "check.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _registry_failures(root: Path) -> list[str]:
    """Every registered check of the layout's checker, each once, its
    failure line gathered: the registered checks, not the tiers."""
    module = _load_checker(root)
    failures: list[str] = []
    for function in module.REGISTRY:
        try:
            function()
        except (module.CheckError, AssertionError) as exc:
            failures.append(f"{function.__name__}: {exc}")
        except Exception as exc:  # a crash is a failure, never a pass
            failures.append(f"{function.__name__}: {type(exc).__name__}: {exc}")
    return failures


SHELLCHECK_ABSENT = (
    "shell_lint: shellcheck is not installed; L-SH requires it (brew install shellcheck)"
)


def _tool_absent() -> list[str]:
    """The failure lines a machine owes for a program it lacks: ``shell_lint``
    fails without shellcheck and says so (tools/check.py: a missing linter
    never passes silently). Empty where shellcheck stands."""
    return [] if shutil.which("shellcheck") else [SHELLCHECK_ABSENT]


def test_registry_passes_as_after_x3(tree):
    failures = _registry_failures(tree)
    assert failures == _tool_absent(), "\n".join(failures)


def test_without_shellcheck_the_registry_says_so_and_nothing_else(tree, monkeypatch):
    """The machine of a hosted macOS leg, arranged here: shellcheck hidden
    from ``shutil.which``. The one failure is L-SH's own sentence; a check
    that passed silently, or any second failure, fails this test on every
    machine."""
    real = shutil.which

    def hidden(name, *args, **kwargs):
        return None if name == "shellcheck" else real(name, *args, **kwargs)

    monkeypatch.setattr(shutil, "which", hidden)
    assert _tool_absent() == [SHELLCHECK_ABSENT]
    failures = _registry_failures(tree)
    assert failures == [SHELLCHECK_ABSENT], "\n".join(failures)


def test_a_hosted_linux_leg_has_shellcheck():
    """L-SH on the layout is measured on at least one leg of a hosted run:
    the Linux runners ship shellcheck, and a run there without it is a
    failure, not an allowance."""
    if os.environ.get("GITHUB_ACTIONS") != "true" or not sys.platform.startswith("linux"):
        pytest.skip("not a hosted Linux leg")
    assert shutil.which("shellcheck"), "the hosted Linux runner has no shellcheck: L-SH would run on no leg"


def test_the_readers_pass_in_the_layout(tree):
    ids = readers(tree)
    assert ids, "no design-reading test was found: the walker is broken"
    done = run_pytest(tree, ids)
    assert done.returncode == 0, done.stdout + done.stderr


def test_the_readers_are_the_whole_rule(tree):
    """The walker of plan 7's rule: a module with a ``design_path`` call
    anywhere in it -- a helper's included -- is a reader module, and so is a
    module holding the string constants ``rewrite`` or ``rewrite/spec`` or
    one of the read-alone files (WR-release-tools-9). The reads the first
    walker missed are named here, each by its file."""
    ids = readers(tree)
    missed = (
        "tests/lint/test_agent_files.py::",               # TestAfterPromotionLayout's helper
        "tests/lint/test_roster_lint.py::",               # TestSpecSkeletons' helper
        "tests/lint/test_agents_analysis_files.py::",     # the checker's own handle
        "tests/lint/test_seam_2_schema_names.py::",       # the constants of plan 7
    )
    for head in missed:
        assert any(test_id.startswith(head) for test_id in ids), (
            f"the walker missed {head}"
        )
    assert not any("test_release_tools_x3" in test_id for test_id in ids), (
        "the proof file is not a reader"
    )
    # Plan 1.3's row, named for RT-F5 (WR-release-tools-C1-2): the last test
    # that reaches the plugin through the layout's `next` arithmetic is left
    # out until its holder brings it level with tests/tree.py (ORCH-317);
    # the observe tests are level, and run in the layout.
    for head in (
        "tests/unit/test_env_head_cli.py::",
    ):
        assert not any(test_id.startswith(head) for test_id in ids), (
            f"{head} reaches the plugin through the layout's parent: left out for RT-F5"
        )


def test_the_readers_pass_as_after_x8(tree):
    """Phase: after X8. The readers run again on the copies alone: a read
    put back on the path built from rewrite/spec fails here, and so does a
    copy the filler never made (WR-release-tools-9)."""
    _advance_to_x8(tree)
    ids = readers(tree)
    assert ids
    done = run_pytest(tree, ids)
    assert done.returncode == 0, done.stdout + done.stderr


def test_the_layout_command_lays_the_tree_out(tmp_path):
    """Plan 8's command, as typed: ``python -B
    tests/unit/release_tools_layout.py <dir> --after-x8`` lays the tree out,
    fills the copies, removes rewrite/ and prints the path
    (WR-release-tools-15)."""
    dest = tmp_path / "typed"
    done = subprocess.run(
        [sys.executable, "-B", "tests/unit/release_tools_layout.py", str(dest), "--after-x8"],
        cwd=str(NEXT), capture_output=True, text=True,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.stdout.strip().endswith(str(dest))
    assert (dest / "CHANGELOG.md").is_file(), "the tree is laid out at the root"
    assert not (dest / "rewrite").exists(), "--after-x8 removed rewrite/"
    assert (dest / "tests" / "design" / "tables").is_dir(), "the copies are filled"
    assert (dest / ".git").is_dir(), "the tree is committed"
    # The layout writes inside dest and nowhere else: no `next` link beside
    # the tree, nothing of any other name in dest's parent
    # (WR-release-tools-C1-2).
    beside = sorted(path.name for path in tmp_path.iterdir() if path != dest)
    assert beside == [], f"the layout wrote outside its directory: {beside}"
    # A second run over the same directory is refused: a non-empty dir.
    again = subprocess.run(
        [sys.executable, "-B", "tests/unit/release_tools_layout.py", str(dest)],
        cwd=str(NEXT), capture_output=True, text=True,
    )
    assert again.returncode == 2
    assert "not empty" in again.stderr


def test_the_laid_files_are_the_trees_plus_the_kept_workflow(tmp_path):
    """ORCH-323: the tree the layout lays, its design copy aside, holds
    exactly the files of the tree's own listing and the one old workflow the
    promotion keeps, ``.github/workflows/semgrep.yml`` -- the sample
    project's covered ``factory.toml`` forced in with the rest, so the
    layout is the tree the promotion leaves, by count and by name."""
    root = lay_out(tmp_path / "repo")
    laid = set(
        subprocess.run(["git", "ls-files"], cwd=str(root), check=True,
                       capture_output=True, text=True).stdout.split()
    )
    laid -= {name for name in laid if name.startswith("rewrite/")}
    expected = set(
        subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                       cwd=str(NEXT), check=True,
                       capture_output=True, text=True).stdout.split()
    ) | {".github/workflows/semgrep.yml"}
    expected.discard(".venv")  # the interpreter's own link, not the tree's file
    assert laid == expected, sorted(laid ^ expected)[:20]


def test_the_kept_workflow_is_demanded(tmp_path, monkeypatch):
    """ORCH-323 part 1: ``lay_out`` insists on the workflow the promotion
    keeps. Where ``.github/workflows/semgrep.yml`` stands not in the
    repository that holds the tree, laying the tree out fails naming it."""
    import tests.unit.release_tools_layout as layout

    monkeypatch.setattr(layout, "_repository", lambda: (tmp_path, "next/"))
    with pytest.raises(AssertionError) as raised:
        layout.lay_out(tmp_path / "repo")
    assert "semgrep.yml" in str(raised.value), raised.value


def test_as_after_x8_the_checks_pass_on_the_copies_alone(tree):
    _advance_to_x8(tree)
    failures = _registry_failures(tree)
    assert failures == _tool_absent(), "\n".join(failures)


def test_the_reading_mjs_pass(tree):
    """Phase: after X8. The reading .mjs files run on the copies alone -- a
    read put back on the path built from rewrite/spec fails here."""
    _advance_to_x8(tree)
    done = run_node(tree, ["tests/workflows/ingest.test.mjs", "tests/workflows/universal.test.mjs"])
    assert done.returncode == 0, done.stdout + done.stderr


def test_a_planted_class_attribute_reader_is_counted_and_fails_there(tree):
    """co-spec-riders-C2-2: a test whose module holds a class attribute
    built on the constant ``rewrite`` — ``test_lint_close_frame``'s
    ``TestDesignHome`` shape — is a reader of the design: the walker counts
    it, and as after X8, where ``rewrite/`` is gone, the planted reader
    fails with the page its attribute names. Red with the old walker
    (``_bound_names`` alone): the planted case goes unseen and this test
    fails."""
    _advance_to_x8(tree)
    planted = tree / "tests" / "lint" / "test_planted_attribute_read.py"
    planted.write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "class TestDesignHome:\n"
        "    PAGE = NEXT / 'rewrite' / 'spec' / 'topics' / 'cycles.md'\n"
        "    def test_reads_through_the_attribute(self):\n"
        "        assert 'cycle' in self.PAGE.read_text(encoding='utf-8')\n",
        encoding="utf-8",
    )
    try:
        import tests.unit.release_tools_layout as layout

        ids = layout.readers(tree)
        wanted = ("tests/lint/test_planted_attribute_read.py"
                  "::TestDesignHome::test_reads_through_the_attribute")
        assert wanted in ids, f"the planted reader went unseen: {wanted!r} not in {ids!r}"
        done = run_pytest(tree, ["tests/lint/test_planted_attribute_read.py"])
        assert done.returncode != 0, "the planted reader must fail as after X8"
    finally:
        planted.unlink()
    # co-final-product-8-C1-5: the same at the other binding — a class
    # attribute bound to a design_path call, read as self.<name> (the very
    # shape tests/lint/test_lint_close_frame.py's TestDesignHome has). One
    # collector counts it; red with the collector module-only (the breaks
    # row), under which the planted case goes unseen.
    planted_path = tree / "tests" / "lint" / "test_planted_design_path_read.py"
    planted_path.write_text(
        "from tests.design import design_path\n"
        "class TestDesignPathHome:\n"
        "    PAGE = design_path('topics/cycles.md')\n"
        "    def test_reads_through_the_design_path_attribute(self):\n"
        "        assert 'cycle' in self.PAGE.read_text(encoding='utf-8')\n",
        encoding="utf-8",
    )
    try:
        ids = readers(tree)
        wanted_path = ("tests/lint/test_planted_design_path_read.py"
                       "::TestDesignPathHome::test_reads_through_the_design_path_attribute")
        assert wanted_path in ids, f"the planted design_path reader went unseen: {wanted_path!r} not in {ids!r}"
        # the real instance the finding names is counted too
        assert any(one.startswith("tests/lint/test_lint_close_frame.py::TestDesignHome::")
                   for one in ids), "TestDesignHome went unseen"
        done = run_pytest(tree, ["tests/lint/test_planted_design_path_read.py"])
        assert done.returncode == 0, ("the planted design_path reader reads the filled "
                                      "copies as after X8", done.stdout + done.stderr)
    finally:
        planted_path.unlink()


def test_a_planted_direct_read_fails_and_the_tie_names_what_is_gone(tree, tmp_path):
    """Phase: after X8 (``rewrite/`` is gone). A planted test that reads the
    spec by path fails there; with ``tables/step-methods.toml`` gone from the
    copies, the tie's failure names it (WR-agents-analysis-C2-1)."""
    _advance_to_x8(tree)
    planted = tree / "tests" / "lint" / "test_planted_direct_read.py"
    planted.write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "def test_reads_the_spec_by_path():\n"
        "    text = (NEXT / 'rewrite' / 'spec' / 'tables' / 'methods.toml').read_text()\n"
        "    assert 'name =' in text\n",
        encoding="utf-8",
    )
    done = run_pytest(tree, ["tests/lint/test_planted_direct_read.py"])
    assert done.returncode != 0, "a planted direct read must fail as after X8"
    planted.unlink()

    # The tie names the table gone from both homes.
    tie = tree / "tests" / "lint" / "test_planted_tie.py"
    tie.write_text(
        "from tests.design import design_path\n"
        "def test_the_owner_table():\n"
        "    design_path('tables/step-methods.toml').read_text()\n",
        encoding="utf-8",
    )
    gone = tree / "tests" / "design" / "tables" / "step-methods.toml"
    seed = gone.read_bytes()
    gone.unlink()
    try:
        done = run_pytest(tree, ["tests/lint/test_planted_tie.py"])
        assert done.returncode != 0
        assert "tables/step-methods.toml" in done.stdout + done.stderr
    finally:
        gone.write_bytes(seed)
        tie.unlink()
    _ = tmp_path


def test_spec_checks_fail_loudly_when_planted(tree, tmp_path):
    """RT-F8: an S_NOT_GENERATED in a fenced block and a `vsdd checkpoint`
    call with an unknown option, planted in the layout's spec, each make its
    registered check fail. The two checks read the spec through
    ``check.py``'s ``spec_markdown`` -- ``SPEC_DIR`` while it stands, and as
    after X8, where this phase stands, every page of the copies under
    ``tests/design`` -- so the planted page is read, not skipped in silence
    (lint-close took the xfail away)."""
    _advance_to_x8(tree)
    page = tree / "tests" / "design" / "topics" / "plant-md.md"
    page.write_text(
        "```js\nconst x = S_NOT_GENERATED;\n```\n"
        "vsdd checkpoint --who-knows one\n",
        encoding="utf-8",
    )
    module = _load_checker(tree)
    failure_names = []
    try:
        for name in ("spec_literals_are_the_generated_set", "checkpoint_calls_match_the_signature"):
            try:
                getattr(module, name)()
            except Exception:
                failure_names.append(name)
    finally:
        # The page is read now: it leaves the one tree of the module, or a
        # registry test after this one would meet it (lint-close).
        page.unlink()
    # Each check's failure is asserted by name (WR-release-tools-24): an
    # `assert failure_names` would be true with one of the two caught, and a
    # fix of one check would XPASS the strict marker unheard.
    assert sorted(failure_names) == [
        "checkpoint_calls_match_the_signature",
        "spec_literals_are_the_generated_set",
    ], failure_names


def test_after_prepare_no_check_fails_but_what_the_machine_owes(tmp_path, tmp_path_factory, monkeypatch):
    """A second tree of LY's: an entry under ``## [Unreleased]``,
    ``prepare`` with the double, then the registry — no check fails but what
    the machine owes (``_tool_absent``: L-SH's sentence where shellcheck is
    absent, fix-x3-shell-lint-C1-2). The two pins of ``1.0.0`` are gone
    (RT-F7, lint-close): ``plugin_manifest`` holds the version to the newest
    released heading of the changelog, and ``launcher_modes_on_a_live_project``
    holds ``vsdd --version`` to the manifest's version. Renamed by lint-close
    from ``test_after_prepare_the_one_failure_is_the_manifest_pin``, which
    named the failure it no longer expects."""
    root = lay_out(tmp_path_factory.mktemp("x3-prepare") / "promoted")
    changelog = root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8")
    if "## [Unreleased]" not in text:
        changelog.write_text(text + "\n## [Unreleased]\n- fixed the widget\n", encoding="utf-8")
    else:
        changelog.write_text(
            text.replace("## [Unreleased]", "## [Unreleased]\n- fixed the widget", 1),
            encoding="utf-8",
        )
    # The tree has no git history the tag check can refuse: a scratch tag
    # state, and the double at 9.9.9 above the floor.
    wrapper = root / "bin-claude" / "claude"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        "#!/bin/sh\nprintf '%s (Claude Code)\\n' '" + NEW + "'\n", encoding="utf-8"
    )
    wrapper.chmod(0o755)
    result = RL.prepare(root, "1.0.1", claude=str(wrapper), date="2026-12-02")
    assert result["ok"] is True and result["state"] == "prepared", result["problems"]

    import json

    manifest = json.loads(
        (root / "plugins" / "vsdd-factory" / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
    )
    assert manifest["version"] == "1.0.1", manifest["version"]
    failures = _registry_failures(root)
    assert failures == _tool_absent(), "\n".join(failures)
    _ = tmp_path
