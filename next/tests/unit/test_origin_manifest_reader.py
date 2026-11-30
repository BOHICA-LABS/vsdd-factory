"""The workflow manifest's reader and rules (plan origin-manifest.md 3.1, tests T1 to T8).

``parse``/``read`` leave only :class:`~vsdd.hooks.workflow_manifest.ManifestUnreadable`,
with the reason of the interface's table row by row; the digest, text and
entry rules are exercised by hand from packaging/workflow-manifest.md, and
the parser is held to an independent second reader by a differential test.

The plan names its tests ``UR::<name>``; they are collected here as the
classes ``TestReadPaths`` (T1, ``test_read_paths``), ``TestShapeRows`` (T2,
``test_shape_rows``), ``TestRoundTrip`` (T3), ``TestSecondReader`` (T4),
``TestDigests`` (T5), ``TestTextExamples`` (T6), ``TestEntriesFor`` (T7) and
``TestScriptState`` (T8).
"""

from __future__ import annotations

import os
import random
import re
import threading

import pytest
from vsdd.hooks import workflow_manifest as wm

from .origin_manifest_tree import make_tree

HEX = "0123456789abcdef"


def a_digest(seed: random.Random) -> str:
    return "".join(seed.choice(HEX) for _ in range(64))


# --------------------------------------------------------------- T1, T2 -----
# The reason table of 3.1.


class TestReadPaths:
    """``read``'s reasons, row by row; nothing else leaves."""

    def test_missing(self, tmp_path):
        with pytest.raises(wm.ManifestUnreadable) as raised:
            wm.read(tmp_path)
        assert raised.value.reason == "missing"

    def test_no_regular_file_is_unreadable(self, tmp_path):
        (tmp_path / "py").write_text("a file, so the path below it cannot exist")
        with pytest.raises(wm.ManifestUnreadable) as raised:
            wm.read(tmp_path)
        assert raised.value.reason == "unreadable"

    def test_directory_at_the_path_is_unreadable(self, tmp_path):
        path = tmp_path / "py" / "vsdd" / "hooks" / "workflow-scripts.toml"
        path.parent.mkdir(parents=True)
        path.mkdir()
        with pytest.raises(wm.ManifestUnreadable) as raised:
            wm.read(tmp_path)
        assert raised.value.reason == "unreadable"

    def test_over_max_bytes_is_unreadable(self, tmp_path):
        path = tmp_path / "py" / "vsdd" / "hooks" / "workflow-scripts.toml"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"# " + b"x" * wm.MAX_BYTES)
        with pytest.raises(wm.ManifestUnreadable) as raised:
            wm.read(tmp_path)
        assert raised.value.reason == "unreadable"

    def test_not_utf8_is_unparseable(self, tmp_path):
        path = tmp_path / "py" / "vsdd" / "hooks" / "workflow-scripts.toml"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"\xff\xfe\x00stale")
        with pytest.raises(wm.ManifestUnreadable) as raised:
            wm.read(tmp_path)
        assert raised.value.reason == "unparseable"

    def test_exact_shape_parses(self, tmp_path):
        path = tmp_path / "py" / "vsdd" / "hooks" / "workflow-scripts.toml"
        path.parent.mkdir(parents=True)
        path.write_text(wm.render({"story": wm.Entry(sha256=a_digest(random.Random(1)), size=3)}),
                        encoding="utf-8")
        manifest = wm.read(tmp_path)
        assert set(manifest.scripts) == {"story"}

    def test_detail_is_one_line_without_content(self, tmp_path):
        path = tmp_path / "py" / "vsdd" / "hooks" / "workflow-scripts.toml"
        path.parent.mkdir(parents=True)
        secret = "story = { sha256 = \"9f2cbeef\", bytes = 1 }\n"
        path.write_text(secret, encoding="utf-8")
        with pytest.raises(wm.ManifestUnreadable) as raised:
            wm.read(tmp_path)
        assert "\n" not in raised.value.detail
        assert "9f2cbeef" not in raised.value.detail

    def test_a_fifo_at_the_path_is_unreadable_without_blocking(self, tmp_path):
        # A FIFO at the manifest's path is judged by its stat before anything
        # is opened, so no read can hang (WR-origin-manifest-4).
        path = tmp_path / "py" / "vsdd" / "hooks" / "workflow-scripts.toml"
        path.parent.mkdir(parents=True)
        os.mkfifo(path)
        result: list[str] = []

        def run():
            try:
                wm.read(tmp_path)
            except wm.ManifestUnreadable as exc:
                result.append(exc.reason)
            except Exception as exc:  # a regression names itself
                result.append(type(exc).__name__)

        # daemon: a regression that blocks on the FIFO must fail this test and
        # still let the pytest process exit (WR-origin-manifest-C1-2)
        worker = threading.Thread(target=run, daemon=True)
        worker.start()
        worker.join(5.0)
        assert not worker.is_alive(), "read blocked on the fifo"
        assert result == ["unreadable"]


class TestShapeRows:
    """Each wrong shape is ``invalid``; without the fault it parses."""

    def test_key_beside_scripts(self):
        text = wm.HEADER + "[scripts]\nstory = { sha256 = \"%s\", bytes = 1 }\n" % a_digest(random.Random(2))
        other = wm.HEADER + "[tables]\nx = 1\n\n[scripts]\n"
        with pytest.raises(wm.ManifestUnreadable) as raised:
            wm.parse(other)
        assert raised.value.reason == "invalid" and "tables" in raised.value.detail
        assert wm.parse(text).scripts["story"].size == 1

    def test_scripts_not_a_table(self):
        with pytest.raises(wm.ManifestUnreadable) as raised:
            wm.parse(wm.HEADER + "scripts = 1\n")
        assert raised.value.reason == "invalid"

    def test_entry_not_a_table(self):
        digest = a_digest(random.Random(3))
        with pytest.raises(wm.ManifestUnreadable) as raised:
            wm.parse(f'{wm.HEADER}[scripts]\nstory = "{digest}"\n')
        assert raised.value.reason == "invalid" and "story" in raised.value.detail

    def test_entry_keys_not_exact(self):
        digest = a_digest(random.Random(4))
        for row in (f'story = {{ sha256 = "{digest}" }}',
                    f'story = {{ sha256 = "{digest}", bytes = 1, extra = 2 }}'):
            with pytest.raises(wm.ManifestUnreadable) as raised:
                wm.parse(f"{wm.HEADER}[scripts]\n{row}\n")
            assert raised.value.reason == "invalid"
            assert wm.parse(f'{wm.HEADER}[scripts]\nstorie = {{ sha256 = "{digest}", '
                            f"bytes = 1 }}\n")  # a sound neighbour parses

    def test_sha256_not_lower_hex(self):
        good = a_digest(random.Random(5))
        for digest in (good.upper(), good[:-1], "z" + good[1:], 5):
            with pytest.raises(wm.ManifestUnreadable) as raised:
                wm.parse(f'{wm.HEADER}[scripts]\nstory = {{ sha256 = {digest!r}, bytes = 1 }}\n'
                         .replace("'", '"'))
            assert raised.value.reason == "invalid"
            assert "sha256" in raised.value.detail

    def test_bytes_bool_negative_and_text(self):
        digest = a_digest(random.Random(6))
        for value in ("true", "-1", '"1"'):
            with pytest.raises(wm.ManifestUnreadable) as raised:
                wm.parse(f'{wm.HEADER}[scripts]\nstory = {{ sha256 = "{digest}", '
                         f"bytes = {value} }}\n")
            assert raised.value.reason == "invalid"
            assert "bytes" in raised.value.detail

    def test_bad_name(self):
        digest = a_digest(random.Random(7))
        for name in ("Story", "my script", "caf\xe9", "a*", "", "x_y"):
            body = f'[scripts]\n"{name}" = {{ sha256 = "{digest}", bytes = 1 }}\n'
            with pytest.raises(wm.ManifestUnreadable) as raised:
                wm.parse(wm.HEADER + body)
            assert raised.value.reason == "invalid"

    def test_two_names_one_digest(self):
        digest = a_digest(random.Random(8))
        text = (f'{wm.HEADER}[scripts]\nstory = {{ sha256 = "{digest}", bytes = 1 }}\n'
                f'wave = {{ sha256 = "{digest}", bytes = 1 }}\n')
        with pytest.raises(wm.ManifestUnreadable) as raised:
            wm.parse(text)
        assert raised.value.reason == "invalid" and "wave" in raised.value.detail

    def test_empty_rows(self):
        for text in (wm.HEADER, wm.HEADER + "[scripts]\n", ""):
            with pytest.raises(wm.ManifestUnreadable) as raised:
                wm.parse(text)
            assert raised.value.reason == "empty"

    def test_deeply_nested_brackets_are_unparseable(self):
        # Deep nesting in a row's value: tomllib's recursion is a refusal,
        # never an escaped RecursionError (WR-origin-manifest-3).
        deep = wm.HEADER + "[scripts]\nstory = " + "[" * 2000 + "]" * 2000 + "\n"
        with pytest.raises(wm.ManifestUnreadable) as raised:
            wm.parse(deep)
        assert raised.value.reason == "unparseable"

    def test_only_the_written_shape_parses(self):
        # The reader refuses anything that is not render() of its own rows
        # (WR-origin-manifest-15): a sub-table, unsorted rows, slack
        # spellings, a hexadecimal integer, a text without the header line.
        digest = a_digest(random.Random(9))
        other = a_digest(random.Random(19))

        def row(name: str, size: int, which: str) -> str:
            return f'{name} = {{ sha256 = "{which}", bytes = {size} }}\n'

        sound = wm.HEADER + "[scripts]\n" + row("story", 1, digest) + row("wave", 2, other)
        assert set(wm.parse(sound).scripts) == {"story", "wave"}
        unsorted = wm.HEADER + "[scripts]\n" + row("wave", 2, other) + row("story", 1, digest)
        slack = wm.HEADER + "[scripts]\n" + f'story = {{  sha256 = "{digest}", bytes = 1 }}\n'
        hexint = wm.HEADER + "[scripts]\n" + f'story = {{ sha256 = "{digest}", bytes = 0x1 }}\n'
        subtable = sound + "[scripts.other]\nwords = 1\n"
        no_header = "[scripts]\n" + row("story", 1, digest)
        for text in (unsorted, slack, hexint, subtable, no_header):
            with pytest.raises(wm.ManifestUnreadable) as raised:
                wm.parse(text)
            assert raised.value.reason == "invalid", text


# ----------------------------------------------------------- T3, T4, T5 -----
# The render, the second reader and the digests.


class TestRoundTrip:
    def test_parse_of_render_is_sorted_with_line_feeds(self):
        entries = {
            "wave": wm.Entry(sha256=a_digest(random.Random(9)), size=121990),
            "story": wm.Entry(sha256=a_digest(random.Random(10)), size=118213),
        }
        text = wm.render(entries)
        assert "\r" not in text and text.endswith("\n")
        assert text.startswith(wm.HEADER) and "[scripts]\n" in text
        names = [line.split(" = ", 1)[0] for line in text.splitlines()[2:]]
        assert names == sorted(names)
        again = wm.parse(text)
        assert again.scripts == entries

    def test_render_is_the_specified_shape(self):
        text = wm.render({"story": wm.Entry(sha256="ab" * 32, size=7)})
        assert text == (wm.HEADER + "[scripts]\n"
                        + 'story = { sha256 = "%s", bytes = 7 }\n' % ("ab" * 32))


SECOND_ROW = re.compile(r'\A([a-z][a-z0-9-]{0,63}) = \{ sha256 = "([0-9a-f]{64})", bytes = (\d+) \}\Z')


def second_reader(text: str) -> dict:
    """The manifest, read again from the sentences of the spec file: the
    header line whole, ``[scripts]``, then the rows exactly as written, in
    order, ending with a line feed.

    Independent of :func:`vsdd.hooks.workflow_manifest.parse`: its own line
    grammar and its own checks of the same sentences, two names with one
    digest among them. Any fault raises.
    """
    lines = text.split("\n")
    if len(lines) < 3 or lines[-1] != "":
        raise ValueError("shape")
    if lines[0] != wm.HEADER[:-1]:
        raise ValueError("the header line")
    if lines[1] != "[scripts]":
        raise ValueError("no [scripts] table")
    rows: dict[str, tuple[str, int]] = {}
    digests: set[str] = set()
    previous = ""
    for line in lines[2:-1]:
        match = SECOND_ROW.match(line)
        if not match:
            raise ValueError(f"not a row: {line}")
        name, digest, size = match.group(1), match.group(2), int(match.group(3))
        if name <= previous:
            raise ValueError(f"rows out of order or repeated at {name}")
        previous = name
        if digest in digests:
            raise ValueError(f"two names with the digest of {name}")
        digests.add(digest)
        rows[name] = (digest, size)
    if not rows:
        raise ValueError("empty")
    return dict(sorted(rows.items()))


def outcome(parser, text: str) -> tuple:
    try:
        manifest = parser(text)
    except wm.ManifestUnreadable as exc:
        return ("raise", exc.reason)
    except Exception as exc:  # the second reader's own vocabulary
        return ("raise", type(exc).__name__)
    if isinstance(manifest, wm.Manifest):
        return ("ok", {name: (row.sha256, row.size) for name, row in manifest.scripts.items()})
    return ("ok", dict(manifest))


class TestSecondReader:
    """2,000 generated and mutated texts: both readers agree."""

    def test_differential(self):
        seed = random.Random(36)
        alphabet = "abcdefghijklmnopqrstuvwxyz0123456789-\"{}=. \n[],"
        for _ in range(2000):
            count = seed.randint(0, 3)
            entries = {
                "w" + "".join(seed.choice("abcdefghij") for _ in range(4)) + str(number):
                    wm.Entry(sha256=a_digest(seed), size=seed.randrange(0, 200000))
                for number in range(count)
            }
            text = wm.render(entries)
            choice = seed.randrange(8)
            if choice == 0 and text:
                spot = seed.randrange(len(text))
                text = text[:spot] + text[spot + 1:]
            elif choice == 1:
                spot = seed.randrange(len(text) + 1)
                text = text[:spot] + seed.choice(alphabet) + text[spot:]
            elif choice == 2 and text:
                spot = seed.randrange(len(text))
                text = text[:spot] + seed.choice(alphabet) + text[spot + 1:]
            elif choice == 3:
                text = text[:seed.randrange(len(text) + 1)]
            elif choice == 4:
                lines = text.splitlines(True)
                if len(lines) > 2:
                    spot = seed.randrange(len(lines))
                    text = "".join(lines[:spot] + [lines[spot]] + lines[spot:])
            elif choice == 5 and text:
                spot = seed.randrange(len(text))
                text = text[:spot] + text[spot].swapcase() + text[spot + 1:]
            elif choice == 6:
                # a copied digest: two names, one digest (WR-origin-manifest-15)
                names = sorted(entries)
                if len(names) >= 2:
                    text = text.replace(entries[names[1]].sha256, entries[names[0]].sha256)
            elif choice == 7:
                # the sub-table form the written grammar refuses
                text = text + "[scripts.other]\nwords = 1\n"
            real = outcome(wm.parse, text)
            other = outcome(second_reader, text)
            if real[0] == "ok" and other[0] == "ok":
                assert real == other, f"disagreement on\n{text!r}\n{real}\n{other}"
            else:
                assert real[0] == other[0] == "raise", \
                    f"disagreement on\n{text!r}\n{real}\n{other}"

    def test_duplicates_agree_neither_way(self):
        digest = a_digest(random.Random(11))
        text = (f'{wm.HEADER}[scripts]\nstory = {{ sha256 = "{digest}", bytes = 1 }}\n'
                f'wave = {{ sha256 = "{digest}", bytes = 1 }}\n')
        assert outcome(wm.parse, text)[0] == "raise"


class TestDigests:
    def test_name_of_hit_miss_and_one_digit_off(self):
        digest = a_digest(random.Random(12))
        manifest = wm.parse(f'{wm.HEADER}[scripts]\nstory = {{ sha256 = "{digest}", bytes = 1 }}\n')
        assert manifest.name_of(digest) == "story"
        assert manifest.name_of(a_digest(random.Random(13))) == ""
        off = digest[:-1] + ("0" if digest[-1] != "0" else "1")
        assert manifest.name_of(off) == ""

    def test_text_digest_of_the_two_prelude_characters(self):
        digest, size = wm.text_digest("·—")
        assert size == 5
        assert digest == wm.digest_of(b"\xc2\xb7\xe2\x80\x94")

    def test_lone_surrogate_passes_by_surrogatepass(self):
        digest, size = wm.text_digest("\ud800")
        assert size == 3
        assert digest == wm.digest_of(b"\xed\xa0\x80")


# ------------------------------------------------------------ T6, T7, T8 ----
# The text, entry and state rules.


class TestTextExamples:
    def test_sound_examples(self):
        assert wm.text_problems(b"") == []
        assert wm.text_problems("·—\n".encode()) == []

    def test_not_utf8_short_circuits(self):
        assert wm.text_problems(b"\xff") == ["not-utf8"]
        assert wm.text_problems(b"\xff\r\x00") == ["not-utf8"]

    def test_bom_first_and_later(self):
        assert wm.text_problems(b"\xef\xbb\xbfone") == ["bom"]
        assert wm.text_problems(b"one\xef\xbb\xbftwo") == []

    def test_carriage_returns(self):
        assert wm.text_problems(b"one\r\ntwo") == ["carriage-return"]
        assert wm.text_problems(b"one\rtwo") == ["carriage-return"]

    def test_nul(self):
        assert wm.text_problems(b"one\x00") == ["nul"]

    def test_all_three_in_order(self):
        assert wm.text_problems(b"\xef\xbb\xbf\r\x00") == ["bom", "carriage-return", "nul"]

    def test_non_ascii_only_when_ASCII_ONLY(self, monkeypatch):
        monkeypatch.setattr(wm, "ASCII_ONLY", True)
        assert wm.text_problems("·\n".encode()) == ["non-ascii"]
        monkeypatch.setattr(wm, "ASCII_ONLY", False)
        assert wm.text_problems("·\n".encode()) == []


class TestEntriesFor:
    def test_zero_and_one(self):
        assert wm.entries_for({}) == ({}, [])
        entries, problems = wm.entries_for({"story": b"text\n"})
        assert set(entries) == {"story"} and problems == []

    def test_two_distinct(self):
        entries, problems = wm.entries_for({"story": b"a\n", "wave": b"b\n"})
        assert set(entries) == {"story", "wave"} and problems == []

    def test_two_equal(self):
        entries, problems = wm.entries_for({"story": b"a\n", "wave": b"a\n"})
        # both names out: no row of the pair could distinguish them
        # (WR-origin-manifest-20)
        assert entries == {}
        assert problems == ["story, wave: same-bytes"]
        entries, problems = wm.entries_for({"story": b"a\n", "wave": b"a\n", "third": b"b\n"})
        assert set(entries) == {"third"}
        assert problems == ["story, wave: same-bytes"]

    def test_bad_names(self):
        for name in ("my script", "caf\xe9", "a*", "Story", ""):
            entries, problems = wm.entries_for({name: b"x\n"})
            assert entries == {} and problems == [f"{name}: bad-name"]

    def test_text_words_and_sound_only(self):
        entries, problems = wm.entries_for({"good": b"ok\n", "cr": b"a\rb"})
        assert set(entries) == {"good"}
        assert problems == ["cr: carriage-return"]

    def test_never_raises_on_anything(self):
        wm.entries_for({"": b"", "\x00": bytes(range(256)), "ok": b"\xff\xfe"})


class TestScriptState:
    def test_direct_children_only(self, tmp_path):
        root, _plugin = make_tree(tmp_path, {"story": b"a\n"})
        (root / "plugins" / "vsdd-factory" / "workflows" / "sub").mkdir()
        (root / "plugins" / "vsdd-factory" / "workflows" / "sub" / "y.js").write_bytes(b"b\n")
        assert set(wm.script_files(root / "plugins" / "vsdd-factory")) == {"story"}

    def test_five_states(self, tmp_path):
        root, plugin = make_tree(tmp_path, {"story": b"a\n"})
        data = b"a\n"
        digest = wm.digest_of(data)
        manifest = wm.parse(wm.render({"story": wm.Entry(sha256=digest, size=len(data)),
                                       "gone": wm.Entry(sha256=wm.digest_of(b"zz"), size=2)}))
        assert wm.script_state(plugin, "story", manifest) == "matches"
        (plugin / "workflows" / "story.js").write_bytes(b"b\n")
        assert wm.script_state(plugin, "story", manifest) == "differs"
        (plugin / "workflows" / "story.js").unlink()
        assert wm.script_state(plugin, "story", manifest) == "missing"
        assert wm.script_state(plugin, "new", manifest) == "not in the manifest"
        (plugin / "workflows" / "broken.js").write_bytes(b"b\n")
        (plugin / "workflows" / "story.js").mkdir()
        assert wm.script_state(plugin, "story", manifest) == "unreadable"

    def test_same_length_other_bytes_differs(self, tmp_path):
        root, plugin = make_tree(tmp_path, {"story": b"abc\n"})
        manifest = wm.parse(wm.render({"story": wm.Entry(sha256=wm.digest_of(b"xyz\n"), size=4)}))
        assert wm.script_state(plugin, "story", manifest) == "differs"

    def test_a_workflows_dir_without_search_permission_is_unreadable(self, tmp_path):
        # Unreadable, never an escaped PermissionError nor a false 'missing'
        # (WR-origin-manifest-4).
        root, plugin = make_tree(tmp_path, {"story": b"a\n"})
        digest = wm.digest_of(b"a\n")
        manifest = wm.parse(wm.render({"story": wm.Entry(sha256=digest, size=2)}))
        (plugin / "workflows").chmod(0)
        try:
            assert wm.script_state(plugin, "story", manifest) == "unreadable"
        finally:
            (plugin / "workflows").chmod(0o755)
