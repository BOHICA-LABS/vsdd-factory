"""The pure planner (plan 7, tests P1 and P3 to P7)."""

from __future__ import annotations


from tests.unit import importer_layouts as il
from vsdd.state.imports.plan import build_plan

NOW = il._NOW
CONFIG = "schema = 1\n"


def _plan(layout, *, now=NOW):
    files = {p: t.encode() for p, t in il.LAYOUTS[layout].items()}
    return build_plan(files, now=now, head="a" * 40, release_tag="v0.9.0", config_text=CONFIG)


# --------------------------------------------------------------------- P1 ---


def test_p1_every_layout_equals_expected_in_any_file_order():
    """The plan of each layout is EXPECTED, written by hand (plan 3.6)."""
    import random

    rng = random.Random(7)
    for name in il.LAYOUT_NAMES:
        exp = il.EXPECTED[name]
        files = list(il.LAYOUTS[name].items())
        rng.shuffle(files)
        plan = build_plan({p: t.encode() for p, t in files}, now=NOW, head="a" * 40,
                          release_tag="v0.9.0", config_text=CONFIG)
        assert sorted(plan.writes) == sorted(exp["paths"]), name
        for key in ("contracts", "proven", "accepted", "done"):
            if key in exp:
                assert sorted(getattr(plan, key)) == sorted(exp[key]), (name, key)
        if "renamed" in exp:
            assert list(plan.renamed) == [dict(sorted(d.items())) for d in exp["renamed"]], name
        assert list(plan.nonconforming) == exp.get("nonconforming", []), name
        if "waived" in exp:
            assert sorted(w["path"] for w in plan.waived) == sorted(exp["waived"]), name
        if "left_out" in exp:
            assert sorted(e["path"] for e in plan.left_out) == sorted(exp["left_out"]), name


# --------------------------------------------------------------------- P3 ---


def test_p3_unfit_ids_renumber_in_epic_order_with_aliases():
    plan = _plan("skeleton")
    # S-AUTH-9 names no epic_id: the first epic number above all in use, 3
    # (D6; the old directory E-2 decides nothing, WR-importer-7)
    assert list(plan.renamed) == [{"old": "S-AUTH-9", "new": "S-3.01"}]
    new_text = plan.writes[".factory/stories/E-3/S-3.01.md"].decode()
    assert 'aliases: ["S-AUTH-9"]' in new_text
    # the renumbered story's title keeps no old-id prefix (WR-importer-7)
    assert "title: \"odd id\"" in new_text or 'title: "odd id"' in new_text, new_text[:200]


def test_p3_next_id_is_one_above_and_full_epic_spills():
    from vsdd.state.imports.plan import MAX_STORY_NUMBER, _STORY_ID

    files = {
        **{f"stories/E-2/S-2.{n:02d}.md": _story_of(f"S-2.{n:02d}") for n in range(1, 100)},
        "stories/E-2/S-ODD.md": _story_of("S-ODD"),
    }
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    numbered = sorted(
        int(_STORY_ID.search(k).group(2))
        for k in plan.writes
        if k.startswith(".factory/stories/E-2/")
    )
    assert len(numbered) == MAX_STORY_NUMBER
    spilled = [k for k in plan.writes if k.startswith(".factory/stories/E-3/")]
    assert spilled == [".factory/stories/E-3/S-3.01.md"]


def _story_of(ident, epic="E-2"):
    return (
        f"---\ndocument_type: story\nstory_id: {ident}\nepic_id: {epic}\n"
        "behavioral_contracts: [BC-1.02.003]\n---\n"
        f"# Story {ident}\n\n## Acceptance Criteria\n\n- works\n"
    )


def test_p3_depends_on_is_rewritten():
    files = {
        "stories/E-2/S-2.01.md": _story_of("S-2.01"),
        "stories/E-2/S-A.md": _story_of("S-A").replace(
            "behavioral_contracts: [BC-1.02.003]\n",
            "behavioral_contracts: [BC-1.02.003]\ndepends_on: [S-2.01, S-B]\n",
        ),
        "stories/E-2/S-B.md": _story_of("S-B"),
    }
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    unfit = plan.writes.get(".factory/stories/E-2/S-2.02.md", b"").decode()
    assert 'depends_on: ["S-2.01", "S-2.03"]' in unfit
    assert 'aliases: ["S-A"]' in unfit


# --------------------------------------------------------------------- P4 ---


def test_p4_waived_holds_the_over_cap_file_alone():
    plan = _plan("large")
    assert [(w["path"], w["cap"]) for w in plan.waived] == [
        (".factory/specs/product/contracts/1.02/BC-1.02.003.md", 8000)
    ]
    size = len(plan.writes[".factory/specs/product/contracts/1.02/BC-1.02.003.md"])
    assert size > 8000


def test_p4_long_line_is_nonconforming_not_waived():
    files = {
        "specs/architecture/SS-01.md": "---\nid: SS-01\ntitle: Core\n---\n# Core\n",
        "stories/E-2/S-2.01.md": (
            "---\ndocument_type: story\nstory_id: S-2.01\nbehavioral_contracts: [BC-1.02.003]\n---\n"
            "# Story\n\n## Acceptance Criteria\n\n- " + ("word " * 300) + "\n"
        ),
    }
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    assert not plan.waived
    assert list(plan.nonconforming) == [
        {"path": ".factory/stories/E-2/S-2.01.md", "codes": ["size_cap"]}
    ]


def test_p4_at_the_cap_is_not_waived():
    """P4's cap comparison: a file at exactly its cap rides unwaived
    (WR-importer-11: a `>=` in the check fails here)."""
    base = _plan("large")
    to = ".factory/specs/product/contracts/1.02/BC-1.02.004.md"
    cap = 8000
    size = len(base.writes[to])
    pad = cap - size
    assert pad > 0
    files = {p: t.encode() for p, t in il.LAYOUTS["large"].items()}
    old_segment = "- signed in"
    new_segment = "- " + "x" * (pad + len(old_segment) - 2)  # +pad bytes on one line
    files["specs/behavioral-contracts/big/BC-1.02.004-big title é.md"] = (
        files["specs/behavioral-contracts/big/BC-1.02.004-big title é.md"]
        .decode()
        .replace(old_segment, new_segment, 1)
    )
    at_cap = build_plan(files, now=NOW, head="a" * 40, release_tag="v0.9.0",
                        config_text=CONFIG)
    assert len(at_cap.writes[to]) == cap
    assert to not in [entry["path"] for entry in at_cap.waived]


# --------------------------------------------------------------------- P5 ---


def test_p5_no_left_out_file_exists_and_converted_paths_agree():
    plan = _plan("skeleton")
    written = set(plan.writes)
    for entry in plan.left_out:
        assert entry["path"] not in written
    for entry in plan.converted:
        assert entry["to"] in written
    # the check errors after the import are exactly the report's nonconforming
    from vsdd.state.artifacts import check_text
    from vsdd.state.imports.plan import CONFORM_LATER_CODES

    late = {
        entry["path"]
        for entry in plan.nonconforming
    }
    for rel in written:
        problems = [
            problem.code
            for problem in check_text(rel, plan.writes[rel].decode(), config=CONFIG and _cfg())
        ]
        if rel in late:
            assert any(code in CONFORM_LATER_CODES for code in problems), rel


def test_p5_every_written_files_check_errors_are_conform_later():
    """P5 over all eight layouts and a nonconforming case (WR-importer-11):
    no written file's check names an error the plan would not carry -- every
    error any written file checks with is one of the conform-later codes, at
    the file's own waived path as the planner checks it. D4's set is pinned
    here, not read from the plan's constant: a code added to it fails this
    test until this row says otherwise."""
    from vsdd.config import loads as load_config
    from vsdd.state.artifacts import check_text
    from vsdd.state.imports.plan import CONFORM_LATER_CODES, _WaivingConfig

    pinned = {
        "heading_missing", "criterion_contract", "forbidden_pattern",
        "table_malformed", "size_cap",
    }
    assert CONFORM_LATER_CODES == pinned, CONFORM_LATER_CODES

    data = getattr(load_config(CONFIG), "data", {}) or {}
    long_line = (
        "---\ndocument_type: story\nstory_id: S-2.01\nbehavioral_contracts: [BC-1.02.003]\n---\n"
        "# Story\n\n## Acceptance Criteria\n\n- " + ("word " * 300) + "\n"
    )
    sources = {name: {p: t.encode() for p, t in il.LAYOUTS[name].items()}
               for name in il.LAYOUT_NAMES}
    sources["long-line"] = {
        "specs/architecture/SS-01.md": "---\nid: SS-01\ntitle: Core\n---\n# Core\n",
        "stories/E-2/S-2.01.md": long_line,
    }
    saw_conform_later = False
    for name, files in sources.items():
        plan = build_plan(files, now=NOW, head="a" * 40, release_tag="v0.9.0",
                          config_text=CONFIG)
        for rel, text in plan.writes.items():
            problems = check_text(rel, text.decode(errors="replace"),
                                  config=_WaivingConfig(data, rel))
            errors = [problem for problem in problems if problem.severity == "error"]
            if rel in (entry["path"] for entry in plan.nonconforming):
                assert errors, (name, rel)
                saw_conform_later = True
            for problem in errors:
                assert problem.code in pinned, (name, rel, problem.code)
    assert saw_conform_later  # the walk really saw a conform-later file


def test_p7_a_story_frontmatter_invalid_is_left_out_with_nothing_written():
    """P7's fifth-input leg (WR-importer-11): an old story whose frontmatter
    fails the write check -- no behavioural contracts -- is left out
    ``frontmatter_invalid`` with nothing written, and the code is no
    conform-later one: adding it to the plan's set fails both here and P5's
    pin."""
    files = {
        "stories/E-2/S-2.01.md": (
            "---\ndocument_type: story\nstory_id: S-2.01\n"
            "---\n# Story\n\n## Acceptance Criteria\n\n- works\n"
        ),
    }
    plan = build_plan(files, now=NOW, head="a" * 40, release_tag="", config_text=CONFIG)
    assert [entry["reason"] for entry in plan.left_out] == ["frontmatter_invalid"]
    assert not plan.writes
    assert not plan.nonconforming


def test_p7_a_story_with_block_list_contracts_is_imported():
    """WR-importer-2's P leg: a story whose behavioural contracts stand as a
    block list, its items commented, reads them and is imported -- the
    second pass had left it out ``frontmatter_invalid``."""
    files = {
        "stories/E-2/S-2.01.md": (
            "---\ndocument_type: story\nstory_id: S-2.01\n"
            "behavioral_contracts:\n  - BC-1.02.003   # the login contract\n"
            "---\n# Story\n\n## Acceptance Criteria\n\n- works\n"
        ),
    }
    plan = build_plan(files, now=NOW, head="a" * 40, release_tag="", config_text=CONFIG)
    assert not plan.left_out, plan.left_out
    text = plan.writes[".factory/stories/E-2/S-2.01.md"].decode()
    assert 'contracts: ["BC-1.02.003"]' in text, text[:200]


def _cfg():
    from vsdd.config import loads as load_config

    return load_config(CONFIG)


# --------------------------------------------------------------------- P6 ---


def test_p6_requests_group_epics_in_order_at_sixty():
    plan = _plan("in-flight")
    assert len(plan.requests) == 1
    request = plan.requests[0]
    assert request["title"] == "Resume E-3"
    assert request["stories"]

    files = {}
    for epic, count in ((2, 1), (5, 61), (7, 60)):
        for n in range(1, count + 1):
            files[f"stories/E-{epic}/S-{epic}.{n:02d}.md"] = (
                f"---\ndocument_type: story\nstory_id: S-{epic}.{n:02d}\n"
                "behavioral_contracts: [BC-1.02.003]\n---\n# S\n\n## Acceptance Criteria\n\n- w\n"
            )
    files["stories/E-5/epic.md"] = (
        "---\ndocument_type: epic\nid: E-5\nepic_id: E-5\ntitle: Five\n"
        "cycle: c\nstatus: open\n---\n# E-5: Five\n"
    )
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    epics = [request["epic"] for request in plan.requests]
    assert epics == ["E-2", "E-5", "E-5", "E-7"]
    assert len(plan.requests[1]["stories"]) == 60
    assert len(plan.requests[2]["stories"]) == 1
    assert "Resume E-5" == plan.requests[1]["title"]


def test_p6_a_left_out_in_flight_story_is_in_no_request():
    """P6's left-out leg (WR-importer-C2-3): a draft story the write check
    leaves out is queued in no request; the plan keeps the epic's title
    only from an epic that rode."""
    files = {
        "specs/architecture/SS-01.md": "---\nid: SS-01\ntitle: Core\n---\n# Core\n",
        "stories/E-5/epic.md": (
            "---\ndocument_type: epic\nid: E-5\nepic_id: E-5\ntitle: Five\n"
            "cycle: c\nstatus: open\n---\n# E-5: Five\n"
        ),
        "stories/E-5/S-5.01.md": (
            "---\ndocument_type: story\nstory_id: S-5.01\n"
            "behavioral_contracts: [BC-1.02.003]\n---\n# one\n\n## Acceptance Criteria\n\n- w\n"
        ),
        "stories/E-5/S-5.02.md": (
            "---\ndocument_type: story\nstory_id: S-5.02\n"
            "---\n# two\n\n## Acceptance Criteria\n\n- w\n"
        ),
    }
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    reasons = {entry["path"]: entry["reason"] for entry in plan.left_out}
    assert reasons["stories/E-5/S-5.02.md"] == "frontmatter_invalid"
    assert len(plan.requests) == 1
    assert plan.requests[0]["title"] == "Resume E-5"
    assert plan.requests[0]["stories"] == ["S-5.01"]


def test_p6_an_oversized_epic_number_ends_at_the_title_cap():
    """P6, fix-import-titles-C1-3: ids alone bound no request -- the title
    `Resume E-<epic digits>` and each line `- S-<epic digits>.NN` grow with
    the number. Sixty in-flight stories of a 112-digit epic number mint one
    request whose title is 121 characters, one past `request_new`'s
    120-character cap, which refuses it `bad_title`; the planner leaves no
    story out for it, for the limit stands as stated (topics/importer.md
    step 4)."""
    from vsdd.state.requests import TITLE_CAP

    epic = "9" * 112
    files = {}
    for n in range(1, 61):
        ident = f"S-{epic}.{n:02d}"
        files[f"stories/E-{epic}/{ident}.md"] = (
            f"---\ndocument_type: story\nstory_id: {ident}\nepic_id: E-{epic}\n"
            "status: in-progress\nbehavioral_contracts: [BC-1.02.003]\n"
            f"---\n# Story {ident}: fast login\n\n## Acceptance Criteria\n\n- w\n"
        )
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    assert not plan.left_out, plan.left_out
    assert len(plan.requests) == 1
    request = plan.requests[0]
    assert len(request["title"]) == 121
    assert len(request["title"]) > TITLE_CAP
    assert sorted(request["stories"]) == sorted(f"S-{epic}.{n:02d}" for n in range(1, 61))


# --------------------------------------------------------------------- P7 ---


def test_p7_build_plan_never_raises_on_bad_input():
    files = {
        "not-utf8.bin": b"\xff\xfe\xfa",
        "specs/behavioral-contracts/x/BC-1.02.005.md": b"\xff\xfe binary contract",
        "empty.md": "",
        "stories/E-2/broken.md": "---\ndocument_type: story\n---\nunterminated fence",
        "no-close.md": "---\nopener: 1\n",
        "specs/architecture/SS-01.md": "---\nid: SS-01\ntitle: Core\n---\n# Core\n",
        "specs/behavioral-contracts/BC-1.02.003.md": (
            "---\nid: BC-1.02.003\ntitle: x\nstatus: odd status here\n"
            "subsystem: nope SS\ncapability: CAP-001\n---\n# x\n"
        ),
        "specs/verification-properties/vp-009.md": (
            "---\nid: VP-009\ntitle: lower stem\n---\n# lower\n"
        ),
    }
    plan = build_plan(files, now=NOW, head="a" * 40, release_tag="", config_text=CONFIG)
    reasons = {entry["path"]: entry["reason"] for entry in plan.left_out}
    # a binary file of a kind that converts is unreadable; one no row names
    # is simply not the import's business
    assert reasons["specs/behavioral-contracts/x/BC-1.02.005.md"] == "unreadable"
    assert "not-utf8.bin" in plan.not_imported
    assert reasons["empty.md"] == "unreadable"
    assert "no-close.md" in plan.not_imported
    assert reasons["stories/E-2/broken.md"] == "title_unread"
    # a name with a space, an id_unfit, a status nobody maps: all listed, none raised
    assert plan.writes.keys()


def test_p7_odd_names_convert_by_the_same_rules():
    files = {
        "specs/architecture/SS-01.md": "---\nid: SS-01\ntitle: Core\n---\n# Core\n",
        "specs/behavioral-contracts/weird name [x]/BC-1.02.003.md": (
            "---\nid: BC-1.02.003\ntitle: spaced\nstatus: active\ncapability: CAP-001\nsubsystem: SS-01\n---\n"
            "# BC-1.02.003: spaced\n\n## Description\n- x\n\n## Preconditions\n- a\n"
            "\n## Postconditions\n- b\n\n## Invariants\n- c\n\n## Edge Cases\n- d\n"
            "\n## Canonical Test Vectors\n- e\n"
        ),
        "specs/behavioral-contracts/nested/../BC-1.02.004.md": (
            "---\nid: BC-1.02.004\ntitle: dotdot\nstatus: active\ncapability: CAP-001\nsubsystem: SS-01\n---\n# t\n"
        ),
    }
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    assert ".factory/specs/product/contracts/1.02/BC-1.02.003.md" in plan.writes
    assert not any("../" in key for key in plan.writes)

# ------------------------------------------------------- the 7 round ----


def test_p7_unfit_id_and_unknown_status_keep_their_reasons():
    """A contract whose id does not fit is `id_unfit`, one whose old status
    nobody maps is `status_unknown`: never `wrong_kind` (WR-importer-7)."""
    files = {
        "specs/behavioral-contracts/a/BC-short.md": (
            "---\nid: BC-short\ntitle: t\nstatus: active\nsubsystem: SS-01\n"
            "capability: CAP-001\n---\n# t\n"
        ),
        "specs/behavioral-contracts/b/BC-1.02.009.md": (
            "---\nid: BC-1.02.009\ntitle: t\nstatus: unheard\nsubsystem: SS-01\n"
            "capability: CAP-001\n---\n# t\n"
        ),
        "specs/architecture/SS-01.md": "---\nid: SS-01\ntitle: Core\n---\n# Core\n",
    }
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    reasons = {entry["path"]: entry["reason"] for entry in plan.left_out}
    assert reasons["specs/behavioral-contracts/a/BC-short.md"] == "id_unfit"
    assert reasons["specs/behavioral-contracts/b/BC-1.02.009.md"] == "status_unknown"


def test_p7_unmapped_values_take_the_cells_default_and_are_listed():
    """`origin: migrated`, `proof_method: tla`: the starred default rides
    and the default is listed (WR-importer-2), no `frontmatter_invalid`
    left-out file (WR-importer-7)."""
    files = {
        "specs/behavioral-contracts/a/BC-1.02.003.md": (
            "---\nid: BC-1.02.003\ntitle: t\nstatus: active\nsubsystem: SS-01\n"
            "capability: CAP-001\norigin: migrated\n---\n# t\n"
        ),
        "specs/verification-properties/VP-002.md": (
            "---\nid: VP-002\ntitle: t\nbcs: [BC-1.02.003]\nproof_method: tla\n---\n# t\n"
        ),
    }
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    assert not plan.left_out, plan.left_out
    contract = plan.writes[".factory/specs/product/contracts/1.02/BC-1.02.003.md"].decode()
    assert 'origin: "new"' in contract
    property_text = plan.writes[
        ".factory/specs/architecture/properties/VP-002.md"].decode()
    assert 'method: "manual"' in property_text
    defaults = {(entry["path"], entry["key"], entry["value"]) for entry in plan.defaults}
    assert (".factory/specs/product/contracts/1.02/BC-1.02.003.md", "origin", "new") in defaults
    assert (".factory/specs/architecture/properties/VP-002.md", "method", "manual") in defaults


def test_p7_a_facade_story_does_not_list_its_kind_as_a_default():
    files = {
        "specs/architecture/SS-01.md": "---\nid: SS-01\ntitle: Core\n---\n# Core\n",
        "stories/E-2/S-2.01.md": (
            "---\ndocument_type: story\nstory_id: S-2.01\ntdd_mode: facade\n"
            "behavioral_contracts: [BC-1.02.003]\n---\n# Story S-2.01: t\n"
        ),
    }
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    story = plan.writes[".factory/stories/E-2/S-2.01.md"].decode()
    assert 'kind: "facade"' in story
    assert all(entry["key"] != "kind" for entry in plan.defaults)


def test_p7_the_title_is_a_level_one_heading_and_drops_the_old_id():
    """A level-2 heading is no title fallback, and a renumbered story's
    title keeps no old-id prefix (WR-importer-7)."""
    files = {
        "stories/E-2/S-OFF.md": (
            "---\ndocument_type: story\nstory_id: S-OFF\n"
            "behavioral_contracts: [BC-1.02.003]\n---\n"
            "## S-OFF: the wrong level\n\n## Acceptance Criteria\n\n- w\n"
        ),
    }
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    reasons = {entry["reason"] for entry in plan.left_out}
    assert "title_unread" in reasons  # no level-1 heading anywhere

    files["stories/E-2/S-OFF.md"] = (
        "---\ndocument_type: story\nstory_id: S-OFF\n"
        "behavioral_contracts: [BC-1.02.003]\n---\n"
        "# S-OFF: the right level\n\n## Acceptance Criteria\n\n- w\n"
    )
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    # no epic in use: the spare epic is 1 (D6)
    text = plan.writes[".factory/stories/E-1/S-1.01.md"].decode()
    assert 'title: "the right level"' in text, text[:200]


def test_p7_the_prds_contract_index_is_dropped():
    files = {
        "specs/prd.md": (
            "---\ntitle: the prd\n---\n# Requirements\n\n## Behavioral Contracts Index\n\n"
            "- BC-1.02.003\n"
        ),
    }
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    text = plan.writes[".factory/specs/product/prd.md"].decode()
    assert "Behavioral Contracts Index" not in text
    assert "BC-1.02.003" not in text


def test_p7_holdout_stem_ids_are_claimed_first():
    """A stem's ``HS-nnn`` is an id (plan 3.3), claimed before the next free
    ids are spent (WR-importer-7: a file without an id no longer takes the
    id another file declares)."""
    files = {
        "holdout-scenarios/HS-005.md": (
            "---\ntitle: five\nbehavioral_contracts: [BC-1.02.003]\n---\n# five\n"
        ),
        "holdout-scenarios/b-second.md": (
            "---\nid: HS-001\ntitle: second\n"
            "behavioral_contracts: [BC-1.02.003]\n---\n# second\n"
        ),
        "holdout-scenarios/c-third.md": (
            "---\ntitle: third\nbehavioral_contracts: [BC-1.02.003]\n---\n# third\n"
        ),
    }
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    assert ".factory/holdout/HS-005.md" in plan.writes   # the stem's id
    assert ".factory/holdout/HS-001.md" in plan.writes   # the declared id
    assert ".factory/holdout/HS-002.md" in plan.writes   # the next free
    assert not any(rel.endswith("HS-003.md") for rel in plan.writes)


def test_p7_only_vp_stems_are_verification_properties():
    """3.3's VP glob: a file whose stem is no VP id stays at the tag
    (WR-importer-7)."""
    files = {
        "specs/verification-properties/VP-001.md": (
            "---\nid: VP-001\ntitle: t\nbcs: [BC-1.02.003]\n---\n# t\n"
        ),
        "specs/verification-properties/notes.md": "---\ntitle: notes\n---\n# n\n",
    }
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    assert ".factory/specs/architecture/properties/VP-001.md" in plan.writes
    assert "specs/verification-properties/notes.md" in plan.not_imported


def test_p7_the_rewrite_leaves_fenced_blocks_whole():
    """A fenced '## Changelog' is text, not a section to drop; a fenced
    heading is no rename and no section boundary; a fenced '# x' ends no
    drop early (WR-importer-9)."""
    files = {
        "specs/behavioral-contracts/a/BC-1.02.003.md": (
            "---\nid: BC-1.02.003\ntitle: t\nstatus: active\nsubsystem: SS-01\n"
            "capability: CAP-001\n---\n# t\n"
            "\n## Description\n\nbefore the fence\n\n```\n## Changelog\n"
            "## Edge Cases\n```\n\n## Preconditions\n- a\n"
        ),
    }
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    text = plan.writes[".factory/specs/product/contracts/1.02/BC-1.02.003.md"].decode()
    assert "## Changelog" in text          # inside the fence: kept
    assert "## Edge Cases" in text         # inside the fence: kept
    assert "## Preconditions" in text      # outside the fence: kept, unrenamed
    assert "## Behavior" in text           # the Description rename stood


def test_p7_indented_code_is_no_heading_and_long_fences_hold():
    """Two P7 legs of the fence-aware walk (WR-importer-9): an indented
    ``## Changelog`` is indented code, not a section heading, and a
    four-backtick fence is closed only by four backticks -- an inner
    three-backtick line does not end it."""
    contract = (
        "---\nid: BC-1.02.003\ntitle: t\nstatus: active\nsubsystem: SS-01\n"
        "capability: CAP-001\n---\n# t\n{}\n## Preconditions\n- a\n"
    )
    # four spaces: indented code; its ## Changelog drops nothing and the
    # section's lines survive
    indented = (
        "\n## Description\n\ntext\n\n    ## Changelog\n\n    kept line\n"
    )
    plan = build_plan(
        {"specs/behavioral-contracts/a/BC-1.02.003.md": contract.format(indented)},
        now=NOW, head="a" * 40, release_tag="", config_text=CONFIG,
    )
    text = plan.writes[".factory/specs/product/contracts/1.02/BC-1.02.003.md"].decode()
    assert "    ## Changelog" in text and "kept line" in text, text

    # a four-backtick fence holds an inner three-backtick line: the fenced
    # '## Changelog' and the line after it sit BELOW the inner three
    # backticks, so a walker that closes on any three backticks loses both
    # and this leg fails (WR-importer-9)
    fenced = (
        "\n## Description\n\nbefore\n\n````\n```\n## Changelog\nkept secret line\n"
        "````\n\nafter the fence\n"
    )
    plan = build_plan(
        {"specs/behavioral-contracts/a/BC-1.02.003.md": contract.format(fenced)},
        now=NOW, head="a" * 40, release_tag="", config_text=CONFIG,
    )
    text = plan.writes[".factory/specs/product/contracts/1.02/BC-1.02.003.md"].decode()
    assert "## Changelog" in text, text            # inside the four-backtick fence
    assert "kept secret line" in text, text        # after the inner three backticks
    assert "## Preconditions" in text, text        # the section after the fence stands
    assert "after the fence" in text, text


def test_p7_the_old_templates_read_whole():
    """Frontmatter in the exact shape of the old templates: `null` values
    absent, quoted scalars with comments, quoted list items, an unmapped
    `origin` (WR-importer-2: the layouts carried none of the templates'
    keys)."""
    files = {
        "specs/behavioral-contracts/a/BC-1.02.003.md": (
            "---\ndocument_type: behavioral-contract\nlevel: L3\nversion: \"1.1\"\n"
            "status: draft\nproducer: \"agent-7\"\n"
            'input-hash: "md5 # 12"              # advisory - drift detection\n'
            "origin: greenfield\n"
            "subsystem: \"SS-01\"              # SS-ID from the registry\n"
            "capability: \"CAP-001\"\n"
            "lifecycle_status: active        # active | deprecated | retired\n"
            "modified: []                    # cycles that modified it\n"
            "deprecated: null                # cycle that deprecated (null if active)\n"
            "deprecated_by: null             # which cycle deprecated it\n"
            "replacement: null               # replacement artifact ID\n"
            "retired: null                   # cycle that retired (null if active)\n"
            "removed: null                   # cycle that removed (null if not removed)\n"
            "removal_reason: null             # why removed\n"
            "---\n# Behavioral Contract BC-1.02.003: Login\n\n## Description\n- x\n"
        ),
        "specs/architecture/decisions/ADR-001.md": (
            "---\ndocument_type: adr\nadr_id: ADR-NNN\nstatus: accepted\n"
            'subsystems_affected: ["SS-01"]\nsupersedes: null\nsuperseded_by: null\n'
            "---\n# ADR-001: Tokens\n"
        ),
        "stories/E-2/S-2.01.md": (
            "---\ndocument_type: story\nstory_id: \"S-2.01\"\nstatus: draft\n"
            "points: 5\ndepends_on: []\nbehavioral_contracts: [\"BC-1.02.003\"]\n"
            'priority: "P1"\nwave: null                     # planning extension\n'
            "---\n# Story S-2.01: fast login\n\n## Acceptance Criteria\n\n- works\n"
        ),
        "specs/architecture/SS-01.md": "---\nid: SS-01\ntitle: Core\n---\n# Core\n",
    }
    plan = build_plan({k: v.encode() for k, v in files.items()}, now=NOW, head="a" * 40,
                      release_tag="", config_text=CONFIG)
    assert ".factory/specs/product/contracts/1.02/BC-1.02.003.md" in plan.writes
    assert ".factory/specs/architecture/decisions/ADR-001.md" in plan.writes
    assert ".factory/stories/E-2/S-2.01.md" in plan.writes
    # the templates' baseline: the contract is draft, the decision accepted,
    # and no left-out entry stands (a bare `null` read as text gave
    # reference_malformed and empty lists)
    assert "BC-1.02.003" in plan.contracts
    assert "ADR-001" in plan.accepted
