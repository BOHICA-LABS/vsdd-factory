"""The ``defer`` tests: ``defer add``, ``defer list`` and the frontmatter
renderer (plan 7, tests ``d``)."""

from __future__ import annotations

from datetime import date

import pytest

from vsdd.frontmatter import split as split_frontmatter
from vsdd.state import registers
from vsdd.state.store import StoreRefused

from .test_registers_ideas_support import held_flush_lock, project, seeded, vsdd


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


# --------------------------------------------------------------- rendering ---


def test_render_round_trip(tmp_path):
    """5,000 seeded texts of the grammar read back equal (d::render_round_trip)."""
    alphabet = 'abcXYZ019 .,;:!?\'"/\\|-_()[]{}&%#$@*=+<>~^éüñ日本語åçø'
    kept = 0
    for text in seeded(2026, 5000, alphabet, 60):
        stripped = text.strip()
        if not stripped or not any(ch.isalnum() for ch in stripped):
            continue
        line = registers.render_frontmatter([("title", stripped)]).splitlines()[1]
        frontmatter, _body = split_frontmatter(f"---\n{line}\n---\n")
        assert frontmatter["title"] == stripped, stripped
        kept += 1
    assert kept > 4000


def test_render_quotes_dates_and_caps():
    text = registers.render_frontmatter([("title", 'say "hi" \\ now')])
    assert 'title: "say \\"hi\\" \\\\ now"' in text
    text = registers.render_frontmatter([("decided", date(2026, 11, 26))])
    assert "decided: 2026-11-26" in text
    with pytest.raises(StoreRefused) as excinfo:
        registers.render_frontmatter([("title", "x" * 200)])
    assert excinfo.value.code == "bad_text"


# ------------------------------------------------------------ text grammar ---


_U2028, _U2029 = chr(0x2028), chr(0x2029)


def _grammar_keeps(text):
    """The grammar of ``defer add``'s four texts, written on its own (the
    second checker of d::text_grammar): ``None`` when the text must be
    refused, else the trimmed text that must be stored."""
    import unicodedata

    trimmed = text.strip()
    if not trimmed or not (1 <= len(trimmed) <= 150):
        return None
    if not any(ch.isalnum() for ch in trimmed):
        return None
    for ch in trimmed:
        if ch in (_U2028, _U2029) or unicodedata.category(ch) == "Cc":
            return None
    return trimmed


_GRAMMAR_CHARS = [
    "\t",
    "\n",
    "\r",
    "\v",
    "\f",
    "\x07",
    "\x1b",
    "\x1c",
    "\x1f",
    "\x00",
    _U2028,
    _U2029,
    " ",
    "\xa0",
]


@pytest.mark.parametrize("key", ["title", "target", "source", "severity"])
def test_text_grammar_differential(tmp_path, key):
    """Seeded texts over the four keys, every control character, U+2028,
    U+2029 and stripping whitespace at the start, in the middle and at the
    end: ``bad_text`` naming the key, or a file whose value reads back equal
    to the trimmed input (d::text_grammar; break: store the untrimmed
    value).  ``source`` and ``severity`` may be given empty, which stores
    ``""``."""
    import random

    root = project(tmp_path)
    config = _config(root)
    rng = random.Random(19)

    def carries(number, text):
        """One case: refused with ``bad_text`` naming the key and nothing
        written, or stored exactly trimmed."""
        slug = f"g{number}"
        kwargs = {"title": "Grammar carrier", "slug": slug, "config": config}
        kwargs[key] = text  # key == "title" makes the case text the title
        expected = _grammar_keeps(text)
        if key in ("source", "severity") and text == "":
            expected = ""  # left empty, stored empty
        try:
            made = registers.defer_add(root, **kwargs)
        except StoreRefused as exc:
            assert expected is None, (text, expected)
            assert exc.code == "bad_text" and key in str(exc), (text, str(exc))
            assert not (root / f".factory/deferred/{slug}.md").exists()
            return
        assert expected is not None, (text, expected, made)
        assert made["ok"] and made["code"] == "", made
        frontmatter, _body = split_frontmatter(
            (root / made["path"]).read_text(encoding="utf-8")
        )
        assert registers._text_of(frontmatter.get(key)) == expected, (text, expected)

    cases = []
    for char in _GRAMMAR_CHARS:
        cases.append(char + "Core idea")  # at the start
        cases.append("Core idea" + char)  # at the end
        cases.append(f"core{char}idea")  # in the middle
        cases.append(f"{char}core{char}")  # on both edges
        cases.append(f"  {char}core")  # a control character before padding
        cases.append("core" + char * 3)  # a run at the end
    cases += ["", "   ", "x" * 151, "*" * 151]
    for _ in range(40):
        parts = ["Core", "us-2", "42", "***", "plaid"]
        parts.insert(rng.randrange(len(parts) + 1), rng.choice(_GRAMMAR_CHARS))
        cases.append(rng.choice((" ", "")).join(parts))

    for number, text in enumerate(cases):
        carries(number, text)


def test_text_grammar_before_the_lock(tmp_path):
    """A refused text raises with ``flush.lock`` still free (d::text_grammar)."""
    root = project(tmp_path)
    with held_flush_lock(root), pytest.raises(StoreRefused) as excinfo:
        registers.defer_add(root, title="Still", target="ta\tb", config=_config(root), wait=0.2)
    assert excinfo.value.code == "bad_text"
    assert "target" in str(excinfo.value)
    assert registers.deferred(root) == []


def test_text_grammar_plain_passes(tmp_path):
    """The checked text is the stored text: the four keys arrive trimmed
    (d::text_grammar)."""
    root = project(tmp_path)
    result = registers.defer_add(
        root,
        title="A plain title, with punctuation!",
        target="S-7.03",
        source="a review",
        severity="minor",
        config=_config(root),
    )
    assert result["ok"] and result["code"] == ""

    padded = registers.defer_add(
        root,
        title="  Another carrier  ",
        target="  padded  ",
        source="  the inbox  ",
        severity="  major  ",
        config=_config(root),
    )
    assert padded["ok"], padded
    frontmatter, _body = split_frontmatter(
        (root / padded["path"]).read_text(encoding="utf-8")
    )
    assert frontmatter["title"] == "Another carrier"
    assert frontmatter["target"] == "padded"
    assert frontmatter["source"] == "the inbox"
    assert frontmatter["severity"] == "major"


# ----------------------------------------------------------- slug examples ---


def test_slug_examples(tmp_path):
    root = project(tmp_path)
    config = _config(root)
    made = registers.defer_add(root, title="Rate-limit exports", config=config)
    assert (made["slug"], made["code"]) == ("rate-limit-exports", "")

    made = registers.defer_add(root, title="Café déjà vu", config=config)
    assert made["slug"] == "cafe-deja-vu"

    with pytest.raises(StoreRefused) as excinfo:
        registers.defer_add(root, title="日本語", config=config)
    assert excinfo.value.code == "no_slug"
    assert [row["slug"] for row in registers.deferred(root)] == [
        "cafe-deja-vu",
        "rate-limit-exports",
    ]
    remedy = registers.defer_add(root, title="日本語", slug="nihongo", config=config)
    assert remedy["slug"] == "nihongo" and remedy["ok"]

    made = registers.defer_add(root, title="w" * 80, config=config)
    assert len(made["slug"]) == 60
    assert not made["slug"].endswith("-")


@pytest.mark.parametrize("slug", ["Capital", "under_score", "a b", "a/b", "a..b"])
def test_explicit_slug_refusals(tmp_path, slug):
    root = project(tmp_path)
    with pytest.raises(StoreRefused) as excinfo:
        registers.defer_add(root, title="Any title", slug=slug, config=_config(root))
    assert excinfo.value.code == "bad_text"


# ----------------------------------------------------------------- paths ---


def test_add_paths(tmp_path):
    """3.1 on every path: keys, types, exit; ``exists`` leaves the bytes and
    ``--slug other`` works; the ``busy`` remedy (d::add_paths)."""
    root = project(tmp_path)
    config = _config(root)

    made = registers.defer_add(
        root, title="Rate-limit exports", target="S-7.03", severity="minor", config=config
    )
    assert set(made) == {"ok", "code", "path", "slug", "error", "count", "problems"}
    assert made["ok"] and made["code"] == "" and made["error"] == ""
    assert made["path"] == ".factory/deferred/rate-limit-exports.md"
    assert isinstance(made["count"], int) and made["count"] == 1
    assert made["problems"] == []

    first = (root / ".factory/deferred/rate-limit-exports.md").read_bytes()
    again = registers.defer_add(root, title="Rate-limit exports", config=config)
    assert again["code"] == "exists" and not again["ok"]
    assert "give another name with --slug" in again["error"]
    assert (root / ".factory/deferred/rate-limit-exports.md").read_bytes() == first

    other = registers.defer_add(root, title="Rate-limit exports", slug="rl-exports", config=config)
    assert other["ok"] and other["path"] == ".factory/deferred/rl-exports.md"
    assert other["count"] == 2

    (root / ".factory/deferred/dir.md").mkdir()
    occupied = registers.defer_add(root, title="Occupied", slug="dir", config=config)
    assert occupied["code"] == "not_a_file" and not occupied["ok"]
    assert occupied["error"]


def test_add_not_owned_witness(tmp_path, monkeypatch):
    """``not_owned``: when the classes witness answers a foreign tuple, the
    write is refused."""
    root = project(tmp_path)

    def wrong_classes(path, project, where=None, plugin_root=""):
        return ("somewhere-else",)

    monkeypatch.setattr(registers, "classes_of", wrong_classes)
    result = registers.defer_add(root, title="Deflected", config=_config(root))
    assert result["code"] == "not_owned" and not result["ok"]
    assert not (root / ".factory/deferred/deflected.md").exists()


def test_add_busy_and_remedy(tmp_path):
    root = project(tmp_path)
    with held_flush_lock(root):
        result = registers.defer_add(root, title="Blocked", config=_config(root), wait=0.2)
    assert result["code"] == "busy" and not result["ok"]
    assert result["error"] == "another vsdd command is writing state; run the same command again"
    remedy = registers.defer_add(root, title="Blocked", config=_config(root))
    assert remedy["ok"] and remedy["code"] == ""


def test_add_exit_codes_through_dispatcher(tmp_path):
    root = project(tmp_path)
    code, payload, _err = vsdd(root, "defer", "add", "--title", "Ok title")
    assert (code, payload["ok"]) == (0, True)
    code, payload, _err = vsdd(root, "defer", "add", "--title", "Ok title")
    assert (code, payload["code"]) == (1, "exists")
    code, payload, _err = vsdd(root, "defer", "add", "--title", "Bad %zz escape")
    assert code == 2
    code, payload, _err = vsdd(root, "defer", "add")
    assert code == 2


def test_percent_remedy_and_silent_pair(tmp_path):
    """A bare ``%``: exit 2 naming the remedy; ``%25`` stores a literal
    ``%``; a ``%`` followed by two hex digits decodes silently (D1)."""
    root = project(tmp_path)
    code, payload, err = vsdd(root, "defer", "add", "--title", "20% off")
    assert code == 2
    message = err if err else payload.get("error", "")
    assert "%25" in message, message
    assert "enc()" in message, message

    code, payload, err = vsdd(root, "defer", "add", "--title", "Discount 20%25")
    assert (code, payload["ok"]) == (0, True), (payload, err)
    stored = (root / ".factory/deferred/discount-20.md").read_text(encoding="utf-8")
    assert 'title: "Discount 20%"' in stored

    # The silent pair: %41 is A, not a literal %41.
    code, payload, _err = vsdd(root, "defer", "add", "--title", "Support %41 tokens")
    assert (code, payload["ok"]) == (0, True)
    stored = (root / ".factory/deferred/support-a-tokens.md").read_text(encoding="utf-8")
    assert 'title: "Support A tokens"' in stored


# ------------------------------------------------------------ the registry ---


def test_41st_add(tmp_path):
    """41 adds succeed; the 40-entry limit is validate's warning, never a
    refusal here (d::41st_add)."""
    root = project(tmp_path)
    config = _config(root)
    for number in range(41):
        made = registers.defer_add(root, title=f"Deferred thing number {number}", config=config)
        assert made["ok"], made
    assert made["count"] == 41


def test_registry_refusal(tmp_path):
    """A body line of 1,000 is written; of 1,001 is ``artifact_invalid`` with
    no file (d::registry_refusal)."""
    root = project(tmp_path)
    config = _config(root)
    ok = registers.defer_add(root, title="Line of a thousand", body="x" * 1000, config=config)
    assert ok["ok"] and ok["code"] == ""

    refused = registers.defer_add(root, title="Line too long", body="y" * 1001, config=config)
    assert refused["code"] == "artifact_invalid" and not refused["ok"]
    assert refused["problems"] and refused["problems"][0]["code"] == "size_cap"
    assert not (root / ".factory/deferred/line-too-long.md").exists()


# --------------------------------------------------------------- the list ---


def test_list_paths(tmp_path):
    """3.2: the rows; a corrupt entry is listed with its problem (d::list_paths)."""
    root = project(tmp_path)
    registers.defer_add(root, title="First entry", config=_config(root))
    registers.defer_add(root, title="Second entry", config=_config(root))

    code, payload, _err = vsdd(root, "defer", "list")
    assert code == 0 and payload["ok"] and payload["count"] == 2
    for row in payload["entries"]:
        assert set(row) == {
            "path", "slug", "title", "target", "source", "severity", "decided", "problem",
        }
        assert all(isinstance(value, str) for value in row.values())
    by_slug = {row["slug"]: row for row in payload["entries"]}
    assert by_slug["first-entry"]["title"] == "First entry"
    assert by_slug["second-entry"]["target"] == "unscheduled"

    entry = root / ".factory/deferred/first-entry.md"
    entry.write_text("---\ntitle: [unclosed\n", encoding="utf-8")
    code, payload, _err = vsdd(root, "defer", "list")
    assert code == 1 and not payload["ok"]
    rows = {row["slug"]: row for row in payload["entries"]}
    assert rows["first-entry"]["problem"]
    assert rows["second-entry"]["title"] == "Second entry"


def test_list_empty_register(tmp_path):
    root = project(tmp_path)
    code, payload, _err = vsdd(root, "defer", "list")
    assert (code, payload["ok"]) == (1, False)
    assert payload["error"] == "the deferred-work register is empty"
    assert payload["entries"] == [] and payload["count"] == 0
