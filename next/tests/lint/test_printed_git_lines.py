"""The lint of the rider of ORCH-1538 with ORCH-1539 (rule (Y3), the first
part, parted by holder): every line the product prints as a git remedy says
whose step it is — it is run in the person's own terminal, or it gives the
form a session may run where one exists (a HEAD form; a tool command); NO
LINE THE PRODUCT PRINTS NAMES A STEP THE PRODUCT THEN REFUSES WITHOUT SAYING
WHOSE STEP IT IS. The wall is not moved for a line: each command works at a
terminal and the wall's refusal names that way out.

THE HEART of the file is the AST lint (round 2; the confirmation of round 1
named the round-1 windows as leaking): the plugin's Python is walked with
``ast``, every string constant and f-string is read WHOLE — never a fixed
character window, and never the source's own spelling of a literal, but the
text as printed, the interpolations filled the way a person fills them —
and every span of a string that names a git command — any ``git <verb>``
taken from anywhere in the text (the whole string when it is one, the text
in backticks, a command in the middle of prose), read to the end of its
clause — must be one of three things:

1. MARKED: the person's words stand in that same string node (or in a
   module-level constant the node's own f-string composes in);
2. LISTED by file and needle on OWED_BY_PARTS (a line another rider part
   owes, whose holder has not landed yet);
3. PLAYED through the real hook for the main session in the lint's own
   world and not refused.

Anything else fails — and a node that names a git verb yet yields no
candidate fails too: the rule fails when it cannot read a string (round 3,
ORCH-1538: the extraction reaches every span, so no planted form escapes
it). The lint runs no git command it reads: it asks the hook alone, in a
world built here of the landed tests' own launcher
(``tests.hooks.runner_helpers``), never in a real repository. (The report's
reading is the model: U/.check/fix-holdout-git-wall-r5-report/z7/ —
zz_z7_play.py, z7_forms.py; the span extractor below is the round-3
report's own, its VERB and SPAN, with the placeholders filled as this lint
fills them.)

Two controls keep the world honest: the HEAD-form range is NOT refused to
the main session, and the same range by two commit ids IS — the premise the
whole round rests on.

THE OWED LIST: the rider parts the rider's lines by holder. While the seven
other parts stand unpaid, their lines are named below by file, owner and a
needle that must stand in the file; each later part takes its lines off the
list when it brings them level (the needle ceasing to stand fails loudly and
forces the prune). Round 2 took this part's own residual rows off the
second-pass list: state/sync.py ``remedy()`` and state/remotes.py's ambiguous
and other_ref arms say whose step the git config and the merge are, and
state/imports/apply.py's mount remedies carry the person's words outside the
command — each pinned level in its landed test. Round 3 took the parked
OWED_AFTER_1_0 list away: its twelve commands the hook allows to a session
are asked like every other printed command, and its one prose string stands
on NOT_A_REMEDY.

WHAT THE LINT DOES NOT READ (ORCH-2067, after 1.0): a join of single words,
a verb given by a format form, a percent form or an f-string's name, a bytes
literal, and the plugin's files that are not Python.
"""
from __future__ import annotations

import ast
import json
import re
import shlex
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.hooks import runner_helpers as helpers

from vsdd.gates import release_land
from vsdd.gates import treejob
from vsdd.gates.checks import mutation
from vsdd.rules import merge_guard
from vsdd.state import sync
from vsdd.state.imports import apply as apply_mod

pytest_plugins = ["tests.unit.team_mint_fixtures"]

BRANCH = "story/S-1.02"
STATE_BRANCH = "factory-artifacts"
REMOTE_URL = "https://example.invalid/api.git"

#: The callers a remedy is played for: the main session always; the repro
#: lines are printed for the implementer and the test writer too.
MAIN = ("main",)
REPRO_CALLERS = ("main", "imp", "tw")
CALLER_IDS = {"main": None, "imp": "vsdd-factory:implementer",
              "tw": "vsdd-factory:test-writer"}

#: The words that say whose step it is (rule (Y3)); every phrasing the
#: product already prints level answers to this.
PERSONS = re.compile(
    r"own terminal|a person's step|the one line a person runs"
    r"|a person can run|a person pushes it|a person removes it",
    re.I,
)

#: The seven other parts of the rider, parted by holder, with a needle each
#: that stands on this base. Owner is the part that owes the line.
OWED_BY_PARTS = (
    ("next/plugins/vsdd-factory/py/vsdd/state/commits.py", "ORCH-1658",
     "merge refs/remotes/"),
    ("next/plugins/vsdd-factory/py/vsdd/state/commits.py", "ORCH-1658",
     "core.hooksPath=/dev/null push"),
    ("next/plugins/vsdd-factory/py/vsdd/state/commits.py", "ORCH-1658",
     "run git -C .factory config "),
    ("next/plugins/vsdd-factory/py/vsdd/state/preconditions.py", "ORCH-1659",
     "git -C .factory checkout -- "),
    ("next/plugins/vsdd-factory/py/vsdd/state/preconditions.py", "ORCH-1659",
     "git -C .factory log --oneline -- "),
    ("next/plugins/vsdd-factory/py/vsdd/state/worktrees.py", "ORCH-1660",
     "set it again with git switch "),
    ("next/plugins/vsdd-factory/py/vsdd/state/worktrees.py", "ORCH-1660",
     "git worktree remove --force"),
    ("next/plugins/vsdd-factory/py/vsdd/state/handcommits.py", "ORCH-1661",
     "run git merge {start} on"),
    ("next/plugins/vsdd-factory/py/vsdd/state/handcommits.py", "ORCH-1661",
     "git fetch --unshallow, then the command "),
    ("next/plugins/vsdd-factory/py/vsdd/state/worktrees.py", "ORCH-1660",
     "git branch -D"),
    ("next/plugins/vsdd-factory/py/vsdd/state/commits.py", "ORCH-1658",
     "run git config "),
    ("next/plugins/vsdd-factory/py/vsdd/state/status_checks.py", "ORCH-1662",
     "git -C .factory checkout -- "),
    ("next/plugins/vsdd-factory/py/vsdd/delivery/branch.py", "ORCH-1664",
     "switch --detach"),
)

_NEXT = Path(__file__).resolve().parents[2]
_PLUGIN = _NEXT / "plugins" / "vsdd-factory" / "py" / "vsdd"


# ------------------------------------------------------------ the AST walk --

def _node_text(node) -> str:
    """The whole literal text of a string node: a constant's value, or an
    f-string's literal parts joined. Never a character window."""
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else ""
    if isinstance(node, ast.JoinedStr):
        return "".join(part.value for part in node.values
                       if isinstance(part, ast.Constant)
                       and isinstance(part.value, str))
    return ""


def _printed(node, text: str) -> str:
    """The string as a person reads it printed: the interpolation of an
    f-string is a placeholder filled the way a person fills it."""
    if not isinstance(node, ast.JoinedStr):
        return text
    out = []
    for part in node.values:
        if isinstance(part, ast.Constant) and isinstance(part.value, str):
            out.append(part.value)
        elif isinstance(part, ast.FormattedValue):
            out.append("<sample>")
    return "".join(out)




def _composed_constants(tree) -> set:
    """Names a MARKED template composes in — the command-only piece of a
    remedy whose words stand in the message that carries it: a name any
    marked f-string interpolates, and a name a marked ``format`` call
    receives."""
    names = set()
    for node, _text, printed, _name in _string_nodes(tree):
        if PERSONS.search(printed) and isinstance(node, ast.JoinedStr):
            for part in node.values:
                if isinstance(part, ast.FormattedValue) \
                        and isinstance(part.value, ast.Name):
                    names.add(part.value.id)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) \
                and isinstance(node.func, ast.Attribute) \
                and node.func.attr == "format":
            head = _node_text(node.func.value)
            if head and PERSONS.search(head):
                for arg in node.args:
                    if isinstance(arg, ast.Name):
                        names.add(arg.id)
    return names


def _folded_chain(node):
    """One string folded out of a ``+`` chain whose leaves are string
    constants and f-strings — ``(text, printed)`` — so a git command
    written in two pieces joined by a plus sign is read as the one line a
    person sees printed (ORCH-2067). ``None`` for every other node."""
    if not (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add)):
        return None
    leaves = []

    def gather(one):
        if isinstance(one, ast.BinOp) and isinstance(one.op, ast.Add):
            return gather(one.left) and gather(one.right)
        if isinstance(one, (ast.Constant, ast.JoinedStr)):
            leaves.append(one)
            return True
        return False

    if not gather(node):
        return None
    text = "".join(_node_text(one) for one in leaves)
    printed = "".join(
        _printed(one, _node_text(one)) if isinstance(one, ast.JoinedStr)
        else _node_text(one)
        for one in leaves)
    if not text:
        return None
    return text, printed


def _string_nodes(tree):
    """Every string node of a module: (node, literal text, printed text,
    const-name or None). ``const-name`` is any ``name = "..."`` assignment
    in the module — also through a conditional's or a concatenation's
    string pieces, the command-only piece a marked message carries. The
    string constants INSIDE an f-string are no nodes of their own: only
    the whole f-string is judged."""
    const_of = {}
    inner = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            for part in node.values:
                if isinstance(part, ast.Constant):
                    inner.add(id(part))

    def register(value, target):
        if isinstance(value, (ast.Constant, ast.JoinedStr)):
            const_of[id(value)] = target.id
        elif isinstance(value, ast.BinOp) and isinstance(value.op, ast.Add):
            const_of[id(value)] = target.id
            register(value.left, target)
            register(value.right, target)
        elif isinstance(value, ast.IfExp):
            register(value.body, target)
            register(value.orelse, target)

    for stmt in ast.walk(tree):
        targets, value = [], None
        if isinstance(stmt, ast.Assign):
            targets, value = stmt.targets, stmt.value
        elif isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
            targets, value = [stmt.target], stmt.value
        if value is not None:
            for target in targets:
                if isinstance(target, ast.Name):
                    register(value, target)
    folded_of, folded_leaves = {}, set()
    for node in ast.walk(tree):
        folded = _folded_chain(node)
        if folded is not None:
            folded_of[id(node)] = folded
            for part in ast.walk(node):
                if part is not node:
                    folded_leaves.add(id(part))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Constant, ast.JoinedStr)):
            if id(node) in inner or id(node) in folded_leaves:
                continue
            text = _node_text(node)
            if text:
                yield node, text, _printed(node, text), const_of.get(id(node))
        folded = folded_of.get(id(node))
        if folded is not None and id(node) not in folded_leaves:
            text, printed = folded
            yield node, text, printed, const_of.get(id(node))


#: Strings that name no step for a person: probes, notices and error texts
#: that mention git without handing anyone a command to type, and the wall's
#: own wordings that name a command as their subject while their remedy line
#: names the way out. Each row is (file under the plugin, a needle of the
#: string, why it is no remedy).
NOT_A_REMEDY = (
    ("doctor/checks_machine.py", "git did not run:",
     "a doctor's diagnosis, no command to type"),
    ("doctor/checks_machine.py", "git ran without a readable version",
     "a doctor's diagnosis, no command to type"),
    ("doctor/checks_sandbox.py", "git did not answer",
     "a doctor's diagnosis, no command to type"),
    ("doctor/checks_sandbox.py", "git could not write the state worktree's",
     "a doctor's diagnosis, no command to type"),
    ("doctor/checks_sandbox.py", "git writes the state worktree's index",
     "a doctor's observation, no command to type"),
    ("doctor/checks_sandbox.py", "git cannot hash the empty tree",
     "a doctor's diagnosis, no command to type"),
    ("doctor/checks_sandbox.py", "git has no author identity",
     "a doctor's diagnosis, no command to type"),
    ("doctor/checks_sandbox.py", "git signs a commit",
     "a doctor's observation, no command to type"),
    ("doctor/checks_sandbox.py", "git var GIT_AUTHOR_IDENT",
     "a doctor's diagnosis naming a read, no command to type"),
    ("delivery/dependencies.py", "git show ",
     "a delivery diagnosis: what a git read answered, no command to type"),
    ("delivery/dependencies.py", "git cannot read the tree",
     "a delivery diagnosis, no command to type"),
    ("delivery/dependencies.py", "git show failed",
     "a delivery diagnosis, no command to type"),
    ("delivery/checks.py", "git -C .worktrees/",
     "the piece of M-BLOCKED's remedy: the message around it says the one "
     "line a person runs"),
    ("delivery/governed.py", "git merge-base ",
     "an interior reading the governed flow runs itself, printed in a "
     "diagnosis"),
    ("delivery/local.py", "git variable the runner drops",
     "a comment on the runner's environment, no command to type"),
    ("delivery/local.py", "git and its hooks printed is appended",
     "a comment on the job log, no command to type"),
    ("delivery/local.py", "git hook ",
     "an interior call the delivery runs itself, printed in a diagnosis"),
    ("delivery/remote.py", "git call runs at (D6:",
     "a comment on the caller's root, no command to type"),
    ("delivery/remote.py", "git lists a branch whose name",
     "a comment on a branch's name, no command to type"),
    ("flags/fill.py", "git fault is not swallowed here",
     "a comment on a fault's path, no command to type"),
    ("flags/plan_checks.py", "git fault that is not the branch's absence",
     "a comment on a fault's path, no command to type"),
    ("flags/scanner.py", "git failed at ",
     "a scanner's diagnosis, no command to type"),
    ("gates/checks/__init__.py", "log --no-renames --name-only ",
     "the repro's builder: _repro_of adds the person's words where the "
     "walls refuse the ids form, and this file's rows pin that"),
    ("gates/checks/mutation.py", "git answered no files, so no module",
     "a diagnosis of an unmeasurable range, no command to type"),
    ("gates/release_land.py", "git merge ",
     "the command piece of M-CONFLICT's remedy: the message that carries "
     "it says the merge runs in the person's own terminal"),
    ("gates/repos.py", "git could not read the member",
     "a repos-split diagnosis that asks the same command again, no git "
     "command to type"),
    ("gates/repos.py", "git refused the member",
     "a repos-split diagnosis, no command to type"),
    ("gates/repos.py", "git refused the first commit of",
     "a repos-split diagnosis, no command to type"),
    ("gates/repos.py", "git init -b ",
     "the completion a person completes a split with, judged for the "
     "finding after 1.0 alongside the line below it"),
    ("hooks/registry.py", "git commit -m x",
     "an example shape in the wording, no step for this person"),
    ("rules/bash_destructive.py", "git stash throws away",
     "the wall's wording names the command as its subject; its remedy "
     "line names the way out"),
    ("rules/bash_destructive.py", "git gc --prune drops",
     "the wall's wording names the command as its subject"),
    ("rules/bash_destructive.py", "git branch deletes",
     "the wall's wording names the command as its subject"),
    ("rules/bash_destructive.py", "git restore <file>",
     "a wording naming the class of restores, no step for this person"),
    ("rules/bash_destructive.py", "git rm",
     "the wall's wording names the command as its subject"),
    ("rules/bash_destructive.py", "git stash drop",
     "the wall's wording names the command as its subject"),
    ("rules/bash_git.py", "git commit --trailer ...",
     "the wall's remedy names the shape; the step is a person's and the "
     "message says so beside it"),
    ("rules/bash_git.py", "git push --force origin ",
     "an example shape in the wall's wording, no step for this person"),
    ("rules/merge_guard.py", "git push writes",
     "the wall's wording names the command as its subject"),
    ("rules/merge_guard.py", "git branch renames the current branch",
     "the wall's wording names the command as its subject"),
    ("rules/merge_guard.py", "git reset ",
     "the wall's wording names the command as its subject"),
    ("rules/merge_guard.py", "git pull merges",
     "the wall's wording names the command as its subject"),
    ("rules/merge_guard.py", "git branch changes",
     "the wall's wording names the command as its subject"),
    ("rules/merge_guard.py", "git switch -C resets",
     "the wall's wording names the command as its subject"),
    ("rules/merge_guard.py", "git checkout -B resets",
     "the wall's wording names the command as its subject"),
    ("rules/merge_guard.py", "git rebase under way rewrites",
     "the wall's wording names the command as its subject"),
    ("rules/merge_guard.py", "git rebase checks out and rewrites",
     "the wall's wording names the command as its subject"),
    ("rules/merge_guard.py", "git commit command: if it is text of the commit",
     "the clause's own wording names the commit as its subject; the clause "
     "is never printed where the guard refuses the commit itself, and this "
     "world (a guarded root) is such a place, so the file form it names "
     "passes wherever the clause is printed"),
    ("rules/secrets.py", "git credential fill prints",
     "a wording about the credential's print, no step for this person"),
    ("state/adoption.py", "git records ",
     "a choice's diagnosis: the single remote's name, no command to type"),
    ("state/cmd_init.py", "git refused to ",
     "a diagnosis of a refused read, no command to type"),
    ("state/detection.py", "git status failed around the trials",
     "a diagnosis, no command to type"),
    ("state/digests.py", "git names no commit for it",
     "a diagnosis, no command to type"),
    ("state/handcommits.py", "git rev-parse answers nothing",
     "a diagnosis, no command to type"),
    ("state/imports/apply.py", "git lists no worktree on the state branch",
     "a diagnosis, no command to type"),
    ("state/imports/apply.py", "git lists the state branch at ",
     "a diagnosis, no command to type"),
    ("state/imports/apply.py", "git refused",
     "a diagnosis, no command to type"),
    ("state/preflight.py", "git version",
     "the probe's own command constant, run by the tool itself"),
    ("state/preflight.py", "git --version printed",
     "a diagnosis of the probe's answer, no command to type"),
    ("state/preflight.py", "git is ",
     "a diagnosis of the probe's answer, no command to type"),
    ("state/remotes.py", "git records ",
     "the single arm's diagnosis: the remote's name, no command to type"),
    ("state/status_fix.py", "git worktree prune opened it",
     "a diagnosis of what a finished removal read, no command to type"),
    ("state/status_fix.py", "git worktree repair restored the mount",
     "a diagnosis of a finished repair, no command to type"),
    ("state/status_fix.py", "git refused: ",
     "a diagnosis carrying a git fault's own words, no command to type"),
    ("state/sync_combine.py", "git merge-file exited 255",
     "a diagnosis of a faulted three-way merge, no command to type"),
    ("state/imports/apply.py", "git has no committer identity",
     "a diagnosis of git's own refusal: the two settings its parenthesis "
     "names are the person's own, the words 'set it' say whose step it is"),
    # the command piece of command:sync's remedy (state.sync.remedy): the
    # remedy travels as its own line, and the sync's error text stands
    # beside it on the status and the mint
    ("state/sync.py", "core.hooksPath=/dev/null push",
     "the command piece of command:sync's remedy: the sync's own error "
     "text for the missing and the rewritten state — the preflight's "
     "carrier, the second listing's, the push step's two and the rewritten "
     "error — names the same push whose step it is"),
    ("state/sync.py", "merge refs/remotes//, then",
     "the command piece of command:sync's remedy: it travels beside the "
     "sync's diverged answer, whose carrier says whose step the merge is — "
     "the answer opens with the merge's own-terminal sentence "
     "(co-final-product-329-C2-1 part (d), the ruled third pass; the "
     "byte-for-byte pins of tests/unit/test_team_sync_combine.py hold the "
     "answer's tail)"),
    # the walls' own wordings and the diagnoses the wider extraction names
    ("hooks/gitrev.py", "Name no revision but HEAD",
     "the walls' own hint about the revision forms a reading accepts, "
     "printed inside refusals"),
    ("hooks/gitrev.py",
     "`git worktree move` can carry the state worktree out",
     "a wording of the walls' refusal table: it names the command as its "
     "subject"),
    ("hooks/gitrev.py", "`git worktree add --force` checks out",
     "a wording of the walls' refusal table: it names the command as its "
     "subject"),
    ("hooks/gitrev.py", "`git show-branch` with no revision",
     "a wording of the walls' refusal table: it names the command as its "
     "subject"),
    ("hooks/gitrev.py", "`git stash ` reads or stores",
     "a wording of the walls' refusal table: it names the command as its "
     "subject"),
    ("hooks/gitrev.py", "`git worktree add <path>` with no revision",
     "a wording of the walls' refusal table: it names the command as its "
     "subject"),
    ("state/imports/apply.py", "git refused the removal",
     "a diagnosis carrying a git fault's own words: the removal it names "
     "is git's own attempted step, no command to type"),
    ("hooks/gitrev.py", "`git remote add --mirror` mirrors every branch",
     "a wording of the walls' refusal table: it names the command as its "
     "subject"),
    ("rules/bash_destructive.py", "git reset --hard throws away the worktree",
     "the wall's wording names the command as its subject"),
    ("rules/bash_destructive.py", "git clean -f deletes what git does not",
     "the wall's wording names the command as its subject"),
    ("rules/bash_destructive.py", "git checkout . throws away every change",
     "the wall's wording names the command as its subject"),
    ("rules/bash_destructive.py", "git restore . throws away every change",
     "the wall's wording names the command as its subject"),
    ("rules/bash_destructive.py", "git worktree remove --force deletes",
     "the wall's wording names the command as its subject"),
    ("rules/bash_git.py", "Use git push --force-with-lease",
     "the wall's wording names the safer command as its subject"),
    ("state/handcommits.py",
     "git log answered a shape this tool does not read",
     "a diagnosis of a shape the tool cannot read, no command to type"),
    ("state/hub.py", "is not a git checkout",
     "a diagnosis of a directory that is no checkout, no command to type"),
    ("state/surveys/row_hub.py", "is not a git checkout",
     "a diagnosis of a directory that is no checkout, no command to type"),
)


def _docstring_ids(tree) -> set:
    """The id of every docstring node of a module: the one string expression
    that stands first in a module, class or function body. A docstring is
    read by a developer, the tool prints it never."""
    ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef,
                             ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) \
                    and isinstance(body[0].value, (ast.Constant, ast.JoinedStr)):
                ids.add(id(body[0].value))
    return ids


#: The round-3 report's extractor (test_zz329_inventory.py), taken whole:
#: a span is every ``git <verb>`` occurrence, wherever the text stands it,
#: read to the end of its clause.
_VERB = re.compile(r"\bgit(?: -C \S+)?(?: -c \S+)*\s+(add|am|apply|branch|"
                   r"checkout|cherry-pick|clean|clone|commit|config|diff|fetch|init|log|"
                   r"ls-remote|ls-tree|merge|mv|pull|push|rebase|remote|reset|restore|"
                   r"revert|rev-list|rev-parse|rm|show|stash|status|switch|tag|"
                   r"update-ref|worktree)\b")
_SPAN = re.compile(
    r"git(?: -C \S+)?(?: -c \S+)*(?: [^\s,;()`'\"\]\[]+){1,9}")


def _spans(printed: str) -> list:
    """Every git-command span of a printed string: backticks stripped, each
    ``git <verb>`` occurrence read to the end of its clause (the next ``,``,
    ``;``, ``)`` or backtick, `` then ``, or the end), a trailing stop of
    sentence and the connective words after it taken off, the placeholders
    filled the way a person fills them."""
    out = []
    for match in _SPAN.finditer(printed.replace("`", "")):
        span = match.group(0).rstrip(".:,;")
        span = re.sub(r"\s+(then|and|or|to|in|on|first|again|yourself|names|"
                      r"lists|runs?)\b.*$", "", span)
        if _VERB.match(span) and span not in out:
            out.append(span)
    return out


def _names_git(printed: str) -> bool:
    """True when the printed text names a git command anywhere in it (a
    backtick stripped, a placeholder filled, the verb asked by name)."""
    return bool(_VERB.search(re.sub(r"<[^<>\n]{1,60}>", "sample",
                                    printed.replace("`", ""))))


def _subst(candidate: str) -> str:
    """Angle-bracket placeholders — ``<name>`` — filled with a sample word,
    the way a person fills them before typing."""
    return re.sub(r"<[^<>\n]{1,60}>", "sample", candidate)


# ---------------------------------------------------------------- the world —

@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """One real git project with a story worktree and the state worktree,
    the launcher copied from this tree's plugin, and the marks the remedies
    name. A side branch cut from the first commit is merged into the main
    line at the end — the measured world of co-final-product-329-C1-2, the
    project's head a merge. Setup runs real git; the lint's judgements ask
    the hook alone."""
    tmp = tmp_path_factory.mktemp("printed-git-lines")
    home = tmp / "home"
    home.mkdir()
    root = tmp / "proj"
    root.mkdir()
    wt = root / ".worktrees" / "S-1.02"

    def git(where, *argv):
        done = subprocess.run(
            ["git", "-c", "user.name=A Person", "-c", "user.email=a@person",
             *argv],
            cwd=str(where), capture_output=True, text=True,
            env={"PATH": "/usr/bin:/bin", "HOME": str(home),
                 "GIT_CONFIG_GLOBAL": str(tmp / "gitconfig"),
                 "GIT_CONFIG_NOSYSTEM": "1"},
        )
        assert done.returncode == 0, (argv, done.stderr)
        return done.stdout.strip()

    git(root, "init", "-b", "main")
    (root / "src").mkdir()
    (root / "src" / "stats.py").write_text("x = 1\n", encoding="utf-8")
    git(root, "add", "src")
    git(root, "commit", "-m", "first")
    first = git(root, "rev-parse", "HEAD")
    git(root, "worktree", "add", "-b", BRANCH, str(wt))
    (wt / "src").mkdir(parents=True, exist_ok=True)
    (wt / "src" / "more.py").write_text("y = 2\n", encoding="utf-8")
    git(wt, "add", "src")
    git(wt, "commit", "-m", "story work")
    fid = git(wt, "rev-parse", "HEAD")
    (root / "docs.md").write_text("hello\n", encoding="utf-8")
    git(root, "add", "docs.md")
    git(root, "commit", "-m", "root moves on")
    git(root, "worktree", "add", "-b", STATE_BRANCH, str(root / ".factory"))
    sid = git(root / ".factory", "rev-parse", "--short", "HEAD")
    (root / ".factory" / "factory.toml").write_text(
        'schema = 1\n\n[hooks.rules.auto-allow]\nscope = "core"\n\n'
        '[commands]\ntest = "true"\nlint = "true"\n', encoding="utf-8")
    # the root's own head moves past the state branch's commit, so the
    # project's tree is the project's own tree for the wall (a reading head
    # equal to the state branch's commit reads as the state branch's)
    (root / "after.md").write_text("later\n", encoding="utf-8")
    git(root, "add", "after.md")
    git(root, "commit", "-m", "root moves past the state branch")
    pre_merge = git(root, "rev-parse", "HEAD")
    # C1-2's measured world: a side branch cut from the first commit, a
    # commit on it, and the merge of it into the main line — the commits a
    # plain rev-list count sweeps into the range's number
    git(root, "switch", "-C", "side-work", first)
    (root / "side.txt").write_text("s\n", encoding="utf-8")
    git(root, "add", "side.txt")
    git(root, "commit", "-m", "side work")
    side_tip = git(root, "rev-parse", "HEAD")
    git(root, "switch", "main")
    git(root, "merge", "--no-ff", "-m", "bring the side in", "side-work")
    merged_head = git(root, "rev-parse", "HEAD")

    launch, plugin = helpers.launch_copy(tmp / "launcher-copy")
    return SimpleNamespace(
        tmp=tmp, root=root, wt=wt, first=first, fid=fid, sid=sid,
        root_head=merged_head, launch=launch, plugin=plugin, home=home,
        side_tip=side_tip, pre_merge_head=pre_merge,
    )


def _call(world, text, caller):
    """One Bash command through the real hook for the caller."""
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "session_id": "printed-git-lines", "cwd": str(world.root),
               "permission_mode": "default",
               "tool_input": {"command": text}}
    if caller is not None:
        payload["agent_type"] = CALLER_IDS[caller]
        payload["agent_id"] = "printed-git-lines"
    environment = {
        "VSDD_FACTORY_ROOT": str(world.root),
        "VSDD_EVENTS_DIR": str(Path(world.root) / ".factory" / "events"),
        "HOME": str(world.tmp), "LC_ALL": "C",
        "CLAUDE_PLUGIN_ROOT": str(world.plugin), "TMPDIR": str(world.tmp),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    done = helpers.launch("sh", world.launch, ["hook", "gate"],
                          Path(world.root), stdin_text=json.dumps(payload),
                          env=environment)
    return done.returncode, (done.stdout or "") + (done.stderr or "")


def _play(world, text, callers=MAIN):
    """The command, played once per caller; answers as (refused, tail)."""
    return {c: _call(world, text, c) for c in callers}


def _refused(answer) -> bool:
    code, out = answer
    return code != 0


# --------------------------------------------------------------- the controls

def test_world_controls(world):
    """The premise, measured: the HEAD form of a range is a session's to run,
    and the same range by two commit ids is refused to the main session."""
    head_form = _play(world, f"git -C {world.wt} log --oneline HEAD~1..HEAD")
    assert not _refused(head_form["main"]), head_form
    by_ids = _play(world, f"git -C {world.root} log --no-renames --name-only "
                          f"{world.first}..{world.fid}")
    assert _refused(by_ids["main"]), by_ids


# -------------------------------------------------------------- the lint ----

def _node_problems(*, rel, node, text, printed, const_name,
                   composed, excused, listed, played, world=None):
    """One string node's judgment, the per-node half of :func:`_violations`:
    a test hands it the tree of a synthetic source as readily as the walk
    hands it a module's (ORCH-1538 part (d)). Answer the problems the node
    contributes, ``[]`` when it is clean."""
    if not _names_git(printed):
        return []
    if PERSONS.search(printed) or PERSONS.search(text):
        return []
    if const_name is not None and const_name in composed:
        return []
    if any(needle in text for needle in listed + excused):
        return []
    spans = _spans(printed)
    if not spans:
        # a node that names git, is not marked, listed or excused, and
        # gives no candidate fails: the rule fails when it cannot read a
        # string (ORCH-1538)
        return [(rel, node.lineno, printed[:80],
                 "names git and gives no candidate")]
    problems = []
    for candidate in spans:
        typed = _subst(candidate)
        if typed not in played:
            played[typed] = _refused(_call(world, typed, "main"))
        if not played[typed]:
            continue
        try:
            shlex.split(typed)
        except ValueError as exc:
            problems.append((rel, node.lineno, candidate,
                             f"a person cannot paste it: shlex {exc}"))
            continue
        problems.append((rel, node.lineno, candidate, "refused"))
    return problems


def _violations(world):
    """The printed strings that name a refused git command and neither say
    whose step they are nor stand on a list, with the candidate that
    condemns each."""
    problems = []
    played = {}
    for path in sorted(_PLUGIN.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        composed = _composed_constants(tree)
        docstrings = _docstring_ids(tree)
        rel = f"next/{path.relative_to(_NEXT)}"
        in_plugin = path.relative_to(_PLUGIN).as_posix()
        excused = [needle for file, needle, _why in NOT_A_REMEDY
                   if file == in_plugin]
        listed = [needle for file, _owner, needle
                  in OWED_BY_PARTS if file == rel]
        for node, text, printed, const_name in _string_nodes(tree):
            if id(node) in docstrings:
                continue
            problems.extend(_node_problems(
                rel=rel, node=node, text=text, printed=printed,
                const_name=const_name, composed=composed, excused=excused,
                listed=listed, played=played, world=world))
    return problems


def test_printed_git_strings_are_marked_listed_or_allowed(world):
    """The lint: every string node read whole, every span that names a git
    command — wherever the text stands it — played through the real hook for
    the main session; a refused command in a string that does not say whose
    step it is — and stands on no list — fails the lint (ORCH-1538; round 3
    widens the reach and the break rows plant the five escaped forms)."""
    problems = _violations(world)
    assert not problems, (
        f"{len(problems)} printed line(s) name a git command the main "
        "session is refused without saying whose step it is:\n"
        + "\n".join(f"  {f}:{n}: {c!r} ({why})"
                    for f, n, c, why in problems[:40]))


# ----------------------------------- the commands this round changed copy ---
# (co-final-product-329-C1-1: the person's words stand in prose, outside the
# command, so each of these extracts whole, splits, and carries no word over)

_CHANGED = (
    # (module, anchor in the printed text, extraction, the whole copy)
    ("next/plugins/vsdd-factory/py/vsdd/state/imports/apply.py",
     "see what is staged ", "paren", "git -C .factory status"),
    ("next/plugins/vsdd-factory/py/vsdd/state/imports/apply.py",
     "restore it in your own terminal (<sample>)",
     "const", "git -C .factory restore --worktree STATE.md"),
    ("next/plugins/vsdd-factory/py/vsdd/state/imports/apply.py",
     "restore it in your own terminal (<sample>)",
     "const", "git -C .factory restore --staged --worktree STATE.md"),
    ("next/plugins/vsdd-factory/py/vsdd/state/imports/apply.py",
     "read in your own terminal (git", "paren",
     "git -C .factory ls-tree -r --name-only <sample>"),
    ("next/plugins/vsdd-factory/py/vsdd/state/remotes.py",
     "which no remote of this ", "run",
     "git config branch.<sample>.remote <sample>"),
    ("next/plugins/vsdd-factory/py/vsdd/state/remotes.py",
     "; the git config runs in your own terminal", "run",
     "git config branch.<sample>.remote <sample>"),
    ("next/plugins/vsdd-factory/py/vsdd/state/remotes.py",
     "not its own name (the git config", "run",
     "git config branch.<sample>.merge refs/heads/<sample>"),
    ("next/plugins/vsdd-factory/py/vsdd/state/sync.py",
     "To put it back, in your own terminal: ", "colon",
     "git -C .factory -c core.hooksPath=/dev/null push <sample> "
     "refs/heads/<sample>:refs/heads/<sample>"),
    ("next/plugins/vsdd-factory/py/vsdd/state/sync.py",
     "or move the mount onto ", "colon",
     "git -C .factory reset --hard refs/remotes/<sample>/<sample>"),
    ("next/plugins/vsdd-factory/py/vsdd/state/imports/apply.py",
     "list it in your own terminal", "colon",
     "git -C .factory ls-tree -r --name-only HEAD"),
    ("next/plugins/vsdd-factory/py/vsdd/state/imports/apply.py",
     "then, in your own terminal: run git worktree prune", "run",
     "git worktree prune && <sample>"),
)

_EXTRACTORS = {
    "const": lambda printed: [printed.strip()]
    if printed.strip().startswith("git ") else [],
    "paren": lambda printed: [span.strip() for span in
                              re.findall(r"\(([^()\n]+)\)", printed)
                              if span.strip().startswith("git ")],
    "run": lambda printed: [segment.split("run ", 1)[1].strip()
                            for segment in re.split(r"[\n;]", printed)
                            if "run " in segment
                            and segment.split("run ", 1)[1].strip()
                            .startswith("git ")],
    "colon": lambda printed: [printed[match.end():].split("\n")[0].strip()
                              for match in re.finditer(r":\s+", printed)
                              if printed[match.end():].strip()
                              .startswith("git ")],
}


def test_changed_commands_copy_clean():
    """Every command this round changed extracts the way a person copies it
    — the text in parentheses, the tail after ``run ``, the text after the
    colon — and splits under shlex with no words left over: the extraction
    is the whole command and nothing else (co-final-product-329-C1-1)."""
    for rel, anchor, kind, want in _CHANGED:
        pieces = _printed_of(rel, anchor)
        assert pieces, (rel, anchor)
        if kind == "const":
            # the command is an assigned piece; the message that carries it
            # wraps it in the person's words, and the piece itself pastes
            commands = _printed_of(rel, want)
            assert any(piece.strip() == want for piece in commands), \
                (rel, want)
            shlex.split(want)
            continue
        copies_all = []
        for printed in pieces:
            copies_all.extend(_subst(one)
                               for one in _EXTRACTORS[kind](printed))
        assert _subst(want) in copies_all, (rel, anchor, copies_all)
        for copy in copies_all:
            shlex.split(copy)  # a person can paste every copy, words even
    # the words stand in prose around the command, never in it: no changed
    # message ends its command with a comma-word tail any more
    sources = "".join(
        (_NEXT / rel.removeprefix("next/")).read_text(encoding="utf-8")
        for rel in ("next/plugins/vsdd-factory/py/vsdd/state/imports/apply.py",
                    "next/plugins/vsdd-factory/py/vsdd/state/remotes.py",
                    "next/plugins/vsdd-factory/py/vsdd/state/sync.py"))
    assert "refs/heads/{STATE_BRANCH}:refs/heads/{STATE_BRANCH}, \"" \
        not in sources, "the comma-word tail is back"
    assert "remote <name> \"\n        \"in your own terminal\"" not in sources


# ------------------------------------------------- the repro lines (C1-2) ---

def _range_repro(scope):
    return mutation._repro_of(scope, mutation.Unmeasured(
        "range", ("unmeasured: range",)))


def test_measured_run_repro_pastes_bare(world):
    """The measured-run repro (gates.checks.mutation) builds a detached
    worktree: no HEAD form exists, the walls refuse it to a session, and the
    line a person pastes is bare — the person's words ride in the finding's
    suggestion, not in the line (the ruled second pass,
    co-final-product-329-C1-1)."""
    scope = SimpleNamespace(root=world.root, key="printed-git-lines",
                            head=world.fid)
    line = mutation._repro_command(scope, "true")
    assert not _marked(line), line  # a bare command: no words carried in it
    assert "person's" not in line, line  # no apostrophe a paste would choke
    shlex.split(line)
    answers = _play(world, line, REPRO_CALLERS)
    assert _refused(answers["main"]), answers


def _marked(text) -> bool:
    return bool(PERSONS.search(text))


def test_long_command_keeps_the_cut_inside_the_repro_cap(world):
    """A configured command longer than the finding's cap is cut by the
    finding's own cap and the mark says so (co-final-product-329-C2-2): the
    stored repro of a 1,012-character command with mixed quotes ends in the
    page's mark, the cut line splits by shlex up to the cut, and a short
    command's repro carries no mark. The person's words ride in the
    finding's suggestion (round 3, co-final-product-329-C1-1 and -C2-2)."""
    long_shell = ('echo "a\'b" \'c"d\' '
                  + " ".join(f"step{i} --flag value{i}" for i in range(50))
                  + " {report}")
    assert len(long_shell) > 1_000, len(long_shell)
    scope = SimpleNamespace(root=world.root, key="printed-git-lines-long",
                            head=world.fid, subject="printed-git-lines-long")
    line = mutation._repro_command(scope, long_shell)
    stored = treejob.finding(scope, "mutation", title="t", observed="o",
                             repro=line, clause="no-report")["repro"]
    assert stored.endswith(treejob.REPRO_CUT), stored
    assert shlex.split(stored[: -len(treejob.REPRO_CUT)]), stored
    short = mutation._repro_command(scope, "true")
    short_stored = treejob.finding(scope, "mutation", title="t",
                                   observed="o", repro=short)["repro"]
    assert "cut:" not in short_stored, short_stored


def _judged_unmeasured(world, monkeypatch, exc, **scope_fields):
    """The check's real judge with its measure raised: the finding the gate
    builds, suggestions and cut included."""

    class _Config:
        def command(self, _name):
            return "true"

    def raises(*_args, **_kwargs):
        raise exc

    monkeypatch.setattr(mutation, "_measure", raises)
    fields = {"root": world.root, "key": "printed-git-lines",
              "head": world.fid, "subject": "printed-git-lines",
              "tree": str(world.root), "config": _Config()}
    fields.update(scope_fields)
    scope = SimpleNamespace(**fields)
    outcome = mutation._judge(scope, {})
    made, = outcome.findings
    return made


def test_a_refused_repro_finding_carries_the_words_in_its_suggestion(
        world, monkeypatch):
    """A cannot-measure finding whose repro is the measured-run line — which
    carries no suggestion on the base — gains the person's words as its
    suggestion, and its repro is the bare pasteable line (the ruled join;
    co-final-product-329-C1-1)."""
    made = _judged_unmeasured(
        world, monkeypatch, mutation.Unmeasured(
            "no-report", ("mutation: the command wrote no report (exit -1)",)))
    assert made["suggestion"] == mutation._PERSONS_STEP, made
    assert _marked(made["suggestion"]), made
    assert made["repro"] == mutation._repro_command(
        SimpleNamespace(root=world.root, key="printed-git-lines",
                        head=world.fid), "true"), made
    assert len(made["suggestion"]) <= 600, made


def test_the_ids_range_finding_carries_the_words_and_the_head_form_none(
        world, monkeypatch):
    """The two range repros parted: the ids form's finding carries the
    person's words in its suggestion, the HEAD form's carries none (the
    ruled join; co-final-product-329-C1-1)."""
    made = _judged_unmeasured(
        world, monkeypatch, mutation.Unmeasured(
            "range", ("unmeasured: range",)),
        base=world.first, head="0" * 40)
    assert f"{world.first}..{'0' * 40}" in made["repro"], made
    assert made["suggestion"] == mutation._PERSONS_STEP, made

    made = _judged_unmeasured(
        world, monkeypatch, mutation.Unmeasured(
            "range", ("unmeasured: range",)),
        base=world.first, head=world.root_head)
    assert "HEAD~" in made["repro"], made
    assert made["suggestion"] == "", made


def test_the_config_line_findings_are_not_touched(world, monkeypatch):
    """The findings whose repro is the config line are not touched by the
    join: a vsdd read the walls allow, no person's words (the ruled join)."""
    made = _judged_unmeasured(
        world, monkeypatch, mutation.Unmeasured(
            "placeholder", ("mutation: the placeholder is missing",)))
    assert made["suggestion"] == "", made
    assert made["repro"].startswith("vsdd "), made


def test_the_standing_suggestions_gain_the_words(world, monkeypatch):
    """The two scored findings keep their standing suggestion word for word
    and gain the person's words behind them, the whole inside the 600
    characters treejob.finding stores (the ruled join)."""
    module_a = SimpleNamespace(name="m", criticality="core")
    module_b = SimpleNamespace(name="m2", criticality="core")
    tallies = {"src/a.py": SimpleNamespace(detected=1, undetected=3,
                                           pending=0),
               "src/b.py": SimpleNamespace(detected=0, undetected=0,
                                           pending=0)}

    class _Cfg:
        def command(self, _name):
            return "true"

        def get(self, _section, key):
            return {"core": 1} if key == "kill_rate" else {}

    scope = SimpleNamespace(root=world.root, base=world.first,
                            head=world.fid, key="printed-git-lines",
                            subject="printed-git-lines",
                            tree=str(world.root), config=_Cfg())
    monkeypatch.setattr(
        mutation, "_measure", lambda *a, **k: (tallies, [module_a, module_b]))
    monkeypatch.setattr(mutation, "component_sets", lambda *a, **k: False)
    monkeypatch.setattr(mutation.modules, "read", lambda *a, **k: [module_a,
                                                                   module_b])
    monkeypatch.setattr(
        mutation.modules, "module_of",
        lambda _mods, relative: module_a if relative.endswith("a.py")
        else module_b)
    import vsdd.state.verdicts as verdicts
    monkeypatch.setattr(verdicts, "changed_files",
                        lambda *a, **k: ["src/a.py", "src/b.py"])

    outcome = mutation._judge(scope, {})
    suggestions = {finding["title"]: finding["suggestion"]
                   for finding in outcome.findings}
    assert suggestions["module m2 has no kill rate"] == (
        "run every mutant of the module, or grow its valid count; "
        + mutation._PERSONS_STEP), suggestions
    assert suggestions["module m is under its kill rate"] == (
        "write tests that kill the module's surviving mutants; "
        + mutation._PERSONS_STEP), suggestions
    for suggestion in suggestions.values():
        assert len(suggestion) <= 600, suggestion


def test_the_head_guard_prints_the_story_ids(world, monkeypatch):
    """C1-2, the open part, through the real check: the guard of
    ::_head_range — the head is the tree's own HEAD — is what stands between
    the ids form and a ``HEAD~<n>`` that walks the ROOT's history. The
    story's head here is one commit past the base while the root's HEAD is
    one first-parent step past it: without the guard, ``HEAD~1..HEAD``
    lists the root's files, not the story's (the break row
    pgl-head-guard-deleted plants the guard's removal)."""

    def git(*argv):
        done = subprocess.run(
            ["git", "-c", "user.name=A Person", "-c", "user.email=a@person",
             *argv],
            cwd=str(world.root), capture_output=True, text=True,
            env={"PATH": "/usr/bin:/bin", "HOME": str(world.home),
                 "GIT_CONFIG_GLOBAL": str(world.tmp / "gitconfig"),
                 "GIT_CONFIG_NOSYSTEM": "1"})
        assert done.returncode == 0, (argv, done.stderr)
        return done.stdout.strip()

    tree = git("rev-parse", f"{world.pre_merge_head}^{{tree}}")
    head = git("commit-tree", tree, "-p", world.pre_merge_head,
               "-m", "story guard work")

    made = _judged_unmeasured(
        world, monkeypatch, mutation.Unmeasured(
            "range", ("unmeasured: range",)),
        base=world.pre_merge_head, head=head)
    line = made["repro"]
    assert f"{world.pre_merge_head}..{head}" in line, line
    assert "HEAD~" not in line, line
    shlex.split(line)
    assert made["suggestion"] == mutation._PERSONS_STEP, made


def test_range_repro_runs_in_head_forms(world):
    """The range repro (gates.checks.mutation) gives the HEAD form where the
    head is the worktree's own: played, the hook does not refuse it to the
    main session (ORCH-1538, R38)."""
    scope = SimpleNamespace(root=world.root, base=world.pre_merge_head,
                            head=world.root_head, key="printed-git-lines")
    line = _range_repro(scope)
    assert "HEAD~" in line, line
    answers = _play(world, line, REPRO_CALLERS)
    assert not _refused(answers["main"]), answers


def test_range_repro_fallback_pastes_bare(world):
    """Where the head is not the tree's own, the ids stand and the line
    pastes bare; its finding's suggestion says whose step it is (tested
    with the real check below)."""
    scope = SimpleNamespace(root=world.root, base=world.first,
                            head="0" * 40, key="printed-git-lines")
    line = _range_repro(scope)
    assert str(scope.head) in line and not _marked(line), line
    shlex.split(line)


def test_range_with_a_merge_and_an_off_chain_base_prints_ids(world):
    """C1-2 (a): a merge in the range whose base is no commit of the
    first-parent chain — the ids stand; the HEAD~<plain count> form the
    first round printed swept the merge's commits into the count and read a
    commit before the base."""
    scope = SimpleNamespace(root=world.root, base=world.side_tip,
                            head=world.root_head, key="printed-git-lines")
    line = _range_repro(scope)
    assert f"{world.side_tip}..{world.root_head}" in line, line
    shlex.split(line)


def test_range_when_the_root_head_is_not_the_head_prints_ids(world):
    """C1-2 (b): a scope whose root HEAD is not the head, with a range that
    can be counted, gets the ids form."""
    scope = SimpleNamespace(root=world.root, base=world.first,
                            head=world.fid, key="printed-git-lines")
    line = _range_repro(scope)
    assert f"{world.first}..{world.fid}" in line, line
    shlex.split(line)


def test_head_form_lists_the_same_files_as_the_ids(world):
    """C1-2 (c): where the head is the tree's own and the base sits on the
    first-parent chain, the printed ``HEAD~<n>..HEAD`` names a boundary
    that is the base's own commit — ``rev-parse HEAD~<n>`` reads it back —
    and its ``log --name-only`` lists the same files ``<base>..<head>``
    lists, the merge in the range included: the first round's bug (a
    range counted over a merge walking HEAD~ past the base) is gone."""
    scope = SimpleNamespace(root=world.root, base=world.first,
                            head=world.root_head, key="printed-git-lines")
    line = _range_repro(scope)
    found = re.search(r"HEAD~(\d+)\.\.HEAD", line)
    assert found is not None, line
    count = int(found.group(1))

    def git(*argv):
        done = subprocess.run(["git", *argv], cwd=str(world.root),
                              capture_output=True, text=True,
                              env={"PATH": "/usr/bin:/bin",
                                   "GIT_CONFIG_NOSYSTEM": "1"})
        assert done.returncode == 0, (argv, done.stderr)
        return done.stdout

    assert git("rev-parse", f"HEAD~{count}").strip() == world.first
    by_base = git("log", "--no-renames", "--name-only", "--format=",
                  f"{world.first}..{world.root_head}")
    by_head = git("log", "--no-renames", "--name-only", "--format=",
                  f"HEAD~{count}..HEAD")
    assert by_base == by_head, (by_base, by_head)
    answers = _play(world, line, REPRO_CALLERS)
    assert not _refused(answers["main"]), answers


# ------------------------------------- the remedies of this part's files ----

def test_release_merge_remedies_say_whose_step(world):
    """M-CONFLICT's two remedies (gates.release_land) say the merge runs in
    the person's own terminal, and the command the play asks the hook about
    is the remedy's own (ORCH-1539, merge-guard/integrate_on_guarded;
    round 3 plays 'git merge <work branch>' at the release branch)."""
    text = release_land._conflict_text(
        SimpleNamespace(version="1.2.0", branch_work="release/1.2.0-w"),
        "release/1.2.0", None, "")
    assert "git merge release/1.2.0-w" in text and _marked(text), text
    line = release_land._conflict_line(
        SimpleNamespace(version="1.2.0", branch_work="release/1.2.0-w"),
        "release/1.2.0", SimpleNamespace(url="https://x/pr/7"))
    assert "git merge release/1.2.0-w" in line and _marked(line), line
    answers = _play(world, "git merge release/1.2.0-w")
    if _refused(answers["main"]):
        assert _marked(text) and _marked(line), (answers, text, line)


def test_switch_remedy_says_whose_step(world):
    """The HEAD-not-in-a-form remedy (rules.merge_guard) names the person's
    terminal (ORCH-1538)."""
    assert _marked(merge_guard._PERSON_FIX), merge_guard._PERSON_FIX
    answers = _play(world, f"git -C {world.wt} switch {BRANCH}")
    if _refused(answers["main"]):
        assert _marked(merge_guard._PERSON_FIX), answers


def _source_of(rel: str) -> str:
    return (_NEXT / rel.removeprefix("next/")).read_text(encoding="utf-8")


def _printed_of(rel: str, anchor: str) -> list:
    """Every printed node text of a file whose text carries the anchor,
    read whole the way the message prints."""
    out = []
    for path in sorted(_PLUGIN.rglob("*.py")):
        if f"next/{path.relative_to(_NEXT)}" != rel:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for _node, _text, printed, _name in _string_nodes(tree):
            if anchor in printed:
                out.append(printed)
    return out


def test_branch_rename_remedy_says_whose_step(world):
    """The stuck-RC remedy (state.cmd_init) says whose the branch rename is,
    read from the printed string whole, never a window of the source
    (ORCH-1538; round 3)."""
    rel = "next/plugins/vsdd-factory/py/vsdd/state/cmd_init.py"
    pieces = _printed_of(rel, "to start clean again")
    assert pieces, rel
    for piece in pieces:
        assert _marked(piece), piece
    answers = _play(world, f"git -C {world.root} branch -m {STATE_BRANCH} "
                           f"{STATE_BRANCH}-old")
    if _refused(answers["main"]):
        assert all(_marked(piece) for piece in pieces), answers


def test_bare_member_clone_remedy_says_whose_step(world):
    """The bare member's remedy (state.cmd_init, the door) says the clone is
    run in the person's own terminal, read from the printed string whole,
    never a window of the source — the wall refuses it to a session with
    read-walls/class_denied (the additions of the co-final-product-141
    report, measured through the shipped hook)."""
    rel = "next/plugins/vsdd-factory/py/vsdd/state/cmd_init.py"
    pieces = _printed_of(rel, "clone the member ")
    assert pieces, rel
    marked = [piece for piece in pieces if "git clone <url>" in piece]
    assert marked, pieces
    for piece in marked:
        assert _marked(piece), piece
    answers = _play(world, f"git clone {REMOTE_URL} "
                           f"{world.root / 'members' / 'api'}")
    if _refused(answers["main"]):
        assert all(_marked(piece) for piece in marked), answers


def test_hub_member_standing_sentences_keep_their_words():
    """The door's sentence (the additions of 13:49 on 2026-12-08) keeps
    ``no work tree``, ``git clone`` and the person's words in the answer,
    read from the printed string whole (co-final-product-329-r2-C1-1):
    some piece of the door's answer holds ``no work tree``, and every piece
    that does carries the clone and the words."""
    rel = "next/plugins/vsdd-factory/py/vsdd/state/cmd_init.py"
    pieces = _printed_of(rel, "clone the member ")
    assert pieces, rel
    door = [piece for piece in pieces if "no work tree" in piece]
    assert door, pieces
    for piece in door:
        assert "git clone" in piece and _marked(piece), piece


def test_remote_choice_remedies_say_whose_step(world):
    """The remote-choice remedies (state.remotes): every refusing arm says
    whose step the git config is, the words standing before the command as
    the none arm first worded it (ORCH-1539, merge-guard/opaque_git; round
    2 takes the ambiguous and other_ref arms off the second-pass list)."""
    rel = "next/plugins/vsdd-factory/py/vsdd/state/remotes.py"
    none_arm = _printed_of(rel, "the repository has no remote")
    unlisted = _printed_of(rel, "which no remote of this ")
    ambiguous = _printed_of(rel, "; the git config runs in your own terminal")
    other_ref = _printed_of(rel, "not its own name (the git config")
    assert none_arm and unlisted and ambiguous and other_ref, (
        none_arm, unlisted, ambiguous, other_ref)
    answers = _play(world, f"git -C {world.root} config "
                           f"branch.{BRANCH}.remote origin")
    refused = _refused(answers["main"])
    for pieces in (none_arm, unlisted, ambiguous, other_ref):
        for piece in pieces:
            assert _marked(piece), piece
            if refused:
                assert _marked(piece), (answers, piece)


def test_sync_error_carriers_say_whose_step(world):
    """Every carrier of a missing, rewritten or diverged result of
    state.sync names the terminal before its command (the ruled second
    pass, the second confirmer's parts (2) to (4); the diverged answer's
    leading sentence the ruled third pass, co-final-product-329-C2-1 part
    (d)): the preflight's missing carrier, the push step's two results
    (the one wording of `push_step_words`), the second listing's missing
    carrier, the rewritten carrier, the no-shared-history carrier and the
    diverged carrier. Each carrier is read through a stem of its own, and
    the door — the pieces of that stem that hold the words — is never
    empty and always marked, so a break that takes the words out turns
    the test red."""
    rel = "next/plugins/vsdd-factory/py/vsdd/state/sync.py"
    for stem in (">. To put it back, in your own terminal: ",
                 "gone. To put it back, in your own terminal: ",
                 "branch. To put it back, ",
                 "combined or pushed. To put it back, in your own ",
                 ": nothing was pushed. To put it back, in your own ",
                 "state back, in your own ",
                 "The merge runs in your own terminal: "):
        pieces = _printed_of(rel, stem)
        assert pieces, stem
        door = [piece for piece in pieces if "in your own terminal: " in piece]
        assert door, (stem, pieces)
        for piece in door:
            assert _marked(piece), (stem, piece)


def test_the_carriers_words_stand_inside_the_status_cut():
    """The words of every carrier a status or a record cuts stand inside
    the 200 characters of status_team._ERROR_CHARS, measured on the real
    rendered strings with a remote's name of 6 and of 40 characters and
    with one and with eight authors' names in the rewritten error (the
    ruled second pass, the confirmer's measure at part (3))."""
    source = (_NEXT / "plugins/vsdd-factory/py/vsdd/state/sync.py") \
        .read_text(encoding="utf-8")
    tree = ast.parse(source)

    def rendered(stem, env):
        for node, _text, printed, _name in _string_nodes(tree):
            if stem in printed:
                expression = ast.Expression(
                    body=ast.fix_missing_locations(node))
                return eval(compile(expression, "<carrier>", "eval"),
                            dict(env))
        raise AssertionError(stem)

    short, long = "shared", "r" * 40
    one = ["Grace"]
    eight = ["Ada", "Bob", "Cid", "Dee", "Eve", "Fay", "Gil", "Hal"]
    carriers = (
        (">. To put it back, in your own terminal: ",
         {"note": f"{short} holds no factory-artifacts branch to take "
                  "state from", "remote": short,
          "STATE_BRANCH": STATE_BRANCH}),
        (">. To put it back, in your own terminal: ",
         {"note": f"{long} holds no factory-artifacts branch to take "
                  "state from", "remote": long,
          "STATE_BRANCH": STATE_BRANCH}),
        ("gone. To put it back, in your own terminal: ",
         {"remote": short, "STATE_BRANCH": STATE_BRANCH}),
        ("gone. To put it back, in your own terminal: ",
         {"remote": long, "STATE_BRANCH": STATE_BRANCH}),
    )
    words = "in your own terminal:"
    for stem, env in carriers:
        message = rendered(stem, env)
        end = message.find(words) + len(words)
        assert end < 200, (stem, env, end, message)
    for remote in (short, long):
        for names in (one, eight):
            message = rendered(
                "combined or pushed. To put it back, in your own ",
                {"remote": remote, "names": names, "count": len(names),
                 "seen_head": "a" * 12, "STATE_BRANCH": STATE_BRANCH})
            end = message.find(words) + len(words)
            assert end < 200, (remote, len(names), end, message)
            # the rewritten carrier's names say whose they are — the
            # authors of the lost commits the reset drops — behind the
            # words, never beside `the remote's history`
            # (co-final-product-329-r2-C2-3)
            assert message.find(", which drops the lost commits (by ") \
                > message.find(words), message
            pushed = rendered(
                ": nothing was pushed. To put it back, in your own ",
                {"remote": remote, "built_on": "a" * 12,
                 "detail": f"the state branch on {remote} no longer "
                           f"contains {'a' * 12}",
                 "STATE_BRANCH": STATE_BRANCH})
            end = pushed.find(words) + len(words)
            assert end < 200, (remote, end, pushed)
    # the diverged carrier's leading sentence
    # (co-final-product-329-C2-1 part (d)), measured at a conflicted path
    # of 36 and of 120 characters, with the loader's reason of the
    # ORCH-873 arm and with one and with eight authors
    loader = ("the two sides' edits of factory.toml merge into a file that "
              "does not load (Cannot declare twice)")
    for path_length in (36, 120):
        for names in (one, eight):
            message = rendered(
                "The merge runs in your own terminal: ",
                {"first": {"path": "p" * path_length}, "words": loader,
                 "head": "a" * 12, "listed": "b" * 12,
                 "names": names, "count": len(names)})
            end = message.find(words) + len(words)
            assert end < 200, (path_length, len(names), end, message)


def test_a_node_that_names_git_and_gives_no_candidate_fails():
    """A node that names a git verb and yields no candidate fails the lint
    with a problem of its own (ORCH-1538 part (d)): 'run git  status
    first' — two spaces — matches the verb in ::_names_git and gives no
    span, and ::_node_problems handed the tree of a synthetic source names
    it 'names git and gives no candidate'."""
    tree = ast.parse('_Z = "run git  status first"\n')
    problems = []
    for node, text, printed, const_name in _string_nodes(tree):
        problems.extend(_node_problems(
            rel="synthetic/source.py", node=node, text=text, printed=printed,
            const_name=const_name, composed=_composed_constants(tree),
            excused=[], listed=[], played={}))
    assert ("synthetic/source.py", 1, "run git  status first",
            "names git and gives no candidate") in problems, problems


def test_sync_remedy_lines_paste_whole():
    """The remedies of command:sync (state.sync.remedy) are bare commands,
    a person pastes each whole (the four landed readers of the line take it
    as printed): whose step it is stands in the carrier, and the lint names
    the four arms on NOT_A_REMEDY (ORCH-1539, the ruled second pass)."""
    arms = (
        sync.remedy({"state": "missing", "remote": "shared", "error": "x"}),
        sync.remedy({"state": "rewritten", "remote": "shared",
                     "built_on": "a" * 40, "error": "x"}),
        sync.remedy({"state": "diverged", "remote": "shared", "error": "x"}),
        sync.remedy({"state": "diverged", "remote": "shared",
                     "error": "the two sides' edits of a.md merge into"}),
    )
    for line in arms:
        assert line.startswith("git -C .factory"), line
        assert not PERSONS.search(line), line
        shlex.split(line)  # a person pastes it whole
    assert arms[2] == ("git -C .factory merge "
                       "refs/remotes/shared/factory-artifacts, then "
                       "vsdd sync"), arms[2]


def test_push_undo_remedy_says_whose_step(world):
    """The link's push refusal (state.sync, _PUSH_REFUSAL) keeps the undo's
    terminal named before the path, inside the status's cut (ORCH-1538)."""
    line = sync._PUSH_REFUSAL.format(built_on="a" * 12, path="<p>")
    assert "reset --soft" in line and _marked(line), line
    answers = _play(world, f"git -C {world.root / '.factory'} reset --soft "
                           f"{world.sid}")
    if _refused(answers["main"]):
        assert _marked(line), answers


def test_import_remedies_say_whose_step(world):
    """The import's remedies (state.imports.apply): the staged status, the
    whole-mount restore, the two by-name restores, the names-them note, the
    tip listing and the archive-tag listing all name the person's terminal,
    and the commands they wrap extract whole (ORCH-1538/1539; round 2)."""
    rel = "next/plugins/vsdd-factory/py/vsdd/state/imports/apply.py"
    for anchor in ("see what is staged ",
                   "restore them (git -C .factory restore --staged "
                   "--worktree .)",
                   "restore it in your own terminal (<sample>)",
                   "the status runs in your own terminal",
                   "read in your own terminal (git",
                   "list it in your own terminal"):
        pieces = _printed_of(rel, anchor)
        assert pieces, anchor
        for piece in pieces:
            assert _marked(piece), (anchor, piece)


def test_mount_remedies_say_whose_step(world):
    """The mount remedies (state.imports.apply, the closed table's rows)
    name the person's terminal for the prune and the add, the command
    whole and last after its colon (ORCH-1538, round 2; the pins of
    tests/unit/test_importer_cmd.py were brought level)."""
    assert _marked(apply_mod._M3), apply_mod._M3
    assert apply_mod._M3.endswith(f"run {apply_mod._MOUNT_CMD}"), apply_mod._M3
    assert _marked(apply_mod._M3_PRUNED), apply_mod._M3_PRUNED
    stray = apply_mod._m3_stray(".factory.aside")
    assert _marked(stray) and "git worktree prune && " in stray, stray


def test_played_calls_answer_as_measured(world):
    """The hook's refusals the rider names, measured in this world: the
    hooks-path push, the resets and the state-directory reads are refused to
    the main session (the premise of the person's words)."""
    factory = world.root / ".factory"
    for text in (
        f"git -C {factory} -c core.hooksPath=/dev/null push origin "
        f"refs/heads/{STATE_BRANCH}:refs/heads/{STATE_BRANCH}",
        f"git -C {factory} reset --hard "
        f"refs/remotes/origin/{STATE_BRANCH}",
        f"git -C {factory} status",
        f"git -C {factory} ls-tree -r --name-only HEAD",
        f"git -C {factory} restore --staged --worktree .",
    ):
        answers = _play(world, text)
        assert _refused(answers["main"]), (text, answers)


def test_owed_lines_stand_their_parts():
    """While the seven other parts stand unpaid, their lines are named here,
    each with its file and owner; each later part takes its lines off the
    list. A needle that no longer stands means the part moved its line: the
    list is pruned by that part's round."""
    for rel, owner, needle in OWED_BY_PARTS:
        text = _source_of(rel)
        assert needle in text, (owner, rel, needle)


def test_the_lint_folds_a_plus_of_constants_into_one_string():
    """ORCH-2067: `git` and its verb in two string pieces joined by a plus
    sign are read as the one printed string — a ``+`` of string constants
    and of f-strings is folded before the lint reads it. The other forms
    the finding names stay open after 1.0; the module docstring names
    them."""
    tree = ast.parse(
        "WORDS = ('to undo, in your own terminal: run git '\n"
        "         + 'push origin main')\n")
    got = [(printed, name)
           for _n, _t, printed, name in _string_nodes(tree)]
    assert got == [("to undo, in your own terminal: run git push origin main",
                    "WORDS")], got
    # the folded string is judged as a whole: its span carries the words
    assert _marked("to undo, in your own terminal: run git push origin main")
    # the f-string half of the fold: a chain whose piece is an f-string is
    # folded into one node too, and the interpolation stands in the
    # printed text as the sample a person fills (co-final-product-329-r3
    # -C1-2)
    tree = ast.parse(
        "verb = 'push'\n"
        "F_WORDS = (f'to undo, in your own terminal: run git {verb} '\n"
        "           + 'origin main')\n"
        "BARE = f'to undo, run {verb} ' + 'origin main'\n")
    got = [(printed, name)
           for _n, _t, printed, name in _string_nodes(tree)]
    assert got == [
        ("push", "verb"),
        ("to undo, in your own terminal: run git <sample> origin main",
         "F_WORDS"),
        ("to undo, run <sample> origin main", "BARE"),
    ], got
    assert _marked("to undo, in your own terminal: run git <sample> origin main")
    # the same chain without the words is not marked
    assert not _marked("to undo, run <sample> origin main")


def test_the_mints_vain_refusal_says_whose_step_missing(mint_pair, monkeypatch):
    """co-final-product-329-C2-1 part (e): the mint's vain refusal is
    worded by the sync's one function — the push's missing carrier names
    the person's own terminal."""
    from vsdd.state import requests as requests_store
    import vsdd.state.sync_push as sync_push_module

    def missing(*args, **kwargs):
        return {"verdict": "missing", "remote_head": "",
                "error": "the remote holds nothing"}

    monkeypatch.setattr(sync_push_module, "push_commit", missing)
    ns = mint_pair
    with pytest.raises(requests_store.StoreRefused) as raised:
        requests_store.request_new(ns.origin, title="Feature: fold",
                                   body="Fold it.\n")
    message = str(raised.value)
    assert "To put it back, in your own terminal: " in message, message
    assert PERSONS.search(message), message
    assert "git -C .factory -c core.hooksPath=/dev/null push " in message, \
        message


def test_the_mints_vain_refusal_says_whose_step_rewritten(
        mint_pair, monkeypatch):
    """co-final-product-329-C2-1 part (e): the mint's rewritten refusal is
    worded by the sync's one function — the carrier names the person's own
    terminal and the head the push restores."""
    from vsdd.state import requests as requests_store
    import vsdd.state.sync_push as sync_push_module

    def lying(*args, **kwargs):
        return {"verdict": "rewritten", "remote_head": "r" * 40,
                "error": "the state branch on shared no longer contains "
                         f"{kwargs.get('built_on', '')}"}

    monkeypatch.setattr(sync_push_module, "push_commit", lying)
    ns = mint_pair
    with pytest.raises(requests_store.StoreRefused) as raised:
        requests_store.request_new(ns.origin, title="Feature: fold",
                                   body="Fold it.\n")
    message = str(raised.value)
    assert ": nothing was pushed. To put it back, in your own " in message, \
        message
    assert "push the old head back with " \
        "git -C .factory -c core.hooksPath=/dev/null push shared " in message, \
        message
    assert PERSONS.search(message), message


def test_the_push_steps_rewritten_result_carries_built_on(tmp_path, monkeypatch):
    """co-final-product-329-r2-C2-2: the push step's rewritten result
    carries built_on, so the carrier's push command and the remedy's first
    clause name the same commit (R0)."""
    from tests.unit._team_sync import pair
    from vsdd.state.sync import remedy as sync_remedy, sync as run_sync
    import vsdd.state.sync_push as sync_push_module

    ns = pair(tmp_path)
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    work = ns.origin / ".factory"
    (work / "hand.txt").write_text("a local commit", encoding="utf-8")
    done = subprocess.run(["git", "add", "-A"], cwd=work,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    done = subprocess.run(["git", "commit", "-qm", "a local commit"], cwd=work,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr

    def lying(*args, **kwargs):
        return {"verdict": "rewritten", "remote_head": "r" * 40,
                "error": "the state branch on shared no longer contains "
                         f"{kwargs.get('built_on', '')}"}

    monkeypatch.setattr(sync_push_module, "push_commit", lying)
    answer = run_sync(ns.origin, "sync")
    assert answer["state"] == "rewritten", answer
    first_clause = sync_remedy(answer).split(", or ")[0]
    assert first_clause.startswith(
        "git -C .factory -c core.hooksPath=/dev/null push shared "), first_clause
    # the carrier and the remedy name one commit: the error ends with the
    # same push the remedy's first clause names
    assert answer["error"].endswith(first_clause), (answer["error"], first_clause)
