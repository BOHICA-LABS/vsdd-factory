"""WB-auto-allow-4: the argument pattern of ORCH-2 is published by the hook
core, and auto-allow reads it instead of restating the grammar. Runs when
auto-allow is stacked above hook-core."""

from __future__ import annotations

import random
import re
import string

import pytest

pytest.importorskip("vsdd.rules.auto_allow")


def test_argument_pattern_is_the_core_s():
    """The rule's argument pattern is the core's one object, not a copy."""
    from vsdd.hooks import caller
    from vsdd.rules import auto_allow

    assert auto_allow.ARGUMENT_PATTERN is caller.ARGUMENT_PATTERN
    assert caller.ARGUMENT_PATTERN in caller.CALL_TEXT_RE.pattern


def test_reader_takes_what_the_pattern_takes():
    """Differential (WB-auto-allow-4, STACK-hook-core-2): over random tokens
    built from the grammar's characters and its nearest neighbours — the safe
    bare characters, ``'``, U+0001, U+007F, a non-ASCII letter, ``~``, ``$``,
    ``&``, ``|``, ``>``, and spaces inside quotes — the rule's reader accepts
    exactly one argument when and only when the core's one-argument pattern
    fullmatches the token. The decoder's acceptance is the pattern's, never a
    second spelling of it. Break: the decoder's rules re-spelled by hand and
    drifted from the pattern — the single-quote rule letting DEL through, or
    a bare-word class grown beyond the safe set — and a token disagrees
    here."""
    from vsdd.hooks import caller
    from vsdd.rules import auto_allow

    argument = re.compile(caller.ARGUMENT_PATTERN)
    safe = string.ascii_letters + string.digits + "_@%+=:,./-"
    pool = safe + "'\x01\x7fé~$&|>"
    body_pool = safe + " \x01\x7fé~$&|>"  # a quoted body may also hold a blank
    rng = random.Random(20260402)

    def one_token() -> str:
        parts = []
        for _ in range(rng.randrange(1, 7)):
            if rng.random() < 0.25:
                body = "".join(
                    rng.choice(body_pool) for _ in range(rng.randrange(0, 5))
                )
                parts.append("'" + body + "'")
            else:
                parts.append(rng.choice(pool))
        return "".join(parts)

    for _ in range(5000):
        token = one_token()
        calls = auto_allow.read_command("ls " + token)
        taken = (
            calls is not None
            and len(calls) == 1
            and calls[0].program == "ls"
            and len(calls[0].args) == 1
        )
        matched = argument.fullmatch(token) is not None
        assert taken == matched, (token, taken, matched)

    # the rule's extensions: accepted by the reader, outside the core's
    # one-argument pattern by design
    for form in ('"x"', 'a="y z"'):
        assert argument.fullmatch(form) is None, form
        assert auto_allow.read_command("ls " + form) is not None, form

    # quoted bodies with a blank (STACK-hook-core-2): the reader and the
    # pattern agree — both take the assignment and the bare quoted word
    for form in ("a='x y'", "'a b.c/d'"):
        taken = form_taken(auto_allow, form)
        assert taken == (argument.fullmatch(form) is not None), form


def form_taken(auto_allow, form):
    calls = auto_allow.read_command("ls " + form)
    return (
        calls is not None
        and len(calls) == 1
        and calls[0].program == "ls"
        and len(calls[0].args) == 1
    )

