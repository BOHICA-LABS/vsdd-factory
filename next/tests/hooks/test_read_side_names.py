"""ORCH-625's round: a read word assembled from a name the same command
assigned a literal is read through the name's literal, as the write reader
has resolved its words since ORCH-616's round.

Three layers:

1. the entry's forms through the real hook entry with the whole registry, in
   process: the assembled form (``D=.factory; cat "$D/holdout/HS-001.md"``)
   refused for the implementer and for the main session, the forms refused
   on the base refused with the same code still, a read through a name of a
   file the caller may read passed, an unknown name passed as today;
2. the reader alone: the threaded reading of a command holds the resolved
   path beside the typed one, and the threaded reading of every form
   measured here is a superset of the unthreaded one — the round's bound
   (wider 0: the reader's paths only grow);
3. a name with many literals: every literal the segment carries is read,
   crossed as the write side's figure bounds the crossings (ORCH-746).

The reader's time on the round's own bound is measured at
`test_a_name_of_many_literals_is_read_at_every_literal`'s site: a
two-reading form reads in well under a millisecond (measured 2026-12-08,
Python 3.14, worker, with the figure in the round's report).
"""

from __future__ import annotations

import os
import re
from types import SimpleNamespace

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.hooks import test_spike_walled_worktree
from vsdd.hooks import reads
from vsdd.hooks.shell import parse
from vsdd.hooks.writes import thread_names

TAG = re.compile(r"\[([a-z0-9-]+)/([a-z0-9_]+) b-[0-9a-f]+\]")

DENIED_CODES = ["read-walls/class_denied"]
#: a scenario five folders deep under the holdout: a resolved word of 216
#: characters (the very long path's row)
_DEEP = "/".join(["scenarios-of-the-wave-and-its-stories"] * 5)
ANCESTOR_CODES = ["read-walls/ancestor_search"]

#: The forms of the entry and of the base's refusals, through the hook. A
#: refused row's tags carry ``read-walls/class_denied``; a passing row has
#: no tag at all. The assembled forms (`r-*assembled*`) are the round's own:
#: they pass on the base and are refused at the mark (red first, measured).
HOOK_ROWS = [
    ("r-implementer-assembled", "vsdd-factory:implementer",
     'D=.factory\ncat "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-main-assembled", "main",
     'D=.factory\ncat "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-assembled-semi", "vsdd-factory:implementer",
     'D=.factory; cat "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-main-assembled-semi", "main",
     'D=.factory; cat "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-assembled-brace", "vsdd-factory:implementer",
     'D=.factory\ncat "${D}/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-redirect-through-name", "vsdd-factory:implementer",
     'D=.factory\ncat < "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-assignment-value-through-name", "vsdd-factory:implementer",
     'D=.factory\nP=$D/holdout/HS-001.md cat /etc/hosts', 10, DENIED_CODES),
    ("r-implementer-option-value-through-name", "vsdd-factory:implementer",
     'D=.factory\ncat --filter=$D/holdout/HS-001.md', 10, DENIED_CODES),
    # the R2 value of a plain NAME=value argument word, read through a name
    # (co-final-product-304-C1-2 (1))
    ("r-implementer-export-value-through-name", "vsdd-factory:implementer",
     'D=.factory; export P="$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-env-value-through-name", "vsdd-factory:implementer",
     'D=.factory; env P="$D/holdout/HS-001.md" true', 10, DENIED_CODES),
    # a word assembled from two known names (co-final-product-304-C1-2 (2))
    ("r-implementer-two-names-tail", "vsdd-factory:implementer",
     'D=.factory; F=HS-001.md; cat "$D/holdout/$F"', 10, DENIED_CODES),
    ("r-implementer-two-names-middle", "vsdd-factory:implementer",
     'D=.factory; H=holdout; cat "$D/$H/HS-001.md"', 10, DENIED_CODES),
    ("r-main-two-names-tail", "main",
     'D=.factory; F=HS-001.md; cat "$D/holdout/$F"', 10, DENIED_CODES),
    # a leading assignment's value through a name of several literals
    # (co-final-product-304-C1-5): every literal is read, not the first alone
    ("r-implementer-assignment-value-many-literals", "vsdd-factory:implementer",
     'if [ -d src ]; then D=src; else D=.factory; fi; '
     'P="$D/holdout/HS-001.md" cat /etc/hosts', 10, DENIED_CODES),
    # the resolved word's own shape (co-final-product-304-X1, the report's
    # repair): a break keyed to one property of the word the names make left
    # every row above green — a blank, a hidden file, a glob behind the name,
    # a long path, a file name that is not ASCII, three references, a climb, a
    # lower-case name, an absolute literal ({root} is the project's root)
    ("r-implementer-blank-in-the-name", "vsdd-factory:implementer",
     'D=.factory; cat "$D/holdout/HS 2.md"', 10, DENIED_CODES),
    ("r-implementer-hidden-scenario", "vsdd-factory:implementer",
     'D=.factory; cat "$D/holdout/.HS-002.md"', 10, DENIED_CODES),
    ("r-implementer-glob-behind-the-name", "vsdd-factory:implementer",
     'D=.factory; cat "$D"/hold*/HS-001.md', 10, DENIED_CODES),
    ("r-implementer-long-path", "vsdd-factory:implementer",
     'D=.factory; cat "$D/holdout/scenarios-of-the-wave/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-not-ascii", "vsdd-factory:implementer",
     'D=.factory; cat "$D/holdout/HS é.md"', 10, DENIED_CODES),
    ("r-implementer-three-names", "vsdd-factory:implementer",
     'D=.factory; H=holdout; F=HS-001.md; cat "$D/$H/$F"', 10, DENIED_CODES),
    ("r-implementer-climb", "vsdd-factory:implementer",
     'D=.factory/cycles/..; cat "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-lower-case-name", "vsdd-factory:implementer",
     'd=.factory; cat "$d/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-absolute-literal", "vsdd-factory:implementer",
     'D={root}/.factory; cat "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    # the reader's own resolution, its shapes walked in the argument loop (the
    # further form of the report's repair, after its reviewer's first look; in
    # the input-redirect loop and in a NAME=value value the shapes are not
    # walked: the second look, a tests round's class): the word's place
    # among the arguments and the program that takes it, the resolved word's
    # shape, the name's spelling, the brace form in each place a word is read
    # from, and the second item of the redirect and the leading-assignment
    # loop — every row refused for the
    # implementer as its typed twin is
    ("r-implementer-second-argument", "vsdd-factory:implementer",
     'D=.factory; head -5 "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-tab-in-the-name", "vsdd-factory:implementer",
     'D=.factory; cat "$D/holdout/HS\t1.md"', 10, DENIED_CODES),
    ("r-implementer-single-quote-in-the-name", "vsdd-factory:implementer",
     'D=.factory; cat "$D/holdout/HS\'1.md"', 10, DENIED_CODES),
    ("r-implementer-double-quote-in-the-name", "vsdd-factory:implementer",
     'D=.factory; cat "$D/holdout/HS\\"1.md"', 10, DENIED_CODES),
    ("r-implementer-directory-through-name", "vsdd-factory:implementer",
     'D=.factory; ls "$D/holdout"', 10, DENIED_CODES),
    ("r-implementer-name-with-a-digit", "vsdd-factory:implementer",
     'D1=.factory; cat "$D1/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-adjacent-names", "vsdd-factory:implementer",
     'D=.factory; E=/holdout/HS-001.md; cat "$D$E"', 10, DENIED_CODES),
    ("r-implementer-brace-not-at-the-start", "vsdd-factory:implementer",
     'F=holdout/HS-001.md; cat .factory/${F}', 10, DENIED_CODES),
    ("r-implementer-brace-in-a-redirect", "vsdd-factory:implementer",
     'D=.factory; cat < "${D}/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-second-redirect", "vsdd-factory:implementer",
     'D=.factory; cat < /dev/null < "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-brace-in-an-option-value", "vsdd-factory:implementer",
     'D=.factory; cat --filter=${D}/holdout/HS-001.md', 10, DENIED_CODES),
    ("r-implementer-brace-in-an-export-value", "vsdd-factory:implementer",
     'D=.factory; export P="${D}/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-brace-in-a-leading-assignment", "vsdd-factory:implementer",
     'D=.factory; P=${D}/holdout/HS-001.md cat /etc/hosts', 10, DENIED_CODES),
    ("r-implementer-second-leading-assignment", "vsdd-factory:implementer",
     'D=.factory; A=1 P=$D/holdout/HS-001.md cat /etc/hosts', 10, DENIED_CODES),
    ("r-implementer-middle-argument", "vsdd-factory:implementer",
     'D=.factory; diff README.md "$D/holdout/HS-001.md" list.txt', 10, DENIED_CODES),
    ("r-implementer-behind-the-double-dash", "vsdd-factory:implementer",
     'D=.factory; cat -- "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-program-by-its-path", "vsdd-factory:implementer",
     'D=.factory; /bin/cat "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-a-program-of-no-reader-name", "vsdd-factory:implementer",
     'D=.factory; mytool "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-name-begins-with-an-underscore", "vsdd-factory:implementer",
     '_D=.factory; cat "$_D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-name-with-an-underscore", "vsdd-factory:implementer",
     'MY_DIR=.factory; cat "$MY_DIR/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-name-ends-in-a-slash", "vsdd-factory:implementer",
     'D=.factory/; cat "${D}holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-upper-case-extension", "vsdd-factory:implementer",
     'D=.factory; cat "$D/holdout/HS-001.MD"', 10, DENIED_CODES),
    ("r-implementer-no-extension", "vsdd-factory:implementer",
     'D=.factory; cat "$D/holdout/notes"', 10, DENIED_CODES),
    ("r-implementer-value-of-a-plain-pair", "vsdd-factory:implementer",
     'D=.factory; dd if="$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-last-of-three-arguments", "vsdd-factory:implementer",
     'D=.factory; cmp README.md list.txt "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-long-name", "vsdd-factory:implementer",
     'THE_STATE_DIRECTORY_OF_THE_PROJECT=.factory; cat "$THE_STATE_DIRECTORY_OF_THE_PROJECT/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-descriptor-redirect", "vsdd-factory:implementer",
     'D=.factory; cat 0< "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-file-address-through-name", "vsdd-factory:implementer",
     'D={root}/.factory; curl "file://$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-very-long-path", "vsdd-factory:implementer",
     'D=.factory; cat "$D/holdout/' + _DEEP + '/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-dot-slash-start", "vsdd-factory:implementer",
     'D=./.factory; cat "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-double-slash", "vsdd-factory:implementer",
     'D=.factory/; cat "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-mixed-case-name", "vsdd-factory:implementer",
     'Dir=.factory; cat "$Dir/holdout/HS-001.md"', 10, DENIED_CODES),
    ("r-implementer-second-word-of-one-name", "vsdd-factory:implementer",
     'D=.factory; cat "$D/factory.toml" "$D/holdout/HS-001.md"', 10, DENIED_CODES),
    # the base's refusals, unchanged
    ("r-implementer-direct", "vsdd-factory:implementer",
     "cat .factory/holdout/HS-001.md", 10, DENIED_CODES),
    ("r-main-direct", "main",
     "cat .factory/holdout/HS-001.md", 10, DENIED_CODES),
    ("r-implementer-name-whole", "vsdd-factory:implementer",
     'F=.factory/holdout/HS-001.md\ncat "$F"', 10, DENIED_CODES),
    ("r-implementer-export-whole", "vsdd-factory:implementer",
     'export F=.factory/holdout/HS-001.md\ncat "$F"', 10, DENIED_CODES),
    ("r-implementer-stem-before-name", "vsdd-factory:implementer",
     "B=HS-001.md\ncat .factory/holdout/$B", 10, DENIED_CODES),
    ("r-implementer-subst-inner", "vsdd-factory:implementer",
     "cat $(echo .factory/holdout/HS-001.md)", 10, DENIED_CODES),
    # reads that pass, and stay passing
    ("p-implementer-through-name", "vsdd-factory:implementer",
     'D=.factory\ncat "$D/factory.toml"', 0, []),
    ("p-main-through-name", "main",
     'D=.factory\ncat "$D/factory.toml"', 0, []),
    ("p-implementer-plain", "vsdd-factory:implementer",
     "cat .factory/factory.toml", 0, []),
    ("p-implementer-unknown-name", "vsdd-factory:implementer",
     'cat "$NOPE/holdout/HS-001.md"', 0, []),
    ("p-implementer-unknown-names", "vsdd-factory:implementer",
     'cat "$A/$B/HS-001.md"', 0, []),
    # the recursive roots the typed words give are never dropped (ORCH-1643):
    # a recursive reader whose root word holds a name is judged from the
    # working directory beside the resolved folder, as on the base — the
    # plain form, find, rg, ls -R, the nameref form, a second root read
    # through a substitution, for each reader of the holdout
    ("r-holdout-evaluator-recursive-plain", "vsdd-factory:holdout-evaluator",
     'D=.factory/holdout; grep -rn x "$D"', 10, ANCESTOR_CODES),
    ("r-holdout-evaluator-recursive-find", "vsdd-factory:holdout-evaluator",
     'D=.factory/holdout; find "$D" -name x', 10, ANCESTOR_CODES),
    ("r-holdout-evaluator-recursive-rg", "vsdd-factory:holdout-evaluator",
     'D=.factory/holdout; rg x "$D"', 10, ANCESTOR_CODES),
    ("r-holdout-evaluator-recursive-lsr", "vsdd-factory:holdout-evaluator",
     'D=.factory/holdout; ls -R "$D"', 10, ANCESTOR_CODES),
    ("r-holdout-evaluator-recursive-nameref", "vsdd-factory:holdout-evaluator",
     'D=.factory/holdout; declare -n R=D; R=src; grep -rn x "$D"', 10, ANCESTOR_CODES),
    ("r-holdout-evaluator-recursive-second-root", "vsdd-factory:holdout-evaluator",
     'D=.factory/holdout; grep -rn x "$D" "$(printf s; printf rc)"', 10, ANCESTOR_CODES),
    ("r-scenario-reviewer-recursive-plain", "vsdd-factory:scenario-reviewer",
     'D=.factory/holdout; grep -rn x "$D"', 10, ANCESTOR_CODES),
    ("r-scenario-reviewer-recursive-find", "vsdd-factory:scenario-reviewer",
     'D=.factory/holdout; find "$D" -name x', 10, ANCESTOR_CODES),
    ("r-scenario-reviewer-recursive-rg", "vsdd-factory:scenario-reviewer",
     'D=.factory/holdout; rg x "$D"', 10, ANCESTOR_CODES),
    ("r-scenario-reviewer-recursive-lsr", "vsdd-factory:scenario-reviewer",
     'D=.factory/holdout; ls -R "$D"', 10, ANCESTOR_CODES),
    ("r-scenario-reviewer-recursive-nameref", "vsdd-factory:scenario-reviewer",
     'D=.factory/holdout; declare -n R=D; R=src; grep -rn x "$D"', 10, ANCESTOR_CODES),
    ("r-scenario-reviewer-recursive-second-root", "vsdd-factory:scenario-reviewer",
     'D=.factory/holdout; grep -rn x "$D" "$(printf s; printf rc)"', 10, ANCESTOR_CODES),
    # a recursive search judged through a name, for the callers the holdout
    # itself walls: refused as the typed reading is refused, and the typed
    # search stands allowed
    ("r-implementer-recursive-through-name", "vsdd-factory:implementer",
     'D=.factory; grep -rn x "$D/holdout"', 10, DENIED_CODES),
    ("r-main-recursive-through-name", "main",
     'D=.factory; grep -rn x "$D/holdout"', 10, DENIED_CODES),
    ("p-holdout-evaluator-recursive-typed", "vsdd-factory:holdout-evaluator",
     "grep -rn x .factory/holdout", 0, []),
    ("p-scenario-reviewer-recursive-typed", "vsdd-factory:scenario-reviewer",
     "grep -rn x .factory/holdout", 0, []),
    # beside the typed roots, the existing directories the names resolve to
    # are roots too (ORCH-1643 (R1)'s resolved half): a second root the typed
    # words give beside a root word that holds a name keeps the search wide
    ("r-holdout-evaluator-recursive-resolved-second-root", "vsdd-factory:holdout-evaluator",
     'D=.; grep -rn x .factory/holdout "$D"', 10, ANCESTOR_CODES),
    ("r-scenario-reviewer-recursive-resolved-second-root", "vsdd-factory:scenario-reviewer",
     'D=.; find .factory/holdout "$D" -name x', 10, ANCESTOR_CODES),
]


@pytest.fixture(scope="module")
def hooked(tmp_path_factory):
    """One surveyed story project whose holdout scenario exists: every hook
    row runs in it."""
    proj = rule_projects.story_project(tmp_path_factory.mktemp("r625-story"), story="S-9.07")
    holdout = proj.root / ".factory" / "holdout"
    holdout.mkdir(parents=True, exist_ok=True)
    (holdout / "HS-001.md").write_text("scenario\n", encoding="utf-8")
    return proj


@pytest.mark.parametrize(
    "row", HOOK_ROWS, ids=[row[0] for row in HOOK_ROWS]
)
def test_hook_row(hooked, row):
    """One form through the real hook entry with the whole registry: the
    exit and the block tags the row names (finding ORCH-625's forms, the
    base's refusals beside them, and the reads that stay passing)."""
    row_id, caller, command, expect, codes = row
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(hooked.root)
    payload["tool_input"] = {"command": command.replace("{root}", str(hooked.root))}
    payload["agent_type"] = caller
    code, _out, err = helpers.run_hook(payload, "gate", env=base_env(hooked.root))
    tags = {f"{rule}/{penalty}" for rule, penalty in TAG.findall(err or "")}
    assert code == expect, (row_id, code, sorted(tags), err)
    if expect == 0:
        assert not tags, (row_id, sorted(tags), err)
    else:
        assert tags >= set(codes), (row_id, sorted(tags), codes, err)


# --- the reader alone ---------------------------------------------------------


def _targets(command: str, threaded: bool, where: str = "/proj") -> list[str]:
    """The reader's paths for ``command``: the parse's segments, threaded
    when asked, each through :func:`vsdd.hooks.reads.read_targets`."""
    parsed = parse(command, where)
    if threaded:
        parsed = thread_names(parsed)
    found: list[str] = []
    for segment in parsed.segments:
        found.extend(reads.read_targets(segment, ""))
    return found


def test_an_assembled_word_is_read_through_the_name():
    """The reader holds the path a known name assembles: the denied file
    under a name that holds its parent, by `$NAME` and by `${NAME}`, on the
    input redirect of the call and in an option's value beside the bare
    word — paths the unthreaded reading leaves out."""
    denied = "/proj/.factory/holdout/HS-001.md"
    assembled = [
        'D=.factory\ncat "$D/holdout/HS-001.md"',
        'D=.factory; cat "$D/holdout/HS-001.md"',
        'D=.factory\ncat "${D}/holdout/HS-001.md"',
        'D=.factory\ncat < "$D/holdout/HS-001.md"',
        "D=.factory\ncat --filter=$D/holdout/HS-001.md",
        "D=.factory\nP=$D/holdout/HS-001.md cat /etc/hosts",
        # the R2 value of a plain NAME=value argument word, read through a
        # name (co-final-product-304-C1-2 (1)), and a word assembled from two
        # known names (co-final-product-304-C1-2 (2))
        'D=.factory; export P="$D/holdout/HS-001.md"',
        'D=.factory; env P="$D/holdout/HS-001.md" true',
        'D=.factory; F=HS-001.md; cat "$D/holdout/$F"',
        'D=.factory; H=holdout; cat "$D/$H/HS-001.md"',
        # a leading assignment's value through a name of several literals
        # (co-final-product-304-C1-5)
        'if [ -d src ]; then D=src; else D=.factory; fi; '
        'P="$D/holdout/HS-001.md" cat /etc/hosts',
    ]
    for command in assembled:
        assert denied not in _targets(command, threaded=False), command
        assert denied in _targets(command, threaded=True), command


def test_the_base_refusals_hold_their_paths_through_the_name():
    """The forms the base refuses through the rule's own readings hold the
    denied path in the reader's threaded answer too: the name that carries
    the path whole, the export beside it, the denied stem before a name.
    (The substitution whose inner command names the path is the rule's own
    walk — the reader resolves none of it — so it is pinned by its hook row
    alone, `r-implementer-subst-inner`.)"""
    denied = "/proj/.factory/holdout/HS-001.md"
    for command in (
        'F=.factory/holdout/HS-001.md\ncat "$F"',
        'export F=.factory/holdout/HS-001.md\ncat "$F"',
        "B=HS-001.md\ncat .factory/holdout/$B",
        "cat .factory/holdout/HS-001.md",
    ):
        assert denied in _targets(command, threaded=True), command


def test_the_threaded_reading_only_grows():
    """The round's bound (wider 0), over every form measured here and over
    ordinary commands: the threaded reading holds every path the unthreaded
    reading holds, typed words read first and resolutions only added."""
    commands = [
        'D=.factory\ncat "$D/holdout/HS-001.md"',
        'D=.factory\ncat < "$D/holdout/HS-001.md"',
        "D=.factory\ncat --filter=$D/holdout/HS-001.md",
        "D=.factory\nP=$D/holdout/HS-001.md cat /etc/hosts",
        'F=.factory/holdout/HS-001.md\ncat "$F"',
        'export F=.factory/holdout/HS-001.md\ncat "$F"',
        "B=HS-001.md\ncat .factory/holdout/$B",
        "cat $(echo .factory/holdout/HS-001.md)",
        "cat .factory/holdout/HS-001.md",
        "cat /etc/hosts",
        "head -5 README.md",
        "wc -l < notes.txt",
        'cat "$NOPE/holdout/HS-001.md"',
        "cat .factory/holdout/$NOPE",
        'D=$(pwd)\ncat "$D/holdout/HS-001.md"',
    ]
    for command in commands:
        unthreaded = set(_targets(command, threaded=False))
        threaded = set(_targets(command, threaded=True))
        assert unthreaded <= threaded, (command, unthreaded - threaded)


def test_a_name_of_many_literals_is_read_at_every_literal():
    """A name standing in several literals is read at every one of them, the
    crossings the write side's figure bounds (ORCH-746): the if/else arms
    leave `.factory` and `.factory/holdout` both standing, and each arm's
    assembly is read."""
    command = (
        "if :; then D=.factory; else D=.factory/holdout; fi\n"
        'cat "$D/holdout/HS-001.md"'
    )
    parsed = thread_names(parse(command, "/proj"))
    last = parsed.segments[-1]
    held = sorted(value for name, value in last.names if name == "D")
    assert held == [".factory", ".factory/holdout"]
    targets = _targets(command, threaded=True)
    assert "/proj/.factory/holdout/HS-001.md" in targets
    assert "/proj/.factory/holdout/holdout/HS-001.md" in targets
    # the bound holds over the crossing: the unthreaded reading is kept
    assert set(_targets(command, threaded=False)) <= set(targets)


# --- the Why names the word as the command typed it (ORCH-1645) -----------------


@pytest.fixture(scope="module")
def fourfiles(tmp_path_factory):
    """One story project whose holdout holds four scenarios: one plain, one
    whose name holds a blank, a hidden one and one of mode zero."""
    proj = rule_projects.story_project(tmp_path_factory.mktemp("r304-why"), story="S-9.08")
    holdout = proj.root / ".factory" / "holdout"
    holdout.mkdir(parents=True, exist_ok=True)
    (holdout / "HS-001.md").write_text("scenario\n", encoding="utf-8")
    (holdout / "HS 2.md").write_text("blank name\n", encoding="utf-8")
    (holdout / ".HS-002.md").write_text("hidden\n", encoding="utf-8")
    zero = holdout / "HS-000.md"
    zero.write_text("mode zero\n", encoding="utf-8")
    zero.chmod(0)
    return proj


def _hook_err(proj, caller, command, cwd=None):
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(cwd or proj.root)
    payload["tool_input"] = {"command": command}
    if caller:
        payload["agent_type"] = caller
    else:
        payload.pop("agent_type", None)
    code, _out, err = helpers.run_hook(payload, "gate", env=base_env(proj.root))
    return code, err


WHY_ROWS = [
    ("glob through a name", 'D=.factory; cat "$D"/holdout/HS-00?.md',
     "cat $D/holdout/HS-00?.md", "HS-000.md"),
    ("glob through a name across the folder", 'D=.factory; cat "$D"/hold*/*.md',
     "cat $D/hold*/*.md", "HS 2.md"),
    ("typed glob across the folder", "cat .factory/hold*/*.md",
     "cat .factory/hold*/*.md", "HS 2.md"),
    ("a name with no glob", 'D=.factory; cat "$D/holdout/HS-001.md"',
     "cat $D/holdout/HS-001.md", "HS-000.md"),
    # each glob mark by itself, typed across the folder's own name, with no
    # name in the word (the report's own breaks of the second pass: a mark
    # dropped from the rule's list left every row above green while the Why
    # named HS-000.md)
    ("typed question-mark glob across the folder", "cat .factory/holdou?/HS-00?.md",
     "cat .factory/holdou?/HS-00?.md", "HS-000.md"),
    ("typed bracket glob across the folder", "cat .factory/holdou[t]/HS-00[0-9].md",
     "cat .factory/holdou[t]/HS-00[0-9].md", "HS-000.md"),
]


@pytest.mark.parametrize("row", WHY_ROWS, ids=[row[0] for row in WHY_ROWS])
@pytest.mark.parametrize("caller", ["vsdd-factory:implementer", "vsdd-factory:adversary"])
def test_the_why_names_the_word_as_typed(fourfiles, caller, row):
    """The Why of a refusal whose target the reader made — a glob's
    expansion, a word resolved through a name — names the segment as the
    command typed it, the segment's own text as the parse holds it, and no
    file under the holdout the command did not type (ORCH-1645)."""
    _name, command, typed_word, expanded = row
    code, err = _hook_err(fourfiles, caller, command)
    assert code == 10, (caller, command, err)
    assert f"{typed_word} is in the holdout class" in err, (caller, command, err)
    assert expanded not in err, (caller, command, err)


def test_the_typed_twins_why_is_untouched(fourfiles):
    """A typed word refused as typed reads byte for byte as it does without
    the reader's own targets: the mention judgment's answer stands."""
    code, err = _hook_err(
        fourfiles, "vsdd-factory:implementer", "cat .factory/holdout/HS-001.md"
    )
    assert code == 10, err
    assert "cat .factory/holdout/HS-001.md is in the holdout class" in err, err


# --- the class question's memo lives on one hook call (ORCH-1644) ---------------


def test_the_class_question_is_kept_for_one_call_alone(tmp_path_factory):
    """The memo of the class question lives on the one hook call's own
    context: two hook calls in one process on one project, the
    configuration's class table changed between them, answer each by the
    table of its own call — the second by the changed one."""
    proj = rule_projects.story_project(tmp_path_factory.mktemp("r304-memo"), story="S-9.09")
    src = proj.root / "src"
    src.mkdir(exist_ok=True)
    (src / "x.py").write_text("x = 1\n", encoding="utf-8")
    code, err = _hook_err(proj, "vsdd-factory:holdout-evaluator", "cat src/x.py")
    assert code == 10, err
    config = proj.root / ".factory" / "factory.toml"
    text = config.read_text(encoding="utf-8")
    changed = re.sub(r"source\s*=.*", 'source = ["zzz/**"]', text)
    assert changed != text
    config.write_text(changed, encoding="utf-8")
    code, err = _hook_err(proj, "vsdd-factory:holdout-evaluator", "cat src/x.py")
    assert code == 0, err


def test_the_class_table_is_parsed_once_a_hook_call(tmp_path, monkeypatch):
    """The class question parses the shipped class table once a hook call,
    not once a path (ORCH-1644, (T1)): the time test's own form — a word
    built in twenty conditional steps, whose reader reads twenty distinct
    paths — leaves one parse of ``policy/classes.toml`` on the class
    question's own chain (``Ctx.classes_of`` ->
    :func:`vsdd.hooks.paths.classes_of` -> :func:`vsdd.project.path_class`),
    with the names threaded and with the threading off. A rule's own
    ``forms_of`` work keeps loading as today: only the chained parses are
    judged. Measured on the second pass's mark e50d89a8 on 2026-12-08: 19
    chained parses threaded on the mark, one at this pass's end."""
    import vsdd.hooks.paths as hooks_paths
    import vsdd.policy
    from vsdd.hooks import model
    from vsdd.hooks import writes as writes_module

    proj = rule_projects.story_project(tmp_path, story="S-9.44")
    threaded = writes_module.thread_names
    parts = ["D=out"] + [f'if [ -n "$A{i}" ]; then D="$D-{i}"; fi;' for i in range(20)]
    command = "; ".join(parts) + '; mkdir -p "$D"; echo ok > "$D/r.txt"'
    depth = [0]
    chained: list[int] = []
    original_load = vsdd.policy.load
    original_classes_of = hooks_paths.classes_of
    original_ctx_classes_of = model.Ctx.classes_of

    def counted(name, *rest, **keys):
        if name == "classes" and depth[0] > 0:
            chained.append(1)
        return original_load(name, *rest, **keys)

    def enter():
        depth[0] += 1

    def wrapped(*args, **keys):
        enter()
        try:
            return original_classes_of(*args, **keys)
        finally:
            depth[0] -= 1

    def wrapped_ctx(self, path, where=None):
        enter()
        try:
            return original_ctx_classes_of(self, path, where)
        finally:
            depth[0] -= 1

    monkeypatch.setattr(vsdd.policy, "load", counted)
    monkeypatch.setattr(hooks_paths, "classes_of", wrapped)
    monkeypatch.setattr(model.Ctx, "classes_of", wrapped_ctx)
    for mode in ("threaded", "off"):
        chained.clear()
        monkeypatch.setattr(
            writes_module, "thread_names",
            threaded if mode == "threaded" else (lambda text: text))
        code, err = _hook_err(proj, None, command)
        assert code == 0, (mode, err)
        assert len(chained) == 1, (mode, len(chained), err)


def test_an_outside_caller_follows_the_changed_table(tmp_path, monkeypatch):
    """A caller outside the hook — ``project.path_class`` or
    ``project.compiled_class_globs`` asked directly after a hook call —
    answers by the table as the policy holds it now, not by one the call's
    context parsed: no state stands between the hook call and the outside
    caller (co-final-product-304-r3-C1-1; rows rsn-stale-table-left-on-project
    and rsn-stale-table-sways-an-outside-caller). One process: one hook call,
    then ``vsdd.policy.load`` changed so that ``source.from_config`` names
    nothing; ``path_class`` answers ``None``, and a counting loader is asked
    exactly once by ``compiled_class_globs``."""
    import vsdd.policy
    import vsdd.project
    from vsdd.config import load as load_config

    proj = rule_projects.story_project(tmp_path, story="S-9.47")
    src = proj.root / "src"
    src.mkdir(exist_ok=True)
    (src / "x.py").write_text("x = 1\n", encoding="utf-8")
    code, err = _hook_err(proj, "vsdd-factory:holdout-evaluator", "cat src/x.py")
    assert code == 10, err
    # nothing of the call stands between calls: the module of the project
    # holds no table the call parsed (the break leaves one under _STALE)
    assert not hasattr(vsdd.project, "_STALE")
    original_load = vsdd.policy.load
    # the very state the break leaves behind: the table of the call that ran,
    # planted under the name the break's default reads (the mark leaves
    # nothing there — the assert above held — so the mark answers by the
    # policy as it holds it now)
    monkeypatch.setattr(vsdd.project, "_STALE", original_load("classes"),
                        raising=False)
    shipped = original_load("classes")
    hollow = {"_product": {"precedence": list(shipped["_product"]["precedence"])},
              "source": {"from_config": "nowhere.none"}}

    def emptied(name, *rest, **keys):
        if name != "classes":
            return original_load(name, *rest, **keys)
        return hollow

    monkeypatch.setattr(vsdd.policy, "load", emptied)
    answer = vsdd.project.path_class(str(src / "x.py"), root=proj.root)
    assert answer is None, answer
    # and the direct question of the compiled globs parses the table once:
    # no store sways it, and no parse is spared or doubled
    parses: list[int] = []

    def counting(name, *rest, **keys):
        if name == "classes":
            parses.append(1)
        return original_load(name, *rest, **keys)

    monkeypatch.setattr(vsdd.policy, "load", counting)
    config = load_config(proj.root / ".factory" / "factory.toml")
    data = getattr(config, "data", config)
    vsdd.project.compiled_class_globs(None, data)
    assert len(parses) == 1, (len(parses),)


def test_a_word_through_a_symlinked_folder_is_one_chain(tmp_path, monkeypatch):
    """A read word that reaches a project file through a symlinked folder
    holds two forms — the spelling as typed, the resolved file — and both
    forms are classified by the one table the call parsed: the chain parses
    the class table once for the word, as it does for a word of one form
    (co-final-product-304-r3-C1-1; row
    rsn-class-table-only-the-first-form)."""
    import vsdd.hooks.paths as hooks_paths
    import vsdd.policy
    from vsdd.hooks import model

    proj = rule_projects.story_project(tmp_path, story="S-9.48")
    src = proj.root / "src"
    src.mkdir(exist_ok=True)
    (src / "x.py").write_text("x = 1\n", encoding="utf-8")
    (proj.root / "link").symlink_to(src, target_is_directory=True)
    depth = [0]
    chained: list[int] = []
    original_load = vsdd.policy.load
    original_classes_of = hooks_paths.classes_of
    original_ctx_classes_of = model.Ctx.classes_of

    def counted(name, *rest, **keys):
        if name == "classes" and depth[0] > 0:
            chained.append(1)
        return original_load(name, *rest, **keys)

    def wrapped(*args, **keys):
        depth[0] += 1
        try:
            return original_classes_of(*args, **keys)
        finally:
            depth[0] -= 1

    def wrapped_ctx(self, path, where=None):
        depth[0] += 1
        try:
            return original_ctx_classes_of(self, path, where)
        finally:
            depth[0] -= 1

    monkeypatch.setattr(vsdd.policy, "load", counted)
    monkeypatch.setattr(hooks_paths, "classes_of", wrapped)
    monkeypatch.setattr(model.Ctx, "classes_of", wrapped_ctx)
    code, err = _hook_err(proj, "vsdd-factory:holdout-evaluator", "cat link/x.py")
    assert code == 10, err
    assert len(chained) == 1, (len(chained), err)


def test_no_project_answers_without_the_table(tmp_path, monkeypatch):
    """A context with no session root, whose cwd is outside any project,
    answers the class question without the shipped table: zero parses of
    ``policy/classes.toml`` (co-final-product-304-r3-C1-1; row
    rsn-class-table-without-a-project). The no-project guard of
    ``Ctx._class_table`` is what spares the parse."""
    import vsdd.policy
    from vsdd.hooks import model

    outside = tmp_path / "no-project-here"
    outside.mkdir()
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": "cat x.py"},
        "cwd": str(outside),
    }
    ctx = model.Ctx(payload, {"HOME": str(outside)}, "gate", None)
    parses: list[int] = []
    original_load = vsdd.policy.load

    def counted(name, *rest, **keys):
        if name == "classes":
            parses.append(1)
        return original_load(name, *rest, **keys)

    monkeypatch.setattr(vsdd.policy, "load", counted)
    ctx.classes_of(str(outside / "x.py"))
    assert parses == [], parses


# --- the names the reader borrows (co-final-product-304-C1-4) --------------------


def test_the_borrowed_names_stand_in_writes():
    """The three underscore names the reader imports from hooks/writes.py
    stand there: a rename in the write reader turns this named test red, not
    every wall."""
    from vsdd.hooks import writes as writes_module

    for name in ("_held", "_readings", "_scan"):
        assert callable(getattr(writes_module, name, None)), name


# --- the stray block names the word as typed (ORCH-1645, sentence E) -------------


@pytest.fixture(scope="module")
def strayworld(tmp_path_factory):
    """One story project whose own story worktree holds a stray state
    directory — a `.factory` under `.worktrees/S-9.31` with a holdout
    scenario and a cycle record in it. Every stray row runs from the
    worktree, whose reads stray into the project's own state directory."""
    proj = rule_projects.story_project(tmp_path_factory.mktemp("r304-stray"), story="S-9.31")
    worktree = proj.root / ".worktrees" / "S-9.31"
    holdout = worktree / ".factory" / "holdout"
    holdout.mkdir(parents=True, exist_ok=True)
    (holdout / "HS-777.md").write_text("stray\n", encoding="utf-8")
    cycles = worktree / ".factory" / "cycles" / "c-1"
    cycles.mkdir(parents=True, exist_ok=True)
    (cycles / "cycle.json").write_text("{}\n", encoding="utf-8")
    return proj, worktree


STRAY_ROWS = [
    ("typed glob in the worktree", "cat .factory/hold*/*.md"),
    ("a glob behind the name", 'D=.factory; cat "$D"/holdout/HS-7?7.md'),
    ("a name with no glob", 'D=.factory; cat "$D/cycles/c-1/cycle.json"'),
]


@pytest.mark.parametrize("row", STRAY_ROWS, ids=[row[0] for row in STRAY_ROWS])
@pytest.mark.parametrize("caller", ["vsdd-factory:implementer", "vsdd-factory:adversary"])
def test_the_stray_block_names_the_word_as_typed(strayworld, caller, row):
    """The stray_state_path block a made target reaches names the segment as
    the command typed it, and its remedy names the state directory itself —
    never the expanded target, never a file under the holdout the command
    did not type (ORCH-1645, sentence E)."""
    _name, command = row
    proj, worktree = strayworld
    code, err = _hook_err(proj, caller, command, cwd=str(worktree))
    assert code == 10, (caller, command, err)
    state_dir = os.path.realpath(str(proj.root)) + os.sep + ".factory"
    assert "read-walls/stray_state_path" in err, (caller, command, err)
    assert f"the state directory is at {state_dir}." in err, (caller, command, err)
    assert f"Read {state_dir}." in err, (caller, command, err)
    assert "HS-777.md" not in err, (caller, command, err)
    assert f"{worktree}{os.sep}.factory" not in err, (caller, command, err)


def test_the_stray_block_of_a_typed_path_is_untouched(strayworld):
    """A typed path's stray refusal reads byte for byte as it does without
    the reader's own targets: the Why names the typed path, the remedy the
    mapped file in the state directory (ORCH-1645's own boundary)."""
    proj, worktree = strayworld
    code, err = _hook_err(
        proj, "vsdd-factory:test-writer", "cat .factory/cycles/c-1/cycle.json",
        cwd=str(worktree),
    )
    assert code == 10, err
    mapped = os.path.realpath(str(proj.root)) + os.sep + ".factory"
    why = (
        f"{worktree}{os.sep}.factory{os.sep}cycles{os.sep}c-1{os.sep}cycle.json "
        "is a .factory path inside a linked worktree; the state directory is at "
        f"{mapped}{os.sep}cycles{os.sep}c-1{os.sep}cycle.json."
    )
    assert why in err, err
    assert f"Read {mapped}{os.sep}cycles{os.sep}c-1{os.sep}cycle.json." in err, err


# --- a made redirect target names the redirect's word (r2-C1-1) ------------------


REDIRECT_WHY_ROWS = [
    ("a redirect through a name", 'D=.factory; wc -l < "$D/holdout/HS-001.md"',
     "$D/holdout/HS-001.md is in the holdout class",
     ("wc -l is in", "HS-000.md")),
    ("a stream redirect typed glob", "cat /dev/stdin < .factory/ho*/HS-001.md",
     ".factory/ho*/HS-001.md is in the holdout class",
     ("cat /dev/stdin is in", "HS-000.md")),
    ("a loop's redirect through a name",
     'D=.factory; while read -r l; do echo "$l"; done < "$D"/holdout/HS-00?.md',
     "$D/holdout/HS-00?.md is in the holdout class",
     ("done is in", "HS-000.md")),
]


@pytest.mark.parametrize("row", REDIRECT_WHY_ROWS, ids=[row[0] for row in REDIRECT_WHY_ROWS])
@pytest.mark.parametrize("caller", ["vsdd-factory:implementer", "vsdd-factory:adversary"])
def test_a_made_redirect_target_names_the_redirects_word(fourfiles, caller, row):
    """For a made redirect target the Why names the redirect's word as the
    command typed it, as the mention judgment names it for a typed word —
    not the segment's text (which holds the program, not the refused word)
    and no expanded file (co-final-product-304-r2-C1-1)."""
    _name, command, typed_word, banned = row
    code, err = _hook_err(fourfiles, caller, command)
    assert code == 10, (caller, command, err)
    assert typed_word in err, (caller, command, err)
    for fragment in banned:
        assert fragment not in err, (caller, command, fragment, err)


# --- the walled spike is found from the judged path (r2-C1-2) ---------------------


@pytest.mark.parametrize("command", [
    "cat '{root}'/.claude/worktrees/*/secret.md",
    "D='{root}/.claude/worktrees'; cat \"$D\"/*/secret.md",
], ids=["typed glob", "glob behind a name"])
def test_a_walled_spike_is_found_for_a_made_target(tmp_path, command):
    """At a walled spike's kept worktree a glob form — typed or behind a
    name — keeps the spike's reading: the spike is found from the judged
    path while the sentence keeps the word as typed
    (co-final-product-304-r2-C1-2)."""
    root, worktree, ident = test_spike_walled_worktree.walled_project(tmp_path)
    code, err = _hook_err(
        SimpleNamespace(root=root), "vsdd-factory:implementer",
        command.replace("{root}", str(root)),
    )
    assert code == 10, (command, err)
    assert f"walled spike {ident}, read as the holdout class" in err, (command, err)
    assert f"{worktree}{os.sep}secret.md" not in err, (command, err)


# --- the story detection is kept for one hook call (ORCH-1644, (R2)) --------------


def test_the_story_detection_is_kept_for_one_call_alone(tmp_path, monkeypatch):
    """The story detection is asked once a distinct directory in one hook
    call and again in the next: the walls' rules ask it of every judged
    path, and the detection of one call is the call's own — a memo that
    outlived the call would answer the second call by the first's tree."""
    import vsdd.project as project_module
    from vsdd.hooks import model as model_module

    proj = rule_projects.story_project(tmp_path, story="S-9.12")
    calls: list[str] = []
    real = project_module.detect

    def counting(directory):
        calls.append(str(directory))
        return real(directory)

    monkeypatch.setattr(project_module, "detect", counting)
    env = base_env(proj.root)
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(proj.root)
    directory = str(proj.root / ".worktrees" / "S-9.12")

    first = model_module.Ctx(payload, env, "gate", str(proj.root))
    assert first.story_at(directory) == "S-9.12"
    asked = len(calls)
    assert first.story_at(directory) == "S-9.12"
    assert len(calls) == asked, "the second question of one call walked again"

    second = model_module.Ctx(dict(payload), dict(env), "gate", str(proj.root))
    assert second.story_at(directory) == "S-9.12"
    assert len(calls) > asked, "the next call answered by the first call's tree"


# --- the spike question's memo and the memos' keys (co-final-product-304-r2-C2-1) ---


def test_the_spike_detection_is_kept_for_one_call_alone(tmp_path, monkeypatch):
    """The spike question's memo beside the story's
    (co-final-product-304-r2-C2-1): asked once a distinct directory in one
    hook call and again in the next, and each directory of one call gets its
    own answer — a spike's worktree is in a spike, the project's root is
    not, whichever is asked first."""
    import vsdd.project as project_module
    from vsdd.hooks import model as model_module

    proj = rule_projects.story_project(tmp_path, story="S-9.13")
    spike = proj.root / ".worktrees" / "spike-probe"
    spike.mkdir(parents=True)
    calls: list[str] = []
    real = project_module.detect

    def counting(directory):
        calls.append(str(directory))
        return real(directory)

    monkeypatch.setattr(project_module, "detect", counting)
    env = base_env(proj.root)
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(proj.root)

    first = model_module.Ctx(payload, env, "gate", str(proj.root))
    assert first.spike_at(str(spike)) is True
    assert first.spike_at(str(proj.root)) is False
    asked = len(calls)
    assert first.spike_at(str(spike)) is True
    assert first.spike_at(str(proj.root)) is False
    assert len(calls) == asked, "the second question of one call walked again"

    second = model_module.Ctx(dict(payload), dict(env), "gate", str(proj.root))
    assert second.spike_at(str(proj.root)) is False
    assert second.spike_at(str(spike)) is True
    assert len(calls) > asked, "the next call answered by the first call's tree"


def test_one_call_answers_each_directory_and_each_place_by_itself(tmp_path):
    """The memos of one hook call are keyed by what is asked: the story of
    two directories, and the classes of one path asked from two places — a
    file in the story's worktree is ``own-worktree`` asked from that
    worktree and not asked from the project's root."""
    from vsdd.hooks import model as model_module

    proj = rule_projects.story_project(tmp_path, story="S-9.14")
    env = base_env(proj.root)
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(proj.root)
    ctx = model_module.Ctx(payload, env, "gate", str(proj.root))
    worktree = proj.root / ".worktrees" / "S-9.14"

    assert ctx.story_at(str(worktree)) == "S-9.14"
    assert ctx.story_at(str(proj.root)) is None
    assert ctx.story_at(str(worktree)) == "S-9.14"

    path = str(worktree / "src" / "x.py")
    inside = ctx.classes_of(path, where=str(worktree))
    outside = ctx.classes_of(path, where=str(proj.root))
    assert "own-worktree" in inside, inside
    assert "own-worktree" not in outside, outside
    assert ctx.classes_of(path, where=str(worktree)) == inside


def test_a_bare_name_before_a_name_character_is_read_as_its_literal():
    """ORCH-2115: a reference's name ends where a shell ends it — at a
    closing quote or before a backslash — so a word whose quotes the word's
    own reading took off (`"$X"out`) is read through the name beside the
    letters that follow it, where the longer spelling read nothing."""
    threaded = thread_names(parse('X=.factory/hold; cat "$X"out/HS-001.md', '/proj'))
    found = reads.read_targets(threaded.segments[1], "")
    assert "/proj/.factory/holdout/HS-001.md" in found, found
    # the digit and the underscore do the same
    threaded = thread_names(parse('X=/etc/rc; cat "$X"5.d/README', '/proj'))
    found = reads.read_targets(threaded.segments[1], "")
    assert "/etc/rc5.d/README" in found, found
    # where the whole spelling is assigned too, both readings stand: the
    # whole name's and the quote-ended one
    threaded = thread_names(parse('Xout=/w; X=/v; cat "$Xout"', '/proj'))
    found = reads.read_targets(threaded.segments[2], "")
    assert "/w" in found, found
    assert "/vout" in found, found
