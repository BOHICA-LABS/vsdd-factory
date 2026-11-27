"""The registry cells and the library of the catalogue unit
(plans/widen/wave-1/catalogue.md 3.1, 3.2; tests 1 to 9 and 40).

A test named ``test_n<#>_`` proves the row numbered ``#`` in the plan's
section 7. Breaks are applied to a scratch copy of the tree; each test here
fails on its break by asserting the behaviour the break removes.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from vsdd.policy import load as load_policy
from vsdd.state import artifacts

IDENTIFIED = (
    # (kind, an example id, the id regex, the mint)
    ("contract", "BC-2.03.007"),
    ("story", "S-7.03"),
    ("subsystem", "SS-03"),
    ("adr", "ADR-003"),
    ("verification-property", "VP-003"),
    ("screen", "SCR-003"),
    ("flow", "FLOW-003"),
    ("epic", "E-7"),
    ("holdout-scenario", "HS-003"),
    ("idea", "ID-003"),
    ("spike-ledger-entry", "SP-003"),
    ("change-request", "CR-003"),
)


def test_n1_the_twelve_id_rows_and_their_mints():
    registry_ = artifacts.registry()
    for kind, example in IDENTIFIED:
        row = registry_.kinds[kind]
        assert row.id_re is not None, f"{kind} has no id cell"
        assert row.id_re.fullmatch(example), f"{kind}: {example} does not match its id cell"
        assert row.mint, f"{kind} has no mint cell"
        rendered = _render(row.mint, example)
        assert row.id_re.fullmatch(rendered), f"{kind}: mint {row.mint} renders {rendered!r}"


def _render(mint: str, example: str) -> str:
    """The mint rendered for the example's group and a free number."""
    kind = next(k for k, e in IDENTIFIED if e == example)
    group_re = artifacts.registry().kinds[kind].group_re
    group = ""
    if group_re:
        match = artifacts.registry().kinds[kind].id_re.fullmatch(example)
        source = artifacts._mint_source(mint, group_re)
        group = re.compile(source).fullmatch(example).group("g")
    return artifacts._render_mint(mint, group, 1)


def test_n4_criteria_ties_story_unit_acs():
    from vsdd.state import story_unit

    bodies = [
        "### AC-1 (BC-2.03.001)\nThe system ingests.\n",
        "### AC-2 (BC-2.03.001, BC-2.03.002)\nBoth contracts hold.\n",
        "### AC-3\nNo contract named.\n",
        "## Context\n\n### AC-4 (BC-2.03.001)\nUnder a heading.\n",
        "```text\n### AC-5 (BC-2.03.001)\n```\n\n### AC-6 (BC-2.03.002)\nOutside the fence.\n",
        "Prose first.\n\n### AC-7 (BC-2.03.001)\nLast one.\n",
    ]
    for body in bodies:
        assert [ac for ac, _idents in artifacts.criteria(body)] == story_unit.acs(body), body
        for ac, idents in artifacts.criteria(body):
            line = next(
                line for line in body.splitlines() if line.strip().startswith(f"### {ac}")
            )
            for ident in idents:
                assert ident in line, (body, ident)


def test_n5_the_constants_equal_their_rows():
    items = artifacts.registry().items
    assert (
        items["capability"].raw_pattern == artifacts._CONSTANT_REF_PATTERNS["capability"]
    )
    for target, example in ("subsystem", "SS-03"), ("screen", "SCR-003"):
        constant = artifacts._CONSTANT_REF_PATTERNS[target]
        row = artifacts.registry().kinds[target]
        assert re.fullmatch(constant, example) and row.id_re.fullmatch(example)
        assert row.expected_rel(example) is not None
    # open-ended (a widening finding): the mint's width is a minimum, so
    # SS-100, CAP-1000 and SCR-1000 are identifiers their patterns accept
    for target, wide in ("subsystem", "SS-100"), ("screen", "SCR-1000"):
        row = artifacts.registry().kinds[target]
        constant = artifacts._CONSTANT_REF_PATTERNS[target]
        assert row.id_re.fullmatch(wide) and re.fullmatch(constant, wide), target
        assert artifacts.path_for(wide) is not None
    wide_capability = items["capability"]
    assert wide_capability.pattern.fullmatch("CAP-1000")
    assert re.fullmatch(artifacts._CONSTANT_REF_PATTERNS["capability"], "CAP-1000")


def test_n6_four_bad_cells_raise_registryerror():
    good = dict(load_policy("artifacts")["subsystem"])
    bad_mint = dict(good, mint="SS-<n>")  # renders no id: no {n} placeholder
    with pytest.raises(artifacts.RegistryError):
        artifacts._compile_kind("subsystem", bad_mint)
    bad_format = dict(good, format="yaml")
    with pytest.raises(artifacts.RegistryError):
        artifacts._compile_kind("subsystem", bad_format)
    bad_files = dict(load_policy("artifacts")["deferred-item"], max_files=0)
    with pytest.raises(artifacts.RegistryError):
        artifacts._compile_kind("deferred-item", bad_files)
    with pytest.raises(artifacts.RegistryError):
        artifacts._compile_item({"id": "risk"})  # no pattern, no in, no mint


def test_n7_expected_rel_round_trips_by_path():
    cases = {
        "subsystem": "SS-03",
        "epic": "E-7",
        "contract": "BC-2.03.007",
        "adr": "ADR-003",
        "holdout-scenario": "HS-014",
    }
    for kind, ident in cases.items():
        expected = artifacts.registry().kinds[kind].expected_rel(ident)
        assert expected is not None
        assert expected == artifacts.path_for(ident)[1], (kind, ident)
        assert artifacts.kind_of(expected) == kind, (kind, expected)
        assert "//" not in expected, (kind, expected)  # an empty dir adds no segment
        assert not expected.endswith("/"), (kind, expected)
    # Kind.id_of is the one reader of an id from a path (a widening finding):
    # the epic's directory, the stem for a kind with no id cell — never the
    # frontmatter's id and never the directory for a stem kind
    id_cases = {
        "epic": (".factory/stories/E-7/epic.md", "E-7"),
        "brief": (".factory/specs/product/brief.md", "brief"),
        "toolchain": (".factory/specs/architecture/toolchain.toml", "toolchain"),
        "ux-overview": (".factory/specs/ux/overview.md", "overview"),
    }
    for kind, (rel, ident) in id_cases.items():
        assert artifacts.registry().kinds[kind].id_of(rel) == ident, (kind, rel)


def test_n8_next_id_cases(tmp_path):
    root = _tree(tmp_path, "adr")
    assert artifacts.next_id(root, "adr") == "ADR-001"
    _plant(root, ".factory/specs/architecture/decisions/ADR-001.md")
    _plant(root, ".factory/specs/architecture/decisions/ADR-002.md")
    assert artifacts.next_id(root, "adr") == "ADR-003"
    _plant(root, ".factory/specs/architecture/decisions/ADR-005.md")
    assert artifacts.next_id(root, "adr") == "ADR-006"

    sp = _tree(tmp_path, "spike")
    _plant(sp, ".factory/spikes/SP-999.md")
    next_sp = artifacts.next_id(sp, "spike-ledger-entry")
    assert next_sp == "SP-1000"
    assert artifacts.registry().kinds["spike-ledger-entry"].id_re.fullmatch(next_sp)

    with pytest.raises(artifacts.ArtifactError):
        artifacts.next_id(_tree(tmp_path, "bc"), "contract")  # needs its group
    with pytest.raises(artifacts.ArtifactError):
        artifacts.next_id(root, "adr", "2.03")  # takes no group
    assert artifacts.next_id(root, "adr") == "ADR-006"  # another kind: unaffected
    # another GROUP's numbers do not enter the group's count (a widening
    # finding: the highest number won whatever group it came from)
    bc = _tree(tmp_path, "bc-groups")
    _plant(bc, ".factory/specs/product/contracts/2.04/BC-2.04.005.md")
    assert artifacts.next_id(bc, "contract", "2.03") == "BC-2.03.001"
    _plant(bc, ".factory/specs/product/contracts/2.03/BC-2.03.004.md")
    assert artifacts.next_id(bc, "contract", "2.03") == "BC-2.03.005"

    story_root = _tree(tmp_path, "story", retire=True)
    assert artifacts.next_id(story_root, "story", "7") == "S-7.02"  # a retired file counts

    domain = tmp_path / "items"
    domain.mkdir()
    (domain / ".factory").mkdir()
    spec = domain / ".factory/specs/product/domain/capabilities.md"
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_text("---\ntitle: Domain\n---\n\n## CAP-001: Ingestion\n", encoding="utf-8")
    assert artifacts.next_id(domain, "capability") == "CAP-002"
    # the sequence is open-ended: CAP-999 mints CAP-1000 (a widening finding)
    (domain / ".factory/specs/product/domain/others.md").write_text(
        "---\ntitle: Others\n---\n\n## CAP-999: Later\n", encoding="utf-8"
    )
    assert artifacts.next_id(domain, "capability") == "CAP-1000"

    # an undecodable file of the item's kind is an error, never a silent
    # skip that would mint a number a heading already holds (a widening
    # finding)
    broken = tmp_path / "broken-domain"
    spec = broken / ".factory/specs/product/domain/capabilities.md"
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_bytes(b"---\ntitle: Domain\n---\n\n## CAP-001: \xff\xfe junk\n")
    with pytest.raises(artifacts.ArtifactError):
        artifacts.next_id(broken, "capability")


def test_n9_kind_of_an_outside_path_is_none():
    assert artifacts.kind_of(".factory/research/inputs/x/2026-11-25.json") is None
    assert artifacts.check_text(
        ".factory/research/inputs/x/2026-11-25.json",
        "{}",
        config=type("C", (), {"data": {}})(),
    ) == []


def test_n40_built_text_behaviour_held(tmp_path):
    root = tmp_path / "proj"
    (root / ".factory/demo").mkdir(parents=True)
    binary = root / ".factory/demo/report.md"
    binary.write_bytes(b"---\ntitle: caf\xe9\n---\n\nNo UTF-8 here: \xe9\n")
    config = type("C", (), {"data": {}})()
    problems = artifacts.check_paths(root, config=config)
    assert any(p.code == "unreadable" and p.rel.endswith("report.md") for p in problems)
    text = binary.read_bytes().decode("latin-1")  # not utf-8: still reported
    assert text  # the file is readable as bytes; as an artifact it is unreadable
    stray = root / ".factory/demo/misc"
    stray.mkdir()
    (stray / "stray.txt").write_text("x", encoding="utf-8")
    problems = artifacts.check_paths(root, config=config)
    assert any(p.code == "unknown_artifact_path" for p in problems)


# ---------------------------------------------------------------- helpers ---


def _tree(tmp_path: Path, name: str, retire: bool = False) -> Path:
    root = tmp_path / name
    root.mkdir(parents=True, exist_ok=True)
    (root / ".factory").mkdir(exist_ok=True)
    if retire:
        story = root / ".factory/stories/E-7/S-7.01.md"
        story.parent.mkdir(parents=True, exist_ok=True)
        front = "---\nid: \"S-7.01\"\ntitle: Gone\nstatus: dropped\ncycle: c1\nkind: chore\npriority: P2\ncriticality: low\ncontracts: []\n---\n\n## Acceptance criteria\n\nNothing.\n"
        story.write_text(front, encoding="utf-8")
    return root


def _plant(root: Path, rel: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    ident = path.stem
    kind = artifacts.kind_of(rel)
    front = {
        "adr": "status: proposed",
        "spike-ledger-entry": "question: q",
    }.get(kind, "status: active")
    # a spike's row has no title key; a plant it would refuse names it wrong
    # (a widening finding)
    named = "" if kind == "spike-ledger-entry" else f"title: {ident}\n"
    body = f"---\nid: \"{ident}\"\n{named}{front}\n---\n\nOne line.\n"
    path.write_text(body, encoding="utf-8")
