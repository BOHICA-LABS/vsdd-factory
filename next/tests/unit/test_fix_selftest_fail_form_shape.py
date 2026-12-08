"""The selftest's judge reads the fail form's shape before the masks
(ORCH-1336, round fix-selftest-fail-form-shape).

``vsdd hooks selftest`` carries the launcher's own sentence in the
``launch_failed`` detail: the message without the fixed tail, the code in
brackets. The judge read the fail form's shape a second time out of a text
it had already masked — the branch that matches ``_LAUNCH_LINE`` again on
the masked line of a wrapped pick — and where a redactor masks a
secret-bearing header's value to the end of its line (the ruling of
ORCH-985), that value's mask ate the code and the words behind it: the
plain fail form's detail ended at the mark, and a wrapped fail form's
detail began with the product's prefix again (measured on the lay of
co-final-product-120: sixteen of sixty-four details another text than their
plain twins'; not one character of a value riding on either tree).

The rule of this round: the fail form's shape is read BEFORE the masks and
never from a masked text. The message and the code are parted by place on
the cleaned line, the two masking orders read the message alone, the code
is the form's own word, masked apart and put back in its brackets.

These tests are held on this tree's own redactor — which masks one word
behind such a colon, so the header kinds are green here without the round —
by PLANTING the ruling's mask in the place of the ``redact`` the judge
imports: a function that masks from a secret-bearing header's value to its
line's end, the base's own masks beneath it. Under the plant, on the tree
before the round, the plain fail form loses its code and a wrapped fail
form keeps the product's prefix: those cases are red there, by measurement
(recorded in the round's outcome). Every secret-shaped string below is
built from parts at run time and named by its kind and its place; none is
written whole.
"""

from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from vsdd.cli import cmd_hooks

STATUS_TEXT = "exit 2 with no block line on stderr"

#: The launcher's gate-mode grammar (launch.sh's ``fail``): the pick reads a
#: line of this form, takes the message without the fixed tail and keeps the
#: code in brackets (ORCH-842).
_FAIL_CODE = "py_floor"


def _fail_form(msg: str, code: str = _FAIL_CODE) -> str:
    """The launcher's gate-mode sentence around ``msg`` (the fail form)."""
    return (
        "vsdd-factory: "
        + msg
        + " Guarded tool calls are blocked until this is fixed. ["
        + code
        + "]"
    )


def _case():
    return SimpleNamespace(rule="fixture-decide", code="no_decision")


def _carried(detail: str) -> str:
    """What the FAIL line carries behind the fixed status text."""
    assert detail.startswith(STATUS_TEXT + ": "), detail
    return detail[len(STATUS_TEXT) + 2 :]


# The planted redactor: the base's own masks first, then the ruling of
# ORCH-985 — behind a secret-bearing header's colon the value and every
# character of the line behind it are one mark.


_ORIGINAL_REDACT = staticmethod(cmd_hooks.redact)

_PLANT_HEADER = re.compile(
    r"(?i)((?:x-)?(?:api-key|authorization|cookie|auth-token)\s*:\s*)(\S.*)"
)


def _plant(text: str) -> str:
    return _PLANT_HEADER.sub(
        lambda m: m.group(1) + "<redacted>", _ORIGINAL_REDACT(text)
    )


@pytest.fixture
def to_line_end_redact(monkeypatch):
    """The judge's ``redact`` replaced by the ruling's mask to the line's
    end: on the tree before the round the fail form's code is lost behind
    such a header, which is what this file's red cases measure."""
    monkeypatch.setattr(cmd_hooks, "redact", _plant)


def _a_cookie_world():
    """One launcher sentence whose message carries a cookie pair: the value
    and its parts are made up here and named by their kind."""
    value = "ss" + "k7" * 9  # 20 characters of the value, made up
    msg = "error: seen Cookie: session=" + value + " in the output"
    return value, msg


def test_the_plant_masks_a_headers_value_to_its_lines_end():
    """The planted redactor itself: behind the header's colon the value and
    the words behind it are one mark, on a single line, and a line without
    such a header is the base's own answer."""
    masked = _plant("error: seen Cookie: session=ab12cd34ef56ab12cd34 in the output")
    assert masked == "error: seen Cookie: <redacted>", masked
    bare = "the launcher could not start, uv is missing"
    assert _plant(bare) == bare, bare


def test_the_plain_fail_form_keeps_its_code(to_line_end_redact):
    """ORCH-1336, red on the tree the round is cut from: the plain fail
    form's detail ends in the launcher's code in brackets, though a header
    in the message is masked to its line's end — the code is the form's own
    word, read before the masks, masked apart and put back."""
    value, msg = _a_cookie_world()
    status, detail = cmd_hooks._judge(_case(), 2, _fail_form(msg) + "\n", {})
    assert status == "launch_failed"
    carried = _carried(detail)
    assert "<redacted>" in carried, carried
    assert value not in carried, carried
    assert carried.endswith(" [" + _FAIL_CODE + "]"), (
        f"the plain fail form's detail loses the launcher's code: {carried!r}"
    )


def test_the_fail_form_wrappers_equal_their_plain_twin(to_line_end_redact):
    """ORCH-1336, red on the tree the round is cut from: a fail form ending
    in a carriage return and one behind a leading space carry the plain
    twin's detail — the message with the value masked, the fixed tail taken
    off once, the code in brackets, no product prefix."""
    value, msg = _a_cookie_world()
    plain = _carried(
        cmd_hooks._judge(_case(), 2, _fail_form(msg) + "\n", {})[1]
    )
    assert plain.endswith(" [" + _FAIL_CODE + "]"), plain
    for name, raw in (
        ("fail-form carriage return", _fail_form(msg) + "\r"),
        ("fail-form leading space", " " + _fail_form(msg)),
    ):
        status, detail = cmd_hooks._judge(_case(), 2, raw + "\n", {})
        assert status == "launch_failed", name
        carried = _carried(detail)
        assert carried == plain, (
            f"{name}: the wrapped fail form's detail is not its plain "
            f"twin's: {carried!r}"
        )
        assert not carried.startswith("vsdd-factory: "), (
            f"{name}: the product's prefix stands in the detail"
        )
        assert value not in carried, f"{name}: a part of the value rides"


def test_the_prefixed_and_bare_lines_end_at_the_mark(to_line_end_redact):
    """The redactor's own ruling stands beside the round's: where the pick
    is a prefixed or a bare line, the words behind the header's value are
    masked with the value — the detail ends at the mark, no character of
    the value rides, and no answer of this round moves them."""
    value, msg = _a_cookie_world()
    for name, raw in (
        ("prefixed plain", "vsdd-factory: " + msg),
        ("prefixed leading space", " vsdd-factory: " + msg),
        ("prefixed leading bell", "\x07vsdd-factory: " + msg),
        ("bare line", msg),
    ):
        status, detail = cmd_hooks._judge(_case(), 2, raw + "\n", {})
        assert status == "launch_failed", name
        carried = _carried(detail)
        assert "<redacted>" in carried, f"{name}: no value is masked"
        assert value not in carried, f"{name}: a part of the value rides"
        assert carried.endswith("<redacted>"), (
            f"{name}: the words behind the header's value ride the detail"
        )


def test_a_token_shaped_code_is_masked(to_line_end_redact):
    """The code is the form's own word, masked apart: a hostile line whose
    code is itself token-shaped (any run of letters, digits and underscores
    the grammar takes) keeps the detail from carrying it, built from parts
    here and never written whole."""
    token = "ghp_" + "a7" * 10  # 24 characters of the token charset, made up
    form = (
        "vsdd-factory: the runner answered Guarded tool calls are blocked "
        "until this is fixed. [" + token + "]"
    )
    status, detail = cmd_hooks._judge(_case(), 2, form + "\n", {})
    assert status == "launch_failed"
    carried = _carried(detail)
    assert token not in carried, carried
    assert "a7a7" not in carried, f"a part of the token rides: {carried!r}"
    assert carried.endswith(" [<redacted>]"), (
        f"the token-shaped code is not masked in its brackets: {carried!r}"
    )
    # the same hostile code behind a message whose own mask ran to its end:
    # the token-shaped code is no launcher's own (ORCH-1520), so nothing is
    # given back for it — the detail ends at the mark, the tree's joined
    # answer
    value = "uu" + "w3" * 9
    form = (
        "vsdd-factory: error: seen Cookie: session=" + value
        + " Guarded tool calls are blocked until this is fixed. [" + token + "]"
    )
    status, detail = cmd_hooks._judge(_case(), 2, form + "\n", {})
    assert status == "launch_failed"
    carried = _carried(detail)
    assert token not in carried, carried
    assert "a7a7" not in carried, f"a part of the token rides: {carried!r}"
    assert carried.endswith("<redacted>"), (
        f"the code's place is not the tree's joined answer: {carried!r}"
    )


def test_the_bound_counts_what_it_counts_today(to_line_end_redact):
    """(P1)(iii): the bound of 300 counts what it counts today. A message
    whose carried length runs from 296 to 311 characters, with a masked
    value early in it, is cut where its plain twin — the same sentence with
    no secret-shaped part in it — is cut: the cut mark on both or on
    neither, and no part of the value rides at any length."""
    for length in range(296, 312):
        target_msg = length - 11  # the tail " [py_floor]" is 11 characters
        head = "error: seen Cookie: session="
        value = "ss" + "k7" * 9
        fill = target_msg - len(head) - len(value) - len(" in the output") - 1
        assert fill >= 0, length
        mine = head + value + " in the output" + " " + "p" * fill
        assert len(mine) == target_msg, (length, len(mine))
        twin_seed = "a cookie was carried whole in the line of the launcher"
        twin = twin_seed + " " + "p" * (target_msg - len(twin_seed) - 1)
        assert len(twin) == target_msg, (length, len(twin))
        mine_status, mine_detail = cmd_hooks._judge(
            _case(), 2, _fail_form(mine) + "\n", {}
        )
        twin_status, twin_detail = cmd_hooks._judge(
            _case(), 2, _fail_form(twin) + "\n", {}
        )
        assert mine_status == twin_status == "launch_failed", length
        mine_carried, twin_carried = _carried(mine_detail), _carried(twin_detail)
        assert (mine_carried.endswith(" ...")) == (
            twin_carried.endswith(" ...")
        ), f"{length}: the cut does not fall where the plain twin's falls"
        assert value not in mine_carried, f"{length}: a part of the value rides"


def _joined_orders(raw):
    """The judge's own base and masking orders for a launcher's line that is
    a fail form, computed on this tree's redactor: the pick carves the line
    it took, and the two orders read what it carved — the same reads
    ``_judge`` makes, computed here so the corner holds by relation and not
    by a pinned text."""
    raw_form = cmd_hooks._LAUNCH_LINE.match(raw)
    came_as = (
        f"{raw_form.group('msg')} [{raw_form.group('code')}]"
        if raw_form
        else raw
    )
    base = cmd_hooks._clean_carried(came_as)
    order_a = cmd_hooks.redact(base)
    order_b = cmd_hooks._clean_carried(cmd_hooks.redact(came_as))
    kept = cmd_hooks._kept_indices(base, order_a) & cmd_hooks._kept_indices(
        base, order_b
    )
    return base, order_a, order_b, kept


def test_the_corner_where_the_messages_last_word_takes_the_code():
    """(P2)(a)'s corner, held by relation on whatever redactor the tree
    has: a message whose last word takes the code as its value on the
    joined line — a header's name and colon with nothing behind it, a flag
    that asks a value behind a blank, and their kin. The tree's own joined
    answer is computed here through the tree's ``redact``: the detail shows
    no character that answer hides, and the code stands in the detail only
    where that answer kept it, or where the ruling gives it back — the one
    mark that hides the code is the message's last value running to the
    line's end. Lines with no secret-shaped part keep their pinned texts in
    test_the_answers_without_a_secret_are_the_trees_own."""
    for name, msg in (
        ("a header's name and colon with nothing behind it", "checking Authorization:"),
        ("a flag that asks a value behind a blank", "try --password"),
        (
            "a header's name and a flag's value at the message's end",
            "seen Authorization: --password",
        ),
        ("a cookie's name and a flag's value", "seen Cookie: --token"),
        ("a basic-auth pair at the message's end", "curl -u me:--password"),
        (
            "a bearer word and a counted value",
            "seen Bearer --password 12345678901234567890",
        ),
    ):
        for wrap, raw in (
            ("plain", _fail_form(msg)),
            ("fail-form carriage return", _fail_form(msg) + "\r"),
            ("fail-form leading space", " " + _fail_form(msg)),
        ):
            status, detail = cmd_hooks._judge(_case(), 2, raw + "\n", {})
            assert status == "launch_failed", (name, wrap)
            carried = _carried(detail)
            base, order_a, order_b, kept = _joined_orders(raw)
            kept = set(kept)
            form = cmd_hooks._LAUNCH_LINE.match(base)
            carved = cmd_hooks._CARVED_LINE.match(base)
            if form:
                msg_start, msg_end = form.span("msg")
                code_start, code_end = form.span("code")
            else:
                msg_start, msg_end = 0, carved.span("msg")[1]
                code_start, code_end = carved.span("code")
            msg_a = cmd_hooks.redact(base[msg_start:msg_end])
            given_back = msg_a.endswith(cmd_hooks._MARK) and order_a == (
                base[:msg_start] + msg_a
            )
            code_kept = all(
                place in kept for place in range(code_start, code_end)
            )
            allowed = {base[place] for place in kept} | {"[", "]", " "}
            if code_kept or given_back:
                allowed |= set(_FAIL_CODE)
            for chunk in carried.split(cmd_hooks._MARK):
                for ch in chunk:
                    assert ch in allowed, (
                        f"{name}/{wrap}: a character the tree's joined "
                        f"answer hides rides the detail: {carried!r}"
                    )


def test_the_bound_counts_the_codes_own_places(to_line_end_redact):
    """(P1)(iii) at a token-shaped code: the bound of 300 counts the code's
    own places, as the base counted them, not the characters its mask
    answers. A message built to a carried length of 296 to 311 — the
    message's places, the bracket pair and the code's 24 characters — is
    cut exactly where that count passes 300, for the wrapped picks alike
    (they stand together: neither carries a part of the token), and the
    plain pick answers with the base's own computation (ORCH-1336). Red
    first on the round's mark, where the count ran on the masked code's
    characters."""
    token = "ghp_" + "a7" * 10  # 24 characters of the token charset, made up
    value = "ss" + "k7" * 9
    seed = "error: seen Cookie: session=" + value + " in the output "
    assert len(seed) + 2 + len(token) + 1 < 296
    for length in range(296, 312):
        target = length - 2 - len(token) - 1  # the message's own length
        msg = seed + "p" * (target - len(seed))
        assert len(msg) == target, length
        answers = {}
        for wrap, raw in (
            ("plain", _fail_form(msg, code=token)),
            ("fail-form carriage return", _fail_form(msg, code=token) + "\r"),
            ("fail-form leading space", " " + _fail_form(msg, code=token)),
        ):
            status, detail = cmd_hooks._judge(_case(), 2, raw + "\n", {})
            assert status == "launch_failed", (length, wrap)
            answers[wrap] = _carried(detail)
            assert answers[wrap].endswith(" ...") == (length > 300), (
                f"{length}/{wrap}: the cut does not fall where the base "
                f"count falls: {answers[wrap]!r}"
            )
            assert token not in answers[wrap], (length, wrap)
            assert "a7a7" not in answers[wrap], (length, wrap)
        # the r2 regime (ORCH-1520): with the code no launcher's own, the
        # plain pick answers the base's own computation while the wrapped
        # picks keep the tree's joined answer — the wrappers stand together,
        # and every answer is cut where its own count passes the bound
        assert answers["fail-form carriage return"] == answers["fail-form leading space"], length
        assert len(max(answers.values(), key=len)) <= 304, length


def test_the_bound_counts_the_codes_own_places_under_a_masks_reading(
    to_line_end_redact, monkeypatch
):
    """(P1)(iii) where a mask's answer of the code is longer than the code:
    the bound of 300 still counts the code's own places, so the cut falls
    where the count of the code's places passes it, not where the mask's
    longer answer does. Red first under the count's break, whose shape ran
    on the masked code's characters."""
    original = cmd_hooks.redact
    longer = "wa" + "k8" * 5  # twelve characters the mask answers for the code

    def with_longer_code(text):
        return original(text).replace(_FAIL_CODE, longer)

    monkeypatch.setattr(cmd_hooks, "redact", with_longer_code)
    value = "ss" + "k7" * 9
    seed = "error: seen Cookie: session=" + value + " in the output "
    for length in (299, 300, 301, 302):
        msg = seed + "p" * (length - 2 - len(_FAIL_CODE) - 1 - len(seed))
        assert len(msg) + 2 + len(_FAIL_CODE) + 1 == length, length
        status, detail = cmd_hooks._judge(_case(), 2, _fail_form(msg) + "\n", {})
        assert status == "launch_failed", length
        carried = _carried(detail)
        assert carried.endswith(" ...") == (length > 300), (
            f"{length}: the cut does not fall where the code's own places "
            f"pass the bound: {carried!r}"
        )
        assert value not in carried, f"{length}: a part of the value rides"


def test_a_wrapped_line_with_a_literal_mark_or_adjacent_values_equals_its_plain_twin():
    """The wrapped pick's carry is placed only where the tree's two masking
    orders disagree: a fail form whose message holds a literal mark text
    beside two adjacent marks, and one whose message holds two masked
    values side by side, carry their plain twin's text behind a carriage
    return and behind a leading space — no run of dropped characters
    merged, no mark's text lost, where the orders read one text. Red first
    on the round's mark, whose wrapped pick merged the adjacent marks and
    dropped the literal mark's text."""
    value = "vv" + "n4" * 9  # 20 characters, made up
    mark = "<" + "redacted" + ">"
    counter = [0]

    def fill(n):
        """Filler of words that stand once, so a public word's place is
        known (the kept generator's own shape)."""
        out, size = [], 0
        while size < n:
            counter[0] += 1
            word = "u%dk" % counter[0]
            out.append(word)
            size += len(word) + 1
        return (" ".join(out) + " ")[:max(n, 0)].rstrip()

    literal = fill(20) + mark + " error: seen PASSWORD=" + value + " " + mark + mark + " end"
    adjacent = "error: seen PASSWORD=" + value + " seen TOKEN=" + value
    for name, msg in (
        ("a literal mark text beside two adjacent marks", literal),
        ("two adjacent values in the line", adjacent),
    ):
        plain = _carried(cmd_hooks._judge(_case(), 2, _fail_form(msg) + "\n", {})[1])
        assert mark in plain, name
        for wrap, raw in (
            ("fail-form carriage return", _fail_form(msg) + "\r"),
            ("fail-form leading space", " " + _fail_form(msg)),
        ):
            carried = _carried(cmd_hooks._judge(_case(), 2, raw + "\n", {})[1])
            assert carried == plain, (name, wrap, carried)
        assert value not in plain, name


def test_the_answers_without_a_secret_are_the_trees_own():
    """The round is a mask's: with no secret-shaped part in the line, the
    judge's answers are the tree's own, byte for byte, whatever the
    delivery reads before the masks."""
    assert cmd_hooks._judge(
        _case(), 2, _fail_form("the launcher could not start") + "\n", {}
    ) == (
        "launch_failed",
        STATUS_TEXT + ": the launcher could not start [py_floor]",
    )
    assert cmd_hooks._judge(
        _case(), 2, _fail_form("the launcher could not start") + "\r\n", {}
    ) == (
        "launch_failed",
        STATUS_TEXT + ": the launcher could not start [py_floor]",
    )
    assert cmd_hooks._judge(
        _case(), 2, " vsdd-factory: warning: the runner stumbled\n", {}
    ) == ("launch_failed", STATUS_TEXT + ": warning: the runner stumbled")


# --- the second pass (r2): the base's own answer where the tail is hidden,
# --- and a word in the code's place that is no launcher's own (ORCH-1336,
# --- ORCH-1520).


_CORNER_MESSAGES = (
    ("a flag that asks a value", "try --password"),
    ("a header's name and colon", "checking Authorization:"),
    ("a -u name: pair", "curl -u me:"),
)

_ZWSP = "​"


def _with_marked_value(msg: str, mark: str) -> str:
    """The message with a made-up earlier value that carries ``mark`` — the
    escape or the zero-width space stands inside the value, so the cleaning
    and the masking read the line apart."""
    value = "secret7"
    return "seen PASSWORD=" + value[:3] + mark + value[3:] + " then " + msg


def _grown(msg: str, code: str, target: int) -> str:
    """The message grown to the carried length ``target``: the shape's count
    is the message's places, the bracket pair and the code's own places, so
    the message is grown to ``target`` less the tail of 3 and the code."""
    prefix = "requested "
    wanted = target - len(code) - 3
    pad = wanted - len(prefix) - len(msg) - 1
    assert pad >= 0, (target, len(msg), len(code))
    grown = prefix + "p" * pad + " " + msg
    assert len(grown) == wanted, (target, len(grown), wanted)
    return grown


def _gives_replica(
    base, order_a, order_b, shaped_raw, msg_start, msg_end, came_msg, code
):
    """The judge's own predicate for giving the tail back, computed out of
    the module's helpers on this tree's redactor: the joined masks keep the
    tail's places whole, or the message's own mask ran to the message's end
    on a read the orders carry — and, since the r2 pass, the code is one of
    the launcher's own codes the constant names."""
    kept_joined = cmd_hooks._kept_indices(base, order_a) & cmd_hooks._kept_indices(
        base, order_b
    )
    msg_a = cmd_hooks.redact(base[msg_start:msg_end])
    if shaped_raw:
        msg_b = cmd_hooks._clean_carried(cmd_hooks.redact(came_msg))
    else:
        msg_b = cmd_hooks._clean_carried(cmd_hooks.redact(base[msg_start:msg_end]))
    own = cmd_hooks._LAUNCH_CODE.fullmatch(code) is not None
    gives = (
        kept_joined.issuperset(range(msg_end, len(base)))
        or (
            own
            and msg_a.endswith(cmd_hooks._MARK)
            and order_a == base[:msg_start] + msg_a
        )
        or (
            own
            and msg_b.endswith(cmd_hooks._MARK)
            and order_b == cmd_hooks._clean_carried(base[:msg_start] + msg_b)
        )
    )
    return gives, kept_joined


def _bases_answer(base, order_a, order_b, kept_joined):
    """The base's own answer for a line whose tail the joined masks hid: the
    shape by place of the cleaned line, the places both orders keep, the one
    masked text where the two orders agree within the bound, the cut mark
    past it — the base's formula, written out here over the module's own
    helpers and this tree's redact."""
    shape = [(i, base[i]) for i in range(len(base))]
    if order_a == order_b and len(shape) <= cmd_hooks._DETAIL_CARRY:
        return cmd_hooks._bound_detail(order_a, False)
    cleaned = cmd_hooks._carry_kept(shape[: cmd_hooks._DETAIL_CARRY], kept_joined)
    return cmd_hooks._bound_detail(cleaned, len(shape) > cmd_hooks._DETAIL_CARRY)


def test_wherever_gives_is_false_the_detail_is_the_bases_own_answer():
    """(W1 of the r2 ruling, ORCH-1336) red first on the round's mark, whose
    parted carry inserts the form's bracket pair whatever the joined masks
    hid of it: for every corner message — a flag that asks a value, a
    header's name and colon, a ``-u name:`` pair, each also with an escape
    or a zero-width space inside an earlier value, and with an escape right
    behind the product's prefix — played through the PLAIN pick of the fail
    form alone (the not-gives branch is the plain pick's; the wrapped pick
    answers through the shape and the placed carry, as before), with the
    code ``py_floor`` and with a token-shaped code built from parts, short
    and at every carried length from 286 to 316, the detail is the base's
    own answer wherever ``gives`` is false, held BY PLACE and not by a set
    of characters that always allows the brackets."""
    seen_false = 0
    worlds = 0
    for name, msg in _CORNER_MESSAGES:
        for sort, embodied in (
            ("plain", msg),
            ("an escape inside an earlier value", _with_marked_value(msg, "\x1b[31m")),
            ("a zero-width space inside an earlier value", _with_marked_value(msg, _ZWSP)),
        ):
            for code_name, code in (
                ("py_floor", _FAIL_CODE),
                ("a token-shaped code built from parts", "ghp_" + "a7" * 10),
            ):
                bodies = [embodied] + [
                    _grown(embodied, code, target) for target in range(286, 317)
                ]
                for body in bodies:
                    for wrap, raw in (
                        ("plain", _fail_form(body, code)),
                        (
                            "an escape right behind the product's prefix",
                            _fail_form("\x1b[31m" + body, code),
                        ),
                    ):
                        worlds += 1
                        picked = raw
                        raw_form = cmd_hooks._LAUNCH_LINE.match(picked)
                        came_as = (
                            "{msg} [{code}]".format(
                                msg=raw_form.group("msg"), code=raw_form.group("code")
                            )
                            if raw_form
                            else picked
                        )
                        base = cmd_hooks._clean_carried(came_as)
                        order_a = cmd_hooks.redact(base)
                        order_b = cmd_hooks._clean_carried(cmd_hooks.redact(came_as))
                        shaped_raw = raw_form is not None
                        if shaped_raw:
                            carved = cmd_hooks._CARVED_LINE.match(base)
                            msg_start, msg_end = 0, carved.span("msg")[1]
                            code_start, code_end = carved.span("code")
                            came_msg = came_as[: len(came_as) - (len(code) + 3)]
                        else:
                            form = cmd_hooks._LAUNCH_LINE.match(base)
                            msg_start, msg_end = form.span("msg")
                            code_start, code_end = form.span("code")
                            came_msg = None
                        gives, kept = _gives_replica(
                            base, order_a, order_b, shaped_raw, msg_start, msg_end,
                            came_msg, code,
                        )
                        status, detail = cmd_hooks._judge(_case(), 2, raw + "\n", {})
                        assert status == "launch_failed", (name, sort, code_name, wrap)
                        if gives:
                            continue
                        seen_false += 1
                        # the base's own computation: the shape by place of
                        # the carved line, the places both orders keep, the
                        # one masked text where the two orders agree within
                        # the bound, the cut mark past it
                        expected = _bases_answer(base, order_a, order_b, kept)
                        where = (name, sort, code_name, len(body), wrap)
                        assert _carried(detail) == expected, (
                            f"{where}: the detail is not the base's own answer"
                        )
    assert worlds > 500, worlds
    assert seen_false > 100, (
        f"only {seen_false} of {worlds} sampled cases hid the tail"
    )


def test_a_word_that_is_no_launchers_code_is_not_given_back(to_line_end_redact):
    """(W2 of the r2 ruling, ORCH-1520) red first on the round's mark, where
    the made-up word rode the detail in its brackets behind a mask the lay
    before ended at: the code comes back behind a mask that ran to its end
    only where it is one of the launcher's own — a word in the code's place
    that is no launcher's code, however near one it looks (a made-up word of
    40 characters, ``launch_rc_`` with no digit behind it, a word that only
    begins with ``py_floor``, a word that carries it inside), stays behind
    the mask and the detail ends at the mark, plain and behind a carriage
    return and behind a leading space alike, while ``py_floor``,
    ``uv_missing``, ``uv_unusable`` and ``launch_rc_7`` behind the same
    messages come back in their brackets as today."""
    made_up = "d" + "e5" * 19 + "f"  # 40 characters of the code charset
    strangers = (
        ("a made-up word of the code's charset", made_up),
        ("launch_rc_ with no digit behind it", "launch_" + "rc_"),
        ("a word that only begins with py_floor", _FAIL_CODE + "x"),
        ("a word that carries py_floor inside", "x" + _FAIL_CODE + "x"),
    )
    own = (_FAIL_CODE, "uv_missing", "uv_unusable", "launch_" + "rc_7")
    _, cookie_msg = _a_cookie_world()
    header_msg = "sent along Authorization: Bearer with nothing behind it"
    for kind, msg in (("a cookie pair", cookie_msg), ("a bare header with a scheme word", header_msg)):
        for word_kind, word in strangers:
            for wrap, raw in (
                ("plain", _fail_form(msg, code=word)),
                ("fail-form carriage return", _fail_form(msg, code=word) + "\r"),
                ("fail-form leading space", " " + _fail_form(msg, code=word)),
            ):
                status, detail = cmd_hooks._judge(_case(), 2, raw + "\n", {})
                assert status == "launch_failed", (kind, word_kind, wrap)
                carried = _carried(detail)
                assert carried.endswith("<redacted>"), (
                    f"{kind}/{word_kind}/{wrap}: the detail does not end at "
                    f"the mask's mark: {carried!r}"
                )
                assert word not in carried, (
                    f"{kind}/{word_kind}/{wrap}: the stranger word rides: {carried!r}"
                )
        for launcher_code in own:
            status, detail = cmd_hooks._judge(
                _case(), 2, _fail_form(msg, code=launcher_code) + "\n", {}
            )
            assert status == "launch_failed", (kind, launcher_code)
            carried = _carried(detail)
            assert carried.endswith(" [" + launcher_code + "]"), (
                f"{kind}: the launcher's own code {launcher_code} no longer "
                f"comes back: {carried!r}"
            )


def test_the_constant_names_what_the_launch_script_writes():
    """(W2 of the r2 ruling, ORCH-1520) the constant held level with the
    script: the first word behind every ``fail`` call of py/launch.sh is
    one of the launcher's own codes the constant names, so a code the
    script learns and the constant does not turns this red. Red first on
    the tree the constant is added to."""
    script = Path(cmd_hooks.__file__).resolve().parents[2] / "launch.sh"
    calls = []
    for line in script.read_text(encoding="utf-8").splitlines():
        spoken = line.partition("#")[0]
        if "fail(" in spoken:
            continue
        at = re.search(r"(?<![\w-])fail\s+", spoken)
        if not at:
            continue
        word = spoken[at.end():].split()[0].strip("\"'")
        word = re.sub(r"\$\{?\w+\}?", "0", word)
        calls.append(word)
    assert calls, "no fail call was read out of the script"
    for word in calls:
        assert cmd_hooks._LAUNCH_CODE.fullmatch(word), (
            f"the script's fail code {word!r} is none of the constant's: {calls!r}"
        )
    # the constant is exact at the edges, not a search and not a prefix
    # reading: the launcher's words are whole, a digit of another script is
    # no digit of the count, and a code that only begins with, or only
    # carries, a launcher's word is none of the launcher's
    for refused in (
        "launch_rc_",  # the count asks one or more digits, not none
        "launch_rc_" + chr(0x663),  # a digit of another script is no [0-9]
        _FAIL_CODE + "x",  # only begins with py_floor
        "x" + _FAIL_CODE,  # only carries py_floor
    ):
        assert cmd_hooks._LAUNCH_CODE.fullmatch(refused) is None, refused
