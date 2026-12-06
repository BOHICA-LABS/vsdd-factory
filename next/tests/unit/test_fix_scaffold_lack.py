"""The readiness lack ``scaffold`` asks for a source file of the product
(ORCH-373): one tracked file at the integration head whose one class is
``source`` and that is no document. A repository that holds only the
brief's notes, a README or a licence keeps its scaffold chore; a package
at the repository's root, a src layout or a lone script never lacked it.

Measured on the base before the change: the recipe, the README and the
manifest cases red, the code cases green."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

from tests.unit import gate_plan_project as gp
from tests.unit import survey_plan_project as spp
from tests.unit._repo import _git, run_init, set_keys
from tests.unit.state_fixtures import approve_spec, open_cycle, spec_file
from vsdd.gates import gate_plan
from vsdd.gates import planlib as PL
from vsdd.gates import schedule

TOOLCHAIN = (
    "[commands]\ntest = \"true\"\ntest_report = \"junit:build/junit.xml\"\n\n"
    "[paths]\ntests = [\"tests/**\"]\nrepo_config = [\".gitignore\"]\n"
    "manifests = [\"pyproject.toml\"]\n"
)


def _repo(tmp_path, files: dict, name: str = "proj") -> Path:
    """A repository as a person's: one commit holding `files`, then the
    real init."""
    root = Path(tmp_path) / name
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "develop")
    _git(root, "config", "user.email", "factory@example.test")
    _git(root, "config", "user.name", "Factory Test")
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the first commit")
    assert run_init(root, "init") == 0
    return root


def _paths(root) -> dict:
    return tomllib.loads((root / ".factory" / "factory.toml").read_text())["paths"]


def _to_the_plan(root, tmp_path) -> dict:
    """The brief approved; a specification with one contract and a valid
    toolchain file approved; the plan survey run through the command."""
    set_keys(root, "delivery", mode="local")
    open_cycle(root, "c-1")
    spp.approve_brief(root, "c-1")
    spec_file(root, gp.SUBSYSTEM_REL, gp.SUBSYSTEM)
    spec_file(root, gp.DOMAIN_REL, gp.DOMAIN)
    spec_file(root, gp.CONTRACT_REL, gp.CONTRACT_MD)
    spec_file(root, ".factory/specs/architecture/toolchain.toml", TOOLCHAIN)
    approve_spec(root, "c-1")
    code, out, err = spp.vsdd(root, "survey", "plan", "--json",
                              key=spp.caller_key(root), tmp=tmp_path)
    assert code == 0, err
    return json.loads(out)


def _lacks(root) -> list:
    from vsdd.config import load

    return PL.lacks(root, load(root / ".factory" / "factory.toml"))


def _ready_keys(root):
    passed, findings, failures, metrics = gate_plan.evaluate(root, "c-1")
    keys = sorted(one["key"] for one in findings
                  if one["key"].startswith("P-READY"))
    return keys, passed, failures


def _chore(story, method, depends=None):
    chore = "kind: chore\nimpl_method: {method}".format(method=method)
    return gp.story_md(story, kind="chore", contracts=[],
                       depends_on=depends).replace(
        "kind: chore", chore).replace("### AC-1\n", "")


def _layer(root, stories):
    rows = {}
    for sid in stories:
        meta = PL.story_meta(root, sid)[0]
        rows[sid] = {"priority": (1, [sid]),
                     "depends_on": list(meta.get("depends_on") or []),
                     "kind": meta.get("kind"), "method": PL.impl_method(meta),
                     "done": False, "placed": ""}
    return schedule.layer(rows, fixed={}, done=set(), limit=24)


def test_the_proofs_recipe_from_init_to_the_plan(tmp_path):
    """The proof's recipe: one commit holding a notes file; the whole way
    from the real init through the plan gate and its schedule. The
    toolchain names a test command and its report alone, so the project
    lacks the scaffold alone (ORCH-684: the scaffold chore's green gate
    writes the first test) and the one chore meets the gate; a toolchain
    chore a plan carries anyway is taken and placed alone after the
    scaffold."""
    root = _repo(tmp_path, {"notes/tally.md": "# Tally\n\nA helper.\n"})
    assert _paths(root)["source"] == ["**"]
    survey = _to_the_plan(root, tmp_path)
    assert survey.get("ok"), survey
    paths = _paths(root)
    assert paths["tests"] == ["tests/**"]
    assert paths["repo_config"] == [".gitignore"]
    assert paths["manifests"] == ["pyproject.toml"]
    lacks = _lacks(root)
    assert lacks == ["scaffold"], lacks
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01"))
    keys, passed, _ = _ready_keys(root)
    assert len(keys) == 1 and "scaffold" in keys[0], keys
    gp.write_story(root, "S-0.01", _chore("S-0.01", "repo-setup"))
    gp.write_story(root, "S-1.01",
                   gp.story_md("S-1.01", depends_on=["S-0.01"]))
    keys, passed, failures = _ready_keys(root)
    assert keys == [] and passed, (keys, passed, failures[:4])
    waves = _layer(root, ("S-0.01", "S-1.01"))
    assert waves["W-01"] == ["S-0.01"], waves
    assert waves["W-02"] == ["S-1.01"], waves
    # a toolchain chore written anyway is taken, and the layering places it
    # alone after the scaffold
    gp.write_story(root, "S-0.02", _chore("S-0.02", "toolchain"))
    keys, passed, failures = _ready_keys(root)
    assert keys == [] and passed, (keys, passed, failures[:4])
    gp.write_story(root, "S-1.01",
                   gp.story_md("S-1.01", depends_on=["S-0.01", "S-0.02"]))
    keys, passed, failures = _ready_keys(root)
    assert keys == [] and passed, (keys, passed, failures[:4])
    waves = _layer(root, ("S-0.01", "S-0.02", "S-1.01"))
    assert waves["W-01"] == ["S-0.01"], waves
    assert waves["W-02"] == ["S-0.02"], waves


@pytest.mark.parametrize("name, files, want", [
    ("the brief's copy alone", {"notes/tally.md": "# Tally\n"}, True),
    ("a README and a licence", {"README.md": "# x\n", "LICENSE": "MIT\n"},
     True),
    ("a README, a .gitignore and a manifest",
     {"README.md": "# x\n", ".gitignore": "build/\n",
      "pyproject.toml": "[project]\nname='x'\n"}, True),
    ("a package at the root",
     {"notes/tally.md": "# Tally\n", "tally/__init__.py": "",
      "tally/stats.py": "def mean(v):\n    return 0\n"}, False),
    ("a src layout with tests",
     {"README.md": "# x\n", "src/module.py": "value = 1\n",
      "tests/test_module.py": "def test_x():\n    assert True\n"}, False),
    ("a script alone", {"tool.sh": "#!/bin/sh\n"}, False),
    ("documents in the docs directory",
     {"docs/conf.py": "project = 'x'\n", "docs/index.rst": "Title\n=====\n"},
     True),
    ("a bare README", {"README": "# x\n"}, True),
    ("twin licences", {"README.md": "# x\n", "LICENSE-MIT": "MIT\n",
                       "LICENSE-APACHE": "Apache\n"}, True),
    ("the lesser licence", {"README.md": "# x\n", "COPYING.LESSER": "LGPL\n"},
     True),
    ("a changelog", {"README.md": "# x\n", "CHANGELOG": "# log\n"}, True),
    ("attributes beside the readme",
     {"README.md": "# x\n", ".gitattributes": "*.png binary\n"}, True),
    ("an unknown name under notes", {"notes/idea": "thinking\n"}, False),
    ("the pre-commit configuration alone",
     {".pre-commit-config.yaml": "repos: []\n"}, True),
    ("an editor settings directory",
     {".vscode/settings.json": "{}\n"}, True),
    ("a python module named after the licence",
     {"license.py": "value = 1\n"}, False),
    ("an upper-case news file", {"NEWS": "# news\n"}, True),
])
def test_which_repositories_lack_the_scaffold(tmp_path, name, files, want):
    root = _repo(tmp_path, files)
    lacks = _lacks(root)
    assert ("scaffold" in lacks) is want, (name, lacks)


def test_which_names_are_documents():
    """A suffixed name, and the part of the lower-cased name before its
    first ``.`` or ``-``, against the document stems: a stem is a document
    where the name holds no further ``.`` (``README``, ``LICENSE-MIT``,
    ``CHANGELOG``, ``Copying``) or the stem is upper-case letters only in
    its own spelling (``COPYING.LESSER``); a bare upper-case name with no
    stem (``NEWS``, ``TODO``, ``AUTHORS``, ``CONTRIBUTING``) is a document
    too. A stem that a code suffix follows is source again (``license.py``,
    ``readme-gen.sh``, ``changelog.py``, ``notice.sh``, ``authors.py``);
    ``notes.md.py``, ``tool.sh`` and a name the stems do not name
    (``notes/idea``) keep their source."""
    assert not PL._is_document("notes.md.py")
    assert not PL._is_document("tool.sh")
    assert not PL._is_document("notes/idea")
    assert not PL._is_document("license.py")
    assert not PL._is_document("readme-gen.sh")
    assert not PL._is_document("changelog.py")
    assert not PL._is_document("notice.sh")
    assert not PL._is_document("authors.py")
    assert PL._is_document("NOTES.MD")
    assert PL._is_document("LICENSE")
    assert PL._is_document("Licence.txt")
    assert PL._is_document("Copying")
    assert PL._is_document("NOTICE")
    assert PL._is_document("docs/README.md")
    assert PL._is_document("README")
    assert PL._is_document("LICENSE-MIT")
    assert PL._is_document("COPYING.LESSER")
    assert PL._is_document("CHANGELOG")
    assert PL._is_document("AUTHORS")
    assert PL._is_document("CONTRIBUTING")
    # The stems' own witnesses: a lower-case bare name is a document only
    # through the stem rule (the bare upper-case rule cannot cover it).
    assert PL._is_document("authors")
    assert PL._is_document("contributing")
    assert PL._is_document("NEWS")
    assert PL._is_document("TODO")


def test_a_gitignore_committed_after_init(tmp_path):
    """A `.gitignore` the detection did not see is still no source file of
    the product: committed after init it is of the class source by
    fall-through, and the reader drops it as a root configuration file. The
    repository lacks the scaffold either way once repo_config names the
    file, as the toolchain file does at `survey plan`."""
    root = _repo(tmp_path, {"notes/tally.md": "# Tally\n"})
    root.joinpath(".gitignore").write_text("build/\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "ignore after init")
    assert "scaffold" in _lacks(root), _lacks(root)
    set_keys(root, "paths", repo_config=[".gitignore"])
    assert "scaffold" in _lacks(root), _lacks(root)


@pytest.mark.parametrize("name", [".editorconfig", ".flake8"])
def test_root_configuration_committed_after_init(tmp_path, name):
    """A configuration file of the root the detection did not see is still
    no source file of the product: committed after init it is of the class
    source by fall-through, and the reader drops it — any path a part of
    which begins with a dot is a root configuration file."""
    root = _repo(tmp_path, {"notes/tally.md": "# Tally\n"})
    root.joinpath(name).write_text("x = 1\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", f"add {name}")
    assert "scaffold" in _lacks(root), (name, _lacks(root))


def test_a_code_file_named_after_the_stem_is_source(tmp_path):
    """A repository of README.md with license.py: the python module is a
    source file of the product, and the repository does not lack the
    scaffold (the stem is read only where no code suffix follows)."""
    root = _repo(tmp_path, {"README.md": "# x\n", "license.py": "value = 1\n"})
    assert "scaffold" not in _lacks(root), _lacks(root)


def test_a_delivered_scaffold_chore_meets_the_lack(tmp_path):
    """The caution's case, through the real commands: the repository's
    files are all configuration, and the scaffold's repo-setup chore stands
    done in the plan of the current cycle — the lack is met, and a
    delivered scaffold is not asked for twice. With the chore still a
    draft, the lack is asked. A delivered chore of another method, and a
    delivered story of another kind carrying the repo-setup method, meet
    nothing: both guards of ``_scaffold_done`` are read on the way
    (co-final-product-C1-1)."""
    from vsdd.state.cycles import closure_update

    root = _repo(tmp_path, {"README.md": "# x\n", ".gitignore": "build/\n"})
    open_cycle(root, "c-1")
    # The two delivered non-scaffold units stand first: a chore of another
    # method, and a story of another kind carrying the repo-setup method.
    gp.write_story(root, "S-0.02", _chore("S-0.02", "toolchain"))
    other_kind = gp.story_md("S-0.03", kind="feature", contracts=[]).replace(
        "kind: feature",
        "kind: feature\nimpl_method: repo-setup",
    ).replace("### AC-1\n", "")
    gp.write_story(root, "S-0.03", other_kind)
    for sid, sha in (("S-0.02", "1" * 40), ("S-0.03", "2" * 40)):
        closure_update(
            root, "c-1", "story", sid,
            lambda record, merged=sha: record.setdefault("delivery", {}).update(
                {"merged_sha": merged}),
        )
    assert "scaffold" in _lacks(root), _lacks(root)
    keys, _, _ = _ready_keys(root)
    assert any("lack: scaffold" in one for one in keys), keys
    gp.write_story(root, "S-0.01", _chore("S-0.01", "repo-setup"))
    assert "scaffold" in _lacks(root), _lacks(root)
    closure_update(
        root, "c-1", "story", "S-0.01",
        lambda record: record.setdefault("delivery", {}).update(
            {"merged_sha": "0" * 40}),
    )
    lacks = _lacks(root)
    assert "scaffold" not in lacks, lacks
    assert "harness" in lacks, lacks
    keys, _, _ = _ready_keys(root)
    assert not any("lack: scaffold" in one for one in keys), keys


def test_document_named_repositories(tmp_path):
    """Through the commands: `license.py` and `notes.md.py` are source
    files of the product; upper-cased documents are documents."""
    root = _repo(tmp_path, {"notes/tally.md": "# Tally\n"})
    root.joinpath("license.py").write_text("value = 1\n", encoding="utf-8")
    root.joinpath("notes.md.py").write_text("value = 2\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "code")
    assert "scaffold" not in _lacks(root), _lacks(root)
    root = _repo(tmp_path, {"NOTES.MD": "# n\n", "LICENSE": "MIT\n"},
                 name="proj-named")
    assert "scaffold" in _lacks(root), _lacks(root)


def test_one_classification_pays_for_a_large_repository(tmp_path, monkeypatch):
    """The reader stops at the first source file, in sorted order: a large
    repository pays one classification, not one a file."""
    files = {"app_main.py": "value = 1\n"}
    for index in range(9):
        files[f"mod_{index:02d}.py"] = "value = 1\n"
    files["notes/tally.md"] = "# Tally\n"
    root = _repo(tmp_path, files)
    import vsdd.project

    calls: list[str] = []
    real = vsdd.project.path_class

    def counting(path, *, root=None, config=None):
        calls.append(str(path))
        return real(path, root=root, config=config)

    monkeypatch.setattr(vsdd.project, "path_class", counting)
    lacks = _lacks(root)
    assert "scaffold" not in lacks, lacks
    assert len(calls) == 1, calls
def test_repo_config_names_are_planlib_root_configs():
    """ORCH-478: the one constant ``REPO_CONFIG_NAMES`` of
    ``state.detection`` is the home of the repository's root configuration
    names, and every name of the constant is a root configuration file for
    planlib -- the dotted names by its dot rule, the named tool
    configurations by the membership the constant supplies. The constant
    is not empty, and a bare name it does not know is no root
    configuration of planlib's."""
    from vsdd.gates.planlib import _is_root_config
    from vsdd.state.detection import REPO_CONFIG_NAMES

    assert REPO_CONFIG_NAMES, "the constant holds no name"
    for name in REPO_CONFIG_NAMES:
        assert _is_root_config(name), name
    assert not _is_root_config("setup.cfg"), (
        "a bare name the constant does not know is accepted: the constant "
        "and planlib's membership have drifted")
