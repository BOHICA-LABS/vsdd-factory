"""The module map reader (plan wave-checks.md 3.6, grammars G-M and G-F,
tests T24 and T25): every accepted form, every refusal, the first match in
file order, and the registry cell as the one path."""

import pytest

from tests.unit import wave_checks_project as sample
from vsdd.gates.checks import modules
from vsdd.gates.checks.modules import Module, ModuleMapError

ROW = {"name": "tally", "paths": ["tally/*"], "criticality": "medium"}


@pytest.fixture()
def root(tmp_path):
    from tests.unit import wave_project

    return wave_project.make(tmp_path, []).root


def _write(root, text):
    path = root / sample.MAP_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _rows(root):
    return modules.read(root)


def test_accepted_forms(root):
    """T24: each accepted form — rows in file order, several paths, a literal
    path, every criticality the kill rates name."""
    _write(root, (
        "[[module]]\nname = \"one\"\npaths = [\"tally/*\"]\ncriticality = \"critical\"\n"
        "[[module]]\nname = \"two\"\npaths = [\"src/core/blade.py\", \"src/other/*\"]\n"
        "criticality = \"low\"\n"
    ))
    mods = _rows(root)
    assert [one.name for one in mods] == ["one", "two"]
    assert mods[0] == Module("one", ("tally/*",), "critical")
    assert mods[1].paths == ("src/core/blade.py", "src/other/*")
    assert modules.module_of(mods, "src/core/blade.py").name == "two"
    assert modules.module_of(mods, "src/core/blade" + ".py") is mods[1]


def test_absent_and_broken_maps(root):
    """T24: absent, not TOML, module not an array, bytes that are no UTF-8
    (WR-wave-checks-4) — each a ModuleMapError that names the map, and
    ``read`` never raises anything else for a file's content. An absent map
    carries no path, so the finding lands at the project configuration."""
    with pytest.raises(ModuleMapError) as absent:
        _rows(root)
    assert absent.value.path == ""
    _write(root, "module = 3\n")
    with pytest.raises(ModuleMapError) as excinfo:
        _rows(root)
    assert "array of tables" in str(excinfo.value)
    assert str(root / sample.MAP_REL) in (excinfo.value.path or "")
    _write(root, "not toml at all [[[\n")
    with pytest.raises(ModuleMapError) as excinfo:
        _rows(root)
    assert "not TOML" in str(excinfo.value)
    path = _write(root, "")
    path.write_bytes(b"[module]\nname = \xff\xfebroken\n")
    with pytest.raises(ModuleMapError) as excinfo:
        _rows(root)
    # the fault is the bare reason and rides with the map's own path — the
    # caller's line says ``cannot be read`` once (WR-wave-checks-C1-2)
    assert "utf-8" in str(excinfo.value), excinfo.value
    assert excinfo.value.path == str(path), excinfo.value


def test_row_refusals(root):
    """T24: name, paths and criticality refusals — empty and duplicate
    names, missing or empty paths, absolute and climbing paths, an unknown
    criticality."""
    refusals = [
        "[[module]]\nname = \"\"\npaths = [\"a\"]\ncriticality = \"low\"\n",
        "[[module]]\nname = \"x\"\ncriticality = \"low\"\n",
        "[[module]]\nname = \"x\"\npaths = []\ncriticality = \"low\"\n",
        "[[module]]\nname = \"x\"\npaths = [\"\"]\ncriticality = \"low\"\n",
        "[[module]]\nname = \"x\"\npaths = [\"/etc/*\"]\ncriticality = \"low\"\n",
        "[[module]]\nname = \"x\"\npaths = [\"a/../b\"]\ncriticality = \"low\"\n",
        "[[module]]\nname = \"x\"\npaths = [\"./a/*\"]\ncriticality = \"low\"\n",
        "[[module]]\nname = \"x\"\npaths = [\"a/./b\"]\ncriticality = \"low\"\n",
        "[[module]]\nname = \"x\"\npaths = [\"a//b\"]\ncriticality = \"low\"\n",
        "[[module]]\nname = \"x\"\npaths = [\"a/*\"]\ncriticality = \"immense\"\n",
        "[[module]]\nname = \"x\"\npaths = [\"a/*\"]\n",
        "[[module]]\nname = \"x\"\npaths = [\"a/*\"]\ncriticality = \"low\"\n"
        "[[module]]\nname = \"x\"\npaths = [\"b/*\"]\ncriticality = \"low\"\n",
    ]
    for text in refusals:
        _write(root, text)
        with pytest.raises(ModuleMapError):
            _rows(root)


def test_first_match_and_ties(tmp_path, root):
    """T25 (G-F): the first module in file order wins a tie — a later
    literal path does not outrank an earlier glob; within a module, the
    first glob; the path is the registry cell with no wildcard, so a literal
    path matches only itself."""
    _write(root, (
        "[[module]]\nname = \"first\"\npaths = [\"tally/blade.py\", \"tally/*\"]\n"
        "criticality = \"high\"\n"
        "[[module]]\nname = \"second\"\npaths = [\"tally/*\"]\ncriticality = \"low\"\n"
    ))
    mods = _rows(root)
    assert modules.module_of(mods, "tally/blade.py").name == "first"
    assert modules.module_of(mods, "tally/other.py").name == "first"
    assert modules.module_of(mods, "elsewhere/blade.py") is None
    # the map's path is the registry cell, exactly
    assert root / sample.MAP_REL == sample.write_modules(root, [ROW])

    # a second module's literal path is no shortcut in front of file order
    _write(root, (
        "[[module]]\nname = \"glob\"\npaths = [\"tally/*\"]\ncriticality = \"high\"\n"
        "[[module]]\nname = \"literal\"\npaths = [\"tally/blade.py\"]\n"
        "criticality = \"low\"\n"
    ))
    mods = _rows(root)
    assert modules.module_of(mods, "tally/blade.py").name == "glob", mods
    assert modules.module_of(mods, "tally/other.py").name == "glob"


def test_registry_cell_is_the_home(tmp_path, monkeypatch):
    """The map's path comes from the artifacts policy's ``module-map`` cell,
    read, not retyped: with the cell moved, ``map_path`` and ``read`` follow
    it (WR-wave-checks-11), a path retyped here as a literal would not."""
    from vsdd.policy import load as load_policy

    cell = load_policy("artifacts")["module-map"]["glob"]
    assert sample.MAP_REL == cell
    assert sample.write_modules(tmp_path, []) == tmp_path / cell

    moved = ".factory/specs/architecture/moved-modules.toml"
    real_load = load_policy

    def moved_load(name):
        if name == "artifacts":
            return {"module-map": {"glob": moved}}
        return real_load(name)

    monkeypatch.setattr(modules, "load_policy", moved_load)
    assert modules.map_path(tmp_path) == tmp_path / moved
    from tests.unit import wave_project

    root = wave_project.make(tmp_path / "proj", []).root
    path = root / moved
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "[[module]]\nname = \"moved\"\npaths = [\"src/*\"]\ncriticality = \"low\"\n",
        encoding="utf-8")
    mods = modules.read(root)
    assert [one.name for one in mods] == ["moved"], mods
