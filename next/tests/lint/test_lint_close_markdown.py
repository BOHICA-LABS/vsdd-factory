"""T5, T6: the Markdown readers on the stated grammar of decision D6
(WR-lint-15), a clause a case, and the inputs the readers must not raise on
(lint-close.md section 7).

The clause numbers below are D6's: (1) tabs expand to 4-column stops; (2) a
block quote's ``>`` and a list item's content column are stripped and the
content read as blocks of its own, to any depth, by a loop; (4) an ATX
heading is a block; (5) a fence opens indented at most 3 and closes on a run
of its character, at least as long, indented at most 3; (6) indented code is
4 columns inside its container and never interrupts a paragraph; (7) an HTML
comment block; (8) inline, the first backtick run opens a span, literal to
the next run of equal length; (9) a reference definition is read only at a
paragraph's start; (10) link text balances brackets.
"""

from __future__ import annotations

import importlib.util
import random
import unittest

NEXT = __import__("pathlib").Path(__file__).resolve().parents[2]

_sl_spec = importlib.util.spec_from_file_location(
    "vsdd_sl_markdown", NEXT / "tests" / "lint" / "shipped_lint.py"
)
assert _sl_spec is not None
SL = importlib.util.module_from_spec(_sl_spec)
_sl_spec.loader.exec_module(SL)


def spans(text: str) -> list:
    return list(SL.inline_spans(text))


class TestGrammarCases(unittest.TestCase):
    """T5: D6 (1) to (9), a case each, with CommonMark's answer."""

    def test_1_tabs_expand_to_four_column_stops(self):
        # A tab mid-line advances to the next 4-column stop; a leading tab is
        # 4 columns, and a 4-column line is indented code.
        assert spans("before\tafter `vsdd one`") == ["vsdd one"]
        assert spans("\tcode, not prose") == []
        # A leading tab makes the line indented code: its spans hide.
        assert spans("\t`vsdd hidden`") == []

    def test_2_block_quotes_are_stripped_and_read(self):
        assert spans("> quoted `vsdd one`") == ["vsdd one"]
        # To any depth, by a loop:
        text = "> level one `vsdd a`\n>> level two `vsdd b`\n>>> level three `vsdd c`\n"
        assert spans(text) == ["vsdd a", "vsdd b", "vsdd c"]
        # The stripping ends the quoted paragraph: the unquoted line after a
        # quote opens a paragraph of its own, so its reference definition is
        # read. That is this grammar's answer, not CommonMark's: CommonMark's
        # lazy continuation joins the line to the open quoted paragraph, and
        # no definition would be read there (LC-3, case b).
        text = "> intro\n[d]: gone.md\nsee [d]\n"
        assert SL.link_targets(text) == ["gone.md"]

    def test_3_list_items_are_stripped_and_read(self):
        text = "- run `vsdd one`\n- run `vsdd two`\n"
        assert spans(text) == ["vsdd one", "vsdd two"]
        # The content column: a continuation line indented past the marker
        # belongs to the item; a marker of another width holds its own.
        text = "* item `vsdd one`\n  cont `vsdd two`\n10. item `vsdd three`\n"
        assert spans(text) == ["vsdd one", "vsdd two", "vsdd three"]
        # The item's paragraph ends where its content ends: the unindented
        # line after an item opens a paragraph of its own, so its reference
        # definition is read. This too is the grammar's answer, not
        # CommonMark's lazy continuation's (LC-3, case c).
        text = "- item\n[d]: gone.md\nsee [d]\n"
        assert SL.link_targets(text) == ["gone.md"]

    def test_4_an_atx_heading_is_a_block(self):
        # A heading ends a paragraph: a span does not pair across it.
        text = "para `vsdd one`\n# Heading `vsdd two`\n"
        assert spans(text) == ["vsdd one", "vsdd two"]
        # The mechanism, not the accident: with the heading cut out of the
        # paragraph, the paragraph's odd opener never pairs and reads as no
        # span. Read as one running paragraph (the break), the opener would
        # pair with the closer past the heading and yield the merged span.
        text = "para `vsdd one\n# heading\nand now` end\n"
        assert spans(text) == []

    def test_5_fences_open_low_and_close_on_an_equal_or_longer_run(self):
        assert spans("~~~\n`vsdd hidden`\n~~~\n`vsdd out`") == ["vsdd out"]
        assert spans("````\n``` not a closer\n````\n`vsdd out`") == ["vsdd out"]
        # A shorter run closes a longer fence, so a bare 3-backtick line
        # inside a 4-run fence is content: the fence stays open and the
        # span after its true closer is read. Read with "at least 3" (the
        # break), the 3-run closes the fence and the 4-run reopens one that
        # swallows the last span.
        assert spans("````\n```\n````\n`vsdd out`") == ["vsdd out"]
        # A closer indented 4 is content, not a closer:
        assert spans("```\nstill inside\n     ```\n") == []
        # A fence indented at most 3 opens; indented 4 is code:
        assert spans("   ```\ninside\n```\n") == []
        assert spans("    ```\nnot a fence\n", ) == []

    def test_6_indented_code_is_four_columns_and_interrupts_nothing(self):
        assert spans("plain\n\n    `vsdd hidden`\n\nplain `vsdd out`") == ["vsdd out"]
        # Never interrupts a paragraph: the line continues the paragraph.
        text = "para\n    still para `vsdd one`"
        assert spans(text) == ["vsdd one"]

    def test_7_an_html_comment_block_is_taken_out(self):
        assert spans("<!-- `vsdd hidden` -->\n`vsdd out`") == ["vsdd out"]
        assert spans("<!--\nmulti line `vsdd hidden`\n-->\nafter `vsdd out`") == ["vsdd out"]
        # The comment's spans are not read at all: each comment block ends
        # its line, and only the prose between the blocks survives.
        assert spans("<!-- `a` -->\n`vsdd out`\n<!-- `b` -->") == ["vsdd out"]
        # The comment block ends the paragraph: an opener before it does not
        # pair with a closer after it. Read as one running paragraph (the
        # break), the two runs would pair and the comment would ride inside
        # the span, masked.
        assert spans("text `open\n<!-- x -->\nclose` end") == []

    def test_8_a_backtick_run_pairs_with_the_next_run_of_its_length(self):
        assert spans("a `one` b") == ["one"]
        # A shorter run inside is literal content; the first run wins.
        assert spans("a `one`` two` b") == ["one`` two"]
        # An escaped backtick opens no span.
        assert spans("a \\`not a span` b") == []

    def test_9_a_reference_definition_is_read_only_at_a_paragraphs_start(self):
        text = "[d]: real.md\n\nsee [d][]\n"
        assert SL.link_targets(text) == ["real.md"]
        # Mid-paragraph: no definition, so the shorthand has no target.
        text = "see [d]: gone.md\n\n[d]\n"
        assert SL.link_targets(text) == []


class TestLinkTargets(unittest.TestCase):
    """T5 (10): link text balances brackets -- two tests, one the mechanism."""

    def test_balanced_brackets_are_one_link(self):
        # The mechanism: an inner bracket opens a level, and the link's
        # destination survives it.
        assert SL.link_targets("a [outer [inner] word](t.md) end") == ["t.md"]

    def test_a_bracket_that_never_closes_names_no_target(self):
        assert SL.link_targets("unbalanced [a[b y") == []

    def test_inline_and_reference_links_but_none_from_a_fence(self):
        text = "an [inline](one.md) and a [ref][d] link\n\n[d]: two.md\n"
        assert SL.link_targets(text) == ["one.md", "two.md"]
        fenced = "```\n[ghost](fenced.md)\n```\nreal [one](real.md)\n"
        assert SL.link_targets(fenced) == ["real.md"]


class TestLC3OpenList(unittest.TestCase):
    """WR-lint-first-12: the six measured cases of the Markdown readers'
    open list (5.4, finding LC-3). Each case is what the grammar of D6
    answers; where CommonMark answers otherwise, the case says so. The forms
    pass the readers without a word -- they are unread, not refused -- and
    the record of them is LC-3."""

    def test_a_span_across_quote_depths_is_read_as_one(self):
        # (a) One pass strips every leading quote level, so quoted lines of
        # different depths join one paragraph and the span crosses them.
        assert spans("> `a\n> b`") == ["a\nb"]
        assert spans("> `a\n>> b`") == ["a\nb"]

    def test_lazy_continuation_definitions_are_read(self):
        # (b), (c) After a quote or a list item, the unindented definition
        # line opens a paragraph of the content's own and its definition is
        # read; CommonMark's lazy continuation would join it to the open
        # paragraph, and no definition would be read.
        assert SL.link_targets("> intro\n[d]: gone.md\nsee [d]\n") == ["gone.md"]
        assert SL.link_targets("- item\n[d]: gone.md\nsee [d]\n") == ["gone.md"]

    def test_an_ordered_list_from_four_interrupts_a_paragraph(self):
        # (d) CommonMark interrupts a paragraph with an ordered list only
        # from 1; the grammar reads any marker, so the list from 4 ends the
        # paragraph and the span open across it is lost.
        assert spans("para `vsdd one\n4. x` end\n") == []
        assert spans("para `open\n4. item` tail `vsdd two`") == ["tail"]

    def test_a_marker_plus_five_spaces_is_not_read_as_indented_code(self):
        # (e) Five spaces past a marker's column still read as the item's
        # content paragraph: the grammar strips the marker's column alone,
        # so no indented code begins inside the item at five.
        assert spans("* `a\n       `vsdd hidden`\n") == ["a\n     "]
        assert spans("- item\n     code `vsdd hidden`\n") == ["vsdd hidden"]

    def test_a_thematic_break_is_read_as_a_list_item(self):
        # (f) '* * *' opens a list item whose content is '* *': a paragraph
        # of no span, where CommonMark reads a thematic break.
        assert spans("* * *\n`vsdd out`") == ["vsdd out"]
        assert spans("* * * `vsdd one`") == ["vsdd one"]


class TestUnreadInputs(unittest.TestCase):
    """T6: 5.1's inputs and 5.4's unread forms raise nothing; 2,000 seeded
    texts never raise."""

    def test_nul_and_lone_carriage_return_raise_nothing(self):
        for text in ("a \x00 b `vsdd one`", "a\rb\r\n[x](one.md)", "\x00\r\x00"):
            spans(text)
            SL.link_targets(text)

    def test_ten_thousand_nested_block_quotes_raise_nothing(self):
        text = "\n".join(">" * depth for depth in range(1, 10000))
        text += "\n> `vsdd deep`\n"
        spans(text)
        SL.link_targets(text)

    def test_three_thousand_nested_list_levels_raise_nothing(self):
        # The container loop, not a recursion: list-item groups nest one
        # level per line, 10,000 of them. A recursion over the groups
        # exhausts the stack here; the loop does not. (Deep block quotes
        # collapse to one pass by the one-shot strip, so they do not
        # exercise the loop's depth; the items do.)
        lines = [" " * (2 * depth) + "- item" for depth in range(3000)]
        text = "\n".join(lines) + "\n"
        spans(text)
        SL.link_targets(text)

    def test_unread_forms_pass_unread(self):
        # HTML blocks, setext headings, lazy continuation, table cells and
        # entities are outside D6's grammar (5.4); they raise nothing and
        # hold no span the reading would owe.
        for text in (
            "<div>\n`vsdd in html`\n</div>\n`vsdd out`",
            "Heading\n-------\nbody `vsdd one`",
            "> quoted\nlazy `vsdd one`",
            "| a | b |\n|---|---|\n| `vsdd cell` | d |",
            "7 &#8617; entities `vsdd one`",
        ):
            spans(text)
            SL.link_targets(text)

    def test_two_thousand_seeded_texts_raise_nothing(self):
        rng = random.Random(2026)
        alphabet = list("`~-+#*>[]{()}\\| \t\r\x00abcvsdd120.\n")
        for _ in range(2000):
            text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 120)))
            spans(text)
            SL.link_targets(text)


if __name__ == "__main__":
    unittest.main()
