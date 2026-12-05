"""The close-out round fix-flags-core: the three open entries measured
through the real stores (ORCH-238, WR-flags-core-F1-1, WB-flags-core-4).

The project builders are the ones the earlier units shipped, imported and
not edited: the feature-baseline resurvey's (:mod:
`tests.unit.test_fix_feature_baseline_resurvey`) and the flags record
builder (:mod:`tests.unit.flags_project`). The breaks that guard each
clause live in ``fix_flags_core_breaks.json`` beside this file.
"""

from __future__ import annotations

import pytest

from pathlib import Path

from tests.tree import tree_path
from tests.unit import flags_project as FP
from tests.unit import state_fixtures as fx
from tests.unit.test_artifacts_rule_validate import STORY, locked_project, problems, vsdd
from tests.unit.test_fix_feature_baseline_resurvey import (
    _evolve_specification,
    _open_feature_cycle,
    _project,
    plan_review_ok_local,  # noqa: F401  (requested by name, as a fixture)
)


# ------------------------------------------------------------- ORCH-238 ----


@pytest.mark.usefixtures("plan_review_ok_local")
def test_in_flight_feature_cycle_is_no_committed_change(tmp_path):
    """ORCH-238: a feature cycle open, its own evolve committed, its own
    ``spec`` decision not yet opened (the checkpoint is later): the
    standing decision made stale by that evolve is the cycle's own work, so
    ``vsdd validate`` is silent at ``.factory/specs`` — the reach the
    status ``spec-stale`` row reads with, which here agrees by being silent
    too. Measured on the base tree at ae9b6575 as exit 1 with the
    ``artifact_frozen`` row naming ``spec@_standing`` (2026-12-04)."""
    from vsdd.state import status_spec_stale

    root, _key, _first, _cycle = _open_feature_cycle(tmp_path)
    _evolve_specification(root)
    code, payload = vsdd(root, "validate")
    assert problems(payload, "artifact_frozen", ".factory/specs") == [], payload
    assert code == 0, payload
    assert status_spec_stale.problems(root, {}) == []


@pytest.mark.usefixtures("plan_review_ok_local")
def test_hand_edited_spec_with_no_cycle_open_stays_an_error(tmp_path):
    """ORCH-238's control: the same committed change with no cycle open is
    the whole-tree row still — the standing decision is stale and nothing
    of the cycle owns the change."""
    root = _project(tmp_path)
    _evolve_specification(root)
    code, payload = vsdd(root, "validate")
    stale = problems(payload, "artifact_frozen", ".factory/specs")
    assert code == 1, payload
    assert len(stale) == 1, payload
    assert "changed after spec@_standing approved it" in stale[0]["message"], payload


def test_the_open_cycle_reach_ties_the_status_row(tmp_path):
    """ORCH-238's tie: the judgement the whole-tree row reads with is the
    status row's (:mod:`vsdd.state.status_spec_stale`)'s, held equal over
    the states the fixtures build — one open cycle, none, and more than
    one (a hotfix beside the open product cycle, the record
    test_survey_plan_routes.py::test_t14_the_guard_and_the_corrupt_line
    writes: the store allows one hotfix and one cycle of another kind open
    together)."""
    from tests.hooks import artifacts_rule_support as support
    from vsdd.state import artifact_lock, cycles, status_spec_stale

    root = fx.make_project(tmp_path)  # one open cycle, product-1
    assert artifact_lock._one_open_cycle(root) == status_spec_stale._one_open_cycle(root)
    assert artifact_lock._one_open_cycle(root) == "product-1"
    support.close_cycle(root)
    assert artifact_lock._one_open_cycle(root) == status_spec_stale._one_open_cycle(root)
    assert artifact_lock._one_open_cycle(root) == ""

    two = fx.make_project(tmp_path / "two-open")  # product-1 open
    cycles.cycle_write(
        two,
        {
            "id": "hotfix-1",
            "kind": "hotfix",
            "title": "A hotfix",
            "route": "",
            "opened": "2026-11-24T09:00:00Z",
            "baseline": "v1.0.0",
            "request": "CR-099",
        },
    )
    assert artifact_lock._one_open_cycle(two) == status_spec_stale._one_open_cycle(two) == ""


# ------------------------------------------------- WR-flags-core-F1-1 ----


def test_lock_unreadable_names_the_record_measured(tmp_path):
    """WR-flags-core-F1-1: a flag record whose lock fact cannot be
    measured — a story file on its read road that cannot be read — is one
    ``lock_unreadable`` on the record, its message keeping the store
    fault's own naming of the story; the state directory is named only by
    a fault with no artifact of its own. Measured on the base tree at
    ae9b6575 as one fold at ``.factory`` naming the state directory
    (2026-12-04)."""
    from vsdd.state import artifact_lock

    root = fx.make_project(tmp_path)
    record = FP.write_record(root)
    story = FP.write_story(root)
    (root / story).write_bytes(b"---\nid: x\n---\n\xff\xfe no utf8\n")

    # in process: the fold of the tree walk, narrowed to the record
    found = artifact_lock.tree_problems(root, [record], condition="ready")
    assert len(found) == 1, found
    assert found[0].code == "lock_unreadable", found
    assert found[0].rel == record, found
    assert f"the lock of {record} cannot be read" in found[0].message, found
    assert f"{story}: the story file cannot be read" in found[0].message, found

    # through the real command: the whole tree names the record
    code, payload = vsdd(root, "validate")
    hits = [p for p in problems(payload, "lock_unreadable") if p["path"] == record]
    assert len(hits) == 1, payload
    assert record in hits[0]["message"], payload

    # control: the same record with every story readable folds nothing
    clean = fx.make_project(tmp_path / "clean")
    FP.write_record(clean)
    assert artifact_lock.tree_problems(clean, None, condition="ready") == []


def test_a_fault_with_no_artifact_names_the_state_directory(tmp_path, monkeypatch):
    """WR-flags-core-F1-1's fallback: a store fault with no artifact of its
    own — the whole-tree row's ``spec_locked`` read, raised after the walk,
    so no path's rel rides the exception — is one ``lock_unreadable`` at
    ``.factory``, its message naming the state directory. The nearest
    inherited test (``test_v_store_busy``) reaches the branch but asserts
    neither the path nor the message."""
    from vsdd.state import artifact_lock, decisions
    from vsdd.state.store import StoreBusy

    root = locked_project(tmp_path)
    (root / STORY).write_text("---\nid: x\n---\n\nEdited story.\n", encoding="utf-8")

    def held(*args, **kwargs):
        raise StoreBusy("busy", "the record store is held by another process")

    monkeypatch.setattr(decisions, "artifact_locked", lambda *a, **k: False)
    monkeypatch.setattr(decisions, "spec_locked", held)
    found = artifact_lock.tree_problems(root, None, condition="ready")
    assert len(found) == 1, found
    assert found[0].code == "lock_unreadable", found
    assert found[0].rel == ".factory", found
    assert "the lock of the state directory cannot be read" in found[0].message, found


# ------------------------------------------------- WB-flags-core-4 -------


def test_fingerprints_flags_section_tracks_the_loader():
    """WB-flags-core-4 (FC-1 of the flags-core plan): the fingerprinted
    section list and the flags loader's section stay in step when a flags
    key is added. Every key of the loader's table (:data:
    `vsdd.flags.settings.KEYS`) validates by the loader's own check and is
    seen by the fingerprint's digest of the ``[flags]`` section; a key
    added to the configuration moves the digest, the values being plain
    JSON the loader guarantees; and the loader's section sits in
    :data:`vsdd.hooks.fingerprint.SECTIONS` alone, no name of one tuple in
    the other."""
    from vsdd import config
    from vsdd.hooks import fingerprint as fp
    from vsdd.flags import settings as ST

    assert "flags" in fp.SECTIONS
    assert "flags" not in fp.NOT_FINGERPRINTED
    assert not set(fp.SECTIONS) & set(fp.NOT_FINGERPRINTED)

    def sample(key):
        if key.kind == "bool":
            return True
        if key.kind == "choice":
            return key.choices[0]
        if key.kind == "int":
            return 1
        if key.kind == "adr":
            return "ADR-001"
        if key.kind == "env":
            return "VSDD_FLAG_ENV"
        if key.kind == "envs":
            return ["VSDD_FLAG_ENV"]
        if key.kind == "patterns":
            return ["(?P<key>x)"]
        if key.kind in ("list", "regexes"):
            return ["x"]
        if key.kind == "contracts":
            return {"fallback": "text"}
        return "text"

    def toml(value):
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, int):
            return str(value)
        if isinstance(value, str):
            return '"' + value + '"'
        if isinstance(value, list):
            return "[" + ", ".join(toml(item) for item in value) + "]"
        return "{" + ", ".join(k + " = " + toml(v) for k, v in value.items()) + "}"

    empty = fp.digests("[flags]\n")["flags"]
    for key in ST.KEYS:
        if key.repo:  # the repo map rides [flags.approved] and [[repo]]
            continue
        table = {key.name: sample(key)}
        role = "person" if key.name in ST.PERSON_KEYS else "approved"
        ST.check(dict(table), role, "[flags." + role + "]")  # the loader's side
        text = "[flags]\n" + key.name + " = " + toml(sample(key)) + "\n"
        digested = fp.digests(text)["flags"]  # the fingerprint's side
        assert digested and digested != empty, key.name

    # through the real configuration load: a flags key added to the
    # configuration moves the digest, and the loader's top-level names stay
    # covered by the fingerprint's two tuples with [flags] present
    data = config.loads('schema = 1\n[flags]\nrequire = "high-risk"\n').data
    assert "flags" in data
    base = fp.digests('schema = 1\n[flags]\nrequire = "high-risk"\n')["flags"]
    assert base
    grown = fp.digests('schema = 1\n[flags]\nrequire = "high-risk"\nenabled = true\n')["flags"]
    assert grown != base
    assert set(data) <= set(fp.SECTIONS) | set(fp.NOT_FINGERPRINTED), sorted(data)


# --------------------------------------------------- the table of breaks --


def test_the_table_of_breaks_names_its_texts_once():
    """The round's rule: each break's ``old`` stands exactly once in its
    file, so the break the tool applies is the one the table means."""
    import json

    table = json.loads(
        (Path(__file__).resolve().parent / "fix_flags_core_breaks.json").read_text("utf-8")
    )
    assert table, "the table of breaks is not empty"
    for entry in table:
        text = tree_path(entry["file"]).read_text(encoding="utf-8")
        assert text.count(entry["old"]) == 1, entry["id"]
