"""ORCH-124: a level-2 heading of an item file that reads as an identifier
yet fits no item pattern of its kind is an ``id_mismatch`` — at the write, in
``vsdd validate`` and in the gates — so a domain of headings the registry
cannot read is no longer silently valid. The headings of rehearsal G-R2's
two ``spec`` runs are the fixtures, as this file's own text (the titles are
made up here); the ruling's reading of "reads as an identifier" is pinned
beside them: one word that ends in a hyphen followed by digits and dots, in
any case; ``OAuth2``, ``IPv6``, a heading with no colon or several words
before it stay prose; and the two sections that hold no item — the glossary
(the ``[domain-spec]`` row's lifecycle sentence) and the interfaces
supplement (requirements.md's step) — are not read. The import takes an old
file of the same shape as it takes a missing heading: converted, listed
``nonconforming``, never dropped."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from tests.unit._repo import make_project
from vsdd.cli import dispatch
from vsdd.config import loads
from vsdd.state import artifacts

#: The rehearsal's first run: the six domain files, 31 headings, none of
#: which carries three digits (``cap-1`` .. ``risk-5``).
DOMAIN_RUN = {
    "capabilities.md": [f"cap-{n}" for n in range(1, 7)],
    "entities.md": [f"ent-{n}" for n in range(1, 8)],
    "invariants.md": [f"inv-{n}" for n in range(1, 6)],
    "edge-cases.md": [f"edge-{n}" for n in range(1, 5)],
    "assumptions.md": [f"asm-{n}" for n in range(1, 5)],
    "risks.md": [f"risk-{n}" for n in range(1, 6)],
}

#: The rehearsal's second run: the three supplements.
SUPPLEMENT_RUN = {
    "nfr.md": [f"NFR-{n}" for n in range(1, 5)],
    "errors.md": [f"ERR-{n}" for n in range(1, 6)],
    "interfaces.md": [f"IF-{n}" for n in range(1, 6)],
}

#: The forms the message names, from the registry's mints, in the
#: registry's order (measured against the shipped table, 2026-12-02).
DOMAIN_FORMS = "CAP-001, ENT-001, DI-001, EVT-001, DEC-001, ASM-001, R-001, FM-001"
SUPPLEMENT_FORMS = "NFR-001, E-<AREA>-001"

#: The minted spell of the six domain sections (the ninth, glossary.md,
#: holds terms, not items).
MINTED_DOMAIN = {
    "capabilities.md": [f"CAP-{n:03d}" for n in range(1, 7)],
    "entities.md": [f"ENT-{n:03d}" for n in range(1, 8)],
    "invariants.md": [f"DI-{n:03d}" for n in range(1, 6)],
    "edge-cases.md": [f"DEC-{n:03d}" for n in range(1, 5)],
    "assumptions.md": [f"ASM-{n:03d}" for n in range(1, 5)],
    "risks.md": [f"R-{n:03d}" for n in range(1, 6)],
    "failure-modes.md": [f"FM-{n:03d}" for n in range(1, 4)],
}

REL = ".factory/specs/product/{}"
CONFIG = loads("schema = 1\n")

PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory"


def text_of(headings, title):
    body = "\n".join(f"## {ident}: {title} {n}" for n, ident in enumerate(headings, start=1))
    return f"---\ntitle: {title}\n---\n\n{body}\n"


def write_files(root, directory, sections):
    written = {}
    for name, headings in sections.items():
        rel = REL.format(f"{directory}/{name}")
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text_of(headings, Path(name).stem), encoding="utf-8")
        written[rel] = path
    return written


def id_mismatches(problems):
    return [p for p in problems if p.code == "id_mismatch"]


def test_rehearsal_domain_files_are_refused_with_the_forms(tmp_path):
    root = make_project(tmp_path / "d")
    written = write_files(root, "domain", DOMAIN_RUN)
    for rel, path in written.items():
        problems = artifacts.check_text(rel, path.read_text(encoding="utf-8"), config=CONFIG)
        faults = id_mismatches(problems)
        assert faults, (rel, [p.code for p in problems])
        assert all(p.severity == "error" for p in faults)
        message = " ".join(p.message for p in faults)
        assert f"'{DOMAIN_RUN[Path(rel).name][0]}'" in message, (rel, message)
        assert "is no item identifier of a domain-spec file" in message
        for form in DOMAIN_FORMS.split(", "):
            assert form in message, (rel, message)


def test_rehearsal_supplements_but_interfaces_are_refused(tmp_path):
    root = make_project(tmp_path / "s")
    written = write_files(root, "supplements", SUPPLEMENT_RUN)
    for name in ("nfr.md", "errors.md"):
        rel = REL.format(f"supplements/{name}")
        problems = artifacts.check_text(rel, written[rel].read_text(encoding="utf-8"), config=CONFIG)
        faults = id_mismatches(problems)
        assert faults, (rel, [p.code for p in problems])
        message = " ".join(p.message for p in faults)
        assert "is no item identifier of a supplement file" in message
        for form in SUPPLEMENT_FORMS.split(", "):
            assert form in message, (rel, message)
    # The interfaces supplement holds no item (requirements.md's step): the
    # same `IF-1` headings are prose there, and a glossary's `UTF-8` too.
    interfaces = REL.format("supplements/interfaces.md")
    problems = artifacts.check_text(
        interfaces, written[interfaces].read_text(encoding="utf-8"), config=CONFIG
    )
    assert id_mismatches(problems) == []
    glossary = root / REL.format("domain/glossary.md")
    glossary.parent.mkdir(parents=True, exist_ok=True)
    glossary.write_text(
        "---\ntitle: glossary\n---\n\n## UTF-8: Eight bits\n\nThe encoding.\n",
        encoding="utf-8",
    )
    problems = artifacts.check_text(
        REL.format("domain/glossary.md"), glossary.read_text(encoding="utf-8"), config=CONFIG
    )
    assert id_mismatches(problems) == []


def test_minted_files_pass_and_define_every_heading(tmp_path):
    root = make_project(tmp_path / "m")
    written = write_files(root, "domain", MINTED_DOMAIN)
    for rel, path in written.items():
        text = path.read_text(encoding="utf-8")
        assert artifacts.check_text(rel, text, config=CONFIG) == [], rel
        defined = {ident for ident, _title in artifacts.defined_items(text, "domain-spec")}
        assert defined == set(MINTED_DOMAIN[Path(rel).name]), rel


@pytest.mark.parametrize(
    "heading", ["## Overview", "## OAuth2: tokens", "## IPv6: addresses",
                "## Version two: shipped", "## to-do: later"]
)
def test_prose_headings_stay_prose(tmp_path, heading):
    root = make_project(tmp_path / "p")
    rel = REL.format("domain/capabilities.md")
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\ntitle: c\n---\n\n{heading}\n\nSome words.\n", encoding="utf-8")
    problems = artifacts.check_text(rel, path.read_text(encoding="utf-8"), config=CONFIG)
    assert id_mismatches(problems) == []


def test_a_kind_that_holds_no_item_judges_no_heading_against_items(tmp_path):
    """The kind guard of the check: a kind no [[item]] row points at (a prd)
    judges its headings against no item pattern, so identifier-looking
    headings there — `R-1`, `SS-1`, which fit no pattern's three digits —
    stay prose."""
    root = make_project(tmp_path / "k")
    rel = REL.format("prd.md")
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "---\ntitle: prd\n---\n\n## R-1: Release one\n\nShip it.\n\n"
        "## SS-1: Core\n\nThe core.\n",
        encoding="utf-8",
    )
    problems = artifacts.check_text(rel, path.read_text(encoding="utf-8"), config=CONFIG)
    assert id_mismatches(problems) == []


def test_a_fenced_heading_is_no_heading(tmp_path):
    root = make_project(tmp_path / "f")
    rel = REL.format("domain/capabilities.md")
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "---\ntitle: c\n---\n\nWords.\n\n```\n## cap-1: inside the fence\n```\n",
        encoding="utf-8",
    )
    problems = artifacts.check_text(rel, path.read_text(encoding="utf-8"), config=CONFIG)
    assert id_mismatches(problems) == []


def test_a_file_started_from_each_template_validates(tmp_path):
    root = make_project(tmp_path / "t")
    for template, rel in (
        ("domain-spec.md", REL.format("domain/capabilities.md")),
        ("supplement.md", REL.format("supplements/nfr.md")),
    ):
        body = (PLUGIN / "templates" / template).read_text(encoding="utf-8")
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body.replace("title: ", "title: Started", 1), encoding="utf-8")
        problems = artifacts.check_text(rel, path.read_text(encoding="utf-8"), config=CONFIG)
        assert problems == [], (template, [(p.code, p.message) for p in problems])


def test_validate_refuses_the_rehearsal_file(tmp_path):
    root = make_project(tmp_path / "v")
    write_files(root, "domain", {"capabilities.md": DOMAIN_RUN["capabilities.md"]})
    rel = REL.format("domain/capabilities.md")
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), "validate", rel, "--json"],
                         stdout=out, stderr=err, stdin_tty=True)
    assert code == 1, out.getvalue() + err.getvalue()
    payload = json.loads(out.getvalue())
    codes = " ".join(p["code"] for p in payload["problems"])
    assert "id_mismatch" in codes, payload
    assert "cap-1" in " ".join(p["message"] for p in payload["problems"])


def test_gate_spec_refuses_then_admits_the_domain(tmp_path):
    from tests.unit import gate_plan_project as gp
    from tests.unit.state_fixtures import spec_file

    root = gp.project(tmp_path)
    spec_file(
        root, REL.format("domain/capabilities.md"),
        "---\ntitle: Capabilities\n---\n\n## cap-1: Sign in\n\nThe user signs in.\n",
    )
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), "gate", "spec", "--only", "product", "--json"],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ={"HOME": str(Path(root).parent)})
    assert code == 1, out.getvalue() + err.getvalue()
    assert "id_mismatch" in out.getvalue() + err.getvalue()
    assert "cap-1" in out.getvalue() + err.getvalue()
    # The minted spelling closes the finding (the sample's own core.md
    # holds CAP-001, so the corrected file mints the next one).
    spec_file(
        root, REL.format("domain/capabilities.md"),
        "---\ntitle: Capabilities\n---\n\n## CAP-002: Sign in\n\nThe user signs in.\n",
    )
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), "gate", "spec", "--only", "product", "--json"],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ={"HOME": str(Path(root).parent)})
    assert code == 0, out.getvalue() + err.getvalue()


def test_import_takes_an_old_cap_heading_nonconforming():
    """An old project's domain file with one heading such as `## CAP-01:`
    is imported as it is and listed nonconforming, where today it is
    imported without a word and, without the planner's case, would be
    dropped outright."""
    from tests.unit import importer_layouts as il
    from vsdd.state.imports.plan import build_plan

    files = dict(il.LAYOUTS["planning-only"])
    files["specs/domain-spec/capabilities.md"] = (
        "---\ntitle: capabilities\n---\n# Capabilities\n\n## CAP-01: Old thing\n"
    )
    plan = build_plan({p: t.encode() for p, t in files.items()}, now=il._NOW,
                      head="a" * 40, release_tag="v0.9.0", config_text="schema = 1\n")
    target = ".factory/specs/product/domain/capabilities.md"
    assert any(entry["to"] == target for entry in plan.converted)
    assert target in plan.writes
    assert target not in {entry["path"] for entry in plan.left_out}
    assert any(entry["path"] == target and "id_mismatch" in entry["codes"]
               for entry in plan.nonconforming), plan.nonconforming


def test_the_error_code_group_reads_as_an_identifier():
    """`E-AUTH-1` (the ruling) is caught in a supplement; `E-AUTH-001` is
    the minted form and passes."""
    rel = REL.format("supplements/errors.md")
    for headings, caught in ((["E-AUTH-1"], True), (["E-AUTH-001"], False)):
        text = text_of(headings, "errors")
        problems = artifacts.check_text(rel, text, config=CONFIG)
        assert bool(id_mismatches(problems)) is caught, (headings, problems)
