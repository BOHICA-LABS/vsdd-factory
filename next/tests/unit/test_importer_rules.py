"""The conversion table and the old readers (plan 7, tests R1 to R6)."""

from __future__ import annotations

import pytest

from vsdd.state.artifacts import registry
from vsdd.state.imports import oldfm, rules
from vsdd.state.imports.emit import render
from vsdd.frontmatter import split as fm_split

# --------------------------------------------------------------------- R1 ---


def test_r1_kinds_paths_statuses_are_the_registrys():
    """Each rule's kind, ``to`` and status are the registry's own facts."""
    kinds = registry().kinds
    contract = rules.classify(
        "specs/behavioral-contracts/a/BC-1.02.003.md",
        "---\nid: BC-1.02.003\ntitle: t\nstatus: active\nsubsystem: SS-01\ncapability: CAP-001\n---\n# t\n",
    )
    assert contract.kind == "contract"
    assert contract.to == kinds["contract"].expected_rel("BC-1.02.003")
    assert contract.to == ".factory/specs/product/contracts/1.02/BC-1.02.003.md"
    assert contract.status == "draft"
    # the statuses the table maps into are the registry's own enumeration
    assert contract.status in kinds["contract"].fm_spec["status"]
    adr = rules.classify(
        "specs/architecture/decisions/ADR-001.md",
        "---\nid: ADR-001\ntitle: t\nstatus: rejected\n---\n# t\n",
    )
    assert adr.to == kinds["adr"].expected_rel("ADR-001")
    assert adr.status == "rejected"
    vp = rules.classify(
        "specs/verification-properties/VP-002.md",
        "---\nid: VP-002\ntitle: t\nstatus: withdrawn\n---\n# t\n",
    )
    assert vp.to == kinds["verification-property"].expected_rel("VP-002")
    story = rules.classify(
        "stories/E-2/S-2.01.md",
        "---\ndocument_type: story\nstory_id: S-2.01\n---\n# t\n\n## Acceptance Criteria\n",
    )
    assert story.to == kinds["story"].expected_rel("S-2.01")
    hs = rules.classify(
        "holdout-scenarios/HS-007.md",
        "---\nid: HS-007\ntitle: t\n---\n# t\n",
    )
    assert hs.kind == "holdout-scenario"


def test_r1_table_loads_and_checks():
    table = rules.load()
    assert any(row["kind"] == "contract" for row in table["move"])
    assert table["sections"]["every"]["drop"] == ["Changelog", "Change Log", "Amendment History"]
    assert rules.load() is rules.load()  # cached: the checks ran once
    for row in table["move"]:
        assert row["kind"] and row["from"] and row["id"]


# --------------------------------------------------------------------- R2 ---


def test_r2_status_maps_both_sides():
    def contract_status(status):
        verdict = rules.classify(
            "specs/behavioral-contracts/a/BC-1.02.003.md",
            f"---\nid: BC-1.02.003\ntitle: t\nstatus: {status}\nsubsystem: SS-01\ncapability: CAP-001\n---\n# t\n",
        )
        return verdict.status, verdict.reason

    assert contract_status("active") == ("draft", "")
    assert contract_status("draft") == ("draft", "")
    assert contract_status("deprecated") == ("retired", "")
    assert contract_status("removed") == ("retired", "")
    assert contract_status("something else")[1] == "status_unknown"

    def adr_verdict(status):
        return rules.classify(
            "specs/architecture/decisions/ADR-001.md",
            f"---\nid: ADR-001\ntitle: t\nstatus: {status}\n---\n# t\n",
        )

    accepted = adr_verdict("Accepted")
    assert accepted.status == "proposed" and accepted.accepted
    assert adr_verdict("withdrawn").status == "rejected"
    assert adr_verdict("unheard-of").status == "proposed" and not adr_verdict("x").accepted

    def story_verdict(status):
        return rules.classify(
            "stories/E-2/S-2.01.md",
            f"---\ndocument_type: story\nstory_id: S-2.01\nstatus: {status}\n---\n# t\n",
        )

    assert story_verdict("merged").done and story_verdict("merged").status == "draft"
    assert story_verdict("cancelled").status == "dropped"
    assert story_verdict("in-progress").status == "draft" and not story_verdict("x").done

    holdout = rules.classify(
        "holdout-scenarios/HS-007.md", "---\nid: HS-007\ntitle: t\nstatus: consumed\n---\n"
    )
    assert holdout.status == "retired"

    def vp_verdict(text):
        return rules.classify("specs/verification-properties/VP-002.md", text)

    withdrawn = vp_verdict("---\nid: VP-002\ntitle: t\nstatus: withdrawn\n---\n")
    assert withdrawn.status == "withdrawn" and not withdrawn.proven
    locked = vp_verdict(
        "---\nid: VP-002\ntitle: t\nproof_method: kani\nverification_lock: true\n---\n"
    )
    assert locked.status == "draft" and locked.proven
    unlocked = vp_verdict("---\nid: VP-002\ntitle: t\n---\n")
    assert unlocked.status == "draft" and not unlocked.proven
    # a lock proves only a property imported as draft: withdrawn and retired
    # keep their own status, locked or not (the `status == "draft"` condition
    # of _side_marks; co-spec-gates-r2-C1-2)
    withdrawn_locked = vp_verdict(
        "---\nid: VP-002\ntitle: t\nstatus: withdrawn\nverification_lock: true\n---\n"
    )
    assert withdrawn_locked.status == "withdrawn" and not withdrawn_locked.proven
    retired_locked = vp_verdict(
        "---\nid: VP-002\ntitle: t\nstatus: retired\nverification_lock: true\n---\n"
    )
    assert retired_locked.status == "retired" and not retired_locked.proven

    # an id a digit short does not fit: a contract is left out, a story renumbered
    short = rules.classify(
        "specs/behavioral-contracts/a/BC-1.02.03.md", "---\nid: BC-1.02.03\n---\n# t\n"
    )
    assert short.reason == "id_unfit"
    story_short = rules.classify(
        "stories/E-2/S-AUTH.md", "---\ndocument_type: story\nstory_id: S-AUTH\n---\n# t\n"
    )
    assert story_short.renumbered


def test_r2_the_key_maps_ride_by_the_table():
    """R2's key maps (WR-importer-11): ``origin`` greenfield/brownfield and
    ``method`` kani/proptest/tla+ map by the table's cells, an unmapped
    value takes the starred default, through the planner's own mapping."""
    from vsdd.state.imports.plan import _mapped_front

    contract_row = next(
        row for row in rules.load()["move"] if row["kind"] == "contract"
    )
    vp_row = next(
        row for row in rules.load()["move"] if row["kind"] == "verification-property"
    )
    assert contract_row["keys"]["origin"]["map"] == {
        "greenfield": "new", "brownfield": "recovered"
    }
    assert vp_row["keys"]["method"]["map"]["kani"] == "proof"
    assert vp_row["keys"]["method"]["map"]["proptest"] == "property"
    assert vp_row["keys"]["method"]["map"]["tla+"] == "model-check"
    verdict = rules.classify(
        "specs/behavioral-contracts/a/BC-1.02.003.md",
        "---\nid: BC-1.02.003\ntitle: t\nstatus: active\nsubsystem: SS-01\n"
        "capability: CAP-001\norigin: brownfield\n---\n# t\n",
    )
    kinds = registry().kinds
    spec = kinds["contract"].fm_spec
    front = _mapped_front(
        _Silent(), "old.md", verdict, spec,
        {"origin": "brownfield", "subsystem": "SS-01", "capability": "CAP-001"},
    )
    assert front["origin"] == "recovered"
    front = _mapped_front(
        _Silent(), "old.md", verdict, spec,
        {"origin": "greenfield", "subsystem": "SS-01", "capability": "CAP-001"},
    )
    assert front["origin"] == "new"
    front = _mapped_front(
        _Silent(), "old.md", verdict, spec,
        {"origin": "migrated", "subsystem": "SS-01", "capability": "CAP-001"},
    )
    assert front["origin"] == "new"  # the starred default

    # the property's method map rides the same way
    vp_spec = kinds["verification-property"].fm_spec
    for old, new in (("kani", "proof"), ("proptest", "property"),
                     ("tla+", "model-check"), ("unit", "unit"),
                     ("deduction", "manual")):  # unmapped: the starred default
        property_fm = {"bcs": ["BC-1.02.003"], "proof_method": old}
        property_verdict = rules.classify(
            "specs/verification-properties/VP-002.md",
            f"---\nid: VP-002\ntitle: t\nproof_method: {old}\nbcs: [BC-1.02.003]\n---\n",
        )
        front = _mapped_front(_Silent(), "old.md", property_verdict, vp_spec, property_fm)
        assert front["method"] == new, (old, front.get("method"))


class _Silent:
    """A plan accumulator that holds the default listings (the mapping, not
    the listing, is what R2 proves)."""

    def __init__(self):
        self.defaults = []
        self.left_out = []

    def drop(self, rel: str, reason: str) -> None:
        self.left_out.append({"path": rel, "reason": reason})


# --------------------------------------------------------------------- R3 ---


def test_r3_classify_equals_the_oracle():
    """An independent reading of "What is converted" over seeded files, an
    oracle for each of the nine kinds (WR-importer-11)."""
    import random

    rng = random.Random(20261129)
    agreed = 0
    for index in range(2000):
        kind = rng.choice(
            ["contract", "subsystem", "adr", "verification-property", "story",
             "epic", "holdout-scenario", "research-report", "deferred-item"]
        )
        if kind == "contract":
            rel = f"specs/behavioral-contracts/d{index}/BC-{rng.randrange(1, 9)}.{rng.randrange(0, 100):02d}.{rng.randrange(0, 1000):03d}{rng.choice(['', '-slug'])}.md"
            verdict = rules.classify(
                rel,
                "---\nid: BC-1.02.003\ntitle: t\nstatus: active\nsubsystem: SS-01\n"
                "capability: CAP-001\n---\n",
            )
            assert verdict.kind == "contract" and verdict.reason == "", (rel, verdict)
            # the stem's leading BC-n.nn.nnn, a slug going; active is draft
            assert verdict.id.startswith("BC-") and verdict.status == "draft"
            assert verdict.to == registry().kinds["contract"].expected_rel(verdict.id)
        elif kind == "subsystem":
            rel = f"specs/architecture/SS-{rng.randrange(1, 100):02d}.md"
            verdict = rules.classify(rel, "---\nid: SS-01\ntitle: Core\n---\n# Core\n")
            assert verdict.kind == "subsystem" and verdict.status == "active"
            assert verdict.to == registry().kinds["subsystem"].expected_rel(verdict.id)
        elif kind == "adr":
            status = rng.choice(["accepted", "rejected", "in review"])
            rel = f"specs/architecture/decisions/ADR-{rng.randrange(1, 1000):03d}.md"
            verdict = rules.classify(
                rel, f"---\nid: ADR-001\ntitle: t\nstatus: {status}\n---\n# t\n"
            )
            assert verdict.kind == "adr", (rel, verdict)
            if status == "accepted":
                assert verdict.status == "proposed" and verdict.accepted
            elif status == "rejected":
                assert verdict.status == "rejected" and not verdict.accepted
            else:
                assert verdict.status == "proposed"  # the starred default
            assert verdict.to == registry().kinds["adr"].expected_rel(verdict.id)
        elif kind == "verification-property":
            lock = rng.choice(["true", "false", ""])
            rel = f"specs/verification-properties/VP-{rng.randrange(1, 1000):03d}.md"
            verdict = rules.classify(
                rel,
                f"---\nid: VP-001\ntitle: t\nbcs: [BC-1.02.003]\n"
                f"verification_lock: {lock}\n---\n# t\n",
            )
            assert verdict.kind == "verification-property", (rel, verdict)
            assert verdict.status == "draft"
            assert verdict.proven == (lock == "true")
            assert verdict.to == registry().kinds["verification-property"].expected_rel(verdict.id)
        elif kind == "story":
            ident = rng.choice(["S-2.01", "S-AUTH-9"])
            rel = f"stories/E-2/{ident}.md" if rng.random() < 0.5 else f"stories/E-2/{ident}-book.md"
            text = f"---\ndocument_type: story\nstory_id: {ident}\n---\n# t\n"
            verdict = rules.classify(rel, text)
            assert verdict.kind == "story", (rel, verdict)
            assert verdict.id == ident or verdict.renumbered
        elif kind == "epic":
            declared = rng.choice(["E-3", "EPIC-007"])
            rel = f"stories/E-3/epic-{index}.md"
            text = f"---\ndocument_type: epic\nepic_id: {declared}\ntitle: t\n---\n# t\n"
            verdict = rules.classify(rel, text)
            assert verdict.kind == "epic", (rel, verdict)
            # the registry's mint renders both old spellings into one form
            assert verdict.id == ("E-3" if declared == "E-3" else "E-7"), (declared, verdict)
            assert verdict.to == f".factory/stories/{verdict.id}/epic.md"
            assert verdict.status == "open"
        elif kind == "holdout-scenario":
            rel = f"holdout-scenarios/{rng.choice(['HS-021', 'unnamed'])}.md"
            verdict = rules.classify(
                rel, "---\ntitle: t\nbehavioral_contracts: [BC-1.02.003]\n---\n# t\n"
            )
            assert verdict.kind == "holdout-scenario", (rel, verdict)
            # the id is the planner's, claimed with all holdout files in view
            assert verdict.id == "" and verdict.to == ""
            assert verdict.status == "stale"  # no status key: the starred default
        elif kind == "research-report":
            dated = rng.random() < 0.5
            stem = f"{rng.randrange(2020, 2027):04d}-{rng.randrange(1, 13):02d}-{rng.randrange(1, 29):02d}-study{index}" if dated else f"study{index}"
            rel = f"research/{stem}.md"
            text = "---\ntitle: t\n---\n# t\n"
            if not dated:
                text = "---\ntitle: t\ndate: 2026-02-02\n---\n# t\n"
            verdict = rules.classify(rel, text)
            assert verdict.kind == "research-report", (rel, verdict)
            if dated:
                assert verdict.to == f".factory/research/{stem}.md", (rel, verdict)
            else:
                assert verdict.to == ".factory/research/2026-02-02-study" + str(index) + ".md"
        elif kind == "deferred-item":
            rel = f"regs-{index}/tech-debt-register.md"
            verdict = rules.classify(
                rel,
                "---\n---\n# register\n\n## Debt Items\n\n"
                "| ID | Title | Severity | Source |\n|---|---|---|---|\n"
                f"| TD-{index} | slow io | high | profiling |\n",
            )
            assert verdict.kind == "deferred-item", (rel, verdict)
            assert verdict.reason == "" and verdict.to == ""
        else:
            raise AssertionError(kind)
        agreed += 1
    assert agreed == 2000


# --------------------------------------------------------------------- R4 ---


def test_r4_old_grammar_reads_and_refuses():
    fm, body = oldfm.read("---\ntitle: a plain\nnote: 'quoted'\nlist: [a, b]\n---\nbody\n")
    assert fm == {"title": "a plain", "note": "quoted", "list": ["a", "b"]}
    assert body == "body\n"
    fm, _ = oldfm.read("---\nitems:\n- one\n- two\n---\n")
    assert fm["items"] == ["one", "two"]
    for bad, code in (
        ("---\ninner:\n  nested: map\n---\n", "unread"),
        ("---\nscal: |\n  block\n---\n", "unread"),
        ("---\n\ttabbed: x\n---\n", "unread"),
        ("---\nquote: 'open\n---\n", "unread"),
        ("---\ndup: 1\ndup: 2\n---\n", "unread"),
    ):
        with pytest.raises(oldfm.Unread) as exc:
            oldfm.read(bad)
        assert exc.value.code == code


def test_r4_the_templates_shapes_read():
    """The old templates' shapes (WR-importer-2): a bare ``null`` and ``~``
    are absent, a quoted scalar is read before the comment cut, a tab
    before ``#`` opens the comment all the same, list items lose their
    quotes, a nested list is unread."""
    fm, _ = oldfm.read(
        "---\nreplacement: null\nsupersedes: ~\ntitle: kept\n"
        'input-hash: "md5 # 12"              # advisory\n'
        "note: kept # plain comment\n"
        "tabbed: value\t# tab before the hash\n"
        'items: ["a", \'b\', c]\n---\n'
    )
    # `null`/`~` read as the absent value: empty, so every mapper takes its
    # fallback or default (nothing rides as the text "null")
    assert fm["replacement"] == "" and fm["supersedes"] == ""
    assert fm["title"] == "kept"
    assert fm["input-hash"] == "md5 # 12"
    assert fm["note"] == "kept"
    assert fm["tabbed"] == "value"
    assert fm["items"] == ["a", "b", "c"]
    for bad, code in (
        ("---\nouter:\n- one\n# a comment\n  inner: two\n---\n", "unread"),
        ("---\ninner:\n  nested: map\n---\n", "unread"),
        ("---\nlist: [[a, b], c]\n---\n", "unread"),
        ("---\nopen: \"never ends\n---\n", "unread"),
        ("---\ntext: \"a\" x\n---\n", "unread"),
    ):
        with pytest.raises(oldfm.Unread) as exc:
            oldfm.read(bad)
        assert exc.value.code == code, bad


def test_r4_list_items_are_never_something_they_do_not_look_like():
    """The one item grammar over both list forms (WR-importer-2): a block
    item that is a one-line list, a map or a block scalar is unread, a
    quoted item holding a comma rides whole and an inline list splits
    outside quotes, a quoted item keeps no quotes."""
    # a block item that is a one-line list: unread, never a nested list
    with pytest.raises(oldfm.Unread) as exc:
        oldfm.read("---\nlinks:\n  - [BC-1.02.003, BC-1.02.004]\n---\n")
    assert exc.value.code == "unread"
    # a block item that is a map: unread, never the text "id: S-1.01"
    with pytest.raises(oldfm.Unread) as exc:
        oldfm.read("---\nlinks:\n- id: S-1.01\n---\n")
    assert exc.value.code == "unread"
    # a block scalar item: unread
    with pytest.raises(oldfm.Unread) as exc:
        oldfm.read("---\nlinks:\n- |boxed\n---\n")
    assert exc.value.code == "unread"
    # a quoted item holding a comma: whole, unquoted; the split is outside
    fm, _ = oldfm.read("---\nlinks: [\"S-1.01, S-1.02\", S-1.03]\n---\n")
    assert fm["links"] == ["S-1.01, S-1.02", "S-1.03"]
    # the same through the block form: bare scalars, no ': '
    fm, _ = oldfm.read("---\nlinks:\n- one\n- 'two, quoted'\n- thr-ee\n---\n")
    assert fm["links"] == ["one", "two, quoted", "thr-ee"]
    # a quoted item with an escape is outside the grammar
    with pytest.raises(oldfm.Unread):
        oldfm.read("---\nlinks: [\"a \\\\ b\"]\n---\n")


def test_r4_a_block_item_comment_is_cut_like_a_key_values():
    """R4's comment legs (WR-importer-2): the one scalar grammar for a
    key's value and for a list item of either form -- a bare item sheds a
    whitespace-then-# comment exactly as _scalar cuts a key's value, a
    quoted item keeps its ``#`` and may carry a trailing comment, and
    everything else is unread."""
    # the second pass regressed exactly this: a block item with a comment
    fm, _ = oldfm.read("---\ncontracts:\n  - BC-1.02.003   # the login contract\n---\n")
    assert fm["contracts"] == ["BC-1.02.003"]
    # a tab before the hash opens the comment all the same
    fm, _ = oldfm.read("---\ncontracts:\n- BC-1.02.004\t# the logout contract\n- two\n---\n")
    assert fm["contracts"] == ["BC-1.02.004", "two"]
    # the inline form's comment cut stands (the leg the reader had)
    fm, _ = oldfm.read("---\ncontracts: [a, b] # note\n---\n")
    assert fm["contracts"] == ["a", "b"]
    # a quoted item keeps its hash and loses only a trailing comment
    fm, _ = oldfm.read("---\ncontracts:\n- 'x # y'\n- \"z\"  # tail\n---\n")
    assert fm["contracts"] == ["x # y", "z"]
    # a bare item whose text holds no whitespace before the hash keeps it
    fm, _ = oldfm.read("---\ncontracts:\n- MD5#12\n---\n")
    assert fm["contracts"] == ["MD5#12"]


def test_r4_a_comment_changes_no_reading_wherever_it_stands():
    """R4's differential legs (widen-importer-r3-C1-2): each value form with
    each comment form -- none, `` # c``, a tab before the ``#``, comment
    only -- reads exactly as it reads without the comment, or both readings
    are unread. A value that is only a comment is empty and takes a
    following block list; an item that is only a comment is unread, like a
    bare ``-``; a flow piece that is only a comment drops, like an empty
    piece. Inside brackets the value's own comment cut governs (5.4: the
    value is a bare scalar up to `` #``), so a piece's comment stands right
    after the comma, where only the comment-only piece reaches the item
    grammar. The break is the strip before the search, under which a
    comment-only value reads as its own text."""
    comments = ("", " # c", "\t# c", "# c")

    def reading(line: str):
        try:
            return oldfm.read(f"---\n{line}\n---\n")[0]
        except oldfm.Unread:
            return None

    for comment in comments:
        bare = comment != "# c"
        # a key's value, of each form: the comment-only form pairs with the
        # empty value, which takes a following block list as the twin does
        for value in ("v0", "'v0'", "[a, v0]"):
            form = f"key: {value}{comment}"
            twin = f"key: {value}"
            if not bare:
                form, twin = "key: # c", "key:"
            assert reading(form) == reading(twin), (form, twin)
            with_list = f"{form}\n- v0\n"
            with_list_twin = f"{twin}\n- v0\n"
            assert reading(with_list) == reading(with_list_twin), (form, twin)
        # a block item: the comment-only item is unread like the bare '-'
        block = f"key:\n- v0{comment}\n" if bare else "key:\n- # c\n"
        block_twin = "key:\n- v0\n" if bare else "key:\n-\n"
        assert reading(block) == reading(block_twin), (block, block_twin)
        quoted = f"key:\n- 'v0'{comment}\n" if bare else "key:\n- # c\n"
        quoted_twin = "key:\n- 'v0'\n" if bare else "key:\n-\n"
        assert reading(quoted) == reading(quoted_twin), (quoted, quoted_twin)
    # a flow item: a piece that is only a comment drops like an empty one.
    # Inside the brackets the value's own cut governs, so the piece's
    # comment stands at the comma, where no whitespace leads it.
    assert reading("key: [a,# c]\n") == reading("key: [a,]\n")
    assert reading("key: [# c]\n") == reading("key: []\n")


def test_r4_bom_is_unreadable_never_a_value():
    with pytest.raises(oldfm.Unread) as exc:
        oldfm.read("﻿---\ntitle: x\n---\n")
    assert exc.value.code == "unreadable"


# --------------------------------------------------------------------- R5 ---


def test_r5_render_round_trips_through_split():
    from datetime import date

    for front in (
        {"id": "S-2.01", "title": 'quo"ted', "status": "draft"},
        {"title": "hash # and: colon", "note": "é–ü"},
        {"contracts": ["BC-1.02.003", "BC-1.02.004"]},
        {"long": [f"item-{n}" for n in range(40)]},
        {"points": 3, "must_pass": True},
        {"decided": date(2026, 11, 29)},
    ):
        order = list(front)
        rendered = render(front, order)
        back, _body = fm_split(rendered)
        assert back == front, rendered


# --------------------------------------------------------------------- R6 ---


def test_r6_open_rows_become_items_resolved_ones_none():
    text = (
        "# register\n\n## Debt Items\n\n"
        "| ID | Title | Severity | Source |\n|---|---|---|---|\n"
        "| TD-1 | slow io | high | profiling |\n"
        "| TD-2 | old lint | low | review |\n"
        "\n## Resolution History\n\n| Closed |\n|---|\n| TD-2 |\n"
    )
    rows = oldfm.debt_items(text)
    assert [row["id"] for row in rows if row] == ["td-1"]
    assert rows[1] is None
    assert rows[0]["severity"] == "high"
    with pytest.raises(oldfm.Unread) as exc:
        oldfm.debt_items("# no table here\n")
    assert exc.value.code == "register_unread"
    with pytest.raises(oldfm.Unread):
        oldfm.debt_items("## Debt Items\n\nno table\n")


# -------------------------------------------------------------- the tie ---


def test_the_mint_renderer_is_tied_to_the_catalogues():
    """WR-importer-13: the importer renders identifiers with its own
    ``render_mint`` -- the catalogue's renderer is a private name of
    another package's module -- held byte for byte to the catalogue's own
    over every kind's mint, as A2 ties the flush message form."""
    from vsdd.state.artifacts import _render_mint

    mints = {item.mint for item in registry().kinds.values()}
    mints |= {"S-{group}.{n:02d}", "E-{n:02d}", "{group}-{n}", "{n}"}
    assert mints  # the registry really contributed its own
    for mint in sorted(mints):
        for group in ("", "1", "42", "x"):
            for n in (0, 1, 7, 100, 1234):
                mine = rules.render_mint(mint, group, n)
                theirs = _render_mint(mint, group, n)
                assert mine == theirs, (mint, group, n)
