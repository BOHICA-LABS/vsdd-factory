"""The three wave-prompt bullets of ORCH-655 part (B), words only.

A real wave of the greenfield proof met thirty permission prompts; nineteen
of the thirty were typed minutes after the agent had read the permitted way
in its method. This round lays three short bullets into the shared block the
build stamps into every agent's definition but the clerk's (the one source:
``workflow-lib/agent-shared.md``, the page
``rewrite/spec/topics/agent-shared-block.md``, the stamp: ``tools/build.py``);
this module is the one home of the three bullets as constants, byte for byte,
and holds them where they are laid:

(a) each agent of a wave is told: the three stand once each, in order, next
    to each other, in the stamping source between the hook line and the
    ``vsdd`` line, and inside the stamped markers of every agent file but
    ``clerk.md`` (whose three-line block is its own); ``clerk.md`` and
    ``workflow-lib/agent-shared-clerk.md`` carry none;
(b) each topic is said: the look (``Read``, ``Glob``, ``Grep``), the one
    command (the plugin's tool alone, one git verb a call, a project command
    exactly as the configuration prints it), the move (``mv``, ``cp``,
    ``rm``, the right name, the method's git sentence);
(c) the words name only tools that exist: every file-tool name the shipped
    first bullet makes from the constant's frame stands in the ``tools:``
    line of each of the three builders; ``Read`` stands in every carrier's;
    a carrier without ``Glob`` or ``Grep`` (``holdout-evaluator`` at the
    round's cut, 34a3afae, 2026-12-05) is why the first bullet holds
    ``where you have them``;
(d) the words are tied to the approval rule's rows (re-measured on the mark
    of fix-wave-read-permits, 2026-12-06, through
    ``vsdd.rules.auto_allow.read_command``: 2, 2, one call with ``drop``,
    None — on the base 34a3afae it was None, 2, None, None): no program the
    third bullet forbids is a key of ``auto_allow.READ``; ``;`` is now a
    joiner of the rule's grammar and the one redirect ``2>/dev/null`` a
    token of its call, while a redirect into a file is outside it; the git
    sentence names ``rm`` and ``mv`` and every committing method carries
    it; no backticked span begins with ``git`` and only ``vsdd`` begins
    with ``vsdd``;
(e) each bullet is one line of at most 400 characters;
(f) the table of breaks is data: each row's ``old`` stands exactly once in
    its file, as ``test_builder_sentence.TestTheBreaksTable`` holds its own.

The cells the bullets teach are held against the real rule by the hook test
``tests/hooks/test_wave_prompt_words_permits.py`` (measured on the same
commit through the shipped launcher by the fork's probe; every way the words
name is permitted today, every form they forbid gets none).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from tests.lint.test_builder_sentence import builders, shipped_methods
from tests.lint.test_method_command_spelling import GIT_SENTENCE
from vsdd.rules import auto_allow

#: The tree's own root — the folder that holds tests/, plugins/ and tools/ —
#: as the staging lint asks (ORCH-452).
NEXT = Path(__file__).resolve().parents[2]
SOURCE = NEXT / "workflow-lib" / "agent-shared.md"
AGENTS = NEXT / "plugins" / "vsdd-factory" / "agents"
CLERK_SOURCE = NEXT / "workflow-lib" / "agent-shared-clerk.md"
BREAKS = Path(__file__).resolve().parent / "fix_wave_prompt_words_breaks.json"

#: The three bullets, byte for byte as the round lays them: this constant is
#: their one home. The first sits after the hook line of the shared block's
#: ``## Ground rules``, the last before the ``vsdd`` line.
LOOK = (
    "- Look at files with your file tools, not through the shell, unless your "
    "method names the command: Read a file you know; find files with Glob and "
    "search them with Grep, where you have them. The plugin's folder stands "
    "outside the project: read there only what your task or your method names."
)
ONE_COMMAND = (
    "- A Bash call is one command, typed as your method spells it: `vsdd` alone as "
    "the whole command, no pipe; one git verb a call; a project command exactly "
    "as the configuration prints it, never another runner, never that line "
    "altered. Join nothing with `;`, redirect nothing to a file your method does "
    "not name, and nothing to `/dev/null`. What the approval rule cannot read "
    "meets the ordinary prompt."
)
MOVE = (
    "- Do not move, copy or remove a file with `mv`, `cp` or `rm`. Write a file "
    "under its right name the first time; where one must still be renamed or "
    "removed, do it only as your method's git sentence spells it."
)

#: In order, one line each, no blank line between them.
BULLETS = (LOOK, ONE_COMMAND, MOVE)

#: The two lines the bullets sit between in the source and in every stamp.
HOOKS_LINE = (
    "- If a hook blocks a tool call, read its reason and follow it. "
    "Do not reach the same effect another way."
)
VSDD_LINE_PREFIX = "- `vsdd` is called by its bare name."

#: The stable heads of the first, the second and the third bullet: an anchor
#: that survives every break of the table that changes the bullet's tail.
LOOK_PREFIX = "- Look at files with your file tools"
ONE_COMMAND_PREFIX = "- A Bash call is one command"
MOVE_PREFIX = "- Do not move, copy or remove a file with"

#: The stamped markers of an agent file (tools/build.py).
STAMP_OPEN = "<!-- >>> stamped:shared -->"
STAMP_CLOSE = "<!-- <<< stamped:shared -->"

#: The agents a wave's story work is given to; all three typed the thirty
#: refused calls of the real wave (ORCH-655's reading).
BUILDERS = ("test-writer", "implementer", "devops")


def _source_lines() -> list[str]:
    return SOURCE.read_text(encoding="utf-8").splitlines()


def _shipped_line(prefix: str) -> str | None:
    """The source's bullet line with this stable head, or ``None`` where the
    source carries none (the breaks that take a bullet out)."""
    for line in _source_lines():
        if line.startswith(prefix):
            return line
    return None


def _shipped_look() -> str | None:
    return _shipped_line(LOOK_PREFIX)


def _shipped_one_command() -> str | None:
    return _shipped_line(ONE_COMMAND_PREFIX)


def _shipped_move() -> str | None:
    return _shipped_line(MOVE_PREFIX)


def _stamped_inner(text: str) -> str:
    start = text.index(STAMP_OPEN) + len(STAMP_OPEN)
    end = text.index(STAMP_CLOSE)
    return text[start:end]


def _carrier_texts() -> dict[str, str]:
    """Every agent file but the clerk's, name stem to text: the folders the
    walk reads, never a pinned count."""
    return {
        path.stem: path.read_text(encoding="utf-8")
        for path in sorted(AGENTS.glob("*.md"))
        if path.stem != "clerk"
    }


def _tools_of(path: Path) -> set[str]:
    """The agent's declared tools, read with the shipped frontmatter reader
    (the reader tests/lint/test_agents_support_files.py uses), never a split
    of the raw line."""
    import vsdd.frontmatter as fm

    parsed = fm.parse(path.read_text(encoding="utf-8"))
    return {name.strip() for name in parsed["tools"].split(",")}


def _look_tools() -> list[str]:
    """The file-tool names the shipped first bullet makes from the constant's
    frame: where the constant says ``Read``, ``Glob`` or ``Grep``, the
    shipped bullet's word at the same place. A source without the bullet
    falls back to the constant — the breaks that take the bullet out are
    held by case (a), not here."""
    line = _shipped_look() or LOOK
    tools = []
    for frame_word, shipped_word in zip(LOOK.split(), line.split()):
        frame = frame_word.strip(",.;:")
        if frame in ("Read", "Glob", "Grep"):
            tools.append(shipped_word.strip(",.;:"))
    return tools


# --- (a) each agent of a wave is told ----------------------------------------


def test_the_three_bullets_stand_in_the_stamping_source():
    """Once each, in order, next to each other, between the hook line and the
    ``vsdd`` line of ``workflow-lib/agent-shared.md``."""
    lines = _source_lines()
    anchor = lines.index(HOOKS_LINE)
    assert lines[anchor + 1:anchor + 4] == list(BULLETS), (
        "the three bullets do not stand between the hook line and the vsdd line")
    after = lines[anchor + 4]
    assert after.startswith(VSDD_LINE_PREFIX), after


def test_every_agent_but_the_clerk_carries_the_three_bullets():
    """Inside the stamped markers of every agent file but ``clerk.md`` the
    three stand exactly once each, next to each other, in order."""
    for stem, text in _carrier_texts().items():
        inner = _stamped_inner(text)
        inner_lines = inner.splitlines()
        for bullet in BULLETS:
            assert text.count(bullet) == 1, (stem, bullet)
        first = inner_lines.index(LOOK)
        assert inner_lines[first + 1:first + 3] == list(BULLETS)[1:], stem


def test_the_clerk_carries_none():
    """The clerk runs the one command it is given: neither its agent file nor
    its own three-line block carries a bullet."""
    clerk = (AGENTS / "clerk.md").read_text(encoding="utf-8")
    own = CLERK_SOURCE.read_text(encoding="utf-8")
    for text in (clerk, own):
        for bullet in BULLETS:
            assert bullet not in text, bullet


def test_the_walk_holds_the_three_builders():
    """The walk reads the folder; the three builders of the real wave are in
    it, so the bullets reach the agents that typed the thirty."""
    stems = set(_carrier_texts())
    for name in BUILDERS:
        assert name in stems, stems


# --- (b) each topic is said ----------------------------------------------------


def test_each_topic_is_said():
    """The first bullet is the look, the second the one command, the third
    the move: the words each topic needs stand in its bullet."""
    assert "Read" in LOOK and "Glob" in LOOK and "Grep" in LOOK
    assert "not through the shell" in LOOK
    assert "The plugin's folder stands outside the project" in LOOK
    assert "`vsdd` alone as the whole command" in ONE_COMMAND
    assert "one git verb a call" in ONE_COMMAND
    assert "exactly as the configuration prints it" in ONE_COMMAND
    assert "`mv`" in MOVE and "`cp`" in MOVE and "`rm`" in MOVE
    assert "under its right name" in MOVE
    assert "your method's git sentence" in MOVE


def test_the_methods_ordered_forms_are_left_standing():
    """The forms two carriers' own methods order are left standing by the
    letter: ``ingest-broad.md`` lists the codebase with ``git ls-files``
    (steps 1 and 4), so the first bullet yields where the method names the
    command; ``demo.md`` step 2 has a script's output written to a file
    (``AC-<k>.txt``), so the second bullet yields where the method names the
    file (the finding fix-wave-prompt-words-C1-1, 2026-12-05). Take a
    qualifier out of the source or the constants and this goes red."""
    methods = AGENTS.parent / "methods"
    ingest = (methods / "ingest-broad.md").read_text(encoding="utf-8")
    demo = (methods / "demo.md").read_text(encoding="utf-8")
    assert "List the codebase's files with `git ls-files` in the codebase" in ingest
    assert "`git -C <codebase path> ls-files | wc -l` counts the tracked files" \
        in ingest
    assert "output captured in the temporary directory" in demo
    assert "write that output, unchanged, as `AC-<k>.txt`" in demo
    for text in (LOOK, _shipped_look() or LOOK):
        assert "unless your method names the command" in text, text
    for text in (ONE_COMMAND, _shipped_one_command() or ONE_COMMAND):
        assert "redirect nothing to a file your method does not name" in text, text


# --- (c) the words name only tools that exist ---------------------------------


def test_the_named_tools_exist_for_the_builders():
    """Every file-tool name the shipped first bullet makes stands in the
    ``tools:`` line of each of the three builders; ``Read`` stands in every
    carrier's; a carrier without ``Glob`` or ``Grep`` is why the bullet holds
    ``where you have them`` — take the words out and this goes red."""
    builders_tools = {stem: _tools_of(AGENTS / f"{stem}.md") for stem in BUILDERS}
    for tool in _look_tools():
        for stem, tools in builders_tools.items():
            assert tool in tools, (tool, stem)
    carriers = {stem: _tools_of(AGENTS / f"{stem}.md") for stem in _carrier_texts()}
    for stem, tools in carriers.items():
        assert "Read" in tools, (stem, tools)
    without = [stem for stem, tools in carriers.items()
               if "Glob" not in tools or "Grep" not in tools]
    if without:
        shipped = _shipped_look()
        assert "where you have them" in (shipped if shipped else LOOK), without


# --- (d) tied to the rule's rows ------------------------------------------------


def test_the_forbidden_move_programs_have_no_read_row():
    """None of `mv`, `cp`, `rm` — the programs the third bullet forbids — is
    a key of ``auto_allow.READ``: a rule that later reads a plain `mv` turns
    this red and the bullet is read again."""
    for word in ("mv", "cp", "rm"):
        assert word in MOVE, word
        assert word not in auto_allow.READ, word


def test_the_joiner_and_the_redirects_are_outside_the_grammar():
    """`;` is a joiner of the rule's grammar (two git calls joined by `;` are
    two calls, as joined by `&&`), the one redirect `2>/dev/null` is a token
    of its call, and a redirect into a file is outside the grammar:
    re-measured on the mark of fix-wave-read-permits, 2026-12-06 — 2, 2,
    one call with ``drop``, None (the base 34a3afae measured None, 2, None,
    None). Take `;` out of ``_tokenise`` and this goes red."""
    two_calls = "git -C /a status --short && git -C /a log -1 --format=%H"
    joined = auto_allow.read_command(
        "git -C /a status --short; git -C /a log -1 --format=%H")
    assert joined is not None and len(joined) == 2, joined
    assert joined[1].joiner == ";", joined
    assert len(auto_allow.read_command(two_calls)) == 2
    dropped = auto_allow.read_command("ls /a 2>/dev/null")
    assert dropped is not None and len(dropped) == 1, dropped
    assert dropped[0].drop, dropped
    assert auto_allow.read_command("ls /a > /a/listing.txt") is None


def test_the_git_sentence_names_the_moves_and_is_carried():
    """The sentence the third bullet sends to exists and names both verbs:
    `rm` and `mv` in backticks in ``GIT_SENTENCE``, and the sentence in every
    committing method — true on the base and on a tree that holds
    fix-git-write-rows, never a comparison with the sentence's bytes."""
    assert "`rm`" in GIT_SENTENCE and "`mv`" in GIT_SENTENCE
    for name, text in builders(shipped_methods()).items():
        assert GIT_SENTENCE in text, name


def test_no_span_begins_with_git_and_vsdd_stands_alone():
    """No backticked span of the three begins with `git`, and the only span
    that begins with `vsdd` is `vsdd` itself — the walker
    tests/lint/test_agents_support_files.py::TestCommands reads such a span
    as a concrete call. The shipped first and third bullets are read beside
    the constants, so a break of the source is caught too."""
    bullets = list(BULLETS)
    for shipped in (_shipped_look(), _shipped_move()):
        if shipped:
            bullets.append(shipped)
    for bullet in bullets:
        for span in re.findall(r"`([^`]+)`", bullet):
            assert not span.strip().lower().startswith("git"), span
            if span.lower().startswith("vsdd"):
                assert span == "vsdd", span


# --- (e) one line, at most 400 characters -------------------------------------


def test_each_bullet_is_one_line_of_at_most_400_characters():
    """The spec lint refuses a line of a page over 400 characters: each
    bullet is one line within it."""
    for bullet in BULLETS:
        assert "\n" not in bullet
        assert 0 < len(bullet) <= 400, len(bullet)


# --- (f) the table is data ------------------------------------------------------


class TestTheBreaksTable:
    """Each row's ``old`` stands exactly once in its file, so the breaks tool
    can apply it, and each row names its proof."""

    def test_each_old_stands_exactly_once(self):
        rows = json.loads(BREAKS.read_text(encoding="utf-8"))
        assert len(rows) >= 5
        for row in rows:
            text = (NEXT / row["file"].removeprefix("next/")).read_text(
                encoding="utf-8")
            assert text.count(row["old"]) == 1, row["id"]

    def test_each_row_names_a_proof(self):
        rows = json.loads(BREAKS.read_text(encoding="utf-8"))
        for row in rows:
            assert row["tests"], row["id"]
            assert row["why"], row["id"]
