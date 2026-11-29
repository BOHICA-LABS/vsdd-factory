"""The flag record: the stem, the computed states, the lock
(plan flags-core section 7, R1 to R11).

A test named ``test_r<#>_`` proves the row numbered ``#`` in the plan's
section 7. Breaks are applied to a scratch copy of the tree; each test here
fails on its break by asserting the behaviour the break removes.
"""

from __future__ import annotations

import inspect
import random
import string

import pytest

from .flags_project import (
    KEY,
    deliver,
    make_project,
    vsdd,
    write_record,
    write_story,
)
from vsdd.flags import records as RC
from vsdd.state import artifacts as A
from vsdd.state import decisions
from vsdd.state.store import StoreCorrupt


class TestR1Stem:
    def test_r1_percent_stem_by_hand(self):
        cases = {
            "checkout-v2": "checkout-v2",
            "a/b": "a%2Fb",
            "100%": "100%25",
            "a b": "a%20b",
            "Foo": "%46oo",
            "é": "%C3%A9",
            "..": "..",
            "x\x00y": "x%00y",
        }
        for key, stem in cases.items():
            assert A.percent_stem(key) == stem, key
            assert A.key_of_stem(stem) == key, stem

    def test_r1_length_bounds_the_path(self):
        assert A.registry().kinds["flag"].expected_rel("a" * 252) == (
            ".factory/stories/flags/" + "a" * 252 + ".md"
        )
        assert A.registry().kinds["flag"].expected_rel("a" * 253) is None

    def test_r1_a_lone_surrogate_never_raises_and_has_no_path(self):
        # the scanner yields exactly this key-shape from a source file that
        # is not UTF-8 (plan D9's surrogateescape decoding)
        key = b"caf\xe9".decode("utf-8", "surrogateescape")
        assert A.percent_stem(key) == "caf%E9"
        assert A.key_of_stem("caf%E9") is None  # the bytes are no UTF-8 text
        assert A.registry().kinds["flag"].expected_rel(key) is None
        assert RC.rel_of(key) is None  # none of it raises, all None
        # a stem holding a surrogate after an escape reads on Linux through
        # Kind.id_of, of catalogue.index, list and validate: None, no raise
        assert A.key_of_stem("%41\udcff") is None

    def test_r1_every_surrogate_code_point_never_raises(self):
        # the stem is total over the whole surrogate range (WR-flags-core-3):
        # surrogateescape covers U+DC80..U+DCFF only, the rest ride
        # surrogatepass; a key no stem round-trips has no path, no raise
        flag = A.registry().kinds["flag"]
        for code in range(0xD800, 0xE000):
            key = chr(code)
            stem = A.percent_stem(key)
            assert isinstance(stem, str) and stem, hex(code)
            assert flag.expected_rel(key) is None, hex(code)
            assert RC.rel_of(key) is None, hex(code)
            joined = "a" + key
            assert isinstance(A.percent_stem(joined), str), hex(code)
            assert flag.expected_rel(joined) is None, hex(code)
            assert RC.rel_of(joined) is None, hex(code)

    def test_r1_a_stem_that_is_not_canonical_is_no_key(self):
        for stem in ("%61", "x%2f", "%C3", "a b"):
            assert A.key_of_stem(stem) is None, stem
        assert A.key_of_stem("a") == "a"


class TestTidyAnchors:
    def test_tid_re_match_and_search_are_the_whole_word_test(self):
        # anchored, so a reader using .match or .search tests the same as
        # the stamp's fullmatch (plan 3.4)
        assert RC.TIDY_RE.match("ok B") is None
        assert RC.TIDY_RE.match("ok B hi") is None
        assert RC.TIDY_RE.search("junk ok B junk") is None
        assert RC.TIDY_RE.match("ok-b.2_") is not None
        assert RC.TIDY_RE.fullmatch("ok-b.2_") is not None


class TestR2StemAgreement:
    def test_r2_five_hundred_seeded_keys_round_trip(self):
        rng = random.Random(20261129)
        alphabet = string.ascii_letters + string.digits + "._-/% éé\t"
        stems: dict[str, str] = {}
        for _ in range(500):
            length = rng.randint(1, 12)
            key = "".join(rng.choice(alphabet) for _ in range(length)).strip()
            if not key:
                continue
            stem = A.percent_stem(key)
            assert A.key_of_stem(stem) == key, key
            folded = stems.setdefault(stem.casefold(), key)
            assert folded == key, (folded, key)  # no two keys share a stem, case folded
            rel = A.registry().kinds["flag"].expected_rel(key)
            assert rel is not None and "/" not in rel.rsplit("/", 1)[1], key
            assert A.kind_of(rel) == "flag", key

    def test_r2_records_at_their_stems_validate(self, tmp_path):
        root = make_project(tmp_path)
        write_story(root)
        for key in ("checkout-v2", "a/b", "100%", "a b", "Foo", "é"):
            write_record(root, key, title="R")
        code, out, err = vsdd(root, "validate", "--json")
        assert code == 0, out + err
        assert json_ok(out)


class TestR3OrdinaryUse:
    def test_r3_both_records_by_key_with_a_state_and_commit(self, tmp_path):
        from vsdd.state.commits import flush

        root = make_project(tmp_path)
        write_record(root, "checkout-v2", story="S-7.01")
        write_record(root, "a/b", story="S-7.01")
        write_story(root)
        code, out, err = vsdd(root, "list", "flag", "--json")
        assert code == 0, out + err
        rows = {row["id"]: row for row in json_loads(out)["rows"]}
        assert set(rows) == {"checkout-v2", "a/b"}
        assert all(row["status"] == "planned" for row in rows.values())
        assert flush(root, "test")["state"] == "committed"
        # after the story is delivered the states are live
        deliver(root, "S-7.01")
        code, out, err = vsdd(root, "list", "flag", "--json")
        assert code == 0, out + err
        rows = {row["id"]: row for row in json_loads(out)["rows"]}
        assert all(row["status"] == "live" for row in rows.values())


class TestR4PlacementsRefused:
    def test_r4_each_beside_the_accepted_record(self, tmp_path):
        root = make_project(tmp_path)
        write_story(root)
        write_record(root)  # the accepted record beside every refusal
        # a key over the name limit: its record can only exist shorter, at
        # 252 a's (255 bytes with .md), never at the key's own path
        oversize = "a" * 253
        _plant(root, f".factory/stories/flags/{'a' * 252}.md", oversize)
        # a stem that is not canonical
        _plant(root, ".factory/stories/flags/a b.md", "a b")
        _plant(root, ".factory/stories/flags/x%2f.md", "x/y")
        _plant(root, ".factory/stories/flags/%61.md", "a")
        # a record in a subdirectory
        _plant(root, ".factory/stories/flags/deep/foo.md", "Foo")
        # foo.md holding Foo
        _plant(root, ".factory/stories/flags/foo.md", "Foo")
        code, out, err = vsdd(root, "validate", "--json")
        assert code == 1, out + err
        payload = json_loads(out)
        assert payload["ok"] is False
        problems = payload["problems"]
        codes = {problem["code"] for problem in problems}
        # every misplacement is named, loudly; the non-canonical stems are
        # id_mismatch, and the two a record-store cannot place are also
        # named by the lock (loud, never False)
        assert codes <= {
            "id_mismatch", "frontmatter_invalid", "unknown_artifact_path", "lock_unreadable",
        }, problems
        assert "id_mismatch" in codes
        named = {problem["path"] for problem in problems}
        for rel in (
            ".factory/stories/flags/a b.md",
            ".factory/stories/flags/x%2f.md",
            ".factory/stories/flags/%61.md",
            ".factory/stories/flags/deep/foo.md",
            ".factory/stories/flags/foo.md",
        ):
            assert rel in named, (rel, problems)


class TestR5OversizeHasNoPath:
    def test_r5_rel_of_none_and_no_oserror(self, tmp_path):
        root = make_project(tmp_path)
        key = "a" * 300
        assert RC.rel_of(key) is None
        assert RC.rel_of("a" * 253) is None
        assert RC.rel_of(KEY) is not None
        # the record exists at the 252-a path; the key of 253 a's has no
        # path of its own, and validate refuses it without an OSError
        _plant(root, f".factory/stories/flags/{'a' * 252}.md", "a" * 253)
        code, out, err = vsdd(root, "validate", "--json")
        assert code == 1, out + err  # refused, never an OSError


class TestR6PathForSkips:
    def test_r6_path_for_answers_as_before(self):
        assert A.path_for("nope") is None
        assert A.path_for("ADR-001") == (
            "adr",
            ".factory/specs/architecture/decisions/ADR-001.md",
        )

    def test_r6_load_artifact_by_path_gives_the_key(self, tmp_path):
        root = make_project(tmp_path)
        rel = write_record(root)
        artifact = A.load_artifact(root, rel)
        assert artifact.id == KEY
        assert artifact.kind == "flag"
        # an encoded stem decodes to its key, whose characters the raw stem
        # cannot carry
        assert A.registry().kinds["flag"].id_of(".factory/stories/flags/a%2Fb.md") == "a/b"


class TestR7RecordRefusals:
    # one project per refusal row, the refusal named by its own code at its
    # own path, beside the accepted record (WR-flags-core-4: a lumped
    # assertion proved nothing once the first refusal drove the exit)
    def test_r7_a_record_at_a_path_that_is_not_its_stem(self, tmp_path):
        root = make_project(tmp_path)
        write_story(root)
        write_record(root)  # accepted first
        code, out, err = vsdd(root, "validate", "--json")
        assert code == 0, out + err
        _plant(root, ".factory/stories/flags/checkoutv2.md", KEY)
        code, out, err = vsdd(root, "validate", "--json")
        assert code == 1, out + err
        payload = json_loads(out)
        assert any(
            "checkoutv2" in problem["path"] and problem["code"] == "id_mismatch"
            for problem in payload["problems"]
        ), payload["problems"]

    def test_r7_a_written_status_the_row_does_not_allow(self, tmp_path):
        root = make_project(tmp_path)
        write_story(root)
        write_record(root)  # accepted first
        code, out, err = vsdd(root, "validate", "--json")
        assert code == 0, out + err
        _plant(root, ".factory/stories/flags/status-live.md", KEY, status="live")
        code, out, err = vsdd(root, "validate", "--json")
        assert code == 1, out + err
        payload = json_loads(out)
        assert any(
            "status-live" in problem["path"] and problem["code"] == "frontmatter_invalid"
            and "status must be one of" in problem["message"]
            for problem in payload["problems"]
        ), payload["problems"]

    def test_r7_the_default_must_be_a_quoted_string(self, tmp_path):
        root = make_project(tmp_path)
        write_story(root)
        write_record(root)  # the quoted form, accepted first
        code, out, err = vsdd(root, "validate", "--json")
        assert code == 0, out + err
        # an unquoted default: a TOML boolean where the row types a string
        _plant(root, ".factory/stories/flags/default-bare.md", KEY, default="false")
        code, out, err = vsdd(root, "validate", "--json")
        assert code == 1, out + err
        payload = json_loads(out)
        assert any(
            "default-bare" in problem["path"] and problem["code"] == "frontmatter_invalid"
            and "default" in problem["message"]
            for problem in payload["problems"]
        ), payload["problems"]

    def test_r7_a_record_over_the_size_cap(self, tmp_path):
        root = make_project(tmp_path)
        write_story(root)
        write_record(root)  # accepted first
        code, out, err = vsdd(root, "validate", "--json")
        assert code == 0, out + err
        # the record passes the cap in short lines, every one under the
        # 1,000-character line limit, so the size_cap the run names is the
        # kind's 2,000-byte cap and no other leg of the check (WR-flags-
        # core-4: one 3,000-character line trips the line limit instead,
        # and the test survives a broken max_bytes)
        _plant(root, ".factory/stories/flags/big.md", "big")
        big = root / ".factory/stories/flags/big.md"
        body = big.read_text(encoding="utf-8")
        big.write_text(body + ("x" * 900 + "\n") * 3, encoding="utf-8")
        code, out, err = vsdd(root, "validate", "--json")
        assert code == 1, out + err
        payload = json_loads(out)
        problems = [
            problem
            for problem in payload["problems"]
            if "big" in problem["path"] and problem["code"] == "size_cap"
        ]
        assert problems, payload["problems"]
        assert any(
            "would be" in problem["message"] and "the cap is 2,000" in problem["message"]
            for problem in problems
        ), problems


class TestR8StatesByHand:
    def test_r8_the_matrix(self, tmp_path):
        root = make_project(tmp_path)
        write_story(root, "S-7.01", flag="checkout-v2")  # ships behind the flag
        write_story(root, "S-7.02", flag="checkout-v2", flag_change="enable")
        write_story(root, "S-7.03", flag="checkout-v2", flag_change="remove")
        write_story(root, "S-7.04", flag="withdraw-key", flag_change="withdraw")
        inherited = write_record(root, "inherited", origin="inherited")
        write_record(root, "unowned", story="S-7.09")
        write_record(root, "checkout-v2", story="S-7.01")
        write_record(root, "withdraw-key", story="S-7.04")
        assert RC.state(root, _frontmatter(root, inherited)) == "live"
        assert RC.state(
            root, _frontmatter(root, ".factory/stories/flags/checkout-v2.md")
        ) == "planned"
        # not delivered: planned
        assert RC.state(root, _frontmatter(root, ".factory/stories/flags/unowned.md")) == "planned"
        # the owner delivered: live
        deliver(root, "S-7.01")
        assert RC.state(root, _frontmatter(root, ".factory/stories/flags/checkout-v2.md")) == "live"
        # an enable delivered, no remove delivered: live
        deliver(root, "S-7.02")
        assert RC.state(root, _frontmatter(root, ".factory/stories/flags/checkout-v2.md")) == "live"
        # a delivered remove: removed; a withdraw not yet delivered: planned
        deliver(root, "S-7.03")
        assert RC.state(
            root, _frontmatter(root, ".factory/stories/flags/checkout-v2.md")
        ) == "removed"
        assert RC.state(
            root, _frontmatter(root, ".factory/stories/flags/withdraw-key.md")
        ) == "planned"
        # a delivered withdraw: removed
        deliver(root, "S-7.04")
        assert RC.state(
            root, _frontmatter(root, ".factory/stories/flags/withdraw-key.md")
        ) == "removed"

    def test_r8_behind_and_removes(self):
        assert RC.behind({"flag": "x"}) is True
        assert RC.behind({"flag": "x", "flag_change": "enable"}) is False
        assert RC.behind({}) is False
        assert RC.removes({"flag": "x", "flag_change": "remove"}) is True
        assert RC.removes({"flag": "x", "flag_change": "withdraw"}) is True
        assert RC.removes({"flag": "x", "flag_change": "enable"}) is False
        assert RC.removes({"flag": "x"}) is False


class TestR9Lock:
    def test_r9_artifact_locked_through_the_states(self, tmp_path):
        root = make_project(tmp_path)
        write_story(root, "S-7.03", flag="checkout-v2", flag_change="remove")
        write_story(root, "S-7.04", flag="a/b", flag_change="withdraw")
        write_record(root, "checkout-v2", story="S-7.03")
        write_record(root, "a/b", story="S-7.04")
        tidy = root / ".factory/stories/flags/checkout-v2.md"
        encoded = root / ".factory/stories/flags/a%2Fb.md"
        assert decisions.artifact_locked(root, tidy) is False
        assert decisions.artifact_locked(root, encoded) is False
        deliver(root, "S-7.03")
        assert decisions.artifact_locked(root, tidy) is True
        assert decisions.artifact_locked(root, encoded) is False
        deliver(root, "S-7.04")
        assert decisions.artifact_locked(root, encoded) is True
        # a project-relative spelling answers the same
        assert decisions.artifact_locked(root, ".factory/stories/flags/a%2Fb.md") is True


class TestR10CorruptRecordsAreLoud:
    def test_r10_an_unreadable_story_is_storecorrupt(self, tmp_path):
        root = make_project(tmp_path)
        write_record(root, "checkout-v2", story="S-7.01")
        story = write_story(root)
        (root / story).write_bytes(b"\xff\xfe\x00not utf8")
        with pytest.raises(StoreCorrupt):
            RC.state(root, {"id": "checkout-v2"})
        with pytest.raises(StoreCorrupt):
            RC.removed(root, "checkout-v2")
        with pytest.raises(StoreCorrupt):
            RC.frozen(root, ".factory/stories/flags/checkout-v2.md")

    def test_r10_the_context_feed_notes_an_unreadable_story(self, tmp_path):
        # the listing's feed: the call's context supplies the story entries
        # and the delivery fact; an unreadable story is noted for the caller
        # (`list flag` names it and exits 1), and the answer is computed,
        # not a fault (WR-flags-core-10)
        root = make_project(tmp_path)
        write_record(root, "checkout-v2", story="S-7.01")
        story = write_story(root)
        (root / story).write_bytes(b"\xff\xfe\x00not utf8")
        from vsdd.state import catalogue

        ctx = catalogue.Context(root)
        unreadable = [entry.rel for entry in ctx.stories if not entry.readable]
        assert unreadable, "the broken story is unreadable in the index"
        entry = next(one for one in ctx.by_kind["flag"] if one.id == "checkout-v2")
        status = catalogue.status(root, entry, ctx)
        assert status in ("planned", "live", "removed")
        assert set(unreadable) <= set(ctx.deps)
        # fed the context's stories whole, unreadable among them, the
        # reader answers (an unreadable entry's empty frontmatter matches
        # no key); the predicate notes it, as above (WR-flags-core-C1-3)
        answer = RC.state(
            root, {"id": "checkout-v2"}, stories=ctx.stories, story_done=ctx.story_done
        )
        assert answer in ("planned", "live", "removed")

    def test_r10_the_flag_state_docstring_tells_the_faults_apart(self):
        # WR-flags-core-C1-3: a StoreCorrupt out of RC.state (an unparsable
        # closure through ctx.story_done) is not one a caller's rule takes
        # as lock_unreadable - it leaves catalogue.status as the StoreError
        # that docstring names; lock_unreadable belongs to the lock path
        from vsdd.state import catalogue

        doc = inspect.getdoc(catalogue._flag_state)
        assert "catalogue.status" in doc
        assert "StoreError" in doc
        assert "lock_unreadable" in doc
        assert "the caller's rule takes" not in doc

    def test_r10_an_unparsable_closure_is_storecorrupt(self, tmp_path):
        root = make_project(tmp_path)
        write_record(root, "checkout-v2", story="S-7.01")
        deliver(root, "S-7.01")
        closure = root / ".factory/cycles/product-1/units/story.S-7.01.json"
        if not closure.is_file():
            candidates = sorted((root / ".factory/cycles").glob("*/units/*.json"))
            assert candidates, "the delivery closure lives somewhere"
            closure = candidates[0]
        closure.write_text("{ not json", encoding="utf-8")
        with pytest.raises(StoreCorrupt):
            RC.state(root, {"id": "checkout-v2", "story": "S-7.01"})


class TestR11EncodedForm:
    def test_r11_encoded_form_by_hand(self):
        cases = {
            "Checkout-V2": "checkout_v2",
            "a..b__c": "a_b_c",
            "_x_": "x",
            "a/b c": "a_b_c",
            "é": "",
        }
        for key, encoded in cases.items():
            assert RC.encoded_form(key) == encoded, key


# ----------------------------------------------------------------- helpers ---


def json_loads(out: str) -> dict:
    import json

    return json.loads(out)


def json_ok(out: str) -> bool:
    return json_loads(out)["ok"] is True


def _plant(root, rel: str, key: str, *, extra: str = "", pad: int = 0,
           status: str = "active", default: str = '"false"') -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    body = (
        f"---\nid: \"{key}\"\ntitle: R\nstatus: {status}\ntype: boolean\ndefault: {default}\n"
        f"origin: new\nlifetime: temporary\n{extra}---\n\nWhat the flag controls.\n"
    )
    if pad:
        body += "x" * pad + "\n"
    path.write_text(body, encoding="utf-8")


def _frontmatter(root, rel: str) -> dict:
    from vsdd.frontmatter import split

    frontmatter, _body = split((root / rel).read_text(encoding="utf-8"))
    return frontmatter
