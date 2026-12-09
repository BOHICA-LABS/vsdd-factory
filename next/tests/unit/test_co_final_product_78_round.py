"""ORCH-832 (the close-out's product round co-final-product-78): the spec
gate's listing of the holdout — a folder that exists and cannot be listed is
a named fault, not a silently empty part of the scope.

On the base 5ab7e497, played through the real ``bin/vsdd`` (a subprocess, a
scratch ``HOME``, a fresh caller marker a call): a specification run whose
own loop converged, no scenario pass, one scenario file of the world's own
making under ``.factory/holdout/``. With the folder readable the gate fails
on the walled findings and the close holds ('the scenario review has no
pass on record'); with the folder's mode taken away the reader answered
``[]`` — not ``None`` — the gate passed, and ``vsdd checkpoint spec
--outcome failed`` closed 'the specification is ready to approve' with no
scenario review.

The ruled fix (a named fault, not a limit): the reader answers ``None``
when a folder of the scope exists and cannot be listed, and the gate fails
with the FOLDER named — the fault names the folder's path and nothing
inside it, as the wall's own rule holds. Every world in which the folder
can be read answers byte for byte as the base, at the gate and at the close
(measured against the base in this round's probe; the tests here pin the
bound's shape on the empty and absent folders too).

The tests that take a folder's mode away put it back in a ``finally``
block, and are skipped where the process is root: root lists a mode-0
folder, so the fault cannot be staged there.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from . import survey_plan_project as spp

NEXT = Path(__file__).resolve().parents[2]
BIN = NEXT / "plugins" / "vsdd-factory" / "bin" / "vsdd"
FIXTURES = Path(__file__).parent / "fixtures" / "packet_sections"

CYCLE = spp.CYCLE

#: The folder the fault names — the holdout FOLDER, and nothing inside it.
FOLDER = ".factory/holdout"

#: The scenario of this world's own making (never the finding's example).
#: Its id, its path and its text stand inside the wall: no answer of the
#: gate or of the close in these worlds may carry them in clear.
SCENARIO_ID = "HS-77"
SCENARIO_FILE = "HS-77.md"

#: What a mode-0 world answers with the fix, one file in the folder: the
#: whole list cannot be read.
SCENARIO_COUNT = 1

_ROOT_SKIP = "the process is root: a folder's mode does not hold"


def _skip_if_root() -> None:
    if hasattr(os, "getuid") and os.getuid() == 0:
        pytest.skip(_ROOT_SKIP)


def real(root, home, *args, key=""):
    """One run of the real ``bin/vsdd``: a subprocess, ``HOME`` a scratch
    folder, bytecode off (nothing under next/plugins is left behind)."""
    env = {"HOME": str(home), "PATH": os.environ["PATH"],
           "PYTHONDONTWRITEBYTECODE": "1"}
    for name in ("UV_CACHE_DIR", "UV_PYTHON", "LANG", "LC_ALL", "TMPDIR"):
        if os.environ.get(name):
            env[name] = os.environ[name]
    if key:
        env["VSDD_CALLER"] = key
    done = subprocess.run([str(BIN), "-C", str(root), *args], env=env,
                          stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, timeout=300)
    return done.returncode, done.stdout, done.stderr


def _answer(out: str) -> dict:
    try:
        return json.loads(out)
    except Exception:
        return {"NOT_JSON": out[:2000]}


def _spec_root(tmp_path):
    """The builders' project, the greenfield toolchain whole and every key
    it sets already set (the landed shape of the spec worlds)."""
    root = spp.make(tmp_path)
    toolchain = root / ".factory" / "specs" / "architecture" / "toolchain.toml"
    toolchain.parent.mkdir(parents=True, exist_ok=True)
    toolchain.write_text(
        (FIXTURES / "toolchain-r3-whole.toml").read_text(encoding="utf-8"),
        encoding="utf-8")
    for name, value in (("commands.test", "pytest"),
                        ("commands.test_report", "junit:build/junit.xml"),
                        ("paths.tests", '["tests/**"]'),
                        ("paths.repo_config", '[".gitignore"]'),
                        ("paths.manifests", '["pyproject.toml"]')):
        code, out, err = spp.vsdd(root, "config", "set", name, value,
                                  tmp=tmp_path)
        assert code == 0, (out, err)
    return root


def _stored(root, tmp_path, run_id):
    """The run's architecture done and the specification loop's own first
    pass stored clean — the world's loop converges with no scenario pass."""
    from vsdd.gates import gate_spec
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    spp.step_record(root, run_id, "architecture", workflow="spec", subject="")
    head = head_sha(root)
    live = gate_spec.items(root, "spec", "") or []
    coverage = [{"item": one, "state": "checked", "note": "shown"}
                for one in live if isinstance(one, str)]
    steps_store.store_step(
        root, {
            "step": {"run": run_id, "name": "review-adversary-l1-p1",
                     "workflow": "spec", "subject": "",
                     "method": "review-specs", "loop": 1, "pass": 1,
                     "attempt": 1},
            "status": "done", "summary": "", "head": head, "artifacts": [],
            "gates": [],
            "data": {"reviewed_sha": head, "findings": [], "claim_checks": [],
                     "coverage": coverage},
        }, "vsdd-factory:adversary", head)


def _world(tmp_path):
    """The specification world: surveyed, its own loop converged, and the
    scenario file of the world's own making written after the survey, as
    the specification's evidence. Answers ``(root, home, run_id)``."""
    home = tmp_path
    root = _spec_root(tmp_path)
    code, out, err = real(root, home, "survey", "spec", "--json",
                          key=spp.caller_key(root))
    assert code == 0, (out, err)
    run_id = _answer(out)["run_id"]
    _stored(root, tmp_path, run_id)
    place = root / FOLDER / SCENARIO_FILE
    place.parent.mkdir(parents=True, exist_ok=True)
    place.write_text(
        "---\nid: %s\ntitle: the queue drains out of order\n---\n# %s\n\n"
        "Given two writers, a drained queue keeps its order.\n"
        % (SCENARIO_ID, SCENARIO_ID), encoding="utf-8")
    return root, home, run_id


def _plain_world(tmp_path):
    """The specification world with no scenario file at all: surveyed, its
    own loop converged. Answers ``(root, home, run_id)``."""
    home = tmp_path
    root = _spec_root(tmp_path)
    code, out, err = real(root, home, "survey", "spec", "--json",
                          key=spp.caller_key(root))
    assert code == 0, (out, err)
    run_id = _answer(out)["run_id"]
    _stored(root, tmp_path, run_id)
    return root, home, run_id


def _with_folder_mode(root, mode):
    """The holdout folder's mode taken away, a context generator's pair: the
    caller restores the folder's mode in its own ``finally``."""
    folder = root / FOLDER
    os.chmod(folder, mode)
    return folder


def _gate(root, home):
    code, out, _err = real(root, home, "gate", "spec", "--json",
                           key=spp.caller_key(root))
    return code, _answer(out)


def _close(root, home, run_id):
    code, out, _err = real(root, home, "checkpoint", "spec", "--run", run_id,
                           "--outcome", "failed", "--json",
                           key=spp.caller_key(root))
    return code, _answer(out)


def _close_as(root, home, run_id, key):
    """The close under one caller key of the caller's own (C1-4: the wall's
    admission is the caller's, so the walled and the admitted reader are
    asked apart)."""
    code, out, _err = real(root, home, "checkpoint", "spec", "--run", run_id,
                           "--outcome", "failed", "--json", key=key)
    return code, _answer(out)


def test_a_holdout_folder_that_reads_answers_as_the_base(tmp_path):
    """The bound: the folder readable — the gate fails on the walled
    findings, the reader answers the scenario file, and the close holds
    with the scenario review named. No byte of this world changes with the
    fix."""
    root, home, run_id = _world(tmp_path)
    code, data = _gate(root, home)
    assert code == 1, data
    assert data["passed"] is False, data
    assert any("holdout wall" in line for line in data["failures"]), data
    from vsdd.gates import gate_spec

    scenarios = gate_spec.items(root, "spec", "scenarios") or []
    assert len(scenarios) == SCENARIO_COUNT, data
    assert all(one.endswith(SCENARIO_FILE) for one in scenarios
               if isinstance(one, str)), data
    code, data = _close(root, home, run_id)
    assert code == 1, data
    assert data["status"] == "failed", data
    assert [row["id"] for row in data["decisions"]] == [], data
    assert "the scenario review has no pass on record" in data["error"], data


def test_a_holdout_folder_that_cannot_be_listed_names_the_fault(tmp_path):
    """RED ON THE BASE 5ab7e497: with the folder's mode taken away the gate
    passed — the unreadable folder read as an empty part. It is a named
    fault: the gate fails with the folder's path named, and the answer
    carries no path, no id and no text from inside the folder. The reader
    answers ``None`` while the mode is away and the list again after the
    ``finally`` has put it back."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    folder = _with_folder_mode(root, 0)
    try:
        code, data = _gate(root, home)
        assert code == 1, data
        assert data["passed"] is False, data
        assert any(FOLDER in line and "cannot be listed" in line
                   for line in data["failures"]), data
        faults = [one for one in data.get("findings") or []
                  if one.get("location", {}).get("path") == FOLDER]
        assert len(faults) == 1, data
        from vsdd.gates import gate_spec, planlib

        assert faults[0]["owner"] == planlib.owner_of(gate_spec.PARTS["scenarios"]), data
        dumped = json.dumps(data, default=str)
        assert FOLDER in dumped, data
        for secret in (SCENARIO_ID, SCENARIO_FILE):
            assert secret not in dumped, (secret, dumped[:800])
        assert gate_spec.items(root, "spec", "scenarios") is None
        # the parts the unreadable folder cannot hide answer as on the base
        # (the check's C1-2: the fault reaches no further than the part it
        # can hide — the old pin said items("spec", "") is None)
        assert gate_spec.items(root, "spec", "product") is not None
        assert gate_spec.items(root, "spec", "") is not None
    finally:
        os.chmod(folder, 0o755)
    from vsdd.gates import gate_spec

    assert gate_spec.items(root, "spec", "scenarios") is not None
    assert len(gate_spec.items(root, "spec", "scenarios")) == SCENARIO_COUNT


def test_a_holdout_folder_that_cannot_be_listed_holds_the_close(tmp_path):
    """RED ON THE BASE 5ab7e497: with the folder's mode taken away the close
    opened the ``spec`` decision — 'the specification is ready to approve'
    with no scenario review. It holds: exit 1, status ``failed``, no
    decision, and the fault the close names is the list's unreadability."""
    _skip_if_root()
    root, home, run_id = _world(tmp_path)
    folder = _with_folder_mode(root, 0)
    try:
        code, data = _close(root, home, run_id)
        assert code == 1, data
        assert data["status"] == "failed", data
        assert [row["id"] for row in data["decisions"]] == [], data
        assert "spec.md" not in _decision_files(root), data
        assert "the scenarios items cannot be read" in data["error"], data
    finally:
        os.chmod(folder, 0o755)


def test_a_holdout_subfolder_unreadable_names_only_the_folder(tmp_path):
    """RED ON THE ROUND'S MARK: the nothing-to-check return printed the
    subfolder's path in clear to a caller the wall does not admit. The
    folder findings of that return obey the wall like every other finding,
    and a fault under the holdout names the holdout folder and nothing
    inside it: no answer text of these worlds holds the subfolder's name or
    the scenario's id."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    sub = root / FOLDER / (SCENARIO_ID + "-folder")
    sub.mkdir(parents=True, exist_ok=True)
    (root / FOLDER / SCENARIO_FILE).rename(sub / SCENARIO_FILE)
    os.chmod(sub, 0)
    try:
        # parts with no file of their own: the nothing-to-check return, and
        # not one word from inside the wall
        for part in ("product", "ux"):
            code, out, _err = real(root, home, "gate", "spec", "--only", part,
                                   "--json", key=spp.caller_key(root))
            data = _answer(out)
            assert code == 1, data
            dumped = json.dumps(data, default=str)
            for secret in (SCENARIO_ID, SCENARIO_FILE):
                assert secret not in dumped, (part, dumped[:800])
        # the scenarios part names the holdout folder, never the subfolder
        code, out, _err = real(root, home, "gate", "spec", "--only", "scenarios",
                               "--json", key=spp.caller_key(root))
        data = _answer(out)
        assert code == 1, data
        assert any(FOLDER in line and "cannot be listed" in line
                   for line in data["failures"]), data
        dumped = json.dumps(data, default=str)
        assert SCENARIO_ID not in dumped, dumped[:800]
        # the whole gate: the subfolder's name is still a stranger's name
        code, data = _gate(root, home)
        assert code == 1 and data["passed"] is False, data
        dumped = json.dumps(data, default=str)
        assert SCENARIO_ID not in dumped, dumped[:800]
    finally:
        os.chmod(sub, 0o755)


def test_a_folder_outside_the_scope_is_no_fault(tmp_path):
    """RED ON THE ROUND'S MARK, whose walk took the whole of ``.factory``:
    with ``.factory/notes`` at mode 0 and no holdout, the gate failed and
    the close held on a folder no class glob names. The listing judges the
    folders of the scope and no others: gate and close answer as on the
    base, where the notes folder does not exist."""
    _skip_if_root()
    from vsdd.gates import gate_spec

    root, home, run_id = _plain_world(tmp_path / "notes")
    notes = root / ".factory" / "notes"
    notes.mkdir(parents=True, exist_ok=True)
    os.chmod(notes, 0)
    try:
        code, data = _gate(root, home)
        assert code == 0, data
        assert data["passed"] is True, data
        assert gate_spec.items(root, "spec", "product") is not None
        code, close_notes = _close(root, home, run_id)
        assert code == 0, close_notes
        assert [row["id"] for row in close_notes["decisions"]] == ["spec"], close_notes
        assert "cannot be listed" not in json.dumps(close_notes, default=str)
    finally:
        os.chmod(notes, 0o755)
    # the same project without the folder at all: the base's close
    clean, clean_home, clean_run = _plain_world(tmp_path / "clean")
    code, data = _gate(clean, clean_home)
    assert code == 0 and data["passed"] is True, data
    code, close_clean = _close(clean, clean_home, clean_run)
    assert code == 0, close_clean
    assert close_notes["status"] == close_clean["status"], (close_notes, close_clean)
    assert close_notes["error"] == close_clean["error"], (close_notes, close_clean)
    assert [row["id"] for row in close_notes["decisions"]] \
        == [row["id"] for row in close_clean["decisions"]] == ["spec"]


def test_a_holdout_that_refuses_traversal_names_the_holdout(tmp_path):
    """RED ON THE ROUND'S MARK, which read a holdout whose entries could not
    all be verified as no fault: a holdout at mode 0o644 — listable, not
    enterable — holding a subfolder answers [] there, and the gate passed.
    The judgement is by the exception: the reader answers ``None``, the gate
    fails, and the fault names the holdout folder and nothing inside it."""
    _skip_if_root()
    from vsdd.gates import gate_spec, planlib

    root, home, _run_id = _world(tmp_path)
    inner = root / FOLDER / "inner"
    inner.mkdir(parents=True, exist_ok=True)
    os.chmod(root / FOLDER, 0o644)
    try:
        assert gate_spec.items(root, "spec", "scenarios") is None
        code, data = _gate(root, home)
        assert code == 1 and data["passed"] is False, data
        assert any(FOLDER in line and "cannot be listed" in line
                   for line in data["failures"]), data
        faults = [one for one in data.get("findings") or []
                  if one.get("location", {}).get("path") == FOLDER]
        assert len(faults) == 1, data
        assert faults[0]["owner"] == planlib.owner_of(gate_spec.PARTS["scenarios"]), data
        dumped = json.dumps(data, default=str)
        assert SCENARIO_ID not in dumped, dumped[:800]
        assert "inner" not in dumped, dumped[:800]
    finally:
        os.chmod(root / FOLDER, 0o755)
    reader = gate_spec.items(root, "spec", "scenarios")
    assert reader is not None
    assert len(reader) == SCENARIO_COUNT


def test_flags_part_answers_as_on_the_base(tmp_path):
    """C1-3: the flag part reads none of the scope's classes, and an
    unreadable folder of the scope costs it nothing. The ``--only flags``
    answer with the holdout's mode away is the answer without it, byte for
    byte but the evidence path — RED when the part's spare is taken out and
    the folder findings ride into the flag part.

    The toolchain's ``[flags]`` table proposes a decision whose record does
    not resolve: F-CHOICE then runs (``metrics.flags.ran`` is not empty) and
    the flag part's nothing-to-check early return — which would mask the
    folder findings — is out of the way."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    toolchain = root / ".factory" / "specs" / "architecture" / "toolchain.toml"
    toolchain.write_text(toolchain.read_text(encoding="utf-8")
                         + '\n[flags]\nenabled = true\nsource = "named"\n'
                         'detected = false\ndecision = "NO-SUCH-1"\n',
                         encoding="utf-8")
    code, out, _err = real(root, home, "gate", "spec", "--only", "flags",
                           "--json", key=spp.caller_key(root))
    assert code == 1, out
    readable = _answer(out)
    assert readable["metrics"]["flags"]["ran"], readable
    folder = root / FOLDER
    os.chmod(folder, 0)
    try:
        code, out, _err = real(root, home, "gate", "spec", "--only", "flags",
                               "--json", key=spp.caller_key(root))
        assert code == 1, out
        with_mode_away = _answer(out)
    finally:
        os.chmod(folder, 0o755)
    for key in ("passed", "failures", "metrics", "sha", "error", "findings"):
        assert with_mode_away[key] == readable[key], (key, with_mode_away, readable)


def _decision_files(root, cycle: str = CYCLE) -> list:
    directory = root / ".factory" / "cycles" / cycle / "decisions"
    return sorted(one.name for one in directory.iterdir()) \
        if directory.is_dir() else []


def test_an_empty_or_absent_holdout_folder_is_no_fault(tmp_path):
    """The bound: a folder the process can list is no fault, whatever it
    holds. Empty — the folder exists and holds nothing — and absent: the
    gate passes as on the base, and the reader answers ``[]``, never
    ``None``."""
    from vsdd.gates import gate_spec

    root, home, _run_id = _plain_world(tmp_path / "empty")
    (root / FOLDER).mkdir(parents=True, exist_ok=True)
    code, data = _gate(root, home)
    assert code == 0, data
    assert data["passed"] is True, data
    assert gate_spec.items(root, "spec", "scenarios") == []
    assert gate_spec.items(root, "spec", "") is not None

    root, home, _run_id = _plain_world(tmp_path / "absent")
    code, data = _gate(root, home)
    assert code == 0, data
    assert data["passed"] is True, data
    assert gate_spec.items(root, "spec", "scenarios") == []
    assert gate_spec.items(root, "spec", "") is not None


# --------------------------------------------------------------------------
# The further pass (co-final-product-78-r2): a folder that can be listed and
# not entered is the fault whatever it holds (the entries' own lstat), the
# folder findings stand before the file set, the branches of the listing
# carry their own tests, and a refusal whose text names a path inside the
# holdout is folded to the folder alone for a caller the wall does not
# admit.


def _assert_files_alone_world(root, home, run_id):
    """The asserts of a holdout that cannot be entered and holds ONE
    scenario file and no subfolder (modes 0o444 and 0o644): the gate fails
    naming the holdout folder alone, no answer carries the scenario's id or
    file name, the reader answers ``None``, and the close holds with the
    scenarios' list unreadable and opens no decision."""
    from vsdd.gates import gate_spec, planlib

    code, data = _gate(root, home)
    assert code == 1 and data["passed"] is False, data
    assert any(FOLDER in line and "cannot be listed" in line
               for line in data["failures"]), data
    faults = [one for one in data.get("findings") or []
              if one.get("location", {}).get("path") == FOLDER]
    assert len(faults) == 1, data
    assert faults[0]["owner"] == planlib.owner_of(gate_spec.PARTS["scenarios"]), data
    dumped = json.dumps(data, default=str)
    for secret in (SCENARIO_ID, SCENARIO_FILE):
        assert secret not in dumped, (secret, dumped[:800])
    assert gate_spec.items(root, "spec", "scenarios") is None
    code, data = _close(root, home, run_id)
    assert code == 1, data
    assert data["status"] == "failed", data
    assert [row["id"] for row in data["decisions"]] == [], data
    assert "the scenarios items cannot be read" in data["error"], data
    dumped = json.dumps(data, default=str)
    for secret in (SCENARIO_ID, SCENARIO_FILE):
        assert secret not in dumped, (secret, dumped[:800])


def test_a_holdout_of_mode_0444_holding_one_file_names_the_folder(tmp_path):
    """(G4)(a), mode 0o444: a holdout that can be listed and not entered,
    holding ONE scenario file and no subfolder, read as no fault on the
    round's mark under 3.14 — the entry kinds came from the listing without
    a stat. The entries' own lstat makes it the fault whatever it holds."""
    _skip_if_root()
    root, home, run_id = _world(tmp_path)
    folder = _with_folder_mode(root, 0o444)
    try:
        _assert_files_alone_world(root, home, run_id)
    finally:
        os.chmod(folder, 0o755)
    from vsdd.gates import gate_spec

    assert len(gate_spec.items(root, "spec", "scenarios")) == SCENARIO_COUNT


def test_a_holdout_of_mode_0644_holding_one_file_names_the_folder(tmp_path):
    """(G4)(a), mode 0o644 — listable, not enterable: the gate fails naming
    .factory/holdout under this interpreter and under 3.11 alike, the close
    holds, and no answer text holds the scenario's id or file name."""
    _skip_if_root()
    root, home, run_id = _world(tmp_path)
    folder = _with_folder_mode(root, 0o644)
    try:
        _assert_files_alone_world(root, home, run_id)
    finally:
        os.chmod(folder, 0o755)
    from vsdd.gates import gate_spec

    assert len(gate_spec.items(root, "spec", "scenarios")) == SCENARIO_COUNT


def test_a_holdout_two_deep_names_the_holdout_alone(tmp_path):
    """(G4)(c): a folder two deep under the holdout, of mode 0o444, holding
    one file — the holdout folder alone is named, the subfolders' names are
    nobody's answer's."""
    _skip_if_root()
    root, home, run_id = _world(tmp_path)
    inner = root / FOLDER / "deep" / "inner"
    inner.mkdir(parents=True)
    (root / FOLDER / SCENARIO_FILE).rename(inner / SCENARIO_FILE)
    os.chmod(inner, 0o444)
    try:
        code, data = _gate(root, home)
        assert code == 1 and data["passed"] is False, data
        faults = [one for one in data.get("findings") or []
                  if one.get("location", {}).get("path") == FOLDER]
        assert len(faults) == 1, data
        assert any(FOLDER in line and "cannot be listed" in line
                   for line in data["failures"]), data
        dumped = json.dumps(data, default=str)
        for secret in (SCENARIO_ID, SCENARIO_FILE, "holdout/deep", "deep/inner"):
            assert secret not in dumped, (secret, dumped[:800])
        code, data = _close(root, home, run_id)
        assert code == 1, data
        assert "the scenarios items cannot be read" in data["error"], data
    finally:
        os.chmod(inner, 0o755)


def test_an_unreadable_specs_folder_names_itself(tmp_path):
    """(G4)(d): .factory/specs/architecture of mode 0o444 holding one file —
    the folder is named and its finding is the architect's; the reader
    answers None for the part it hides, the part it cannot hide is readable
    still, and that part's answer names no folder of the scope."""
    _skip_if_root()
    from vsdd.gates import gate_spec, planlib

    root, home, _run_id = _world(tmp_path)
    arch = root / ".factory" / "specs" / "architecture"
    os.chmod(arch, 0o444)
    try:
        assert gate_spec.items(root, "spec", "architecture") is None
        assert gate_spec.items(root, "spec", "product") is not None
        code, data = _gate(root, home)
        assert code == 1 and data["passed"] is False, data
        faults = [one for one in data.get("findings") or []
                  if one.get("location", {}).get("path") == ".factory/specs/architecture"]
        assert len(faults) == 1, data
        assert faults[0]["owner"] == planlib.owner_of(gate_spec.PARTS["architecture"]), data
        dumped = json.dumps(data, default=str)
        assert "cannot be listed" in dumped, dumped[:800]
        code, out, _err = real(root, home, "gate", "spec", "--only", "product",
                               "--json", key=spp.caller_key(root))
        part_answer = _answer(out)
        assert not any("cannot be listed" in one
                       for one in part_answer["failures"]), part_answer
    finally:
        os.chmod(arch, 0o755)


def test_a_part_the_refused_folder_cannot_hide_answers_as_readable(tmp_path):
    """C1-2 part 3, (G4)(e): the part filter of the folder findings. With
    the holdout at mode 0, ``--only architecture`` answers as in the same
    world with the holdout readable — the fault reaches no part the folder
    cannot hide."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    code, out, _err = real(root, home, "gate", "spec", "--only", "architecture",
                           "--json", key=spp.caller_key(root))
    readable = _answer(out)
    assert code == 0 and readable["passed"] is True, readable
    folder = root / FOLDER
    os.chmod(folder, 0)
    try:
        code, out, _err = real(root, home, "gate", "spec", "--only", "architecture",
                               "--json", key=spp.caller_key(root))
        assert code == 0, out
        with_mode_away = _answer(out)
        assert with_mode_away["passed"] is True, with_mode_away
        assert not any("cannot be listed" in one
                       for one in with_mode_away["failures"]), with_mode_away
    finally:
        os.chmod(folder, 0o755)
    for field in ("passed", "failures", "metrics", "sha", "error", "findings"):
        assert with_mode_away[field] == readable[field], (field, with_mode_away, readable)


def test_a_folder_above_a_stem_is_walked(tmp_path):
    """C1-2 part 4, (G4)(e): the clause of the hidden parts for a folder
    ABOVE a stem. With .factory/specs/ux at mode 0 the walk must enter
    .factory/specs to reach the stem, the gate fails with the folder named
    and the ux planner its owner, the reader answers None for ux and for
    every part, and ``--only product`` answers as in the readable world."""
    _skip_if_root()
    from vsdd.gates import gate_spec, planlib

    root, home, run_id = _plain_world(tmp_path)
    ux = root / ".factory" / "specs" / "ux"
    ux.mkdir(parents=True, exist_ok=True)
    code, out, _err = real(root, home, "gate", "spec", "--json",
                           key=spp.caller_key(root))
    readable = _answer(out)
    assert code == 0 and readable["passed"] is True, readable
    code, out, _err = real(root, home, "gate", "spec", "--only", "product",
                           "--json", key=spp.caller_key(root))
    readable_part = _answer(out)
    os.chmod(ux, 0)
    try:
        code, data = _gate(root, home)
        assert code == 1 and data["passed"] is False, data
        faults = [one for one in data.get("findings") or []
                  if one.get("location", {}).get("path") == ".factory/specs/ux"]
        assert len(faults) == 1, data
        assert faults[0]["owner"] == planlib.owner_of(gate_spec.PARTS["ux"]), data
        assert gate_spec.items(root, "spec", "ux") is None
        assert gate_spec.items(root, "spec", "") is None
        assert gate_spec.items(root, "spec", "scenarios") == []
        code, out, _err = real(root, home, "gate", "spec", "--only", "product",
                               "--json", key=spp.caller_key(root))
        with_mode_away = _answer(out)
        code, close_data = _close(root, home, run_id)
        assert code == 1, close_data
        assert close_data["status"] == "failed", close_data
        assert [row["id"] for row in close_data["decisions"]] == [], close_data
        # the close's words are the rider's (the report's fourth finding,
        # not this pass's): the folder reaches the gate alone; since
        # co-final-product-326 the hold names why the items could not be
        # read (fix-feature-close-packet-C2-1, clause 2)
        assert close_data["error"] == (
            "the review verdict is failed (no_result): no items for spec: "
            "vsdd.gates.gate_spec.items returned nothing") \
            or "the ux items cannot be read" in close_data["error"], close_data
    finally:
        os.chmod(ux, 0o755)
    for field in ("passed", "failures", "metrics", "sha", "error", "findings"):
        assert with_mode_away[field] == readable_part[field], (field, with_mode_away, readable_part)


class _ScandirOfGateSpec:
    """The ``os`` gate_spec.py sees: the real module, with ``scandir``
    replaced. The patch stands where gate_spec.py looks its ``os.scandir``
    up and nowhere else — a patch on the ``os`` module itself would reach
    pathlib's walk, which tolerates the breakage differently on 3.11 and
    on 3.14."""

    def __init__(self, replaced):
        self._replaced = replaced

    def __getattr__(self, name):
        return getattr(os, name)

    def scandir(self, path):
        return self._replaced(path)


def test_a_folder_gone_between_listing_and_read_is_no_fault(tmp_path, monkeypatch):
    """C1-3, (G4)(e): the absent branch of the listing. A folder of the
    scope that is gone between the listing and the read is an absent folder
    and no fault: the reader answers ``[]``, never ``None``. The patch
    stands where gate_spec.py looks its ``os.scandir`` up and nowhere
    else."""
    import errno

    from vsdd.gates import gate_spec

    root, home, _run_id = _plain_world(tmp_path)
    holdout = root / FOLDER
    holdout.mkdir(parents=True, exist_ok=True)  # empty: the readable answer is []
    real_scandir = os.scandir

    def gone_beyond(path):
        if str(path) == str(holdout):
            raise FileNotFoundError(errno.ENOENT, "no such folder", str(path))
        return real_scandir(path)

    monkeypatch.setattr(gate_spec, "os", _ScandirOfGateSpec(gone_beyond))
    assert gate_spec._unreadable_folders(root, None) == {}
    assert gate_spec._folder_findings(root, None, "scenarios") == []
    assert gate_spec.items(root, "spec", "scenarios") == []


def test_an_enumeration_that_breaks_midway_names_the_folder(tmp_path, monkeypatch):
    """C1-3, (G4)(e): the branch of an enumeration that breaks midway. The
    folder whose iterator raises after the first entry is refused by its
    own name. The patch stands where gate_spec.py looks its ``os.scandir``
    up and nowhere else."""
    from vsdd.gates import gate_spec

    root = tmp_path
    holdout = root / FOLDER
    holdout.mkdir(parents=True)
    (holdout / SCENARIO_FILE).write_text("---\nid: x\n---\n# x\n", encoding="utf-8")
    real_scandir = os.scandir

    class _BreaksMidway:
        """The folder's entries: the first, then the break."""

        def __init__(self, real):
            self._real = real
            self._given = False

        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            self._real.close()
            return False

        def __iter__(self):
            return self

        def __next__(self):
            if self._given:
                raise OSError("the enumeration breaks midway")
            self._given = True
            return next(self._real)

    def breaks_midway(path):
        if str(path) == str(holdout):
            return _BreaksMidway(real_scandir(path))
        return real_scandir(path)

    monkeypatch.setattr(gate_spec, "os", _ScandirOfGateSpec(breaks_midway))
    judged = gate_spec._unreadable_folders(root, None)
    assert list(judged) == [FOLDER], judged
    findings = gate_spec._folder_findings(root, None, "")
    assert [one["location"]["path"] for one in findings] == [FOLDER], findings


def _file_mode_zero_world(tmp_path):
    """The specification world with the scenario FILE of mode 0 inside the
    readable holdout (C1-4, ruling (G3)). Answers the world and the file."""
    root, home, run_id = _world(tmp_path)
    place = root / FOLDER / SCENARIO_FILE
    os.chmod(place, 0)
    return root, home, run_id, place


def test_a_scenario_file_of_mode_zero_leaks_nothing_walled(tmp_path):
    """C1-4, (G4)(f) and ruling (G3): a scenario FILE of mode 0 inside a
    readable holdout, asked by a caller the wall does not admit. The gate's,
    ``--only scenarios``' and the close's refusal line names .factory/
    holdout and nothing inside it — no file's name, no absolute path, no
    scenario's id, and no remainder of a name carried past a blank (the
    world with the blank in the file's name is asked on its own below)."""
    root, home, run_id, place = _file_mode_zero_world(tmp_path)
    inside = str(root / ".factory" / "holdout")
    folded = f"{FOLDER}: a file inside the holdout cannot be read"
    try:
        for args in (("gate", "spec", "--json"),
                     ("gate", "spec", "--only", "scenarios", "--json")):
            code, out, _err = real(root, home, *args, key=spp.caller_key(root))
            data = _answer(out)
            assert code == 1 and data["passed"] is False, (args, data)
            assert any(folded in line for line in data["failures"]), (args, data)
            dumped = json.dumps(data, default=str)
            for secret in (SCENARIO_ID, SCENARIO_FILE, inside):
                assert secret not in dumped, (args, secret, dumped[:800])
        code, data = _close(root, home, run_id)
        assert code == 1, data
        assert data["status"] == "failed", data
        assert [row["id"] for row in data["decisions"]] == [], data
        dumped = json.dumps(data, default=str)
        for secret in (SCENARIO_ID, SCENARIO_FILE, inside):
            assert secret not in dumped, (secret, dumped[:800])
    finally:
        os.chmod(place, 0o644)


def test_a_scenario_file_of_mode_zero_admitted_caller_reads_the_line_of_today_the_close_names_the_holdout_folder_alone(tmp_path):
    """C1-4, ruling (G3), the other half: a caller the wall ADMITS reads the
    line of today — the gate's answer carries the scenario's file name. The
    close is asked in a world of its own, so its assertion is about the
    FIRST close of the run and not about a second close (whose ``partial``
    any caller reads). The close names the holdout folder alone to every
    caller — minor (b) of C1-4 as the close-out's last pass ruled it, and
    the page says so (commands/gate-spec.md): the admitted person reads the
    file's name from ``vsdd gate spec --only scenarios``."""
    _skip_if_root()
    from tests.unit.caller_markers import write

    root, home, run_id, place = _file_mode_zero_world(tmp_path)

    def admitted_key():
        """One caller marker PER CALL: the store consumes a marker at its
        first read, so the wall's admission cannot be reused."""
        return write(root, session_id=spp.SESSION_ID,
                     agent_type="vsdd-factory:product-owner")

    try:
        for args in (("gate", "spec", "--json"),
                     ("gate", "spec", "--only", "scenarios", "--json")):
            code, out, _err = real(root, home, *args, key=admitted_key())
            data = _answer(out)
            assert code == 1 and data["passed"] is False, (args, data)
            # the line of today: the wall hides nothing from a caller it
            # admits
            assert any(SCENARIO_FILE in line for line in data["failures"]), (args, data)
        code, data = _close_as(root, home, run_id, admitted_key())
        assert code == 1, data
        assert [row["id"] for row in data["decisions"]] == [], data
        # the FIRST close of the run answers the gate's refusal as a failed
        # verdict and carries the gate's line; the close's own measure runs
        # on the workflow's admission (the close's words are ORCH-963's
        # rider, not this pass's), so the line it carries is the folded one
        assert data["status"] == "failed", data
        assert "StoreRefused" in data["error"], data
        assert "a file inside the holdout cannot be read" in data["error"], data
    finally:
        os.chmod(place, 0o644)


def test_a_holdout_file_whose_name_holds_a_blank_leaks_nothing_walled(tmp_path):
    """C1-4 r2-2: the fold substitutes NOTHING inside the message. A holdout
    file whose name holds a blank (``HS 79.md``) of mode 0, a walled caller
    through the real bin/vsdd: no answer of the gate, of ``--only
    scenarios`` or of the close holds ``79`` or ``HS`` — the token rule of
    the r2 pass carried the name's remainder past the blank."""
    _skip_if_root()
    root, home, run_id = _world(tmp_path)
    place = root / FOLDER / "HS 79.md"
    (root / FOLDER / SCENARIO_FILE).rename(place)
    os.chmod(place, 0)
    folded = f"{FOLDER}: a file inside the holdout cannot be read"
    try:
        for args in (("gate", "spec", "--json"),
                     ("gate", "spec", "--only", "scenarios", "--json")):
            code, out, _err = real(root, home, *args, key=spp.caller_key(root))
            data = _answer(out)
            assert code == 1 and data["passed"] is False, (args, data)
            assert any(folded in line for line in data["failures"]), (args, data)
            for line in data["failures"]:
                assert "79" not in line and "HS" not in line, (args, line)
            dumped = json.dumps(data, default=str)
            for secret in ("HS 79", "79.md"):
                assert secret not in dumped, (args, secret, dumped[:800])
        code, data = _close(root, home, run_id)
        assert code == 1, data
        assert data["status"] == "failed", data
        assert [row["id"] for row in data["decisions"]] == [], data
        dumped = json.dumps(data, default=str)
        for secret in ("HS 79", "79.md"):
            assert secret not in dumped, (secret, dumped[:800])
    finally:
        os.chmod(place, 0o644)


# --------------------------------------------------------------------------
# The second pass (co-final-product-78-r2-2): the walk's OSError is caught
# for EVERY part the refused folder cannot hide and for the flag part, by
# deciding the catch on the whole refusal set; the one tolerant walk serves
# items(), _measure and _flags_files alike; and an entry gone before its
# own lstat is no fault.


def _raising_walk(monkeypatch):
    """The file-set walk of 3.11 to 3.13, staged where gate_spec.py sees
    it: ``gate_spec.files_of`` and ``digests.spec_file_set`` raise
    PermissionError — on 3.14 neither raises, so the readable world's
    answer is captured without the patch and the refused world's with it.
    (Since ORCH-960 the S-ITEMS and S-VALID whole-tree walks through
    ``state.artifacts.tree_rels`` read past the refused folder's entries on
    every interpreter, so the equality holds through the real bin/vsdd
    wherever the walk raises.)"""
    from vsdd.gates import gate_spec
    from vsdd.state import digests

    def raising(*_args, **_kwargs):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(gate_spec, "files_of", raising)
    monkeypatch.setattr(digests, "spec_file_set", raising)


def _assert_refused_part(with_refused, readable):
    """One refused world's ``--only`` answer beside the readable world's:
    EQUAL, on every interpreter. The reader's lstat of every entry and the
    quiet walk of ``state.artifacts.tree_rels`` (ORCH-960: a path that
    cannot be asked whether it is a file is no file, the answer 3.14 gives)
    leave no interpreter whose answer carries the walk's error beside the
    part's measure — a part the refused folder cannot hide is measured on
    the set read past it, as 3.14 measures it, so nothing may be accepted
    beside the equality any more."""
    for field in ("passed", "failures", "metrics", "sha", "error", "findings"):
        assert with_refused[field] == readable[field], \
            (field, with_refused, readable)


def test_parts_the_refused_folder_cannot_hide_survive_a_raising_walk(
        tmp_path, monkeypatch):
    """ORCH-960, in process, the mechanism: the holdout at 0o444 holding one
    file and the walk patched to raise. ``--only architecture`` (a part the
    refused folder cannot hide) answers passed true as the readable world
    does, and ``--only flags`` and ``--only product`` likewise — the catch
    is decided on the whole refusal set, not on the part-filtered findings,
    and the part is measured on the set read past the refused folder."""
    _skip_if_root()
    from vsdd.gates import gate_spec

    root, home, _run_id = _world(tmp_path)
    folder = root / FOLDER

    os.chmod(folder, 0o755)
    readable = {part: gate_spec.measure(root, "", "", full=True, only=part)
                for part in ("architecture", "flags", "product")}
    os.chmod(folder, 0o444)
    try:
        _raising_walk(monkeypatch)
        for part in ("architecture", "flags", "product"):
            data = gate_spec.measure(root, "", "", full=True, only=part)
            _assert_refused_part(data, readable[part])
    finally:
        os.chmod(folder, 0o755)


def test_only_parts_of_a_refused_world_answer_as_readable_through_bin_vsdd(
        tmp_path):
    """ORCH-960, through the real bin/vsdd: with the holdout at 0o444
    holding one file, ``--only architecture``, ``--only flags`` and
    ``--only product`` equal the readable world's answers (architecture
    passed true); with .factory/specs/architecture at 0o444, ``--only
    scenarios`` and ``--only product`` do, and the flags part — whose own
    file the refused folder holds — answers the base's nothing-to-check
    line. Equal on every interpreter: the tolerant walk serves the file
    set, and the walks of the checks themselves read past the refused
    folder (state.artifacts.tree_rels, ORCH-960). The refused world's OWN
    part answers the folder lines alone
    and is not compared (its fault is a finding the readable world has
    not)."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    # a contract whose references dangle (no SS-01 architecture file, no
    # CAP-001 anywhere): the product part's comparisons then measure the
    # reference probe of S-VALID, whose ask on a folder that can be listed
    # and not entered reads as ABSENT on every interpreter (ORCH-960's
    # round-2 remainder) — never as the walk's PermissionError
    contracts = root / ".factory" / "specs" / "product" / "contracts" / "1.01"
    contracts.mkdir(parents=True)
    (contracts / "BC-1.01.001.md").write_text(
        "---\nid: \"BC-1.01.001\"\ntitle: Contract\nstatus: draft\n"
        "subsystem: SS-01\ncapability: CAP-001\norigin: new\n---\n\n"
        "## Behavior\n\nIt ingests.\n", encoding="utf-8")

    def part_answer(part):
        code, out, _err = real(root, home, "gate", "spec", "--only", part,
                               "--json", key=spp.caller_key(root))
        return _answer(out)

    folder = root / FOLDER
    arch = root / ".factory" / "specs" / "architecture"
    # the holdout hides no file of the parts compared: their answers equal
    # the readable world's. The architecture folder holds the FLAGS part's
    # own file (the toolchain), so the refused flags part answers the base's
    # nothing-to-check line — the same line on every interpreter, the walk's
    # silent skip of the refused folder being one on them all.
    for refused, parts in ((folder, ("architecture", "flags", "product")),
                           (arch, ("scenarios", "product"))):
        readable = {part: part_answer(part) for part in parts}
        os.chmod(refused, 0o444)
        try:
            if refused == folder:
                code, out, _err = real(root, home, "gate", "spec", "--only",
                                       "architecture", "--json",
                                       key=spp.caller_key(root))
                _assert_refused_part(_answer(out), readable["architecture"])
            for part in parts:
                _assert_refused_part(part_answer(part), readable[part])
        finally:
            os.chmod(refused, 0o755)
    code, out, _err = real(root, home, "gate", "spec", "--only", "flags",
                           "--json", key=spp.caller_key(root))
    readable_flags = _answer(out)
    os.chmod(arch, 0o444)
    try:
        code, out, _err = real(root, home, "gate", "spec", "--only", "flags",
                               "--json", key=spp.caller_key(root))
        refused_flags = _answer(out)
    finally:
        os.chmod(arch, 0o755)
    assert refused_flags["passed"] is False, refused_flags
    assert refused_flags["failures"] \
        == ["nothing to check: no file in the full scope of flags"], refused_flags
    assert readable_flags["failures"] \
        == ["nothing to check: the flag part has no check to run"], readable_flags


def test_items_read_past_a_refused_folder_match_the_readable_world(
        tmp_path, monkeypatch):
    """r2-C1-1: the tolerant walk is what items() answers for the parts a
    refused folder cannot hide whenever the walk raises, and it matches
    :func:`gate_spec.scope_of` file for file. With .factory/specs/
    architecture at 0o444 the scenarios and product lists equal the
    readable world's; with the holdout at 0o444 the architecture list
    does. RED when the walk returns []."""
    _skip_if_root()
    from vsdd.gates import gate_spec

    root, home, _run_id = _world(tmp_path)
    arch = root / ".factory" / "specs" / "architecture"
    folder = root / FOLDER

    os.chmod(arch, 0o755)
    os.chmod(folder, 0o755)
    readable_scenarios = gate_spec.items(root, "spec", "scenarios")
    readable_product = gate_spec.items(root, "spec", "product")
    readable_architecture = gate_spec.items(root, "spec", "architecture")
    # the scenarios list is the proof the world holds a hidden file; the
    # product list is empty in this world and the equality carries it
    assert readable_scenarios and readable_architecture

    _raising_walk(monkeypatch)

    os.chmod(arch, 0o444)
    try:
        assert gate_spec.items(root, "spec", "scenarios") == readable_scenarios
        assert gate_spec.items(root, "spec", "product") == readable_product
    finally:
        os.chmod(arch, 0o755)
    os.chmod(folder, 0o444)
    try:
        assert gate_spec.items(root, "spec", "architecture") \
            == readable_architecture
    finally:
        os.chmod(folder, 0o755)


def test_an_entry_gone_before_its_lstat_is_no_fault(tmp_path, monkeypatch):
    """r2-C1-2: the missing-entry branch of the entries' lstat. The listing
    of .factory/holdout is taken, its file unlinked, THEN the entries are
    yielded: the entry's own lstat answers FileNotFoundError, the branch
    carries on, nothing is refused, and the reader answers [] — never
    None. The patch stands where gate_spec.py looks its ``os.scandir`` up
    and nowhere else."""
    from vsdd.gates import gate_spec

    root, home, _run_id = _plain_world(tmp_path)
    holdout = root / FOLDER
    holdout.mkdir(parents=True, exist_ok=True)
    (holdout / SCENARIO_FILE).write_text(
        "---\nid: x\n---\n# x\n", encoding="utf-8")
    real_scandir = os.scandir

    class _Listing:
        """A taken listing: a context manager over the entries caught
        before the file was unlinked."""

        def __init__(self, rows):
            self._rows = rows

        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            return False

        def __iter__(self):
            return iter(self._rows)

    def listing_then_vanish(path):
        if str(path) != str(holdout):
            return real_scandir(path)
        entries = real_scandir(path)
        rows = list(entries)  # the listing taken
        entries.close()
        (holdout / SCENARIO_FILE).unlink()  # the file gone before the lstat
        return _Listing(rows)

    monkeypatch.setattr(gate_spec, "os", _ScandirOfGateSpec(listing_then_vanish))
    assert gate_spec._unreadable_folders(root, None) == {}
    assert gate_spec._folder_findings(root, None, "") == []
    assert gate_spec.items(root, "spec", "scenarios") == []


# ---- the report's repair of the last confirmer's two entries (tests only) ---


def test_the_tolerant_walk_leaves_the_outside_classes_out(tmp_path, monkeypatch):
    """co-final-product-78-r2-C1-1, its last part: the tolerant walk matches
    :func:`gate_spec.scope_of` also where a file of a specification folder
    belongs to a class OUTSIDE the specification (the brief under
    specs/product, the conventions under specs/architecture). The readable
    lists hold neither file; under the raising walk, with a folder of the
    scope refused, the product list and the architecture list equal the
    readable ones. RED when the walk's outside-class filter is taken out:
    the brief or the conventions file then stands in a list."""
    _skip_if_root()
    from vsdd.gates import gate_spec

    root, _home, _run_id = _world(tmp_path)
    arch = root / ".factory" / "specs" / "architecture"
    folder = root / FOLDER
    brief = root / ".factory" / "specs" / "product" / "brief.md"
    conventions = arch / "conventions.md"
    for place in (brief, conventions):
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_text("# outside the specification\n", encoding="utf-8")

    readable_product = gate_spec.items(root, "spec", "product")
    readable_architecture = gate_spec.items(root, "spec", "architecture")
    outside = {".factory/specs/product/brief.md",
               ".factory/specs/architecture/conventions.md"}
    assert readable_product is not None and readable_architecture
    assert not outside & set(readable_product), readable_product
    assert not outside & set(readable_architecture), readable_architecture

    _raising_walk(monkeypatch)

    os.chmod(arch, 0o444)
    try:
        assert gate_spec.items(root, "spec", "product") == readable_product
    finally:
        os.chmod(arch, 0o755)
    os.chmod(folder, 0o444)
    try:
        assert gate_spec.items(root, "spec", "architecture") \
            == readable_architecture
    finally:
        os.chmod(folder, 0o755)


def test_a_walk_that_raises_with_no_folder_refused_rises_as_on_the_base(
        tmp_path, monkeypatch):
    """co-final-product-78-r2-C2-1: the read past a refused folder is taken
    only where a folder of the scope IS refused. In a world where every
    folder OF THE SCOPE can be listed and entered, a walk that raises (an
    unreadable folder outside the scope's stems under 3.11 to 3.13) rises
    as on the base: the gate answers failed with the error's own line, for
    the flag part, whole and for architecture, never the readable world's
    answer. RED when the condition is taken out: the set is then read past
    nothing, and every part gives the readable world's answer — through
    the real gate (bin/vsdd under 3.11, .factory/notes at 0o444: the whole
    gate the walled-findings line with ok true, --only architecture passed
    true, --only flags 'nothing to check' with ok true) and in this test's
    staged world (files_of and spec_file_set raising, the same three
    answers): the test turns red on its first part, flags. Since
    ORCH-960, state/artifacts.py::tree_rels is quiet, so
    `if not unreadable: raise` in gates/gate_spec.py::_measure is the only
    guard that keeps world B failing under 3.11 to 3.13."""
    _skip_if_root()
    from vsdd.gates import gate_spec

    root, _home, _run_id = _world(tmp_path)
    readable = gate_spec.measure(root, "", "", full=True, only="architecture")
    assert readable["passed"] is True, readable

    _raising_walk(monkeypatch)

    for only in ("flags", "", "architecture"):
        data = gate_spec.measure(root, "", "", full=True, only=only)
        assert data["ok"] is False, (only, data)
        assert data["failures"] == [
            "PermissionError: [Errno 13] Permission denied"], (only, data)
