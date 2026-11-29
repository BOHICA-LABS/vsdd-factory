"""The ``artifacts`` rule through the hook runner (plan artifacts-rule 1.4,
``r::``): ordinary writes of every kind pass, locked and invalid writes are
blocked by their code, an unmeasurable edit is blocked ``edit_unmeasured``,
and the unexpected inputs of 5.1 land on the loud side. A refusal test first
runs the same call accepted (plan 7)."""

from __future__ import annotations

import os
import re
from dataclasses import replace as _dataclass_replace

import pytest

import tests.hooks.artifacts_rule_support as support
import tests.unit.state_fixtures as fx
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.unit._repo import set_keys
from tests.unit.test_catalogue_validate import SAMPLES
from vsdd.hooks import registry
from vsdd.state import artifacts as A

ROW = {row.id: row for row in registry.RULES}["artifacts"]

TAG = re.compile(r"\[(artifacts/[a-z_]+) b-")

STORY = ".factory/stories/E-9/S-9.02.md"
PRD = ".factory/specs/product/prd.md"

VALID_STORY = (
    "---\nid: \"S-9.02\"\ntitle: Ingest one\nstatus: draft\ncycle: c-1\n"
    "kind: feature\npriority: P0\ncriticality: high\ncontracts: [BC-1.00.001]\n"
    "---\n\n## Acceptance criteria\n\n### AC-1 (BC-1.00.001)\n\nIt ingests.\n"
)


def run(root, tool_input, tool="Write", agent="vsdd-factory:product-owner", extra=None):
    code, out, err = run_named(root, tool_input, tool=tool, agent=agent, extra=extra)
    return code, err


def run_named(root, tool_input, tool="Write", agent="vsdd-factory:product-owner", extra=None):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "sess_r",
        "agent_type": agent,
        "agent_id": "agent-1",
        "cwd": str(root),
        "tool_input": tool_input,
    }
    payload.update(extra or {})
    return helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(root))


def write_input(rel, content):
    return {"file_path": str(rel), "content": content}


def edit_input(rel, old, new, replace_all=None):
    call = {"file_path": str(rel), "old_string": old, "new_string": new}
    if replace_all is not None:
        call["replace_all"] = replace_all
    return call


def tags(err):
    return TAG.findall(err)


def planted(tmp_path):
    """A real project with every sample kind planted and committed."""
    root = fx.make_project(tmp_path)
    for kind, (rel, body) in SAMPLES.items():
        data = body.decode("latin-1") if isinstance(body, bytes) else body
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")
        fx.git(root / ".factory", "add", "-A", "--", rel[len(".factory/") :])
        fx.git(
            root / ".factory",
            "-c", "user.name=Factory Test",
            "-c", "user.email=factory@example.test",
            "commit", "-qm", f"factory: {rel}",
        )
    return root


# --- a1, a2, a3: ordinary writes pass ----------------------------------------


def test_r_demo(tmp_path):
    """a1: the demo-recorder's evidence writes pass."""
    root = fx.make_project(tmp_path)
    for name in ("AC-1.sh", "AC-1.txt", "report.md"):
        code, err = run(
            root,
            write_input(root / ".factory/demo/c-1/S-9.01" / name, "the transcript\n"),
            agent="vsdd-factory:demo-recorder",
        )
        assert code == 0, err
        assert tags(err) == []


def test_r_kinds(tmp_path):
    """a2: a valid new file of every kind passes."""
    root = fx.make_project(tmp_path)
    for kind, (rel, body) in SAMPLES.items():
        if isinstance(body, bytes):
            body = "png bytes\n"
        code, err = run(root, write_input(root / rel, body))
        assert code == 0, f"{kind}: {err}"
        assert tags(err) == []


def test_r_edits(tmp_path):
    """a3: Edits of a story that stay valid pass; the platform's write of the
    edited text is simulated between the calls."""
    root = fx.make_project(tmp_path)
    target = root / STORY
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(VALID_STORY, encoding="utf-8")

    code, err = run(root, edit_input(target, "It ingests.", "It really ingests."), tool="Edit")
    assert code == 0, err
    text = target.read_text(encoding="utf-8")
    target.write_text(text.replace("It ingests.", "It really ingests."), encoding="utf-8")

    code, err = run(
        root,
        edit_input(target, "## Acceptance criteria", "## Acceptance criteria\n\nExtra prose."),
        tool="Edit",
    )
    assert code == 0, err
    text = target.read_text(encoding="utf-8")
    text = text.replace("It really ingests.", "word\nword\n")
    target.write_text(
        text.replace("## Acceptance criteria", "## Acceptance criteria\n\nExtra prose."),
        encoding="utf-8",
    )

    code, err = run(root, edit_input(target, "word", "term", replace_all=True), tool="Edit")
    assert code == 0, err


def test_r_silent(tmp_path):
    """a6: a write outside the state directory, or to .factory/local, meets
    no outcome here."""
    root = fx.make_project(tmp_path)
    code, err = run(root, write_input(root / "src" / "lib.rs", "x"))
    assert code == 0 and tags(err) == []
    code, err = run(root, write_input(root / ".factory" / "local" / "x.txt", "x"))
    assert code == 0 and tags(err) == []
    # a state form of no kind is no outcome for an Edit either, which an
    # unmeasurable edit would otherwise block (promise 3.3;
    # WR-artifacts-rule-8)
    code, err = run(
        root,
        edit_input(root / ".factory" / "local" / "x.txt", "absent", "y"),
        tool="Edit",
    )
    assert code == 0 and tags(err) == []


def test_r_relaxed(tmp_path):
    """a7: advise strength delivers the block as advice and exits 0; off
    switches the rule off; a spike runner is exempt."""
    root = fx.make_project(tmp_path)
    support.frozen_states(root)
    fx.approve_spec(root)
    set_keys(root, "hooks", rules={"artifacts": {"strength": "advise"}})
    code, out, err = run_named(root, write_input(root / PRD, "x\n"))
    assert code == 0, out + err
    assert "artifact_frozen" in out + err
    set_keys(root, "hooks", rules={"artifacts": {"strength": "off"}})
    code, err = run(root, write_input(root / PRD, "x\n"))
    assert code == 0 and tags(err) == []
    code, err = run(
        root,
        write_input(root / ".factory/stories/notes.txt", "x\n"),
        agent="vsdd-factory:spike-runner",
    )
    assert code == 0 and tags(err) == []


# --- b1, b2: the unknown path and the locks ----------------------------------


def test_r_unknown(tmp_path):
    """b1: an unknown path under a territory is blocked, naming the kinds."""
    root = fx.make_project(tmp_path)
    code, err = run(root, write_input(root / ".factory/stories/notes.txt", "x\n"))
    assert code == 10, err
    assert tags(err) == ["artifacts/unknown_artifact_path"]
    assert "story" in err
    # every glob the remedy lists belongs to a real kind of the registry
    # (WR-artifacts-rule-7: a glob of no kind lists nothing the writer can
    # take)
    line = next(line for line in err.splitlines() if "Kinds here:" in line)
    listed = [
        pair.split(" ")
        for pair in line.split("Kinds here: ", 1)[1].rstrip(".").split("; ")
    ]
    assert listed, err
    for name, glob in listed:
        row = A.registry().kinds.get(name)
        assert row is not None, f"{name} is no kind: {err}"
        alternatives = [a.strip() for a in row.raw_glob.split(",")]
        assert glob in alternatives, f"{glob} is not one of {name}'s globs: {err}"


def test_r_locks(tmp_path):
    """a5, b2: the locked set, the guidance and the frozen kinds are
    refused; an unmeasurable edit on a frozen file answers the lock; every
    a5 and b2 row runs through the runner (WR-artifacts-rule-14)."""
    root = support.project_with_spec(tmp_path)
    locked_plain = (
        PRD,
        ".factory/specs/product/contracts/2.03/BC-2.03.002.md",
        ".factory/specs/architecture/decisions/ADR-002.md",
        ".factory/specs/architecture/conventions.md",
        SAMPLES["asset"][0],  # an asset of the locked set
    )
    for rel in locked_plain:
        body = (
            SAMPLES["asset"][1].decode("latin-1")
            if rel.endswith(".png")
            else "---\ntitle: x\n---\n\nx\n"
        )
        code, err = run(root, write_input(root / rel, body))
        assert code == 10, f"{rel}: {err}"
        assert tags(err) == ["artifacts/artifact_frozen"], rel
    # a5: the brief, outside the set by its class, stays writable.
    code, err = run(
        root,
        write_input(
            root / ".factory/specs/product/brief.md",
            "---\ntitle: The brief\nstatus: draft\n---\n\nthe brief\n",
        ),
    )
    assert code == 0, err
    # b2's frozen rows, each with the record's own reason.
    for rel, sentence in (
        (SAMPLES["verification-property"][0], "this property is proven"),
        (SAMPLES["story"][0], "this story is delivered"),
    ):
        code, err = run(root, write_input(root / rel, "---\ntitle: x\n---\n\nx\n"))
        assert code == 10, f"{rel}: {err}"
        assert tags(err) == ["artifacts/artifact_frozen"], rel
        assert sentence in err, err
    # Under a live amendment the set unlocks; the frozen kinds stand.
    support.amending(root)
    code, err = run(root, write_input(root / PRD, "---\ntitle: Requirements\nstatus: draft\n---\n\nx\n"))
    assert code == 0, err
    # a5: a new contract and an asset under amendment.
    contract_body = SAMPLES["contract"][1].replace("BC-2.03.001", "BC-2.03.002")
    code, err = run(
        root,
        write_input(root / ".factory/specs/product/contracts/2.03/BC-2.03.002.md", contract_body),
    )
    assert code == 0, err
    code, err = run(
        root,
        write_input(root / SAMPLES["asset"][0], SAMPLES["asset"][1].decode("latin-1")),
    )
    assert code == 0, err
    adr_ok = ".factory/specs/architecture/decisions/ADR-001.md"
    code, err = run(root, write_input(root / adr_ok, "---\nid: \"ADR-001\"\ntitle: x\n---\n\nx\n"))
    assert tags(err) == ["artifacts/artifact_frozen"], adr_ok
    # the adr remedy names the superseded id (WR-artifacts-rule-7)
    assert "supersedes names ADR-001" in err, err
    # a5: an unaccepted ADR under amendment.
    adr_two = SAMPLES["adr"][1].replace("ADR-001", "ADR-002")
    code, err = run(
        root,
        write_input(root / ".factory/specs/architecture/decisions/ADR-002.md", adr_two),
    )
    assert code == 0, err
    # a5: the guidance with no cycle open.
    support.close_cycle(root)
    code, err = run(
        root,
        write_input(root / ".factory/specs/architecture/conventions.md", "---\ntitle: x\n---\n\nx\n"),
    )
    assert code == 0, err
    # The lock is weighed before the edit: an absent old_string on a frozen
    # file answers artifact_frozen, not edit_unmeasured.
    code, err = run(
        root,
        edit_input(root / adr_ok, "absent text", "x"),
        tool="Edit",
    )
    assert code == 10, err
    assert tags(err) == ["artifacts/artifact_frozen"], err


# --- b3 to b5: the content ----------------------------------------------------


def story_with(**changes):
    lines = VALID_STORY.splitlines()
    out = []
    for line in lines:
        drop = (
            (changes.get("drop") == "priority" and line.startswith("priority:"))
            or (changes.get("drop") == "heading" and line.startswith("## Acceptance criteria"))
            or (changes.get("drop") == "contracts" and line.startswith("contracts:"))
        )
        if not drop:
            out.append(line)
    if "title" in changes:
        out = [line if not line.startswith("title:") else f"title: {changes['title']}" for line in out]
    if "status" in changes:
        out = [line if not line.startswith("status:") else f"status: {changes['status']}" for line in out]
    if "id" in changes:
        out = [line if not line.startswith("id:") else f'id: "{changes["id"]}"' for line in out]
    if "extra_key" in changes:
        out.insert(1, changes["extra_key"])
    if "contracts" in changes:
        out = [line if not line.startswith("contracts:") else f"contracts: [{changes['contracts']}]" for line in out]
    if "criteria" in changes:
        body = "\n".join(out)
        body = body.replace("### AC-1 (BC-1.00.001)", f"### AC-1 ({changes['criteria']})")
        out = body.splitlines()
    if "body" in changes:
        out.append(changes["body"])
    text = "\n".join(out) + "\n"
    if changes.get("no_frontmatter"):
        text = "Just a body, no frontmatter.\n"
    return text


def _story_cases():
    # The nested-map and long-line cases are built from allowed keys, so the
    # flat-frontmatter rule is what refuses them (SL1-17; the message is
    # asserted in test_r_content). An unknown key would be refused either
    # way and would prove nothing (WR-artifacts-rule-6).
    return {
        "no frontmatter": (story_with(no_frontmatter=True), "frontmatter_invalid"),
        "unknown key": (story_with(extra_key="wat: 1"), "frontmatter_invalid"),
        "missing priority": (story_with(drop="priority"), "frontmatter_invalid"),
        "status approved": (story_with(status="approved"), "frontmatter_invalid"),
        "nested map": (story_with(extra_key="notes:\n  deep: 1"), "frontmatter_invalid"),
        "long line": (story_with(title="x" * 194), "frontmatter_invalid"),
        "id mismatch": (story_with(id="S-9.99"), "id_mismatch"),
        "heading missing": (story_with(drop="heading"), "heading_missing"),
        "malformed reference": (story_with(contracts="BC-1"), "reference_malformed"),
        "criterion contract": (story_with(criteria="x"), "criterion_contract"),
        "forbidden pattern": (story_with(body="See src/a.py:12 for it."), "forbidden_pattern"),
        "ragged table": (
            story_with(body="| a | b |\n| --- |\n| c |\n| d | e |\n"),
            "table_malformed",
        ),
    }


def test_r_content(tmp_path):
    """b3, b5: one case per code, the reason's own message carried."""
    root = fx.make_project(tmp_path)
    for name, (text, expected) in _story_cases().items():
        code, err = run(root, write_input(root / STORY, text))
        assert code == 10, f"{name}: {err}"
        assert f"artifacts/{expected}" in tags(err), f"{name}: {err}"
    # the two flat-frontmatter cases of SL1-17 carry the flat rule's own
    # message, not an unknown-key's (WR-artifacts-rule-6)
    _, err = run(root, write_input(root / STORY, story_with(extra_key="notes:\n  deep: 1")))
    assert "not a flat key" in err, err
    _, err = run(root, write_input(root / STORY, story_with(title="x" * 194)))
    assert "201 characters" in err and "at most 200" in err, err
    # the wrong directory: the id derives E-9
    code, err = run(
        root, write_input(root / ".factory/stories/E-8/S-9.02.md", story_with())
    )
    assert code == 10 and tags(err) == ["artifacts/id_mismatch"], err


def test_r_edits_bad(tmp_path):
    """b6: an Edit that removes a required heading is blocked."""
    root = fx.make_project(tmp_path)
    target = root / STORY
    (root / STORY).parent.mkdir(parents=True, exist_ok=True)
    target.write_text(VALID_STORY, encoding="utf-8")
    code, err = run(
        root,
        edit_input(target, "## Acceptance criteria\n\n### AC-1 (BC-1.00.001)", "### AC-1 (BC-1.00.001)"),
        tool="Edit",
    )
    assert code == 10, err
    assert tags(err) == ["artifacts/heading_missing"], err


def test_r_taken(tmp_path):
    """b4: an item heading a neighbour defines, one twice in the text, a
    free one, the next free id, and an unreadable neighbour."""
    root = fx.make_project(tmp_path)
    first = ".factory/specs/product/domain/capabilities.md"
    second = ".factory/specs/product/domain/other-capabilities.md"
    (root / first).parent.mkdir(parents=True, exist_ok=True)
    (root / first).write_text("---\ntitle: Capabilities\n---\n\n## CAP-001: Ingestion\n", encoding="utf-8")
    text = "---\ntitle: More\n---\n\n## CAP-001: Again\n"
    code, err = run(root, write_input(root / second, text))
    assert code == 10 and tags(err) == ["artifacts/id_mismatch"], err
    assert "CAP-001" in err and "capabilities.md" in err
    # the remedy names the next free id (WR-artifacts-rule-7)
    assert "the next free id is CAP-002" in err, err
    # twice in the text
    code, err = run(
        root,
        write_input(root / second, "---\ntitle: More\n---\n\n## CAP-002: A\n\n## CAP-002: B\n"),
    )
    assert code == 10 and tags(err) == ["artifacts/id_mismatch"], err
    # a free id passes
    code, err = run(
        root,
        write_input(root / second, "---\ntitle: More\n---\n\n## CAP-002: Next\n"),
    )
    assert code == 0, err
    # a neighbour that cannot be read or decoded is one unreadable problem
    # (5.1, WR-artifacts-rule-7)
    (root / first).write_bytes(b"\xff\xfe not utf-8\n")
    code, err = run(
        root,
        write_input(root / second, "---\ntitle: More\n---\n\n## CAP-003: Third\n"),
    )
    assert code == 10 and "artifacts/unreadable" in tags(err), err
    assert "capabilities.md" in err, err


def test_r_sizes(tmp_path, monkeypatch):
    """a4, D8: a write that keeps or shrinks an over-cap file passes."""
    root = fx.make_project(tmp_path)
    demo_row = A.registry().kinds["demo-evidence"]
    saved = demo_row.max_bytes
    demo_row.max_bytes = 20
    try:
        evidence = root / ".factory/demo/c-1/S-9.01/AC-1.txt"
        code, err = run(
            root, write_input(evidence, "x" * 20), agent="vsdd-factory:demo-recorder"
        )
        assert code == 0, err
        code, err = run(
            root, write_input(evidence, "x" * 21), agent="vsdd-factory:demo-recorder"
        )
        assert code == 10 and tags(err) == ["artifacts/size_cap"], err
        # D8: the file at 30 bytes: a write that keeps it at 30 or shrinks it
        # passes; one that grows it past the cap is refused.
        target = evidence
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("y" * 30, encoding="utf-8")
        code, err = run(
            root, edit_input(target, "yyyyy", "zzzz", replace_all=True), tool="Edit"
        )
        assert code == 0, err  # 24 bytes: smaller
        target.write_text("y" * 30, encoding="utf-8")
        code, err = run(
            root, edit_input(target, "yy", "zzz", replace_all=True), tool="Edit"
        )
        assert code == 10 and tags(err) == ["artifacts/size_cap"], err  # 45: grows
        target.write_text("y" * 19, encoding="utf-8")
        code, err = run(root, edit_input(target, "y" * 19, "z" * 20), tool="Edit")
        assert code == 0, err  # old 19, new 20: at the cap, and not larger
        target.write_text("y" * 19, encoding="utf-8")
        code, err = run(root, edit_input(target, "y" * 19, "z" * 21), tool="Edit")
        assert code == 10 and tags(err) == ["artifacts/size_cap"], err
    finally:
        demo_row.max_bytes = saved


# --- b7, remedies, forms -------------------------------------------------------


def test_r_unmeasured(tmp_path):
    """b7: an Edit the model cannot compute is blocked edit_unmeasured."""
    root = fx.make_project(tmp_path)
    target = root / STORY
    (root / STORY).parent.mkdir(parents=True, exist_ok=True)
    target.write_text(VALID_STORY, encoding="utf-8")
    for call in (
        edit_input(target, "absent", "x"),
        edit_input(target, "", "x"),
        edit_input(target, "story", "x"),  # twice in the text
        edit_input(root / ".factory/stories/E-9/S-9.03.md", "a", "b"),
    ):
        code, err = run(root, call, tool="Edit")
        assert code == 10, err
        assert tags(err) == ["artifacts/edit_unmeasured"], call
        assert "cannot be worked out" in err
    # D3's dot segments: judged where the call lands, the same file.
    dotted = str(root / ".factory/stories/E-9/../E-9/S-9.02.md")
    code, err = run(root, edit_input(dotted, "It ingests.", "It really ingests."), tool="Edit")
    assert code == 0, err


@pytest.mark.parametrize(
    "first, fixed",
    [
        ("unknown", ".factory/stories/notes.txt"),
        ("frontmatter", STORY),
        ("unmeasured", STORY),
        ("taken", STORY),
        ("heading", STORY),
    ],
)
def test_r_remedy(tmp_path, first, fixed):
    """3.3: the write each fix names, made by the refused caller, passes."""
    root = fx.make_project(tmp_path)
    target = root / STORY
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(VALID_STORY, encoding="utf-8")
    if first == "unknown":
        code, err = run(root, write_input(root / ".factory/stories/notes.txt", "x\n"))
        fixed_call = write_input(root / STORY, VALID_STORY)
    elif first == "frontmatter":
        code, err = run(root, write_input(target, story_with(drop="priority")))
        fixed_call = write_input(target, VALID_STORY)
    elif first == "unmeasured":
        code, err = run(root, edit_input(target, "absent", "x"), tool="Edit")
        fixed_call = write_input(target, VALID_STORY)
    elif first == "taken":
        (root / ".factory/specs/product/domain").mkdir(parents=True, exist_ok=True)
        (root / ".factory/specs/product/domain/capabilities.md").write_text(
            "---\ntitle: C\n---\n\n## CAP-001: Ingestion\n", encoding="utf-8"
        )
        code, err = run(
            root,
            write_input(
                root / ".factory/specs/product/domain/other.md",
                "---\ntitle: C\n---\n\n## CAP-001: Again\n",
            ),
        )
        fixed_call = write_input(
            root / ".factory/specs/product/domain/other.md",
            "---\ntitle: C\n---\n\n## CAP-002: Again\n",
        )
    else:
        code, err = run(root, write_input(target, story_with(drop="heading")))
        fixed_call = write_input(target, VALID_STORY)
    assert code == 10, err
    code, err = run(root, fixed_call)
    assert code == 0, f"{first}: {err}"


def test_r_forms(tmp_path):
    """A link inside the state directory to the prd is judged where it
    lands; an alias of the root as well; the prd itself a link out of the
    state directory, too."""
    root = fx.make_project(tmp_path)
    support.frozen_states(root)
    fx.approve_spec(root)
    link = root / ".factory/demo/linked.md"
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(root / ".factory/specs/product/prd.md")
    code, err = run(root, write_input(link, "---\ntitle: x\n---\n\nx\n"))
    assert code == 10, err
    # the literal form's demo path is an unknown kind; the destination's
    # lock is met where the file lands
    assert "artifacts/artifact_frozen" in tags(err), err
    # the root through an alias: the same judgements, where the file lands
    alias = tmp_path / "alias"
    alias.symlink_to(root)
    code, err = run(
        alias, write_input(alias / STORY, VALID_STORY), agent="vsdd-factory:story-writer"
    )
    assert code == 0, err
    # a link outside the state directory to the locked prd: the write is
    # judged where it lands, the physical form of the call (D3's literal
    # form, WR-artifacts-rule-7; the break judges ctx.target only)
    out_link = root / "prd-link.md"
    out_link.symlink_to(root / ".factory/specs/product/prd.md")
    code, err = run(root, write_input(out_link, "garbage\n"))
    assert code == 10, err
    assert "artifacts/artifact_frozen" in tags(err), err
    # a locked write through the alias: the same judgement
    code, err = run(alias, write_input(alias / PRD, "garbage\n"))
    assert code == 10, err
    assert "artifacts/artifact_frozen" in tags(err), err
    # the prd itself a link to a file outside the state directory: the
    # write is judged on the form the call names, the literal path inside
    # .factory, not on the physical target, which the break judges (D3's
    # literal form, WR-artifacts-rule-7)
    outside = root / "elsewhere-prd.md"
    outside.write_text("---\ntitle: x\n---\n\nx\n", encoding="utf-8")
    prd_path = root / PRD
    prd_path.unlink(missing_ok=True)
    prd_path.symlink_to(outside)
    code, err = run(root, write_input(prd_path, "garbage\n"))
    assert code == 10, err
    assert "artifacts/artifact_frozen" in tags(err), err


def test_r_unplaced_stem(tmp_path):
    """A stem no record can carry is a fault of the file's name against its
    kind: id_mismatch, not the environment answer (WR-artifacts-rule-15)."""
    root = fx.make_project(tmp_path)
    code, err = run(
        root,
        write_input(root / ".factory/stories/E-9/S-9.0*.md", "garbage\n"),
        agent="vsdd-factory:story-writer",
    )
    assert code == 10, err
    assert tags(err) == ["artifacts/id_mismatch"], err


def test_r_unplaced_form(tmp_path, monkeypatch):
    """A state form the project cannot place is refused lock_unreadable,
    never skipped silently (5.1; WR-artifacts-rule-9)."""
    from vsdd.hooks import paths as hook_paths

    root = fx.make_project(tmp_path)
    form = hook_paths.Form(
        tmp_path / "elsewhere" / ".factory" / "specs" / "prd.md",
        ("spec-product",),
        "state",
    )

    def alien(literal, project, **kwargs):
        return (form,)

    monkeypatch.setattr(hook_paths, "forms_of", alien)
    # a call whose path mentions .factory, so the rule runs and meets the
    # alien form
    code, err = run(root, write_input(root / ".factory" / "local" / "x.txt", "x"))
    assert code == 10, err
    assert tags(err) == ["artifacts/lock_unreadable"], err


# --- 5.1: the unexpected inputs -------------------------------------------------


def test_r_registry(tmp_path, monkeypatch):
    """A registry that does not load is the rule's crash: rule_error."""
    from vsdd.state.artifacts import RegistryError

    root = fx.make_project(tmp_path)
    def boom():
        raise RegistryError("the row is broken")
    monkeypatch.setattr(A, "registry", boom)
    code, err = run(root, write_input(root / STORY, VALID_STORY))
    assert code == 10, err
    assert tags(err) == ["artifacts/rule_error"], err


def test_r_policy(tmp_path, monkeypatch):
    """A policy table that does not load: policy_invalid."""
    from vsdd.hooks import paths
    from vsdd.hooks.policy import PolicyInvalid

    root = fx.make_project(tmp_path)
    def boom():
        raise PolicyInvalid("no table")
    monkeypatch.setattr(paths, "tables", boom)
    code, err = run(root, write_input(root / STORY, VALID_STORY))
    assert code == 10, err
    assert tags(err) == ["artifacts/policy_invalid"], err


def test_r_config(tmp_path):
    """5.1: an invalid factory.toml takes the defaults; a raised cap it
    would have carried does not apply."""
    root = fx.make_project(tmp_path)
    demo_row = A.registry().kinds["demo-evidence"]
    saved = demo_row.max_bytes
    demo_row.max_bytes = 20
    try:
        set_keys(root, "caps", **{"demo-evidence": 1000000})
        code, err = run(
            root,
            write_input(root / ".factory/demo/c-1/S-9.01/AC-1.txt", "x" * 21),
            agent="vsdd-factory:demo-recorder",
        )
        assert code == 0, err
        (root / ".factory/factory.toml").write_text("schema = 1\n[caps\nbroken\n", encoding="utf-8")
        code, err = run(
            root,
            write_input(root / ".factory/demo/c-1/S-9.01/AC-1.txt", "x" * 21),
            agent="vsdd-factory:demo-recorder",
        )
        assert code == 10 and tags(err) == ["artifacts/size_cap"], err
    finally:
        demo_row.max_bytes = saved


def test_r_corrupt(tmp_path):
    """5.1: a corrupt record is lock_unreadable, naming the path."""
    root = fx.make_project(tmp_path)
    support.frozen_states(root)
    fx.approve_spec(root)
    decision = root / ".factory/cycles/product-1/decisions/spec.json"
    decision.write_text("{ not json", encoding="utf-8")
    code, err = run(root, write_input(root / PRD, "---\ntitle: x\n---\n\nx\n"))
    assert code == 10, err
    assert tags(err) == ["artifacts/lock_unreadable"], err
    assert "spec.json" in err


def test_r_names(tmp_path):
    """5.1: a name with a space and an accent, judged by its form."""
    root = fx.make_project(tmp_path)
    code, err = run(
        root,
        write_input(root / ".factory/demo/c-1/my démo/AC-1.txt", "the transcript\n"),
        agent="vsdd-factory:demo-recorder",
    )
    assert code == 0, err
    for marker in ("*", "["):
        code, err = run(
            root,
            write_input(root / f".factory/demo/c-1/mark {marker}/AC-1.txt", "t\n"),
            agent="vsdd-factory:demo-recorder",
        )
        assert code == 0, f"{marker}: {err}"
    # a spelling of .factory in another case is the same directory on a
    # folding filesystem: the locked prd behind it is judged (plan 5.1's
    # last row; the break is the early exit's exact comparison,
    # WR-artifacts-rule-4)
    from vsdd.hooks import paths as hook_paths

    if hook_paths._folds(root):
        locked = support.project_with_spec(tmp_path / "cased")
        for base in (".FACTORY", ".Factory"):
            code, err = run(
                locked,
                write_input(locked / base / "specs/product/prd.md", "garbage\n"),
            )
            assert code == 10, f"{base}: {err}"
            assert "artifacts/artifact_frozen" in tags(err), f"{base}: {err}"


def test_r_five(tmp_path):
    """Seven problems give five blocks and "(and 2 more"."""
    root = fx.make_project(tmp_path)
    text = story_with(
        extra_key="wat: 1",
        status="approved",
        body="\n".join(
            [
                "### AC-1 (x)",
                "| a | b |",
                "| c |",
                "x" * 201,
            ]
        ),
    )
    text = text.replace("priority: P0\n", "").replace("## Acceptance criteria\n", "")
    code, err = run(root, write_input(root / STORY, text))
    assert code == 10, err
    blocks = TAG.findall(err)
    assert len(blocks) == 5, err
    assert "(and 2 more)" in err, err


def test_r_warning(tmp_path, monkeypatch):
    """An unknown path under a warning policy advises, and exits 0."""
    root = fx.make_project(tmp_path)
    registry_ = A.registry()
    registry_.unknown_policy = "warn"
    try:
        code, out, err = run_named(root, write_input(root / ".factory/stories/notes.txt", "x\n"))
        assert code == 0, out + err
        assert "unknown_artifact_path" in out + err
    finally:
        registry_.unknown_policy = "block"


def test_r_selftest(tmp_path):
    """The gate's own selftest case blocks as the rule through the real
    launcher (3.6), and the launch case's gitdir typo is its break: a
    pointer to a gitdir the case never creates blocks write-scopes'
    state_unmounted ahead of this rule (WR-artifacts-rule-1)."""
    from vsdd.cli import cmd_hooks

    launch, _plugin = helpers.launch_copy(tmp_path / "copy")
    environ = dict(os.environ)
    environ.pop("PYTHONPATH", None)
    cases, import_error = cmd_hooks._cases_of(ROW)
    assert not import_error, import_error
    status, detail = cmd_hooks._run_case(launch, cases[0], environ)
    assert status == "blocked", f"{status}: {detail}"

    broken = _dataclass_replace(cases[0], files=dict(cases[0].files, **{".factory/.git": "gitdir: {root}/statemachine\n"}))
    status, detail = cmd_hooks._run_case(launch, broken, environ)
    assert status == "wrong_block", f"{status}: {detail}"
    assert "write-scopes/state_unmounted" in detail, detail
