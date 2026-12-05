"""A greenfield project's first manifest (ORCH-423, the ruling of
2026-12-04 14:35: the product gives).

Of a ``pyproject.toml``'s ``[tool.uv]``, the keys of ``_TOOL_UV_PASS_KEYS``
(``package`` and ``managed``, which the leg met, and the harmless keys of
uv's settings reference added for fix-first-manifest-C1-2) name no
dependency and no source of one: they pass unread, so the first manifest a
scaffold writes (the real rehearsal's leg, S-0.01 on 2026-12-04) is read and
its delivery opens no merge decision. Every other key of the table stays in
the rest (``dev-dependencies``, ``sources``, ...), and a new manifest WITH a
dependency still asks a person, by its entry. The rider: the
toolchain's own tools have their row in ``dependencies.toml``, the skeleton
says so, and the scaffold's method says what a first manifest may hold.

Measured on the base c579b2eb (2026-12-04): the leg's file, ``managed``
alone, and a manifest that gains ``package = false`` answered ``the rest of
the manifest changed``; a ``[dependency-groups]`` dev entry was read with its
entry. Tests ``ffm``.
"""

from __future__ import annotations

import json
import subprocess
import tomllib
from pathlib import Path

from tests.unit import delivery_fixtures as fx
from tests.unit import delivery_governed_fixtures as gf

PLUGIN = Path(fx.__file__).resolve().parents[2] / "plugins" / "vsdd-factory"


#: The real leg's file: the first manifest of the greenfield rehearsal
#: (S-0.01, 2026-12-04), new at the head, absent at the merge-base.
LEG = (
    "[project]\n"
    "name = \"greenfield\"\n"
    "version = \"0.1.0\"\n"
    "description = \"The first delivery.\"\n"
    "requires-python = \">=3.11\"\n"
    "dependencies = []\n"
    "\n"
    "[tool.uv]\n"
    "package = false\n"
)

#: The same first manifest with the toolchain's test runner declared in a dev
#: group — a dependency, read as an entry, a person's unless the approved
#: list holds its row.
LEG_WITH_DEV_GROUP = (
    "[project]\n"
    "name = \"greenfield\"\n"
    "version = \"0.1.0\"\n"
    "description = \"The first delivery.\"\n"
    "requires-python = \">=3.11\"\n"
    "dependencies = []\n"
    "\n"
    "[dependency-groups]\n"
    "dev = [\"pytest>=8\"]\n"
)

#: The nine keys of ``[project]`` that pass unread — the keys the scaffold
#: method names, which ``_read_pyproject`` strips from the rest. Measured on
#: the base (2026-12-04, fix-first-manifest-C1-1): ``keywords``,
#: ``classifiers``, ``maintainers``, ``dynamic`` and ``license-files`` stay
#: in the rest, so a builder writing one met ``the rest of the manifest
#: changed``.
NINE_PROJECT_KEYS = (
    ("name", "\"greenfield\""),
    ("version", "\"0.1.0\""),
    ("description", "\"The first delivery.\""),
    ("readme", "\"README.md\""),
    ("requires-python", "\">=3.11\""),
    ("license", "\"MIT\""),
    ("authors", "[{ name = \"Ada\" }]"),
    ("urls", "{ home = \"https://example.org\" }"),
    ("scripts", "{ prog = \"greenfield:main\" }"),
)

#: The five [project] keys that are not on the list: each alone keeps the
#: rest non-empty.
OUTSIDE_PROJECT_KEYS = (
    ("classifiers", "[\"Programming Language :: Python\"]"),
    ("keywords", "[\"factory\"]"),
    ("maintainers", "[{ name = \"Ada\" }]"),
    ("dynamic", "[\"version\"]"),
    ("license-files", "[\"LICEN[CS]E*\"]"),
)

#: The keys of ``[tool.uv]`` beside ``package`` and ``managed`` that uv's
#: settings reference measures as harmless as those two — each names no
#: dependency, no source, no index, no constraint on a dependency and no
#: resolution strategy (fix-first-manifest-C1-2; the reference read
#: 2026-12-04). ``required-version`` constrains uv itself, as
#: ``requires-python`` does; ``default-groups`` picks among dependency groups
#: whose entries are read anyway; ``build-backend`` is uv_build's layout
#: table, beside ``build-system.build-backend``, which passes; the rest are
#: operational (caches, concurrency, linking, Python management, previews).
HARMLESS_TOOL_UV_KEYS = (
    ("required-version", "\">=0.5\""),
    ("default-groups", "[\"dev\"]"),
    ("build-backend", "{ module-name = \"greenfield\" }"),
    ("cache-keys", "[{ file = \"requirements.txt\" }]"),
    ("cache-dir", "\".uv-cache\""),
    ("no-cache", "true"),
    ("compile-bytecode", "true"),
    ("link-mode", "\"hardlink\""),
    ("concurrent-downloads", "4"),
    ("concurrent-builds", "4"),
    ("concurrent-installs", "4"),
    ("python-preference", "\"only-managed\""),
    ("python-downloads", "\"automatic\""),
    ("preview-features", "[\"pyproject\"]"),
)

#: The keys of ``[tool.uv]`` that must stay in the rest — each names or tunes
#: a dependency, a source, an index, a constraint, a resolution strategy or
#: an install behaviour (fix-first-manifest-C1-2). Key: the TOML fragment
#: after ``<key> = ``; the values stand for the kind of thing the key holds,
#: which the reader serialises without interpreting.
OUTSIDE_TOOL_UV_KEYS = (
    ("dev-dependencies", "[\"pytest\"]"),
    ("sources", "{ torch = \"pytorch\" }"),
    ("index", "[{ name = \"internal\", url = \"https://example.org/p\" }]"),
    ("index-url", "\"https://example.org/p\""),
    ("extra-index-url", "[\"https://example.org/p\"]"),
    ("find-links", "[\"https://example.org/f\"]"),
    ("proxy-index", "{ pypi = \"https://example.org/px\" }"),
    ("no-index", "true"),
    ("constraint-dependencies", "[\"flask>=2\"]"),
    ("override-dependencies", "[\"flask==2\"]"),
    ("build-constraint-dependencies", "[\"setuptools>=68\"]"),
    ("extra-build-dependencies", "[\"wheel\"]"),
    ("exclude-dependencies", "[\"black\"]"),
    ("dependency-metadata", "[{ name = \"x\", version = \"1\", requires-dist = [] }]"),
    ("environments", "[\"3.12\"]"),
    ("required-environments", "[\"linux\"]"),
    ("conflicts", "[[{ name = \"a\" }, { name = \"b\" }]]"),
    ("resolution", "\"highest\""),
    ("prerelease", "\"allow\""),
    ("prerelease-package", "[{ name = \"a\", prerelease = \"allow\" }]"),
    ("fork-strategy", "\"fewest\""),
    ("index-strategy", "\"unsafe-best-match\""),
    ("exclude-newer", "\"2026-01-01T00:00:00Z\""),
    ("exclude-newer-package", "[{ name = \"a\", date = \"2026-01-01T00:00:00Z\" }]"),
    ("no-sources", "true"),
    ("no-sources-package", "[\"a\"]"),
    ("torch-backend", "\"cu126\""),
    ("allow-insecure-host", "[\"example.org\"]"),
    ("keyring-provider", "\"subprocess\""),
    ("http-proxy", "\"http://example.org\""),
    ("https-proxy", "\"https://example.org\""),
    ("no-proxy", "[\"example.org\"]"),
    ("system-certs", "true"),
    ("native-tls", "true"),
    ("config-settings", "{ a = { b = \"c\" } }"),
    ("config-settings-package", "[{ name = \"a\", setting = { b = \"c\" } }]"),
    ("extra-build-variables", "[\"v\"]"),
    ("no-build", "true"),
    ("no-build-package", "[\"a\"]"),
    ("no-build-isolation", "true"),
    ("no-build-isolation-package", "[\"a\"]"),
    ("no-binary", "true"),
    ("no-binary-package", "[\"a\"]"),
    ("require-build-hashes", "true"),
    ("upgrade", "[\"a\"]"),
    ("upgrade-package", "[\"a\"]"),
    ("reinstall", "[\"a\"]"),
    ("reinstall-package", "[\"a\"]"),
    ("workspace", "{ members = [\"libs/a\"] }"),
    ("pip", "{ extra-index-url = [\"https://example.org/p\"] }"),
    ("audit", "{ ignore = [\"GH-1\"] }"),
    ("publish-url", "\"https://example.org/pub\""),
    ("trusted-publishing", "\"always\""),
    ("python-install-mirror", "\"https://example.org/m\""),
    ("python-downloads-json-url", "\"https://example.org/j\""),
    ("graalpy-install-mirror", "\"https://example.org/m\""),
    ("pypy-install-mirror", "\"https://example.org/m\""),
    ("pyodide-install-mirror", "\"https://example.org/m\""),
)


def _manifest_with(key, value):
    """A first manifest whose ``[project]`` holds ``key`` alone."""
    return f"[project]\n{key} = {value}\n"


def _manifest_with_tool_uv(fragments):
    """A first manifest whose ``[tool.uv]`` holds ``fragments`` alone."""
    body = "".join(f"{key} = {value}\n" for key, value in fragments)
    return "[project]\nname = \"greenfield\"\nversion = \"0.1.0\"\n\n[tool.uv]\n" + body


def _new_manifest_changes(world, text):
    """``changes`` for a manifest the story branch adds: the scratch
    repository is built as tests/unit/test_delivery_governed_deps.py builds
    one (a real project, the manifest committed on the story branch).
    ``world`` is this call's own directory: one fixture world in it."""
    ns = fx.deliverable(world)
    tree = fx.story_tree(ns.root, fx.STORY)
    gf.worktree_write(ns.root, "pyproject.toml", text)
    head = fx._git(tree, "rev-parse", "HEAD").strip()
    from vsdd.delivery import dependencies

    return dependencies.changes(tree, ns.base, head, ["pyproject.toml"], [])


# ------------------------------------------------------- the reader (5.4) ---


def test_the_first_manifest_of_the_rehearsal_is_read(tmp_path):
    """Case 1: the real leg's file, new at the head — read, no unread file,
    no new entry, and the rest empty. Measured on the base: ``the rest of
    the manifest changed``."""
    from vsdd.delivery import dependencies

    made = dependencies.read("pyproject.toml", LEG)
    assert made is not None
    assert made.rest == ""
    assert made.entries == ()

    change = _new_manifest_changes(tmp_path / "first", LEG)
    assert change.unread == ()
    assert change.new == ()


def test_dev_dependencies_and_sources_stay_in_the_rest(tmp_path):
    """Cases 2 and 3: ``[tool.uv] dev-dependencies`` and
    ``[tool.uv.sources]`` name dependencies and a source of one: they stay in
    the rest, and the delivery waits for them."""
    from vsdd.delivery import dependencies

    made = dependencies.read("pyproject.toml", LEG.replace(
        "[tool.uv]\n", "[tool.uv]\ndev-dependencies = [\"pytest\"]\n"))
    assert made is not None and made.rest != ""

    change = _new_manifest_changes(tmp_path / "devdeps", LEG.replace(
        "[tool.uv]\n", "[tool.uv]\ndev-dependencies = [\"pytest\"]\n"))
    assert dict(change.unread)["pyproject.toml"] == "the rest of the manifest changed"

    made = dependencies.read("pyproject.toml", LEG + "\n[tool.uv.sources]\ntorch = \"pytorch\"\n")
    assert made is not None and made.rest != ""

    change = _new_manifest_changes(
        tmp_path / "sources", LEG + "\n[tool.uv.sources]\ntorch = \"pytorch\"\n")
    assert dict(change.unread)["pyproject.toml"] == "the rest of the manifest changed"


def test_tool_poetry_stays_in_the_rest(tmp_path):
    """A key of another tool table is not loosened: ``tool.poetry`` lies in
    the rest of a manifest that is read, so a first manifest holding it
    waits (the spec names tool.poetry beside npm overrides, go replace and
    cargo patch)."""
    from vsdd.delivery import dependencies

    made = dependencies.read("pyproject.toml", LEG + "\n[tool.poetry]\nname = \"x\"\n")
    assert made is not None and made.rest != ""

    change = _new_manifest_changes(
        tmp_path / "poetry", LEG + "\n[tool.poetry]\nname = \"x\"\n")
    assert dict(change.unread)["pyproject.toml"] == "the rest of the manifest changed"


def test_every_project_key_the_method_names_reads():
    """The nine ``[project]`` keys the scaffold method names, each alone in a
    first manifest, read with an empty rest; a key off the list
    (``classifiers``, measured, and its neighbours) keeps the rest."""
    from vsdd.delivery import dependencies

    for key, value in NINE_PROJECT_KEYS:
        made = dependencies.read("pyproject.toml", _manifest_with(key, value))
        assert made is not None, key
        assert made.rest == "", key
        assert made.entries == (), key

    for key, value in OUTSIDE_PROJECT_KEYS:
        made = dependencies.read("pyproject.toml", _manifest_with(key, value))
        assert made is not None, key
        assert made.rest != "", key


def test_each_measured_harmless_tool_uv_key_passes():
    """Each key of ``[tool.uv]`` the settings reference measures as harmless
    as ``package`` and ``managed`` passes unread: a first manifest holding it
    alone reads with an empty rest. Measured on the base
    (2026-12-04, fix-first-manifest-C1-2): ``default-groups`` and
    ``required-version`` answered ``the rest of the manifest changed``."""
    from vsdd.delivery import dependencies

    assert len(HARMLESS_TOOL_UV_KEYS) > 0
    for key, value in HARMLESS_TOOL_UV_KEYS:
        made = dependencies.read("pyproject.toml", _manifest_with_tool_uv([(key, value)]))
        assert made is not None, key
        assert made.rest == "", key
        assert made.entries == (), key


def test_the_tool_uv_keys_that_name_a_dependency_stay_in_the_rest():
    """Every key of ``[tool.uv]`` that names or tunes a dependency, a source,
    an index, a constraint, a resolution strategy or an install behaviour
    keeps the rest — a first manifest holding one waits for a person."""
    from vsdd.delivery import dependencies

    assert len(OUTSIDE_TOOL_UV_KEYS) > 0
    for key, value in OUTSIDE_TOOL_UV_KEYS:
        made = dependencies.read("pyproject.toml", _manifest_with_tool_uv([(key, value)]))
        assert made is not None, key
        assert made.rest != "", key
        carried = json.loads(made.rest).get("tool", {}).get("uv", {})
        assert key in carried, key


def test_a_dev_group_is_one_new_entry(tmp_path):
    """Case 4: a first manifest WITH a dependency is read and the entry is
    new: a person's by its entry unless the approved list holds it."""
    from vsdd.delivery import dependencies

    made = dependencies.read("pyproject.toml", LEG_WITH_DEV_GROUP)
    assert made is not None
    assert made.rest == ""
    assert len(made.entries) == 1
    assert tuple(made.entries[0]) == ("pypi", "pytest", ">=8")

    change = _new_manifest_changes(tmp_path / "group", LEG_WITH_DEV_GROUP)
    assert change.unread == ()
    assert len(change.new) == 1
    assert tuple(change.new[0]) == ("pypi", "pytest", ">=8")


def test_managed_alone_reads(tmp_path):
    """Case 5: ``managed = true`` names no dependency: a manifest whose
    ``[tool.uv]`` holds it alone is read. Measured on the base: ``the rest
    of the manifest changed``."""
    from vsdd.delivery import dependencies

    made = dependencies.read("pyproject.toml", LEG.replace("package = false",
                                                           "managed = true"))
    assert made is not None
    assert made.rest == ""
    assert made.entries == ()


def test_a_manifest_of_the_base_gaining_the_tool_table_is_no_rest_change(tmp_path):
    """Case 6: a manifest that stood at the merge-base and gains
    ``[tool.uv] package = false``: read, no change of the rest."""
    from vsdd.delivery import dependencies

    base_text = LEG.replace("\n[tool.uv]\npackage = false\n", "\n")
    repo = tmp_path / "older"
    repo.mkdir()

    def git(*args):
        done = subprocess.run(["git", *args], cwd=repo, capture_output=True,
                              text=True, check=True)
        return done.stdout.strip()

    git("init", "-q", "-b", "main")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    (repo / "pyproject.toml").write_text(base_text, encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "the manifest of the base")
    base = git("rev-parse", "HEAD")
    (repo / "pyproject.toml").write_text(LEG, encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "the tool table the scaffold adds")
    head = git("rev-parse", "HEAD")

    change = dependencies.changes(repo, base, head, ["pyproject.toml"], [])
    assert change.unread == ()
    assert change.new == ()


# ------------------------------------------- the rider: the approved list ---


def test_the_approved_row_carries_the_toolchains_test_runner(tmp_path):
    """Rider case 7: the approved list holds ``pypi, pytest, *``, the first
    manifest names ``pytest>=8`` in ``[dependency-groups] dev`` — read, the
    entry approved, no reason for a person (the measure of
    tests/unit/test_delivery_governed_need.py)."""
    ns = fx.deliverable(tmp_path)
    gf.dependencies_toml(ns.root, [
        {"ecosystem": "pypi", "name": "pytest", "version": "*"},
    ])
    gf.worktree_write(ns.root, "pyproject.toml", LEG_WITH_DEV_GROUP)
    fx.refresh(ns.root, fx.STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "merged", out


def test_without_the_row_the_reason_names_the_tool(tmp_path):
    """Rider case 8: the same first manifest, no row — the reason names
    pytest."""
    ns = fx.deliverable(tmp_path)
    gf.worktree_write(ns.root, "pyproject.toml", LEG_WITH_DEV_GROUP)
    fx.refresh(ns.root, fx.STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge", out
    assert out["needs_person"] == "dependency"
    assert "dependency pypi:pytest >=8" in out["detail"]


# ------------------------------------- the skeleton and the scaffold method ---


def test_the_method_names_the_nine_project_keys():
    """The scaffold method says exactly what the reader passes: the nine
    ``[project]`` keys that pass unread are named, and the approved list is
    located where it lives (fix-first-manifest-C1-1)."""
    method = (PLUGIN / "methods" / "repo-setup.md").read_text(encoding="utf-8")
    assert "first manifest" in method
    assert ("(`name`, `version`, `description`, `readme`, `requires-python`, "
            "`license`, `authors`, `urls`, `scripts`)") in method
    assert "the keys of `project` that pass unread" in method
    assert ".factory/specs/architecture/dependencies.toml" in method
    assert "`delivery.dependency_changes`" in method


def test_the_method_names_the_build_system_backend_key():
    """The step-2 sentence names ``build-system.build-backend``, which also
    passes unread (fix-first-manifest-C2-2): named beside the project keys,
    and the reader passes a first manifest that holds it with nothing in the
    rest — the entries come from ``[build-system] requires`` alone."""
    from vsdd.delivery import dependencies

    method = (PLUGIN / "methods" / "repo-setup.md").read_text(encoding="utf-8")
    assert "build-system.build-backend" in method

    made = dependencies.read(
        "pyproject.toml",
        '[project]\nname = "greenfield"\nversion = "0.1.0"\n\n'
        '[build-system]\nrequires = ["hatchling"]\nbuild-backend = "hatchling.build"\n',
    )
    assert made is not None
    assert made.rest == ""
    assert made.entries == (dependencies.Entry("pypi", "hatchling", ""),)


def test_the_skeleton_and_the_scaffold_method_say_it():
    """Rider case 9: the skeleton parses to nothing, names the toolchain's
    tools and ``*``; the scaffold method's sentence names ``summary`` and the
    tables that pass unread."""
    skeleton = (PLUGIN / "templates" / "dependencies.toml").read_text(encoding="utf-8")
    assert tomllib.loads(skeleton) == {}  # comments only, no table
    for phrase in ("test runner", "linter", "build backend", "toolchain", "*"):
        assert phrase in skeleton, phrase
    # the no-constraint case, spelled: a tool the manifest names with no
    # constraint takes *, an empty version approves nothing (C1-1 (3));
    # read over the comment's line wraps
    flowing = " ".join(word for line in skeleton.splitlines()
                       for word in line.lstrip("#").split())
    assert "no constraint" in flowing
    assert "An empty version approves nothing" in flowing

    method = (PLUGIN / "methods" / "repo-setup.md").read_text(encoding="utf-8")
    assert "`summary`" in method
    for phrase in ("tool.ruff", "tool.pytest", "tool.mypy", "tool.coverage",
                   "tool.uv", "package", "managed"):
        assert phrase in method, phrase
