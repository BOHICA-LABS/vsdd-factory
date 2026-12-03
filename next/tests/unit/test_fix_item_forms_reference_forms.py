"""ORCH-125: the refusal of a malformed reference names the form it wants,
its remedy says where the identifiers are, and ``vsdd path`` answers an item
identifier with the item's name, the kind of its files and the path of the
file whose heading defines it. Table-driven over every ``ref:`` cell of the
registry (the walk holds by name that it is not empty, and asserts no
count)."""

from __future__ import annotations

import io
import json

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.unit._repo import make_project
from vsdd.cli import dispatch
from vsdd.hooks import registry
from vsdd.state import artifacts

ROW = {row.id: row for row in registry.RULES}["artifacts"]

CONTRACT_REL = ".factory/specs/product/contracts/1.01/BC-1.01.001.md"

#: The capability forms the rehearsal's two contracts agents tried and were
#: refused; every one of them is malformed, and the refusal names CAP-001.
TRIED_CAPABILITY_FORMS = ("runner", "RUNNER", "CAP-1.00.001", "cap-3", "cap-03", "CAP-2", "cap-1")


def contract_with(capability: str) -> str:
    return (
        "---\nid: BC-1.01.001\ntitle: Probe\nstatus: draft\nsubsystem: SS-01\n"
        f"capability: {capability}\norigin: new\n---\n## Behavior\nb\n## Preconditions\np\n"
        "## Postconditions\nq\n## Invariants\ni\n## Edge cases\ne\n## Test vectors\nt\n"
    )


def reference_problems(kind_name: str, frontmatter: dict):
    kind = artifacts.registry().kinds[kind_name]
    return artifacts._check_references(
        artifacts.registry(), kind, "probe.md", frontmatter, references=None
    )


def test_the_refusal_names_the_form_the_registry_mints():
    problems = reference_problems("contract", {"capability": "runner"})
    assert [(p.code, p.message) for p in problems] == [(
        "reference_malformed",
        "capability: 'runner' is not a well-formed capability identifier; "
        "a capability is written like CAP-001 and is a heading of a domain-spec file",
    )]


def test_the_refusal_of_a_kind_target_names_the_kind_form():
    problems = reference_problems("contract", {"subsystem": "SS-1"})
    message = " ".join(p.message for p in problems)
    assert "is not a well-formed subsystem identifier" in message
    assert "a subsystem is written like SS-01" in message


def test_a_grouped_kind_names_a_sampled_form_not_a_placeholder():
    """The refusal of a grouped kind names the mint with a group the
    registry's own sampler drew (`BC-1.11.001`, `S-1.01`), never the
    `<GROUP>` placeholder, which leaves the writer guessing the group's
    width (here two numbers for the contract)."""
    contracts = " ".join(p.message for p in reference_problems("story", {"contracts": ["BC-1"]}))
    assert "a contract is written like BC-1.11.001" in contracts, contracts
    assert "<GROUP>" not in contracts, contracts
    story = " ".join(p.message for p in reference_problems("story", {"depends_on": ["S-1"]}))
    assert "a story is written like S-1.01" in story, story
    assert "<GROUP>" not in story, story


def test_a_grouped_kind_the_sampler_cannot_draw_names_its_pattern(monkeypatch):
    """A grouped kind whose group the sampler cannot draw is refused with the
    kind's id pattern, not a `<GROUP>` placeholder (fix-item-forms-C2-1): the
    fallback branch of `_form_clause` stays on the message's path, because a
    refusal that names the pattern beats one that names a placeholder, and a
    registry row a later unit adds may hold a group the sampler cannot
    draw."""
    monkeypatch.setattr(artifacts, "_group_sample", lambda source: None)
    message = " ".join(p.message for p in reference_problems("story", {"contracts": ["BC-1"]}))
    assert (
        "a contract is written like " + artifacts.registry().kinds["contract"].id_re.pattern
        in message
    ), message
    assert "<GROUP>" not in message, message


@pytest.mark.parametrize("capability", TRIED_CAPABILITY_FORMS)
def test_every_form_the_rehearsal_tried_gets_the_form(capability):
    problems = reference_problems("contract", {"capability": capability})
    message = " ".join(p.message for p in problems)
    assert "written like CAP-001 and is a heading of a domain-spec file" in message, capability


def ref_cells():
    """Every `ref:` cell of the shipped registry: ``kind, key, target``."""
    cells = []
    for kind in artifacts.registry().kinds.values():
        for key, cell in (kind.fm_spec or {}).items():
            if not isinstance(cell, str):
                continue
            base = cell[:-1] if cell.endswith("?") else cell
            if base.startswith("list[ref:"):
                cells.append((kind.name, key, base[len("list[ref:") : -1]))
            elif base.startswith("ref:"):
                cells.append((kind.name, key, base[len("ref:") :]))
    names = {target for _kind, _key, target in cells}
    assert "capability" in names and "subsystem" in names
    return cells


def test_the_walk_over_the_registry_is_not_empty():
    assert len(ref_cells()) >= 2
    assert all(ref_cells()), "every cell names a target"


def test_table_over_every_ref_cell_the_message_holds_the_form():
    registry_ = artifacts.registry()
    forms = {}
    for name, item in (registry_.items or {}).items():
        forms[name] = (item.mint.format(n=1, group="<AREA>"), item.in_kind)
    for kind_name, key, target in ref_cells():
        problems = reference_problems(kind_name, {key: "probe-0"})
        message = " ".join(p.message for p in problems)
        assert any(p.code == "reference_malformed" for p in problems), (kind_name, key, target)
        if target in forms:
            form, in_kind = forms[target]
            assert f"is written like {form}" in message, (kind_name, key, target, message)
            assert f"heading of a {in_kind} file" in message, (kind_name, key, message)
        else:
            kind = registry_.kinds[target]
            form = ""
            if kind.mint:
                if kind.group_re:
                    sample = artifacts._group_sample(kind.group_re)
                    form = kind.mint.format(n=1, group=sample) if sample is not None else ""
                else:
                    form = kind.mint.format(n=1, group="")
            if form:
                assert f"is written like {form}" in message, (kind_name, key, target, message)
            else:
                assert kind.id_re is not None and kind.id_re.pattern in message


def test_the_hook_refuses_the_contract_with_four_lines(tmp_path):
    root = make_project(tmp_path / "h")
    payload = json.dumps({
        "hook_event_name": "PreToolUse",
        "tool_name": "Write",
        "session_id": "sess_forms",
        "agent_type": "vsdd-factory:product-owner",
        "agent_id": "agent-1",
        "cwd": str(root),
        "permission_mode": "default",
        "tool_input": {
            "file_path": str(root / CONTRACT_REL),
            "content": contract_with("runner"),
        },
    })
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(root))
    assert code == 10, err
    assert "[artifacts/reference_malformed b-" in err
    assert "Why: capability: 'runner' is not a well-formed capability identifier; a capability" \
        in err
    assert "written like CAP-001 and is a heading of a domain-spec file" in err
    assert "Look the identifier up: `vsdd list <kind> --json` lists a kind's identifiers," \
        " an item's are the headings of its kind's files." in err
    assert "More: vsdd explain b-" in err


def _path_json(root, ident):
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), "path", ident, "--json"],
                         stdout=out, stderr=err, stdin_tty=True)
    return code, json.loads(out.getvalue())


def test_path_answers_the_item_defined_by_a_heading(tmp_path):
    root = make_project(tmp_path / "p1")
    rel = ".factory/specs/product/domain/capabilities.md"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\ntitle: c\n---\n\n## CAP-001: Billing\n\nThe money rules.\n",
                    encoding="utf-8")
    code, payload = _path_json(root, "CAP-001")
    assert (code, payload["ok"]) == (0, True)
    assert payload["kind"] == "capability"
    assert payload["file_kind"] == "domain-spec"
    assert payload["path"] == rel
    assert payload["exists"] is True


def test_path_answers_the_item_when_no_heading_defines_it(tmp_path):
    root = make_project(tmp_path / "p2")
    code, payload = _path_json(root, "CAP-001")
    assert (code, payload["ok"]) == (1, False)
    assert payload["kind"] == "capability"
    assert payload["file_kind"] == "domain-spec"
    assert payload["path"] == ""
    assert payload["exists"] is False


def test_path_keeps_todays_answer_for_nonsense(tmp_path):
    root = make_project(tmp_path / "p3")
    for ident in ("cap-3", "ZZ-nope"):
        code, payload = _path_json(root, ident)
        assert (code, payload["ok"]) == (1, False)
        assert (payload["kind"], payload["path"], payload["exists"]) == ("", "", False)
