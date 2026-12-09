"""The round co-final-product-342 (ORCH-1579): the git-read rows `log` and
`diff` of the approval rule take the method's HEAD-form operands, and the
row `log` takes `--decorate`, `--first-parent` and the count `--skip=<n>`.

Measured on the base a5bc8c05 through the real hook entry on 2026-12-08
(the report of co-final-product-295-r2's grid, replayed for this round): 28
of the method's 32 forms asked the person and 4 were approved, none refused,
the same for the technical writer, the implementer and the main session; in
a session with nobody to ask a call that would ask is not made, which is the
stop the ruling (L-1) takes the round for. The widening here is the ruled
one and nothing beside it: the flags `--decorate` and `--first-parent` and
the count `--skip=<n>`, digits alone, for `log`; an operand in HEAD form —
`HEAD`, `HEAD~<n>`, its `^2` hops (`HEAD~<a>^2~<b>`, one and two levels
deeper), and a range `<one>..<other>` of two of them — for `log` and `diff`;
no other operand, no other row, family or form. A bare HEAD-form word
reaches the two rows through this rule's own reader (a bare `~` or `^` was
no bare word before), and the wide reading of a word is given to those two
rows alone: a `cat`, `status` or `add` call with the same word answers as it
answered on the base. The hooks file of the round plays the grid through the
real entry (tests/hooks/test_release_notes_method_reads.py); this file pins
the reader and the table's grammar beside it.
"""
from __future__ import annotations


def test_bare_head_forms_reach_the_reader():
    """A bare HEAD-form word is read by this rule's reader and carried into
    the call's arguments (red on the base: the bare `~` and `^` ended the
    word, the text stayed outside the grammar, and the call asked)."""
    from vsdd.rules.auto_allow import read_command

    for text, word in (
        ("git log --oneline HEAD~9..HEAD", "HEAD~9..HEAD"),
        ("git log --stat HEAD~7^2 -50", "HEAD~7^2"),
        ("git log --oneline HEAD~7^2~1^2~0 -50", "HEAD~7^2~1^2~0"),
        ("git log --oneline HEAD~7^2~1..HEAD~7^2~0", "HEAD~7^2~1..HEAD~7^2~0"),
        ("git diff --stat HEAD~5..HEAD~2^2", "HEAD~5..HEAD~2^2"),
        ("git log --oneline HEAD -50", "HEAD"),
    ):
        calls = read_command(text)
        assert calls is not None, text
        assert word in calls[0].args, (text, calls[0].args)


def test_the_wide_word_is_bound_to_log_and_diff():
    """The wide reading of a bare HEAD-form word is given to `log` and `diff`
    alone: the same word under another subcommand or another program stays
    outside the grammar, exactly as it answered on the base a5bc8c05."""
    from vsdd.rules.auto_allow import read_command

    for text in ("cat HEAD~1", "git -C /w status HEAD~1",
                 "git -C /w add HEAD~1", "grep x HEAD~1",
                 # an extended read row and the word behind another program's
                 # name: the wide reading is the two rows' alone
                 "git -C /w show HEAD~1", "cat log HEAD~1"):
        assert read_command(text) is None, text


def test_the_alphabet_keeps_the_safe_set_and_the_quoted_prefixes_ask():
    """(ORCH-1579's second pass, part 1) ``~`` and ``^`` joined the bare-word
    alphabet for the widening and so widened the reader for every program and
    row: the bare prefix of a double-quoted literal and the program word took
    them, and texts the base asks about read `allow`. The alphabet keeps the
    base's safe set (checked here by the grammar's own sentence), a ``~`` or
    ``^`` stands only in a bare run with no quote, and every measured form
    answers ``None`` again — as it did on the base a5bc8c05."""
    from vsdd.rules.auto_allow import read_command

    # the alphabet's own bound, held by what it does (the r2 pass replaced
    # the constant set): ``~`` and ``^`` reach no program word, so a text
    # whose program is a HEAD form stands outside the grammar and the reader
    # answers ``None`` — the break that joins them to the set is loud here
    for text in ("HEAD~1 x", "HEAD^2 x"):
        assert read_command(text) is None, text

    for text in (
        # the read rows
        "cat a~=\"b\"", "cat ~=\"x\"", "cat ^x=\"y\"", "cat x=~:=\"y\"",
        "cat HEAD~1=\"x\"", "ls ~=\"x\"", "head -n 5 x=~:=\"y\"",
        "wc -l ^x=\"y\"", "rg x ~=\"x\"",
        # the `status` row
        "git -C /w status a~=\"b\"", "git -C /w status ^x=\"y\"",
        # the `add` row, a write
        "git -C /w add ^x=\"y\"", "git -C /w add a~=\"b\"",
        "git -C /w add x=~:=\"y\"",
        # `log` and `diff`: the wide rows take a bare HEAD form, never a
        # quoted-prefix word
        "git -C /w log --oneline a~=\"b\"", "git -C /w log --oneline x=~:=\"y\"",
        "git -C /w diff --stat a~=\"b\"", "git -C /w diff --stat ^x=\"y\"",
    ):
        assert read_command(text) is None, text
    # the ruled bare forms beside them, unbroken
    for text in ("cat a=\"b\"", "ls x=\"y\"", "cat 'HEAD~1'",
                 "git -C /w log --oneline HEAD~9..HEAD"):
        assert read_command(text) is not None, text


def test_the_read_raw_bounds_of_the_wide_run():
    """(ORCH-1579, the r2 pass) The reader's two own bounds, each asserted
    alone: a quote behind a bare run that holds ``~`` or ``^`` ends the word
    there — ``(None, the index of the quote)``; and a bare run of theirs is
    a word exactly when it is a bare HEAD-form word — ``(None, the end)``
    for anything else. Each bound is seen by its own assertion: the break
    that frees the quote behind the wide run and the break that frees the
    unruled wide run are two breaks, each loud here. Beside the four chosen
    cases the two bounds are walked as a class under one rule (the r2 second
    pass): every bare near-miss word of the class walk that holds a wide
    character — itself, followed by a bare ``x``, and followed by a
    single- and a double-quoted one — is a word exactly when the whole
    subject fullmatches :data:`_REV_WORD_RE`; the weaker twin of each break
    (a single quote past the wide run, an end bound that takes a prefix)
    is loud here too. The near-miss words hold the refusing half of that
    rule alone — none of their subjects is a HEAD form; the accepting half
    is walked over the ruled HEAD forms that hold a wide character
    (co-final-product-342-r2-C2-1): each is read whole, ``(the word, its
    length)``, each of its three followed forms is refused, and both halves
    are counted — an end bound that refuses a ruled range is loud here."""
    from tests.hooks.test_release_notes_method_reads import CLASS_OPERANDS
    from vsdd.rules.auto_allow import _BARE, _REV_WORD_RE, _read_raw

    assert _read_raw('a~="b"', 0) == (None, 3)    # the quote ends the word
    assert _read_raw('~="x"', 0) == (None, 2)     # its fellow, the same bound
    assert _read_raw("a~b", 0) == (None, 3)       # no HEAD form, no word
    assert _read_raw("HEAD~1^2~0", 0) == ("HEAD~1^2~0", 10)

    # one rule for the whole class: the wide run ends at any quote, and it
    # is a word exactly when the whole run is a bare HEAD-form word
    bare = set(_BARE) | {"~", "^"}
    words = [word for word, _log_wanted, _diff_wanted in CLASS_OPERANDS
             if ("~" in word or "^" in word) and set(word) <= bare]
    assert words, "the class walk of the two bounds is not empty"
    # the accepting half (co-final-product-342-r2-C2-1): no near-miss word
    # fullmatches, so the ruled HEAD forms that hold a wide character join
    # the walk — each read whole, each of its followed forms refused
    ruled = ("HEAD~9", "HEAD~0", "HEAD~7^2", "HEAD~7^2~0", "HEAD~7^2~1^2",
             "HEAD~7^2~1^2~0", "HEAD~9..HEAD", "HEAD~5..HEAD~2",
             "HEAD~7^2~1..HEAD~7^2~0", "HEAD~9..HEAD~7^2~1^2~0")
    refused = accepted = 0
    for word in words + list(ruled):
        for subject in (word, word + "x", word + "'x'", word + '"x"'):
            read = _read_raw(subject, 0)
            if _REV_WORD_RE.fullmatch(subject) is None:
                assert read[0] is None, subject
                refused += 1
            else:
                assert read == (subject, len(subject)), subject
                accepted += 1
    assert refused == 4 * len(words) + 3 * len(ruled), "the refusing half"
    assert accepted == len(ruled), "the accepting half: each ruled form"


def test_the_wide_word_stands_in_an_operand_only():
    """(ORCH-1579's second pass, part 3) A wide word is an operand of the
    subcommand, before ``--``: never the ``-C`` folder, never the value of a
    valued option, never a path after the ``--`` — each of those asked on the
    base a5bc8c05 and asks still, while the operand forms beside them keep
    their permit."""
    from vsdd.rules.auto_allow import read_command

    for text in (
        "git -C /w log --oneline -- HEAD~1",   # a pathspec after `--`
        "git -C /w log --oneline -- ~=\"x\"",
        "git -C HEAD~1 log --oneline",         # the -C folder
        "git -C /w log -n HEAD~1",             # the value of the valued `-n`
    ):
        assert read_command(text) is None, text
    for text in ("git -C /w log --oneline HEAD~1 -5",
                 "git -C /w diff --stat HEAD~5..HEAD~2^2",
                 "git -C /w log --oneline HEAD~9..HEAD"):
        assert read_command(text) is not None, text


def test_head_word_shapes_are_exactly_the_ruled_ones():
    """An operand that only begins like a HEAD form stays outside: no
    `@{}`, no `:<path>`, no `^{tree}`, no second end that is no HEAD form,
    no climbing hop the ruling does not name — the hop grammar is bounded,
    `HEAD~<a>^2~<b>^2~<c>` its deepest form, and a fourth hop or a hop-run
    `^2~<n>` repeated past it asks."""
    from vsdd.rules.auto_allow import _decode

    for word in ("HEAD~1..other-branch", "HEAD@{1}", "HEAD^{tree}",
                 "HEAD~1^2^2", "HEAD^2",
                 # the deeper hops of the bound (the second pass, part 2):
                 # one hop-run too many on each
                 "HEAD~1^2~1^2~1^2~1", "HEAD~1^2~1^2~1^2",
                 "HEAD~1^2~1^2~1^2~1^2~1^2~1",
                 "HEAD~2^2~0..HEAD~1^2~1^2~1^2~1",
                 # the near misses the r2 pass walks as a class: a base word
                 # that is no HEAD, a walk with no number, a hop that names
                 # any parent, a range with three dots
                 "ORIG_HEAD~1", "HEAD~", "HEAD~1^3", "HEAD~1...HEAD~2"):
        assert _decode(word, rev_words=True) is None, word
    for word in ("HEAD", "HEAD~9", "HEAD~0", "HEAD~7^2", "HEAD~7^2~0",
                 "HEAD~7^2~1^2", "HEAD~7^2~1^2~0", "HEAD~9..HEAD",
                 "HEAD~5..HEAD~2", "HEAD~7^2~1..HEAD~7^2~0",
                 "HEAD~9..HEAD~7^2~1^2~0"):
        assert _decode(word, rev_words=True) == word, word
    # without the wide reading even a ruled shape stays outside: the strict
    # decode of the base is what every other call still sees
    assert _decode("HEAD~9..HEAD") is None
    # a quoted literal never needed the wide reading and keeps its own
    for word in ("'HEAD~1;rm'", "'HEAD^{tree}'", "'HEAD~$(x)'"):
        assert _decode(word) is not None, word


def test_log_row_takes_the_ruled_flags():
    """`--decorate` and `--first-parent` pass as the row's plain flags, and
    the count `--skip=<n>` passes digits alone (the sentence of 11:20)."""
    from vsdd.rules.auto_allow import GIT, _words

    split = _words(("--oneline", "--decorate", "--first-parent", "-50"),
                   GIT["log"])
    assert split is not None
    assert split[0] == ()

    split = _words(("--format=%h %p%d %s", "--skip=50", "-50"), GIT["log"])
    assert split is not None
    assert split[0] == ()

    for word in ("--first-parent=1", "--decorate-refs=refs/tags/x",
                 "--skip=x", "--skip=1;rm", "--skip=$(x)",
                 "--decorate=short"):
        assert _words((word,), GIT["log"]) is None, word
    # the count is ASCII digits alone (the r2 pass, co-final-product-342-C2-1):
    # a digit that is not ASCII is no value of the count — the Arabic-Indic
    # three, the Thai three and the fullwidth five ask — while the ASCII
    # spellings pass as before
    for word in ("--skip=٣", "--skip=๓", "--skip=５"):
        assert _words((word,), GIT["log"]) is None, word
    for word in ("--skip=5", "--skip=007"):
        assert _words((word,), GIT["log"]) is not None, word
    # the count is `log`'s: the row `diff` gains operands only
    assert _words(("--skip=50", "--stat"), GIT["diff"]) is None


def test_every_ruled_shape_words_through_log():
    """Each named operand shape passes the row `log`'s word walk as a
    plain operand, beside the options of the row."""
    from vsdd.rules.auto_allow import GIT, _words

    for word in ("HEAD", "HEAD~9", "HEAD~7^2", "HEAD~7^2~0",
                 "HEAD~7^2~1^2", "HEAD~7^2~1^2~0",
                 "HEAD~9..HEAD", "HEAD~9..HEAD~5", "HEAD~5..HEAD~2^2",
                 "HEAD~7^2~1..HEAD~7^2~0", "HEAD~9..HEAD~7^2~1^2"):
        split = _words(("--oneline", "--decorate", "--first-parent", word),
                       GIT["log"])
        assert split is not None, word
        assert split[0] == (word,), word
    # the exclusions of the bound are held at the reader (_decode) and at the
    # hook (the bound test of the hooks file): the word walk sees decoded
    # words only, and every word that reaches it is already of the table.


def test_no_other_row_of_the_table_moves():
    """Nothing beside the two rows' widening: the reads row takes the plain
    `--short` as it did, and the `diff` row's flags stand unchanged (the
    widening's operands ride in through the reader, not the row)."""
    from vsdd.rules.auto_allow import GIT, _words

    split = _words(("--short",), GIT["status"])
    assert split is not None
    # `--first-parent` is `log`'s flag alone (the r2 pass walks the class):
    # the row `status` never took it
    assert _words(("--first-parent",), GIT["status"]) is None
    split = _words(("--stat", "-U5"), GIT["diff"])
    assert split is not None and split[0] == ()
    # a flag the row never had still asks
    assert _words(("--name-only", "--decorate"), GIT["diff"]) is None
