"""ORCH-545 (fix-finding-outside-scope): three method sentences that say the
road a finding takes when its fix is a file the story's builder may not write.

In rehearse-v-green-1 the review of a scaffold chore (builder devops) raised a
README finding; the fix step was refused the README by the write hook
("Documentation is written by the technical-writer"), answered `blocked`, and
the story -- and the leg -- ended blocked, though the design has the road: a
fixer disputes a fix that is another role's (twenty-one artifact methods carry
"A fix that is another role's file is `disputed`, naming the role."); a
finding beyond the story's reach is returned to the parent in `deferred`
(rewrite/spec/workflows/story.md); and a wave finding becomes a fix story of
the kind its owner builds (py/vsdd/delivery/newfix.py::kind_of through the
shipped [[story-kind]] rows). Nothing sent a finding down it. The round adds
one line to each of three methods, so the words the agents read say the road:

- methods/fix-findings.md step 1: a fix the write hook refuses is another
  role's, `disputed`, never a stop;
- methods/review-story-diff.md step 3: such a finding is reported with
  `scope` `integration`, `owner` the agent that writes the class, its
  coverage item `not_checkable` for both branches of the task's words:
  where the task names the story's builder and, in a parenthesis, what it
  may write, that sentence routes every finding and the line adds no
  classes of its own; where the task leaves the owner to this method (`as
  your method directs`) or names none, the step holds over step 5
  (co-final-product-163-r2);
- methods/review-wave.md step 3: a deferred finding keeps the `owner` it came
  with, so the wave's fix story is of the kind that owner builds. The wave's
  adversary is given the deferred finding's key alone (workflows/wave.js maps
  every deferred finding to its key before the task is built), so the round's
  second pass words step 3 to work the owner out of the key's file:
  documentation (a file of the project's docs globs, a README among them) is
  the `technical-writer`'s, a test the `test-writer`'s, step 5's for any
  other.

The lint holds each sentence's load-bearing words on its line, holds the
kinds and owners the sentences name against the shipped [[story-kind]] rows
of py/vsdd/policy/artifacts.toml (read, never retyped), and holds the frames
the second pass relaxed (C1-2): the three files keep 35, 42 and 32 lines, and
the lines the round guards -- fix-findings.md's first Do-not bullet and
review-story-diff.md's step 5 -- are byte for byte the base's, by the sha256
of the line's own bytes, without its newline. The neighbouring lines of these
files are other units' to change (fix-git-write-rows: fix-findings.md line 7;
team-mint: review-story-diff.md line 17), so no whole-file pin stands here;
the first pass pinned each whole file with its changed line taken out, and
those pins would turn red under the neighbours' landings with no defect
behind them. The pins were computed on the round's base
3e88d490f41e8b747c6609a9a28ab0819464ae8b, 2026-12-05; `git show` is not
available in a shipped tree, so the pin is data here, and only a change to a
guarded line can move one. Since co-final-product-224 line 14 of
review-story-diff.md is held as well, outside its owner-less branch, by
OUTSIDE_SECOND_PIN beside LINE_PINS (computed on the shipped line): the
step's guards are asked first, each for its own break, and that pin last,
for what none of them names.

Red first: the first pass wrote the fixer, story-diff and wave tests red on
the base (3e88d490f41e8b747c6609a9a28ab0819464ae8b), before the change. The
second pass adds two reds of its own: with the round-1 wave line put back the
wave test fails (a row of fix_finding_outside_scope_breaks.json holds it),
and while the kind words are typed out instead of read from the table the
added-table case below fails (a row of the table holds it since
co-final-product-224-C2-1: the case passes only by the holder's own error).
"""

from __future__ import annotations

import hashlib
import re
import sys

import pytest

from tests.tree import ROOT
from vsdd import policy

PLUGIN = ROOT / "plugins" / "vsdd-factory"
METHODS = PLUGIN / "methods"

#: The three files and the one line of each this round changes: the step that
#: begins "1. Per blocking finding:", the step that begins "3. Look for unmet
#: clauses", and the step that begins "3. Per deferred finding:".
CHANGED_LINE = {
    "fix-findings.md": 10,
    "review-story-diff.md": 14,
    "review-wave.md": 12,
}

#: The frames the round measured on its base: each file keeps its line count.
FRAME_LINES = {
    "fix-findings.md": 35,
    "review-story-diff.md": 42,
    "review-wave.md": 32,
}

#: The lines the round guards stand byte for byte (computed on the base
#: 3e88d490): fix-findings.md's first Do-not bullet, which the landed row
#: co1-ff-dobullet of tests/unit/co_methods_breaks.json quotes, and step 5 of
#: the story diff's review, whose `scope` and `owner` the round's line 14
#: bounds. Every other line is this round's or another unit's to change, so
#: no other whole line is pinned; line 14 itself is held outside its
#: owner-less branch by OUTSIDE_SECOND_PIN below (co-final-product-224).
LINE_PINS = {
    ("fix-findings.md", 23): "7b5c2d8a19f4de6b852bb5ca5cb3b29d698d0e147090ea570f80601ae423b971",
    ("review-story-diff.md", 16): "007640e645bd78fe8f14259fd10954497979063971d859568ae41327a54b4046",
}

#: The sha256 of the text outside the second branch of line 14 of
#: review-story-diff.md -- everything of the line but the owner-less branch's
#: own words (from "where the task leaves the owner" to the next ';'): the
#: `outside_second` span of _story_diff_step_three_holds. Computed on the
#: shipped line 14, 2026-12-07 (co-final-product-224-C1-1), the line both
#: confirmers read against the review task of all seventeen cells. The line's
#: own routing lives in that branch alone, so any other change of it -- a
#: second answer beside the first branch or in the tail, a narrowed
#: consequence -- turns this red and is read against the seventeen cells
#: before the pin moves.
OUTSIDE_SECOND_PIN = "76cd565df47990ec814d3c6a20d871e5765ac866b57d8658629a39c02c56e334"

#: The design's own dispute sentence, carried by twenty-one artifact methods
#: (measured on the base 3e88d490; a later method may add itself, so at least
#: twenty): the fixer's method must speak of another role in its own words.
DISPUTE_SENTENCE = "A fix that is another role's file is `disputed`, naming the role."


def _text(name: str) -> str:
    return (METHODS / name).read_text(encoding="utf-8")


def _changed_line(name: str) -> str:
    lines = _text(name).split("\n")
    return lines[CHANGED_LINE[name] - 1]


def _kind_words(rows) -> set:
    """The table's kind ids, read from the rows, never retyped: the sentences
    must carry no second definition of the table's ids, so a kind added to
    the table, or a row renamed, moves this set and not a typed-out list."""
    words = {row["id"] for row in rows}
    assert words, rows
    return words


def test_fixer_step_disputes_a_file_the_write_hook_refuses():
    """Step 1 of the fixer's method says that a fix needing a file the write
    hook refuses is another role's: the finding is `disputed`, with the hook's
    line and the role it names in `note`; the refusal is final, what is yours
    is still fixed, and the dispute is never a stop -- `blocked`, kind
    `environment`, stays for an input or a tool a person supplies."""
    line = _changed_line("fix-findings.md")
    # The base dispute clause stands on the line, and the line now speaks of
    # another role (the control's second half: the twenty-one methods carry
    # the design's sentence; the fixer's method says it in its own words).
    assert "or dispute it, with evidence in `note`." in line, line
    assert "another role" in line, line
    # The refusal's source, the verdict, the evidence, the finality.
    assert "write hook" in line, line
    assert "`disputed`" in line, line
    assert "`note`" in line, line
    assert "final" in line, line
    # What is yours is still fixed; the dispute is no stop and asks nobody.
    assert "fix what is yours" in line, line
    assert "never a stop" in line, line
    # The blocked kind keeps its meaning: an input or a tool a person supplies.
    assert "`blocked`" in line, line
    assert "`environment`" in line, line
    assert "person" in line, line


def _story_diff_step_three_holds(load) -> None:
    """The assertions of the story diff's step 3, against one policy loader,
    so the added-table case can show the break with a patched loader (a break
    row can change one file only)."""
    line = _changed_line("review-story-diff.md")
    assert "`integration`" in line, line
    assert "`technical-writer`" in line, line
    assert "`test-writer`" in line, line
    assert "`not_checkable`" in line, line
    assert "still reported, never dropped" in line, line
    # Old pin, "whatever the task names": the step once held over the task's
    # routing for every kind. New pin:
    # where the task names the story's builder and, in a parenthesis, what it may write, it routes
    # every finding, and the line adds no classes of its own (co-final-product-163-r2).
    assert "this step adds no classes of its own" in line, line
    # Held over step 5 for such a finding only: the fixable stays `unit`.
    assert "holds over step 5" in line, line
    assert "`unit`" in line, line
    # Old pin, "has no tests stage": the line sent such a test to the wave.
    # New pin: a test where a tests stage exists is the story's own.
    assert "a test in a story whose kind has a tests stage is the story's own" in line, line
    # The wave takes it, as a fix story of the kind the owner builds.
    assert "hands" in line and "wave" in line, line
    assert "of the kind that owner builds" in line, line
    # The line's shape as well as its words (the independent check of the
    # round, ORCH-609): the two conditions stand once each, the first before
    # the second, and the clause that carries the first names no routing of
    # its own -- no second answer can stand beside the task's owner sentence.
    first = "where the task names the story's builder and, in a parenthesis, what it may write"
    second = "where the task leaves the owner to this method (`as your method directs`) or names none"
    assert line.count(first) == 1, line
    assert line.count(second) == 1, line
    first_at, second_at = line.index(first), line.index(second)
    assert first_at < second_at, line
    # co-final-product-163-r2-C1-1: the item's state governs both branches --
    # `not_checkable` stands before the first condition, not inside one.
    assert line.index("`not_checkable`") < first_at, line
    # From the first condition to the next ';' the line adds no classes of its
    # own: no backticked agent, no `integration`, neither 'test' nor
    # 'documentation' (the old example stood there and gave a second answer).
    middle = line[first_at:line.index(";", first_at)]
    assert "`" not in middle, middle
    assert "integration" not in middle, middle
    assert "test" not in middle, middle
    assert "documentation" not in middle, middle
    # co-final-product-163-r2-C1-2: the second condition names its case by
    # what the task of a kind with a red gate says ("as your method
    # directs"), so a task that defers to this method names no owner.
    assert "as your method directs" in line[second_at:line.index(";", second_at)], line
    # 'holds over step 5' stands once, after the second condition: the
    # story's own findings are step 5's shape, the task-routed ones are not
    # held over the task.
    assert line.count("holds over step 5") == 1, line
    assert line.index("holds over step 5") > second_at, line
    # The old pins are absences now: 'whatever the task names' and 'has no
    # tests stage' must not return -- either restores the old example's
    # second answer beside the task's owner sentence (ORCH-609's breaks B7
    # and B8, and the ruled row that puts the old example back).
    assert "whatever the task names" not in line, line
    assert "has no tests stage" not in line, line
    # co-final-product-163-r2-C2-1: the rule behind the examples, not the
    # examples. Both branches are read as spans under one rule: the first
    # branch is the text from the first condition to the next ';' (the window
    # `middle` above), the second branch the text from the second condition
    # to the next ';'.
    second_branch = line[second_at:line.index(";", second_at)]
    outside_second = line[:second_at] + line[line.index(";", second_at):]
    first_branch = middle
    # (i) The routing the line itself adds lives in the owner-less branch
    # alone: outside the second branch the line names no agent id of the
    # shipped walls rows, with or without backticks, and no `integration` --
    # a class list beside the first branch is a second answer beside the
    # task's owner sentence. The ids are read from the walls table's
    # 'vsdd-factory:<name>' keys, never retyped.
    ids = sorted(
        key.split(":", 1)[1]
        for key in load("walls")
        if key.startswith("vsdd-factory:")
    )
    assert ids, "the walls table holds no vsdd-factory agent rows"
    for agent in ids:
        assert agent not in outside_second, (agent, outside_second)
    assert "integration" not in outside_second, outside_second
    # (ii) The first branch routes every finding and adds no classes, once each.
    assert first_branch.count("that sentence routes every finding") == 1, first_branch
    assert first_branch.count("this step adds no classes of its own") == 1, first_branch
    # (iii) The hold over step 5 is bounded to such a finding, inside the
    # second branch.
    assert second_branch.count("for such a finding this step holds over step 5") == 1, second_branch

    # The kinds and owners the sentence names are held against the shipped
    # [[story-kind]] rows, read, never retyped.
    rows = load("artifacts")["story-kind"]
    by_id = {row["id"]: row for row in rows}
    # `docs` is the row whose implement agent writes documentation; it builds
    # no tests, so a README finding of a docs criterion is the shape the
    # sentence answers.
    assert by_id["docs"]["implement_agent"] == "technical-writer", by_id["docs"]
    assert by_id["docs"]["tests_agent"] == "", by_id["docs"]
    # The class exists and docs is of it: the kinds whose story has no tests
    # stage are the rows the sentence's test clause speaks of.
    no_tests = [row["id"] for row in rows if row["tests_agent"] == ""]
    assert no_tests, rows
    assert "docs" in no_tests, no_tests
    # The agent named for documentation on the line is the docs row's
    # implement agent -- kind_of (py/vsdd/delivery/newfix.py) answers with the
    # one row whose implement_agent is the owner, so a second row claiming
    # technical-writer, or another agent named here, breaks the road.
    writers = [row["id"] for row in rows if row["implement_agent"] == "technical-writer"]
    assert writers == ["docs"], writers
    named = re.search(r"`([a-z-]+)` for documentation", line)
    assert named, line
    assert named.group(1) == by_id["docs"]["implement_agent"], (named.group(1), by_id["docs"])
    # The agent named for a test is the tests agent of the `fix` row: the two
    # answers of kind_of that make a fix story are an owner the `fix` row
    # names (its tests agent or implement agent) and an owner that is the
    # implement agent of exactly one other row.
    fix_rows = [row for row in rows if row["id"] == "fix"]
    assert len(fix_rows) == 1, fix_rows
    named_test = re.search(r"`([a-z-]+)` for a test", line)
    assert named_test, line
    assert named_test.group(1) == fix_rows[0]["tests_agent"], (
        named_test.group(1), fix_rows[0])
    # The only kind word of the table the line backticks is `docs`: the words
    # are read from the rows, so a kind added to the table and named on the
    # line turns this red (no second list of the table's ids goes stale).
    spans = set(re.findall(r"`([^`]+)`", line))
    assert spans & _kind_words(rows) == {"docs"}, spans & _kind_words(rows)
    # co-final-product-224-C1-1: outside the owner-less branch the line is
    # held whole, by the sha256 of its bytes (OUTSIDE_SECOND_PIN beside
    # LINE_PINS, computed on the shipped line 14). The routing the line adds
    # can then change only inside that branch: a narrowed consequence in the
    # first branch, or a second answer in the text before or after it, moves
    # the pin. It is asked last (co-final-product-224-C2-1): every guard
    # above is reached first and fails for its own break, and the pin holds
    # what none of them names.
    digest = hashlib.sha256(outside_second.encode("utf-8")).hexdigest()
    assert digest == OUTSIDE_SECOND_PIN, (digest, outside_second)


def test_story_diff_step_three_hands_the_unwritable_to_the_wave():
    """Step 3 of the story diff's review sends a finding whose fix is a file
    the story's own stages do not write to the wave: reported, never dropped,
    the item it answers to `not_checkable` with that reason for both branches
    -- and it holds over step 5 for such a finding only, so what the stages
    can fix stays `unit`. Where the task names the story's builder and, in a
    parenthesis, what it may write, that sentence routes every finding and
    the line adds no classes of its own; where the task leaves the owner to
    this method (`as your method directs`) or names none, the step holds over
    step 5 and names the owner that writes the class."""
    _story_diff_step_three_holds(policy.load)


def test_a_kind_added_to_the_table_and_named_on_the_line_turns_the_lint_red(monkeypatch):
    """The break of the kind-word holder, shown with a patched loader: a row
    added to the [[story-kind]] table and a line 14 that names the new kind
    -- a second enumerated kind on the sentence's line -- turn the lint red,
    so no list of kinds beside the table's can go stale unnoticed. A break
    row can change one file only, so the row arrives through a patched
    policy.load and the naming through a patched reader of the line. Two
    worlds name the kind: beside the line's own `docs`, as the case was
    written, and inside the owner-less branch, the one place of the line
    that OUTSIDE_SECOND_PIN does not hold whole, where the holder is the
    only guard that can answer. In both the case passes only by the holder's
    own error (co-final-product-224-C2-1): any other guard's is a failure."""
    real_load = policy.load

    def with_guide_row(name):
        table = real_load(name)
        if name != "artifacts":
            return table
        # A row of its own agent, with no tests stage: nothing of it but the
        # id touches what the sentences name.
        patched = dict(table)
        patched["story-kind"] = list(table["story-kind"]) + [
            {"id": "guide", "tests_agent": "", "tests_method": "",
             "implement_agent": "guide-writer", "implement_method": "guides",
             "red_gate": False},
        ]
        return patched

    monkeypatch.setattr(policy, "load", with_guide_row)
    real_changed_line = _changed_line

    worlds = (
        ("a `docs` story", "a `docs` or `guide` story"),
        ("or names none, for such a finding",
         "or names none, as in a `guide` story, for such a finding"),
    )
    for old, new in worlds:
        def named_on_the_line(name, old=old, new=new):
            return real_changed_line(name).replace(old, new)

        monkeypatch.setattr(sys.modules[__name__], "_changed_line", named_on_the_line)
        assert "`guide`" in named_on_the_line("review-story-diff.md"), old
        with pytest.raises(AssertionError) as caught:
            _story_diff_step_three_holds(policy.load)
        # The holder's own message is the set of the table's kind words the
        # line backticks; no other guard of the step says it.
        said = str(caught.value).split("\n", 1)[0]
        assert said in ("{'docs', 'guide'}", "{'guide', 'docs'}"), (old, caught.value)


def test_wave_step_three_keeps_the_deferred_findings_owner():
    """Step 3 of the wave's review holds a deferred finding under its own key
    with the `owner` it came with -- step 5's default owner is for a finding
    of the wave's own -- so the fix story is of the kind that owner builds.
    The adversary is given the key alone (workflows/wave.js maps every
    deferred finding to its key before the task is built), so the line works
    the owner out of the key's file, and the two agents it names are held
    against the shipped [[story-kind]] rows, read, never retyped: kind_of
    (py/vsdd/delivery/newfix.py) answers an owner with the one row whose
    implement_agent or tests_agent it is, so these holders are what make the
    wave's fix story the kind that owner builds."""
    line = _changed_line("review-wave.md")
    # The deferred finding is held under its own key with the owner it came
    # with from the story's review.
    assert "keeps the `owner` it came with" in line, line
    assert "of the kind that owner builds" in line, line
    # The owner is worked out of what the adversary is given: the key alone.
    assert "key alone" in line, line
    assert "the key's file" in line, line
    # The two classes the derivation answers, named as step 3 of the story
    # diff's review names them.
    assert "`technical-writer` for documentation" in line, line
    assert "`test-writer` for a test" in line, line
    # Any other file falls through to step 5's shaping, whose default owner
    # is for a finding of the wave's own.
    assert "step 5's for any other" in line, line
    assert "your own" in line, line
    # The base clause stands on the line.
    assert "; gone, `checked` with a note." in line, line
    # The owners held against the shipped rows: `technical-writer` is the
    # implement agent of the `docs` row alone, `test-writer` the tests agent
    # of the `fix` row -- the two answers of kind_of that make a fix story of
    # the kind its owner builds.
    rows = policy.load("artifacts")["story-kind"]
    by_id = {row["id"]: row for row in rows}
    assert by_id["docs"]["implement_agent"] == "technical-writer", by_id["docs"]
    assert by_id["fix"]["tests_agent"] == "test-writer", by_id["fix"]
    writers = [row["id"] for row in rows if row["implement_agent"] == "technical-writer"]
    assert writers == ["docs"], rows


def test_the_frames_of_the_three_files_stand():
    """Each file keeps its base line count, and the lines the round guards --
    fix-findings.md's first Do-not bullet and review-story-diff.md's step 5
    -- are byte for byte the base's: the pins, computed on 3e88d490 (in the
    module docstring). The neighbouring lines of these files are other units'
    to change, so no whole-file pin stands here."""
    for name in FRAME_LINES:
        text = _text(name)
        assert text.endswith("\n"), name
        assert text.count("\n") == FRAME_LINES[name], (name, text.count("\n"))
        lines = text.split("\n")
        for (pin_name, number), digest in LINE_PINS.items():
            if pin_name == name:
                actual = hashlib.sha256(lines[number - 1].encode("utf-8")).hexdigest()
                assert actual == digest, (name, number)


def test_the_designs_dispute_sentence_stands_wide():
    """The control: the design's own sentence stands in at least twenty
    methods of the shipped plugin (measured twenty-one on the base; a later
    method may add itself, so at least twenty) -- and the fixer's method
    speaks of another role in its own words, held by the first test of this
    file, whether or not the two methods of a story's fix steps take the
    design's sentence in."""
    carrying = [p.name for p in sorted(METHODS.glob("*.md")) if DISPUTE_SENTENCE in p.read_text(encoding="utf-8")]
    assert len(carrying) >= 20, carrying
