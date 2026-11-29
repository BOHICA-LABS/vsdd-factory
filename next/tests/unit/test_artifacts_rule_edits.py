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

    def test_quote_folding_is_symmetric(self, tmp_path):
        """A curly old_string on a straight file matches too, and the file's
        straight style is kept."""
        target = tmp_path / "straight.md"
        target.write_text("it's here\n", encoding="utf-8")
        assert result("Edit", edit_call(target, "it’s here", "it’s gone"), target) == (
            "it's gone\n"
        )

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

    def test_opening_only_quote_span_is_unmeasured(self, tmp_path):
        """A span holding only opening quotes: which form new's quote takes
        is unmeasured, the restyle adopting closing forms only
        (WR-artifacts-rule-15)."""
        target = tmp_path / "opening.md"
        target.write_text("say “hello\n", encoding="utf-8")
        with pytest.raises(EditUnreadable) as exc:
            result("Edit", edit_call(target, 'say "hello', "ok"), target)
        assert exc.value.code == "unnormalized"
        # a span with both members of its family is measured
        target.write_text("say “hello” now\n", encoding="utf-8")
        assert result("Edit", edit_call(target, 'say "hello" now', "ok"), target) == "ok\n"

    def test_both_member_span_with_straight_new_is_unmeasured(self, tmp_path):
        """A span holding both members of a family with a straight quote of
        that family in new_string: which form each straight quote takes is
        unmeasured — the restyle would write the closing form everywhere
        (WR-artifacts-rule-15)."""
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
    """A second implementation of 3.1's sentences, for e::second."""

    @staticmethod
    def apply(text, old, new, replace_all):
        crlf = "\r\n" in text
        work = text.replace("\r\n", "\n") if crlf else text
        needle = old.replace("\r\n", "\n") if crlf else old
        positions = _Reference._find(work, needle)
        quoted = False
        replacement = new
        if not positions:
            folded_text = work.translate(str.maketrans("’‘“”", "''\"\""))
            positions = _Reference._find(folded_text, needle.translate(str.maketrans("’‘“”", "''\"\"")))
            quoted = bool(positions)
        if not positions:
            return "old_absent"
        if not replace_all and len(positions) > 1:
            return "old_ambiguous"
        if quoted:
            span = work[positions[0] : positions[0] + len(needle)]
            if ("‘" in span and '"' in new) or ("“" in span and '"' in new):
                return "unnormalized"
            if ("‘" in span and "’" not in span) or ("“" in span and "”" not in span):
                return "unnormalized"
            mapping = {}
            if "’" in span and "'" not in span:
                mapping[ord("'")] = "’"
            elif "'" in span and "’" not in span:
                mapping[ord("’")] = "'"
            if "”" in span and '"' not in span:
                mapping[ord('"')] = "”"
            elif '"' in span and "”" not in span:
                mapping[ord("”")] = '"'
            replacement = new.translate(mapping)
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
        # part of the model (WR-artifacts-rule-7)
        alphabet = ["a", "b", "c", "\n", "’", "'", '"', "“", "aa", "aaa"]
        target = tmp_path / "seed.md"
        agreed = 0
        for _ in range(300):
            body = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 12))).replace(
                "\r\n", "\n"
            )
            crlf = rng.random() < 0.3
            stored = body.replace("\n", "\r\n") if crlf else body
            target.write_text(stored, encoding="utf-8", newline="")
            old = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 4)))
            new = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 4)))
            replace_all = rng.random() < 0.5
            try:
                got = result("Edit", edit_call(target, old, new, replace_all=replace_all), target)
            except EditUnreadable as exc:
                got = exc.code
            want = _Reference.apply(stored, old, new, replace_all)
            assert got == want, (stored, old, new, replace_all)
            if isinstance(got, str):
                agreed += 1
        assert agreed > 150  # the seeds reach real replacements, not only refusals
