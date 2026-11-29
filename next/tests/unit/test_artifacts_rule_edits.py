"""``vsdd.hooks.edits.result`` (plan artifacts-rule 3.1, tests ``e::``): the
text a ``Write`` or ``Edit`` leaves, every row of 3.1's table or the code it
refuses with; the two normalising rows the platform probe measured; and 300
seeded edits against a second implementation written from the plan's
sentences (``e::second``). The platform has no MultiEdit tool (PR9-tools-2),
so none is modelled."""

from __future__ import annotations

import random

import pytest

from vsdd.hooks.edits import CODES, EditUnreadable, result
from vsdd.hooks.model import ContextUnavailable


def write_call(content, file_path="/tmp/x.md"):
    return {"file_path": file_path, "content": content}


def edit_call(file_path, old, new, replace_all=None):
    call = {"file_path": str(file_path), "old_string": old, "new_string": new}
    if replace_all is not None:
        call["replace_all"] = replace_all
    return call


class TestPaths:
    """3.1, every row: the text, or the code."""

    def test_write_returns_the_content(self, tmp_path):
        target = tmp_path / "new.md"
        assert result("Write", write_call("# Hello\n"), target) == "# Hello\n"

    def test_write_content_missing_or_not_a_string(self, tmp_path):
        with pytest.raises(EditUnreadable) as exc:
            result("Write", {"file_path": "x"}, tmp_path)
        assert exc.value.code == "bad_input"
        with pytest.raises(EditUnreadable) as exc:
            result("Write", write_call(b"bytes"), tmp_path)
        assert exc.value.code == "bad_input"

    def test_edit_single_occurrence(self, tmp_path):
        target = tmp_path / "doc.md"
        target.write_text("alpha beta gamma\n", encoding="utf-8")
        text = result("Edit", edit_call(target, "beta", "BETA"), target)
        assert text == "alpha BETA gamma\n"

    def test_edit_replace_all(self, tmp_path):
        target = tmp_path / "doc.md"
        target.write_text("aXbXc", encoding="utf-8")
        text = result("Edit", edit_call(target, "X", "Y", replace_all=True), target)
        assert text == "aYbYc"

    def test_edit_twice_without_replace_all_is_ambiguous(self, tmp_path):
        target = tmp_path / "doc.md"
        target.write_text("aXbXc", encoding="utf-8")
        with pytest.raises(EditUnreadable) as exc:
            result("Edit", edit_call(target, "X", "Y"), target)
        assert exc.value.code == "old_ambiguous"

    def test_edit_field_faults(self, tmp_path):
        target = tmp_path / "doc.md"
        target.write_text("text\n", encoding="utf-8")
        for call, code in (
            ({"file_path": str(target)}, "bad_input"),
            (edit_call(target, 3, "y"), "bad_input"),
            (edit_call(target, "text", None), "bad_input"),
            (edit_call(target, "text", "y", replace_all="yes"), "bad_input"),
            (edit_call(target, "", "y"), "old_empty"),
            (edit_call(target, "absent", "y"), "old_absent"),
        ):
            with pytest.raises(EditUnreadable) as exc:
                result("Edit", call, target)
            assert exc.value.code == code, call

    def test_edit_target_faults(self, tmp_path):
        target = tmp_path / "doc.md"
        target.write_text("text\n", encoding="utf-8")
        (tmp_path / "adir").mkdir()
        (tmp_path / "raw.bin").write_bytes(b"\xff\xfe\xfa\n")
        with pytest.raises(EditUnreadable) as none_exc:
            result("Edit", edit_call(tmp_path / "gone.md", "a", "b"), None)
        assert none_exc.value.code == "no_file"
        with pytest.raises(EditUnreadable) as missing:
            result("Edit", edit_call(tmp_path / "gone.md", "a", "b"), tmp_path / "gone.md")
        assert missing.value.code == "no_file"
        with pytest.raises(EditUnreadable) as directory:
            result("Edit", edit_call(tmp_path / "adir", "a", "b"), tmp_path / "adir")
        assert directory.value.code == "file_unreadable"
        with pytest.raises(EditUnreadable) as binary:
            result("Edit", edit_call(tmp_path / "raw.bin", "a", "b"), tmp_path / "raw.bin")
        assert binary.value.code == "file_unreadable"

    def test_another_tool(self, tmp_path):
        with pytest.raises(EditUnreadable) as exc:
            result("NotebookEdit", {"notebook_path": "x", "content": "y"}, tmp_path)
        assert exc.value.code == "not_an_edit"
        with pytest.raises(EditUnreadable) as multi:
            result("MultiEdit", {"file_path": "x", "edits": []}, tmp_path)
        assert multi.value.code == "not_an_edit"

    def test_input_no_mapping(self, tmp_path):
        with pytest.raises(EditUnreadable) as exc:
            result("Write", ["not", "a", "mapping"], tmp_path)
        assert exc.value.code == "bad_input"

    def test_codes_are_the_whole_table(self):
        assert set(CODES) == {
            "not_an_edit",
            "bad_input",
            "no_file",
            "file_unreadable",
            "old_empty",
            "old_absent",
            "old_ambiguous",
            "unnormalized",
        }


class TestExamples:
    """Worked cases by hand, the plan's row: aXbXc."""

    def test_ambiguous_then_replace_all_then_empty(self, tmp_path):
        target = tmp_path / "doc.md"
        target.write_text("aXbXc", encoding="utf-8")
        with pytest.raises(EditUnreadable) as exc:
            result("Edit", edit_call(target, "X", "Y"), target)
        assert exc.value.code == "old_ambiguous"
        assert result("Edit", edit_call(target, "X", "Y", replace_all=True), target) == "aYbYc"
        target.write_text("aXbXc", encoding="utf-8")
        assert result("Edit", edit_call(target, "b", ""), target) == "aXXc"

    def test_second_edit_matches_only_the_first_output(self, tmp_path):
        """Two Edits in sequence: the second is judged against the text the
        first left."""
        target = tmp_path / "doc.md"
        target.write_text("aa\n", encoding="utf-8")
        first = result("Edit", edit_call(target, "aa", "ab"), target)
        target.write_text(first, encoding="utf-8")
        assert result("Edit", edit_call(target, "ab", "ba"), target) == "ba\n"

    def test_crlf_target_matched_folded_written_back(self, tmp_path):
        target = tmp_path / "win.md"
        target.write_bytes(b"a\r\nb\r\nc\r\n")
        text = result("Edit", edit_call(target, "a\nb", "x\ny"), target)
        assert text == "x\r\ny\r\nc\r\n"

    def test_crlf_with_crlf_old_string(self, tmp_path):
        target = tmp_path / "win.md"
        target.write_bytes(b"a\r\nb\r\nc\r\n")
        text = result("Edit", edit_call(target, "a\r\nb", "x\r\ny"), target)
        assert text == "x\r\ny\r\nc\r\n"

    def test_lf_target_is_untouched(self, tmp_path):
        target = tmp_path / "unix.md"
        target.write_text("a\nb\nc\n", encoding="utf-8")
        assert result("Edit", edit_call(target, "b", "x"), target) == "a\nx\nc\n"

    def test_quote_folding_applies_and_restyles(self, tmp_path):
        target = tmp_path / "curly.md"
        target.write_text("it’s here\n", encoding="utf-8")
        text = result("Edit", edit_call(target, "it's here", "it's gone"), target)
        assert text == "it’s gone\n"

    def test_curly_old_string_on_straight_file_is_unmeasured(self, tmp_path):
        """A curly old_string matched on a straight file: the direction the
        probe did not measure, refused (WR-artifacts-rule-15)."""
        target = tmp_path / "straight.md"
        target.write_text("it's here\n", encoding="utf-8")
        with pytest.raises(EditUnreadable) as exc:
            result("Edit", edit_call(target, "it’s here", "it’s gone"), target)
        assert exc.value.code == "unnormalized"

    def test_crlf_and_quotes_together(self, tmp_path):
        target = tmp_path / "both.md"
        target.write_bytes("he said “run”\r\nagain\r\n".encode("utf-8"))
        text = result("Edit", edit_call(target, 'he said "run"', "ok"), target)
        assert text == "ok\r\nagain\r\n"

    def test_non_overlapping_replace_all(self, tmp_path):
        """The hand case of e::second: 'aaa' with 'aa' consumed without
        overlap (WR-artifacts-rule-7; the break counts overlapping
        matches)."""
        target = tmp_path / "overlap.md"
        target.write_text("aaa", encoding="utf-8")
        assert result("Edit", edit_call(target, "aa", "X", replace_all=True), target) == "Xa"
        target.write_text("aaaa", encoding="utf-8")
        with pytest.raises(EditUnreadable) as exc:
            result("Edit", edit_call(target, "aa", "X"), target)
        assert exc.value.code == "old_ambiguous"  # two non-overlapping, not three

    def test_mixed_line_ends_are_unmeasured(self, tmp_path):
        """A file mixing CRLF and lone LF would be rewritten all-CRLF, a
        whole-file rewrite the model does not measure (WR-artifacts-rule-15)."""
        target = tmp_path / "mixed.md"
        target.write_bytes(b"a\r\nb\nc\r\n")
        with pytest.raises(EditUnreadable) as exc:
            result("Edit", edit_call(target, "b", "x"), target)
        assert exc.value.code == "unnormalized"
        with pytest.raises(EditUnreadable) as exc:
            result("Edit", edit_call(target, "a", "x", replace_all=True), target)
        assert exc.value.code == "unnormalized"

    def test_new_without_the_family_quote_is_computed_as_written(self, tmp_path):
        """A replaced span holding opening quotes with a new_string that
        holds no quote of the family: the model computes it exactly
        (WR-artifacts-rule-15)."""
        target = tmp_path / "opening.md"
        target.write_text("say “hello\n", encoding="utf-8")
        assert result("Edit", edit_call(target, 'say "hello', "ok"), target) == "ok\n"
        # a span with both members of its family is measured the same way
        target.write_text("say “hello” now\n", encoding="utf-8")
        assert result("Edit", edit_call(target, 'say "hello" now', "ok"), target) == "ok\n"

    def test_closing_only_span_straight_new_in_opening_position_is_unmeasured(self, tmp_path):
        """A span holding only the closing form of a family: a straight quote
        of new_string in an opening position is unmeasured, for the
        single and the double family (WR-artifacts-rule-15)."""
        target = tmp_path / "closing.md"
        target.write_text("it’s here\n", encoding="utf-8")
        with pytest.raises(EditUnreadable) as exc:
            result("Edit", edit_call(target, "it's here", "it's 'here'"), target)
        assert exc.value.code == "unnormalized"
        target = tmp_path / "closing-double.md"
        target.write_text("he said ”run”\n", encoding="utf-8")
        with pytest.raises(EditUnreadable) as exc:
            result("Edit", edit_call(target, 'he said "run"', 'he said "walk"'), target)
        assert exc.value.code == "unnormalized"

    def test_straight_quotes_in_closing_positions_take_the_closing_form(self, tmp_path):
        """The placement rule's computed row: over a span the family is
        curly in, every straight quote of new_string after a letter, a digit
        or punctuation other than an opening bracket takes the closing form
        (WR-artifacts-rule-15)."""
        target = tmp_path / "apos.md"
        target.write_text("it’s here\n", encoding="utf-8")
        assert result("Edit", edit_call(target, "it's here", "it's gone"), target) == "it’s gone\n"
        target = tmp_path / "paren.md"
        target.write_text("(see ”note”)\n", encoding="utf-8")
        text = result("Edit", edit_call(target, '(see "note")', 'x.y"z'), target)
        assert text == "x.y”z\n"

    def test_both_member_span_with_straight_new_is_unmeasured(self, tmp_path):
        """A span holding both members of a family with a straight quote of
        that family in new_string: the straight quote stands after whitespace
        here, an opening position the model refuses (WR-artifacts-rule-15)."""
        target = tmp_path / "both-single.md"
        target.write_text("say ‘hi’ now", encoding="utf-8")
        with pytest.raises(EditUnreadable) as exc:
            result("Edit", edit_call(target, "say 'hi' now", "say 'yo' now"), target)
        assert exc.value.code == "unnormalized"
        target = tmp_path / "both-double.md"
        target.write_text("say “hi” now", encoding="utf-8")
        with pytest.raises(EditUnreadable) as exc:
            result("Edit", edit_call(target, 'say "hi" now', 'say "yo" now'), target)
        assert exc.value.code == "unnormalized"

    def test_straight_new_at_the_start_of_new_string_is_unmeasured(self, tmp_path):
        """An opening position at the very start of new_string: a straight
        quote there is unmeasured, as after whitespace or a bracket
        (WR-artifacts-rule-15)."""
        target = tmp_path / "start.md"
        target.write_text("say ‘hi’ now", encoding="utf-8")
        with pytest.raises(EditUnreadable) as exc:
            result("Edit", edit_call(target, "say 'hi' now", "'yo' now"), target)
        assert exc.value.code == "unnormalized"

    def test_straight_new_after_an_opening_bracket_is_unmeasured(self, tmp_path):
        """An opening position after an opening bracket: a straight quote
        there is unmeasured (WR-artifacts-rule-15)."""
        target = tmp_path / "bracket.md"
        target.write_text("x ”a”\n", encoding="utf-8")
        with pytest.raises(EditUnreadable) as exc:
            result("Edit", edit_call(target, 'x "a"', '("b"'), target)
        assert exc.value.code == "unnormalized"

    def test_straight_quote_outside_the_span_family_is_kept_as_written(self, tmp_path):
        """A straight quote of a family the replaced span does not hold in
        curly form is no placement question: new_string is computed as
        written, the family condition of the rule (WR-artifacts-rule-15)."""
        target = tmp_path / "family.md"
        target.write_text("it’s here\n", encoding="utf-8")
        text = result("Edit", edit_call(target, "it's here", 'it is "x"'), target)
        assert text == 'it is "x"\n'


class TestClosed:
    """5.1: every refusal is the typed code, never a leaked exception."""

    @pytest.mark.parametrize(
        "tool, tool_input, target",
        [
            ("Write", {"file_path": "x"}, None),
            ("Write", {"content": None}, None),
            ("Edit", {"file_path": "x"}, None),
            ("Edit", {"old_string": "a", "new_string": "b"}, "/nonexistent/no/file.md"),
            ("Bash", {"command": "x"}, None),
            ("Edit", [], None),
        ],
    )
    def test_only_edit_unreadable_leaves(self, tool, tool_input, target):
        with pytest.raises(EditUnreadable) as exc:
            result(tool, tool_input, target)
        assert exc.value.code in CODES
        assert exc.value.message
        assert isinstance(exc.value, ContextUnavailable)


class _Reference:
    """A second implementation of the edit model's rule, written from the
    spec's sentences (rules/artifacts.md, the ``edit_unmeasured`` row) and
    not from the product's code, for e::second."""

    @staticmethod
    def apply(text, old, new, replace_all):
        crlf = "\r\n" in text
        work = text.replace("\r\n", "\n") if crlf else text
        needle = old.replace("\r\n", "\n") if crlf else old
        positions = _Reference._find(work, needle)
        replacement = new
        if not positions:
            folded = str.maketrans("’‘“”", "''\"\"")
            positions = _Reference._find(work.translate(folded), needle.translate(folded))
            if positions:
                # the placement rule: the refusal answers before the
                # ambiguity of the matched span, as the code orders it
                span = work[positions[0] : positions[0] + len(needle)]
                ruled = _Reference._placement_rule(span, new)
                if ruled == "unnormalized":
                    return "unnormalized"
                replacement = ruled
        if not positions:
            return "old_absent"
        if not replace_all and len(positions) > 1:
            return "old_ambiguous"
        head = 0
        parts = []
        for start in positions:
            parts.append(work[head:start])
            parts.append(replacement)
            head = start + len(needle)
        parts.append(work[head:])
        joined = "".join(parts)
        return joined.replace("\n", "\r\n") if crlf else joined

    @staticmethod
    def _placement_rule(span, new):
        """For a family the span holds in curly form, a straight quote of
        ``new`` in a closing position — after a letter, a digit, or
        punctuation other than an opening bracket — takes the closing form;
        one in an opening position — the start of ``new``, after whitespace,
        or after an opening bracket — refuses the call; a ``new`` with no
        straight quote of the family is computed as written; and a span with
        no curly member of either family was matched by a curly ``old_string``
        on a straight file, which refuses too."""
        if not any(member in span for member in "‘’“”"):
            return "unnormalized"
        mapping = {}
        for straight, opener, closer in (("'", "‘", "’"), ('"', "“", "”")):
            if straight not in new or (opener not in span and closer not in span):
                continue
            for index, char in enumerate(new):
                if char == straight and (
                    index == 0 or new[index - 1].isspace() or new[index - 1] in "([{"
                ):
                    return "unnormalized"
            mapping[ord(straight)] = closer
        return new.translate(mapping) if mapping else new

    @staticmethod
    def _find(text, old):
        found = []
        start = 0
        while True:
            index = text.find(old, start)
            if index < 0:
                return found
            found.append(index)
            start = index + len(old)


class TestSecond:
    """300 seeded edits against the second implementation."""

    def test_three_hundred_seeded_edits(self, tmp_path):
        rng = random.Random(20261128)
        # the doubled letters seed overlapped matches, whose counting is
        # part of the model (WR-artifacts-rule-7); the quote shares seed the
        # placement rule's outcomes: an old_string from the stored body's
        # curly span folded to straight, a straight quote injected into
        # new_string in an opening or a closing position, and a curly
        # old_string over an all-straight span (WR-artifacts-rule-C2-1)
        alphabet = ["a", "b", "c", "\n", "’", "'", '"', "“", "‘", "”", "aa", "aaa"]
        folds = str.maketrans("’‘“”", "''\"\"")
        target = tmp_path / "seed.md"
        agreed = 0  # real replacements only: a code is a refusal, not an agreement
        opening_refused = closing_computed = straight_refused = 0
        for _ in range(300):
            body = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 12))).replace(
                "\r\n", "\n"
            )
            crlf = rng.random() < 0.3
            stored = body.replace("\n", "\r\n") if crlf else body
            target.write_text(stored, encoding="utf-8", newline="")
            roll = rng.random()
            tag = "plain"
            old = new = None
            curly_spots = [i for i, ch in enumerate(body) if ch in "’‘“”"]
            if curly_spots and roll < 0.75:
                # the quote row: an old_string of a curly span of the stored
                # body, folded to straight, so the placement rule is engaged
                at = rng.choice(curly_spots)
                old = body[
                    max(0, at - rng.randint(0, 2)) : min(len(body), at + rng.randint(1, 3))
                ].translate(folds)
                family = "'" if body[at] in "’‘" else '"'
                new = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 4)))
                pour = rng.random()
                if pour < 0.34:
                    # an opening position: the start, after whitespace, or
                    # after an opening bracket
                    spots = [0] + [
                        i + 1 for i, ch in enumerate(new) if ch.isspace() or ch in "([{"
                    ]
                    at2 = rng.choice(spots)
                    new = new[:at2] + family + new[at2:]
                    tag = "opening"
                elif pour < 0.67:
                    # a closing position: after a letter or a digit
                    spots = [i + 1 for i, ch in enumerate(new) if ch.isalnum()]
                    if spots:
                        at2 = rng.choice(spots)
                        new = new[:at2] + family + new[at2:]
                    else:
                        new = "z" + family + new
                    tag = "closing"
                # else: new carries no quote of the family — computed as written
            elif roll < 0.85 and any(ch in body for ch in "'\""):
                # a curly old_string over an all-straight span of the body:
                # the matched span holds no curly member, refused
                spots = [i for i, ch in enumerate(body) if ch in "'\""]
                at = rng.choice(spots)
                win = body[
                    max(0, at - rng.randint(0, 2)) : min(len(body), at + rng.randint(1, 3))
                ]
                if not any(ch in win for ch in "’‘“”"):
                    i2 = next(i for i, ch in enumerate(win) if ch in "'\"")
                    curly_of = {"'": "’", '"': "”"}[win[i2]]
                    old = win[:i2] + curly_of + win[i2 + 1 :]
                    new = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 4)))
                    tag = "straight"
            if old is None:
                old = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 4)))
                new = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 4)))
            replace_all = rng.random() < 0.5
            try:
                got = result("Edit", edit_call(target, old, new, replace_all=replace_all), target)
            except EditUnreadable as exc:
                got = exc.code
            want = _Reference.apply(stored, old, new, replace_all)
            assert got == want, (stored, old, new, replace_all)
            real = got not in CODES
            if real:
                agreed += 1
            if tag == "opening" and got == "unnormalized":
                opening_refused += 1
            elif tag == "closing" and real:
                closing_computed += 1
            elif tag == "straight" and got == "unnormalized":
                straight_refused += 1
        assert agreed > 120  # the seeds reach real replacements, not only refusals
        # the placement rule's outcomes are each reached, not missed by luck
        assert opening_refused >= 30, opening_refused
        assert closing_computed >= 30, closing_computed
        assert straight_refused >= 8, straight_refused
