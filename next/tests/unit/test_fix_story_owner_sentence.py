"""fix-story-owner-sentence: the owner sentence of the story's review task, and the
wave's handoff of a deferred finding's owner and title.

ORCH-545, layer (2), part (a): in a kind with no red gate the review task of
``workflows/story.js`` used to name the kind's implement agent as the owner of
every finding, "whatever its category", so a finding whose fix is a file that
agent may not write (a README asked of devops) reached a fixer the write hook
refuses, and the leg died there. The task now sends such a finding to the
agent that writes the file, with the scope ``integration``; the story's
routing defers it to the wave. D10 stands unchanged: the fixer's stop line is
pinned byte for byte.

ORCH-563, the script part: ``workflows/wave.js`` told the gate's lenses a
deferred finding's key alone, so the owner was lost between the story and the
wave. The gate's context now carries each unwalled deferred finding's key with
the owner and the title it came with; the items block and the adversary's task
line are pinned byte for byte. The task line is held as team-delivery, stacked
after this unit, left it (plan team-delivery.md, B5): the keys to account for
gain the hand commits' items and the line ends with that unit's hand sentence.

The kind whose implement agent writes documentation (the shipped ``docs`` row)
is read from the policy table through the shipped loader, never retyped. C1-1
(amendment of the round's first sentence): the parenthesis is keyed on the
implement agent's write grants as ``py/vsdd/policy/walls.toml`` ships them.
C2-1 (way b, the ruling of 2026-12-05): the parenthesis names what the agent
may write -- every class the row grants, source with the others, one rule for
every class -- and a finding whose fix is any other file routes to the agent
that writes it; a create-only grant at the story's method (devops's
``source:create@repo-setup`` and ``tests:create@repo-setup``, ``@toolchain``)
is named by the wall's own words, a new source or test file or one this story
created (the story's-own clause of ``rules/write_scopes.py``, landed with
fix-create-own-file below this round's base). The script's grants mirror is
held against the shipped tables through ``vsdd.policy.load``. The design pages
are read through ``tests.design.design_path``. Written red on the base
``cce0536aed5885cd237d18485e095d9d577cb1ee`` before the change.
"""

from __future__ import annotations

import json
import re

from tests.design import design_path
from tests.tree import ROOT, tree_path

STORY_JS = ROOT / "plugins" / "vsdd-factory" / "workflows" / "story.js"
WAVE_JS = ROOT / "plugins" / "vsdd-factory" / "workflows" / "wave.js"

#: D10 byte for byte: a fix step that stops opens a decision at the checkpoint.
FIXER_STOP = "if (r.status === 'blocked') fixerStopped = r.summary"

#: The wave's items block as it stood and the adversary's task line as team-delivery left it
#: (before that unit the line read ``Account for each of: ${items.join(', ') || 'nothing'}.``).
#: The items block's tail is pinned with its ``slice`` line, so the pin is unique and names the
#: block, not the one ``.map((f) => f.key)`` the file holds elsewhere.
ITEMS_BLOCK_TAIL = "\n        .slice(0, 20)\n        .map((f) => f.key)"
ADVERSARY_TASK = (
    "Account for each of: ${items.concat(hand.map((h) => h.item)).join(', ') || 'nothing'}."
    "${handLine}"
)

#: The wave's new context entry.
DEFERRED_ENTRY = "Deferred findings, each with the owner and the title it came with: "


def _story_js() -> str:
    return STORY_JS.read_text(encoding="utf-8")


def _wave_js() -> str:
    return WAVE_JS.read_text(encoding="utf-8")


def _story_page() -> str:
    return design_path("workflows/story.md").read_text(encoding="utf-8")


def _wave_page() -> str:
    return design_path("workflows/wave.md").read_text(encoding="utf-8")


def _kind_rows() -> list[dict]:
    """The shipped ``[[story-kind]]`` rows, read through the shipped loader."""
    from vsdd.policy import load

    return load("artifacts")["story-kind"]


def _wall_write(agent: str) -> list[str]:
    """The write grants of one agent's row of the shipped walls table, through the loader."""
    from vsdd.policy import load

    row = load("walls").get(f"vsdd-factory:{agent}")
    assert row is not None, f"the shipped walls table holds no row for {agent}"
    grants = row["write"]
    assert all(isinstance(g, str) and g for g in grants), f"the walls row of {agent} holds an unreadable grant"
    return grants


class TestStoryOwnerSentence:
    """ORCH-545 (a): the sentence the review task of a kind with no red gate carries."""

    def test_the_review_task_holds_the_new_sentence(self):
        text = _story_js()
        assert "may not write" in text, "the review task lost the outside-the-builder clause"
        assert 'the scope "integration"' in text, "the review task does not name the scope"
        assert "whatever its category" not in text, "the old sentence still stands in the script"

    def test_the_grants_mirror_matches_the_shipped_walls(self):
        """C1-1: the parenthesis is keyed on the implement agent's write grants. The script
        mirrors the walls rows per implement agent; the mirror is held here against both shipped
        tables, read through the shipped loader, so a grant that moves in walls.toml turns this
        red until the script follows."""
        agents = sorted({row["implement_agent"] for row in _kind_rows()})
        assert agents, "the shipped story-kind table gave no implement agent"
        block = re.search(r"const IMPL_GRANTS = \{(.*?)\n  \}", _story_js(), re.S)
        assert block, "the script holds no grants mirror to hold against the walls table"
        for agent in agents:
            mirror = re.search(rf"(?:'{agent}'|\b{re.escape(agent)}): \[(.*?)\]", block.group(1), re.S)
            assert mirror, f"the script's grants mirror does not name the implement agent {agent}"
            assert re.findall(r"'([^']+)'", mirror.group(1)) == _wall_write(agent), (
                f"the script's grant mirror for {agent} drifted from the shipped walls row"
            )

    def test_the_parenthesis_comes_from_the_grants(self):
        text = _story_js()
        assert "may not write (${outsideWords})" in text, "the sentence does not take its parenthesis from the grants"
        assert "tests:create@" in text, "the create-only rule of the walls grant is not read"

    def test_the_parenthesis_names_the_granted_classes(self):
        """C2-1 (way b): the parenthesis names what the agent may write, read from its grants,
        so the source class is covered like documentation and tests are and a finding on any
        other file routes to the agent that writes it. Measured on the base before the change:
        the wall's story's-own clause (``rules/write_scopes.py``, ``_grants_verdict``) holds
        ``:create`` for a new file and for a file the story's base does not hold, and its
        ``create_only`` block says the row "may only create files in the <class> class and write
        again the files this story made" -- hence a new source or test file or one this story
        created (co-final-product-163-r2: both halves of the wall)."""
        text = _story_js()
        assert "its walls row grants it" in text, "the parenthesis does not name the granted classes"
        # The pin before co-final-product-163-r2 named the created files with the past tense
        # alone; the words of its ruling name both halves of the create-only wall.
        assert "a new ${createdFiles.join(' or ')} file or one this story created" in text, (
            "the wall's words for a create-only grant are not built"
        )

    def test_d10_fixer_stop_stands_exactly_once(self):
        text = _story_js()
        assert text.count(FIXER_STOP) == 1, "the fixer's stop line moved or was duplicated"

    def test_the_spec_page_says_it(self):
        section = _story_page().split("### review", 1)[1]
        section = section.split("###", 1)[0]
        assert "may not write" in section, "the review section lost the outside-the-builder clause"
        assert "`integration`" in section, "the review section lost the scope"
        assert "deferred" in section, "the review section does not say the finding is deferred"
        joined = " ".join(section.split())
        assert "what it may write" in joined, "the page does not say the task names what the agent may write"
        assert "a new source or test file or one this story created" in joined, (
            "the page lost the wall's words for a create-only grant"
        )
        assert "grants it nothing for" not in joined, (
            "the page still holds the base's wording, which named the classes the row does not grant"
        )


class TestWaveDeferredHandoff:
    """ORCH-563: the gate's lenses are given the owner and the title a deferred finding came with."""

    def test_the_wave_script_holds_the_new_entry_once(self):
        text = _wave_js()
        assert text.count(DEFERRED_ENTRY) == 1, "the wave context entry is missing or duplicated"

    def test_the_items_block_and_task_line_stand_byte_for_byte(self):
        text = _wave_js()
        assert text.count(ITEMS_BLOCK_TAIL) == 1, "the items block was changed"
        assert text.count(ADVERSARY_TASK) == 1, "the adversary's task line was changed"

    def test_the_spec_page_says_it(self):
        page = _wave_page()
        bullet = [line for line in page.split("\n") if "deferred by the story reviews" in line]
        assert bullet, "the Given bullet of the gate's review is missing"
        joined = " ".join(page.split())
        assert "the owner and the title it came with" in joined, "the page lost the owner sentence"
        assert "keeps that owner" in joined, "the page lost the keep-the-owner rule"

    def test_the_fix_story_kind_follows_the_owner(self):
        from vsdd.delivery.newfix import kind_of

        base = {
            "key": "docs:README.md:CHORE-readme-placeholder",
            "title": "The README the criterion asks for is missing",
            "category": "docs",
            "scope": "integration",
        }
        assert kind_of({**base, "owner": "technical-writer"}) == "docs"
        assert kind_of({**base, "owner": "test-writer"}) == "fix"
        assert kind_of({**base, "owner": "implementer"}) == "fix"


class TestBreaksTable:
    """Every row's ``old`` text stands in its file exactly once, as run_breaks.py assumes."""

    def test_table_rows_are_unique_and_held(self):
        table = json.loads(
            (ROOT / "tests" / "unit" / "fix_story_owner_sentence_breaks.json").read_text(encoding="utf-8")
        )
        assert isinstance(table, list) and table, "the table of breaks is empty"
        for row in table:
            text = tree_path(row["file"]).read_text(encoding="utf-8")
            assert text.count(row["old"]) == 1, f"{row['id']}: the old text stands {text.count(row['old'])} times in {row['file']}"
            if row["new"]:
                restored = text.replace(row["old"], row["new"])
                assert row["new"] in restored, f"{row['id']}: the new text never appears under the break"
