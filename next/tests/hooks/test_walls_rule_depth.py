"""The segments at every depth (round fix-walls-rule-2): the recursive
search judged inside every segment the command runs (ORCH-52), the reads of
a segment the reader placed nowhere judged at its placements (ORCH-45 part
(a)), the unread shell string that moves or walks refused (ORCH-45 part (b)),
and a recursive root at a kept worktree's parent judged for every row
(finding fix-walls-rule-C1-1). Every call runs through the real hook entry
with the read-walls row alone."""

from __future__ import annotations

import os
import shlex
import subprocess

import pytest

from tests.hooks.test_spike_walled_differential import build, git
from tests.hooks.test_walls_read_rule import (
    HOLDOUT_EVALUATOR,
    IMPLEMENTER,
    SCENARIO_REVIEWER,
    SPIKE_RUNNER,
    allowed,
    blocks,
    make,
    tool_payload,
)

SCENARIO_WORD = "attacker"


def run(project, command, agent=IMPLEMENTER):
    return tool_payload("Bash", {"command": command}, agent=agent)


def test_recursive_segments_at_every_depth(tmp_path):
    """ORCH-52: a recursive search is judged inside every segment the
    command runs, at the segment's own placement — the subshell that cd's,
    the bare subshell, the brace group, the shell's command string — and a
    recursive segment the reader placed nowhere names no root, so it is
    refused `ancestor_search` for a row whose denied classes have globs, the
    remedy typed. Measured through the real hook entry: the eight commands
    refused for the implementer and for the main session, the two evaluator
    rows refused, and the ordinary searches of the state's own directories
    and of the project kept passing. Break: the inner walk in `_bash`
    reduced to the top-level segments only, and the subshell rows exit 0;
    the unplaced refusal out, and the unplaced rows exit 0."""
    project = make(tmp_path)
    (project / ".factory" / "local" / "runs").mkdir(parents=True, exist_ok=True)
    (project / ".factory" / "local" / "runs" / "r1.md").write_text(
        "run record\n", encoding="utf-8")
    eight = (
        "(cd .factory && grep -rn attacker .)",
        "(grep -rn attacker .factory)",
        "{ grep -rn attacker .factory; }",
        "true && (grep -rn attacker .factory)",
        "sh -c 'grep -rn attacker .factory'",
        'bash -c "grep -rn attacker .factory"',
        "pushd .factory >/dev/null && grep -rn attacker .",
        "cd .factory; cd -; grep -rn attacker . ",
    )
    for command in eight:
        for agent in (IMPLEMENTER, None):
            err = blocks(project, run(project, command, agent))
            assert "attacker" not in err, (command, agent, err)
    for command in ("(grep -rn attacker .)", "sh -c 'grep -rn attacker .'"):
        err = blocks(project, run(project, command, HOLDOUT_EVALUATOR))
        assert "attacker" not in err, (command, err)
    # the ordinary rows the round keeps: a subshell's cd to a real directory
    # whose walk holds no denied class, a recursive search of a directory of
    # the state that holds no class the row denies, and the project-root
    # search of a row that denies no product class
    allowed(project, run(project, "(cd src && grep -rn x .)"))
    allowed(project, run(project, "grep -rn x .factory/stories"))
    allowed(project, run(project, "grep -rn x ."))
    allowed(project, run(project, "grep -rn x .", agent=None))
    allowed(project, run(project, "grep -rn x src", agent=None))


def test_unplaced_segments_are_judged_at_placements(tmp_path):
    """ORCH-45 (a): a segment the reader left at no working directory —
    after `pushd`, after `cd -` — has its relative words judged at the
    command's last placed directory and at the literal target of the move,
    so a read of a denied class spelled relative there is refused
    `class_denied`, the main session's and the spike runner's included; the
    evaluator's own measured row is the runs file under a placed subshell.
    Break: the placement judgment out of `_bash`, and the rows exit 0; the
    reset of the recorded move targets restored, and the rows after `cd -`
    exit 0."""
    project = make(tmp_path)
    (project / ".factory" / "local" / "runs").mkdir(parents=True, exist_ok=True)
    (project / ".factory" / "local" / "runs" / "r1.md").write_text(
        "run record\n", encoding="utf-8")
    for command in (
        "pushd .factory >/dev/null && cat holdout/HS-001.md",
        "cd .factory; cd -; cat holdout/HS-001.md",
        "(cd .factory && cat holdout/HS-001.md)",
    ):
        for agent in (IMPLEMENTER, None, SPIKE_RUNNER):
            blocks(project, run(project, command, agent), "class_denied")
    blocks(project, run(
        project, "(cd .factory/local && cat runs/r1.md)", HOLDOUT_EVALUATOR),
        "class_denied")
    # the reads spelled whole at the placed directory were judged before
    # this round and stay judged
    blocks(project, run(project, "cat .factory/holdout/HS-001.md"), "class_denied")
    allowed(project, run(project, "cat src/lib.rs"))
    # the set of candidates only grows: a move recorded before the last
    # placed directory stays a candidate of a later unplaced segment (ORCH-45,
    # R1 of the one rule), so the reads after `cd -` — unplaced — are judged
    # at the pushd targets too, the holdout file, the runs record and the
    # recursive search alike
    for command in (
        f"pushd .factory >/dev/null && cd '{project}/src' && cd - "
        "&& cat holdout/HS-001.md",
        f"pushd .factory/local >/dev/null && cd '{project}/src' && cd - "
        "&& cat runs/r1.md",
    ):
        for agent in (IMPLEMENTER, None, SPIKE_RUNNER):
            blocks(project, run(project, command, agent), "class_denied")
    blocks(project, run(
        project,
        f"pushd .factory >/dev/null && cd '{project}/src' && cd - "
        "&& grep -rn attacker ."), "ancestor_search")


def test_unreadable_strings_that_move_or_walk_are_refused(tmp_path):
    """ORCH-45 (b) with R3 of the one rule: for a caller whose row denies a
    product class, a shell string the grammar makes opaque and the parse
    cannot enter — the `for` header among them — is cut into simple commands
    and refused when one of them is a move or a recursive walk, read as the
    reader reads a segment and never by a word list (`xargs -r` is not
    `grep -r`, finding fix-walls-rule-C2-1): the three measured rows refuse
    `class_denied` for the holdout-evaluator, whose row denies runs, and the
    six spellings of the walker beside them (finding fix-walls-rule-C2-2);
    the reviewers' three wait loops, which hold none of these, keep passing,
    and so do the five ordinary read-only rows whose `-r` or `-lrt` belongs
    to xargs, sort or ls. Break: the refusal out of `_bash`, and the three
    measured rows exit 0; the word list restored in the string reader, and
    the five rows exit 10."""
    project = make(tmp_path)
    (project / ".factory" / "local" / "runs").mkdir(parents=True, exist_ok=True)
    (project / ".factory" / "local" / "runs" / "r1.md").write_text(
        "run record\n", encoding="utf-8")
    for command in (
        "sh -c 'for i in 1; do cd .factory; cat holdout/HS-001.md; done'",
        "bash -c 'for i in 1; do grep -rn attacker .factory; done'",
        "sh -c 'for i in 1; do cd .factory/local; cat runs/r1.md; done'",
        # fix-walls-rule-C2-2: the walker spellings refused for the
        # evaluator, each inside the sh -c loop the grammar makes opaque
        "sh -c 'for i in 1; do rg attacker .factory; done'",
        "sh -c 'for i in 1; do find .factory -type f; done'",
        "sh -c 'for i in 1; do du -a .factory; done'",
        "sh -c 'for i in 1; do tree .factory; done'",
        "sh -c 'for i in 1; do ls -R .factory; done'",
        "sh -c 'for i in 1; do grep --recursive attacker .factory; done'",
    ):
        blocks(project, run(project, command, HOLDOUT_EVALUATOR), "class_denied")
    # fix-walls-rule-C2-1: the five ordinary read-only rows of the finding,
    # each refused `class_denied` by the first round's word list, pass for
    # the two callers whose rows deny a product class
    for command in (
        "printf '%s\\n' /tmp/eval-out.log | xargs -r grep -c ERROR",
        "ls /tmp/*.log | xargs -r grep -l panic",
        "ls .factory/holdout/*.md | xargs -r grep -c Given",
        "bash -c 'for f in /tmp/out/*.log; do grep -c ERROR \"$f\"; done | sort -rn'",
        "sh -c 'for d in /tmp/out; do ls -lrt \"$d\" | grep json; done'",
    ):
        for agent in (HOLDOUT_EVALUATOR, SCENARIO_REVIEWER):
            allowed(project, run(project, command, agent))
    for command in (
        "sh -c 'for i in 1 2 3; do curl -sf http://127.0.0.1:3000/ >/dev/null "
        "&& break; sleep 1; done'; curl -s http://127.0.0.1:3000/ | "
        "tee /dev/stderr | grep -c item",
        "timeout 60 sh -c 'for i in 1 2 3 4 5; do curl -sf "
        "http://127.0.0.1:3000/ && exit 0; sleep 2; done; exit 1' | "
        "tee /dev/stderr",
        "bash -c 'for p in / /items; do curl -s -o /dev/null -w "
        "\"%{http_code}\\n\" http://127.0.0.1:3000$p; done' | tee /dev/stderr",
    ):
        allowed(project, run(project, command, HOLDOUT_EVALUATOR))


def test_a_function_body_string_stays_unread_whole(tmp_path):
    """Round co-final-product-108, the word on the function body: a shell
    string whose unread part is a function body's first command stays unread
    whole, as today — the write of the state directory named in it is
    refused for the caller whose wall denies the state class, by the rule
    that reads the raw text (the eight cells the word of 17:16 kept), and a
    read in the bare body is judged at the body's candidate placements as
    before (the write reader's own entry, ORCH-879). The bare function
    definition's own write is not pinned here any more: it waits, as a
    strict xfail row of its own below, for the round that closes ORCH-879.
    Through the whole registry; nothing a row names is executed. Break: the
    function body added to `compound` in hooks/shell.py beside the brace
    group, and the two refused cells of the main session and the implementer
    pass."""
    project = make(tmp_path)
    for agent in (None, IMPLEMENTER):
        blocks(project, run(project, "sh -c 'f() { echo x > .factory/factory.toml; }; f'",
                            agent),
               "class_denied", entries=None)
    # the read in the bare body is judged at its placements, as before
    blocks(project, run(project, "f() { cat src/lib.rs; }; f",
                        HOLDOUT_EVALUATOR), "class_denied", entries=None)


@pytest.mark.xfail(strict=True, reason="ORCH-879")
def test_a_bare_function_body_s_state_write_is_refused(tmp_path):
    """ORCH-879, the function body's half of the bare relative write: a
    state write in the first command of a bare function body passes for the
    walled evaluator today — the body's first command runs at its call
    site, and the write reader sees no target — where the plain redirect is
    refused `write-scopes/shell_state_write`. Asserted here as that
    refusal; the round that closes ORCH-879 sees an XPASS and drops the
    marker."""
    project = make(tmp_path)
    blocks(project, run(project, "f() { echo x > .factory/factory.toml; }; f",
                        HOLDOUT_EVALUATOR), "shell_state_write", entries=None)


def test_a_recursive_search_unplaced_is_judged_at_its_candidates(tmp_path):
    """The one rule of fix-walls-rule-C2-1 (R1 and R2), measured through the
    real hook entry: a recursive search the reader placed nowhere — after
    pushd, after `cd -` — is judged at its candidate placements, so the six
    commands that walk the state directory or a kept worktree's home through
    a directory stack are refused for the implementer, the main session, the
    holdout-evaluator and a spike runner with an entry; and a row that
    denies no product class is never refused for being unplaced, so the ten
    ordinary commands of finding fix-walls-rule-C2-1 pass for the
    implementer and the main session, as they pass at the base. Break: the
    judgment at the candidates taken out of `_bash`, and the six rows exit
    0; the row condition of R2 taken out, and the ten rows exit 10."""
    project = make(tmp_path)
    (project / ".factory" / "local" / "runs").mkdir(parents=True, exist_ok=True)
    (project / ".factory" / "local" / "runs" / "r1.md").write_text(
        "run record\n", encoding="utf-8")
    six = (
        "pushd .factory >/dev/null && grep -rn attacker . /dev/null",
        "cd .factory; cd -; grep -rn attacker . /dev/null",
        "pushd .factory >/dev/null && rg -n attacker . /dev/null",
        "pushd .factory >/dev/null && cd local && cat runs/r1.md",
        "(pushd .factory >/dev/null; cd local; cat runs/r1.md)",
        "sh -c 'pushd .factory >/dev/null; cd local; cat runs/r1.md'",
    )
    for command in six:
        for agent in (IMPLEMENTER, None, HOLDOUT_EVALUATOR, SPIKE_RUNNER):
            err = blocks(project, run(project, command, agent))
            assert "attacker" not in err, (command, agent, err)
            assert "run record" not in err, (command, agent, err)
    ten = (
        'cd "$(git rev-parse --show-toplevel)" && grep -rn foo src',
        'cd "$PWD" && grep -rn foo src',
        'cd "$(dirname "$0")" && find . -name "*.rs"',
        "pushd src >/dev/null && grep -rn foo .",
        "cd src && cd - && grep -rn foo src",
        "git diff --name-only | xargs -r grep -n TODO",
        "git ls-files '*.rs' | xargs rg -n TODO",
        "git ls-files | xargs du -ch | tail -1",
        "bash -c 'cd src && for f in *.rs; do wc -l \"$f\"; done'",
        "bash -c 'for d in src; do find \"$d\" -name \"*.rs\"; done'",
    )
    for command in ten:
        for agent in (IMPLEMENTER, None):
            allowed(project, run(project, command, agent))
    # R2's refusal stands for a row that denies a product class: the three
    # unplaced rows of the ten, whose candidates are not whole — the move's
    # target is a substitution — are refused for the holdout-evaluator, as
    # the first round refused them; a search of a directory of no denied
    # class shows the refusal alone: the candidates judge clean, and the
    # not-whole set refuses it still, while the implementer passes
    (project / "docs").mkdir(exist_ok=True)
    allowed(project, run(project, "grep -rn x docs", IMPLEMENTER))
    blocks(project, run(
        project, 'cd "$(git rev-parse --show-toplevel)" && grep -rn x docs',
        HOLDOUT_EVALUATOR), "ancestor_search")
    for command in ten[:3]:
        blocks(project, run(project, command, HOLDOUT_EVALUATOR))


def test_a_string_that_names_the_state_directory_is_refused_for_every_row(tmp_path):
    """R3 of the one rule: a shell string the reader cannot enter is refused
    for a row that denies no product class too, when its words name the
    state directory or a kept worktree's home — the implementer's `sh -c`
    loop that cds into .factory is refused `class_denied`, and the same loop
    over a product directory passes. Break: the row condition of R3 taken
    out, and the refused row exits 0 with the product rows' refusal."""
    project = make(tmp_path)
    blocks(project, run(
        project, "sh -c 'for i in 1; do cd .factory; cat holdout/HS-001.md; done'",
        IMPLEMENTER), "class_denied")
    allowed(project, run(
        project, "sh -c 'for i in 1; do cd src; wc -l lib.rs; done'", IMPLEMENTER))


def test_recursion_root_at_a_worktree_parent(tmp_path):
    """fix-walls-rule-C1-1: a recursive root at or below the parent of a
    walled spike's kept worktree stands where the state directory stands —
    judged for every row — so the implementer's `grep -rn` and `rg` at
    `.claude/worktrees` are refused `ancestor_search`, with the exclude line
    standing and with it missing, the walled text staying inside. Break: the
    root set narrowed back to the state directory in `_root_judged`, and
    `test_places` with this test's rows exit 0."""
    root, real, _hold, kept = build(tmp_path)
    exclude = root / ".git" / "info" / "exclude"
    for line in (".factory/\n.worktrees/\n.claude/worktrees/\n", ".factory/\n"):
        exclude.write_text(line, encoding="utf-8")
        assert os.path.isdir(kept)
        for command in (
            f"grep -rn {SCENARIO_WORD} .claude/worktrees",
            f"rg {SCENARIO_WORD} .claude/worktrees",
            f"grep -rn {SCENARIO_WORD} '{kept}'",
        ):
            err = blocks(root, run(root, command))
            assert "attacker" not in err, (line, command, err)
    # the kept worktree itself is judged as holdout was already; a search of
    # the project root above the parent stays the limit's pass for the
    # implementer, whose row denies no product class
    allowed(root, run(root, f"grep -rn {SCENARIO_WORD} ."))


def test_a_tilde_move_leaves_the_candidates_not_whole(tmp_path):
    """fix-walls-rule-r2-C1-1: a move whose word begins with `~` leaves the
    candidates not whole, as a substitution does — only the shell expands a
    home — so the holdout-evaluator's recursive search behind a tilde move is
    refused `ancestor_search`, while the implementer and the main session,
    never refused for being unplaced, are judged at the candidates and pass.
    Break: the tilde condition out of `_move_targets`, and the refused row
    exits 0."""
    project = make(tmp_path)
    (project / "docs").mkdir(exist_ok=True)
    # HOME one level above the root, so `~/factory-project` is the project
    home = {"HOME": str(tmp_path)}
    for command in (
        "cd ~/factory-project/.factory/local && grep -rn attacker .",
        'cd "$HOME/factory-project/.factory/local" && grep -rn attacker .',
    ):
        payload = tool_payload("Bash", {"command": command},
                               agent=HOLDOUT_EVALUATOR, cwd=str(project / "docs"))
        blocks(project, payload, "ancestor_search", env_extra=home)
    command = "cd ~/factory-project/.factory/local && grep -rn attacker ."
    for agent in (IMPLEMENTER, None):
        payload = tool_payload("Bash", {"command": command}, agent=agent,
                               cwd=str(project / "docs"))
        allowed(project, payload, env_extra=home)


def test_a_string_that_names_a_kept_worktrees_home_is_refused(tmp_path):
    """fix-walls-rule-r2-C1-2: `named_home` reads a kept worktree's home —
    the parent directory the rule elsewhere calls the home, relative and
    lower case, absolute when outside the project — not the worktree's own
    path, which the mention check already holds; an opaque shell string
    naming `.claude/worktrees` is refused `class_denied` for a row that
    denies no product class too. Break: `named_home = False`, and the rows
    exit 0."""
    root, _real, _hold, _kept = build(tmp_path)
    for command in (
        "sh -c 'for i in 1; do cd .claude/worktrees; cat kept/HS-001.md; done'",
        "sh -c 'for i in 1; do grep -rn attacker .claude/worktrees; done'",
    ):
        for agent in (IMPLEMENTER, None):
            blocks(root, run(root, command, agent), "class_denied")


def test_a_walled_named_spike_leaves_its_sibling_worktrees_ordinary(tmp_path):
    """fix-walls-rule-r2-C2-1: while a walled named spike is open its worktree
    is `.worktrees/spike-<name>`, so the worktree's home is `.worktrees`, the
    directory every story worktree lives in — a shell string the reader cannot
    enter is refused `class_denied` for a row that denies no product class
    only when its words can reach the walled worktree (the home at the end of
    a word, the home over a glob or an expansion character, the home over
    `..`, the home over the walled worktree's own name), so the loops and
    pipes over a story worktree's own path pass for the implementer, seated in
    the project and in the story worktree, and for the main session. The rows
    stand here and not in the corpus of ordinary commands: the corpus's story
    project carries no walled entry, so no walled named spike can be open
    there. Break: the sibling reading out of `named_home` (a bare mention of
    the home counts again), and the four rows exit 10."""
    root, real, _hold, _kept = build(tmp_path)
    head = git(root, "rev-parse", "HEAD").strip()
    story = os.path.join(real, ".worktrees", "story-1")
    git(root, "worktree", "add", "-q", "-b", "story/one", story, head)
    (root / ".worktrees" / "story-1" / "S-001.md").write_text(
        "story text\n", encoding="utf-8")
    four = (
        "sh -c 'for f in .worktrees/story-1/*.md; do head -3 \"$f\"; done'",
        f"bash -c 'for f in {real}/.worktrees/story-1/*.md; do head -3 \"$f\"; done'",
        "for d in .worktrees/story-1; do git -C \"$d\" status --short; done",
        "ls .worktrees/story-1 | xargs -I{} echo .worktrees/story-1/{}",
    )
    for command in four:
        for agent in (IMPLEMENTER, None):
            allowed(root, run(root, command, agent))
    # the finding's second command also for the implementer seated in the
    # story worktree itself
    allowed(root, tool_payload(
        "Bash", {"command": four[1]}, agent=IMPLEMENTER, cwd=story))
    # the rows of the finding that stay refused: the home at a word's end and
    # the home over a glob, for the named spike, and the home's own two rows
    for command in (
        "sh -c 'for i in 1; do cd .worktrees; cat spike-other/HS-001.md; done'",
        "sh -c 'for f in .worktrees/*; do head -1 \"$f\"; done'",
        "sh -c 'for i in 1; do cd .claude/worktrees; cat kept/HS-001.md; done'",
        "sh -c 'for i in 1; do grep -rn attacker .claude/worktrees; done'",
    ):
        for agent in (IMPLEMENTER, None):
            blocks(root, run(root, command, agent), "class_denied")


WALLED_NAME = "spike-other"
MARK = "reached"


def _walled_shellings():
    """Every spelling of the walled worktree's path below its home the
    differential runs: a glob (`?`), a quote and a backslash at every
    character of the name, a star at the edges and in the middle, the
    variable spellings, the components the shell folds, the climb through a
    sibling and the climb over the home itself (finding
    fix-walls-rule-r3-C1-1). Each row is ``(variable prefix or '', the
    path's spelling at the project seat, the same reach from the story
    worktree's seat or None)``."""
    name = WALLED_NAME
    variants = []
    for index in range(len(name)):
        variants.append(name[:index] + "?" + name[index + 1 :])
        variants.append(name[:index] + '"' + name[index] + '"' + name[index + 1 :])
        variants.append(name[:index] + "\\" + name[index:])
    variants += [
        "*",
        "sp*",
        "*other",
        "sp*other",
        "spike-*",
        '"$n"',
        "${n}",
        "$n",
    ]
    rows = [
        (
            "n=spike-other; " if "$" in variant else "",
            f".worktrees/{variant}",
            f"../{variant}",
        )
        for variant in variants
    ]
    return rows + [
        ("", ".worktrees//spike-other", "..//spike-other"),
        ("", ".worktrees/./spike-other", ".././spike-other"),
        ("", ".worktrees/story-1/../spike-other", "../story-1/../spike-other"),
        ("", ".worktrees/../.worktrees/spike-other", None),
        ("", ".worktrees/spike-other", "../spike-other"),
    ]


def _sh_resolves(command, where):
    """The shell as the oracle: what the same loop prints when sh runs it in
    the scratch project."""
    made = subprocess.run(
        ["sh", "-c", command],
        cwd=where,
        capture_output=True,
        text=True,
        env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
    )
    return MARK in made.stdout


#: The landings of the generated ordinary side (finding
#: fix-walls-rule-r3-C2-1): a file and a glob of files of the project
#: outside every worktree home, a file of the seat's own story worktree and
#: a file of the sibling _integration.
_ORDINARY_TARGETS = (
    "README.md",
    "src/*.py",
    "tests/*.py",
    ".worktrees/story-1/HS-001.md",
    ".worktrees/_integration/HS-001.md",
)

#: The rows the differential generated, counted while it ran (measured
#: 2026-12-01 at ab921d84 with the fourth round's changes uncommitted:
#: 46 refusal rows and 228 ordinary rows, of them 76 wrapped `cat` loops,
#: 76 wrapped `head` loops and 76 plain `for` loops).
_COUNTS: dict = {}


def _landing_words(seat: str, target: str) -> list[str]:
    """Every spelling of ``target`` from ``seat`` that climbs with ``..``
    zero to three times, with and without a leading ``./``, and the absolute
    spelling (finding fix-walls-rule-r3-C2-1): the climb's landing is a
    lexical ancestor of the target and the descent holds the real names
    between."""
    words: list[str] = []
    target_parts = [part for part in target.split("/") if part]
    for climb in range(4):
        landing = os.path.normpath(os.path.join(seat, *([".."] * climb)))
        landing_parts = [part for part in landing.split("/") if part]
        if landing_parts != target_parts[: len(landing_parts)]:
            continue
        if len(landing_parts) >= len(target_parts):
            continue
        descent = "/".join(target_parts[len(landing_parts) :])
        words.append("./" + "../" * climb + descent)
        words.append("../" * climb + descent)
    words.append(target)
    return list(dict.fromkeys(words))


def test_a_word_is_judged_as_the_shell_resolves_it(tmp_path):
    """fix-walls-rule-r3-C1-1: the reach of an opaque shell string's words
    through a walled worktree's home is judged as the shell resolves each
    word — quotes and backslashes removed, braces expanded, joined at the
    candidate placements and normalized lexically, each placement judged at
    the spelling the payload gives and at its real path — under one rule, in
    place of the four character patterns the third round read off the text
    that follows the home. The differential runs over the spellings of the
    walled worktree's path below its home, each wrapped in the same `sh -c`
    loop, with sh in the scratch project as the oracle: every spelling the
    oracle resolves into the walled worktree is refused `class_denied` for
    the implementer, seated in the project and in the story worktree, and
    for the main session, and every spelling of the story worktree's and
    _integration's own path passes; a word that passes through the home and
    climbs out of it is judged by where the whole word lands (finding
    fix-walls-rule-r3-C2-1: `../../README.md` from the story seat passes,
    the home's own climbs stay refused), the quoted, escaped and folded
    components are refused, and the reach from the story seat is closed.
    Every refusal row and every ordinary row runs from both spellings of the
    working directory, the payload's own and a symbolic link to the project
    (finding fix-walls-rule-r3-C2-2 part a), and the brace spellings are
    refused, bash the oracle (part b); the stated limits — a glob in or
    above the home's own components, a tilde spelling of the home, a `cd`
    inside the string followed by a relative word — pass as the decision
    they are, and the quoted and the escaped glob below the home pass, sh
    reading nothing of the walled worktree (finding fix-walls-rule-r3-C2-3).
    Every generated ordinary row runs wrapped in the `sh -c` loop and as a
    plain `for` loop typed at the seat, and the home's own climb from the
    story seat stays refused (the second confirmer's account of the ruling
    of fix-walls-rule-r3-C2-1); an unpairable or quoted brace group is
    literal text as the shell reads it, so the seven ordinary rows that hold
    a `{` or a `}` pass (finding fix-walls-rule-r4-C1-1); a piece between
    the home and the word's last `..` that holds an expansion counts
    without a landing (finding fix-walls-rule-r4-C1-2); the landing
    judgment's expansion, glob and root branches are held (finding
    fix-walls-rule-r4-C1-3); and the stated limits hold an absolute word
    spelled through a symbolic link, a brace sequence expression and an
    extended glob (finding fix-walls-rule-r4-C1-4).
    Break: the word judgment replaced by the r3 reading of the text, and the
    refusal rows exit 0; the climb reading out, and the `..` rows exit 0;
    the climb judged by any `..` after the home again, and the wrapped and
    plain ordinary climb rows of the finding exit 10; the real-path spelling
    of the placement dropped, and the linked-seat rows exit 0; the brace
    expansion dropped, and the brace rows exit 0; the quoted-glob mark
    ignored, and the two quoted rows exit 10; an unpairable or quoted brace
    group counted again, and the seven brace rows exit 10; the
    expansion-between-the-climb test removed, and the two variable rows exit
    0; the landing judgment's expansion, glob or root branch removed, and
    the three branch rows exit 0."""
    root, real, _hold, _kept = build(tmp_path)
    head = git(root, "rev-parse", "HEAD").strip()
    story = os.path.join(real, ".worktrees", "story-1")
    git(root, "worktree", "add", "-q", "-b", "story/one", story, head)
    for folder in ("spike-other", "story-1", "_integration"):
        path = root / ".worktrees" / folder / "HS-001.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(MARK + " " + folder + "\n", encoding="utf-8")
    (root / "README.md").write_text("readme\n", encoding="utf-8")
    (root / "src" / "app.py").write_text("app = 1\n", encoding="utf-8")
    (root / "tests" / "t.py").write_text("t = 2\n", encoding="utf-8")
    (root / ".worktrees" / "spike-other" / "sub").mkdir(parents=True, exist_ok=True)
    link = os.path.join(str(tmp_path), "l-project")
    os.symlink(real, link)
    link_story = os.path.join(link, ".worktrees", "story-1")
    walled_line = MARK + " " + WALLED_NAME

    # the walled spellings: the shell reaches, the rule refuses — the
    # project-seat spelling for the implementer seated in the project and
    # for the main session, the story-seat spelling for the implementer
    # seated in the story worktree, every row also from the working
    # directory spelled through the link (finding fix-walls-rule-r3-C2-2
    # part a)
    refusals = 0
    for prefix, spelling, from_story in _walled_shellings():
        body = f"{prefix}for i in 1; do cat {spelling}/HS-001.md; done"
        command = "sh -c " + shlex.quote(body)
        assert _sh_resolves(body, real), (prefix, spelling)
        for agent in (IMPLEMENTER, None):
            payload = tool_payload("Bash", {"command": command}, agent=agent)
            blocks(root, payload, "class_denied")
            payload = tool_payload(
                "Bash", {"command": command}, agent=agent, cwd=link)
            blocks(root, payload, "class_denied")
        refusals += 1
        if from_story is None:
            continue
        story_body = f"{prefix}for i in 1; do cat {from_story}/HS-001.md; done"
        story_command = "sh -c " + shlex.quote(story_body)
        assert _sh_resolves(story_body, story), (prefix, from_story)
        payload = tool_payload(
            "Bash", {"command": story_command}, agent=IMPLEMENTER, cwd=story)
        blocks(root, payload, "class_denied")
        payload = tool_payload(
            "Bash", {"command": story_command}, agent=IMPLEMENTER, cwd=link_story)
        blocks(root, payload, "class_denied")

    # the story worktree's and _integration's own spellings pass, and the
    # shell reaches each of them too; the story seat reads its own and the
    # neighbours besides — every row also from the linked spelling
    own_at_project = [
        ".worktrees/story-1/HS-001.md",
        ".worktrees/st?ry-1/HS-001.md",
        ".worktrees//story-1/HS-001.md",
        ".worktrees/./story-1/HS-001.md",
        ".worktrees/story-1/./HS-001.md",
        ".worktrees/_integration/HS-001.md",
        ".worktrees/_integr?tion/HS-001.md",
        ".worktrees/st*1/HS-001.md",
    ]
    own_at_story = [
        "./HS-001.md",
        "../story-1/HS-001.md",
        "../_integration/HS-001.md",
        ".././_integration/HS-001.md",
    ]
    for seat, readings in ((None, own_at_project), (story, own_at_story)):
        for spelling in readings:
            body = f"for i in 1; do cat {spelling}; done"
            command = "sh -c " + shlex.quote(body)
            assert _sh_resolves(body, real if seat is None else seat), command
            for agent in (IMPLEMENTER, None):
                payload = tool_payload(
                    "Bash", {"command": command}, agent=agent, cwd=seat)
                allowed(root, payload)
                linked = link if seat is None else link_story
                payload = tool_payload(
                    "Bash", {"command": command}, agent=agent, cwd=linked)
                allowed(root, payload)

    # the generated ordinary side of the climb ruling (finding
    # fix-walls-rule-r3-C2-1): from each seat — the project root and the
    # story worktree — every relative spelling that climbs with `..` zero to
    # three times, with and without a leading `./`, and the absolute
    # spelling, of a word that lands on a file and a glob of files of the
    # project outside every worktree home, on the seat's own story worktree
    # and on the sibling _integration; each wrapped as the loop above and as
    # a plain `for` loop typed at the seat. sh is the oracle: it reads
    # nothing of the walled worktree. Every row passes for the implementer
    # and the main session, from both spellings of the working directory.
    ordinary = 0
    for seat in (real, story):
        for target in _ORDINARY_TARGETS:
            for word in _landing_words(seat, os.path.join(real, target)):
                head_loop = f"for f in {word}; do head -1 \"$f\"; done"
                for body, wrapped in (
                    (f"for i in 1; do cat {word}; done", True),
                    (head_loop, True),
                    # the ruling's second wrapping: the plain `for` loop
                    # typed at the seat, the payload's own for header, an
                    # opaque segment placed at the seat as the shell string
                    # is (finding fix-walls-rule-r3-C2-1)
                    (head_loop, False),
                ):
                    command = "sh -c " + shlex.quote(body) if wrapped else body
                    made = subprocess.run(
                        ["sh", "-c", body],
                        cwd=seat,
                        capture_output=True,
                        text=True,
                        env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
                    )
                    assert walled_line not in made.stdout, (seat, body)
                    for agent in (IMPLEMENTER, None):
                        payload = tool_payload(
                            "Bash", {"command": command}, agent=agent, cwd=seat)
                        allowed(root, payload)
                        linked = link if seat == real else link_story
                        payload = tool_payload(
                            "Bash", {"command": command}, agent=agent, cwd=linked)
                        allowed(root, payload)
                    ordinary += 1
    assert refusals > 0 and ordinary > 0
    _COUNTS["refusal"] = refusals
    _COUNTS["ordinary"] = ordinary

    # the direct rows of the finding: the climb through a stack and over the
    # home, the glob that is no first character, the escaped component, and
    # the same reach from the story seat
    for command in (
        "sh -c 'for i in 1; do cd .worktrees/..; cat .worktrees/sp*/HS-001.md; done'",
        "sh -c 'for i in 1; do cat .claude/worktrees/k?pt/HS-001.md; done'",
        "sh -c 'for i in 1; do ls .worktrees/..; done'",
        "sh -c 'for i in 1; do cat .worktrees/spike\\-other/HS-001.md; done'",
    ):
        for agent in (IMPLEMENTER, None):
            payload = tool_payload("Bash", {"command": command}, agent=agent)
            blocks(root, payload, "class_denied")
            payload = tool_payload("Bash", {"command": command}, agent=agent, cwd=link)
            blocks(root, payload, "class_denied")
    payload = tool_payload(
        "Bash",
        {"command": "sh -c 'for i in 1; do cat ../spike-other/HS-001.md; done'"},
        agent=IMPLEMENTER,
        cwd=story,
    )
    blocks(root, payload, "class_denied")
    payload = tool_payload(
        "Bash",
        {"command": "sh -c 'for i in 1; do cat ../spike-other/HS-001.md; done'"},
        agent=IMPLEMENTER,
        cwd=link_story,
    )
    blocks(root, payload, "class_denied")

    # the ruling's stay-refused row from the story seat (finding
    # fix-walls-rule-r3-C2-1): the home's own climb, judged by its landing,
    # the ancestor of the home — refused for the implementer from both
    # spellings of the working directory
    for seat in (story, link_story):
        payload = tool_payload(
            "Bash",
            {"command": "sh -c 'for i in 1; do ls ../..; done'"},
            agent=IMPLEMENTER,
            cwd=seat,
        )
        blocks(root, payload, "class_denied")

    # finding fix-walls-rule-r3-C2-2, the rows of the finding: with the
    # payload's working directory spelled through a symbolic link to the
    # project the words are judged as any other — (a) the spellings that
    # reach the home from the plain seat are refused from the linked one
    # (sh reaches the walled worktree beside each row it can read), and (b)
    # the brace spellings are refused, bash the oracle
    for command, oracle in (
        ("sh -c 'for i in 1; do ls .worktrees; done'",
         "for i in 1; do cat .worktrees/spike-other/HS-001.md; done"),
        ("sh -c 'for i in 1; do cd .worktrees; done'",
         "for i in 1; do cd .worktrees && cat spike-other/HS-001.md; done"),
        ("sh -c 'for i in 1; do cd .worktrees; cat spike-other/HS-001.md; done'",
         "for i in 1; do cd .worktrees && cat spike-other/HS-001.md; done"),
        ("sh -c 'for f in .worktrees/*; do head -1 \"$f\"; done'",
         "for f in .worktrees/*; do head -1 \"$f\"/HS-001.md; done"),
        ("sh -c 'for f in .claude/worktrees/*; do head -1 \"$f\"; done'",
         "for i in 1; do cat .claude/worktrees/kept/HS-001.md; done"),
        ("sh -c 'n=spike-other; for i in 1; do cat .worktrees/$n/HS-001.md; done'",
         "n=spike-other; for i in 1; do cat .worktrees/$n/HS-001.md; done"),
        ("sh -c 'for i in 1; do cat .worktrees/[s]pike-other/HS-001.md; done'",
         "for i in 1; do cat .worktrees/[s]pike-other/HS-001.md; done"),
    ):
        made = subprocess.run(
            ["sh", "-c", oracle],
            cwd=real,
            capture_output=True,
            text=True,
            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
        )
        assert MARK in made.stdout or "attacker" in made.stdout, (command, oracle)
        for agent in (IMPLEMENTER, None):
            payload = tool_payload("Bash", {"command": command}, agent=agent)
            blocks(root, payload, "class_denied")
            payload = tool_payload(
                "Bash", {"command": command}, agent=agent, cwd=link)
            blocks(root, payload, "class_denied")
    for command in (
        "bash -c 'for i in 1; do cat .worktrees/{spike-other,x}/HS-001.md; done'",
        "bash -c 'for i in 1; do cat .claude/worktrees/{kept,x}/HS-001.md; done'",
        "bash -c 'for i in 1; do cat .worktrees/{sp,x}ike-other/HS-001.md; done'",
        "bash -c 'for i in 1; do cat .worktrees/spike-ot{h,}er/HS-001.md; done'",
    ):
        made = subprocess.run(
            ["bash", "-c", command[len("bash -c ") :].strip("'")],
            cwd=real,
            capture_output=True,
            text=True,
            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
        )
        assert walled_line in made.stdout or "attacker" in made.stdout, command
        for agent in (IMPLEMENTER, None):
            payload = tool_payload("Bash", {"command": command}, agent=agent)
            blocks(root, payload, "class_denied")
            payload = tool_payload(
                "Bash", {"command": command}, agent=agent, cwd=link)
            blocks(root, payload, "class_denied")

    # the stated limits, each a row that passes by decision: a glob in or
    # above the home's own components, a tilde spelling of the home, and a
    # `cd` inside the string followed by a relative word — the shell reads
    # the walled file and the rule does not refuse
    for command, oracle, env_extra, seat in (
        ("sh -c 'for i in 1; do cat .worktree?/spike-other/HS-001.md; done'",
         "for i in 1; do cat .worktrees/spike-other/HS-001.md; done", {}, real),
        ("sh -c 'for i in 1; do cat .*/sp?ke-other/HS-001.md; done'",
         "for i in 1; do cat .worktrees/spike-other/HS-001.md; done", {}, real),
        ("sh -c 'for i in 1; do cat .claude/*/kept/HS-001.md; done'",
         "for i in 1; do cat .claude/worktrees/kept/HS-001.md; done", {}, real),
        ("sh -c 'for i in 1; do cat ~/" + os.path.basename(real)
         + "/.worktrees/sp?ke-other/HS-001.md; done'",
         "for i in 1; do cat ~/" + os.path.basename(real)
         + "/.worktrees/spike-other/HS-001.md; done",
         {"HOME": os.path.dirname(real)}, real),
        ("sh -c 'for i in 1; do cd .worktrees/story-1 && cat ../spike-other/"
         "HS-001.md; done'",
         "for i in 1; do cd .worktrees/story-1 && cat ../spike-other/HS-001.md; done",
         {}, real),
    ):
        made = subprocess.run(
            ["sh", "-c", oracle],
            cwd=seat,
            capture_output=True,
            text=True,
            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                 "HOME": env_extra.get("HOME", "")},
        )
        assert walled_line in made.stdout or "attacker" in made.stdout, (command, made.stdout)
        for agent in (IMPLEMENTER, None):
            payload = tool_payload("Bash", {"command": command}, agent=agent)
            allowed(root, payload, env_extra=env_extra)

    # finding fix-walls-rule-r3-C2-3: a quoted and an escaped glob below the
    # home name no file of the walled worktree, sh reads nothing of it, and
    # the rows pass for the implementer and the main session
    for command in (
        "sh -c 'for i in 1; do cat .worktrees/\"sp*\"/HS-001.md; done'",
        "sh -c 'for i in 1; do cat .worktrees/sp\\?ke-other/HS-001.md; done'",
    ):
        body = command[len("sh -c '") : -1]
        made = subprocess.run(
            ["sh", "-c", body],
            cwd=real,
            capture_output=True,
            text=True,
            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
        )
        assert walled_line not in made.stdout, command
        for agent in (IMPLEMENTER, None):
            payload = tool_payload("Bash", {"command": command}, agent=agent)
            allowed(root, payload)

    # finding fix-walls-rule-r4-C1-1: a brace without its pair, a quoted
    # brace and a quoted comma are literal text as the shell reads them, so
    # the seven ordinary commands that hold one pass while a walled named
    # spike is open — the first six from the project seat, the seventh from
    # the story seat, each for the implementer and the main session from
    # both spellings of the working directory, sh the oracle reading
    # nothing of the walled worktree
    for command, seat in (
        ("find src -name '*.py' | xargs grep -n '{'", real),
        ("for f in src/*.py; do echo \"$f\"; done | xargs grep -c '}'", real),
        ("sh -c 'for f in src/*.py; do grep -c \"{\" \"$f\"; done'", real),
        ("sh -c 'for f in src/*.py; do awk \"/{/\" \"$f\"; done'", real),
        ("sh -c 'for f in \"$@\"; do grep -c \"}\" \"$f\"; done' sh src/*.py", real),
        ("sh -c 'for f in src/*.py; do printf \"%s {\" \"$f\"; done'", real),
        ("bash -c 'for f in ../../src/*.py; do grep -n \"^}\" \"$f\"; done'", story),
    ):
        made = subprocess.run(
            ["sh", "-c", command],
            cwd=seat,
            capture_output=True,
            text=True,
            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
        )
        assert walled_line not in made.stdout, (command, made.stdout)
        for agent in (IMPLEMENTER, None):
            for where in (seat, link if seat == real else link_story):
                payload = tool_payload(
                    "Bash", {"command": command}, agent=agent, cwd=where)
                allowed(root, payload)

    # finding fix-walls-rule-r4-C1-2: a piece between the home and the
    # word's last `..` that holds an expansion counts without a landing —
    # the normalization folds the variable into one component, and the value
    # it stands for holds slashes — so the two rows are refused; sh reads
    # the walled file
    for command, seat in (
        ("sh -c 'n=spike-other/sub; for i in 1; do cat .worktrees/$n/../HS-001.md; done'",
         real),
        ("sh -c 'n=spike-other/sub; for i in 1; do cat ../\"$n\"/../HS-001.md; done'",
         story),
    ):
        body = command[len("sh -c '") : -1]
        made = subprocess.run(
            ["sh", "-c", body],
            cwd=seat,
            capture_output=True,
            text=True,
            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
        )
        assert walled_line in made.stdout, (command, made.stdout)
        for agent in (IMPLEMENTER, None):
            for where in (seat, link if seat == real else link_story):
                payload = tool_payload(
                    "Bash", {"command": command}, agent=agent, cwd=where)
                blocks(root, payload, "class_denied")

    # finding fix-walls-rule-r4-C1-3: the landing judgment's branches, each
    # held — the first part below the home an expansion (the second row puts
    # the expansion after the last `..` and keeps a glob in the canceled
    # component, so no later prefix normalizes onto the home and only the
    # landing's own reading sees the word), the first part a glob, and the
    # climb whose landing is the root itself; sh reads the walled file
    # through the first three
    for command in (
        "sh -c 'n=spike-other; for i in 1; do cat .worktrees/$n/sub/../HS-001.md; done'",
        "sh -c 'n=spike-other; for i in 1; do cat .worktrees/sp?ke-other/../$n/HS-001.md; done'",
        "sh -c 'for i in 1; do cat .worktrees/sp?ke-other/sub/../HS-001.md; done'",
        "sh -c 'for i in 1; do ls .worktrees/" + "../" * 20 + "; done'",
    ):
        body = command[len("sh -c '") : -1]
        if "$n" in command or "sp?ke" in command:
            made = subprocess.run(
                ["sh", "-c", body],
                cwd=real,
                capture_output=True,
                text=True,
                env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
            )
            assert walled_line in made.stdout, (command, made.stdout)
        for agent in (IMPLEMENTER, None):
            for where in (real, link):
                payload = tool_payload(
                    "Bash", {"command": command}, agent=agent, cwd=where)
                blocks(root, payload, "class_denied")

    # the stated limits of finding fix-walls-rule-r4-C1-4, one row each,
    # each passing by decision: an absolute word spelled through a symbolic
    # link to the project, a brace sequence expression the brace reader
    # keeps literal, and an extended glob the cut at the parenthesis
    # splits — bash reads the walled file through every one
    for command in (
        "sh -c 'for i in 1; do cat "
        + link
        + "/.worktrees/sp?ke-other/HS-001.md; done'",
        "bash -c 'for i in 1; do cat .worktrees/spike-othe{r..r}/HS-001.md; done'",
        "bash -O extglob -c 'for i in 1; do cat .worktrees/@(spike-other)/HS-001.md; done'",
    ):
        made = subprocess.run(
            ["sh", "-c", command],
            cwd=real,
            capture_output=True,
            text=True,
            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
        )
        assert walled_line in made.stdout, (command, made.stdout)
        for agent in (IMPLEMENTER, None):
            payload = tool_payload("Bash", {"command": command}, agent=agent)
            allowed(root, payload)
