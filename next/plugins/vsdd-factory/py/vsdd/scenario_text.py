"""The scenario-text check (plan ``rewrite/plans/widen/wave-1/walls-read.md`` 3.3).

``quoted`` answers the POSIX name of the holdout file whose text a final
message shares eight consecutive words with — decision D10's early block at a
``SubagentStop`` (S7: the strict answer is an open question; meanwhile the
block, which passes a paraphrase). Case and punctuation are ignored: the
words are casefolded and split at runs of characters that are not
``str.isalnum``. The count runs under two readings (finding
WR-walls-read-C1-1): the Unicode format characters dropped before the split,
and the same characters taken as separators — a quote whose words a zero-width
character joins into one token is caught either way. Not under ``vsdd/hooks/``
on purpose: the tool's check before a fix story imports it.
"""

from __future__ import annotations

import unicodedata
from pathlib import Path

__all__ = ["QUOTE_WORDS", "words_of", "quoted"]

#: The count of consecutive words a message may not share with a scenario.
QUOTE_WORDS = 8


def words_of(text: str) -> list[str]:
    """The words of ``text``, casefolded, split at runs of characters that
    are not ``str.isalnum``. Unicode format characters — the zero-width
    space among them — are dropped before the split, and a token that is all
    digits is dropped, so a quote broken by line numbers or an invisible
    character is still counted (finding WR-walls-read-13, S7). The reading
    that takes the format characters as separators lives in
    :func:`quoted`."""
    return _tokens(
        "".join(
            char
            for char in text
            if unicodedata.category(char) != "Cf"
        )
    )


def _separator_words(text: str) -> list[str]:
    """The second reading of finding WR-walls-read-C1-1: the format
    characters as separators, never dropped — ``a\\u200bb`` is two words here
    and one under :func:`words_of`."""
    return _tokens(text)


def _tokens(text: str) -> list[str]:
    """The words of ``text`` under one reading: casefolded, split at runs of
    characters that are not ``str.isalnum``, all-digit tokens dropped."""
    tokens: list[str] = []
    current: list[str] = []
    for char in text:
        if char.isalnum():
            current.append(char.casefold())
        elif current:
            tokens.append("".join(current))
            current = []
    if current:
        tokens.append("".join(current))
    return [token for token in tokens if not token.isdigit()]


def quoted(text: str, holdout_dir, *, words: int = QUOTE_WORDS) -> str | None:
    """The POSIX name, relative to ``holdout_dir``, of the first file in
    sorted order sharing ``words`` consecutive words with ``text``; ``None``
    when none, or when ``holdout_dir`` is no directory. Raises ``OSError``
    for a file it cannot read. The count runs under both readings of the
    format characters — dropped, and taken as separators (finding
    WR-walls-read-C1-1) — and refuses when either one shares ``words``."""
    if not isinstance(text, str) or not text:
        return None
    holdout = Path(holdout_dir)
    if not holdout.is_dir():
        return None
    files = sorted(
        path for path in holdout.rglob("*") if path.is_file()
    )
    needles = []
    for path in files:
        body = path.read_text(encoding="utf-8", errors="replace")
        needles.append((
            path,
            _windows(words_of(body), words),
            _windows(_separator_words(body), words),
        ))
    spoken = words_of(text)
    spoken_apart = _separator_words(text)
    for path, needle, needle_apart in needles:
        if not needle and not needle_apart:
            continue
        for spoken_words, window in ((spoken, needle), (spoken_apart, needle_apart)):
            if len(spoken_words) < words or not window:
                continue
            for start in range(0, len(spoken_words) - words + 1):
                if tuple(spoken_words[start:start + words]) in window:
                    return path.relative_to(holdout).as_posix()
    return None


def _windows(spoken: list[str], words: int) -> set:
    """The ``words``-wide sliding windows of ``spoken``, as a set of
    tuples; empty when the list is shorter than ``words``."""
    return {
        tuple(spoken[start:start + words])
        for start in range(0, max(0, len(spoken) - words + 1))
    }
