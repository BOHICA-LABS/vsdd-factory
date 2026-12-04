"""The tokens and criteria of F-STATES by hand (plan section 7, ``tok``): D3's
rows, the criteria map (D4), the differential of 5.4 and the tie to ``acs``."""

from __future__ import annotations

import pytest

from vsdd.flags.records import encoded_form
from vsdd.flags.story_checks import criteria_texts, named_criteria, names_flag_off, normal, tokens


EXAMPLES = [
    ("test_flag_on_k", "k", (("on",), "", "test_flag_on_k")),
    ("test_flag_off_k", "k", (("off",), "", "test_flag_off_k")),
    ("test_FLAG_ON_K[x]", "k", (("on",), "", "test_FLAG_ON_K[x]")),
    ("test_flag_on_k__ac1", "k", (("on",), "", "test_flag_on_k__ac1")),
    ("test_flag_on_k_extra", "k", ((), "", "test_flag_on_k_extra")),
    ("testflag_on_k", "k", ((), "", "testflag_on_k")),
    ("test_x__flag_old_k[p]", "k", ((), "old", "test_x[p]")),
    ("test_x__flag_pending_k", "k", ((), "pending", "test_x")),
    ("test_y__flag_old_k", "other", ((), "", "test_y__flag_old_k")),
]


@pytest.mark.parametrize("name,k,expected", EXAMPLES)
def test_examples(name, k, expected):
    states, moved, own = tokens(name, k)
    assert states == expected[0]
    assert moved == expected[1]
    assert own == expected[2]


def test_old_and_pending_example():
    found = tokens("test_x__flag_old_k", "k")
    assert found.moved == "old"
    assert found.own == "test_x"
    assert tokens("test_back2__flag_pending_k", "k").own == "test_back2"


CRITERIA = [
    ("test_ac2__flag_off_k", "k", ["AC-2"]),
    ("test_back2__flag_off_k", "k", []),
    ("test_k__ac12", "k", ["AC-12"]),
    ("test_flag_off_k_ac1", "k", ["AC-1"]),
]


@pytest.mark.parametrize("name,k,expected", CRITERIA)
def test_criteria(name, k, expected):
    assert named_criteria(name, k) == expected


def test_bad_key_is_tolerated():
    """An empty encoded form names no move and cuts nothing; the criterion
    walk still reads (red's guard, ``red::bad_key``'s company)."""
    assert encoded_form("///") == ""
    found = tokens("test_flag_on_", "")
    assert found.moved == "" and found.own == "test_flag_on_"
    assert tokens("test_x__flag_old_", "").moved == ""
    assert named_criteria("test_ac1", "") == ["AC-1"]


def test_differential():
    """5.4, the second checker: a character walk written from TAB's token
    sentences agrees with ``tokens`` over 2,000 assembled names."""
    import random

    rng = random.Random(20261202)
    pieces = ["", "_", "__", "x", "Flag", "flag", "ON", "off", "k", "K9", "[x]",
              "test_", "flag_on_k", "flag_off_K9", "__flag_old_k",
              "__FLAG_PENDING_K9", "flag_on_k_", "_flag_on_k"]

    def reference(name: str, key: str):
        """The sentences of TAB's F-STATES row, walked one character at a
        time: a token begins at no letter or digit and ends at the name's
        end, ``__`` or a character that is no letter, digit or ``_``."""
        states = []
        for state in ("on", "off", "default"):
            needle = f"flag_{state}_{key}".lower()
            start = 0
            hit = False
            while start <= len(name) - len(needle):
                at = name.lower().find(needle, start)
                if at < 0:
                    break
                before_ok = at == 0 or not name[at - 1].isalnum()
                after = at + len(needle)
                tail = name[after:after + 2]
                after_ok = after == len(name) or tail == "__" or \
                    (not name[after].isalnum() and name[after] != "_")
                if before_ok and after_ok:
                    hit = True
                    break
                start = at + 1
            if hit:
                states.append(state)
        moved = ""
        own = name
        best: tuple[int, str] | None = None
        for word in ("old", "pending"):
            needle = f"__flag_{word}_{key}".lower()
            start = 0
            while True:
                at = name.lower().find(needle, start)
                if at < 0:
                    break
                after = at + len(needle)
                tail = name[after:after + 2]
                if after == len(name) or tail == "__" or \
                        (not name[after].isalnum() and name[after] != "_"):
                    if best is None or at < best[0]:
                        best = (at, word)
                    break
                start = at + 1
        if best is not None:
            at, word = best
            moved = word
            own = name[:at] + name[at + len(f"__flag_{word}_{key}"):]
        return tuple(states), moved, own

    for seed in range(2000):
        name = "".join(rng.choice(pieces) for _ in range(rng.randint(1, 5)))
        key = rng.choice(["k", "K9", "kk"])
        got = tokens(name, key)
        want = reference(name, key)
        assert (got.states, got.moved, got.own) == want, (name, key, got, want)


BODY = "\n".join(
    [
        "## Acceptance criteria",
        "",
        "### AC-1 (BC-1.00.001)",
        "",
        "The behaviour with the flag off holds.",
        "",
        "```",
        "### AC-9 in a fence",
        "```",
        "",
        "### AC-2 (BC-1.00.001)",
        "",
        "The second criterion says flag off, plainly.",
    ]
)


def test_criteria_tie():
    texts = criteria_texts(BODY)
    assert set(texts) == {"AC-1", "AC-2"}  # a fenced heading is no heading
    assert "flag off" in texts["AC-1"]
    assert names_flag_off(texts["AC-1"])
    assert not names_flag_off(texts["AC-2"].replace("flag off, plainly", "off-hand"))


def test_normal_compares_d6():
    assert normal('"False"') == normal("false")
    assert normal("'x'") == "x"
    assert normal("1") != normal("false")
