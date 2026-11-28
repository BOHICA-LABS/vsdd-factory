"""The scenario-text check (plan wave-1 walls-read.md 7, T23)."""

from __future__ import annotations

import os
import shutil
import tempfile

from vsdd.scenario_text import QUOTE_WORDS, quoted, words_of

_SCENARIO = (
    "The attacker signs in with a stolen token and reads the billing ledger "
    "of every tenant without a trace.\n"
)
_PARAPHRASE = "The scenario reads coherently; recommend keeping it as written."


def _holdout():
    root = tempfile.mkdtemp(prefix="vsdd-quote-")
    holdout = os.path.join(root, "holdout")
    os.makedirs(holdout)
    with open(os.path.join(holdout, "HS-001.md"), "w", encoding="utf-8") as handle:
        handle.write(_SCENARIO)
    return root, holdout


def test_words_case_and_punctuation():
    words = words_of("The Attacker, signs-in; with a STOLEN!")
    assert words == ["the", "attacker", "signs", "in", "with", "a", "stolen"]


def test_quote_examples():
    """D10's count: 7 in a row pass; 8, 9 block; 8 with one changed pass;
    nothing shared passes; a quote broken by line numbers or carrying a
    zero-width space inside a word is still counted (finding
    WR-walls-read-13, S7)."""
    root, holdout = _holdout()
    try:
        seven = " ".join(words_of(_SCENARIO)[:7])
        assert quoted(seven, holdout) is None
        eight = " ".join(words_of(_SCENARIO)[:8])
        assert quoted(eight, holdout) == "HS-001.md"
        nine = " ".join(words_of(_SCENARIO)[:9])
        assert quoted(nine, holdout) == "HS-001.md"
        changed = " ".join(words_of(_SCENARIO)[:7] + ["different"])
        assert quoted(changed, holdout) is None
        assert quoted(_PARAPHRASE, holdout) is None
        # the quote broken by line numbers: the digit-only tokens drop out
        words = words_of(_SCENARIO)[:8]
        numbered = "1. " + words[0] + " 2. " + " ".join(words[1:4]) + " 3. " + " ".join(words[4:])
        assert quoted(numbered, holdout) == "HS-001.md"
        # the quote carrying a zero-width space inside a word
        zwsp = "\u200b"
        wounded = words[0][:2] + zwsp + words[0][2:] + " " + " ".join(words[1:8])
        assert quoted(wounded, holdout) == "HS-001.md"
        # a quote whose words are SEPARATED by a format character is counted
        # too (finding WR-walls-read-C1-1; break: the drop-only reading, under
        # which the words merge into one token and the quote passes)
        for separator in ("\u200b", "\u2060", "\u00ad"):
            apart = separator.join(words[:8])
            assert quoted(apart, holdout) == "HS-001.md", separator
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_case_punctuation_and_empty_and_missing_dir():
    root, holdout = _holdout()
    try:
        shouted = " ".join(words_of(_SCENARIO)[:8]).upper().replace(" ", "; ")
        assert quoted(shouted, holdout) == "HS-001.md"
        assert quoted("", holdout) is None
        assert quoted(_PARAPHRASE, os.path.join(root, "absent")) is None
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_nonascii_scenario_name():
    """The non-ASCII file: the POSIX name comes back relative to the
    holdout directory, accent intact."""
    root = tempfile.mkdtemp(prefix="vsdd-quote-nonascii-")
    holdout = os.path.join(root, "holdout")
    os.makedirs(holdout)
    body = "Scénario: la connexion magique échoue sans message et ferme la session entière."
    with open(os.path.join(holdout, "HS 1 é.md"), "w", encoding="utf-8") as handle:
        handle.write(body + "\n")
    try:
        words = words_of(body)
        assert quoted(" ".join(words[:QUOTE_WORDS]), holdout) == "HS 1 é.md"
    finally:
        shutil.rmtree(root, ignore_errors=True)
