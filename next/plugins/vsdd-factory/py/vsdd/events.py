"""The event log: the one writer and reader (hooks.md 2.12).

Daily JSONL files, one JSON object per line, in ``<project>/.factory/local/
events/<UTC date>.jsonl``; the environment variable ``VSDD_EVENTS_DIR``
overrides the directory for tests. Every line carries ``v``, ``ts`` (ISO 8601,
UTC; millisecond precision from this writer, whole seconds from the shell
launcher), ``type`` (dotted), ``severity`` (``info``, ``warn``, ``block``,
``error``) and ``session_id`` (null on a launcher-written line); lines about a
tool call add ``agent_type``, ``agent_id``, ``event``, ``tool`` and ``ms``.

Hygiene, as the design fixes it: each line is one ``write`` on a file opened
with ``O_APPEND`` so concurrent agents do not interleave; lines are capped at
4 KB by dropping optional fields, never by truncating the required five;
commands are cut to 200 characters; string fields pass through a redactor that
masks secret-shaped ``NAME=value`` pairs and common token formats; and once a
day's file passes 20 MB only ``block`` and ``error`` severities are written for
the rest of that day. ``prune`` deletes files older than the retention window
(the hook runner calls it at session end).

Calls from worktrees log to the main project's file: the caller resolves the
project root to the main checkout (``project.py``) before writing here.
"""

from __future__ import annotations

import bisect
import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .schema import ValidationError, validate

__all__ = [
    "SEVERITIES",
    "EVENT_SCHEMA",
    "TERMINAL_SESSION",
    "EventError",
    "EventLog",
    "TS_READ_RE",
    "events_dir_for",
    "events_dir_of",
    "redact",
    "redact_values",
    "mask_all",
    "secret_values",
    "cut_command",
    "stamp",
    "stamp_ms",
]


def stamp() -> str:
    """The millisecond UTC stamp every event line carries (OV-5): ISO 8601
    UTC, millisecond precision, ``Z``-suffixed. This is the one home of the
    form — the writer's ``ts``, the caller marker's, the launch record's, the
    capture's and the emitters' spellings all come from here, so the five
    places cannot drift apart."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

SEVERITIES = ("info", "warn", "block", "error")

#: The session name under which a job, a state decision or a delivery with no
#: caller marker and no session logs its events (E2RUN-5): a person at a
#: terminal. One home, spelled once here; the job layer
#: (``gates.jobs._session_of``), ``state.cmd_decide`` and the delivery
#: writers import it (WR-jobs-rest-13).
TERMINAL_SESSION = "terminal"

MAX_LINE_BYTES = 4096
MAX_DAY_BYTES = 20 * 1024 * 1024
COMMAND_LIMIT = 200
DEFAULT_RETENTION_DAYS = 30

_TS_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z")
# The log admits both the writer's millisecond form and the shell launcher's whole-second form
# (the launcher writes runner.launch_failed and runner.disabled before any Python runs).
_TS_READ_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{3})?Z")
#: The event stamp grammar a reader of the log admits, one home here: the
#: writer's millisecond form and the shell launcher's whole-second form. A
#: reader that judges events by their ``ts`` (the status rule-errors row)
#: counts only events whose stamp matches (WR-survey-story-16).
TS_READ_RE = _TS_READ_RE


def stamp_ms(ts: object) -> int | None:
    """The epoch milliseconds of one event line's ``ts`` — the reading half of
    :func:`stamp`, of the forms :data:`TS_READ_RE` admits: the writer's
    millisecond form and the shell launcher's whole-second form, each read as
    the instant it spells. ``None`` answers a ``ts`` that is no string or not
    of that form, and no exception leaves it (OV-5): a reader that judges
    events by their stamp reads an unreadable one as no stamp, never as a
    fault — the hook runner's load cause does (ORCH-201)."""
    if not isinstance(ts, str) or _TS_READ_RE.fullmatch(ts) is None:
        return None
    try:
        moment = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None
    return int(moment.timestamp() * 1000)


_TYPE_RE = re.compile(r"[a-z0-9][a-z0-9_-]*(\.[a-z0-9][a-z0-9_-]*)+")

# The value of a secret-shaped assignment: a quoted string with spaces, or any
# run of non-space characters. Quoted values are matched whole, so
# PASSWORD="correct horse battery staple" loses nothing but its name.
_SECRET_VALUE = r'(?:"[^"]*"|\'[^\']*\'|\S+)'

# The possessive lookahead after the boundary makes a long run of name words
# cheap (co-final-product-99-C2-2): it walks the run once, and only lets a
# match start when the run ends in '=' — which any match needs anyway, since
# the name classes never take '='. Without it a run with no '=' anywhere
# backtracks the name stars at every position the boundary admits.
SECRET_NAME_RE = re.compile(
    rf"(?i)\b(?=[A-Z0-9_]*+=)([A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTHORIZATION|COOKIE)[A-Z0-9_]*)=({_SECRET_VALUE})"
)
# "--password hunter2" (the value is the next word, quoted values included).
# The possessive run of name characters never gives characters back for the
# blank that follows, so a long run of dashes and name words is walked once
# (co-final-product-99-C2-2).
FLAG_SPACE_SECRET_RE = re.compile(
    rf"(?i)(--(?:password|token|secret|api-key)[-\w]*+\s+){_SECRET_VALUE}"
)
# "--password=hunter2", "--api-token=hunter2": any flag whose name carries
# password, token or secret, with the value after '='.
# The possessive lookahead behind the flag's dashes makes a long run of
# flag-name words cheap (co-final-product-99-C2-2): the rule otherwise starts
# at every dash and backtracks both name stars where no '=' ends the run. The
# lookahead walks the run once, and only lets a match start when the run ends
# in '=' — which any match needs anyway, since '[-\w]' never takes '='.
FLAG_EQ_SECRET_RE = re.compile(
    rf"(?i)(--?(?=[-\w]*+=)[-\w]*(?:password|token|secret)[-\w]*=){_SECRET_VALUE}"
)
# The basic-auth stage's rule, two arms on one rule: `-u<blanks><segment>:<value>`
# and `-user<blanks><segment>:<value>`, where the segment is a user name (no
# blank, colon, at sign or slash inside). The long spellings `--user` and
# `--proxy-user` (and a single-dash misspelling of them) end in `-u` + `ser`,
# so the second arm takes them followed by blanks as the flag: the match still
# starts at the `-u` both spellings hold, and the value behind
# `--user alice:pw` is masked like the short spelling's (ORCH-2267). The long
# arm's value stops before a secret-bearing header's name glued inside the run
# — the names the header floor of the base pipeline reads, which runs after the
# user stage: a cut over the name hides it from that stage, and the answer goes
# weaker than the base's own, which cut nothing there (ORCH-2267's second
# stop, the kept corpus' weaker line). Without a user name the segment is
# empty and no spelling but the long one joined by '=' is taken (a named limit
# of 1.0).
# the blank run the anchor takes before the colon is the header floor's own
# ('\s*' in _HEADER_FLOOR_RE's group 1): a name at the end of the long arm's
# value run, then a tab or a blank and the colon, must stop the value as the
# glued-without-a-blank name does (ORCH-2267's second pass)
_AUTH_FLOOR_ANCHOR = r"(?:x-)?(?:api-key|authorization|cookie|auth-token)\s*:"
AUTH_USER_RE = re.compile(
    r"(?i)(-u\s*[^\s:@/]++:)(\S+)"
    r"|(-user\s+[^\s:@/]++:)((?:(?!" + _AUTH_FLOOR_ANCHOR + r")\S)+)"
)

#: The marker every stage writes, and its length (the per-character
#: projection of :func:`_apply_cuts` is grown by exactly this many entries).
_MARK = "<redacted>"
_MARK_LEN = len(_MARK)

# One-pass walkers for the stages whose regex degenerates on a run of its own
# characters (co-final-product-120-C1-2): the compiled classes walk each run
# once at C speed, and the candidate loops never re-walk a run they have
# already failed. Their answers are the rules' own, proved by test (the
# scan-equality and differential tests in tests/unit/test_events.py).
_HAS_SPACE_RE = re.compile(r"\s")
_FIRST_NON_SPACE_RE = re.compile(r"\S")
_BLANK_RUN_RE = re.compile(r"\s*")
_NON_SPACE_RUN_RE = re.compile(r"\S*")
_SEG_RUN_RE = re.compile(r"[^\s:@/]*")  # AUTH_USER_RE's value class
_LONG_SER_RE = re.compile(r"ser", re.IGNORECASE)  # the long spellings' tail behind the rule's `-u`
# the long arm's anchor, compiled for the walk: a secret-bearing header's
# name and its colon, glued inside the long arm's value
_AUTH_USER_ANCHOR_RE = re.compile(_AUTH_FLOOR_ANCHOR, re.IGNORECASE)
# a long spelling of the user flag followed by white space: the only place
# the walk's two arms can part, so also the one place the base's one-arm
# run (:func:`_base_one_arm_spans`) can add a span over the cure's
_LONG_SPELLING_RE = re.compile(r"-user\s", re.IGNORECASE)
_FLAG_TAIL_RE = re.compile(r"[-\w]*")  # the flag rule's tail run
_FLAG_WORD_RE = re.compile(r"password|token|secret|api-key", re.IGNORECASE)
# the assignment rule's own three words -- its :data:`FLAG_SPACE_SECRET_RE`
# sibling takes ``api-key`` after ``--`` outright, this one does not
_FLAG_EQ_WORD_RE = re.compile(r"password|token|secret", re.IGNORECASE)


def _flag_space_cuts(text: str) -> list[tuple[int, int]]:
    """The value spans :data:`FLAG_SPACE_SECRET_RE` masks, walked once: at
    each ``--word`` candidate the tail run, its blank run and the value are
    read with one anchored match each, and a failed candidate skips every
    later start inside the run it already crossed. Equal answers to the
    rule's own :meth:`re.Pattern.sub`."""
    cuts: list[tuple[int, int]] = []
    pos = 0
    n = len(text)
    while True:
        p = text.find("--", pos)
        if p == -1:
            return cuts
        word = _FLAG_WORD_RE.match(text, p + 2)
        if word is None:
            pos = p + 1
            continue
        run_end = _FLAG_TAIL_RE.match(text, word.end()).end()
        blanks_end = _BLANK_RUN_RE.match(text, run_end).end()
        if blanks_end == run_end:
            # no blank directly behind the run: no match from any start
            # inside it - every such start shares this run end
            pos = run_end if run_end > p + 1 else p + 1
            continue
        value_start = blanks_end
        if value_start >= n:
            pos = n
            continue
        # the value grammar is the base's: a quoted string whole, or one
        # non-space run — it always takes at least one character, because
        # the blank run stops at a character that is not white space
        value_end = _secret_value_end(text, value_start)
        cuts.append((value_start, value_end))
        pos = value_end


def _secret_value_end(text: str, value_start: int) -> int:
    """The end of the base's value grammar at ``value_start``: a quoted
    string whole (whose close is searched, and which may hold a newline), or
    one non-space run. ``value_start`` itself when no value stands there."""
    if value_start >= len(text):
        return value_start
    head = text[value_start]
    if head == '"' or head == "'":
        close = text.find(head, value_start + 1)
        if close != -1:
            return close + 1
    return _NON_SPACE_RUN_RE.match(text, value_start).end()


def _flag_eq_cuts(text: str) -> list[tuple[int, int]]:
    """The value spans :data:`FLAG_EQ_SECRET_RE` masks, walked once: at each
    dash candidate the keyword is sought inside the run (the rule's
    lookahead lets a keyword stand deeper in it), the run's end must carry
    the ``=``, and the value is read by the base's grammar. A failed
    candidate skips every later start inside the run it already crossed.
    Equal answers to the rule's own :meth:`re.Pattern.sub`."""
    cuts: list[tuple[int, int]] = []
    pos = 0
    n = len(text)
    while True:
        p = text.find("-", pos)
        if p == -1:
            return cuts
        j = p + 2 if text[p + 1:p + 2] == "-" else p + 1
        run_end = _FLAG_TAIL_RE.match(text, j).end()
        if run_end >= n or text[run_end] != "=":
            # the '=' must stand at the run's end: no later start inside the
            # run answers differently
            pos = run_end if run_end > p + 1 else p + 1
            continue
        if _FLAG_EQ_WORD_RE.search(text, j, run_end) is None:
            # no keyword stands in the run - the rule is case-insensitive
            # (co-final-product-120-C2-1: a plain find of the lower-case
            # words missed PASSWORD and read weaker than the rule), and the
            # cut does not name it: only its presence gates the match
            pos = run_end if run_end > p + 1 else p + 1
            continue
        value_start = run_end + 1
        value_end = _secret_value_end(text, value_start)
        if value_end == value_start:
            pos = run_end + 1 if run_end + 1 > p + 1 else p + 1
            continue
        cuts.append((value_start, value_end))
        pos = value_end


def _auth_user_cuts(text: str, long_arm: bool = True) -> list[tuple[int, int]]:
    """The value spans :data:`AUTH_USER_RE` masks, walked once: at each
    ``-u`` candidate the blank run, the segment up to its first terminator
    (a space, ``:``, ``@`` or ``/``) and the value are read with one anchored
    match each, and a failed candidate skips every later start inside the
    segment it already crossed — save a ``-u`` that ends where the segment
    meets a blank, whose own blank run may still reach a colon. The long
    spellings ``--user`` and ``--proxy-user`` are taken at the same
    candidate through their tail ``ser`` behind the ``-u`` (ORCH-2267): the
    blank run behind ``-user`` is read the same way, and a failed candidate
    backs up to five characters behind the segment's end — clamped to the
    walk — for a ``-user`` that ends where the segment meets a blank. The
    long arm's value stops where a secret-bearing header's name is glued
    inside the run — the rule's own tempered value — so the name stays
    standing for the header floor the user stage runs before
    (ORCH-2267's second stop). That tempering alone is not the bound on
    this stage, and this docstring claims no strength of its own: the bound
    is the union :func:`_redact_spans` builds, into which the base's whole
    pipeline — read with the base's one-arm user stage on the text as
    given, its own value pass and its token spans — and the header floor's
    own value spans join, so that what the base's redactor masks is masked
    (co-final-product-452-r2-C1-1). With ``long_arm`` false this walk is
    the base's one-arm user stage: the long branch is not entered and its
    cuts are the base rule's own first arm, ``(?i)(-u\\s*[^\\s:@/]++:)(\\S+)``
    byte for byte — held by the round file's
    test_one_arm_walk_equals_the_base_rule_cuts over the landed generated
    corpus and the round's generator. Held by
    tests/unit/test_co_final_product_452_round.py
    (TestTheHeaderFloorHoldsBehindEveryCut,
    TestTheBasePipelineWholeInTheUnion): the table row
    orch2267-walk-long-branch-dropped goes red when the long branch's
    answer is lost, and row orch2267-floor-spans-out-of-the-union when the
    floor's own read is lost. The
    next ``-u`` and the next ``-U`` are kept from the last search and sought
    again only when they have fallen behind the walk — a search whose
    candidate is absent is never paid for twice
    (co-final-product-120-C1-2). Equal answers to the rule's own
    :meth:`re.Pattern.sub`."""
    cuts: list[tuple[int, int]] = []
    pos = 0
    n = len(text)
    nxt_u: int | None = None  # the next '-u' of the last search; -1 when none is left
    nxt_U: int | None = None  # the next '-U', the same
    while True:
        if nxt_u is not None and nxt_u != -1 and nxt_u < pos:
            nxt_u = None
        if nxt_U is not None and nxt_U != -1 and nxt_U < pos:
            nxt_U = None
        if nxt_u is None:
            nxt_u = text.find("-u", pos)
        if nxt_U is None:
            nxt_U = text.find("-U", pos)
        p = nxt_u
        q = nxt_U
        if q != -1 and (p == -1 or q < p):
            p = q
        if p == -1:
            return cuts
        seg_start = _BLANK_RUN_RE.match(text, p + 2).end()
        seg_end = _SEG_RUN_RE.match(text, seg_start).end()
        if seg_end < n and text[seg_end] == ":" and seg_end > seg_start:
            value_start = seg_end + 1
            value_end = _NON_SPACE_RUN_RE.match(text, value_start).end()
            if value_end > value_start:
                cuts.append((value_start, value_end))
                pos = value_end
                continue
        # the long spellings' way: '-u' + 'ser' + a blank run + the segment
        # (the rule's ser-with-blanks branch); empty behind the blanks, or
        # no colon at the segment's end, fails it like the short way. The
        # value stops where a secret-bearing header's name is glued inside
        # the run — the rule's long arm's tempered value — so the name stays
        # standing for the header floor that runs after the user stage
        # (ORCH-2267: a cut over the name hid it, and the answer went
        # weaker than the base's on the kept corpus)
        if long_arm and _LONG_SER_RE.match(text, p + 2) is not None:
            long_start = _BLANK_RUN_RE.match(text, p + 5).end()
            if long_start > p + 5:
                long_end = _SEG_RUN_RE.match(text, long_start).end()
                if long_end < n and text[long_end] == ":" and long_end > long_start:
                    value_start = long_end + 1
                    run_end = _NON_SPACE_RUN_RE.match(text, value_start).end()
                    value_end = value_start
                    while value_end < run_end and _AUTH_USER_ANCHOR_RE.match(text, value_end) is None:
                        value_end += 1
                    if value_end > value_start:
                        cuts.append((value_start, value_end))
                        pos = value_end
                        continue
        # failed: every later start inside the crossed segment shares its
        # fate - unless the segment ends at a blank, where a `-u` that ends
        # exactly there begins its own blank run and can reach a colon the
        # failed candidate never saw (co-final-product-120-C2-1: '-u -u   '
        # before a url: the base's second candidate matches, the first
        # failed at its blank), and where a `-user` of the long spellings
        # ends exactly there begins its own blank run (ORCH-2267:
        # '-u  --user x:y': the base's second candidate sits five
        # characters back). Starts earlier inside the segment keep their
        # segment's end and fail with it.
        pos = seg_end
        if seg_end < n and text[seg_end].isspace():
            # five back: a `-user` ending at the blank; the clamp keeps a
            # shorter segment's own candidates in sight (a `-u` ending there
            # among them, the base's two-back case)
            pos = max(p + 1, seg_end - 5)


def _auth_user_base_cuts(text: str) -> list[tuple[int, int]]:
    """The base's user stage: the one walk of :func:`_auth_user_cuts` with
    its long arm off. Its cuts are the base rule's own first arm on the
    text that stage is handed — no second walk is written, so the landed
    row r2-user-find-cache-taken-back stands once. Passed to
    :func:`_base_pipeline` by :func:`_base_one_arm_spans`, whose spans are
    part of the union bound: what the base's redactor masks is masked."""
    return _auth_user_cuts(text, False)


# ORCH-985: the value of a secret-bearing header is masked to the header's own
# end — the end of the line, or the quote that closes the argument the header
# stands in — not one word of it. So "Authorization: Bearer <credential>"
# loses the scheme word and the credential together, and a cookie header
# loses every name=value pair.
#
# The base's own one-word rule is kept as the floor
# (co-final-product-120-C1-1): its span is unioned with the new one, so every
# character it masked is masked still. Its quoted alternative reaches past a
# newline and holds a trailing blank inside the mask, and its \s* behind the
# colon reaches the next line's first word — spans the new rule must not give
# back.
_HEADER_FLOOR_RE = re.compile(
    rf"(?i)((?:x-)?(?:api-key|authorization|cookie|auth-token)\s*:\s*)({_SECRET_VALUE})"
)
# The new rule's prefix: the header's name, the colon, the blanks behind it.
# Blanks only — \s* behind the colon would cross the newline and hang the mask
# on the next line (co-final-product-120-C1-5); the next line's word is the
# floor's to mask, and the floor does.
_HEADER_PREFIX_RE = re.compile(
    r"(?i)(?:x-)?(?:api-key|authorization|cookie|auth-token)\s*:[ \t]*"
)


def _argument_closes(text: str, line_start: int, line_end: int):
    """The stops of the shell-word reader on one line, read once
    (co-final-product-120-C1-2): the positions where a scan for a
    double-quoted argument's close stands still — every double quote a
    backslash does not hide — and where a scan for a single-quoted
    argument's close does — every single quote the shell's ``'\\''`` idiom
    does not step over. A scan begun anywhere on the line walks the same
    stops from the next one behind its start on, so each header's close is
    the first stop behind its value's first character in its own list."""
    doubles: list[int] = []
    i = line_start
    while i < line_end:
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == '"':
            doubles.append(i)
        i += 1
    singles: list[int] = []
    i = line_start
    while i < line_end:
        if text.startswith("'\\''", i):
            i += 4
            continue
        if text[i] == "'":
            singles.append(i)
        i += 1
    return doubles, singles


def _header_value_span(text: str, value_start: int, trimmed_end: int):
    """The span of the value behind a secret-bearing header's colon, or
    ``None`` when the value is white space alone — judged with the base's
    own class, ``\\s`` (co-final-product-120-C1-5). The value runs to the
    quote that closes the argument the header stands in — read once a line
    as the shell reads it (:func:`_argument_closes`), the closing quote
    itself staying visible, so the logged command keeps its quotes balanced
    — else to the end of the line. That end arrives as ``trimmed_end``,
    already without its trailing blanks, tabs and carriage returns: read
    once for each distinct end of the line and shared by every header that
    ends there (co-final-product-120-C1-2); the span keeps them outside the
    mask, and where the shared trim reaches behind the value's first
    character the span ends there."""
    end = trimmed_end if trimmed_end > value_start else value_start
    if _FIRST_NON_SPACE_RE.search(text, value_start, end) is None:
        return None
    return value_start, end


def _header_extra_spans(text: str) -> list[tuple[int, int]]:
    """The value-to-the-end spans the pass behind :func:`redact`'s base
    pipeline masks (ORCH-985), read on the text as given: for every
    secret-bearing header, from the first character behind the colon's
    blanks to the quote that closes the argument the header stands in, else
    to the end of the line. What each line asks — its start, its end, its
    end without the trailing blanks for each distinct end, and the stops of
    the shell-word reader — is computed once per line and reused for every
    header on it: a header reuses its argument's close and the trimmed end
    of the line or of its own argument's close, instead of walking the line
    again (co-final-product-120-C1-2, co-final-product-120-C1-5)."""
    spans: list[tuple[int, int]] = []
    line_start = 0
    line_end = -1
    trims: dict[int, int] = {}
    double_at = single_at = -1
    cursor = 0
    search_from = 0
    doubles: list[int] = []
    singles: list[int] = []
    while True:
        match = _HEADER_PREFIX_RE.search(text, search_from)
        if match is None:
            return spans
        if match.start() >= line_end:
            line_start = text.rfind("\n", 0, match.start()) + 1
            line_end = text.find("\n", match.end())
            if line_end == -1:
                line_end = len(text)
            trims = {}
            double_at = single_at = -1
            cursor = line_start
            doubles, singles = _argument_closes(text, line_start, line_end)
        while cursor < match.start():
            c = text[cursor]
            if c == '"':
                double_at = cursor
            elif c == "'":
                single_at = cursor
            cursor += 1
        if double_at >= single_at:
            opener = '"' if double_at != -1 else ""
        else:
            opener = "'"
        if opener:
            # the argument's close, from the stops the line's reader read
            # once: the first stop behind the value's first character
            stops = doubles if opener == '"' else singles
            at = bisect.bisect_left(stops, match.end())
            closer = stops[at] if at < len(stops) else -1
        else:
            closer = -1
        # the end without its trailing blanks, tabs and carriage returns,
        # read once for each distinct end of the line — the quote that
        # closes an argument, or the line's end for one that is not closed
        # — and reused by every header that shares it
        # (co-final-product-120-C1-2)
        end = closer if closer != -1 else line_end
        trimmed = trims.get(end)
        if trimmed is None:
            trimmed = end
            while trimmed > 0 and text[trimmed - 1] in " \t\r":
                trimmed -= 1
            trims[end] = trimmed
        span = _header_value_span(text, match.end(), trimmed)
        if span:
            spans.append(span)
        search_from = match.end()


TOKEN_PATTERNS = (
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"sk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}"),
)

#: The schema the writer validates against, loaded from the shipped file
#: ``<plugin>/schemas/event.schema.json`` so the documented schema cannot drift
#: from the code (hooks.md 2.12; the single-source schema directory). It is
#: the log's schema, so it admits what the launcher writes too: a null
#: ``session_id`` and a whole-second ``ts``. Every keyword is one the shipped
#: checker (:mod:`vsdd.schema`) enforces, and :meth:`EventLog.build` validates
#: every event against it before writing — except its own stricter millisecond
#: timestamp, which build() applies through ``_TS_RE``.
EVENT_SCHEMA_FILE = Path(__file__).resolve().parents[2] / "schemas" / "event.schema.json"
EVENT_SCHEMA = json.loads(EVENT_SCHEMA_FILE.read_text(encoding="utf-8"))

_REQUIRED = ("v", "ts", "type", "severity", "session_id")


class EventError(ValueError):
    """An event is outside the log's schema and was not written."""


def _stage_cuts(cur: str, pattern, which: str) -> list[tuple[int, int]]:
    """The spans one regex stage replaces: the value group where the rule
    keeps its name group, the whole match for the token rules."""
    cuts: list[tuple[int, int]] = []
    for m in pattern.finditer(cur):
        if which == "value":
            s, e = m.span(2)
        else:
            s, e = m.span()
        if e > s:
            cuts.append((s, e))
    return cuts


def _apply_cuts(cur: str, orig: list[int], covered: list[tuple[int, int]], cuts):
    """One stage's work: every span in ``cuts`` — sorted, disjoint — becomes
    the marker. ``orig`` carries, per character of ``cur``, its index in the
    text as given (a marker's characters carry where the marker starts), and
    ``covered`` records, in the text's own coordinates, the characters the
    replacement erases."""
    out: list[str] = []
    new_orig: list[int] = []
    pos = 0
    for s, e in cuts:
        out.append(cur[pos:s])
        new_orig.extend(orig[pos:s])
        covered.append((orig[s], orig[e - 1] + 1))
        out.append(_MARK)
        new_orig.extend(orig[s:s + 1] * _MARK_LEN)
        pos = e
    out.append(cur[pos:])
    new_orig.extend(orig[pos:])
    return "".join(out), new_orig


def _base_pipeline(text: str, _auth_user_cuts=_auth_user_cuts):
    """The base's pipeline, computed whole and in the base's order: the name
    rule, the two flag rules, the user rule, the base's one-word header rule
    and the token patterns (the tree's possessive forms and one-pass scans,
    whose answers are the base's). Returns the pipeline's answer and, in the
    text's own coordinates, the characters each stage erased
    (co-final-product-120-C2-1). Every stage runs behind an exact guard —
    the rule's own class, demanded by the rule itself — so a run of a
    pattern's own characters costs one pass and no guard can weaken an
    answer (co-final-product-99-C2-2, co-final-product-120-C1-2). The user
    stage arrives as ``_auth_user_cuts``: the walk with both arms by
    default, the base's one-arm stage (:func:`_auth_user_base_cuts`) for
    the run whose erased characters join the union of
    :func:`_redact_spans` — the base's pipeline read on the text as
    given (co-final-product-452-r2-C1-1)."""
    cur = text
    orig = list(range(len(text)))
    covered: list[tuple[int, int]] = []

    def stage(pattern, which: str) -> None:
        nonlocal cur, orig
        cuts = _stage_cuts(cur, pattern, which)
        if cuts:
            cur, orig = _apply_cuts(cur, orig, covered, cuts)

    stage(SECRET_NAME_RE, "value")
    if _HAS_SPACE_RE.search(cur):
        cuts = _flag_space_cuts(cur)
        if cuts:
            cur, orig = _apply_cuts(cur, orig, covered, cuts)
    if "=" in cur:
        cuts = _flag_eq_cuts(cur)
        if cuts:
            cur, orig = _apply_cuts(cur, orig, covered, cuts)
    if ":" in cur:
        cuts = _auth_user_cuts(cur)
        if cuts:
            cur, orig = _apply_cuts(cur, orig, covered, cuts)
    stage(_HEADER_FLOOR_RE, "value")
    for token in TOKEN_PATTERNS:
        stage(token, "all")
    return cur, covered


def _base_one_arm_spans(text: str) -> list[tuple[int, int]]:
    """What the base's pipeline erases on the text as given, read with the
    base's one-arm user stage (:func:`_auth_user_base_cuts`): the
    pipeline's second answer whole and unfiltered, which
    :func:`_redact_spans` joins to the union of masks — the bound of
    co-final-product-452-r2-C1-1, that the cure's cuts can only add a mask
    and never take one of the base's away. Held by
    TestTheBasePipelineWholeInTheUnion in
    tests/unit/test_co_final_product_452_round.py and by its differential
    (test_differential_the_base_runs_whole_inside_the_union). Spared where
    it can add nothing: with no long spelling followed by white space in
    the text the long arm takes a cut nowhere, the two walks give the same
    cuts and the two runs are equal — held by the differential, which reads
    the base's run with no guard."""
    if _LONG_SPELLING_RE.search(text) is None:
        return []
    return _base_pipeline(text, _auth_user_base_cuts)[1]


def _rebuild(text: str, spans: list[tuple[int, int]]) -> str:
    """The text with every span in ``spans`` masked. The base's answer shows
    a character exactly where these spans leave it standing, so the rebuilt
    answer can show no character the base masked."""
    merged: list[list[int]] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            if end > merged[-1][1]:
                merged[-1][1] = end
        else:
            merged.append([start, end])
    out: list[str] = []
    pos = 0
    for start, end in merged:
        out.append(text[pos:start])
        out.append(_MARK)
        pos = end
    out.append(text[pos:])
    return "".join(out)


def _token_spans(text: str) -> list[tuple[int, int]]:
    """The spans of :data:`TOKEN_PATTERNS` over the text as given
    (co-final-product-120-r2-C1-5). The base's pipeline runs its token
    patterns last, on the answer the earlier stages left — where a secret-
    bearing header's one-word rule took the scheme word, the match behind a
    line feed or a carriage return and a line feed is gone. Here the patterns
    run where the text stands, and their spans join the union
    :func:`_rebuild` masks: no span the base masked is given back, and the
    scheme word with the token behind it is taken as the token rule takes it
    on one line. Held by the round's tests
    (tests/unit/test_co_final_product_419_round.py) against the base's
    answer, which the differential in tests/unit/test_events.py keeps a
    floor."""
    spans: list[tuple[int, int]] = []
    for pattern in TOKEN_PATTERNS:
        for match in pattern.finditer(text):
            spans.append(match.span())
    return spans


def _header_floor_spans(text: str) -> list[tuple[int, int]]:
    """The value spans of the header floor's own pattern
    (:data:`_HEADER_FLOOR_RE`) over the text as given. The base pipeline
    runs its floor stage on the answer the earlier stages left — where the
    user stage's long arm or short arm cut through a secret-bearing
    header's name glued inside a value, the stage finds no name and the
    value behind it stands. Here the floor's pattern runs where the text
    stands, and the spans that add a character join the union
    :func:`_rebuild` masks, as the token spans do: no cut of an earlier
    stage can hide a value the header's own rule masks
    (co-final-product-452-r2). Held by the round's tests
    (tests/unit/test_co_final_product_452_round.py,
    TestTheHeaderFloorHoldsBehindEveryCut): the table row
    orch2267-floor-spans-out-of-the-union goes red when these spans are
    lost."""
    spans: list[tuple[int, int]] = []
    for match in _HEADER_FLOOR_RE.finditer(text):
        start, end = match.span(2)
        if end > start:
            spans.append((start, end))
    return spans


def _base_extra_token_spans(text: str):
    """The answer and spans of everything but the header floor's own read of
    the text as given: the base pipeline's answer with the characters each
    stage erased, the value pass's spans and the token spans. These lines
    are the anchors of the landed rows r2-value-pass-before-token-patterns
    and r2-token-spans-dropped (the 120 table) and r419-token-union-taken-
    out, r419-token-patterns-over-the-answer and r419-rebuild-drops-the-
    base-spans (the 419 table); the floor's own spans are laid beside them,
    never into them (co-final-product-452-r2)."""
    answer, covered = _base_pipeline(text)
    extra = _header_extra_spans(text)
    token_spans = _token_spans(text)
    if not extra and not token_spans:
        return answer, covered
    return _rebuild(text, covered + extra + token_spans), covered + extra + token_spans


def redact(text: str) -> str:
    """Mask secret-shaped assignments, flags, headers and common token
    formats.

    The base's pipeline runs whole and first — the name rule, the two flag
    rules, the user rule, the base's one-word header rule and the token
    patterns — and the value-to-the-end pass then works on that answer,
    masking every secret-bearing header's value from the first character
    behind its colon to the quote that closes its argument, else to its
    line's end, on top of what the pipeline masked: whatever the base's
    whole pipeline masks is masked, and the header's value is masked on top
    of it (co-final-product-120-C2-1). The union's masks can only add to
    the base's: the base's own pipeline, read once more with the base's
    one-arm user stage on the text as it was typed, runs beside the cure's
    pipeline, and what it erases joins the union (co-final-product-452-r2-
    C1-1). The header floor's own value spans, read on the text as it was
    typed, join the union as well: wherever a secret-bearing header's name
    and its colon stand in the text as given, the value behind them is
    masked, also where an earlier stage's cut ran through the name
    (co-final-product-452-r2). A value is matched as a
    quoted string (whole, spaces included) or one non-space run, so
    ``PASSWORD="correct horse battery staple"`` loses nothing but its name.
    Held by TestTheBasePipelineWholeInTheUnion and
    TestTheHeaderFloorHoldsBehindEveryCut in
    tests/unit/test_co_final_product_452_round.py.
    """
    return _redact_spans(text)[0]


def _redact_spans(text: str) -> tuple[str, list[tuple[int, int]]]:
    """The answer :func:`redact` returns, with the spans of the text as given
    it masks: the cure's pipeline's own, the value pass's on top of them, the
    token patterns' over the text as given
    (co-final-product-120-r2-C1-5), the base's whole pipeline read with the
    base's one-arm user stage on the text as given
    (:func:`_base_one_arm_spans`, co-final-product-452-r2-C1-1), and the
    header floor's own value spans, also over the text as given
    (co-final-product-452-r2): only a span that adds a character joins, so
    where none does the answer and the spans are byte for byte the staged
    pipeline's own, and no mask the base or the cure lays is given back.
    Held by TestTheBasePipelineWholeInTheUnion and
    TestTheHeaderFloorHoldsBehindEveryCut in
    tests/unit/test_co_final_product_452_round.py."""
    answer, spans = _base_extra_token_spans(text)
    floor_spans = _header_floor_spans(text)
    base_spans = _base_one_arm_spans(text)
    if not floor_spans and not base_spans:
        return answer, spans
    merged: list[list[int]] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            if end > merged[-1][1]:
                merged[-1][1] = end
        else:
            merged.append([start, end])
    ends = [interval[1] for interval in merged]
    added: list[tuple[int, int]] = []
    for floor_start, floor_end in floor_spans + base_spans:
        pos = floor_start
        i = bisect.bisect_right(ends, pos)
        while pos < floor_end:
            if i < len(merged) and merged[i][0] <= pos:
                pos = merged[i][1]
                i += 1
            else:
                added.append((floor_start, floor_end))
                break
    if not added:
        return answer, spans
    return _rebuild(text, spans + added), spans + added


def redact_values(value: object, secrets) -> object:
    """Replace, in every string leaf of ``value``, each occurrence of one of
    ``secrets`` with ``<redacted>``; the longest secret first, so a value
    inside another is masked whole (finding rules-secrets D4). Numbers and
    other leaves pass through. Never raises: a fault of the walk — a structure
    nested past the interpreter's recursion limit among them — answers the
    wholesale mask of :func:`mask_all`, never the raw value
    (WR-hook-core-2)."""
    try:
        ordered = sorted(
            (secret for secret in secrets if isinstance(secret, str) and secret),
            key=len,
            reverse=True,
        )
        return _replace_values(value, ordered)
    except Exception:
        return mask_all(value)


def mask_all(value: object) -> object:
    """The wholesale mask (WR-hook-core-2): every string leaf of ``value``
    becomes ``<redacted>``, whatever nests it. Containers are rebuilt in
    post-order — a node when it is left, every child before its parent — so
    a container two paths share without a cycle keeps its own kind on every
    path, and only a container the rebuild is still inside (a cycle's back
    edge) carries the marker in its place; no masked value still reaches the
    raw one (findings widen-hook-core-r3-C1-2 and widen-hook-core-r3-C2-1).
    Walked and rebuilt with an explicit stack and no recursion, so it stands
    where the recursive walk of :func:`redact_values` faults — a list nested
    past the recursion limit among it. Dicts, lists, tuples, sets and
    frozensets come back reshaped as their own kinds, a dict's keys kept
    (they are no leaves: the walk of ``redact_values`` leaves them standing
    too); every other leaf passes through."""
    redacted = "<redacted>"
    containers = (dict, list, tuple, set, frozenset)
    if isinstance(value, str):
        return redacted
    if not isinstance(value, containers):
        return value
    rebuilt: dict[int, object] = {}
    on_path: set[int] = set()
    stack: list[tuple[bool, object]] = [(False, value)]  # (leaving, node)

    def leaf(item: object) -> object:
        if isinstance(item, str):
            return redacted
        # A container the rebuild is still inside is a back edge of a cycle:
        # it carries the marker, never the raw node — the raw secret must be
        # reachable through no path of the masked value. A container already
        # left takes its rebuilt value, its kind kept whatever path reaches
        # it (a shared container needs no marker).
        if isinstance(item, containers):
            if id(item) in on_path:
                return redacted
            return rebuilt.get(id(item), redacted)
        return item

    while stack:
        leaving, node = stack.pop()
        if not isinstance(node, containers):
            continue
        key = id(node)
        if leaving:
            on_path.discard(key)
            if isinstance(node, dict):
                rebuilt[key] = {name: leaf(item) for name, item in node.items()}
            elif isinstance(node, list):
                rebuilt[key] = [leaf(item) for item in node]
            elif isinstance(node, tuple):
                rebuilt[key] = tuple(leaf(item) for item in node)
            elif isinstance(node, frozenset):  # its own kind; alike strings collapse
                rebuilt[key] = frozenset(leaf(item) for item in node)
            else:  # set; alike strings collapse, one element stays
                rebuilt[key] = {leaf(item) for item in node}
        elif key not in rebuilt and key not in on_path:
            on_path.add(key)
            stack.append((True, node))
            children = node.values() if isinstance(node, dict) else node
            stack.extend(
                (False, child) for child in children if isinstance(child, containers)
            )
    return rebuilt[id(value)]


def _replace_values(value: object, secrets: list[str]) -> object:
    if isinstance(value, str):
        for secret in secrets:
            value = value.replace(secret, "<redacted>")
        return value
    if isinstance(value, dict):
        return {key: _replace_values(item, secrets) for key, item in value.items()}
    if isinstance(value, tuple):
        return tuple(_replace_values(item, secrets) for item in value)
    if isinstance(value, list):
        return [_replace_values(item, secrets) for item in value]
    if isinstance(value, set):
        return {_replace_values(item, secrets) for item in value}
    if isinstance(value, frozenset):
        return frozenset(_replace_values(item, secrets) for item in value)
    return value


def secret_values(env, names=()) -> list[str]:
    """The call's secret values from one environment mapping (rules-secrets
    D4): of each variable whose name fits :data:`SECRET_NAME_RE` (matched
    whole against ``NAME=x``) and whose value is 8 characters or more, the
    raw value and its percent-encoded form — a command holds both spellings.
    ``names`` plants further variable names beside them (the flag key
    variables of ``flags.key_env``, WR-rules-secrets-F2-1); each planted
    name's value rides the same two forms. Never raises
    (WR-hook-core-2): a value holding a lone surrogate — which
    ``os.environ`` hands over from a file the shell read as bytes — is
    percent-encoded through its ``surrogateescape`` bytes, not dropped with
    the whole mask."""
    values: list[str] = []
    for name, value in env.items():
        if not isinstance(value, str) or len(value) < 8:
            continue
        if SECRET_NAME_RE.fullmatch(f"{name}=x") is None:
            continue
        values.append(value)
        values.append(_percent_encode(value))
    for name in names:
        value = env.get(name)
        if not isinstance(value, str) or len(value) < 8:
            continue
        values.append(value)
        values.append(_percent_encode(value))
    return values


#: The characters ``urllib.parse.quote(value, safe="")`` leaves unescaped.
#: Spelled out because shipped Python never imports ``urllib`` (the offline
#: check of tools/check.py); tied to the standard function by test.
_ALWAYS_SAFE = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.-~"
)


def _percent_encode(value: str) -> str:
    """Exactly ``urllib.parse.quote(value, safe="")``: unreserved characters
    stand, everything else goes out as uppercase UTF-8 percent bytes. A lone
    surrogate — undecodable to strict UTF-8 — rides its
    ``surrogateescape`` byte, so the mask never raises on it
    (WR-hook-core-2); no honest shell text holds one."""
    out: list[str] = []
    for character in value:
        if character in _ALWAYS_SAFE:
            out.append(character)
        else:
            out.append("".join(f"%{byte:02X}" for byte in character.encode("utf-8", "surrogateescape")))
    return "".join(out)


def _redact_deep(value: object) -> object:
    """Redact every string leaf of a nested value (dicts, lists, scalars)."""
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {key: _redact_deep(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_redact_deep(item) for item in value]
    return value


def cut_command(command: str, limit: int = COMMAND_LIMIT) -> str:
    """Cut a command to the log's character budget."""
    return command if len(command) <= limit else command[: limit - 1] + "…"


def _encode(event: dict) -> str:
    return json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _fit(event: dict) -> str:
    """Build a line within the 4 KB cap: drop optional fields, then compress.

    The five required fields survive every time; if even their canonical form
    will not fit, the session id is shortened rather than the line lost.
    """
    if len(_encode(event).encode("utf-8")) <= MAX_LINE_BYTES:
        return _encode(event)
    droppable = sorted(
        (key for key in event if key not in _REQUIRED),
        key=lambda key: len(str(event[key])),
        reverse=True,
    )
    trimmed = dict(event)
    for key in droppable:
        del trimmed[key]
        encoded = _encode(trimmed)
        if len(encoded.encode("utf-8")) <= MAX_LINE_BYTES:
            return encoded
    slim = {key: trimmed[key] for key in _REQUIRED}
    slim["session_id"] = slim["session_id"][:64]  # build() guarantees a str; never str()-a None into the log
    slim["trimmed"] = True
    return _encode(slim)


class EventLog:
    """Appends events to the daily JSONL file and reads them back."""

    def __init__(self, directory: Path | str, session_id: str):
        self.directory = Path(directory)
        self.session_id = session_id

    # -- writing -----------------------------------------------------------

    def _path_for(self, day: date) -> Path:
        return self.directory / f"{day.isoformat()}.jsonl"

    def _append(self, path: Path, line: str) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        # One write on an O_APPEND handle: concurrent agents do not interleave.
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        try:
            os.write(fd, (line + "\n").encode("utf-8"))
        finally:
            os.close(fd)

    def log(self, type_: str, severity: str = "info", **fields: object) -> bool:
        """Validate, hygiene-filter and append one event. True when written.

        Raises :class:`EventError` on a malformed type or severity: a bad event
        is a programming error in the caller, and the log must not drift from
        its schema.
        """
        event = self.build(type_, severity, **fields)
        over_cap = False
        path = self._path_for(datetime.now(timezone.utc).date())
        try:
            over_cap = path.exists() and path.stat().st_size >= MAX_DAY_BYTES
        except OSError:
            pass
        if over_cap and severity not in ("block", "error"):
            return False
        self._append(path, _fit(event))
        return True

    def build(self, type_: str, severity: str = "info", **fields: object) -> dict:
        """Validate and hygiene-filter one event without writing it.

        The finished event is validated against ``EVENT_SCHEMA`` — the schema
        ``vsdd events schema`` prints — so a line in the log never fails it,
        and no field value escapes the redactor by not being a string.
        """
        problems = self.check(type_, severity)
        if not isinstance(self.session_id, str) or not self.session_id.strip():
            problems.append("session_id must be a non-empty string")
        if problems:
            raise EventError("; ".join(problems))
        event: dict = {
            "v": 1,
            "ts": stamp(),
            "type": type_,
            "severity": severity,
            "session_id": self.session_id,
        }
        for key, value in fields.items():
            if value is None:
                continue
            value = _redact_deep(value)
            if key == "command" and isinstance(value, str):
                value = cut_command(value)
            event[key] = value
        errors = validate(event, EVENT_SCHEMA)
        if _TS_RE.fullmatch(str(event["ts"])) is None:
            errors.append(ValidationError("$.ts", "ts is not ISO 8601 UTC, milliseconds"))
        if errors:
            raise EventError("; ".join(str(e) for e in errors))
        return event

    @staticmethod
    def check(type_: str, severity: str) -> list[str]:
        problems: list[str] = []
        if not _TYPE_RE.fullmatch(type_):
            problems.append(f"event type {type_!r} must be dotted (section.event)")
        if severity not in SEVERITIES:
            problems.append(f"severity {severity!r} must be one of {SEVERITIES}")
        return problems

    # -- reading -----------------------------------------------------------

    def days(self) -> list[date]:
        """The days the log holds files for, ascending (OBS-2): the regular
        ``*.jsonl`` files whose stem is an ISO date — the basic ``20200104``
        form, a sibling directory or a stray ``.txt`` is not a day
        (WR-hook-core-10). ``[]`` with no directory. Never raises."""
        try:
            days = []
            for path in self.directory.iterdir():
                if not path.is_file() or path.suffix != ".jsonl":
                    continue
                try:
                    day = date.fromisoformat(path.stem)
                except ValueError:
                    continue  # not a daily file (notes.jsonl, a stray text)
                if path.stem == day.isoformat():
                    days.append(day)
            return sorted(set(days))
        except OSError:
            return []

    def read(self, day: date | None = None) -> list[dict]:
        """Every well-formed event of one day (default: today, UTC): JSON
        objects only, a torn or hand-edited line skipped, a byte that is not
        UTF-8 replaced and a fault of the read an empty answer (OBS-2)."""
        path = self._path_for(day or datetime.now(timezone.utc).date())
        try:
            if not path.is_file():
                return []
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return []
        events: list[dict] = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue  # a torn or hand-edited line never stops the reader
            if isinstance(event, dict):
                events.append(event)
        return events

    def prune(self, retention_days: int = DEFAULT_RETENTION_DAYS) -> list[str]:
        """Delete daily files older than the retention window; return names.
        A file that cannot be deleted is named in one warn event, so a stuck
        mount never trims ``pruned`` in silence (finding WB-session-rules-2)."""
        cutoff = datetime.now(timezone.utc).date() - timedelta(days=retention_days)
        removed: list[str] = []
        refused: list[str] = []
        if not self.directory.is_dir():
            return removed
        for path in self.directory.glob("*.jsonl"):
            try:
                day = date.fromisoformat(path.stem)
            except ValueError:
                continue  # not a daily file; leave it alone
            if day < cutoff:
                try:
                    path.unlink()
                    removed.append(path.name)
                except OSError:
                    refused.append(path.name)
        if refused:
            try:
                self.log(
                    "prune.refused",
                    "warn",
                    detail=", ".join(refused),
                )
            except Exception:
                pass  # the log cannot take the prune down with it
        return removed


#: The one spelling of the log's home under a project (WR-hook-core-9); both
#: readers below name it once.
_LOG_RELATIVE = (".factory", "local", "events")


def events_dir_for(project_root: Path | str) -> Path | None:
    """The events directory for a project; ``VSDD_EVENTS_DIR`` wins for tests."""
    return events_dir_of(os.environ, project_root)


def events_dir_of(environ, project_root) -> Path | None:
    """The events directory a call logs to, read from the environment mapping
    ``environ`` and not from ``os.environ`` (OBS-2): the ``VSDD_EVENTS_DIR``
    override wins, and ``None`` without a project root — the empty string is
    no root either (WR-hook-core-15). The one home of the answer;
    ``main.events_dir_of`` is this function, and :func:`events_dir_for`
    stays for callers that read ``os.environ``."""
    override = environ.get("VSDD_EVENTS_DIR") if environ is not None else None
    if override:
        return Path(override)
    if not project_root:
        return None
    return events_dir_default(project_root)


def events_dir_default(project_root) -> Path:
    """The default events directory of a project, ``.factory/local/events``
    under its root: the one home of that path
    (widen-survey-plan-r3-C1-2), called by :func:`events_dir_of` as its
    last line and by every reader that must name the default without
    reading the environment."""
    return Path(project_root).joinpath(*_LOG_RELATIVE)
