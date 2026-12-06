# staging-only: the promotion commit deletes this file
"""The tree as cutover step X3 leaves it, and the readers' ids (CI-F2, the
``release-tools`` unit's proof; the x3 tests are its only callers).

``lay_out(dest)`` models cutover step X3 as RT-F9 words it: *move every
entry of ``next/`` to the root, the dot-entries too* — so ``.github/``,
``.nvmrc``, ``.gitignore`` and friends arrive beside ``plugins/`` — and it
lays the spec beside them at ``dest/rewrite/spec``, then commits, so the
registered checks that read git measure the copy. One tree a session: the
x3 module lays it out once and the tests walk it through the phases in
definition order (as after X3, then, after ``fill.py --write`` and the
removal of ``rewrite/``, as after X8).

``readers(root)`` gives the pytest ids of every design-reading test, by plan
7's rule: every test of a module that holds, anywhere in it or through a
name its module binds, a call of ``design_path``/``designPath`` or a string
constant ``rewrite`` or ``rewrite/spec`` — reads made through a helper
function of the module included — plus the explicit list of the files the
round's read-alone lines moved (WR-release-tools-9).
``test_release_tools_x3.py`` is left out: that file is the proof, not a
reader. So are the modules of ``RT_F5_NEXT_PARENT``, which reach the plugin
through the layout's ``next`` arithmetic (plan 1.3's row, RT-F5's to
rewrite): no ``next`` link is laid beside the tree
(WR-release-tools-C1-2). A child is
``sys.executable -B -m pytest -q -p no:cacheprovider <ids>`` with no bound in
seconds; every test keeps the template's environment.

As a command it lays a tree out for the whole check owed before the cutover
(plan 8):

    python -B tests/unit/release_tools_layout.py <dir> [--after-x8]
"""

from __future__ import annotations

import argparse
import ast
import importlib.util
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from tests.tree import copy_tree as _copy_tree  # noqa: E402
from tests.tree import repository as _repository  # noqa: E402

NEXT = Path(__file__).resolve().parents[2]

_PROOF = "test_release_tools_x3.py"

#: The files the unit's read-alone lines moved (RESOLUTIONS-proof.md 6.1),
#: named whole so the walker cannot miss a read made through a helper of the
#: module (WR-release-tools-9: the observe tests, TestAfterPromotionLayout,
#: TestSpecSkeletons). Their reads go through ``design_path`` and they run in
#: the layout. The layout builder itself reads no design file.
READ_ALONE_FILES = frozenset({
    "test_auto_allow_inputs.py",
    "test_gate_guard_subcommands.py",
    "test_session_rules_core.py",
    "test_spike_bounds_rule.py",
    "test_status_briefing.py",
    "test_cmd_env.py",
    "test_team_sync_facts.py",
    "test_team_sync_outcomes.py",
    "test_env_head_cli.py",
    "test_observe_event_types.py",
    "test_observe_stack_files.py",
    "test_state_decisions.py",
    "test_state_facade.py",
    "test_agent_files.py",
    "test_agents_analysis_files.py",
    "test_roster_lint.py",
    "test_seam_2_schema_names.py",
})

#: Plan 1.3's row, named for RT-F5: the design-reading tests that reach the
#: plugin through the promoted tree's ``next`` arithmetic -- ``parents[3] /
#: "next"`` of a test file's own path, or a constant built the same way --
#: measure the copy only while a link stands beside the layout, and no link
#: is laid (WR-release-tools-C1-2: the link was outside the tree it laid
#: out). The observe tests are level with ``tests/tree.py`` since then
#: (ORCH-317); the last of the row, kept by name until its holder
#: (fix-flags-jobs-plugins) brings it level too.
RT_F5_NEXT_PARENT = frozenset({
    "test_env_head_cli.py",
})


def _git(dest: Path, *arguments: str) -> None:
    subprocess.run(
        ["git", *arguments], cwd=str(dest), check=True, capture_output=True, text=True,
    )


def lay_out(dest: Path) -> Path:
    """Copy every entry of ``next/`` — the dot-entries too, every tracked
    file forced in (ORCH-323) — beside them the one old workflow the
    promotion keeps, and the spec, and commit. Returns ``dest``."""
    dest = Path(dest)
    _copy_tree(dest)
    shutil.copytree(NEXT / "tests" / "design", dest / "tests" / "design", dirs_exist_ok=True)
    shutil.copytree(_spec_home(), dest / "rewrite" / "spec")
    repository_top, _prefix = _repository()
    kept = repository_top / ".github" / "workflows" / "semgrep.yml"
    if not kept.is_file():
        raise AssertionError(f"the workflow the promotion keeps stands not: {kept}")
    target = dest / ".github" / "workflows" / "semgrep.yml"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(kept, target)
    _git(dest, "-c", "user.name=layout", "-c", "user.email=layout@example.invalid",
         "add", "-A")
    _git(dest, "-c", "user.name=layout", "-c", "user.email=layout@example.invalid",
         "commit", "-q", "--no-gpg-sign",
         "-m", "the tree as after cutover step X3, its design copy and the kept workflow")
    return dest


def _spec_home() -> Path:
    """The spec beside the tree, check.py's one resolver (SPEC_DIR)."""
    home = _check_tool().SPEC_DIR
    if not home.is_dir():
        raise AssertionError("no rewrite/spec beside this tree: the layout has no source")
    return home


def _check_tool():
    """tools/check.py loaded once by path (its SPEC_DIR is the one home)."""
    spec = importlib.util.spec_from_file_location("vsdd_check_for_layout", NEXT / "tools" / "check.py")
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


def run_pytest(root: Path, ids: list[str]) -> subprocess.CompletedProcess:
    """The reader child: the same line, no bound in seconds, the template's
    environment untouched."""
    import sys

    return subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", *ids],
        cwd=str(root), capture_output=True, text=True,
    )


def run_node(root: Path, files: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["node", "--test", *files], cwd=str(root), capture_output=True, text=True,
    )


def _design_calls(tree: ast.AST) -> int:
    """Whether the module holds a ``design_path`` call at all."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = node.func
            if isinstance(name, ast.Name) and name.id == "design_path":
                return True
            if isinstance(name, ast.Attribute) and name.attr == "design_path":
                return True
    return False


def _holds_rewrite_constant(node: ast.AST) -> bool:
    """Whether the node, walked whole, holds a string constant ``rewrite`` or
    ``rewrite/spec`` (plan 7's rule: a read by either name is a read). One
    predicate for every walker (WR-release-tools-C1-4)."""
    for item in ast.walk(node):
        if isinstance(item, ast.Constant) and isinstance(item.value, str):
            value = item.value
            if value in ("rewrite", "rewrite/spec") or value.startswith("rewrite/"):
                return True
    return False


def _rewrite_constants(tree: ast.AST) -> bool:
    """Whether the module holds a string constant ``rewrite`` or
    ``rewrite/spec`` (plan 7's rule: a read by either name is a read)."""
    return _holds_rewrite_constant(tree)


def _design_bound(tree: ast.Module) -> set[str]:
    """The module-level and class-level names bound to a value that reads the
    design — a ``design_path`` call, or a value that holds a string constant
    ``rewrite`` or ``rewrite/spec``: a module's ``PAGE = design_path(...)``
    and a class's ``PAGE = design_path(...)`` or
    ``PAGE = NEXT.parent / "rewrite" / "spec" / ...`` alike, read directly,
    through ``self.<name>``, or through a helper of the module. One
    collector of both kinds at both levels (co-spec-riders-C2-2, whose
    ``_bound_names`` saw only module-level ``design_path`` calls, and
    co-final-product-8-C1-5: a class attribute bound to ``design_path`` and
    read as ``self.<name>`` went unseen —
    tests/lint/test_lint_close_frame.py's ``TestDesignHome``)."""
    bound: set[str] = set()
    bodies: list = [tree.body]
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            bodies.append(node.body)
    for body in bodies:
        for node in body:
            targets, value = [], None
            if isinstance(node, ast.Assign):
                targets, value = node.targets, node.value
            elif isinstance(node, ast.AnnAssign):
                targets, value = [node.target], node.value
            if value is None or not (_design_calls(value)
                                     or _holds_rewrite_constant(value)):
                continue
            for target in targets:
                if isinstance(target, ast.Name):
                    bound.add(target.id)
    return bound


def _direct_reads(node: ast.AST, bound: set[str]) -> bool:
    """Whether the node, walked whole, holds a ``design_path`` call, a bound
    name, or a rewrite constant. A bound name read through an attribute —
    ``self.<name>`` of a class attribute — is a read too
    (co-spec-riders-C2-2)."""
    for item in ast.walk(node):
        if isinstance(item, ast.Call):
            name = item.func
            if (isinstance(name, ast.Name) and name.id == "design_path") or (
                isinstance(name, ast.Attribute)
                and (name.attr == "design_path" or name.attr in bound)
            ):
                return True
        if isinstance(item, ast.Name) and item.id in bound:
            return True
        if isinstance(item, ast.Attribute) and item.attr in bound:
            return True
        if isinstance(item, ast.Constant) and isinstance(item.value, str):
            if _holds_rewrite_constant(item):
                return True
    return False


def _reader_helpers(funcs: dict, bound: set[str]) -> set[str]:
    """The module's functions and methods that read the design, directly or
    through another of the module's helpers (WR-release-tools-9: a read made
    through a helper function the module binds is a read)."""
    status: dict[str, bool] = {}

    def calls_of(node: ast.AST) -> list[str]:
        found = []
        for item in ast.walk(node):
            if not isinstance(item, ast.Call):
                continue
            if isinstance(item.func, ast.Name) and item.func.id in funcs:
                found.append(item.func.id)
            elif isinstance(item.func, ast.Attribute) and item.func.attr in funcs:
                found.append(item.func.attr)
        return found

    def resolve(name: str, seen: set[str]) -> bool:
        if name in status:
            return status[name]
        if name in seen:
            return False
        seen.add(name)
        result = _direct_reads(funcs[name], bound) or any(
            resolve(callee, seen) for callee in calls_of(funcs[name])
        )
        status[name] = result
        return result

    for name in funcs:
        resolve(name, set())
    return {name for name, ok in status.items() if ok}


def readers(root: Path) -> list[str]:
    """The pytest ids of every design-reading test, the proof file out. A
    test qualifies by plan 7's rule: its body holds a ``design_path`` call,
    a name the module binds to one, a string constant ``rewrite`` or
    ``rewrite/spec``, or a call of a helper of its own module that reads the
    design (WR-release-tools-9). A test of the module that touches no design
    file — a lint of the file's own form, say — is not a reader."""
    ids: list[str] = []
    tests = Path(root) / "tests"
    for directory in sorted(tests.glob("*")):
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("test_*.py")):
            if path.name == _PROOF:
                continue
            if path.name in RT_F5_NEXT_PARENT:
                continue  # plan 1.3's row: the cutover doc's to rewrite (RT-F5)
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except SyntaxError:
                continue
            if not (
                path.name in READ_ALONE_FILES or _design_calls(tree) or _rewrite_constants(tree)
            ):
                continue
            bound = _design_bound(tree)
            # The module's functions and methods, by their bare names.
            funcs: dict = {}
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    funcs[node.name] = node
                elif isinstance(node, ast.ClassDef):
                    for item in node.body:
                        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            funcs[item.name] = item
            helpers = _reader_helpers(funcs, bound) if funcs else set()
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
                    if _test_reads(node, bound, helpers):
                        ids.append(f"{path.relative_to(root)}::{node.name}")
                elif isinstance(node, ast.ClassDef):
                    for item in node.body:
                        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name.startswith("test_"):
                            if _test_reads(item, bound, helpers):
                                ids.append(f"{path.relative_to(root)}::{node.name}::{item.name}")
    return ids


def _test_reads(node: ast.AST, bound: set[str], helpers: set[str]) -> bool:
    """Whether the test, walked whole, reads the design: a ``design_path``
    call, a bound name — read directly or through ``self.<name>`` — a
    rewrite constant, or a call of one of the module's reading helpers."""
    for item in ast.walk(node):
        if isinstance(item, ast.Call):
            name = item.func
            if isinstance(name, ast.Name) and (name.id == "design_path" or name.id in helpers):
                return True
            if isinstance(name, ast.Attribute) and (
                name.attr == "design_path" or name.attr in helpers or name.attr in bound
            ):
                return True
        if isinstance(item, ast.Name) and item.id in bound:
            return True
        if isinstance(item, ast.Attribute) and item.attr in bound:
            return True
        if isinstance(item, ast.Constant) and isinstance(item.value, str):
            if _holds_rewrite_constant(item):
                return True
    return False


# ---------------------------------------------------------------------- main


def _fill_copies(root: Path) -> None:
    """Cutover step X8's copy: the manifest's directories, filled from the
    spec the layout carried beside the tree."""
    manifest = root / "tests" / "design" / "MANIFEST.toml"
    dirs = tomllib.loads(manifest.read_text(encoding="utf-8"))["dirs"]
    fill_spec = importlib.util.spec_from_file_location("vsdd_fill_layout", root / "tests" / "design" / "fill.py")
    fill = importlib.util.module_from_spec(fill_spec)
    assert fill_spec is not None and fill_spec.loader is not None
    fill_spec.loader.exec_module(fill)
    result = fill.fill(root / "rewrite" / "spec", root / "tests" / "design", dirs)
    if result["state"] != "filled":
        raise AssertionError(f"the copies did not fill: {result['problems']}")


def fill_and_remove(root: Path) -> None:
    """Cutover step X8, as RT-F2 words it: first the copy, then the deletion
    of ``rewrite/``. One home, the command and the proof share
    (WR-release-tools-C1-4)."""
    _fill_copies(root)
    shutil.rmtree(root / "rewrite")


def main(argv: list[str] | None = None) -> int:
    """Lay the tree of cutover step X3 out at <dir>, optionally carry it to
    X8 (``--after-x8``: fill the copies and remove ``rewrite/``), and print
    the tree's path (plan 8; WR-release-tools-15)."""
    parser = argparse.ArgumentParser(
        prog="tests/unit/release_tools_layout.py",
        description="Lay the promoted tree out, as after cutover step X3 (and, with --after-x8, X8)",
    )
    parser.add_argument("dest", help="an empty directory of your own to lay the tree out in")
    parser.add_argument("--after-x8", action="store_true", help="fill the copies and remove rewrite/")
    given = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    dest = Path(given.dest)
    if dest.exists() and any(dest.iterdir()):
        print(f"ERROR {dest} is not empty: give a directory of your own", file=sys.stderr)
        return 2
    lay_out(dest)
    if given.after_x8:
        try:
            fill_and_remove(dest)
        except AssertionError as exc:
            print(f"ERROR {exc}", file=sys.stderr)
            return 2
    print(dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
