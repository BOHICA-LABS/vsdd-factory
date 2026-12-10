"""The round's own tests (co-final-product-452, ORCH-2267): the basic-auth
cell of the redactor's matrix measured through the hook runner in gate mode,
the way the second confirmer of spec call co-final-spec-36 played it — a
blocked command that holds a curl call, the block event's command field read
back. Every value is made up here at run time; no secret-shaped string stands
in a test's name, an id or a message."""

from __future__ import annotations

import json
import random
import zlib
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry

ROW = next(row for row in registry.RULES if row.id == "secrets")

AGENT_TYPE = "vsdd-factory:demo-recorder"

# made up from parts at run time
USER = "al" + "ice"
VALUE = "p" + "W8" + "x9" + "qR" + "2"

FLAGS = (("user", "-u", "--user"), ("proxy-user", "-U", "--proxy-user"))
SPELLINGS = ("short-blank", "short-attached", "long-blank", "long-equals")


def _command(flag_short: str, flag_long: str, spelling: str, with_user: bool) -> str:
    pair_user = USER + ":" + VALUE if with_user else ":" + VALUE
    if spelling == "short-blank":
        pair = flag_short + " " + pair_user
    elif spelling == "short-attached":
        pair = flag_short + pair_user
    elif spelling == "long-blank":
        pair = flag_long + " " + pair_user
    else:
        pair = flag_long + "=" + pair_user
    return "curl -sS " + pair + " -d x https://example.com/api"


def _block_command(root: Path, command: str) -> str:
    payload = helpers.payload("PreToolUse/rules-secrets-bash.json")
    payload["cwd"] = str(root)
    payload["tool_input"] = {"command": command}
    payload["agent_type"] = AGENT_TYPE
    payload["agent_id"] = "agent-1"
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(root))
    assert code == 10, (command, err)
    events = []
    for path in sorted((root / "events").glob("*.jsonl")):
        for line in path.read_text().splitlines():
            if line:
                events.append(json.loads(line))
    blocks = [event for event in events if event.get("type") == "rule.block"]
    assert blocks, (command, events)
    return blocks[-1].get("command", "")


def test_gate_mode_block_event_masks_the_basic_auth_value(tmp_path):
    """ORCH-2267 through the runner: with a user name the value behind the
    long spelling followed by a blank is masked like every other spelling;
    without a user name the limit's kinds still show it."""
    root = helpers.make_project(tmp_path)
    for _flag_name, flag_short, flag_long in FLAGS:
        for spelling in SPELLINGS:
            for with_user in (True, False):
                command = _command(flag_short, flag_long, spelling, with_user)
                field = _block_command(root, command)
                if with_user or spelling == "long-equals":
                    assert VALUE not in field, (spelling, with_user, field)
                    assert "<redacted>" in field, (spelling, with_user, field)
                else:
                    # the named limit of 1.0, by kind: without a user name
                    # the value stands in the logged command
                    assert VALUE in field, (spelling, field)


class TestBoundKeptBehindTheGluedHeaderName:
    """The round's bound on the shape of the kept corpus' weaker line
    (ORCH-2267's second stop): the long spelling followed by a blank behind a
    url that carries a secret-bearing header's name glued on, whose value
    stands behind the fold. The long arm's value stops before the name, the
    header floor the user stage runs before still finds it, and the mark
    keeps every mask the base held. Every value is made up here at run
    time."""

    def test_the_base_mask_survives_behind_a_glued_header_name(self):
        from vsdd.events import redact

        head = "w" * 20  # made up: the corpus shape's first atom
        val = "m" * 24  # made up: the atom behind the header's colon
        text = (
            head
            + "--user https://host.example/p/q?x=1Proxy-Authorization: "
            + chr(10)
            + val
            + "X-Api-Key:"
        )
        out = redact(text)
        assert val not in out, out
        assert "Authorization" in out, out
        assert "X-Api-Key" not in out, out

    def test_proxy_user_spelling_of_the_same_shape(self):
        from vsdd.events import redact

        val = "m" * 24
        text = (
            "curl --proxy-user https://host.example/p/q?x=1X-Api-Key: "
            + chr(10)
            + val
            + "Authorization:"
        )
        out = redact(text)
        assert val not in out, out
        assert "X-Api-Key" in out, out


# The pass's cells, built from parts at run time the report's own cells tool
# builds them: six secret-bearing header names, the five gaps between a name
# and the line's end (the colon alone; the colon and a blank; a tab and the
# colon; a tab, the colon and a blank; a blank and the colon), the two long
# spellings of the user flags and the three short ones. No secret-shaped
# string stands here: every value is made up at run time, from seeds.
NAMES = ("Authorization", "authorization", "Cookie", "X-Api-Key", "Proxy-Authorization", "x-auth-token")
ANCHOR_NAMES = ("api-key", "x-api-key", "authorization", "cookie", "auth-token", "x-auth-token")
GAPS = (
    ("colon", ":"),
    ("colon-blank", ": "),
    ("tab-colon", chr(9) + ":"),
    ("tab-colon-blank", chr(9) + ": "),
    ("blank-colon", " :"),
)
LONG_FLAGS = (("user-long", "--user "), ("proxy-long", "--proxy-user "))
SHORT_FLAGS = (("u-blank", "-u "), ("u-attached", "-u"), ("U-blank", "-U "))
ALNUM = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def _seed(*parts) -> int:
    """A stable seed for one cell, so the made-up atoms are the cell's own
    at every run."""
    return zlib.crc32("|".join(str(part) for part in parts).encode())


def _atom(seed: int, n: int) -> str:
    return "".join(random.Random(seed).choice(ALNUM) for _ in range(n))


def _standing_part(name: str, gap: str) -> str:
    """The part of a glued secret-bearing header's name the long arm's
    anchor leaves standing behind the masked user value: the anchor's own
    match, which may begin at an ``x-`` inside the name — the ``x`` of
    ``Proxy-Authorization`` — the way the landed bound test reads the shape
    (the suffix the header floor needs to find the value behind it)."""
    lower = name.lower()
    at = min(
        found
        for found in (lower.find(word) for word in ("api-key", "authorization", "auth-token", "cookie"))
        if found != -1
    )
    if at >= 2 and lower[at - 2 : at] == "x-":
        at -= 2
    return name[at:] + gap


class TestTheHeaderFloorHoldsBehindEveryCut:
    """co-final-product-452's second pass, the bound by construction
    (ORCH-2267, co-final-product-452-C2-2, co-final-product-452-C2-1): the
    header floor's own value spans, read on the text as given, join the
    union the redactor masks, so no cut of an earlier stage — the user
    stage's long arm and short arm among them — can hide a value the
    header's own rule masks; the long arm's anchor takes the blank run
    before the colon, so the header's name stands behind the masked user
    value for every gap; and every header name the anchor reads is held by
    a test. Measured on the round's base: of the sixty long cells 36 showed
    the value behind a gap and of the ninety short cells all ninety did; on
    the pass's mark none does. Every value is made up here at run time."""

    @pytest.mark.parametrize("gap_name,gap", GAPS)
    @pytest.mark.parametrize("name", NAMES)
    @pytest.mark.parametrize("flag_id,flag", LONG_FLAGS)
    def test_long_spelling_value_masked_and_name_standing(self, flag_id, flag, name, gap_name, gap):
        a12 = _atom(_seed(flag_id, name, gap_name, 12), 12)
        a24 = _atom(_seed(flag_id, name, gap_name, 24), 24)
        text = "curl " + flag + "user:" + a12 + name + gap + chr(10) + a24
        from vsdd.events import redact

        out = redact(text)
        assert a24 not in out, (text, out)
        assert "<redacted>" in out, (text, out)
        # the long arm's value stops before the name: the anchor's own match
        # — name and its colon — stands behind the masked user value
        assert _standing_part(name, gap) in out, (text, out)

    @pytest.mark.parametrize("gap_name,gap", GAPS)
    @pytest.mark.parametrize("name", NAMES)
    @pytest.mark.parametrize("flag_id,flag", SHORT_FLAGS)
    def test_short_spelling_value_masked(self, flag_id, flag, name, gap_name, gap):
        a12 = _atom(_seed(flag_id, name, gap_name, 12), 12)
        a24 = _atom(_seed(flag_id, name, gap_name, 24), 24)
        text = "curl " + flag + "user:" + a12 + name + gap + chr(10) + a24
        from vsdd.events import redact

        out = redact(text)
        assert a24 not in out, (text, out)
        assert "<redacted>" in out, (text, out)

    @pytest.mark.parametrize("flag_id,flag", LONG_FLAGS)
    @pytest.mark.parametrize("name", ANCHOR_NAMES)
    def test_anchor_name_value_masked_and_name_standing(self, name, flag_id, flag):
        a12 = _atom(_seed("anchor", name, flag_id, 12), 12)
        a24 = _atom(_seed("anchor", name, flag_id, 24), 24)
        text = "curl " + flag + "user:" + a12 + name + ":" + chr(10) + a24
        from vsdd.events import redact

        out = redact(text)
        assert a24 not in out, (text, out)
        assert _standing_part(name, ":") in out, (text, out)

    # the unheld step of the union's walk (the pass's T2, co-final-product-
    # 452-r2-C1-2): where a span's head lies inside the union and its tail
    # does not, the walk goes on from the end of the union's interval. Behind
    # the three short spellings the short arm's cut ends inside the header's
    # quoted value, whose close stands on the next line — the value behind
    # the cut is reached through exactly that step. Behind the two long
    # spellings the same cases ride and hold nothing more: there the long
    # arm's value stops before the name.
    @pytest.mark.parametrize("name", NAMES)
    @pytest.mark.parametrize("flag_id,flag", SHORT_FLAGS)
    def test_short_spelling_cut_ends_inside_a_quoted_value(self, flag_id, flag, name):
        a12 = _atom(_seed("t2short", flag_id, name, 12), 12)
        b = _atom(_seed("t2short", flag_id, name, 6), 6)
        c = _atom(_seed("t2short", flag_id, name, 24), 24)
        text = "curl " + flag + "user:" + a12 + name + ':"' + b + chr(10) + c + '"'
        from vsdd.events import redact

        out = redact(text)
        assert c not in out, (text, out)
        assert "<redacted>" in out, (text, out)

    @pytest.mark.parametrize("name", NAMES)
    @pytest.mark.parametrize("flag_id,flag", LONG_FLAGS)
    def test_long_spelling_before_a_quoted_value_rides(self, flag_id, flag, name):
        a12 = _atom(_seed("t2long", flag_id, name, 12), 12)
        b = _atom(_seed("t2long", flag_id, name, 6), 6)
        c = _atom(_seed("t2long", flag_id, name, 24), 24)
        text = "curl " + flag + "user:" + a12 + name + ':"' + b + chr(10) + c + '"'
        from vsdd.events import redact

        out = redact(text)
        assert c not in out, (text, out)
        assert _standing_part(name, ":") in out, (text, out)


CONFIRMER_CELLS = (
    ("user-long-value", "curl --user user:-u user:", "value"),
    ("proxy-long-value", "curl --proxy-user user:-U user:", "value"),
    ("user-short-url", "-u-u --proxy-user user:-u https://", "url-tail"),
    ("proxy-short-url", "-U-U --user user:-U https://", "url-tail"),
)
SHAPE3_FLAGS = ("--user ", "--proxy-user ")
SHAPE3_NAMES = ("cookie", "x-api-key", "authorization", "auth-token")
SHAPE3_QUOTES = ("double", "single")
SHAPE3_WORDS = ("PASS" + "WORD", "TO" + "KEN")


class TestTheBasePipelineWholeInTheUnion:
    """The pass's bound by construction (the third pass, co-final-product-
    452-r2-C1-1 and ORCH-2314): the base's own pipeline, read with the
    base's one-arm user stage on the text as given, runs beside the cure's,
    and what it erases joins the union of masks, so that the cure can only
    add a mask — a character the base's redactor masks is masked. Measured
    on the pass's base (the second pass's mark): the four cells of the
    confirmer's shapes and the thirty-two cells of the third shape showed
    their values there, and the round generator's differential read weaker
    than the base on 31 of 40,000 trials (the first 1648, 1881, 2513, 3165,
    5307, 5641) and the wider mixture on 33 of 60,000 (the first 1583,
    10673). Every value is made up here at run time."""

    @pytest.mark.parametrize("kind,head,tail", CONFIRMER_CELLS)
    def test_confirmer_cell_value_masked(self, kind, head, tail):
        made_up = _atom(_seed("confirmer", kind, 12), 12)
        text = head + made_up
        from vsdd.events import redact

        out = redact(text)
        if tail == "value":
            assert made_up not in out, (text, out)
        else:
            # the base masks the run behind the url's scheme; the cure's
            # long arm cuts its own value and that run stands behind it
            assert "//" + made_up not in out, (text, out)

    @pytest.mark.parametrize("word", SHAPE3_WORDS)
    @pytest.mark.parametrize("quote", SHAPE3_QUOTES)
    @pytest.mark.parametrize("name", SHAPE3_NAMES)
    @pytest.mark.parametrize("flag", SHAPE3_FLAGS)
    def test_third_shape_value_masked_on_the_next_line(self, flag, name, quote, word):
        q = '"' if quote == "double" else "'"
        a = _atom(_seed("shape3", flag, name, quote, word, 5), 5)
        b = _atom(_seed("shape3", flag, name, quote, word, 6), 6)
        c = _atom(_seed("shape3", flag, name, quote, word, 66), 6)
        z = _atom(_seed("shape3", flag, name, quote, word, 14), 14)
        text = flag + name + ":" + q + a + " " + word + "=" + b + q + c + chr(10) + z + q + " tail"
        from vsdd.events import redact

        out = redact(text)
        assert z not in out, (text, out)
        assert "<redacted>" in out, (text, out)

    def test_one_arm_walk_equals_the_base_rule_cuts(self):
        """The walk with its long arm off is the base's one-arm user stage:
        its cuts are the base rule's own first arm, byte for byte the base's
        rule, over the landed generated corpus's pieces and the round's
        generator's pieces alike."""
        import re

        from vsdd.events import _auth_user_cuts

        base_rule = re.compile(r"(?i)(-u\s*[^\s:@/]++:)(\S+)")
        cred = "-".join(["bX9", "kQ4", "vAl", "ue7"])  # the landed corpus' own atom
        landed_pieces = [
            "-", "--", "-u", "-U", "a", "z", "9", "P", "W", "D", "T", "O",
            "K", "N", "S", "E", "=", ":", "@", "/", " ", "\t", "\n", '"',
            "'", chr(92), "\xa0", ";", "password", "PASSWORD", "Token",
            "SECRET", "API-KEY", "api-key", cred, "word", "\x0b", "\x0c",
            "user", "ser", "proxy-user", "--user", "--proxy-user",
        ]
        round_pieces = [
            "--user ", "--proxy-user ", "-u ", "-u", "-U ", "user:", "https://",
            "Authorization:", "authorization:", "Cookie:", "X-Api-Key:",
            "Proxy-Authorization:", "x-auth-token:", ": ", chr(9) + ":",
            " " + chr(9) + ":", " :", chr(10), chr(13) + chr(10),
        ]
        texts = []
        rng = random.Random(1207)  # the landed corpus' generator's seed
        for _ in range(1000):
            texts.append("".join(rng.choice(landed_pieces) for _ in range(rng.randint(0, 10))))
        for trial in range(1000):  # the round's generator's seed
            rng = random.Random(4711 + trial)
            body = "".join(rng.choice(round_pieces) for _ in range(rng.randint(2, 12)))
            if rng.random() < 0.5:
                body += "".join(rng.choice(ALNUM) for _ in range(rng.randint(4, 20)))
            texts.append(body)
        texts.append("")
        for text in texts:
            rule_spans = [match.span(2) for match in base_rule.finditer(text)]
            assert _auth_user_cuts(text, False) == rule_spans, text

    def test_differential_the_base_runs_whole_inside_the_union(self):
        """The differential, the round generator's mixture: the base's
        pipeline runs whole, with the base RULE's own cuts as its user stage
        (the rule's finditer and no walk) and the value pass's and the token
        spans of the text as given, and every character of its spans stands
        inside the product's spans — no mask of the base is given back,
        whatever the union's newer members do. 6,000 trials; on the pass's
        base six of the same trials were weaker than the base, the first
        1648, then 1881, 2513, 3165, 5307 and 5641."""
        import re

        from vsdd import events as ev

        base_rule = re.compile(r"(?i)(-u\s*[^\s:@/]++:)(\S+)")
        pieces = [
            "--user ", "--proxy-user ", "-u ", "-u", "-U ", "user:", "https://",
            "Authorization:", "authorization:", "Cookie:", "X-Api-Key:",
            "Proxy-Authorization:", "x-auth-token:", ": ", chr(9) + ":",
            " " + chr(9) + ":", " :", chr(10), chr(13) + chr(10),
        ]
        for trial in range(6000):
            rng = random.Random(4711 + trial)
            text = "".join(rng.choice(pieces) for _ in range(rng.randint(2, 12)))
            if rng.random() < 0.5:
                text += "".join(rng.choice(ALNUM) for _ in range(rng.randint(4, 20)))

            def base_cuts(cur, _rule=base_rule):
                return [match.span(2) for match in _rule.finditer(cur)]

            base_cover = set()
            for start, end in ev._base_pipeline(text, base_cuts)[1]:
                base_cover.update(range(start, end))
            for start, end in ev._header_extra_spans(text):
                base_cover.update(range(start, end))
            for start, end in ev._token_spans(text):
                base_cover.update(range(start, end))
            _product_out, product_spans = ev._redact_spans(text)
            product_cover = set()
            for start, end in product_spans:
                product_cover.update(range(start, end))
            missing = base_cover - product_cover
            assert not missing, (trial, text, sorted(missing)[:8])

    def test_differential_the_base_runs_whole_inside_the_union_wide(self):
        """The differential, the wider mixture: the round generator's pieces
        and the pieces of the landed scan-equality test
        (tests/unit/test_events.py,
        TestOnePassScansMatchTheirRules) as mix452.py builds them, 12,000
        trials; on the pass's base two of the same trials were weaker than
        the base, the first 1583 and 10673."""
        import re

        from vsdd import events as ev

        base_rule = re.compile(r"(?i)(-u\s*[^\s:@/]++:)(\S+)")
        cred = "-".join(["bX9", "kQ4", "vAl", "ue7"])  # the landed corpus' own atom
        round_pieces = [
            "--user ", "--proxy-user ", "-u ", "-u", "-U ", "user:", "https://",
            "Authorization:", "authorization:", "Cookie:", "X-Api-Key:",
            "Proxy-Authorization:", "x-auth-token:", ": ", chr(9) + ":",
            " " + chr(9) + ":", " :", chr(10), chr(13) + chr(10),
        ]
        landed_pieces = [
            "-", "--", "-u", "-U", "a", "z", "9", "P", "W", "D", "T", "O",
            "K", "N", "S", "E", "=", ":", "@", "/", " ", "\t", "\n", '"',
            "'", chr(92), "\xa0", ";", "password", "PASSWORD", "Token",
            "SECRET", "API-KEY", "api-key", cred, "word", "\x0b", "\x0c",
            "user", "ser", "proxy-user", "--user", "--proxy-user",
        ]
        pieces = round_pieces + landed_pieces
        for trial in range(12000):
            rng = random.Random(9452 + trial)
            out = []
            for _ in range(rng.randint(2, 16)):
                out.append(rng.choice(pieces))
                if rng.random() < 0.2:
                    out.append("".join(rng.choice(ALNUM) for _ in range(rng.randint(1, 12))))
            text = "".join(out)

            def base_cuts(cur, _rule=base_rule):
                return [match.span(2) for match in _rule.finditer(cur)]

            base_cover = set()
            for start, end in ev._base_pipeline(text, base_cuts)[1]:
                base_cover.update(range(start, end))
            for start, end in ev._header_extra_spans(text):
                base_cover.update(range(start, end))
            for start, end in ev._token_spans(text):
                base_cover.update(range(start, end))
            _product_out, product_spans = ev._redact_spans(text)
            product_cover = set()
            for start, end in product_spans:
                product_cover.update(range(start, end))
            missing = base_cover - product_cover
            assert not missing, (trial, text, sorted(missing)[:8])

    def test_long_spelling_run_cost_bound(self):
        """The base's run is guarded: where the text holds no long spelling
        followed by white space it is spared. Where the guard fires at every
        pair — a run of the long spellings with the short flag in every
        value — the cost stays linear and bounded, in the manner of the
        landed TestRedactorCostsOnLongRuns."""
        pair = "--user user:-" + "u "  # the short flag in every value, made up
        text = pair * (200000 // len(pair))
        import time

        from vsdd.events import redact

        began = time.perf_counter()
        redact(text)
        assert time.perf_counter() - began < 1.0
