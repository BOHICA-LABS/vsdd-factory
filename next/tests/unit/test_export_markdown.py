"""The Markdown reader's tests (D3): one example a rule, a second checker
over seeded texts, and the refusal-shaped surfaces that must not raise."""

from __future__ import annotations

import random
import re
from html.parser import HTMLParser

import pytest

from vsdd.export.markdown import to_html

# Every tag the grammar writes, and each tag's attributes (D3).
TAGS = {
    "h1", "h2", "h3", "h4", "h5", "h6", "p", "br", "hr", "pre", "code",
    "blockquote", "ul", "ol", "li", "table", "thead", "tbody", "tr", "th",
    "td", "strong", "em", "del", "a", "img",
}
ATTRIBUTES = {
    "code": {"class"},
    "th": {"align"},
    "td": {"align"},
    "ol": {"start"},
    "a": {"href"},
    "img": {"src", "alt"},
    "pre": set(), "p": set(), "h1": set(), "h2": set(), "h3": set(),
    "h4": set(), "h5": set(), "h6": set(), "blockquote": set(), "ul": set(),
    "li": set(), "table": set(), "thead": set(), "tbody": set(), "tr": set(),
    "strong": set(), "em": set(), "del": set(), "br": set(), "hr": set(),
}
LINK_SCHEMES = ("http://", "https://", "mailto:", "#")
IMAGE_DATA = re.compile(r"^data:image/(png|jpeg|gif|svg\+xml);base64,", re.ASCII)
NO_SCHEME = re.compile(r"^[^:]+$", re.ASCII)


class _Checker(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.tags: list[str] = []
        self.pairs: list[tuple[str, list[tuple[str, str]]]] = []
        self.schemes: list[tuple[str, str]] = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.pairs.append((tag, attrs))
        for key, value in attrs:
            if key == "href":
                self.schemes.append(("href", value))
            if key == "src":
                self.schemes.append(("src", value))


def _checker(html: str) -> _Checker:
    parser = _Checker()
    parser.feed(html)
    parser.close()
    return parser


def test_examples():
    # B2 a heading.
    assert to_html("# Title")[0] == "<h1>Title</h1>"
    assert to_html("#### Four")[0] == "<h4>Four</h4>"
    # Seven sharps is a paragraph.
    assert to_html("####### Seven")[0] == "<p>####### Seven</p>"
    # B3 a rule.
    assert to_html("---")[0] == "<hr>"
    assert to_html("_ _ _")[0] == "<p>_ _ _</p>"  # underscores are literal
    # B1 fenced code, with and without a language, closed or at the end.
    html, _ = to_html("```\n<a>\n```")
    assert html == "<pre><code>\n&lt;a&gt;\n</code></pre>"
    html, _ = to_html("~~~ruby\nx < y\n")
    assert 'class="language-ruby"' in html and "&lt;" in html
    # B4 a quote: the rest is read as blocks.
    html, _ = to_html("> > deep\n> - one")
    assert "<blockquote>" in html and "<ul>" in html and "<li>" in html
    # B5 lists.
    html, _ = to_html("- a\n- b")
    assert html == "<ul>\n<li>a</li>\n<li>b</li>\n</ul>"
    html, _ = to_html("1. a\n2. b")
    assert html == "<ol>\n<li>a</li>\n<li>b</li>\n</ol>"
    html, _ = to_html("3. a\n4. b")
    assert '<ol start="3">' in html
    # A list that begins 0. is ordered, start=0.
    html, _ = to_html("0. zero\n0. one")
    assert html == '<ol start="0">\n<li>zero</li>\n<li>one</li>\n</ol>'
    # A continuation at the content column stays inside the item, and the
    # item's lines read as one paragraph: the wrap is the author's (B5, B7).
    html, _ = to_html("- item one\n  continued here")
    assert html == "<ul>\n<li>item one\ncontinued here</li>\n</ul>"
    html, _ = to_html("1. first\n   wrapped")
    assert html == "<ol>\n<li>first\nwrapped</li>\n</ol>"
    # A blank line makes the item loose: two paragraphs, each with its <p>.
    html, _ = to_html("- a\n\n  b")
    assert html == "<ul>\n<li><p>a</p>\n<p>b</p></li>\n</ul>"
    # A fenced code block inside an item keeps the list and its fence.
    html, _ = to_html("- code:\n  ```\n  inner\n  ```")
    assert "<li>code:\n<pre><code>\ninner\n</code></pre></li>" in html
    # Three levels nest.
    html, _ = to_html("- one\n  - two\n    - three")
    assert html.count("<ul>") == 3
    html, _ = to_html("- a\n  - nested")
    assert "<li>a\n<ul>\n<li>nested</li>\n</ul></li>" in html
    # B6 a table.
    html, _ = to_html("| a | b |\n|:-:|--:|\n| 1 | 2 |")
    assert "<thead>" in html and "<tbody>" in html
    assert '<th align="center">a</th>' in html and '<td align="right">2</td>' in html
    # A separator cell is colons and dashes: a lone ':' is not one.
    html, _ = to_html("| a |\n|:|\n| 1 |")
    assert html == "<p>| a |\n|:|\n| 1 |</p>"
    # B3 a rule is three or more of one character; a mixture is text.
    assert to_html("-*-")[0] == "<p>-*-</p>"
    assert to_html("___")[0] == "<hr>"
    # B7 a paragraph; a break at two spaces or a backslash.
    html, _ = to_html("one  \ntwo\nthree\\nfour")
    assert "<br>" in html.replace("<p>", "").replace("</p>", "")
    assert to_html("plain text")[0] == "<p>plain text</p>"
    # A backslash before the line's end is a hard break (the case above is a
    # backslash before the letter n, inline text).
    assert to_html("one\\\ntwo")[0] == "<p>one\n<br>\ntwo</p>"
    # I1 code spans.
    assert to_html("a `b *c*` d")[0] == "<p>a <code>b *c*</code> d</p>"
    # A closing run matches only at the opening's length: a double run does
    # not close inside a triple.
    assert to_html("``a```b``")[0] == "<p><code>a```b</code></p>"
    assert to_html("``x```")[0] == "<p>``x```</p>"
    # I2 strong, emphasis, strike; a star with no flanking is literal.
    assert to_html("**b**")[0] == "<p><strong>b</strong></p>"
    assert to_html("*e*")[0] == "<p><em>e</em></p>"
    assert to_html("2 * 3 * 4")[0] == "<p>2 * 3 * 4</p>"
    assert to_html("~~s~~")[0] == "<p><del>s</del></p>"
    # I3 links: a link on the schemes, else text and target.
    assert to_html("[x](https://e.example/)")[0] == '<p><a href="https://e.example/">x</a></p>'
    assert to_html("[x](#frag)")[0] == '<p><a href="#frag">x</a></p>'
    assert to_html("[x](docs/a.md)")[0] == "<p>x (docs/a.md)</p>"
    # I4 images.
    html, _ = to_html("![a](pic.png)")
    assert html == '<p><img src="pic.png" alt="a"></p>'
    html, warnings = to_html("![a](javascript:x)")
    assert warnings and "a" in html and "<img" not in html
    html, _ = to_html("![a](data:image/png;base64,AAAA)")
    assert '<img src="data:image/png;base64,AAAA"' in html
    # I5 backslash escapes.
    assert to_html("\\*not em\\*")[0] == "<p>*not em*</p>"
    # The else-forms: literal text, escaped.
    html, _ = to_html("<script>alert(1)</script>")
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert to_html("setext\n===\n")[0].startswith("<p>")
    assert to_html("a _b_ c")[0] == "<p>a _b_ c</p>"
    assert to_html("auto www.example.com")[0] == "<p>auto www.example.com</p>"
    assert to_html("ref [x][1]")[0] == "<p>ref [x][1]</p>"


def test_front_matter():
    html, warnings = to_html("---\ntitle: T\n---\n# Body")
    assert "title" not in html and "<h1>Body</h1>" in html
    assert warnings == []
    # Outside the subset: the whole text rendered, one warning.
    html, warnings = to_html("---\ntitle: T\nno_colon_here\n---\nbody\n")
    assert len(warnings) == 1
    assert "front matter" in warnings[0]
    assert "no_colon_here" in html


def test_never_raises():
    seeds = [
        "", "---\n---", "---\nbroken\n---", "\x00", "[(constants)]",
        "`````\nunclosed", "~~~\n", ">>> quote", "- \n- \n- ",
        "1. a\n- b\n2. c", "| a |\n| - |\n| 1 |", "| a |", "|:-:|\nx",
        "  four spaces", "\ttab", "** unclosed", "* unclosed", "~~ unclosed",
        "[unclosed", "![unclosed", "[](())", "[a](b", "![](c>d)",
        "a" * 200000, "**" + "*a" * 500 + "**", ">" * 200 + " deep",
        "\\*\\*\n", "data:image/png;base64," + "A" * 100,
        "- " + "*x*" * 100, "\ud800" if not isinstance("", str) else "́e",
    ]
    rng = random.Random(2026)
    marks = ["#", "-", "*", "`", "~", ">", "|", ":", "1. ", "  ", "[", "]",
             "(", ")", "!", "\\", "<div>", "&", "<script>", "\x00", "É", "*"]
    for _ in range(2000):
        size = rng.randint(0, 40)
        text = "".join(rng.choice(marks) for _ in range(size))
        seeds.append(text)
        seeds.append("---\n" + text + "\n---\n" + text)
    for seed in seeds:
        html, warnings = to_html(seed)
        assert isinstance(html, str) and isinstance(warnings, list)


def test_only_listed_tags():
    """A second checker, html.parser, over 2000 seeded texts: every tag,
    attribute and scheme is D3's."""
    rng = random.Random(20261126)
    fragments = [
        "# head", "## sub", "para text", "para with  break", "back\\break",
        "- item", "* star", "+ plus", "1. one", "9. nine",
        "> quoted", ">> deeper", "```lang", "~~~", "plain", "____",
        "**bold**", "*em*", "~~gone~~", "`code`", "``code``",
        "[l](https://a.example)", "[l](#f)", "[l](mailto:a@b.c)",
        "[l](relative.md)", "![i](p.png)", "![i](data:image/jpeg;base64,AA==)",
        "![i](http://x.y/z)", "<div>", "<script>x</script>", "|a|b|", "|-|-|",
        "---", "___", "\\", "&amp;", "<em>raw</em>", "[a](javascript:x)",
        "![i](ftp://h/)", "![i](data:text/html;base64,x)", "è é 漢字",
    ]
    for index in range(2000):
        size = rng.randint(1, 12)
        text = "\n".join(rng.choice(fragments) for _ in range(size))
        html, _ = to_html(text)
        parser = _checker(html)
        for tag in parser.tags:
            assert tag in TAGS, (text, tag, html)
        for tag, attrs in parser.pairs:
            for key, _value in attrs:
                assert key in ATTRIBUTES.get(tag, set()), (text, tag, key, html)
        for kind, value in parser.schemes:
            if kind == "href":
                assert value.startswith(LINK_SCHEMES), (text, value, html)
            else:
                assert NO_SCHEME.match(value) or IMAGE_DATA.match(value), (
                    text,
                    value,
                    html,
                )


def test_to_html_needs_str():
    with pytest.raises(TypeError):
        to_html(b"bytes")


def test_open_list_forms_are_literal():
    """The open list of plan 5.4, item 1: the forms D3 names as literal do
    render as escaped text, until a grammar change and skill export-pdf (K3b)
    name them supported."""
    from vsdd.export.markdown import esc

    cases = [
        "<b>bold</b>",  # HTML tags
        "a _b_ c",  # underscore emphasis
        "Setext\n======",  # setext headings
        "ref [x][1]",  # reference links
        "note[^1]",  # footnotes
        "auto <https://example.test/>",  # autolinks
        "    indented code",  # indented code
        "2 * 3 * 4",  # a star with no flanking
    ]
    for form in cases:
        html, _ = to_html(form)
        assert html == f"<p>{esc(form)}</p>", form


def test_long_lines_measure_one_pass():
    """A line of 200,000 unmatched brackets renders in one pass (5.1), and a
    data URI past the old 100,000-character cap is embedded, not dropped."""
    import time

    started = time.monotonic()
    html, _ = to_html("[" * 200000)
    assert time.monotonic() - started < 60, "the bracket scan is quadratic again"
    assert html == f"<p>{'[' * 200000}</p>"
    payload = "A" * 150000
    html, warnings = to_html(f"![big](data:image/png;base64,{payload})")
    assert warnings == []
    assert f'src="data:image/png;base64,{payload}"' in html


def test_code_span_closers_found_with_bisect():
    """A 1,000,000-character line of distinct-width backtick runs renders
    within 10 s (WR-export-C1-6): the closers come from one indexed pass over
    the line, not a walk of the remainder per opener."""
    import time

    pieces = []
    width = 1
    while sum(len(piece) for piece in pieces) + 2 * width + 1 < 1_000_000:
        pieces.append("`" * width + "x")  # an unmatched run: every opener
        width += 1                         # scans the line's remainder
    line = "".join(pieces)
    assert len(line) >= 900_000, len(line)
    started = time.monotonic()
    html, _ = to_html(line)
    elapsed = time.monotonic() - started
    assert elapsed < 10, f"the per-opener walk is back: {elapsed:.1f} s"
    assert html == f"<p>{line}</p>"
