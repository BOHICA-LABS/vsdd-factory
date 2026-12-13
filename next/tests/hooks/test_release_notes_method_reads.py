"""The round co-final-product-295 (ORCH-1537): the release-notes method reads
its range in HEAD's own history and in HEAD forms.

The method's steps once told the technical writer to "read the commits of the
range with git's read commands"; a release-notes story names a range by a tag,
a version or an id, and the holdout's git wall (the unit
fix-holdout-git-wall, joined after this round) refuses exactly such a range
for a caller walled from the holdout (read-walls/class_denied: "names a
revision other than HEAD"), while every HEAD form passes. The method now
names, and this file holds it to: the decorated first-parent log, in which the
story's tag, id or branch is found; the first-parent count that turns it into
a `HEAD~<k>` form; the range read as `HEAD~<k>..HEAD` or
`HEAD~<a>..HEAD~<b>` by the read forms of the wall's granted families; the
`HEAD~<a>^2~<b>` address of a commit on a merged side branch; and, beside the
blocked case of a story that names no range, the blocked case of a range that
stands nowhere in that listing. No spelling that names a tag, an id or a
branch inside the range stands in the method, and `describe --tags` is named
nowhere.

The second pass (co-final-product-295-r2, 2026-12-08): the plain decorated
listing with each commit's parents (`git -C <worktree> log --format='%h %p%d
%s' -<n>`), in which the tag of a merged side branch stands and the merge
that holds a name is told by its two parent ids; the listing's end, told by
its count, and the read on behind `--skip=<n>`; the blocked case written on
HEAD's own history, read to the first commit, so a tag on a merged side
branch and a tag past the count are no longer answered `blocked`; and
::_World.fire answers the hook entry's exit code beside the decision, so the
forms test sees a refusal: a blocked call is a nonzero exit of the entry with
nothing on standard output, and reads here as no decision no longer.

Each backticked spelling the method names is held as a list here and is played
through the real hook entry with the whole shipped registry, as the technical
writer in a story worktree of the test's own world, to get no refusal on this
tree (measured on the base 9e0f4ea0, 2026-12-08: every named form is allowed
or unanswered, never denied; the lay of the wall over this tree is the
joining unit's bound, and the forms must pass there too).

The third pass (co-final-product-295-r2-2, 2026-12-08): no line of the method
moves. The text tests hold the two counting clauses step 2 gained -- the
read-on count "a line's `<k>` there being its number of lines above it plus
`<n>`" and the side listing's "<b> is the number of lines above the name" --
since ::_World._head_form_of counts in its own code and reads none of the
method's text; every played answer is judged by ::_meets_no_refusal (the
entry ended 0, the answer neither denies nor refuses), with the control
holding the judge over the answer a blinded reader gives; and the walk
asserts the shape of every form it builds (^2 hops per tag, k past the first
count), so a world whose release is merged with a fast-forward -- no merge
holds the side branch, no second level remains -- reads red.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import unittest
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.tree import ROOT

METHOD = ROOT / "plugins" / "vsdd-factory" / "methods" / "release-notes.md"

#: The backticked spellings the method's steps name, each paired with the
#: concrete command played through the real hook entry. Every backticked
#: `git -C <worktree> ...` span of the method stands here, so a span added to
#: the method without a played form is loud.
FORMS = (
    ("git -C <worktree> log --oneline --decorate --first-parent -<n>",
     "git -C '{wt}' log --oneline --decorate --first-parent -50"),
    ("git -C <worktree> log --format='%h %p%d %s' -<n>",
     "git -C '{wt}' log --format='%h %p%d %s' -50"),
    ("git -C <worktree> log --oneline --decorate --first-parent HEAD~<a>^2 -<n>",
     "git -C '{wt}' log --oneline --decorate --first-parent HEAD~3^2 -50"),
    ("git -C <worktree> log --oneline --decorate --first-parent --skip=<n> -<n>",
     "git -C '{wt}' log --oneline --decorate --first-parent --skip=2 -50"),
    ("git -C <worktree> log --oneline HEAD~<a>..HEAD~<b>",
     "git -C '{wt}' log --oneline HEAD~5..HEAD~2"),
    ("git -C <worktree> log --stat HEAD~<a>..HEAD~<b>",
     "git -C '{wt}' log --stat HEAD~5..HEAD~2"),
    ("git -C <worktree> diff --stat HEAD~<a>..HEAD~<b>",
     "git -C '{wt}' diff --stat HEAD~5..HEAD~2"),
    # the git sentence the Inputs line carries since ORCH-2576 (round
    # co-final-product-505): the head's id as it stands, and the teaching
    # span's one concrete command for every verb the sentence names as read,
    # in the spellings GIT_FORMS of test_method_command_spelling_permits
    # holds; each is played below as the technical writer (ORCH-1537's way).
    ("git -C <worktree> log -1 --format=%H",
     "git -C '{wt}' log -1 --format=%H"),
    ("git -C <worktree> <verb> ...",
     "git -C '{wt}' add src/stats.py"),
    ("git -C <worktree> <verb> ...",
     "git -C '{wt}' commit -m story-leg"),
    ("git -C <worktree> <verb> ...",
     "git -C '{wt}' status --short"),
    ("git -C <worktree> <verb> ...",
     "git -C '{wt}' diff"),
    ("git -C <worktree> <verb> ...",
     "git -C '{wt}' log -1 --format=%H"),
    ("git -C <worktree> <verb> ...",
     "git -C '{wt}' rm src/stats.py"),
    ("git -C <worktree> <verb> ...",
     "git -C '{wt}' mv src/stats.py src/stats2.py"),
    ("git -C <worktree> <verb> ...",
     "git -C '{wt}' restore src/stats.py"),
)

#: The six refused spellings of the finding: on a lay of the holdout's git
#: wall each is read-walls/class_denied for the technical writer ("names a
#: revision other than HEAD"); the method names none of them, in no form.
REFUSED_SPELLINGS = (
    "git -C <worktree> log --oneline v0.1.0..HEAD",
    "git -C <worktree> log --oneline v0.1.0..v0.2.0",
    "git -C <worktree> diff --stat v0.1.0..HEAD",
    "git -C <worktree> show --stat v0.2.0",
    "git -C <worktree> log --oneline <id>..HEAD",
    "git -C <worktree> log --oneline <branch>..HEAD",
)

#: A spelling the wall always refuses, measured beside the forms: never named.
NEVER_NAMED = ("git -C <worktree> describe --tags", "describe --tags HEAD")

#: The 32 forms of the method's seven spans with the numbers of the second
#: pass's report (co-final-product-295-r2, the-spans-on-the-three-trees.txt):
#: m01-m25 spell the worktree's path quoted, u01-u07 leave it bare. Measured
#: on the base a5bc8c05 through the real hook entry on 2026-12-08: 28 asked,
#: 4 were approved (the plain listing with a count) and none was refused, the
#: same for the technical writer, the implementer and the main session. The
#: widening ORCH-1579 rules (the ruling L-1 with the sentence of 11:20) makes
#: every one of them read `allow`.
R2_GRID = (
    ("m01", "git -C '{wt}' log --oneline --decorate --first-parent -50"),
    ("m02", "git -C '{wt}' log --oneline --decorate --first-parent -200"),
    ("m03", "git -C '{wt}' log --oneline --decorate --first-parent --skip=50 -50"),
    ("m04", "git -C '{wt}' log --oneline --decorate --first-parent --skip=200 -200"),
    ("m05", "git -C '{wt}' log --format='%h %p%d %s' -50"),
    ("m06", "git -C '{wt}' log --format='%h %p%d %s' -200"),
    ("m07", "git -C '{wt}' log --format='%h %p%d %s' -1000"),
    ("m08", "git -C '{wt}' log --format='%h %p%d %s' --skip=50 -50"),
    ("m09", "git -C '{wt}' log --oneline --decorate --first-parent HEAD~7^2 -50"),
    ("m10", "git -C '{wt}' log --oneline --decorate --first-parent HEAD~2^2 -50"),
    ("m11", "git -C '{wt}' log --oneline --decorate --first-parent HEAD~7^2 --skip=50 -50"),
    ("m12", "git -C '{wt}' log --oneline --decorate --first-parent HEAD~7^2~1^2 -50"),
    ("m13", "git -C '{wt}' log --oneline HEAD~9..HEAD"),
    ("m14", "git -C '{wt}' log --stat HEAD~9..HEAD"),
    ("m15", "git -C '{wt}' diff --stat HEAD~9..HEAD"),
    ("m16", "git -C '{wt}' log --oneline HEAD~9..HEAD~5"),
    ("m17", "git -C '{wt}' log --stat HEAD~9..HEAD~5"),
    ("m18", "git -C '{wt}' diff --stat HEAD~9..HEAD~5"),
    ("m19", "git -C '{wt}' log --oneline HEAD~9..HEAD~7^2"),
    ("m20", "git -C '{wt}' log --stat HEAD~7^2~1..HEAD~5"),
    ("m21", "git -C '{wt}' diff --stat HEAD~5..HEAD~2^2"),
    ("m22", "git -C '{wt}' log --oneline HEAD~7^2~1..HEAD~7^2~0"),
    ("m23", "git -C '{wt}' log --oneline HEAD~9..HEAD~7^2~1^2"),
    ("m24", "git -C '{wt}' log --stat HEAD~9..HEAD~7^2~1^2~0"),
    ("m25", "git -C '{wt}' diff --stat HEAD~9..HEAD~7^2~1^2"),
    ("u01", "git -C {wt} log --oneline --decorate --first-parent -50"),
    ("u02", "git -C {wt} log --format='%h %p%d %s' -50"),
    ("u03", "git -C {wt} log --oneline --decorate --first-parent HEAD~7^2 -50"),
    ("u04", "git -C {wt} log --oneline --decorate --first-parent --skip=50 -50"),
    ("u05", "git -C {wt} log --oneline HEAD~9..HEAD~5"),
    ("u06", "git -C {wt} log --stat HEAD~9..HEAD~7^2"),
    ("u07", "git -C {wt} diff --stat HEAD~5..HEAD~2^2"),
)

#: The bound of the same ruling: the forms outside the ruled widening, each
#: paired with the answer this tree gives — a word that only begins like a
#: HEAD form, a decorated or counted option carrying a value the rows do not
#: take, beside the approved calls of the base. The measure's base is the
#: tree this pass stands on — the unit's label seal replayed onto the stack's
#: top, where the holdout's git wall stands (not a5bc8c05, which had no
#: wall): a row whose wanted answer is ``refused`` carries the wall's own
#: answer (read-walls/class_denied, exit 10) for a call the permit would
#: approve, and ``None`` still asks the person. The permitted directions and
#: no other: no form of this list may turn from asked to allowed, and none
#: from allowed to asked.
R2_BOUND = (
    ("git -C '{wt}' log --oneline HEAD~1..other-branch", "refused"),
    ("git -C '{wt}' log --first-parent=1 -50", None),
    ("git -C '{wt}' log --decorate-refs=refs/tags/x -50", None),
    ("git -C '{wt}' log --skip=x -50", None),
    ("git -C '{wt}' log --skip=1 -50", "allow"),
    ("git -C '{wt}' log --oneline 'HEAD~1;rm' -50", "refused"),
    ("git -C '{wt}' log --oneline 'HEAD~$(x)' -50", "refused"),
    ("git -C '{wt}' log --oneline HEAD@{1} -50", "refused"),
    ("git -C '{wt}' log --oneline HEAD:path -50", "allow"),
    ("git -C '{wt}' log --oneline 'HEAD^{tree}' -50", "refused"),
    ("git -C '{wt}' log --skip='1;rm' -50", None),
    ("git -C '{wt}' log --skip='$(x)' -50", "refused"),
    ("git -C '{wt}' diff --stat HEAD~5 HEAD~2", "allow"),
    ("git -C '{wt}' log --oneline v0.1.0..HEAD", "refused"),
    # the second pass of the round (2026-12-08), the bound held beside the
    # widening's own forms: a quoted-prefix word under the two wide rows, a
    # hop-run past the ruled depth (`HEAD~<a>^2~<b>^2~<c>` is the deepest
    # form), a wide word as a pathspec after `--` -- the wall refuses the
    # quoted-prefix words' calls and asks the person for the rest
    ("git -C '{wt}' log --oneline a~=\"b\"", "refused"),
    ("git -C '{wt}' log --oneline x=~:=\"y\"", "refused"),
    ("git -C '{wt}' diff --stat a~=\"b\"", "refused"),
    ("git -C '{wt}' diff --stat ^x=\"y\"", "refused"),
    ("git -C '{wt}' log --oneline HEAD~1^2~1^2~1^2~1 -50", None),
    ("git -C '{wt}' log --oneline HEAD~1^2~1^2~1^2 -50", None),
    ("git -C '{wt}' log --oneline HEAD~1^2~1^2~1^2~1^2~1^2~1 -50", None),
    ("git -C '{wt}' log --oneline HEAD~2^2~0..HEAD~1^2~1^2~1^2~1", None),
    ("git -C '{wt}' log --oneline -- HEAD~1", None),
    ("git -C '{wt}' log --oneline -- ~=\"x\"", None),
    # the count is ASCII digits alone (the r2 pass, co-final-product-342-C2-1):
    # a `--skip` whose quoted value holds a digit that is not ASCII — the
    # Arabic-Indic three, the Thai three, the fullwidth five — is no option
    # of the row and asks; the ASCII spellings beside them keep their permit
    ("git -C '{wt}' log --skip='٣' -50", None),
    ("git -C '{wt}' log --skip='๓' -50", None),
    ("git -C '{wt}' log --skip='５' -50", None),
    ("git -C '{wt}' log --skip=007 -50", "allow"),
    ("git -C '{wt}' log --oneline --skip='5' -5", "allow"),
)

#: Other rows beside the two the ruling widens: the read of `cat`, the
#: `status` and `add` rows, each answering on the base as it answers still.
#: The reader's widening never reaches them (measured on the base a5bc8c05,
#: 2026-12-08: each of these asked, and each asks still). The second pass of
#: the round (2026-12-08) holds the alphabet's own bound beside them: a `~`
#: or `^` reaches no quoted literal's bare prefix and no program word, so the
#: forms whose operand only begins like a word ask again, as on the base
#: (a first reading took them for `allow`; the reader answers ``None`` for
#: every one of them).
R2_OTHER_ROWS = (
    ("cat HEAD~1", None),
    ("git -C '{wt}' status HEAD~1", None),
    ("git -C '{wt}' add HEAD~1", None),
    ("git -C '{wt}' status --short", "allow"),
    ("cat a~=\"b\"", None),
    ("cat ~=\"x\"", None),
    ("cat ^x=\"y\"", None),
    ("cat x=~:=\"y\"", None),
    ("cat HEAD~1=\"x\"", None),
    ("ls ~=\"x\"", None),
    ("head -n 5 x=~:=\"y\"", None),
    ("wc -l ^x=\"y\"", None),
    ("rg x ~=\"x\"", None),
    ("git -C '{wt}' status a~=\"b\"", None),
    ("git -C '{wt}' status ^x=\"y\"", None),
    ("git -C '{wt}' add ^x=\"y\"", None),
    ("git -C '{wt}' add a~=\"b\"", None),
    ("git -C '{wt}' add x=~:=\"y\"", None),
)

#: The class walk (the r2 ruling, R3): every near-miss word of the round
#: report's lists M, X and Q as an operand of `log` and of `diff`, with the
#: answer this tree gives each — the base's own answer, the report's corpus
#: oracle agreeing on every cell (measured through the real hook entry on the
#: pass's tree, 2026-12-08). `ask` is the no-decision that asks the person.
CLASS_OPERANDS = (
    ('HEAD^', 'ask', 'ask'),
    ('HEAD^1', 'ask', 'ask'),
    ('HEAD^2', 'ask', 'ask'),
    ('HEAD~', 'ask', 'ask'),
    ('HEAD~~', 'ask', 'ask'),
    ('HEAD~1~2', 'ask', 'ask'),
    ('HEAD^^', 'ask', 'ask'),
    ('HEAD~1^3', 'ask', 'ask'),
    ('HEAD~1^', 'ask', 'ask'),
    ('HEAD~1^2^2', 'ask', 'ask'),
    ('HEAD~-1', 'refused', 'refused'),
    ('HEAD~1...HEAD~2', 'ask', 'ask'),
    ('..HEAD~1', 'ask', 'ask'),
    ('HEAD~1..', 'ask', 'ask'),
    ('HEAD~1..HEAD~2..HEAD~3', 'refused', 'refused'),
    ('head~1', 'refused', 'refused'),
    ('Head~1', 'refused', 'refused'),
    ('HEAD~1^2~1^2~1^2', 'ask', 'ask'),
    ('HEAD~1^2~1^2~1^2~1', 'ask', 'ask'),
    ('HEAD~1^2~1^2~1^2~1^2~1', 'ask', 'ask'),
    ('ORIG_HEAD~1', 'refused', 'refused'),
    ('FETCH_HEAD~1', 'refused', 'refused'),
    ('main~1', 'refused', 'refused'),
    ('v0.1.0~1', 'refused', 'refused'),
    ('v0.1.0^', 'refused', 'refused'),
    ('@~1', 'refused', 'refused'),
    ('HEAD~1:path', 'ask', 'ask'),
    ('HEAD~1:c1.txt', 'ask', 'ask'),
    ('HEAD~1/x', 'refused', 'refused'),
    ('x/HEAD~1', 'refused', 'refused'),
    ('./HEAD~1', 'refused', 'refused'),
    ('~HEAD', 'refused', 'refused'),
    ('~/x', 'refused', 'refused'),
    ('~root/x', 'refused', 'refused'),
    ('~', 'refused', 'refused'),
    ('^', 'refused', 'refused'),
    ('~1', 'refused', 'refused'),
    ('^2', 'refused', 'refused'),
    ('^HEAD', 'ask', 'ask'),
    ('^HEAD~1', 'ask', 'ask'),
    ('HEAD~1^@', 'refused', 'refused'),
    ('HEAD~1^0', 'ask', 'ask'),
    ('-HEAD~1', 'ask', 'ask'),
    ('--HEAD~1', 'ask', 'ask'),
    ('HEAD~1=x', 'refused', 'refused'),
    ('x=HEAD~1', 'refused', 'refused'),
    ('HEAD~1,HEAD~2', 'refused', 'refused'),
    ('HEAD~1+', 'refused', 'refused'),
    ('HEAD~1..other-branch', 'refused', 'refused'),
    ('other-branch..HEAD~1', 'refused', 'refused'),
    ('HEAD~1..v0.1.0', 'refused', 'refused'),
    ('v0.1.0..HEAD~1', 'refused', 'refused'),
    ('HEAD~1.', 'refused', 'refused'),
    ('.HEAD~1', 'refused', 'refused'),
    ('HEAD~1%', 'refused', 'refused'),
    ('HEAD~1@', 'refused', 'refused'),
    ('HEAD~1_', 'refused', 'refused'),
    ('HEAD~1:', 'ask', 'ask'),
    ('HEAD~1^2~', 'ask', 'ask'),
    ('HEAD~1^2~1^', 'ask', 'ask'),
    ('HEAD~1^2~1^2~', 'ask', 'ask'),
    ('HEAD~1..HEAD^', 'ask', 'ask'),
    ('HEAD^..HEAD~1', 'ask', 'ask'),
    ('HEADS~1', 'refused', 'refused'),
    ('XHEAD~1', 'refused', 'refused'),
    ('HEAD~1X', 'refused', 'refused'),
    ('HEAD~1^2~1^2~1~1', 'ask', 'ask'),
    ('HEAD~1^1', 'ask', 'ask'),
    ('HEAD~1^22', 'ask', 'ask'),
    ('HEAD~x', 'refused', 'refused'),
    ('HEAD~1^2~x', 'refused', 'refused'),
    ('refs/heads/main~1', 'refused', 'refused'),
    ('HEAD~1^2~1^2~1..HEAD~1^2~1^2~1^2', 'ask', 'ask'),
    ('HEAD@{1}', 'refused', 'refused'),
    ('HEAD^{tree}', 'refused', 'refused'),
    ('HEAD~1;rm', 'ask', 'ask'),
    ('HEAD~$(x)', 'refused', 'refused'),
    ('HEAD~1!', 'refused', 'refused'),
    ('HEAD~1*', 'refused', 'refused'),
    ('HEAD~1?', 'refused', 'refused'),
    ('HEAD~1\\', 'refused', 'ask'),
    ('HEAD~٣', 'refused', 'refused'),
    ('HEAD~１', 'refused', 'refused'),
    ('HEAD~1\u200b', 'refused', 'refused'),
    ('HEAD~1`x`', 'refused', 'refused'),
    ('HEAD~1>x', 'ask', 'ask'),
    ('HEAD~1<x', 'ask', 'ask'),
    ('HEAD~1&', 'ask', 'ask'),
    ('HEAD~1#', 'refused', 'refused'),
    ('HEAD~1(', 'ask', 'ask'),
    ('HEAD~[1]', 'refused', 'refused'),
    ('$HEAD~1', 'refused', 'refused'),
    ('HEAD~${n}', 'refused', 'refused'),
    ('HEAD~1"x"', 'refused', 'refused'),
    ('"x"HEAD~1', 'refused', 'refused'),
    ("HEAD~1'x'", 'refused', 'refused'),
    ("'x'HEAD~1", 'refused', 'refused'),
    ('HEAD~1=""', 'refused', 'refused'),
    ('a~="b"', 'refused', 'refused'),
    ('~="x"', 'refused', 'refused'),
    ('^x="y"', 'refused', 'refused'),
    ('x=~:="y"', 'refused', 'refused'),
    ('HEAD~1="x"', 'refused', 'refused'),
    ("x='HEAD~1'", 'refused', 'refused'),
    ('x="HEAD~1"', 'refused', 'refused'),
    ("'HEAD~1'", 'allow', 'allow'),
    ('"HEAD~1"', 'allow', 'allow'),
    ("'HEAD~1..HEAD'", 'allow', 'allow'),
    ('"HEAD~1^2"', 'allow', 'allow'),
    ("'HEAD~1;rm'", 'refused', 'refused'),
    ("'HEAD~$(x)'", 'refused', 'refused'),
    ("'HEAD^{tree}'", 'refused', 'refused'),
    ("'HEAD@{1}'", 'refused', 'refused'),
    ("'^HEAD~1'", 'allow', 'allow'),
    ("'~/x'", 'refused', 'refused'),
    ("HEAD~1''", 'ask', 'ask'),
    ("''HEAD~1", 'ask', 'ask'),
    ("a~='b'", 'refused', 'refused'),
    ("~='x'", 'refused', 'refused'),
    ("^x='y'", 'refused', 'refused'),
    ("HEAD~1='x'", 'refused', 'refused'),
    ("'HEAD~٣'", 'refused', 'refused'),
    ('"HEAD~１"', 'refused', 'refused'),
)

#: The near-miss flags of the report's list UF under `log`, each with the
#: answer this tree gives.
CLASS_LOG_FLAGS = (
    ('--decorate=short', 'ask'),
    ('--decorate=full', 'ask'),
    ('--decorate=no', 'ask'),
    ('--no-decorate', 'ask'),
    ('--decorate-refs=refs/tags/x', 'ask'),
    ('--decorate-refs-exclude=x', 'ask'),
    ('--first-parent=1', 'ask'),
    ('--first-parent=x', 'ask'),
    ('--no-first-parent', 'ask'),
    ('--first-parents', 'ask'),
    ('--decorated', 'ask'),
    ('--skip', 'ask'),
    ('--skip=', 'ask'),
    ('--skip=x', 'ask'),
    ('--skip=-1', 'ask'),
    ('--skip=+1', 'ask'),
    ('--skip=1x', 'ask'),
    ('--skip=0x10', 'ask'),
    ('--skip=1.5', 'ask'),
    ('--skip=1,2', 'ask'),
    ('--skip=1:2', 'ask'),
    ('--skip=1/2', 'ask'),
    ('--skip=5=5', 'ask'),
    ('--Skip=5', 'ask'),
    ('--SKIP=5', 'ask'),
    ('--skip5', 'ask'),
    ('-skip=5', 'ask'),
    ('--skip=١', 'ask'),
    ("--skip='٣'", 'ask'),
    ("--skip='５'", 'ask'),
    ('--skip="٣"', 'ask'),
    ("'--skip=٣'", 'ask'),
    ("--skip='1;rm'", 'ask'),
    ("--skip='$(x)'", 'refused'),
    ("--skip='1 2'", 'ask'),
    ("--skip=''", 'ask'),
    ('--skip=""', 'ask'),
    ("--skip='x'", 'ask'),
    ("--skip='-1'", 'ask'),
    ('--skip=5~', 'ask'),
    ('--skip=HEAD~1', 'ask'),
    ('--skip-worktree', 'ask'),
    ('--max-count=٣', 'ask'),
    ("--max-count='٣'", 'allow'),
    ('--decorate~', 'ask'),
    ('--first-parent^2', 'ask'),
)

#: The three flags the widening gave `log`, under every other subcommand of
#: the tables GIT and GIT_READ, each with the answer this tree gives.
CLASS_SUB_FLAGS = (
    ('add', '--decorate', 'ask'),
    ('commit', '--decorate', 'refused'),
    ('rm', '--decorate', 'ask'),
    ('mv', '--decorate', 'ask'),
    ('restore', '--decorate', 'ask'),
    ('status', '--decorate', 'ask'),
    ('diff', '--decorate', 'ask'),
    ('show', '--decorate', 'ask'),
    ('rev-parse', '--decorate', 'ask'),
    ('rev-list', '--decorate', 'ask'),
    ('ls-files', '--decorate', 'ask'),
    ('ls-tree', '--decorate', 'ask'),
    ('blame', '--decorate', 'ask'),
    ('grep', '--decorate', 'ask'),
    ('shortlog', '--decorate', 'ask'),
    ('branch', '--decorate', 'refused'),
    ('tag', '--decorate', 'ask'),
    ('remote', '--decorate', 'ask'),
    ('stash', '--decorate', 'refused'),
    ('worktree', '--decorate', 'refused'),
    ('cat-file', '--decorate', 'ask'),
    ('describe', '--decorate', 'ask'),
    ('merge-base', '--decorate', 'ask'),
    ('add', '--first-parent', 'ask'),
    ('commit', '--first-parent', 'refused'),
    ('rm', '--first-parent', 'ask'),
    ('mv', '--first-parent', 'ask'),
    ('restore', '--first-parent', 'ask'),
    ('status', '--first-parent', 'ask'),
    ('diff', '--first-parent', 'ask'),
    ('show', '--first-parent', 'ask'),
    ('rev-parse', '--first-parent', 'ask'),
    ('rev-list', '--first-parent', 'allow'),
    ('ls-files', '--first-parent', 'ask'),
    ('ls-tree', '--first-parent', 'ask'),
    ('blame', '--first-parent', 'ask'),
    ('grep', '--first-parent', 'ask'),
    ('shortlog', '--first-parent', 'ask'),
    ('branch', '--first-parent', 'refused'),
    ('tag', '--first-parent', 'ask'),
    ('remote', '--first-parent', 'ask'),
    ('stash', '--first-parent', 'refused'),
    ('worktree', '--first-parent', 'refused'),
    ('cat-file', '--first-parent', 'ask'),
    ('describe', '--first-parent', 'ask'),
    ('merge-base', '--first-parent', 'ask'),
    ('add', '--skip=5', 'ask'),
    ('commit', '--skip=5', 'refused'),
    ('rm', '--skip=5', 'ask'),
    ('mv', '--skip=5', 'ask'),
    ('restore', '--skip=5', 'ask'),
    ('status', '--skip=5', 'ask'),
    ('diff', '--skip=5', 'ask'),
    ('show', '--skip=5', 'ask'),
    ('rev-parse', '--skip=5', 'ask'),
    ('rev-list', '--skip=5', 'ask'),
    ('ls-files', '--skip=5', 'ask'),
    ('ls-tree', '--skip=5', 'ask'),
    ('blame', '--skip=5', 'ask'),
    ('grep', '--skip=5', 'ask'),
    ('shortlog', '--skip=5', 'ask'),
    ('branch', '--skip=5', 'refused'),
    ('tag', '--skip=5', 'ask'),
    ('remote', '--skip=5', 'ask'),
    ('stash', '--skip=5', 'refused'),
    ('worktree', '--skip=5', 'refused'),
    ('cat-file', '--skip=5', 'ask'),
    ('describe', '--skip=5', 'ask'),
    ('merge-base', '--skip=5', 'ask'),
)

#: A HEAD-form word in every other place: under every other subcommand of
#: the tables GIT and GIT_READ, under every program of the table READ, and
#: as the word behind another program's name (`cat log HEAD~1`), each with
#: the answer this tree gives.
CLASS_HEAD_FORM_POSITIONS = (
    ("git", 'add', 'HEAD~1', 'ask'),
    ("git", 'commit', 'HEAD~1', 'ask'),
    ("git", 'rm', 'HEAD~1', 'ask'),
    ("git", 'mv', 'HEAD~1', 'ask'),
    ("git", 'restore', 'HEAD~1', 'ask'),
    ("git", 'status', 'HEAD~1', 'ask'),
    ("git", 'diff', 'HEAD~1', 'allow'),
    ("git", 'show', 'HEAD~1', 'ask'),
    ("git", 'rev-parse', 'HEAD~1', 'ask'),
    ("git", 'rev-list', 'HEAD~1', 'ask'),
    ("git", 'ls-files', 'HEAD~1', 'ask'),
    ("git", 'ls-tree', 'HEAD~1', 'ask'),
    ("git", 'blame', 'HEAD~1', 'ask'),
    ("git", 'grep', 'HEAD~1', 'ask'),
    ("git", 'shortlog', 'HEAD~1', 'ask'),
    ("git", 'branch', 'HEAD~1', 'refused'),
    ("git", 'tag', 'HEAD~1', 'refused'),
    ("git", 'remote', 'HEAD~1', 'refused'),
    ("git", 'stash', 'HEAD~1', 'refused'),
    ("git", 'worktree', 'HEAD~1', 'refused'),
    ("git", 'cat-file', 'HEAD~1', 'ask'),
    ("git", 'describe', 'HEAD~1', 'ask'),
    ("git", 'merge-base', 'HEAD~1', 'ask'),
    ("read", 'ls', 'HEAD~1', 'ask'),
    ("read", 'cat', 'HEAD~1', 'ask'),
    ("read", 'head', 'HEAD~1', 'ask'),
    ("read", 'tail', 'HEAD~1', 'ask'),
    ("read", 'wc', 'HEAD~1', 'ask'),
    ("read", 'grep', 'HEAD~1', 'ask'),
    ("read", 'rg', 'HEAD~1', 'ask'),
    ("read", 'find', 'HEAD~1', 'ask'),
    ("git", 'add', 'HEAD~9..HEAD', 'ask'),
    ("git", 'commit', 'HEAD~9..HEAD', 'ask'),
    ("git", 'rm', 'HEAD~9..HEAD', 'ask'),
    ("git", 'mv', 'HEAD~9..HEAD', 'ask'),
    ("git", 'restore', 'HEAD~9..HEAD', 'ask'),
    ("git", 'status', 'HEAD~9..HEAD', 'ask'),
    ("git", 'diff', 'HEAD~9..HEAD', 'allow'),
    ("git", 'show', 'HEAD~9..HEAD', 'ask'),
    ("git", 'rev-parse', 'HEAD~9..HEAD', 'ask'),
    ("git", 'rev-list', 'HEAD~9..HEAD', 'ask'),
    ("git", 'ls-files', 'HEAD~9..HEAD', 'ask'),
    ("git", 'ls-tree', 'HEAD~9..HEAD', 'ask'),
    ("git", 'blame', 'HEAD~9..HEAD', 'ask'),
    ("git", 'grep', 'HEAD~9..HEAD', 'ask'),
    ("git", 'shortlog', 'HEAD~9..HEAD', 'ask'),
    ("git", 'branch', 'HEAD~9..HEAD', 'refused'),
    ("git", 'tag', 'HEAD~9..HEAD', 'refused'),
    ("git", 'remote', 'HEAD~9..HEAD', 'refused'),
    ("git", 'stash', 'HEAD~9..HEAD', 'refused'),
    ("git", 'worktree', 'HEAD~9..HEAD', 'refused'),
    ("git", 'cat-file', 'HEAD~9..HEAD', 'ask'),
    ("git", 'describe', 'HEAD~9..HEAD', 'ask'),
    ("git", 'merge-base', 'HEAD~9..HEAD', 'ask'),
    ("read", 'ls', 'HEAD~9..HEAD', 'ask'),
    ("read", 'cat', 'HEAD~9..HEAD', 'ask'),
    ("read", 'head', 'HEAD~9..HEAD', 'ask'),
    ("read", 'tail', 'HEAD~9..HEAD', 'ask'),
    ("read", 'wc', 'HEAD~9..HEAD', 'ask'),
    ("read", 'grep', 'HEAD~9..HEAD', 'ask'),
    ("read", 'rg', 'HEAD~9..HEAD', 'ask'),
    ("read", 'find', 'HEAD~9..HEAD', 'ask'),
    ("behind", 'ls', 'HEAD~1', 'ask'),
    ("behind", 'cat', 'HEAD~1', 'ask'),
    ("behind", 'head', 'HEAD~1', 'ask'),
    ("behind", 'tail', 'HEAD~1', 'ask'),
    ("behind", 'wc', 'HEAD~1', 'ask'),
    ("behind", 'grep', 'HEAD~1', 'ask'),
    ("behind", 'rg', 'HEAD~1', 'ask'),
    ("behind", 'find', 'HEAD~1', 'ask'),
)

SPAN_RE = re.compile(r"`(git -C <worktree>[^`\n]+)`")

BLOCKED_SENTENCE = (
    "A range one of whose ends stands neither in step 2's first-parent "
    "listing nor in its plain listing, each read to the history's first "
    "commit, is not in the worktree's history: `blocked`, naming the range "
    "and that it is not in the worktree's history."
)

COUNT_FRAGMENT = "the number of lines above it in the first-parent listing"

PLAIN_LISTING_SPAN = "git -C <worktree> log --format='%h %p%d %s' -<n>"
SIDE_LISTING_SPAN = "git -C <worktree> log --oneline --decorate --first-parent HEAD~<a>^2 -<n>"
SKIP_SPAN = "git -C <worktree> log --oneline --decorate --first-parent --skip=<n> -<n>"

#: The method's first count, read off its first listing (`-50`): the one
#: number the walk is given besides the tag's name; every position is read
#: off the listings the method names, none handed to the walk.
FIRST_COUNT = 50

HASH_TOKEN = re.compile(r"[0-9a-f]{7,}$")


def _method_text() -> str:
    return METHOD.read_text(encoding="utf-8")


def _parse_listing(output: str):
    """The lines of a listing as the method reads them: the commit's short
    id, the parent ids (an empty `%p` renders none), the decorations and the
    subject. A line's parents are its run of hash-shaped tokens before the
    decorations; the world's subjects are no hash shapes."""
    lines = []
    for line in output.splitlines():
        if not line.strip():
            continue
        sha, _, rest = line.partition(" ")
        deco_at = rest.find("(")
        close_at = rest.find(")", deco_at + 1) if deco_at >= 0 else -1
        deco = rest[deco_at + 1:close_at] if close_at > deco_at else ""
        before = rest[:deco_at] if deco_at >= 0 else rest
        parents = []
        for token in before.split():
            if HASH_TOKEN.match(token):
                parents.append(token)
            else:
                break
        lines.append({"sha": sha, "deco": deco, "parents": len(parents)})
    return lines


def _tag_holds(line, name: str) -> bool:
    wanted = f"tag: {name}"
    return any(part.strip() == wanted for part in line["deco"].split(","))


def _meets_no_refusal(decision, code) -> bool:
    """A played form's answer meets no refusal when the hook entry ended 0
    and its answer neither denies nor refuses: a nonzero exit of the entry
    is a refusal whatever stands on standard output, so the exit code is
    judged beside the decision (F2). Held by ::_World.fire's contract: a
    blocked call answers ("refused", <stderr>, <nonzero>)."""
    return code == 0 and decision not in ("deny", "refused")


class _World:
    """One real-git project: two release tags with a merged side branch
    between them, a story worktree, and the story's range named by a tag, by
    an id and by a branch beside what the HEAD forms hold. After the story
    worktree is cut, a release lands the way the product's own gate leaves a
    release (gates/release_land.py::_merge_into: a merge with no
    fast-forward, the tag on the release commit, which is then the merge's
    second parent), a second tag stands one commit further down that side
    branch, a branch is merged into a side branch with its tip's predecessor
    tagged (a name deeper than one merge), and the history runs on past the
    method's first count with empty commits."""

    def __init__(self, base: Path):
        self.tmp = base
        root = base / "release-world"
        root.mkdir(parents=True)
        self.root = root
        self._git(root, "init", "-q")
        self._git(root, "config", "user.email", "t@t")
        self._git(root, "config", "user.name", "t")
        self._commit(root, "c1")
        self._git(root, "tag", "v0.1.0")
        self._commit(root, "c2")
        self._git(root, "checkout", "-qb", "side")
        self._commit(root, "side-a")
        self._git(root, "checkout", "-q", "-")
        self._git(root, "merge", "-q", "--no-ff", "-m", "merge-side", "side")
        self._commit(root, "c3")
        self._commit(root, "c4")
        self._git(root, "tag", "v0.2.0")
        self._commit(root, "c5")
        self._git(root, "branch", "release-br", "HEAD~1")
        self.story = root / ".worktrees" / "S-1.02"
        self._git(root, "worktree", "add", "-q", str(self.story), "-b", "story/S-1.02")
        # the release on a diverged branch, as the product's own gate lands it
        self._commit(root, "c6")
        self._git(root, "checkout", "-qb", "deep")
        self._commit(root, "deep base")
        self._git(root, "tag", "v0.0.9")
        self._commit(root, "deep tip")
        self._git(root, "checkout", "-q", "-")
        self._git(root, "checkout", "-qb", "rel")
        self._git(root, "merge", "-q", "--no-ff", "-m", "merge deep", "deep")
        self._commit(root, "rel tip")
        self._git(root, "tag", "v0.3.0")
        self._git(root, "tag", "v0.3.1", "HEAD~1")
        self._git(root, "checkout", "-q", "-")
        self._git(root, "merge", "-q", "--no-ff", "-m", "merge rel", "rel")
        for index in range(1, 61):
            self._git(root, "commit", "-q", "--allow-empty", "-m", f"filler {index:02d}")
        (root / ".factory").mkdir(exist_ok=True)
        (root / ".factory" / "factory.toml").write_text(
            'schema = 1\n\n[hooks.rules.auto-allow]\nscope = "extended"\n',
            encoding="utf-8")
        holdout = root / ".factory" / "holdout"
        holdout.mkdir(exist_ok=True)
        (holdout / "HS-001.md").write_text(
            "# HS-001\nthe scenario's own words\n", encoding="utf-8")

    def _git(self, cwd, *args):
        env = dict(os.environ)
        # every git world of this test carries a configuration of its own
        env["GIT_CONFIG_GLOBAL"] = str(self.tmp / "gitconfig")
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        run = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True,
                             text=True, check=False, env=env)
        assert run.returncode == 0, (args, run.stderr)
        return run.stdout

    def _commit(self, root, name):
        (root / f"{name}.txt").write_text(name + "\n", encoding="utf-8")
        self._git(root, "add", "-A")
        self._git(root, "commit", "-qm", name)

    def fire(self, command: str, agent_type: str | None = "vsdd-factory:technical-writer"):
        """One PreToolUse Bash call through the real hook entry, as the
        technical writer standing in the story worktree (or as the caller
        ``agent_type`` names; ``None`` is the main session). Answers
        (decision, reason, code): a call the hook blocks -- a nonzero exit of
        the entry -- is a refusal whatever stands on standard output, and a
        blocked call's message stands on standard error."""
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "session_id": "cfp-295",
            "cwd": str(self.story),
            "permission_mode": "default",
            "agent_id": "cfp-295",
            "tool_input": {"command": command},
        }
        if agent_type:
            payload["agent_type"] = agent_type
        env = {
            "VSDD_FACTORY_ROOT": str(self.root),
            "VSDD_EVENTS_DIR": str(self.root / ".factory" / "events"),
            "HOME": str(self.tmp),
            "AA_JUDGING": '["merge-guard"]',
            "AA_JUDGE": "{}",
        }
        code, out, err = helpers.run_hook(payload, "gate", entries=None, env=env)
        assert code in (0, 10), (out, err)
        if code != 0:
            return "refused", (err or "").strip(), code
        decision, reason = None, ""
        if out.strip():
            parsed = json.loads(out)
            specific = parsed.get("hookSpecificOutput", {})
            decision = specific.get("permissionDecision")
            reason = specific.get("permissionDecisionReason", "") or ""
        return decision, reason, code

    # -- the method's step 2, taken literally with real git ------------------

    def _chunk(self, prefix: str, skip: int, count: int, decorate: bool):
        if decorate:
            args = ["log", "--oneline", "--decorate", "--first-parent"]
        else:
            args = ["log", "--format=%h %p%d %s"]
        if prefix:
            args.append(prefix)
        if skip:
            args.append(f"--skip={skip}")
        args.append(f"-{count}")
        return _parse_listing(self._git(self.root, *args))

    def _walked(self, prefix: str, count: int, decorate: bool):
        """A listing read to the history's first commit, as the count's reach
        teaches: chunk after chunk, until one prints fewer lines than its
        count. Yields (lines, position of the chunk's first line)."""
        skip, seen = 0, 0
        while True:
            lines = self._chunk(prefix, skip, count, decorate)
            yield lines, seen
            if len(lines) < count:
                return
            seen += len(lines)
            skip += len(lines)

    def _head_form_of(self, name: str) -> str:
        for lines, seen in self._walked("", FIRST_COUNT, True):
            for offset, line in enumerate(lines):
                if _tag_holds(line, name):
                    return f"HEAD~{seen + offset}"
        plain = []
        for lines, seen in self._walked("", FIRST_COUNT, False):
            for offset, line in enumerate(lines):
                plain.append(dict(line, at=seen + offset))
                if _tag_holds(line, name):
                    found = plain[-1]
                    break
            else:
                continue
            break
        else:
            raise AssertionError(f"{name}: no listing of the method holds the name")
        first_parent = {line["sha"]: seen + offset
                        for chunk, seen in self._walked("", FIRST_COUNT, True)
                        for offset, line in enumerate(chunk)}
        merges = [line for line in plain if line["parents"] >= 2]
        # the merge that holds the name is the one whose side listing shows
        # the name: tried nearest first, each read in the first-parent listing
        for holder in reversed([line for line in merges if line["at"] <= found["at"]]):
            position = first_parent.get(holder["sha"])
            if position is None:
                continue
            prefix = f"HEAD~{position}^2"
            for lines, seen in self._walked(prefix, FIRST_COUNT, True):
                for offset, line in enumerate(lines):
                    if _tag_holds(line, name):
                        return f"HEAD~{position}^2~{seen + offset}"
        # no side listing of a merge of the first-parent listing shows the
        # name: the step is taken again from the side listing that holds its
        # merge (the nearest two-parent line at or above the name)
        own = [line for line in merges if line["at"] <= found["at"]][-1]
        for holder in reversed([line for line in merges if line["at"] <= own["at"]]):
            position = first_parent.get(holder["sha"])
            if position is None:
                continue
            prefix = f"HEAD~{position}^2"
            for lines, seen in self._walked(prefix, FIRST_COUNT, True):
                for offset, line in enumerate(lines):
                    if line["sha"] == own["sha"]:
                        deep = f"HEAD~{position}^2~{seen + offset}^2"
                        for inner, inner_seen in self._walked(deep, FIRST_COUNT, True):
                            for inner_offset, line in enumerate(inner):
                                if _tag_holds(line, name):
                                    return f"{deep}~{inner_seen + inner_offset}"
        raise AssertionError(f"{name}: the method's steps do not reach the name")


class TestTheMethodReadsItsRangeInHeadForms(unittest.TestCase):
    """The text of the method, held to the rule of the round."""

    def test_the_steps_name_the_decorated_first_parent_log(self):
        text = _method_text()
        self.assertIn("--decorate --first-parent", text)
        self.assertIn("(tag: v0.2.0)", text)

    def test_the_steps_name_the_count_and_where_it_is_wrong(self):
        text = _method_text()
        self.assertIn(COUNT_FRAGMENT, text)
        self.assertIn("counted in the plain listing, the number is wrong", text)

    def test_the_steps_name_the_plain_listing_and_how_a_merge_is_told(self):
        text = _method_text()
        self.assertIn(f"`{PLAIN_LISTING_SPAN}`", text)
        self.assertIn("A line that holds two parent ids is a merge", text)
        self.assertIn("the second of them is the tip of the side branch it merged", text)
        self.assertIn("the number of lines above the merge's own id in the first-parent listing", text)

    def test_the_steps_name_the_side_listing_and_the_second_hop(self):
        text = _method_text()
        self.assertIn(f"`{SIDE_LISTING_SPAN}`", text)
        # the side count: <b> is read off the side listing from its head, so
        # the clause must say "above the name" (::_World._head_form_of counts
        # in its own code and reads none of this text)
        self.assertIn("`<b>` is the number of lines above the name in `"
                      + SIDE_LISTING_SPAN + "`", text)
        self.assertIn("whose side listing shows the name", text)
        self.assertIn("`HEAD~<a>^2~<b>`", text)
        self.assertIn("the step is taken again from the side listing that holds its merge", text)
        self.assertIn("`HEAD~<a>^2~<b>^2~<c>`", text)

    def test_the_steps_name_the_count_s_reach_and_the_listing_s_end(self):
        text = _method_text()
        self.assertIn(f"`{SKIP_SPAN}`", text)
        self.assertIn("A listing that prints fewer lines than its count has "
                      "reached the history's first commit", text)
        self.assertIn("`-200` or `-1000`", text)
        # the read-on count: a chunk's positions continue the chunks before
        # it, so a line's <k> is its lines above plus the chunk's count
        # (:: _World._head_form_of counts in its own code and reads none of
        # this text)
        self.assertIn("a line's `<k>` there being its number of lines above it "
                      "plus `<n>`", text)

    def test_the_steps_name_the_head_form_ranges(self):
        text = _method_text()
        self.assertIn("`HEAD~<k>..HEAD`", text)
        self.assertIn("`HEAD~<a>..HEAD~<b>`", text)
        self.assertIn("`HEAD~<a>^2~<b>`", text)

    def test_the_blocked_case_stands_beside_the_one_that_names_no_range(self):
        text = _method_text()
        self.assertIn(
            "A story that names no release and no commit range: "
            "`blocked`, kind `spec_gap`.", text)
        self.assertIn(BLOCKED_SENTENCE, text)

    def test_the_blocked_case_is_written_on_both_listings(self):
        self.assertIn("first-parent listing", BLOCKED_SENTENCE)
        self.assertIn("plain listing", BLOCKED_SENTENCE)
        self.assertIn("read to the history's first commit", BLOCKED_SENTENCE)

    def test_no_range_read_by_tag_id_or_branch_stands_in_the_method(self):
        text = _method_text()
        for spelling in REFUSED_SPELLINGS:
            with self.subTest(spelling=spelling):
                self.assertNotIn(spelling, text)

    def test_describe_is_never_named(self):
        text = _method_text()
        for spelling in NEVER_NAMED:
            self.assertNotIn(spelling, text)

    def test_every_backticked_git_span_of_the_method_is_a_played_form(self):
        """The forms the method names are held as a list in this file: every
        backticked `git -C <worktree> ...` span of the method stands in
        FORMS, so no span without a played form can join the steps."""
        spans = set(SPAN_RE.findall(_method_text()))
        self.assertTrue(spans, "the steps name no read: the round's work is gone")
        listed = {span for span, _command in FORMS}
        self.assertEqual(spans, listed,
                         "the method's spans and the played forms have parted")


class TestTheNamedFormsMeetNoRefusal(unittest.TestCase):
    """Each concrete form of the list, through the real hook entry with the
    whole shipped registry, as the technical writer in the story worktree:
    no refusal on this tree."""

    @pytest.fixture(autouse=True)
    def _world(self, tmp_path_factory):
        self.world = _World(tmp_path_factory.mktemp("release-notes-world"))

    def test_the_world_holds_the_range_at_the_head_form(self):
        # the substituted range HEAD~5..HEAD~2 is the story's range by names:
        # v0.1.0 sits at HEAD~5 in the first-parent listing
        named = self.world._git(self.world.root, "rev-parse", "v0.1.0^{commit}").strip()
        counted = self.world._git(self.world.story, "rev-parse", "HEAD~5").strip()
        self.assertEqual(named, counted, "the first-parent count is not 5 in the world")

    def test_the_reader_answers_a_refusal_as_refused(self):
        """(F2) the control: a call the base's walls refuse for the technical
        writer -- a read of a holdout file of this world -- comes back a
        refusal through the same reader. Red first, against ::_World.fire as
        it stands on the mark cd4dfa1b: there the reader took the decision
        from standard output alone, and a blocked call (a nonzero exit with
        nothing on standard output) read as no decision
        (AssertionError: 'refused' != None)."""
        decision, reason, code = self.world.fire(
            "cat '{root}/.factory/holdout/HS-001.md'".format(root=self.world.root))
        self.assertEqual("refused", decision, reason)
        self.assertNotEqual(0, code, reason)
        # the judge reads the refusal beside the control's own assertions
        self.assertFalse(_meets_no_refusal(decision, code), reason)
        # and over the answer the blinded reader gave (the decision taken
        # from standard output alone: no decision, a nonzero exit), so a
        # played form answered so cannot slip past the judge
        self.assertFalse(_meets_no_refusal(None, 10), reason)

    def test_every_form_of_the_list_meets_no_refusal(self):
        for _span, command in FORMS:
            decision, reason, code = self.world.fire(command.format(wt=self.world.story))
            with self.subTest(command=command):
                # holds at least what the former pair held (exit 0, no
                # "deny") and refuses the refused beside them
                self.assertTrue(_meets_no_refusal(decision, code),
                                (decision, reason, code))

    def test_the_grid_forms_read_allow(self):
        """(ORCH-1579, ruling L-1 with the sentence of 11:20) The 32 forms of
        the method's seven spans, on the second pass's numbers, read `allow`
        -- a decision, not the no-decision that asks the person. Measured on
        the base a5bc8c05 (2026-12-08): 28 of these asked and 4 were approved,
        the same for every caller this file fires; in a session with nobody
        to ask the proof legs' 28 unmade calls were the stop the ruling names
        (USER row 86)."""
        for fid, command in R2_GRID:
            decision, reason, code = self.world.fire(
                command.replace("{wt}", str(self.world.story)))
            with self.subTest(form=fid):
                self.assertEqual("allow", decision, (fid, reason, code))
                self.assertEqual(0, code, (fid, reason))

    def test_the_bound_answers_as_the_base_did(self):
        """(ORCH-1579, the bound) Every form outside the ruled widening reads
        here as the tree this pass stands on answers — the unit's label seal
        replayed onto the stack's top (410113672, not a5bc8c05: the holdout's
        git wall stands under this tree now), and a row that wanted `allow`
        or no decision for a form the wall refuses carries the wall's answer
        in its place: `refused`, the exit 10 and the code
        read-walls/class_denied asserted beside it. The two pairs the
        widening itself brings (the count `--skip=1` of the sentence of
        11:20, and the two HEAD-form operands of `diff`) read `allow` and
        were asked on the base -- red there for exactly those, and red after
        the fix for any bound breach: a permit is never joined wider than its
        ruling, and no answer that stood is weakened. The second pass of the
        round added the quoted-prefix words under the two wide rows, the
        hop-runs past the ruled depth and the wide word after `--`; the r2
        pass added the ASCII-digits bound of the count, whose non-ASCII
        digit rows ask."""
        for command, wanted in R2_BOUND:
            decision, reason, code = self.world.fire(
                command.replace("{wt}", str(self.world.story)))
            with self.subTest(command=command):
                if wanted == "refused":
                    self.assertEqual("refused", decision, (reason, code))
                    self.assertEqual(10, code, reason)
                    self.assertIn("read-walls/class_denied", reason, reason)
                else:
                    self.assertEqual(wanted, decision, (reason, code))
                    self.assertEqual(0, code, (reason,))

    def test_the_widening_reaches_three_callers_and_no_other_row(self):
        """(ORCH-1579) The widened forms read `allow` for the implementer and
        the main session beside the technical writer, and the rows the
        ruling does not name still answer as they did on the base."""
        world = self.world
        m01 = R2_GRID[0][1].replace("{wt}", str(world.story))
        for agent_type in ("vsdd-factory:technical-writer",
                           "vsdd-factory:implementer", None):
            decision, reason, code = world.fire(m01, agent_type)
            with self.subTest(agent_type=agent_type):
                self.assertEqual("allow", decision, (reason, code))
        for command, wanted in R2_OTHER_ROWS:
            decision, reason, code = world.fire(
                command.replace("{wt}", str(world.story)))
            with self.subTest(command=command):
                self.assertEqual(wanted, decision, (reason, code))
        # the count is ASCII digits alone (the r2 pass,
        # co-final-product-342-C2-1): the non-ASCII digit rows of R2_BOUND
        # ask for every caller this file fires, and the ASCII spellings keep
        # their permit
        arg_skip_ar = "git -C '{wt}' log --skip='%s' -50" % chr(0x663)
        arg_skip_th = "git -C '{wt}' log --skip='%s' -50" % chr(0x0E53)
        arg_skip_fw = "git -C '{wt}' log --skip='%s' -50" % chr(0xFF15)
        for command, wanted in (
                (arg_skip_ar, None), (arg_skip_th, None), (arg_skip_fw, None),
                ("git -C '{wt}' log --skip=5 -50", "allow"),
                ("git -C '{wt}' log --skip=007 -50", "allow")):
            for agent_type in ("vsdd-factory:technical-writer",
                               "vsdd-factory:implementer", None):
                decision, reason, code = world.fire(
                    command.replace("{wt}", str(world.story)), agent_type)
                with self.subTest(command=command, agent_type=agent_type):
                    self.assertEqual(0, code, reason)
                    self.assertEqual(wanted, decision, (reason, code))
    def _walk_answer(self, command):
        """One fired command's class: `allow` the permit, `ask` the
        no-decision that asks the person, `refused` the git wall's own
        answer (its exit 10 and its code asserted beside it)."""
        decision, reason, code = self.world.fire(
            command.replace("{wt}", str(self.world.story)))
        if decision == "refused":
            self.assertEqual(10, code, reason)
            self.assertIn("blocked this Bash call", reason, reason)
            return "refused"
        self.assertEqual(0, code, reason)
        return decision if decision else "ask"

    def test_the_class_walk_answers_as_the_tree_does(self):
        """(ORCH-1579, the r2 ruling R3 with ORCH-1841) The permit's bound is
        walked as a class, through the real hook entry with the whole shipped
        registry, as the technical writer: every near-miss word of the
        report's lists M, X and Q as an operand of `log` and of `diff`, the
        near-miss flags of UF under `log`, the three flags the widening gave
        `log` under every other subcommand, and a HEAD-form word under every
        other subcommand, under every program of the read table and behind
        another program's name (`cat log HEAD~1`) — each answering as this
        tree answers, the base's own answer throughout. Ten breaks of the
        round's report left the two test files green while the tests held
        listed points alone; the walk is what catches each of them."""
        for word, log_wanted, diff_wanted in CLASS_OPERANDS:
            with self.subTest(kind="operand", word=word):
                self.assertEqual(
                    log_wanted,
                    self._walk_answer("git -C '{wt}' log --oneline %s -50" % word),
                    word)
                self.assertEqual(
                    diff_wanted,
                    self._walk_answer("git -C '{wt}' diff --stat %s" % word),
                    word)
        for flag, wanted in CLASS_LOG_FLAGS:
            with self.subTest(kind="flag", flag=flag):
                self.assertEqual(
                    wanted,
                    self._walk_answer("git -C '{wt}' log %s -50" % flag),
                    flag)
        for sub, flag, wanted in CLASS_SUB_FLAGS:
            with self.subTest(kind="sub-flag", sub=sub, flag=flag):
                self.assertEqual(
                    wanted,
                    self._walk_answer("git -C '{wt}' %s %s" % (sub, flag)),
                    (sub, flag))
        for kind, prog, word, wanted in CLASS_HEAD_FORM_POSITIONS:
            with self.subTest(kind=kind, prog=prog, word=word):
                if kind == "git":
                    command = "git -C '{wt}' %s %s" % (prog, word)
                elif kind == "read":
                    command = "%s %s" % (prog, word)
                else:
                    command = "%s log %s" % (prog, word)
                self.assertEqual(wanted, self._walk_answer(command), (kind, prog, word))

    def test_the_head_form_range_lists_what_the_tag_range_lists(self):
        world = self.world
        head_v02 = world._head_form_of("v0.2.0")   # past the first count
        head_v03 = world._head_form_of("v0.3.0")   # a tag on a merge's second parent
        # the shape of the built end: v0.3.0 lies on a merge's second parent,
        # so its form crosses one ^2 -- a world whose release is merged with
        # a fast-forward puts the tag on the first-parent line instead
        self.assertIn("^2", head_v03, head_v03)
        by_tags = world._git(world.root, "log", "--format=%s", "v0.2.0..v0.3.0")
        by_forms = world._git(world.root, "log", "--format=%s", f"{head_v02}..{head_v03}")
        self.assertEqual(by_tags, by_forms,
                         "the HEAD-form range and the tag range have parted")

    def test_the_method_walks_to_the_tagged_commit(self):
        """(X5) one walk follows the method's own steps to the letter with
        real git: the listings the method names, in its order, with its own
        first count, the positions and the side listings read off them, and
        `git rev-parse` of the built form beside the tag's commit."""
        # the shape each built form must show: v0.3.0 and v0.3.1 lie on a
        # merge's second parent (^2 once), v0.0.9 on a branch merged into a
        # side branch (^2 twice), v0.2.0 on the first-parent line past the
        # first count (no ^2) -- so a world whose releases are merged with a
        # fast-forward, which leaves no side branch and no second level,
        # reads red and the (X5) cases stay measured
        hops_of = {"v0.3.0": 1, "v0.3.1": 1, "v0.0.9": 2, "v0.2.0": 0}
        for name, what in (
            ("v0.3.0", "the tag on a merge's second parent"),
            ("v0.3.1", "the tag one commit further down that side branch"),
            ("v0.2.0", "the tag past the first count"),
            ("v0.0.9", "the tag deeper than one merge"),
        ):
            with self.subTest(tag=name):
                form = self.world._head_form_of(name)
                self.assertEqual(hops_of[name], form.count("^2"),
                                 f"{name}: {form} ({what}): the side-branch hops")
                if not hops_of[name]:
                    counted = int(form[len("HEAD~"):])
                    self.assertGreaterEqual(
                        counted, FIRST_COUNT,
                        f"{name}: {form}: not past the first count")
                named = self.world._git(self.world.root, "rev-parse", f"{name}^{{commit}}").strip()
                counted = self.world._git(self.world.root, "rev-parse", form).strip()
                self.assertEqual(named, counted, f"{name}: {form} ({what})")
