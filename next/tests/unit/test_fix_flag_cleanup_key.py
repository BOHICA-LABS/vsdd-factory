"""The cleanup story's key lines (ORCH-1250, the round
fix-flag-cleanup-key): ``flags.lifecycle._cleanup_text`` writes ``title``,
``source`` and ``flag`` so the story record's frontmatter reader reads each
back as the text the mint put in, for every key the flag row's own rule
admits (``policy/artifacts.toml`` [flag] ``id = '^\\S(.*\\S)?$'`` — any
text with no blank at either end). The writer's own line stands while the
reader takes it; where the reader refuses the line or reads another value
(an underscore bare, ``true``, a number spelling, a date, an indicator,
...), the line is the one ``state.registers.render_frontmatter`` — the
product's one frontmatter writer — renders; a value no form of the subset
carries on one line (a line-break character: U+001C among them) is
refused in one plain sentence that names the flag with ``repr`` and the
character, found by the reader's own boundary rule
(:meth:`str.splitlines`, which ``frontmatter._split_index`` splits by).
The title's text alone is cut, as far as keeps its rendered line inside
the registry's flat-frontmatter line cap
(``artifacts._FLAT_LINE_LIMIT``).

The differential's keys are the report's named by hand and a seeded
generated set beside them. On the base (e647131d, 2026-12-07) the
underscore, the reader's spellings and the indicator keys were refused
bare — the entry's red (co-final-product-168-C1-3); the dash, the digit
first, the dot and the long key drafted and stand byte for byte.

The close-out's rider (fix-flag-cleanup-key-C1-3, 2026-12-07): a key of
the confirmation's window that holds a double quote or a backslash was
refused by the writer's home before the cut could measure — the home
writes both longer than they stand in the key. The cut measures the line
as the home writes it and reads the home's cap refusal as still too long,
so such a key drafts with a cut title as its plain twin does. And
ORCH-1329 (measured on the base 8af183e3): a key that carries a character
at which :meth:`str.splitlines` breaks a line is refused at the flag's
birth — the survey's fill skips it and writes no record — so the
line-break sentence below stands behind records that cannot exist.
"""

from __future__ import annotations

import random
import re

import pytest

from vsdd.flags.lifecycle import _cleanup_text
from vsdd.frontmatter import FrontmatterError, parse
from vsdd.state.artifacts import _FLAT_LINE_LIMIT, ArtifactError

from . import flags_duties_project as FD

#: The sweep's finding key in the differential: the shape the removal
#: finding carries, the record's path at its stem.
FINDING_KEY = "code:.factory/stories/flags/checkout_v2.md:sweep/flags.remove-due"

#: The keys the report names, by hand: an underscore, a dash, a digit
#: first, a dot, the longest key the rule admits (252 characters of
#: a-z0-9._- — the record's percent stem of at most 255 bytes with
#: ``.md``), quotes and escapes, the reader's spellings and indicators,
#: the shapes a bare line reads as another value. A line-break character
#: is not among them: no form of the subset carries one, and the refusal
#: has its own test below.
HAND_KEYS = [
    "checkout_v2",
    "checkout-v2",
    "2checkout",
    "checkout.v2",
    "a" * 252,
    'a"b',
    "a\\b",
    "a: b",
    "ab #cd",
    "?abc",
    "-abc",
    "@abc",
    "%abc",
    "`abc",
    "!abc",
    "&abc",
    "*abc",
    "|abc",
    ">abc",
    "{abc}",
    "true",
    "false",
    "null",
    "~",
    "yes",
    "no",
    "on",
    "off",
    "123",
    "007",
    "1_000",
    "1e3",
    "1.5",
    "0x1F",
    "2026-12-07",
    "1:30",
    "a'b",
    "a\tb",
    "CHECKOUT",
    "café",
]

#: The flags' own rule for a key, as artifacts.toml's [flag] id reads it:
#: any text with no blank at either end.
_RULE = re.compile(r"\S(.*\S)?")


def _generated_keys() -> list:
    """Seeded keys over the tidy alphabet, every third one spiced with a
    character that asks the reader a question, mid-key so the rule still
    admits it. Deterministic: the same 48 keys every run."""
    rng = random.Random(20261207)
    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789._-"
    spice = "'\"\\: #\t?%@`!&*|>{}~=+;,!$()<[]^"
    keys: list = []
    while len(keys) < 48:
        key = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 12)))
        if len(key) > 1 and rng.random() < 1 / 3:
            at = rng.randint(1, len(key) - 1)
            key = key[:at] + rng.choice(spice) + key[at:]
        if _RULE.fullmatch(key) and key not in keys:
            keys.append(key)
    return keys


def _own_line(name: str, value: str, own: str) -> bool:
    """Whether the writer's own line reads back, by the reader, as the
    value: the base's line stands when it does (byte for byte)."""
    try:
        return parse(f"---\n{own}\n---\n").get(name) == value
    except FrontmatterError:
        return False


@pytest.mark.parametrize("key", HAND_KEYS + _generated_keys())
def test_cleanup_key_lines_read_back(key: str):
    """For every key the rule admits, the drafted story's ``flag`` and
    ``source`` read back as the texts the mint put in, the ``title`` as
    the text it put in or the longest prefix whose rendered line stays
    inside the registry's flat-frontmatter cap, and the line stands byte
    for byte where the writer's own line already read back as the same
    text (on the base the underscore and the spellings were refused: the
    entry's red)."""
    text = _cleanup_text("S-9.01", "c-1", key, {"key": FINDING_KEY}, "u/x")
    front = parse(text)
    assert isinstance(front.get("flag"), str) and front["flag"] == key, (key, text)
    assert front.get("source") == FINDING_KEY, (key, text)
    if _own_line("flag", key, f"flag: {key}"):
        assert f"flag: {key}" in text, key
    # the title: the full text while its rendered line stays inside the
    # registry's flat-frontmatter cap, else the longest prefix that does
    # (C1-3 of the round's confirmation)
    full_title = f"Remove flag {key}"
    own_title = f'title: "{full_title}"'
    if len(own_title) <= _FLAT_LINE_LIMIT:
        assert front.get("title") == full_title, (key, text)
    else:
        cut = front.get("title")
        assert cut and full_title.startswith(cut), (key, text)
        assert len(f'title: "{cut}"') <= _FLAT_LINE_LIMIT, (key, text)
    if _own_line("title", full_title, own_title) and len(own_title) <= _FLAT_LINE_LIMIT:
        assert own_title in text, key
    own_source = f'source: "{FINDING_KEY}"'
    if _own_line("source", FINDING_KEY, own_source):
        assert own_source in text, key


def test_snake_key_drafts_through_the_real_dispatcher(tmp_path):
    """ORCH-1250 through the real ``bin/vsdd``: the maintain run of the
    world whose flag is ``checkout_v2`` — the snake_case key, the entry's
    red on the base — drafts its cleanup story, the story validates, and a
    second ``new-fix --maintain`` finds the draft again: one story, not
    two."""
    t, finding, run = FD.make_removal_world(tmp_path, removal="auto",
                                            key="checkout_v2")
    code, res, err = FD.vsdd_json(t.root, "story", "new-fix", "--maintain",
                                  "--run", run)
    assert code == 0 and res.get("ok") is True, (code, res, err)
    units = res.get("units") or []
    assert len(units) == 1, res
    story = units[0]["id"]
    assert units[0]["review_items"] == ["flag-removed:checkout_v2"], res
    hits = sorted((t.root / ".factory" / "stories").rglob(f"{story}.md"))
    assert len(hits) == 1, hits
    text = hits[0].read_text(encoding="utf-8")
    front = parse(text)
    assert front.get("flag") == "checkout_v2", text
    assert 'flag: "checkout_v2"' in text, text
    vcode, val, verr = FD.vsdd_json(
        t.root, "validate", hits[0].relative_to(t.root).as_posix())
    assert vcode == 0 and val.get("ok") is True, (vcode, val, verr)
    errors = [p for p in (val.get("problems") or [])
              if p.get("severity") == "error"]
    assert not errors, val
    # the standing warning of the story body (criterion_unread) rides on
    # every cleanup story's shape, on the base's green keys too
    codes = {p.get("code") for p in (val.get("problems") or [])}
    assert codes <= {"criterion_unread"}, val
    code2, res2, err2 = FD.vsdd_json(t.root, "story", "new-fix", "--maintain",
                                     "--run", run)
    assert code2 == 0 and res2.get("ok") is True, (code2, res2, err2)
    found = [u.get("id") for u in (res2.get("units") or [])]
    assert found == [story], res2


@pytest.mark.parametrize("key", ["checkout-v2", "2checkout", "checkout.v2"])
def test_named_keys_draft_through_the_real_dispatcher(tmp_path, key: str):
    """The report's dash, digit-first and dot keys through the real
    dispatcher: the run answers ``ok`` true, and the drafted story's
    ``flag`` line is the writer's own, the key bare, byte for byte."""
    t, finding, run = FD.make_removal_world(tmp_path, removal="auto", key=key)
    code, res, err = FD.vsdd_json(t.root, "story", "new-fix", "--maintain",
                                  "--run", run)
    assert code == 0 and res.get("ok") is True, (code, res, err)
    units = res.get("units") or []
    assert len(units) == 1, res
    hits = sorted((t.root / ".factory" / "stories").rglob(f"{units[0]['id']}.md"))
    assert len(hits) == 1, hits
    text = hits[0].read_text(encoding="utf-8")
    assert f"flag: {key}" in text, text
    assert parse(text).get("flag") == key, text


def test_long_key_title_is_cut_to_the_registry_line(tmp_path):
    """A key of 185 characters — one its record and its enabling story can
    carry (the confirmation's window, 180 to 192, pre-existing on the
    base) — drafts its cleanup story through the real ``bin/vsdd``: the
    uncut title's line is 206 characters, over the registry's
    flat-frontmatter cap of 200, and the base refused it with
    ``frontmatter_invalid``; cut, the run answers ``ok``, validate reports
    no error, and the flag reads back equal."""
    t, finding, run = FD.make_removal_world(tmp_path, removal="auto",
                                            key="a" * 185)
    code, res, err = FD.vsdd_json(t.root, "story", "new-fix", "--maintain",
                                  "--run", run)
    assert code == 0 and res.get("ok") is True, (code, res, err)
    units = res.get("units") or []
    assert len(units) == 1, res
    hits = sorted((t.root / ".factory" / "stories").rglob(f"{units[0]['id']}.md"))
    assert len(hits) == 1, hits
    text = hits[0].read_text(encoding="utf-8")
    flag_line = "flag: " + "a" * 185
    assert flag_line in text, text
    assert parse(text).get("flag") == "a" * 185, text
    cut_title_line = 'title: "Remove flag ' + "a" * 179 + '"'
    assert cut_title_line in text, text
    assert len(cut_title_line) == _FLAT_LINE_LIMIT, cut_title_line
    vcode, val, verr = FD.vsdd_json(
        t.root, "validate", hits[0].relative_to(t.root).as_posix())
    assert vcode == 0 and val.get("ok") is True, (vcode, val, verr)
    errors = [p for p in (val.get("problems") or [])
              if p.get("severity") == "error"]
    assert not errors, val
    codes = {p.get("code") for p in (val.get("problems") or [])}
    assert codes <= {"criterion_unread"}, val


@pytest.mark.parametrize("key", ["a\x1cb", "a\x85b"])
def test_key_holding_a_line_break_is_refused_in_one_sentence(key: str):
    """A key the rule admits that no form of the subset carries on one
    line is refused in one plain sentence that names the flag spelled with
    ``repr`` and the character — through the catcher that answers
    ``finding <key>: ...`` with exit 1, no story id taken and no file
    written. The title's line is the first the value reaches, so the
    sentence names the title's value. Its kin: U+001D, U+001E, the
    carriage return, the vertical and the form feed. The sentence is
    pinned whole, and the raw key is absent from it: the search of the
    character made to find nothing — the generic sentence back — turns
    this test red."""
    with pytest.raises(ArtifactError) as excinfo:
        _cleanup_text("S-9.01", "c-1", key, {"key": FINDING_KEY}, "u/x")
    message = str(excinfo.value)
    assert message == (
        f"flag {key!r}: the title value's character {key[1]!r} is a line "
        "break, which a story record's frontmatter carries on no one line"
    ), message
    assert key not in message, message
    assert "traceback" not in message.lower(), message


def test_the_plain_refusal_when_even_the_writer_home_refuses(monkeypatch):
    """Where even the line the product's one frontmatter writer renders
    does not read back — the writer made to emit a line the reader refuses
    — ``keyed`` answers the plain sentence, and no line-break character is
    named, for the value carries none. The one reach of the generic
    sentence, keyed taking the rendered line back, turns this test red."""
    import vsdd.state.registers as registers

    def refused(pairs):
        name, _value = pairs[0]
        return f"---\n{name}: <refused>\n---\n"

    monkeypatch.setattr(registers, "render_frontmatter", refused)
    with pytest.raises(ArtifactError) as excinfo:
        _cleanup_text("S-9.01", "c-1", "checkout_v2", {"key": FINDING_KEY},
                      "u/x")
    message = str(excinfo.value)
    assert message == (
        "flag 'checkout_v2': the flag value is outside the story record's "
        "frontmatter subset in every form of the subset"), message


@pytest.mark.parametrize("fkey", ['code:x"y.md:sweep/flags.remove-due',
                                  "code:x\\y.md:sweep/flags.remove-due"])
def test_finding_key_with_quote_or_backslash_reads_back(fkey: str):
    """A finding's key that holds a double quote or a backslash rides the
    ``source`` line through the same home: the writer's own unescaped form
    refuses it, the rendered line reads back as the finding's key."""
    text = _cleanup_text("S-9.01", "c-1", "checkout_v2", {"key": fkey}, "u/x")
    assert parse(text).get("source") == fkey, text


#: The rider's window (fix-flag-cleanup-key-C1-3): keys of 178 to 185
#: characters whose home-written title line is over the registry's
#: flat-frontmatter cap on the base — a double quote and a backslash are
#: written longer than they stand in the key. The base refused each with
#: ``StoreRefused('bad_text')`` out of the home before the cut could
#: measure (measured on the base 8af183e3, 2026-12-07).
OVER_CAP_KEYS = [
    'a"' + "a" * 183,
    "a\\" + "a" * 183,
    '"' * 10 + "a" * 170,
    'a"' + "a" * 176,
]


def _home_line(name: str, value: str) -> int:
    """The length of the line the writer's home renders for the pair: a
    double quote and a backslash stand twice (the home's own escape)."""
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return len(f"{name}: ") + len(escaped) + 2


@pytest.mark.parametrize("key", OVER_CAP_KEYS)
def test_quote_and_backslash_keys_are_cut_and_written(key: str):
    """A key of the rider's window whose title line the home writes over
    the cap is cut and written, as its plain twin is: the story drafts,
    the ``flag`` and ``source`` read back, and the cut title is the
    longest prefix whose home-written line stays inside the cap — the
    ``StoreRefused('bad_text')`` the base answered turns red without the
    cut's catch (the round's row fix-flag-cleanup-key-title-cut-catch-out
    takes it out)."""
    text = _cleanup_text("S-9.01", "c-1", key, {"key": FINDING_KEY}, "u/x")
    front = parse(text)
    assert front.get("flag") == key, (key, text)
    assert front.get("source") == FINDING_KEY, (key, text)
    full_title = f"Remove flag {key}"
    cut = front.get("title")
    assert cut and full_title.startswith(cut), (key, text)
    assert _home_line("title", cut) <= _FLAT_LINE_LIMIT, (key, text)
    # maximality: the next character of the key would only fit when the
    # whole title already fits (the 178-key of the window)
    if cut != full_title:
        grown = cut + full_title[len(cut)]
        assert _home_line("title", grown) > _FLAT_LINE_LIMIT, (key, len(cut))


def test_title_cut_reraises_a_home_refusal_other_than_the_cap(monkeypatch):
    """The cut's catch reads the writer home's cap refusal as still too
    long, and every other ``StoreRefused`` of the home goes through as it
    stands, the title not cut (co-final-product-246-C1-1): the home is
    made to refuse with another code, and the refusal is raised out of
    ``_cleanup_text`` on the title's first measure. Without the guard —
    the round's row fix-flag-cleanup-key-title-cut-any-code — every code
    reads as still too long, the loop cuts the title to its plain
    remainder, and no refusal is raised at all: this test turns red."""
    import vsdd.state.registers as registers
    from vsdd.state.store import StoreRefused

    def refused(pairs):
        raise StoreRefused("other_code", "x")

    monkeypatch.setattr(registers, "render_frontmatter", refused)
    with pytest.raises(StoreRefused) as excinfo:
        _cleanup_text("S-9.01", "c-1", 'a"' + "a" * 183, {"key": FINDING_KEY},
                      "u/x")
    assert excinfo.value.code == "other_code"


def test_quoted_long_key_title_is_cut_through_the_home(tmp_path):
    """The rider's key 'a"' + 'a' * 183 through the real ``bin/vsdd``: the
    maintain run of a removal world whose flag carries the double quote
    drafts its cleanup story — the base answered exit 1, ``finding
    <key>: the frontmatter line 'title' is 207 characters; at most 200``
    (measured on the base 8af183e3) — the story validates, its ``flag``
    reads back, and the title is cut with its home-written line exactly
    at the registry's cap of 200."""
    from vsdd.config import load as load_config
    from vsdd.state.catalogue import stamp

    quoted = 'a"' + "a" * 183
    t, finding, run = FD.make_removal_world(tmp_path, removal="auto",
                                            key="a" * 185)
    # the world's plain record cannot ride the quoted key's definitions
    # line, so the quoted key's record is stamped beside it and the sweep
    # data redeposited for it: the record of a quoted key validates (the
    # same registry), the plain key's is left standing
    cfg = load_config(t.root / ".factory" / "factory.toml")
    stamped = stamp(t.root, "flag", quoted, {
        "title": quoted, "type": "boolean", "default": "false",
        "origin": "new", "story": "S-9.01", "lifetime": "temporary",
        "remove_when": "date:2026-01-01"}, config=cfg, tidy=False)
    odd = dict(finding)
    odd["key"] = "code:sweep/flags.remove-due"
    odd["location"] = {"path": stamped["path"]}
    FD.deposit_flags(t.root, run, odd)

    code, res, err = FD.vsdd_json(t.root, "story", "new-fix", "--maintain",
                                  "--run", run)
    assert code == 0 and res.get("ok") is True, (code, res, err)
    units = res.get("units") or []
    assert len(units) == 1, res
    hits = sorted((t.root / ".factory" / "stories").rglob(f"{units[0]['id']}.md"))
    assert len(hits) == 1, hits
    text = hits[0].read_text(encoding="utf-8")
    front = parse(text)
    assert front.get("flag") == quoted, text
    cut_title = "Remove flag " + quoted[:178]
    assert front.get("title") == cut_title, text
    title_line = 'title: "Remove flag a\\"' + "a" * 176 + '"'
    assert title_line in text, text
    assert _home_line("title", cut_title) == _FLAT_LINE_LIMIT, text
    vcode, val, verr = FD.vsdd_json(
        t.root, "validate", hits[0].relative_to(t.root).as_posix())
    assert vcode == 0 and val.get("ok") is True, (vcode, val, verr)
    errors = [p for p in (val.get("problems") or [])
              if p.get("severity") == "error"]
    assert not errors, val
    codes = {p.get("code") for p in (val.get("problems") or [])}
    assert codes <= {"criterion_unread"}, val
    code2, res2, err2 = FD.vsdd_json(t.root, "story", "new-fix", "--maintain",
                                     "--run", run)
    assert code2 == 0 and res2.get("ok") is True, (code2, res2, err2)
    found = [u.get("id") for u in (res2.get("units") or [])]
    assert found == [units[0]["id"]], res2


def test_finding_key_over_the_source_cap_is_refused_one_sentence(tmp_path):
    """A finding's key the ``source`` line cannot carry — 100 backslashes,
    which the home writes doubled at 210 characters — is refused in the
    home's one sentence, through the catcher and the real ``bin/vsdd``:
    exit 1, ``ok`` false, no story written. The source is never cut; the
    refusal is the named behaviour (fix-flag-cleanup-key-C1-3's second
    part, measured on the base 8af183e3)."""
    finding_key = "\\" * 100
    t, finding, run = FD.make_removal_world(tmp_path, removal="auto",
                                            key="checkout-v2")
    odd = dict(finding)
    odd["key"] = finding_key
    FD.deposit_flags(t.root, run, odd)
    code, res, err = FD.vsdd_json(t.root, "story", "new-fix", "--maintain",
                                  "--run", run)
    assert code == 1 and res.get("ok") is False, (code, res, err)
    assert res.get("error") == (
        f"finding {finding_key}: the frontmatter line 'source' is 210 "
        "characters; at most 200"), res
    kept = sorted(one for one in
                  (t.root / ".factory" / "stories").rglob("*.md")
                  if one.parent.name != "flags")
    assert [one.name for one in kept] == ["S-9.01.md", "S-9.02.md"], kept


@pytest.mark.parametrize("ch, stem, name",
                         [(chr(0x0B), "a%0Bb", "vt"),
                          (chr(0x2028), "a%E2%80%A8b", "u2028")])
def test_flag_key_with_a_line_break_is_refused_at_its_birth(
        tmp_path, ch: str, stem: str, name: str):
    """ORCH-1329, measured on the base 8af183e3 (2026-12-07): a flag whose
    key carries a character at which :meth:`str.splitlines` breaks a line
    cannot be born at all. The real scan reads the key and the survey's
    real fill stamps it — and the stamp is skipped: the record would not
    validate (``frontmatter_invalid``, then ``id_mismatch``: the reader
    splits the id line at the character), no record file is written, so
    the key can never reach the cleanup. The fill's refusal is where the
    key dies, and this test pins it there.

    Measured beside it on the base and refused the same way: U+2029,
    U+0085, the carriage return, the form feed, U+001C, U+001D and U+001E
    (nine keys of the rule's edge, beside the plain key recorded whole)."""
    from tests.unit import flags_plan_project as fp
    from vsdd.flags import fill as FL

    root = fp.project(tmp_path)
    fp.proposal(root, read_patterns=['flag\\("(?P<key>[^"]+)"\\)'])
    fp.decision_record(root)
    fp.approve(root, flags="named")
    fp.product(root, {f"src/flags/odd_{name}.py": f'x = flag("a{ch}b")\n'})

    answer = FL.fill(root)
    assert answer.get("state") == "filled", answer
    skipped = {row["key"]: row["reason"] for row in answer["skipped"]}
    assert f"a{ch}b" in skipped, answer
    reason = skipped[f"a{ch}b"]
    assert reason == (
        f".factory/stories/flags/{stem}.md would not validate: "
        "frontmatter_invalid: frontmatter line 2: unterminated or badly "
        "escaped \"-quoted string; escape interior quotes and end the "
        f"value with its quote; id_mismatch: .factory/stories/flags/{stem}"
        ".md: no id in the frontmatter"), reason
    assert not (root / ".factory" / "stories" / "flags" / f"{stem}.md").exists(), \
        answer
