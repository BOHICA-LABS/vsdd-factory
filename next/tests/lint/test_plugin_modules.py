"""No test module is registered as a pytest plugin (round fix-flags-jobs-plugins).

pytest reads the fixtures of a module once. A test file that names another
TEST module in its ``pytest_plugins`` gets that module's fixtures only where
the module was not collected as a test file earlier in the same run: the CI
part ``tests/unit/test_[e-i]*.py`` collected ``test_env_head_flow.py`` before
``test_flags_jobs_v.py`` and two tests ended "fixture 'patches' not found",
while the same two files in the other order passed. A fixture that more than
one file uses lives in a support module; this lint keeps the class out.

Two readings hold it, both from the round fix-flags-jobs-plugins-2. The
reader is closed: pytest reads the module attribute however it is bound, so
a binding of ``pytest_plugins`` is accepted only as one plain list of literal
names, wherever at the module level it stands (into ``if``, ``try`` and
``with`` as well); every other binding - an annotated or augmented
assignment, a for or with target, a value that is no literal - is reported.
And the fixtures are held to their registration: a test or fixture function
taking a support module's fixture as a parameter names a file that must have
it - it defines the fixture itself, or a conftest on its path provides it,
or the file registers the module in its own ``pytest_plugins``.
"""

from __future__ import annotations

import ast
import fnmatch
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
TESTS = NEXT / "tests"
#: pytest's own default for ``python_files``; pyproject.toml sets none.
TEST_FILE_PATTERNS = ("test_*.py", "*_test.py")

_DOWNHILL = (ast.If, ast.Try, ast.With, ast.AsyncWith)
if hasattr(ast, "TryStar"):  # every Python this tree runs on has it
    _DOWNHILL = _DOWNHILL + (ast.TryStar,)


def _statements(nodes):
    """The module-level statements, into the bodies of if, try and with."""
    for node in nodes:
        yield node
        if isinstance(node, _DOWNHILL):
            yield from _statements(node.body)
            yield from _statements(getattr(node, "orelse", []))
            yield from _statements(getattr(node, "finalbody", []))
            for handler in getattr(node, "handlers", []):
                yield from _statements(handler.body)


def _bound_names(target):
    """The plain names an assignment target binds."""
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target, ast.Starred):
        return _bound_names(target.value)
    if isinstance(target, (ast.Tuple, ast.List)):
        names = []
        for element in target.elts:
            names.extend(_bound_names(element))
        return names
    return []


def _plugin_bindings(tree):
    """``('list', line, names)`` for one plain literal binding of
    ``pytest_plugins``, ``('form', line)`` for every other binding."""
    for node in _statements(tree.body):
        if isinstance(node, ast.Assign):
            if not any("pytest_plugins" in _bound_names(target) for target in node.targets):
                continue
            try:
                value = ast.literal_eval(node.value)
            except (ValueError, SyntaxError):
                yield ("form", node.lineno)
                continue
            if isinstance(value, str):
                yield ("list", node.lineno, [value])
            elif isinstance(value, (list, tuple)) and all(isinstance(item, str) for item in value):
                yield ("list", node.lineno, list(value))
            else:
                yield ("form", node.lineno)
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
            if "pytest_plugins" in _bound_names(node.target):
                yield ("form", node.lineno)
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            if "pytest_plugins" in _bound_names(node.target):
                yield ("form", node.lineno)
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                if item.optional_vars and "pytest_plugins" in _bound_names(item.optional_vars):
                    yield ("form", node.lineno)


def _plugin_lists(root: Path = TESTS) -> list[tuple[Path, int, list[str]]]:
    """``(file, line, names)`` of every module-level ``pytest_plugins``."""
    found = []
    for path in sorted(root.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for binding in _plugin_bindings(tree):
            if binding[0] == "list":
                found.append((path, binding[1], binding[2]))
    return found


def _is_test_module(name: str) -> bool:
    last = name.rsplit(".", 1)[-1] + ".py"
    return any(fnmatch.fnmatch(last, pattern) for pattern in TEST_FILE_PATTERNS)


def _fixture_defs(tree) -> set[str]:
    """The names of a module's top-level ``@pytest.fixture`` functions."""
    names = set()
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            marked = (
                isinstance(decorator, ast.Attribute)
                and decorator.attr == "fixture"
                and isinstance(decorator.value, ast.Name)
                and decorator.value.id == "pytest"
            ) or (isinstance(decorator, ast.Name) and decorator.id == "fixture")
            if marked:
                names.add(node.name)
    return names


def _module_fixtures(name: str, base: Path, cache: dict) -> set[str]:
    """The fixtures the module ``name`` defines; empty unless it is a real,
    non-test module under ``base``."""
    if name not in cache:
        fixtures = set()
        module_file = base / (name.replace(".", "/") + ".py")
        if name.startswith("tests.") and not _is_test_module(name) and module_file.is_file():
            tree = ast.parse(module_file.read_text(encoding="utf-8"), filename=str(module_file))
            fixtures = _fixture_defs(tree)
        cache[name] = fixtures
    return cache[name]


def _conftest_fixtures(path: Path, base: Path, cache: dict) -> set[str]:
    """The fixtures the conftest.py files on ``path`` provide: theirs own, and
    those of the modules they register."""
    names: set[str] = set()
    here = path.parent
    top = base.resolve()
    while True:
        conftest = here / "conftest.py"
        if conftest.is_file():
            tree = ast.parse(conftest.read_text(encoding="utf-8"), filename=str(conftest))
            names |= _fixture_defs(tree)
            for binding in _plugin_bindings(tree):
                if binding[0] == "list":
                    for name in binding[2]:
                        names |= _module_fixtures(name, base, cache)
        if here.resolve() == top or here.parent == here:
            return names
        here = here.parent


def problems(root: Path = TESTS, base: Path = NEXT) -> list[str]:
    out = []
    trees = {}
    lists_by_file: dict[Path, list[tuple[int, list[str]]]] = {}
    for path in sorted(root.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        trees[path] = tree
        for binding in _plugin_bindings(tree):
            if binding[0] == "form":
                where = f"{path.relative_to(base)}:{binding[1]}"
                out.append(f"{where}: pytest_plugins is bound in another form than one plain list")
                continue
            _, line, names = binding
            lists_by_file.setdefault(path, []).append((line, names))
            where = f"{path.relative_to(base)}:{line}"
            for name in names:
                if _is_test_module(name):
                    out.append(f"{where}: pytest_plugins names the test module {name}")
                elif name.startswith("tests.") and not (base / (name.replace(".", "/") + ".py")).is_file():
                    out.append(f"{where}: pytest_plugins names {name}, which is no file")
    cache: dict = {}
    providers: dict[str, set[str]] = {}
    for path, got in lists_by_file.items():
        for _, names in got:
            for name in names:
                for fixture in _module_fixtures(name, base, cache):
                    providers.setdefault(fixture, set()).add(name)
    for path, tree in trees.items():
        defined = _fixture_defs(tree)
        registered: set[str] = set()
        for _, names in lists_by_file.get(path, []):
            for name in names:
                registered |= _module_fixtures(name, base, cache)
        on_path = _conftest_fixtures(path, base, cache) | defined | registered
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if not (node.name.startswith("test_") or node.name in defined):
                continue
            parameters = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
            for parameter in parameters:
                fixture = parameter.arg
                if fixture not in providers or fixture in on_path:
                    continue
                where = f"{path.relative_to(base)}:{node.lineno}"
                out.append(
                    f"{where}: {node.name} takes the fixture {fixture}, which the file"
                    " neither defines nor registers and no conftest on its path provides"
                )
    return out


def test_no_test_module_is_a_plugin():
    assert problems() == []


def test_the_lists_are_found():
    """The reader is not empty-handed: the flags fixture module is named by
    several files and the env-start support module by three."""
    names = [name for _, _, group in _plugin_lists() for name in group]
    assert names.count("tests.unit.env_head_fixtures") >= 3, names
    assert "tests.unit.flags_jobs_project" in names


def test_a_test_module_in_a_list_is_named(tmp_path):
    """The class itself, on a made tree: a list that names a test module, one
    that names a module with no file, and the bindings of pytest_plugins that
    are no plain list. Every branch of the reader is reached by a case of its
    own: a for target, a with target, a value that is no literal, a literal
    that is no list of strings, a tuple's target, and a plain list inside
    ``try``, ``except``, ``else``, ``finally`` and ``with`` (C2-1)."""
    tests = tmp_path / "tests" / "unit"
    tests.mkdir(parents=True)
    (tests / "helpers.py").write_text("", encoding="utf-8")
    (tests / "test_a.py").write_text('pytest_plugins = ["tests.unit.test_b", "tests.unit.helpers"]\n', encoding="utf-8")
    (tests / "test_b.py").write_text('pytest_plugins = "tests.unit.gone"\n', encoding="utf-8")
    (tests / "test_c.py").write_text('pytest_plugins: list[str] = ["tests.unit.test_b"]\n', encoding="utf-8")
    (tests / "test_d.py").write_text('pytest_plugins = []\npytest_plugins += ["tests.unit.test_b"]\n', encoding="utf-8")
    (tests / "test_e.py").write_text("if True:\n    pytest_plugins = ['tests.unit.test_b']\n", encoding="utf-8")
    (tests / "test_f.py").write_text('for pytest_plugins in [["tests.unit.test_b"]]:\n    pass\n', encoding="utf-8")
    (tests / "test_g.py").write_text("import contextlib\nwith contextlib.nullcontext(['tests.unit.test_b']) as pytest_plugins:\n    pass\n", encoding="utf-8")
    (tests / "test_h.py").write_text('X = "tests.unit.test_b"\npytest_plugins = [X]\n', encoding="utf-8")
    (tests / "test_i.py").write_text("pytest_plugins = [1]\n", encoding="utf-8")
    (tests / "test_j.py").write_text(
        "try:\n    pytest_plugins = ['tests.unit.test_b']\nexcept ImportError:\n"
        "    pytest_plugins = ['tests.unit.test_b']\nelse:\n"
        "    pytest_plugins = ['tests.unit.test_b']\nfinally:\n"
        "    pytest_plugins = ['tests.unit.test_b']\n", encoding="utf-8")
    (tests / "test_k.py").write_text('a, pytest_plugins = 1, ["tests.unit.test_b"]\n', encoding="utf-8")
    (tests / "test_l.py").write_text('with open("x") as handle:\n    pytest_plugins = ["tests.unit.test_b"]\n', encoding="utf-8")
    assert problems(tmp_path / "tests", tmp_path) == [
        "tests/unit/test_a.py:1: pytest_plugins names the test module tests.unit.test_b",
        "tests/unit/test_b.py:1: pytest_plugins names tests.unit.gone, which is no file",
        "tests/unit/test_c.py:1: pytest_plugins is bound in another form than one plain list",
        "tests/unit/test_d.py:2: pytest_plugins is bound in another form than one plain list",
        "tests/unit/test_e.py:2: pytest_plugins names the test module tests.unit.test_b",
        "tests/unit/test_f.py:1: pytest_plugins is bound in another form than one plain list",
        "tests/unit/test_g.py:2: pytest_plugins is bound in another form than one plain list",
        "tests/unit/test_h.py:2: pytest_plugins is bound in another form than one plain list",
        "tests/unit/test_i.py:1: pytest_plugins is bound in another form than one plain list",
        "tests/unit/test_j.py:2: pytest_plugins names the test module tests.unit.test_b",
        "tests/unit/test_j.py:6: pytest_plugins names the test module tests.unit.test_b",
        "tests/unit/test_j.py:8: pytest_plugins names the test module tests.unit.test_b",
        "tests/unit/test_j.py:4: pytest_plugins names the test module tests.unit.test_b",
        "tests/unit/test_k.py:1: pytest_plugins is bound in another form than one plain list",
        "tests/unit/test_l.py:2: pytest_plugins names the test module tests.unit.test_b",
    ]


def test_a_fixture_user_that_registers_nothing_is_named(tmp_path):
    """The registration rule, on a made tree: a test file whose test takes the
    support module's fixture and registers nothing is named, beside a file
    that registers; the same file is clean once it registers the module, or
    once a conftest on its path defines the fixture."""
    tests = tmp_path / "tests" / "unit"
    tests.mkdir(parents=True)
    (tests / "support.py").write_text(
        "@pytest.fixture\ndef patches():\n    return 1\n", encoding="utf-8"
    )
    (tests / "test_else.py").write_text(
        'pytest_plugins = ["tests.unit.support"]\n', encoding="utf-8"
    )
    user = 'def test_uses(patches):\n    assert patches\n'
    (tests / "test_use.py").write_text(user, encoding="utf-8")
    assert problems(tmp_path / "tests", tmp_path) == [
        "tests/unit/test_use.py:1: test_uses takes the fixture patches,"
        " which the file neither defines nor registers and no conftest on its path provides"
    ]
    (tests / "test_use.py").write_text(
        'pytest_plugins = ["tests.unit.support"]\n' + user, encoding="utf-8"
    )
    assert problems(tmp_path / "tests", tmp_path) == []
    (tests / "test_use.py").write_text(user, encoding="utf-8")
    (tests / "conftest.py").write_text("@pytest.fixture\ndef patches():\n    return 1\n", encoding="utf-8")
    assert problems(tmp_path / "tests", tmp_path) == []
    # A conftest whose pytest_plugins registers the support module provides
    # its fixtures to the files below it (C2-1, the eighth branch).
    (tests / "conftest.py").write_text(
        'pytest_plugins = ["tests.unit.support"]\n', encoding="utf-8"
    )
    (tests / "test_conf.py").write_text(user, encoding="utf-8")
    assert problems(tmp_path / "tests", tmp_path) == []
    # A fixture function whose own parameter is a support fixture is a user
    # too: the rule is not for test functions alone (C2-1, the ninth).
    (tests / "conftest.py").write_text("", encoding="utf-8")
    (tests / "test_wrap.py").write_text(
        "@pytest.fixture\ndef wrapped(patches):\n    return patches\n",
        encoding="utf-8",
    )
    assert problems(tmp_path / "tests", tmp_path) == [
        "tests/unit/test_conf.py:1: test_uses takes the fixture patches,"
        " which the file neither defines nor registers and no conftest on its path provides",
        "tests/unit/test_use.py:1: test_uses takes the fixture patches,"
        " which the file neither defines nor registers and no conftest on its path provides",
        "tests/unit/test_wrap.py:2: wrapped takes the fixture patches,"
        " which the file neither defines nor registers and no conftest on its path provides",
    ]
    # A provider whose fixture is the bare ``@fixture`` of ``from pytest
    # import fixture`` is a provider all the same, and its unregistered user
    # is named (C2-1, the tenth).
    (tests / "test_else.py").write_text(
        'pytest_plugins = ["tests.unit.support", "tests.unit.second"]\n',
        encoding="utf-8",
    )
    (tests / "second.py").write_text(
        "from pytest import fixture\n\n@fixture\ndef finish():\n    return 2\n",
        encoding="utf-8",
    )
    (tests / "test_finish.py").write_text(
        "def test_end(finish):\n    assert finish\n", encoding="utf-8"
    )
    assert problems(tmp_path / "tests", tmp_path) == [
        "tests/unit/test_conf.py:1: test_uses takes the fixture patches,"
        " which the file neither defines nor registers and no conftest on its path provides",
        "tests/unit/test_finish.py:1: test_end takes the fixture finish,"
        " which the file neither defines nor registers and no conftest on its path provides",
        "tests/unit/test_use.py:1: test_uses takes the fixture patches,"
        " which the file neither defines nor registers and no conftest on its path provides",
        "tests/unit/test_wrap.py:2: wrapped takes the fixture patches,"
        " which the file neither defines nor registers and no conftest on its path provides",
    ]
