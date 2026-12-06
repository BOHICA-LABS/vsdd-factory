"""ORCH-553's S-METHOD (a ``spec`` gate check of its own): a verification
property whose method the release gate measures stands only where its
command and the harness class are set. The forms are the round's measure,
judged through the same dispatcher the landed spec-gate tests use — no real
project run, no session. The method words are the release gate's own set
(``gates/checks/properties.py::METHODS``), never a list of this file's own;
the command keys are the formal check's own rows; the harness class's
spelling is the shipped classes table's ``from_config`` — none retyped."""

from __future__ import annotations

import io
import json
import subprocess
import time
from pathlib import Path

from tests.tree import tree_path
from vsdd.cli import dispatch
from vsdd.gates.checks import formal
from vsdd.gates.checks.properties import LISTED, METHODS

TOOLCHAIN_NAME = "toolchain.toml"

VP = """---
id: {ident}
title: The property {ident}
status: {status}
method: {method}
contracts: [BC-1.01.001]
module:
harness:
---

## VP: The behaviour
The behaviour holds.
"""

TOOLCHAIN_PAIR = (
    "[commands]\n"
    'test = "true"\n'
    'test_report = "junit:build/junit.xml"\n'
    "\n[paths]\n"
    'tests = ["tests/**"]\n'
)

TOOLCHAIN_FULL = (
    "[commands]\n"
    'test = "true"\n'
    'test_report = "junit:build/junit.xml"\n'
    "proofs = \"prove {property}\"\n"
    "fuzz = \"fuzz {seconds}\"\n"
    "\n[paths]\n"
    'tests = ["tests/**"]\n'
    'harness = ["harness/**"]\n'
)

CURES = "or give the property a method the project can run (unit, property or manual)"


def _fuzz_key() -> str:
    """The command key the release gate's fuzz row runs."""
    return formal.FUZZ.name


def _proofs_key() -> str:
    """The command key the release gate's proofs row runs."""
    return formal.PROOFS.name


def _harness_spelling() -> str:
    """``[paths].harness`` as the shipped classes table names the class."""
    from vsdd.policy import load as load_policy

    from_config = str(load_policy("classes")["harness"]["from_config"])
    table, key = from_config.split(".", 1)
    return f"[{table}].{key}"


def _vp(root, ident, method, *, status="draft", commit=True):
    """One verification-property file beside the builder's specification;
    committed through the state store unless ``commit`` is false."""
    text = VP.format(ident=ident, method=method, status=status)
    rel = f".factory/specs/architecture/properties/{ident}.md"
    if commit:
        from tests.unit.state_fixtures import spec_file

        return spec_file(root, rel, text)
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _toolchain(root, body):
    from tests.unit.state_fixtures import spec_file

    return spec_file(root, f".factory/specs/architecture/{TOOLCHAIN_NAME}", body)


def _run(root, *args):
    """One in-process run of ``vsdd`` through the dispatcher."""
    environ = {"HOME": str(Path(root).parent)}
    environ.setdefault("VSDD_CALLER", _caller(root))
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), *args, "--json"],
        stdout=out, stderr=err, stdin_tty=True, environ=environ,
    )
    return code, (json.loads(out.getvalue()) if out.getvalue() else {}), err.getvalue()


def _caller(root):
    from tests.unit import story_ready

    return story_ready.write_caller(root)


def _s_method(result):
    return [one for one in result["findings"] if one["key"].startswith("S-METHOD:")]


def _assert_uncommitted_shape(result, expected_paths, method_by_ident):
    """Three findings of the key, one a property, each on its own file."""
    found = _s_method(result)
    assert len(found) == len(expected_paths), found
    paths = sorted(one["location"]["path"] for one in found)
    assert paths == sorted(expected_paths), paths
    assert len({one["key"] for one in found}) == len(expected_paths)
    for one in found:
        assert one["owner"] == "architect", one
        ident = Path(one["location"]["path"]).stem
        method = method_by_ident[ident]
        message = one["observed"]
        assert ident in message and method in message, message
        assert _harness_spelling() in message, message
        assert TOOLCHAIN_NAME in message, message
        assert CURES in message, message
    return found


def test_form1_three_measured_properties_without_command_or_harness(tmp_path):
    """Form 1: one model-check, two fuzz, no toolchain file — the gate fails
    with one finding a property, each on its own file, owner architect."""
    from tests.unit import gate_plan_project as gp

    root = gp.project(tmp_path)
    _vp(root, "VP-001", "model-check")
    _vp(root, "VP-002", "fuzz")
    _vp(root, "VP-003", "fuzz")
    code, result, err = _run(root, "gate", "spec")
    assert code == 1, err
    assert result["passed"] is False
    assert result["metrics"]["findings_total"] == 3, result["metrics"]
    found = _assert_uncommitted_shape(
        result,
        [f".factory/specs/architecture/properties/VP-{n:03d}.md" for n in (1, 2, 3)],
        {"VP-001": "model-check", "VP-002": "fuzz", "VP-003": "fuzz"},
    )
    by_path = {one["location"]["path"]: one for one in found}
    proofs, fuzz = f"[commands].{_proofs_key()}", f"[commands].{_fuzz_key()}"
    assert proofs in by_path[".factory/specs/architecture/properties/VP-001.md"]["observed"]
    assert fuzz in by_path[".factory/specs/architecture/properties/VP-002.md"]["observed"]
    assert "set both" in by_path[".factory/specs/architecture/properties/VP-001.md"]["observed"]


def test_form2_toolchain_stating_the_test_pair_alone_still_fails(tmp_path):
    """Form 2: the toolchain file states the test pair alone — the three
    findings stand: the pair is not a proof's or a fuzz's command."""
    from tests.unit import gate_plan_project as gp

    root = gp.project(tmp_path)
    _vp(root, "VP-001", "model-check")
    _vp(root, "VP-002", "fuzz")
    _vp(root, "VP-003", "fuzz")
    _toolchain(root, TOOLCHAIN_PAIR)
    code, result, err = _run(root, "gate", "spec")
    assert code == 1, err
    assert result["metrics"]["findings_total"] == 3, result["metrics"]
    _assert_uncommitted_shape(
        result,
        [f".factory/specs/architecture/properties/VP-{n:03d}.md" for n in (1, 2, 3)],
        {"VP-001": "model-check", "VP-002": "fuzz", "VP-003": "fuzz"},
    )


def test_form3_toolchain_supplies_command_and_harness(tmp_path):
    """Form 3: the toolchain file states proofs, fuzz (holding {seconds})
    and [paths].harness — the gate passes."""
    from tests.unit import gate_plan_project as gp

    root = gp.project(tmp_path)
    _vp(root, "VP-001", "model-check")
    _vp(root, "VP-002", "fuzz")
    _vp(root, "VP-003", "fuzz")
    _toolchain(root, TOOLCHAIN_FULL)
    code, result, err = _run(root, "gate", "spec")
    assert code == 0, err
    assert result["passed"] is True, result["failures"]
    assert _s_method(result) == []


def test_form4_factory_toml_sets_the_three(tmp_path):
    """Form 4: the three keys set in factory.toml, no toolchain file — the
    gate passes."""
    from tests.unit import gate_plan_project as gp
    from tests.unit._repo import set_keys

    root = gp.project(tmp_path)
    _vp(root, "VP-001", "model-check")
    _vp(root, "VP-002", "fuzz")
    _vp(root, "VP-003", "fuzz")
    set_keys(root, "commands", proofs="prove", fuzz="fuzz {seconds}")
    set_keys(root, "paths", harness=["harness/**"])
    code, result, err = _run(root, "gate", "spec")
    assert code == 0, err
    assert result["passed"] is True, result["failures"]
    assert _s_method(result) == []


def test_form5_listed_methods_pass(tmp_path):
    """Form 5: unit, property and manual are listed, never proven — no
    finding asks them for a command."""
    from tests.unit import gate_plan_project as gp

    root = gp.project(tmp_path)
    for index, method in enumerate(LISTED, start=1):
        _vp(root, f"VP-{index:03d}", method)
    code, result, err = _run(root, "gate", "spec")
    assert code == 0, err
    assert result["passed"] is True, result["failures"]
    assert _s_method(result) == []


def test_form6_withdrawn_property_not_judged(tmp_path):
    """Form 6: a proof property whose status is withdrawn — the gate passes."""
    from tests.unit import gate_plan_project as gp

    root = gp.project(tmp_path)
    _vp(root, "VP-001", "proof", status="withdrawn")
    code, result, err = _run(root, "gate", "spec")
    assert code == 0, err
    assert result["passed"] is True, result["failures"]
    assert _s_method(result) == []


def test_form7_fuzz_command_set_harness_missing(tmp_path):
    """Form 7: one fuzz property, commands.fuzz set, paths.harness empty —
    one finding, naming the one missing key."""
    from tests.unit import gate_plan_project as gp
    from tests.unit._repo import set_keys

    root = gp.project(tmp_path)
    _vp(root, "VP-001", "fuzz")
    set_keys(root, "commands", fuzz="fuzz {seconds}")
    code, result, err = _run(root, "gate", "spec")
    assert code == 1, err
    found = _s_method(result)
    assert len(found) == 1, found
    message = found[0]["observed"]
    assert "VP-001" in message and "fuzz" in message, message
    assert _harness_spelling() in message, message
    assert "[commands]." not in message, message


def test_form8_proofs_command_unset_harness_set(tmp_path):
    """Form 8: one proof property, paths.harness set, commands.proofs
    empty — one finding, naming the one missing key."""
    from tests.unit import gate_plan_project as gp
    from tests.unit._repo import set_keys

    root = gp.project(tmp_path)
    _vp(root, "VP-001", "proof")
    set_keys(root, "paths", harness=["harness/**"])
    code, result, err = _run(root, "gate", "spec")
    assert code == 1, err
    found = _s_method(result)
    assert len(found) == 1, found
    message = found[0]["observed"]
    assert "VP-001" in message and "proof" in message, message
    assert f"[commands].{_proofs_key()}" in message, message
    assert _harness_spelling() not in message, message


def test_form9_parts(tmp_path):
    """Form 9: ``--only architecture`` over form 1 fails the same way;
    ``--only product`` and ``--only flags`` say nothing of it."""
    from tests.unit import gate_plan_project as gp

    root = gp.project(tmp_path)
    _vp(root, "VP-001", "model-check")
    _vp(root, "VP-002", "fuzz")
    _vp(root, "VP-003", "fuzz")
    code, result, err = _run(root, "gate", "spec", "--only", "architecture")
    assert code == 1, err
    assert result["metrics"]["part"] == "architecture"
    assert len(_s_method(result)) == 3, result["findings"]

    code, result, err = _run(root, "gate", "spec", "--only", "product")
    assert code == 0, err
    assert result["passed"] is True
    assert _s_method(result) == []

    code, result, err = _run(root, "gate", "spec", "--only", "flags")
    assert code == 1, err
    assert any("nothing to check" in one for one in result["failures"])
    assert _s_method(result) == []


def test_delta_scope_judges_the_changed_property(tmp_path):
    """The delta scope judges the property the cycle changed, not one it did
    not: the committed property is not measured, the uncommitted one is."""
    from tests.unit import gate_plan_project as gp

    root = gp.project(tmp_path)
    _vp(root, "VP-001", "fuzz")
    _vp(root, "VP-002", "fuzz", commit=False)
    with gp.surveys_installed("delta"):
        code, result, err = _run(root, "gate", "spec")
    assert code == 1, err
    assert result["metrics"]["scope"] == "delta", result["metrics"]
    found = _s_method(result)
    assert len(found) == 1, found
    assert found[0]["location"]["path"].endswith("VP-002.md"), found
    assert "VP-001" not in json.dumps(result["findings"]), result["findings"]


def test_every_release_gate_method_is_judged(tmp_path):
    """The gate follows the release gate's own set: a property of every
    method in METHODS, nothing set, is one finding naming that method and
    its command — a method added there is judged by the gate."""
    from tests.unit import gate_plan_project as gp

    for method in METHODS:
        nest = tmp_path / method.replace("-", "")
        nest.mkdir(parents=True, exist_ok=True)
        root = gp.project(nest)
        _vp(root, "VP-001", method)
        code, result, err = _run(root, "gate", "spec")
        assert code == 1, (method, err)
        found = _s_method(result)
        assert len(found) == 1, (method, found)
        message = found[0]["observed"]
        assert method in message, message
        key = _fuzz_key() if method == _fuzz_key() else _proofs_key()
        assert f"[commands].{key}" in message, message


def test_the_methods_bind_the_keys_by_name(tmp_path):
    """The two method texts name what each method binds, by the shipped
    rows' own spellings; the Do-not lines of the properties method stand
    word for word."""
    methods = tree_path("next/plugins/vsdd-factory/methods")
    properties = (methods / "verification-properties.md").read_text(encoding="utf-8")
    architecture = (methods / "architecture.md").read_text(encoding="utf-8")

    # the properties method: the bindings, the listed methods and the gate
    assert f"[commands].{_fuzz_key()}" in properties, properties[:2000]
    assert f"[commands].{_proofs_key()}" in properties, properties[:2000]
    assert _harness_spelling() in properties, properties[:2000]
    assert "never proven" in properties, properties[:2000]
    for method in LISTED:
        assert method in properties, properties[:2000]
    assert "refuses" in properties, properties[:2000]
    # the gate sentence of step 1 (ORCH-553 part 1): it names every measured
    # method as the shipped set spells it, and no listed method — "those
    # three" after the listed methods' sentence reads backwards
    step1 = [line for line in properties.splitlines() if line.startswith("1. ")]
    assert len(step1) == 1, step1
    sentence = [piece for piece in step1[0].split(". ") if "refuses" in piece]
    assert len(sentence) == 1, sentence
    sentence = sentence[0]
    for method in METHODS:
        assert f"`{method}`" in sentence, (method, sentence)
    for listed_method in LISTED:
        assert f"`{listed_method}`" not in sentence, (listed_method, sentence)
    # the Do-not lines, not by a word changed
    assert "- Weaken a property to suit a tool." in properties
    assert ("- Give a property a tool that the commands of "
            "`vsdd -C <project dir> config --json` do not run, unless the same "
            "step returns the lack in its summary for the architect's "
            "toolchain file.") in properties

    # the architecture method's toolchain step: the three keys by name
    anchor = "recovered, what the project runs or a harness story will provide."
    assert anchor in architecture, architecture[:2000]
    after = architecture[architecture.index(anchor): architecture.index(anchor) + 900]
    assert f"`{_fuzz_key()}`" in after, after
    assert "{seconds}" in after, after
    assert f"`{_proofs_key()}`" in after, after
    assert "`[commands]`" in after, after
    assert f"`{_harness_spelling()}`" in after, after


HUB_REPO_BARE = (
    "\n[[repo]]\n"
    'name = "api"\n'
    'path = "repos/api"\n'
    'url = "u"\n'
)

HUB_KEYS_BLOCK = (
    "\n[repo.commands]\n"
    'proofs = "prove {property}"\n'
    'fuzz = "fuzz {seconds}"\n'
    "\n[repo.paths]\n"
    'harness = ["harness/**"]\n'
)

TOOLCHAIN_REPO_PROPOSAL = (
    "[[repo]]\n"
    'name = "api"\n'
    + HUB_KEYS_BLOCK
)


def _hub(root, *, keys: bool):
    """The project becomes a hub with one ``[[repo]]`` entry, api; ``keys``
    writes the three keys into the entry's own override tables."""
    from tests.unit._repo import set_keys

    set_keys(root, "project", layout="hub")
    path = Path(root) / ".factory" / "factory.toml"
    path.write_text(
        path.read_text(encoding="utf-8") + HUB_REPO_BARE + (HUB_KEYS_BLOCK if keys else ""),
        encoding="utf-8",
    )


def _three_leg_project(tmp_path):
    from tests.unit import gate_plan_project as gp

    root = gp.project(tmp_path)
    _vp(root, "VP-001", "model-check")
    _vp(root, "VP-002", "fuzz")
    _vp(root, "VP-003", "fuzz")
    return root


def test_hub_repo_entry_sets_the_keys(tmp_path):
    """At a hub a key counts as set when the configured ``[[repo]]`` entry
    supplies it: the entry's own commands and harness class answer, and no
    S-METHOD finding stands (ORCH-553 part 2, the hub rule)."""
    root = _three_leg_project(tmp_path)
    _hub(root, keys=True)
    code, result, err = _run(root, "gate", "spec")
    assert _s_method(result) == [], result["findings"]


def test_hub_proposed_repo_entry_sets_the_keys(tmp_path):
    """At a hub the toolchain file's proposed ``[[repo]]`` block answers
    too: the keys it proposes for the named member are supplied, and no
    S-METHOD finding stands."""
    root = _three_leg_project(tmp_path)
    _hub(root, keys=False)
    _toolchain(root, TOOLCHAIN_REPO_PROPOSAL)
    code, result, err = _run(root, "gate", "spec")
    assert _s_method(result) == [], result["findings"]


def test_hub_with_nothing_set_reports_three(tmp_path):
    """At a hub with the keys set nowhere — not at the top level, not in the
    entry, not proposed — each of the three properties is still one
    finding."""
    root = _three_leg_project(tmp_path)
    _hub(root, keys=False)
    code, result, err = _run(root, "gate", "spec")
    found = _s_method(result)
    assert len(found) == 3, result["findings"]
    assert {one["location"]["path"] for one in found} == {
        f".factory/specs/architecture/properties/VP-{n:03d}.md" for n in (1, 2, 3)
    }


# --------------------------------------------------------------------------
# The second round (ORCH-585 in its two classes, the toolchain file's fuzz
# hole, the delta scope's reading of the supply): the fixtures a project
# seeded from the real init, the doors read in process.


MINIMUM_BODY = (
    "[commands]\n"
    'test = "true"\n'
    'test_report = "junit:build/junit.xml"\n'
    "\n[paths]\n"
    'tests = ["tests/**"]\n'
    'repo_config = [".gitignore"]\n'
)

FUZZ_WITHOUT_HOLE = (
    "[commands]\n"
    'test = "true"\n'
    'test_report = "junit:build/junit.xml"\n'
    'proofs = "true"\n'
    'fuzz = "true"\n'
    "\n[paths]\n"
    'tests = ["tests/**"]\n'
    'harness = ["proofs/**"]\n'
    'manifests = ["pyproject.toml"]\n'
)

FUZZ_WITH_HOLE = FUZZ_WITHOUT_HOLE.replace('fuzz = "true"', 'fuzz = "fuzz {seconds}"')


def _seeded(tmp_path, name, *, files=None, remote=False):
    """A person's repository — one commit, README alone unless ``files``
    say otherwise — that the real ``vsdd init`` initialises."""
    import subprocess as _subprocess

    from tests.unit._repo import _git, run_init

    root = Path(tmp_path) / name
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "develop")
    _git(root, "config", "user.email", "factory@example.test")
    _git(root, "config", "user.name", "Factory Test")
    (root / "README.md").write_text("# scratch\n", encoding="utf-8")
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the first commit")
    if remote:
        bare = Path(tmp_path) / f"{name}-origin.git"
        _subprocess.run(
            ["git", "init", "-q", "--bare", "-b", "develop", str(bare)],
            check=True, capture_output=True,
        )
        _git(root, "remote", "add", "origin", str(bare))
        _git(root, "push", "-q", "-u", "origin", "develop")
    assert run_init(root, "init") == 0
    return root


def _paths_of(root):
    import tomllib

    return tomllib.loads(
        (Path(root) / ".factory" / "factory.toml").read_text(encoding="utf-8")
    )["paths"]


def test_the_minimum_names_the_manifest_class(tmp_path):
    """ORCH-585 part 1 (b): the empty repository's minimum asks for
    ``[paths].manifests`` beside the pair and the tests glob — a file that
    names the product's folders and leaves the class empty is refused with
    the minimum's own sentence naming the key and the scaffold chore's
    reason, the same file with a manifest passes, and the absent-file
    sentence names the same four keys."""
    from vsdd.state.toolchain import (
        TOOLCHAIN_REL,
        green_minimum_absent_refusal,
        green_minimum_refusal,
    )

    root = _seeded(tmp_path, "minimum")
    toolchain = root / TOOLCHAIN_REL
    toolchain.parent.mkdir(parents=True, exist_ok=True)
    toolchain.write_text(MINIMUM_BODY, encoding="utf-8")
    message = green_minimum_refusal(root)
    assert "supplies less than an empty repository needs" in message, message
    assert "[paths].manifests" in message, message
    assert "the scaffold chore writes the first manifest" in message, message
    toolchain.write_text(
        MINIMUM_BODY + 'manifests = ["pyproject.toml"]\n', encoding="utf-8"
    )
    assert green_minimum_refusal(root) == ""
    # the stamped skeleton — tables with no key — is the absent file's case:
    # its sentence names the same four (C1-2)
    toolchain.write_text("[commands]\n\n[paths]\n", encoding="utf-8")
    skeleton = green_minimum_absent_refusal(root)
    assert "states no command and no path" in skeleton, skeleton
    for key in ("[commands].test", "[commands].test_report",
                "[paths].tests", "[paths].manifests"):
        assert key in skeleton, (key, skeleton)
    # the absent-file sentence names the same four
    toolchain.unlink()
    absent = green_minimum_absent_refusal(root)
    for key in ("[commands].test", "[commands].test_report",
                "[paths].tests", "[paths].manifests"):
        assert key in absent, (key, absent)


def test_the_architecture_method_says_what_an_empty_manifest_list_costs(tmp_path):
    """ORCH-585 part 1 (a): the architecture method's toolchain step says in
    its own clause that the empty repository's toolchain names the first
    manifest the scaffold chore writes under ``[paths].manifests``, and what
    an unnamed file costs."""
    methods = tree_path("next/plugins/vsdd-factory/methods")
    architecture = (methods / "architecture.md").read_text(encoding="utf-8")
    assert (
        "an empty repository names under `[paths].manifests` the first "
        "manifest the scaffold chore writes" in architecture
    ), architecture[:4000]
    assert "a class that matches no file costs nothing" in architecture
    assert (
        "a file at the worktree's root that no class names can be written "
        "by no agent" in architecture
    )


def test_the_gate_docstring_names_the_rows():
    """C1-2: the gate module's docstring and its section comment name the
    rows :data:`CHECKS` holds, without a count a later row makes false."""
    from vsdd.gates.gate_spec import CHECKS

    gate = tree_path("next/plugins/vsdd-factory/py/vsdd/gates") / "gate_spec.py"
    text = gate.read_text(encoding="utf-8")
    checks = [row[0] for row in CHECKS]
    assert checks == ["S-VALID", "S-ITEMS", "S-METHOD", "F-CHOICE"], checks
    assert "the two rows" not in text, text[:800]
    for row in checks:
        assert row in text, (row, text[:800])
    assert "# The checks (S-VALID, S-ITEMS, S-METHOD, F-CHOICE)" in text, text[:4000]


def test_init_writes_the_ci_class_where_a_remote_stands(tmp_path):
    """ORCH-585 part 2 (c): with a remote and no pipeline file, init writes
    the class the write hook's refusal names; with a pipeline the detected
    glob as before; with no remote none."""
    from tests.unit._repo import make_project

    root = make_project(tmp_path, remote=True)
    assert _paths_of(root)["ci"] == [".github/**"], _paths_of(root)["ci"]

    pipelined = _seeded(tmp_path / "d2", "pipelined", remote=True,
                        files={".github/workflows/ci.yml": "on: push\n"})
    assert _paths_of(pipelined)["ci"] == [".github/**"]

    loner = make_project(tmp_path / "loner", remote=False)
    assert _paths_of(loner)["ci"] == []


def test_init_keeps_the_detection_where_a_pipeline_outside_github_stands(tmp_path):
    """C1-2: with a pipeline the detected glob stands as detection made it —
    a project whose pipeline is a ``.gitlab-ci.yml`` or a ``Jenkinsfile``
    gets no forced ``.github/**`` (the forcing is for a project with no
    pipeline file at all), and its ``delivery.ci`` reads ``required``."""
    import tomllib

    gitlab = _seeded(tmp_path / "gitlab", "gitlab-leg", remote=True, files={
        ".gitlab-ci.yml": "build:\n  script: true\n",
    })
    assert _paths_of(gitlab)["ci"] == [], _paths_of(gitlab)["ci"]
    delivered = tomllib.loads(
        (Path(gitlab) / ".factory" / "factory.toml").read_text(encoding="utf-8")
    )["delivery"]
    assert delivered["ci"] == "required", delivered

    jenkins = _seeded(tmp_path / "jenkins", "jenkins-leg", remote=True, files={
        "Jenkinsfile": "pipeline {\n}\n",
    })
    assert _paths_of(jenkins)["ci"] == [], _paths_of(jenkins)["ci"]
    delivered = tomllib.loads(
        (Path(jenkins) / ".factory" / "factory.toml").read_text(encoding="utf-8")
    )["delivery"]
    assert delivered["ci"] == "required", delivered


def _status_problems(root):
    """One in-process ``vsdd status`` run: the report's problems."""
    code, result, err = _run(root, "status")
    assert code == 0, (result, err)
    return result["problems"]


def test_the_status_problem_names_the_empty_ci_class(tmp_path):
    """ORCH-585 part 2 (d): a project initialised before init wrote the ci
    class — a remote stands, ``delivery.ci`` is ``none``, the class holds no
    glob — is a problem of the status command, whose fix is the person's own
    line; a class with a glob is silent. The row is a check of the command
    (C1-4), so ``vsdd status --json`` carries it."""
    from tests.unit._repo import make_project, set_keys

    root = make_project(tmp_path, remote=True)
    set_keys(root, "delivery", ci="none")
    # a project initialised before init wrote the class: the class holds no
    # glob though a remote stands
    set_keys(root, "paths", ci=[])
    found = [p for p in _status_problems(root)
             if p["code"] == "readiness_class_empty"]
    assert len(found) == 1, found
    problem = found[0]
    assert "ci" in problem["text"], problem
    assert "refused" in problem["text"], problem
    assert problem["fix"] == "vsdd config set paths.ci '[\".github/**\"]'", problem
    set_keys(root, "paths", ci=[".github/**"])
    assert [p for p in _status_problems(root)
            if p["code"] == "readiness_class_empty"] == []


def test_the_status_problem_names_the_empty_manifests_class(tmp_path):
    """ORCH-585 part 2 (d), the scaffold's class, after C1-1: the row is
    asked only where the specification is approved — a fresh init is silent
    — and the fix names a manifest only where the ecosystem is known
    (detection's own ``project.languages``), the ask to name the file the
    scaffold chore writes where it is not; a manifest the configuration
    holds is silent."""
    from tests.unit._repo import set_keys
    from tests.unit.state_fixtures import approve_spec, open_cycle

    root = _seeded(tmp_path, "scaffolded")
    (Path(root) / ".factory" / "specs" / "architecture").mkdir(
        parents=True, exist_ok=True
    )
    (Path(root) / ".factory" / "specs" / "architecture" / "toolchain.toml").write_text(
        MINIMUM_BODY, encoding="utf-8"
    )
    # the project's ecosystem is the detection's own answer
    set_keys(root, "project", languages=["python"])
    open_cycle(root, "c-1")
    approve_spec(root, "c-1")
    found = [p for p in _status_problems(root)
             if p["code"] == "readiness_class_empty"]
    assert len(found) == 1, found
    problem = found[0]
    assert "manifests" in problem["text"], problem
    assert "refused" in problem["text"], problem
    assert problem["fix"] == (
        'vsdd config set paths.manifests \'["pyproject.toml"]\''
    ), problem
    # an ecosystem no witness names: the ask, never a guessed file
    set_keys(root, "project", languages=[])
    found = [p for p in _status_problems(root)
             if p["code"] == "readiness_class_empty"]
    assert len(found) == 1, found
    assert "name the file the scaffold chore writes" in found[0]["fix"], found[0]
    set_keys(root, "paths", manifests=["pyproject.toml"])
    assert [p for p in _status_problems(root)
            if p["code"] == "readiness_class_empty"] == []


def test_a_fresh_init_is_silent_on_the_readiness_classes(tmp_path):
    """C1-1: a fresh init of an empty repository is silent — before the
    specification is approved, the minimum is what names
    ``[paths].manifests``, and where a remote stands init has written the ci
    class already."""
    remote = _seeded(tmp_path / "with-remote", "fresh", remote=True)
    assert [p for p in _status_problems(remote)
            if p["code"] == "readiness_class_empty"] == []
    loner = _seeded(tmp_path / "no-remote", "fresh-loner")
    assert [p for p in _status_problems(loner)
            if p["code"] == "readiness_class_empty"] == []


def test_the_toolchains_supply_holds_the_rows_silent(tmp_path):
    """C1-1: a class counts as held where the configuration holds a glob or
    the toolchain file's plan supplies one — the ci row is silent where the
    committed toolchain names ``paths.ci``, and the manifests row is silent
    where an approved but unapplied toolchain names ``Cargo.toml`` and
    ``Cargo.lock``; without the file the ci problem stands."""
    from tests.unit._repo import make_project, set_keys
    from tests.unit.state_fixtures import approve_spec, open_cycle

    root = make_project(tmp_path, remote=True)
    set_keys(root, "delivery", ci="none")
    set_keys(root, "paths", ci=[])
    found = [p for p in _status_problems(root)
             if p["code"] == "readiness_class_empty"]
    assert len(found) == 1 and "ci" in found[0]["text"], found
    _toolchain(root, MINIMUM_BODY + 'ci = [".github/**"]\n')
    assert [p for p in _status_problems(root)
            if p["code"] == "readiness_class_empty"] == []

    cargo = _seeded(tmp_path / "cargo", "cargo-leg")
    (Path(cargo) / ".factory" / "specs" / "architecture").mkdir(
        parents=True, exist_ok=True
    )
    (Path(cargo) / ".factory" / "specs" / "architecture" / "toolchain.toml").write_text(
        MINIMUM_BODY + 'manifests = ["Cargo.toml", "Cargo.lock"]\n', encoding="utf-8"
    )
    open_cycle(cargo, "c-1")
    approve_spec(cargo, "c-1")
    assert [p for p in _status_problems(cargo)
            if p["code"] == "readiness_class_empty"] == []


def test_the_status_object_starts_no_subprocess(tmp_path, monkeypatch):
    """C1-4: the readiness row is a check of the command; the status object
    itself stays file reads (topics/status-report.md, D4). A spy on
    ``subprocess.Popen`` around ``status(root)`` hears the object's own read
    (``git ls-files``) and nothing more — on a project whose ci class is
    empty, the readiness facts, git among them, are never asked inside the
    object (r3-C1-3)."""
    from tests.unit._repo import make_project, set_keys
    from vsdd.state.status_report import status

    root = make_project(tmp_path, remote=True)
    set_keys(root, "delivery", ci="none")
    set_keys(root, "paths", ci=[])
    calls = _install_popen_spy(monkeypatch)
    report = status(root)
    strangers = [
        one for one in calls
        if not (len(one) >= 2 and one[:2] == ["git", "ls-files"])
    ]
    assert strangers == [], strangers
    assert [p for p in report["problems"]
            if p["code"] == "readiness_class_empty"] == []


def test_the_fast_route_lists_the_ci_lack_while_the_class_is_empty(tmp_path):
    """ORCH-585 part 2 (d), the route's own reading: the fast route's
    readiness still lists the ci chore on a project whose ci class is empty
    — the plan's lack list and the route's rows are read, never a second
    list; the status problem is what names the empty class."""
    from tests.unit._repo import make_project, set_keys
    from vsdd.config import load as load_config
    from vsdd.gates import feature_route
    from vsdd.gates import planlib as PL

    root = make_project(tmp_path, remote=True)
    set_keys(root, "delivery", ci="none")
    config = load_config(Path(root) / ".factory" / "factory.toml")
    wanted = PL.lacks(Path(root), config)
    assert "ci" in wanted, wanted
    readiness = feature_route._readiness("bugfix", wanted, None)
    row = next(one for one in readiness if one["need"] == "ci")
    assert row["kind"] == "chore", row
    assert row["method"] == PL.READINESS["ci"], row


def test_a_fuzz_command_without_the_seconds_hole_is_refused_at_the_read(
    tmp_path,
):
    """C1-1: a toolchain file whose ``[commands].fuzz`` holds no ``{seconds}``
    is refused where the file is read — ``vsdd validate`` and the
    specification's gate answer what the apply would — by the loader's one
    rule and its sentence; the same file with the hole passes; a ``[[repo]]``
    entry's ``commands.fuzz`` is asked too."""
    from vsdd.state.toolchain import TOOLCHAIN_REL

    root = _seeded(tmp_path, "hole")
    toolchain = root / TOOLCHAIN_REL
    toolchain.parent.mkdir(parents=True, exist_ok=True)
    toolchain.write_text(FUZZ_WITHOUT_HOLE, encoding="utf-8")
    code, result, err = _run(root, "validate", TOOLCHAIN_REL)
    assert code == 1, (result, err)
    problem = next(p for p in result["problems"]
                   if p["code"] == "toolchain_refused")
    message = problem["message"]
    assert "must hold {seconds} for limits.fuzz_seconds" in message, message
    assert "an unbounded fuzz run never ends" in message, message
    assert "refused whole" in message, message
    toolchain.write_text(FUZZ_WITH_HOLE, encoding="utf-8")
    code, result, err = _run(root, "validate", TOOLCHAIN_REL)
    assert code == 0, (result, err)
    assert not [p for p in result["problems"]
                if p["code"] == "toolchain_refused"], result["problems"]
    # a [[repo]] entry's commands.fuzz is asked with the top level's
    entry_body = FUZZ_WITH_HOLE.replace(
        'fuzz = "fuzz {seconds}"', ""
    ) + (
        "\n[[repo]]\n"
        'name = "api"\n'
        "\n[repo.commands]\n"
        'fuzz = "true"\n'
    )
    toolchain.write_text(entry_body, encoding="utf-8")
    code, result, err = _run(root, "validate", TOOLCHAIN_REL)
    assert code == 1, (result, err)
    problem = next(p for p in result["problems"]
                   if p["code"] == "toolchain_refused")
    assert "[[repo]][0].fuzz must hold {seconds}" in problem["message"], problem


def test_the_gate_refuses_a_fuzz_without_the_seconds_hole_as_s_valid(tmp_path):
    """C1-1, at the specification's gate: the same file is an S-VALID
    finding on the toolchain file, where the architect can still cure it,
    and the file with the hole passes."""
    from tests.unit import gate_plan_project as gp

    root = gp.project(tmp_path)
    _toolchain(root, FUZZ_WITHOUT_HOLE)
    _vp(root, "VP-001", "model-check")
    code, result, err = _run(root, "gate", "spec")
    assert code == 1, (result, err)
    found = [one for one in result["findings"]
             if one["key"].startswith("S-VALID:toolchain_refused:")
             and one["location"]["path"].endswith("toolchain.toml")]
    assert len(found) == 1, result["findings"]
    _toolchain(root, FUZZ_WITH_HOLE)
    code, result, err = _run(root, "gate", "spec")
    assert not [one for one in result["findings"]
                if one["key"].startswith("S-VALID:toolchain_refused:")
                and one["location"]["path"].endswith("toolchain.toml")], \
        result["findings"]


DELTA_SUPPLY_BODY = (
    "[commands]\n"
    'test = "true"\n'
    'test_report = "junit:build/junit.xml"\n'
    'proofs = "prove {property}"\n'
    'fuzz = "fuzz {seconds}"\n'
    "\n[paths]\n"
    'tests = ["tests/**"]\n'
    'harness = ["harness/**"]\n'
)


def _delta_project(tmp_path, body):
    """The measured form: a project whose toolchain file was committed
    before the cycle opened and never applied, and one new fuzz property
    that is not committed. The cycle's delta therefore holds the property
    alone — the toolchain file stands outside the gate's file set."""
    from tests.unit import gate_plan_project as gp
    from tests.unit._repo import make_project, set_keys
    from tests.unit.state_fixtures import approve_spec, open_cycle, spec_file

    root = make_project(tmp_path)
    set_keys(root, "delivery", mode="local")
    set_keys(root, "commands", test="true", run="true",
             test_report="junit:build/junit.xml")
    spec_file(root, ".factory/specs/architecture/toolchain.toml", body)
    open_cycle(root, "c-1")
    spec_file(root, gp.SUBSYSTEM_REL, gp.SUBSYSTEM)
    spec_file(root, gp.DOMAIN_REL, gp.DOMAIN)
    spec_file(root, gp.CONTRACT_REL, gp.CONTRACT_MD)
    _vp(root, "VP-002", "fuzz", commit=False)
    approve_spec(root, "c-1")
    return root


def test_delta_scope_reads_the_toolchain_supply_outside_its_files(tmp_path):
    """ORCH-599: in the delta scope the toolchain file's supply is read
    whenever the file stands in the specification — one project, one answer:
    the committed, unapplied file supplies the fuzz pair and the harness
    class to the new property though the file is not among the cycle's
    changed files, in the delta scope and in the full alike (C1-2)."""
    from tests.unit import gate_plan_project as gp

    root = _delta_project(tmp_path, DELTA_SUPPLY_BODY)
    with gp.surveys_installed("delta"):
        code, result, err = _run(root, "gate", "spec")
        assert result["metrics"]["scope"] == "delta", result["metrics"]
        assert _s_method(result) == [], result["findings"]
        code, result, err = _run(root, "gate", "spec", "--full")
        assert result["metrics"]["scope"] == "full", result["metrics"]
        assert _s_method(result) == [], result["findings"]


def test_the_delta_mirror_names_the_missing_keys_still(tmp_path):
    """ORCH-599, the mirror: the committed toolchain file states the test
    pair alone — the supply holds no fuzz pair and no harness class, and the
    S-METHOD finding stands in the delta scope as it stands in the full."""
    from tests.unit import gate_plan_project as gp

    root = _delta_project(tmp_path, MINIMUM_BODY)
    with gp.surveys_installed("delta"):
        code, result, err = _run(root, "gate", "spec")
        assert result["metrics"]["scope"] == "delta", result["metrics"]
        found = _s_method(result)
        assert len(found) == 1, result["findings"]
        assert found[0]["location"]["path"].endswith("VP-002.md"), found
        code, result, err = _run(root, "gate", "spec", "--full")
        assert result["metrics"]["scope"] == "full", result["metrics"]
        found = _s_method(result)
        assert len(found) == 1, result["findings"]
        assert found[0]["location"]["path"].endswith("VP-002.md"), found


# --------------------------------------------------------------------------
# The third round (r2-C2-2 and its companions): a `vsdd status` call starts
# no network call and writes no ref, in every state.


def _install_popen_spy(monkeypatch) -> list:
    """Every subprocess the dispatcher starts, as argv word lists, in order."""
    calls: list[list[str]] = []

    class Spy(subprocess.Popen):
        def __init__(self, args, *a, **kw):
            if isinstance(args, (list, tuple)):
                words = [str(part) for part in args]
            else:
                words = [str(args)]
            calls.append(words)
            super().__init__(args, *a, **kw)

    monkeypatch.setattr(subprocess, "Popen", Spy)
    return calls


def _delete_tracking_ref(root, ref: str = "refs/remotes/origin/develop") -> None:
    subprocess.run(["git", "update-ref", "-d", ref], cwd=str(root),
                   capture_output=True, check=False)


def _tracking_ref_exists(root, ref: str = "refs/remotes/origin/develop") -> bool:
    return subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", ref],
        cwd=str(root), capture_output=True,
    ).returncode == 0


def test_the_status_command_starts_no_fetch_and_writes_no_ref(tmp_path, monkeypatch):
    """r2-C2-2: `vsdd status --json` on a pr-mode project with a remote, in
    the three states the measure names — as init leaves it; ``delivery.ci``
    none with the ci class empty; the class set — starts no subprocess whose
    words hold ``fetch`` and leaves ``refs/remotes/origin/develop`` as it
    was, deleted before the call and still absent after; the ci row still
    stands in the second state, and the manifests row stands, fetch-free, on
    an approved unapplied toolchain — silent where the tracking ref the row
    reads stands gone."""
    from tests.unit._repo import make_project, set_keys
    from tests.unit.state_fixtures import approve_spec, open_cycle

    root = make_project(tmp_path, remote=True)
    calls = _install_popen_spy(monkeypatch)
    problems_by_state: dict[str, list] = {}
    for name, keys in (
        ("as-init-leaves-it", None),
        ("ci-none-and-class-empty", {"paths": {"ci": []}}),
        ("ci-none-and-class-set", {"paths": {"ci": [".github/**"]}}),
    ):
        if keys:
            for section, values in keys.items():
                set_keys(root, section, **values)
        _delete_tracking_ref(root)
        assert not _tracking_ref_exists(root), name
        calls.clear()
        code, result, err = _run(root, "status")
        assert code == 0, err
        fetches = [one for one in calls if "fetch" in one]
        assert fetches == [], (name, fetches)
        assert not _tracking_ref_exists(root), name
        problems_by_state[name] = result["problems"]

    def readiness(problems):
        return [p for p in problems if p["code"] == "readiness_class_empty"]

    assert readiness(problems_by_state["as-init-leaves-it"]) == []
    ci_row = readiness(problems_by_state["ci-none-and-class-empty"])
    assert len(ci_row) == 1 and "ci" in ci_row[0]["text"], ci_row
    assert readiness(problems_by_state["ci-none-and-class-set"]) == []

    # the manifests row on an approved, unapplied toolchain, pr mode, no fetch
    leg = _seeded(tmp_path / "legs", "manifest-leg", remote=True)
    (Path(leg) / ".factory" / "specs" / "architecture").mkdir(
        parents=True, exist_ok=True
    )
    (Path(leg) / ".factory" / "specs" / "architecture" / "toolchain.toml").write_text(
        MINIMUM_BODY, encoding="utf-8"
    )
    set_keys(leg, "project", languages=["python"])
    open_cycle(leg, "c-1")
    approve_spec(leg, "c-1")
    calls.clear()
    code, result, err = _run(leg, "status")
    assert code == 0, err
    rows = [p for p in result["problems"] if p["code"] == "readiness_class_empty"]
    assert len(rows) == 1 and "manifests" in rows[0]["text"], result["problems"]
    assert [one for one in calls if "fetch" in one] == [], calls
    # the tracking ref is read as it stands: deleted, the row says nothing
    _delete_tracking_ref(leg)
    calls.clear()
    code, result, err = _run(leg, "status")
    assert code == 0, err
    assert [p for p in result["problems"]
            if p["code"] == "readiness_class_empty"] == [], result["problems"]
    assert [one for one in calls if "fetch" in one] == [], calls
    assert not _tracking_ref_exists(leg)


def test_the_status_answers_within_ten_seconds_against_a_silent_origin(
    tmp_path, monkeypatch,
):
    """r2-C2-2, the bound: with origin's URL pointed at an address that
    accepts and never answers, `vsdd status --json` returns within ten
    seconds and starts no fetch — the status asks no network question."""
    import socket

    from tests.unit._repo import make_project, set_keys

    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(5)
    port = server.getsockname()[1]
    try:
        root = make_project(tmp_path, remote=True)
        set_keys(root, "paths", ci=[])  # the ci row can stand: the facts are asked
        subprocess.run(
            ["git", "remote", "set-url", "origin",
             f"http://127.0.0.1:{port}/repo.git"],
            cwd=str(root), check=True, capture_output=True,
        )
        calls = _install_popen_spy(monkeypatch)
        started = time.monotonic()
        code, result, err = _run(root, "status")
        elapsed = time.monotonic() - started
        assert code == 0, err
        assert elapsed < 10.0, elapsed
        assert [one for one in calls if "fetch" in one] == [], calls
    finally:
        server.close()


def test_the_narrowed_handler_carries_a_stranger_error(tmp_path, monkeypatch):
    """r2-C1-4, the second part: an error that is no refusal and no
    configuration error reaches the sections' loop as ``check_failed``
    naming the readiness section, and a plan refusal says nothing — a test
    that fails when the narrowed handler is widened back to ``except
    Exception:``."""
    from tests.unit._repo import make_project, set_keys
    from vsdd.gates.planlib import PlanRefused
    from vsdd.state import status_readiness

    root = make_project(tmp_path, remote=True)
    set_keys(root, "paths", ci=[])

    def stranger(*args, **kwargs):
        raise RuntimeError("no stranger error is a refusal")

    monkeypatch.setattr(status_readiness, "_planned", stranger)
    code, result, err = _run(root, "status")
    failed = [p for p in result["problems"] if p["code"] == "check_failed"]
    assert len(failed) == 1, result["problems"]
    assert "readiness" in failed[0]["text"], failed

    def refusal(*args, **kwargs):
        raise PlanRefused("no_integration_head",
                          "cannot tell whether the repository is empty")

    monkeypatch.setattr(status_readiness, "_planned", refusal)
    code, result, err = _run(root, "status")
    assert [p for p in result["problems"]
            if p["code"] in ("check_failed", "readiness_class_empty")] == [], \
        result["problems"]


def test_the_fix_line_names_each_manifest(tmp_path):
    """r2-C2-1: an approved unapplied cargo toolchain's fix line names each
    manifest, one JSON list — '["Cargo.toml", "Cargo.lock"]' — and the line
    followed as a person would follow it (config set with a terminal, then
    the apply) leaves ``path_class('Cargo.toml')`` answering manifests. The
    ecosystem is named by the toolchain file's test command, the
    configuration's test command being no witness."""
    from tests.unit._repo import set_keys
    from tests.unit.state_fixtures import approve_spec, open_cycle
    from vsdd.config import load as load_config
    from vsdd.project import path_class
    from vsdd.state.toolchain import toolchain_apply

    root = _seeded(tmp_path, "rust-line")
    (Path(root) / ".factory" / "specs" / "architecture").mkdir(
        parents=True, exist_ok=True
    )
    (Path(root) / ".factory" / "specs" / "architecture" / "toolchain.toml").write_text(
        MINIMUM_BODY.replace('test = "true"', 'test = "cargo test"')
        .replace('test_report = "junit:build/junit.xml"',
                 'test_report = "junit:target/junit.xml"')
        + 'source = ["src/**"]\n',
        encoding="utf-8",
    )
    set_keys(root, "project", languages=[])
    open_cycle(root, "c-1")
    approve_spec(root, "c-1")
    code, result, err = _run(root, "status")
    rows = [p for p in result["problems"] if p["code"] == "readiness_class_empty"]
    assert len(rows) == 1, result["problems"]
    assert rows[0]["fix"] == (
        'vsdd config set paths.manifests \'["Cargo.toml", "Cargo.lock"]\''
    ), rows[0]
    value = rows[0]["fix"].split("'", 1)[1].rstrip("'")
    # the line is a person's own: a terminal, no caller key
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "config", "set", "paths.manifests", value, "--json"],
        stdout=out, stderr=err, stdin_tty=True,
        environ={"HOME": str(Path(root).parent)},
    )
    assert code == 0, err.getvalue()
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    assert path_class(
        root / "Cargo.toml", root=root,
        config=load_config(Path(root) / ".factory" / "factory.toml"),
    ) == "manifests"


def test_the_explicit_empty_manifest_list_is_refused(tmp_path):
    """r2-C2-3: the sighting's own form, an explicit ``manifests = []``, is
    refused by the minimum — in process, at ``vsdd validate`` and as S-VALID
    at the specification's gate — where the configuration holds no manifest
    class; only a test, the guard standing or falling with the condition
    that asks the list's contents."""
    from tests.unit import gate_plan_project as gp
    from tests.unit._repo import set_keys
    from vsdd.state.toolchain import TOOLCHAIN_REL, green_minimum_refusal

    root = _seeded(tmp_path, "empty-list")
    toolchain = root / TOOLCHAIN_REL
    toolchain.parent.mkdir(parents=True, exist_ok=True)
    toolchain.write_text(MINIMUM_BODY + "manifests = []\n", encoding="utf-8")
    message = green_minimum_refusal(root)
    assert "[paths].manifests" in message, message
    assert "the scaffold chore writes the first manifest" in message, message
    code, result, err = _run(root, "validate", TOOLCHAIN_REL)
    assert code == 1, (result, err)
    assert [p for p in result["problems"]
            if p["code"] == "toolchain_green_refused"], result["problems"]

    gate_root = gp.project(tmp_path / "gate")
    set_keys(gate_root, "commands", test="")  # the empty repository's scoping holds
    _toolchain(gate_root, MINIMUM_BODY + "manifests = []\n")
    code, result, err = _run(gate_root, "gate", "spec")
    found = [one for one in result["findings"]
             if one["key"].startswith("S-VALID:toolchain_green_refused:")]
    assert len(found) == 1, result["findings"]


def test_the_minimum_counts_the_configuration_s_manifest_class(tmp_path):
    """ORCH-671, way (A): the minimum's fourth key counts as supplied where
    the toolchain file names a manifest or the loaded configuration's
    ``[paths].manifests`` holds a name or glob — a project whose init already
    named the manifest is not refused for a class it holds, while the empty
    repository's file, the key absent or an empty list, is refused as
    before."""
    import tomllib

    from vsdd.state.toolchain import TOOLCHAIN_REL, green_minimum_refusal

    detected = _seeded(tmp_path / "detected", "detected", remote=True, files={
        "pyproject.toml": "[project]\nname = \"demo\"\nversion = \"0.1.0\"\n",
        "pkg/__init__.py": "",
        "pkg/core.py": "x = 1\n",
        "tests/test_core.py": "def test_core():\n    assert True\n",
    })
    held = tomllib.loads(
        (Path(detected) / ".factory" / "factory.toml").read_text(encoding="utf-8")
    )["paths"]["manifests"]
    assert held == ["pyproject.toml"], held
    toolchain = detected / TOOLCHAIN_REL
    toolchain.parent.mkdir(parents=True, exist_ok=True)
    toolchain.write_text(MINIMUM_BODY, encoding="utf-8")
    assert green_minimum_refusal(detected) == ""
    code, result, err = _run(detected, "validate", TOOLCHAIN_REL)
    assert code == 0, (result, err)
    assert [p for p in result["problems"]
            if p["code"] == "toolchain_green_refused"] == [], result["problems"]
    code, result, err = _run(detected, "status")
    assert [p for p in result["problems"]
            if p["code"] == "toolchain_green_refused"] == [], result["problems"]
    # the file's own empty list counts no less where the configuration holds
    # the class
    toolchain.write_text(MINIMUM_BODY + "manifests = []\n", encoding="utf-8")
    assert green_minimum_refusal(detected) == ""

    # the controls: an empty repository's file is refused, the key absent
    # and the key an empty list
    empty = _seeded(tmp_path / "plain", "plain")
    plain = empty / TOOLCHAIN_REL
    plain.parent.mkdir(parents=True, exist_ok=True)
    plain.write_text(MINIMUM_BODY, encoding="utf-8")
    assert "[paths].manifests" in green_minimum_refusal(empty)
    plain.write_text(MINIMUM_BODY + "manifests = []\n", encoding="utf-8")
    assert "[paths].manifests" in green_minimum_refusal(empty)


def test_the_ci_row_stays_silent_where_ci_is_arranged(tmp_path):
    """r3-C1-1 (a): the gitlab leg as init leaves it — a remote and a
    `.gitlab-ci.yml`, so init writes `paths.ci = []` and
    `delivery.ci = "required"` — carries no readiness_class_empty: CI is
    arranged, and the row asks `_ci_required` before it speaks. With
    `delivery.ci` set to none the row stands, naming ci."""
    from tests.unit._repo import set_keys

    gitlab = _seeded(tmp_path / "gitlab", "gitlab-status", remote=True, files={
        ".gitlab-ci.yml": "build:\n  script: true\n",
    })
    assert _paths_of(gitlab)["ci"] == []
    assert [p for p in _status_problems(gitlab)
            if p["code"] == "readiness_class_empty"] == []
    set_keys(gitlab, "delivery", ci="none")
    found = [p for p in _status_problems(gitlab)
             if p["code"] == "readiness_class_empty"]
    assert len(found) == 1 and "ci" in found[0]["text"], found


def test_an_unmeasurable_source_class_is_silent(tmp_path):
    """r3-C1-1 (b): an approved, unapplied empty repository whose
    `[paths].source` names no glob carries no readiness_class_empty — a
    status that cannot measure is silent, not a lack."""
    from tests.unit._repo import set_keys
    from tests.unit.state_fixtures import approve_spec, open_cycle

    root = _seeded(tmp_path, "no-source")
    arch = root / ".factory" / "specs" / "architecture"
    arch.mkdir(parents=True, exist_ok=True)
    (arch / "toolchain.toml").write_text(MINIMUM_BODY, encoding="utf-8")
    open_cycle(root, "c-1")
    approve_spec(root, "c-1")
    set_keys(root, "paths", source=[])
    assert [p for p in _status_problems(root)
            if p["code"] == "readiness_class_empty"] == []


def test_the_scaffold_row_is_silent_where_no_remote_resolves(tmp_path):
    """r3-C1-1 (c): an approved, unapplied empty repository in pr mode with
    two remotes, no `branch.develop.remote` and `refs/remotes/origin/develop`
    present: no remote resolves, so the row is silent — it does not read
    `origin` because the name is there."""
    import subprocess as _subprocess

    from tests.unit._repo import _git, set_keys
    from tests.unit.state_fixtures import approve_spec, open_cycle

    root = _seeded(tmp_path, "two-remotes", remote=True)
    arch = root / ".factory" / "specs" / "architecture"
    arch.mkdir(parents=True, exist_ok=True)
    (arch / "toolchain.toml").write_text(MINIMUM_BODY, encoding="utf-8")
    open_cycle(root, "c-1")
    approve_spec(root, "c-1")
    bare = Path(tmp_path) / "mirror.git"
    _subprocess.run(["git", "init", "-q", "--bare", "-b", "develop", str(bare)],
                    check=True, capture_output=True)
    _git(root, "remote", "add", "mirror", str(bare))
    _git(root, "config", "--unset", "branch.develop.remote")
    set_keys(root, "paths", source=["src/**"])
    assert _tracking_ref_exists(root)
    assert [p for p in _status_problems(root)
            if p["code"] == "readiness_class_empty"] == []
