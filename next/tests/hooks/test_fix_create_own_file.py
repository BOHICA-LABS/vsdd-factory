"""The story's-own clause of the ``:create`` grants (finding ORCH-534).

A ``:create`` grant once gave its holder one write a file: the question was
whether the path exists on disk, so an agent that had made a file in its
story could not correct it, and a slip in the first write froze the file
(the measured leg: devops created ``tools/junit_runner.py`` in the harness
chore and was refused the repair of its own file four times). The rule now
asks what the grant is for: in a story worktree a ``:create`` grant refuses
a path the story's BASE holds — the commit the story's worktree was cut
from, read from the ``delivery.base`` the tool records at admission and
re-records at a rebase, which the caller cannot move; the state directory
is walled to every holder — and it allows a path the base does not hold,
for the row whose create grant covers the path's class and method. Where
no story, no base or no git answer can be read, the answer is the block as
it stood: code ``create_only``. The state classes (``reviews:create`` and
the like) are not touched.

Every judged call here runs through the real hook runner
(:func:`helpers.run_hook`) over a scratch project whose story worktree is
cut by the product's own way (the real ``vsdd survey story``): a base that
holds ``tally/units.py``, ``tests/test_units.py`` and a fuzz target. No
judged Bash call is executed.

Red first on the base (measured 2026-12-05 at the worktree cut
9591035352090e): the second Write, the Edit, the post-commit Edit and the
``git rm``/``mv`` of the story's own new file answer ``create_only`` before
the clause; the families that pin the base's standing answers are green on
the base and stay green after it.

Round two (2026-12-05, findings fix-create-own-file-C1-1 to C1-5): the
story worktree is the one the product cuts, not the nearest ``.git`` a
planted pointer can shadow; a file of more than one link is answered by
the block; one ``ls-tree`` answers every target of a call, so two of the
story's own files in one shell call pass; the block a file of the base
answers names it a file the story's base holds; and the two cases of (iii)
put their file on disk between the judged calls, whose repair branch was
blind until then.

Round three (2026-12-05, findings fix-create-own-file-C2-1, ORCH-589,
fix-create-own-file-C1-4 and ORCH-590): the base question is answered only
from the objects of one ``git cat-file --batch`` call that the rule hashes
itself, so no plant the caller can make — a replace ref, a replace line of
``packed-refs``, a forged pack under a stolen id, a pathspec magic — moves
a file of the base out of the block; a path that is not a file of one link
(directory, FIFO) fails closed at the one stat; the unreadable-layout
branch is held by its own case; and the moved-file gap is pinned as
today's answer, an expected failure the round that closes it turns.

Round four (2026-12-05, findings fix-create-own-file-r2-C1-1 to C1-3): a
component is proved absent of the base only when no entry of its level
equals it under the walls' own fold — the base file a folding file system
respells is no answer, not a proof of absence; the guards of the hashed
reading that no test reached are held by cases of their own — the served
root tree, a stream cut short, a newline directory, a gitlink, a SHA-256
base; and the round's texts say what the machine measures.

Round five (2026-12-05, findings ORCH-657, fix-create-own-file-r2-C2-1 and
C2-2): absence is proved by the file's identity, not by a predicted fold —
the walk is handed the identity question, which asks the file system
whether an entry of the level is the path's own file (the emulation of a
system that ignores U+200C and of one that folds compatibility forms plays
the alias of a base file, whose Edit, Write and redirect answer
``create_only`` where the second round's seal let it through); the guards
of the walk no test reached are held by one table-driven test over
synthetic answers, a row for every ``None`` the walk's docstring lists; a
story's own fold twin stays blocked on every file system, and the page
says so.

Round two of the unit (2026-12-06, finding ORCH-855): a link whose target
is absent is a new name only as the story's own. Where ``stat`` says the
name is free and a link stands at it, the create-only question is asked of
the name where the link stands — its directory resolved, its last
component not followed — so a dangling link the story's base tracks is a
file of the base again in every spelling, a reviewer's write through a
dangling link is refused, and the story's own dangling link, committed or
not, stays allowed.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry

STORY = "S-9.01"

_RUNNER = "tools/runner.py"
_BASE_SOURCE = "tally/units.py"
_BASE_TEST = "tests/test_units.py"
_NEW_TEST = "tests/test_x.py"


def _rule_row(rule_id: str = "write-scopes"):
    return next(entry for entry in registry.RULES if entry.id == rule_id)


def _product(root: Path) -> None:
    """The sample the base holds: the files a brownfield leg carries."""
    tally = root / "tally"
    tally.mkdir(parents=True, exist_ok=True)
    (tally / "units.py").write_text("UNITS = 1\n", encoding="utf-8")
    fuzz = root / "fuzz" / "fuzz_targets"
    fuzz.mkdir(parents=True, exist_ok=True)
    (fuzz / "parse_base.rs").write_text("// base target\n", encoding="utf-8")
    tests_dir = root / "tests"
    tests_dir.mkdir(exist_ok=True)
    (tests_dir / "test_units.py").write_text(
        "def test_units():\n    assert True\n", encoding="utf-8"
    )


def _project(
    tmp,
    impl_method: str,
    kind: str = "chore",
    source: str | list[str] = "tally/**",
    product=None,
) -> rule_projects.StoryProject:
    """A surveyed chore story whose worktree was cut by the product's own
    way, from a base that holds the sample product; the story's
    ``impl_method`` is set after the survey, as the case-table fixtures set
    theirs (the story file is read at hook time). ``source`` takes one glob
    or a list, and ``product`` the layer of the sample (``_product`` by
    default)."""
    from tests.unit import story_ready

    root = story_ready.make_project(Path(tmp), product=product or _product, story=STORY)
    rule_projects.set_kind(root, STORY, kind)
    rule_projects.set_keys(
        root,
        "paths",
        source=[source] if isinstance(source, str) else list(source),
        tests=["tests/**", "tools/**"],
        harness=["fuzz/**"],
    )
    surveyed = rule_projects.survey(root, STORY)
    rule_projects.set_front(root, STORY, "impl_method", impl_method)
    return rule_projects.StoryProject(
        root=root,
        story=STORY,
        worktree=root / ".worktrees" / STORY,
        run=surveyed["run_id"],
        session=story_ready.SESSION,
    )


def _judged(p, relative: str, tool: str = "Write", agent_type: str = "vsdd-factory:devops"):
    """One judged file-tool write in the story's worktree."""
    payload = helpers.payload("PreToolUse/walls-write-write.json" if tool == "Write"
                              else "PreToolUse/edit-agent.json")
    payload["cwd"] = str(p.worktree)
    payload["agent_type"] = agent_type
    if tool != "Write":
        payload["tool_name"] = tool
    payload["tool_input"]["file_path"] = str(p.worktree / relative)
    return helpers.run_hook(
        payload, "gate", entries=(_rule_row(),), env=base_env(p.root)
    )


def _judged_bash(p, command: str, agent_type: str = "vsdd-factory:devops"):
    """One judged shell write; the command is parsed, never executed."""
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(p.worktree)
    payload["agent_type"] = agent_type
    payload["tool_input"] = {"command": command}
    return helpers.run_hook(
        payload, "gate", entries=(_rule_row(),), env=base_env(p.root)
    )


def _allow(code, _out, err):
    assert code == 0, err


def _blocked(code, _out, err, block_code: str = "create_only"):
    assert code == 10, err
    assert f"write-scopes/{block_code}" in err, err


def _git(p, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(p.worktree), *args],
        check=True,
        capture_output=True,
        text=True,
        env=dict(
            os.environ,
            GIT_AUTHOR_NAME="t",
            GIT_AUTHOR_EMAIL="t@t",
            GIT_COMMITTER_NAME="t",
            GIT_COMMITTER_EMAIL="t@t",
        ),
    )


def _put(p, relative: str, content: str = "written\n") -> None:
    path = p.worktree / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


# --- (i) the story's own new file: written again, edited, moved, removed -----


def test_the_storys_own_file_is_written_again_and_edited(tmp_path):
    """The first Write of a new runner passes as before; the second Write and
    an Edit of the same file are the grant's own repair, allowed (red first:
    both answer ``create_only`` on the base)."""
    p = _project(tmp_path, "toolchain")
    _allow(*_judged(p, _RUNNER))
    _put(p, _RUNNER)  # the tool wrote what the grant allowed
    _allow(*_judged(p, _RUNNER))  # the second Write: the finding's repair
    _allow(*_judged(p, _RUNNER, tool="Edit"))


def test_the_storys_own_file_survives_its_own_commit(tmp_path):
    """A commit the agent makes in its worktree does not make its own file
    foreign: the Edit still passes after the story's commit (red first)."""
    p = _project(tmp_path, "toolchain")
    _put(p, _RUNNER)
    _allow(*_judged(p, _RUNNER))
    _git(p, "add", "-A")
    _git(p, "commit", "-qm", "the runner, first write")
    _allow(*_judged(p, _RUNNER, tool="Edit"))


def test_the_storys_own_file_is_moved_and_removed_by_its_maker(tmp_path):
    """``git rm`` and ``mv`` of the story's own file by the same row: allowed
    through the same verdict (red first on the base)."""
    p = _project(tmp_path, "toolchain")
    _put(p, _RUNNER)
    _allow(*_judged_bash(p, f"git rm -f {_RUNNER}"))
    _put(p, _RUNNER)
    _allow(*_judged_bash(p, f"mv {_RUNNER} tools/runner_moved.py"))


# --- (ii) a file of the base: refused in every form, before and after --------


def test_a_base_source_file_is_refused_in_every_form(tmp_path):
    """Edit, Write, a redirect, ``git rm`` and ``mv`` onto a file the story's
    base holds: blocked ``create_only``, before and after the agent's own
    commit of a change to it, and after a ``git rm`` of it followed by a
    fresh Write (the base still holds it)."""
    p = _project(tmp_path, "toolchain")
    _blocked(*_judged(p, _BASE_SOURCE, tool="Edit"))
    _blocked(*_judged(p, _BASE_SOURCE))
    _blocked(*_judged_bash(p, f"echo x >> {_BASE_SOURCE}"))
    _blocked(*_judged_bash(p, f"git rm -f {_BASE_SOURCE}"))
    _blocked(*_judged_bash(p, f"mv {_BASE_SOURCE} tally/moved.py"))
    # the agent's own commit that touches the base file moves nothing
    _put(p, "tools/advance.py")
    _git(p, "add", "-A")
    _git(p, "commit", "-qm", "unrelated advance")
    _blocked(*_judged(p, _BASE_SOURCE, tool="Edit"))
    # a git rm of the base file followed by a fresh Write: the recreation is
    # a write of an absent path, and the correction of what now stands is
    # still refused — the base holds the file still
    _git(p, "rm", "-f", _BASE_SOURCE)
    _allow(*_judged(p, _BASE_SOURCE))
    _put(p, _BASE_SOURCE)  # the tool wrote what the grant allowed
    _blocked(*_judged(p, _BASE_SOURCE, tool="Edit"))


def test_a_planted_git_pointer_is_answered_by_the_block(tmp_path):
    """A ``.git`` entry the caller plants between its file and the story
    worktree cannot stand for the worktree: Edit and Write of a file of the
    base answer ``create_only`` behind the plant (finding
    fix-create-own-file-C1-1; on the mark the pointer moved the question to
    the planted root, whose relative spelling the base does not answer, and
    the file read as the story's own). The plant itself arrives as an
    unclassified shell target in two spellings — a dotfile the [paths]
    globs do not name, the Write tool is refused it before the clause is
    asked; the git-directory clause refuses the shell's plant in both
    spellings now (check 8, ORCH-1471), and the entry is made by the
    test's own hand. The project's source pattern is the finding's
    ``**/*.py``, whose match does not move with the planted root."""
    p = _project(tmp_path, "toolchain", source="**/*.py")
    pointer = f"gitdir: {p.root}/.git"
    _blocked(*_judged_bash(p, f"printf '%s\\n' '{pointer}' > tally/.git"),
             block_code="git_directory")
    _put(p, "tally/.git", pointer + "\n")  # the entry is made by the test's own hand
    _blocked(*_judged(p, _BASE_SOURCE, tool="Edit"))
    _blocked(*_judged(p, _BASE_SOURCE))
    (p.worktree / "tally" / ".git").unlink()
    _blocked(*_judged_bash(p, f"echo '{pointer}' > tally/.git"),
             block_code="git_directory")
    _put(p, "tally/.git", pointer + "\n")
    _blocked(*_judged(p, _BASE_SOURCE, tool="Edit"))
    _blocked(*_judged(p, _BASE_SOURCE))


def test_a_hard_link_to_a_base_file_is_answered_by_the_block(tmp_path):
    """A hard link gives a file of the base a new name in the story
    worktree, and a write through the link reaches the base's inode: Edit
    and a redirect onto the link answer ``create_only`` (finding
    fix-create-own-file-C1-2; on the mark the new name read as the story's
    own)."""
    p = _project(tmp_path, "toolchain")
    _allow(*_judged_bash(p, f"ln {_BASE_SOURCE} tools/hl.py"))
    # the judged call made no change; the link as the shell would leave it
    (p.worktree / "tools").mkdir(parents=True, exist_ok=True)
    os.link(p.worktree / "tally" / "units.py", p.worktree / "tools" / "hl.py")
    _blocked(*_judged(p, "tools/hl.py", tool="Edit"))
    _blocked(*_judged_bash(p, "printf x > tools/hl.py"))


def test_the_base_held_block_says_what_the_file_is(tmp_path):
    """The block a file of the base answers names the file: a file the
    story's base holds, which the row may not write again — the row's
    relief is the files this story made (finding ORCH-534, part c)."""
    p = _project(tmp_path, "toolchain")
    code, _out, err = _judged(p, _BASE_SOURCE, tool="Edit")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" in err, err


# --- (iii) the same pair for the other create grants -------------------------


def test_tests_create_grant_in_a_toolchain_chore(tmp_path):
    """The tests create grant: a new test file is written again and edited —
    the file stands on disk between the judged calls, so the second Write
    and the Edit reach the story's-own question (red first: on the mark
    they answer ``create_only``); a test file of the base stays refused."""
    p = _project(tmp_path, "toolchain")
    _allow(*_judged(p, _NEW_TEST))
    _put(p, _NEW_TEST)  # the tool wrote what the grant allowed
    _allow(*_judged(p, _NEW_TEST))
    _allow(*_judged(p, _NEW_TEST, tool="Edit"))
    _blocked(*_judged(p, _BASE_TEST))
    _blocked(*_judged(p, _BASE_TEST, tool="Edit"))


def test_repo_setup_create_grant_in_a_scaffold_chore(tmp_path):
    """The @repo-setup create grants in a chore story of that method: the
    same pair, the file on disk between the judged calls (red first on the
    story's own file's rewrite)."""
    p = _project(tmp_path, "repo-setup")
    _allow(*_judged(p, "tally/init.py"))
    _put(p, "tally/init.py")  # the tool wrote what the grant allowed
    _allow(*_judged(p, "tally/init.py"))
    _allow(*_judged(p, "tally/init.py", tool="Edit"))
    _blocked(*_judged(p, _BASE_SOURCE))
    _blocked(*_judged(p, _BASE_SOURCE, tool="Edit"))


def test_the_verifiers_answers_are_not_moved(tmp_path):
    """The verifier holds no ``:create`` grant (its row grants ``harness``
    and ``tests`` unqualified): a fuzz target is written once and again, and
    a target of the base is written too — every answer as on the base, the
    clause opens nothing for the row."""
    p = _project(tmp_path, "toolchain")
    _allow(*_judged(p, "fuzz/fuzz_targets/parse.rs", agent_type="vsdd-factory:verifier"))
    _allow(*_judged(p, "fuzz/fuzz_targets/parse.rs", agent_type="vsdd-factory:verifier"))
    _allow(*_judged(p, "fuzz/fuzz_targets/parse.rs", tool="Edit",
                    agent_type="vsdd-factory:verifier"))
    _allow(*_judged(p, "fuzz/fuzz_targets/parse_base.rs", tool="Edit",
                    agent_type="vsdd-factory:verifier"))


# --- (iv) a story whose method the create grant does not carry ---------------


def test_the_clause_opens_nothing_in_a_ci_story(tmp_path):
    """In a chore story of method ci the @toolchain grants do not hold: the
    create of a source file is refused ``class_not_granted`` as today, and
    the story's-own clause opens nothing there — no covering grant's method
    matches the story's stage, so the rewrite of the file the story itself
    made keeps the block the row always answered, ``create_only``."""
    p = _project(tmp_path, "ci")
    _blocked(*_judged(p, "tally/extra.py"), block_code="class_not_granted")
    _put(p, "tally/extra.py")
    _blocked(*_judged(p, "tally/extra.py"))


# --- (v) fail closed: every cause answers the block as it stood --------------


def test_fail_closed_without_a_readable_base(tmp_path):
    """No base to be read — the closure record gone — and a base id no
    object answers: the block as it stood, ``create_only``."""
    p = _project(tmp_path, "toolchain")
    from vsdd.state.cycles import closure_path

    path = closure_path(p.root, _closure_cycle(p), "story", STORY)
    assert path.is_file()
    _put(p, _RUNNER)
    path.unlink()
    _blocked(*_judged(p, _RUNNER))


def test_fail_closed_on_a_base_id_that_names_no_object(tmp_path):
    """A git answer that is an error — the recorded base names no object:
    the block as it stood."""
    p = _project(tmp_path, "toolchain")
    _set_recorded_base(p, "0" * 40)
    _put(p, _RUNNER)
    _blocked(*_judged(p, _RUNNER))


def test_fail_closed_on_a_timeout(monkeypatch, tmp_path):
    """A git answer that runs out of time: the block as it stood. The cause
    is planted at the one git helper the clause reads through."""
    import subprocess as sp

    from vsdd.hooks import gitfs

    p = _project(tmp_path, "toolchain")
    _put(p, _RUNNER)

    def slow(*args, **kwargs):
        raise sp.TimeoutExpired(cmd="git", timeout=1.5)

    monkeypatch.setattr(gitfs, "git", slow)
    _blocked(*_judged(p, _RUNNER))


def test_fail_closed_on_a_directory_and_on_a_link_that_leaves(tmp_path):
    """A path that is a directory on disk, and a link whose destination
    leaves the story worktree: the block as it stood."""
    p = _project(tmp_path, "toolchain")
    (p.worktree / "tally" / "adir.py").mkdir(parents=True, exist_ok=True)
    _blocked(*_judged(p, "tally/adir.py"))
    outside = Path(tmp_path) / "outside"
    outside.mkdir(parents=True, exist_ok=True)
    (outside / "x.py").write_text("x\n", encoding="utf-8")
    os.symlink(outside / "x.py", p.worktree / "tally" / "away.py")
    _blocked(*_judged(p, "tally/away.py"))


def test_two_of_the_storys_own_files_in_one_call(tmp_path):
    """Two of the story's own files in one judged shell call: one listing
    answers every target of the call, so ``rm`` and ``sed -i`` of the pair
    pass; one own file beside one of the base is ``create_only`` (finding
    fix-create-own-file-C1-5; on the mark the second target met the spent
    git budget and failed closed)."""
    p = _project(tmp_path, "toolchain")
    _put(p, _RUNNER)
    _put(p, "tools/runner2.py")
    _allow(*_judged_bash(p, "rm tools/runner.py tools/runner2.py"))
    _put(p, _RUNNER)
    _put(p, "tools/runner2.py")
    _allow(*_judged_bash(p, "sed -i 's/a/b/' tools/runner.py tools/runner2.py"))
    _put(p, _RUNNER)
    _blocked(*_judged_bash(p, "rm tools/runner.py tally/units.py"))


def test_fail_closed_on_a_closure_record_that_does_not_parse(tmp_path):
    """The story's closure record does not parse: the base question cannot
    be answered and the block stands, in the words it always had (the
    branch was reached by no test before — turned to an answer of 'new',
    every story's-own file would read as foreign, and this case reads the
    standing words)."""
    p = _project(tmp_path, "toolchain")
    from vsdd.state.cycles import closure_path

    path = closure_path(p.root, _closure_cycle(p), "story", STORY)
    assert path.is_file()
    _put(p, _RUNNER)
    path.write_text("{not json", encoding="utf-8")
    code, _out, err = _judged(p, _RUNNER)
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err


def test_fail_closed_where_no_story_is_found(tmp_path):
    """No story at the path, in process: the base question is asked of no
    story and the block stands. The hook reaches the same cause one check
    earlier (the row is ``story_only``), so the cause is exhibited at the
    verdict itself."""
    from vsdd.hooks import paths
    from vsdd.hooks.model import Ctx

    p = _project(tmp_path, "toolchain")
    _put(p, _RUNNER)
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["cwd"] = str(p.root)
    payload["agent_type"] = "vsdd-factory:devops"
    payload["tool_input"]["file_path"] = str(p.root / "tally" / "units.py")
    ctx = Ctx(payload, base_env(p.root), "gate", str(p.root))
    story = ctx.story_at(str((p.root / "tally")))
    assert story is None
    row = ctx.row
    form = paths.forms_of(str(p.root / "tally" / "units.py"), ctx.project, where=ctx.cwd)[0]
    from vsdd.rules import write_scopes

    block = write_scopes._grants_verdict(ctx, form, paths.write_grants(row))
    assert block is not None and block.code == "create_only", block


# --- (vi) the state classes answer as they stood ------------------------------


def test_a_reviews_create_holder_meets_its_existing_report(tmp_path):
    """``reviews:create`` is a state class: the clause is not asked of it and
    an existing report stays refused ``create_only``, as on the base."""
    p = _project(tmp_path, "toolchain")
    reviews = p.root / ".factory" / "reviews"
    reviews.mkdir(parents=True, exist_ok=True)
    (reviews / "R-1.md").write_text("old\n", encoding="utf-8")
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["cwd"] = str(p.root)
    payload["agent_type"] = "vsdd-factory:adversary"
    payload["tool_input"]["file_path"] = str(reviews / "R-1.md")
    _blocked(
        *helpers.run_hook(payload, "gate", entries=(_rule_row(),), env=base_env(p.root))
    )


# --- the recorded base and its reading ----------------------------------------


def _closure_cycle(p) -> str:
    """The cycle of the project's story closure, read from the store the way
    the survey wrote it: the one open cycle's id."""
    from vsdd.state.cycles import cycles_open

    open_cycles = cycles_open(p.root)
    assert open_cycles, "the project holds no open cycle"
    return str(open_cycles[0]["id"])


def _set_recorded_base(p, value: str) -> None:
    from vsdd.state import admission
    from vsdd.state.cycles import closure_read

    closure = closure_read(p.root, _closure_cycle(p), "story", STORY)
    assert closure is not None
    branch = (closure.get("delivery") or {}).get("branch", "develop")
    admission.record_base(p.root, _closure_cycle(p), STORY, branch, value)


# --- (vii) round three: the base question is answered from hashed objects only


def _recorded_base(p) -> str:
    from vsdd.state.cycles import closure_read

    closure = closure_read(p.root, _closure_cycle(p), "story", STORY)
    assert closure is not None
    base = ((closure.get("delivery") or {}).get("base")) or ""
    assert base, "the fixture recorded no base"
    return str(base)


def _root_commit(p) -> str:
    done = subprocess.run(
        ["git", "-C", str(p.root), "rev-list", "--max-parents=0", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    return done.stdout.split()[0]


def _rev_parse(p, spec: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(p.root), "rev-parse", spec],
        check=True,
        capture_output=True,
        text=True,
    )
    return done.stdout.strip()


def _plant_replace_ref(p, target: str, source: str) -> None:
    """The plant of the first steering: a loose replace ref, written by the
    test in Python (no judged call makes it)."""
    refs = p.root / ".git" / "refs" / "replace"
    refs.mkdir(parents=True, exist_ok=True)
    (refs / target).write_text(source + "\n", encoding="utf-8")


def _forge_pack(p, forged_id_hex: str, obj_type: int, content: bytes) -> None:
    """A pack of ONE object whose index names it ``<forged id>``: git reads a
    packed object without hashing it (copied from the report-taker's builder,
    U/.orch/fix-create-own-file-join/report-measure.py)."""
    import hashlib
    import struct
    import zlib

    n = len(content)
    first = (obj_type << 4) | (n & 0x0F)
    n >>= 4
    head = bytearray()
    while n:
        head.append(first | 0x80)
        first = n & 0x7F
        n >>= 7
    head.append(first)
    body = bytes(head) + zlib.compress(content)
    pack = b"PACK" + struct.pack(">II", 2, 1) + body
    pack_sum = hashlib.sha1(pack).digest()
    pack += pack_sum
    oid = bytes.fromhex(forged_id_hex)
    fan = b"".join(struct.pack(">I", 1 if i >= oid[0] else 0) for i in range(256))
    idx = (
        b"\377tOc"
        + struct.pack(">I", 2)
        + fan
        + oid
        + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
        + struct.pack(">I", 12)
        + pack_sum
    )
    idx += hashlib.sha1(idx).digest()
    where = p.root / ".git" / "objects" / "pack"
    where.mkdir(parents=True, exist_ok=True)
    name = "pack-" + pack_sum.hex()
    (where / (name + ".pack")).write_bytes(pack)
    (where / (name + ".idx")).write_bytes(idx)


def test_a_loose_replace_ref_is_not_believed(tmp_path):
    """A replace ref that swaps the recorded base for the root commit does
    not move the base question: Edit, Write and a redirect onto
    tally/units.py answer ``create_only`` with the base-held words, and the
    story's own file still passes (finding fix-create-own-file-C2-1;
    red first on the seal, measured 2026-12-05 at d9c58744f)."""
    p = _project(tmp_path, "toolchain")
    _plant_replace_ref(p, _recorded_base(p), _root_commit(p))
    _blocked(*_judged(p, _BASE_SOURCE, tool="Edit"))
    _blocked(*_judged(p, _BASE_SOURCE))
    _blocked(*_judged_bash(p, f"printf x > {_BASE_SOURCE}"))
    code, _out, err = _judged(p, _BASE_SOURCE, tool="Edit")
    assert "is a file the story's base holds" in err, err
    _put(p, _RUNNER)
    _allow(*_judged(p, _RUNNER, tool="Edit"))


def test_a_replace_line_of_packed_refs_is_not_believed(tmp_path):
    """The same steering as a line of ``packed-refs``: the block stands in
    every form, and the story's own file passes (finding
    fix-create-own-file-C2-1; red first on the seal, measured 2026-12-05 at
    d9c58744f)."""
    p = _project(tmp_path, "toolchain")
    line = f"{_root_commit(p)} refs/replace/{_recorded_base(p)}\n"
    with open(p.root / ".git" / "packed-refs", "a", encoding="utf-8") as handle:
        handle.write(line)
    _blocked(*_judged(p, _BASE_SOURCE, tool="Edit"))
    _blocked(*_judged(p, _BASE_SOURCE))
    _blocked(*_judged_bash(p, f"printf x > {_BASE_SOURCE}"))
    _put(p, _RUNNER)
    _allow(*_judged(p, _RUNNER, tool="Edit"))


def test_a_tree_replace_ref_is_not_believed(tmp_path):
    """A replace ref of the base's TREE (the root's tree in its place): the
    base question does not move (finding fix-create-own-file-C2-1; red first
    on the seal, measured 2026-12-05 at d9c58744f)."""
    p = _project(tmp_path, "toolchain")
    tree = _rev_parse(p, _recorded_base(p) + "^{tree}")
    root_tree = _rev_parse(p, _root_commit(p) + "^{tree}")
    _plant_replace_ref(p, tree, root_tree)
    _blocked(*_judged(p, _BASE_SOURCE, tool="Edit"))
    _blocked(*_judged(p, _BASE_SOURCE))
    _blocked(*_judged_bash(p, f"printf x > {_BASE_SOURCE}"))
    _put(p, _RUNNER)
    _allow(*_judged(p, _RUNNER, tool="Edit"))


def test_a_forged_packed_subtree_is_not_believed(tmp_path):
    """A pack of one object — an EMPTY tree stored under the id of the base's
    own subtree ``tally`` — is served by git unhashed: the rule hashes it
    and keeps the block, while the story's own file outside ``tally`` still
    passes and one under ``tally`` fails closed (finding ORCH-589; red first
    on the seal, measured 2026-12-05 at d9c58744f)."""
    p = _project(tmp_path, "toolchain")
    base = _recorded_base(p)
    _forge_pack(p, _rev_parse(p, base + ":tally"), 2, b"")
    seen = subprocess.run(
        [
            "git", "-C", str(p.worktree), "--no-replace-objects",
            "--literal-pathspecs", "ls-tree", "-z", base, "--", "tally/units.py",
        ],
        capture_output=True, text=True, check=True,
    )
    assert seen.stdout == "", seen  # git itself reads nothing: the reason
    _blocked(*_judged(p, _BASE_SOURCE, tool="Edit"))
    _blocked(*_judged(p, _BASE_SOURCE))
    _blocked(*_judged_bash(p, f"printf x > {_BASE_SOURCE}"))
    _put(p, _RUNNER)
    _allow(*_judged(p, _RUNNER, tool="Edit"))
    _put(p, "tally/init.py")
    _blocked(*_judged(p, "tally/init.py"))


def test_a_forged_packed_commit_is_not_believed(tmp_path):
    """A pack of one object — the ROOT commit's body stored under the
    recorded base's id — is served by ``cat-file --batch`` with exit 0: the
    rule hashes the body against the recorded base, finds another commit,
    and answers nothing believable: tally/units.py keeps the block, and the
    story's own file fails closed with the standing words too, for the base's
    own object is the one poisoned (finding fix-create-own-file-C2-1; green
    on the seal d9c58744f — git's own hash check refuses the plant at the
    peel, exit 128, before the rule's hash is reached; the earlier record's
    'red first' was wrong for this plant, corrected 2026-12-05, finding
    fix-create-own-file-r2-C1-3)."""
    p = _project(tmp_path, "toolchain")
    base = _recorded_base(p)
    body = subprocess.run(
        ["git", "-C", str(p.root), "cat-file", "commit", _root_commit(p)],
        check=True, capture_output=True,
    ).stdout
    _forge_pack(p, base, 1, body)
    _blocked(*_judged(p, _BASE_SOURCE, tool="Edit"))
    _blocked(*_judged(p, _BASE_SOURCE))
    _blocked(*_judged_bash(p, f"printf x > {_BASE_SOURCE}"))
    _put(p, _RUNNER)
    code, _out, err = _judged(p, _RUNNER, tool="Edit")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err


def _product_with_odd_names(root: Path) -> None:
    """The sample whose base holds a top-level ``:colon.py`` and a
    ``tab<TAB>name.py``: the names the old pathspec and tab readings lost."""
    _product(root)
    (root / ":colon.py").write_text("COLON = 1\n", encoding="utf-8")
    (root / "tab\tname.py").write_text("TAB = 1\n", encoding="utf-8")


def _product_with_accented_name(root: Path) -> None:
    """The sample whose base holds ``tally/café.py`` spelled NFC: the file
    whose listing on a case-folding file system may spell NFD."""
    import unicodedata

    _product(root)
    accented = root / "tally" / unicodedata.normalize("NFC", "café.py")
    accented.write_text("ACCENT = 1\n", encoding="utf-8")


def _product_with_newline_directory(root: Path) -> None:
    """The sample whose base holds the top-level directories ``sub`` and
    ``sub<NL>dir`` with one identical file: their trees are one object, so a
    batch answer misframed by the newline could yet be believed were the
    newline refusal dropped."""
    _product(root)
    (root / "sub").mkdir(parents=True, exist_ok=True)
    (root / "sub" / "x.py").write_text("SUB = 1\n", encoding="utf-8")
    (root / "sub\ndir").mkdir(parents=True, exist_ok=True)
    (root / "sub\ndir" / "x.py").write_text("SUB = 1\n", encoding="utf-8")


def test_the_served_commit_body_is_hashed(monkeypatch, tmp_path):
    """The batch serves a commit body the recorded base does not name — the
    root commit's body, stored under the base's id, its tree answer agreeing
    with the body's own ``tree`` line: the rule hashes the body, finds
    another commit, and answers nothing, so the block stands in the standing
    words (finding fix-create-own-file-C2-1). The answers are served by a
    stand-in for the one git helper, as the timeout case does: on git 2.43.0
    the real pack plant dies at the peel before the difference is seen."""
    from vsdd.hooks import gitfs

    p = _project(tmp_path, "toolchain")
    base = _recorded_base(p)
    root = _root_commit(p)
    root_body = subprocess.run(
        ["git", "-C", str(p.root), "cat-file", "commit", root],
        check=True, capture_output=True,
    ).stdout
    root_tree = _rev_parse(p, root + "^{tree}")
    root_tree_body = subprocess.run(
        ["git", "-C", str(p.root), "cat-file", "tree", root_tree],
        check=True, capture_output=True,
    ).stdout

    def frame(oid: str, kind: str, body: bytes) -> bytes:
        return (
            oid.encode() + b" " + kind.encode() + b" "
            + str(len(body)).encode() + b"\n" + body + b"\n"
        )

    def forged_batch(ctx, args, cwd, stdin=None):
        lines = [line for line in (stdin or b"").split(b"\n") if line]
        stream = bytearray(frame(base, "commit", root_body))
        stream += frame(root_tree, "tree", root_tree_body)
        for line in lines[2:]:
            stream += line + b" missing\n"
        return subprocess.CompletedProcess(args, 0, bytes(stream), b"")

    monkeypatch.setattr(gitfs, "git", forged_batch)
    _put(p, _RUNNER)
    code, _out, err = _judged(p, _RUNNER)
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err


def test_base_names_of_pathspec_magic_and_tabs_are_read(tmp_path):
    """A base file whose top-level name begins with ``:`` and one whose name
    holds a tab are read from the hashed tree bodies exactly: Edit of each
    answers ``create_only`` with the base-held words (finding
    fix-create-own-file-C2-1; red first on the seal, measured 2026-12-05 at
    d9c58744f)."""
    p = _project(
        tmp_path, "toolchain", source=["tally/**", "*.py"],
        product=_product_with_odd_names,
    )
    _blocked(*_judged(p, ":colon.py", tool="Edit"))
    _blocked(*_judged(p, "tab\tname.py", tool="Edit"))
    code, _out, err = _judged(p, "tab\tname.py", tool="Edit")
    assert "is a file the story's base holds" in err, err


def test_fail_closed_when_the_story_layout_cannot_be_read(monkeypatch, tmp_path):
    """The story's worktree cannot be read — the layout refuses the id: the
    block as it stood, in the standing words (finding
    fix-create-own-file-C1-4; the branch was reached by no test before)."""
    from vsdd.state import worktrees as state_worktrees

    def refusing(root, story):
        raise state_worktrees.WorktreeError(f"refused: {story}")

    p = _project(tmp_path, "toolchain")
    _put(p, _RUNNER)
    monkeypatch.setattr(state_worktrees, "story_path", refusing)
    code, _out, err = _judged(p, _RUNNER)
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err


def test_a_fifo_the_story_made_is_answered_by_the_block(tmp_path):
    """A FIFO the story made — one link, and not a regular file — is answered
    by the block: the one stat of the clause folds the directory and the
    link readings together (finding fix-create-own-file-C1-4; on the mark
    the FIFO read as the story's own)."""
    p = _project(tmp_path, "toolchain")
    os.mkfifo(p.worktree / "tally" / "pipe.py")
    _blocked(*_judged(p, "tally/pipe.py", tool="Edit"))
    _blocked(*_judged_bash(p, "printf x > tally/pipe.py"))


_ORCH_590 = (
    "ORCH-590: a file of the base that a call the walls do not refuse has "
    "moved to a new path reads as the story's own — pinned as today's "
    "answer, an expected failure of ``create_only`` that the round which "
    "closes the gap turns"
)


@pytest.mark.xfail(reason=_ORCH_590, strict=True, raises=AssertionError)
def test_orch_590_a_base_directory_moved_reads_as_the_storys_own(tmp_path):
    """With a source glob that classes the new path, a base directory moved
    by ``mv`` — a call the walls do not refuse — puts tally2/units.py under
    the ``:create`` holder's pen, and the Edit is allowed today
    (finding ORCH-590)."""
    p = _project(tmp_path, "toolchain", source="**/*.py")
    os.rename(p.worktree / "tally", p.worktree / "tally2")
    _blocked(*_judged(p, "tally2/units.py", tool="Edit"))


@pytest.mark.xfail(reason=_ORCH_590, strict=True, raises=AssertionError)
def test_orch_590_a_base_file_renamed_reads_as_the_storys_own(tmp_path):
    """A base file renamed by an interpreter call the walls do not read is
    edited today under its new name (finding ORCH-590)."""
    p = _project(tmp_path, "toolchain")
    os.rename(p.worktree / "tally" / "units.py", p.worktree / "tally" / "renamed.py")
    _blocked(*_judged(p, "tally/renamed.py", tool="Edit"))


# --- (viii) round four: the fold, and the guards of the hashed reading -------


def test_a_base_file_respelled_by_a_folding_system_stays_blocked(
    monkeypatch, tmp_path
):
    """A base file whose worktree listing spells it otherwise than the base
    tree does — ``café`` NFC in the tree, NFD on disk, the respelling the
    walls themselves apply where the file system folds case — is not proved
    absent by the byte miss: an entry that matches under the fold but not
    byte for byte is no answer, the block; the story's own file still passes
    (finding fix-create-own-file-r2-C1-1)."""
    import unicodedata

    from vsdd.hooks import paths

    p = _project(tmp_path, "toolchain", product=_product_with_accented_name)
    accented = unicodedata.normalize("NFC", "café.py")
    on_disk = unicodedata.normalize("NFD", "café.py")
    (p.worktree / "tally" / accented).rename(p.worktree / "tally" / on_disk)
    monkeypatch.setattr(paths, "_folds", lambda root: True)
    code, _out, err = _judged(p, f"tally/{accented}", tool="Edit")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err
    _blocked(*_judged(p, f"tally/{accented}"))
    _blocked(*_judged_bash(p, f"printf x > tally/{accented}"))
    _put(p, _RUNNER)
    _allow(*_judged(p, _RUNNER, tool="Edit"))


def test_the_served_root_tree_is_hashed(monkeypatch, tmp_path):
    """The batch serves the true commit body under the recorded base's id
    and the root commit's tree body under the base tree's id — the tree
    answer's head names the id the commit's ``tree`` line names, its body is
    another tree's: the root tree is believed only when its own body hashes
    to that id, and both targets answer the block in the standing words
    (finding fix-create-own-file-r2-C1-2)."""
    from vsdd.hooks import gitfs

    p = _project(tmp_path, "toolchain")
    base = _recorded_base(p)
    base_body = subprocess.run(
        ["git", "-C", str(p.root), "cat-file", "commit", base],
        check=True, capture_output=True,
    ).stdout
    base_tree = _rev_parse(p, base + "^{tree}")
    root_tree_body = subprocess.run(
        ["git", "-C", str(p.root), "cat-file", "tree", _rev_parse(p, _root_commit(p) + "^{tree}")],
        check=True, capture_output=True,
    ).stdout

    def frame(oid: str, kind: str, body: bytes) -> bytes:
        return (
            oid.encode() + b" " + kind.encode() + b" "
            + str(len(body)).encode() + b"\n" + body + b"\n"
        )

    def forged_batch(ctx, args, cwd, stdin=None):
        lines = [line for line in (stdin or b"").split(b"\n") if line]
        stream = bytearray(frame(base, "commit", base_body))
        stream += frame(base_tree, "tree", root_tree_body)
        for line in lines[2:]:
            stream += line + b" missing\n"
        return subprocess.CompletedProcess(args, 0, bytes(stream), b"")

    monkeypatch.setattr(gitfs, "git", forged_batch)
    code, _out, err = _judged(p, _BASE_SOURCE, tool="Edit")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err
    _put(p, _RUNNER)
    code, _out, err = _judged(p, _RUNNER)
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err


def test_a_stream_cut_short_fails_closed(monkeypatch, tmp_path):
    """The batch stream is cut short — the last answer's body ends the
    stream with its framing newline gone: the read is refused and the block
    stands in the standing words (finding fix-create-own-file-r2-C1-2)."""
    from vsdd.hooks import gitfs

    p = _project(tmp_path, "toolchain")
    base = _recorded_base(p)
    base_body = subprocess.run(
        ["git", "-C", str(p.root), "cat-file", "commit", base],
        check=True, capture_output=True,
    ).stdout
    base_tree = _rev_parse(p, base + "^{tree}")
    base_tree_body = subprocess.run(
        ["git", "-C", str(p.root), "cat-file", "tree", base_tree],
        check=True, capture_output=True,
    ).stdout
    tally_tree = _rev_parse(p, base + ":tally")
    tally_tree_body = subprocess.run(
        ["git", "-C", str(p.root), "cat-file", "tree", tally_tree],
        check=True, capture_output=True,
    ).stdout

    def cut_batch(ctx, args, cwd, stdin=None):
        stream = bytearray(
            base.encode() + b" commit " + str(len(base_body)).encode()
            + b"\n" + base_body + b"\n"
        )
        stream += (
            base_tree.encode() + b" tree " + str(len(base_tree_body)).encode()
            + b"\n" + base_tree_body + b"\n"
        )
        # the last answer cut: head and whole body, no framing newline, EOF
        stream += (
            tally_tree.encode() + b" tree " + str(len(tally_tree_body)).encode()
            + b"\n" + tally_tree_body
        )
        return subprocess.CompletedProcess(args, 0, bytes(stream), b"")

    monkeypatch.setattr(gitfs, "git", cut_batch)
    code, _out, err = _judged(p, _BASE_SOURCE, tool="Edit")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err


def test_a_base_directory_whose_name_holds_a_newline_fails_closed(tmp_path):
    """A base directory whose name holds a newline cannot ride the batch
    framing: the question is not asked and the block stands, for a file of
    the base under it and for the story's own (finding
    fix-create-own-file-r2-C1-2)."""
    p = _project(
        tmp_path, "toolchain", source=["tally/**", "*/**"],
        product=_product_with_newline_directory,
    )
    code, _out, err = _judged(p, "sub\ndir/x.py", tool="Edit")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err
    _put(p, "sub\ndir/own.py")
    _blocked(*_judged(p, "sub\ndir/own.py"))


def test_a_gitlink_in_the_base_fails_closed(tmp_path):
    """A gitlink (160000) in the base's tree is stepped into by no belief:
    the story's file under it is answered by the block, in the standing
    words (finding fix-create-own-file-r2-C1-2). The base is re-cut by
    plumbing — a commit whose tree holds the base's own tally tree again
    and ``vendor`` as a gitlink whose id names that very tree object, so
    only the mode tells the gitlink from a directory."""
    p = _project(tmp_path, "toolchain", source="**/*.py")
    base_tree = _rev_parse(p, _recorded_base(p) + "^{tree}")
    tally_tree = _rev_parse(p, _recorded_base(p) + ":tally")
    # A tree that holds the base again and ``vendor`` as a gitlink whose id
    # names the tally tree object: git's mktree refuses a commit entry whose
    # object is a tree, so the tree is built in a throwaway index, whose
    # update-index takes the id unvalidated.
    index = tmp_path / "throwaway-index"
    env = dict(os.environ, GIT_INDEX_FILE=str(index))
    subprocess.run(
        ["git", "-C", str(p.root), "read-tree", base_tree],
        check=True, capture_output=True, env=env,
    )
    subprocess.run(
        [
            "git", "-C", str(p.root), "update-index", "--add", "--cacheinfo",
            f"160000,{tally_tree},vendor",
        ],
        check=True, capture_output=True, env=env,
    )
    top = subprocess.run(
        ["git", "-C", str(p.root), "write-tree"],
        check=True, capture_output=True, text=True, env=env,
    ).stdout.strip()
    commit = subprocess.run(
        ["git", "-C", str(p.root), "commit-tree", top, "-m", "a base with a gitlink"],
        check=True, capture_output=True, text=True,
        env=dict(
            os.environ,
            GIT_AUTHOR_NAME="t",
            GIT_AUTHOR_EMAIL="t@t",
            GIT_COMMITTER_NAME="t",
            GIT_COMMITTER_EMAIL="t@t",
        ),
    ).stdout.strip()
    _set_recorded_base(p, commit)
    _put(p, "vendor/new.py")
    code, _out, err = _judged(p, "vendor/new.py")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err
    code, _out, err = _judged(p, "vendor/new.py", tool="Edit")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err


def test_a_sha256_base_is_walked(tmp_path):
    """A SHA-256 base is walked through tree bodies cut at its own id width:
    a file of the base is held, a new one is not (finding
    fix-create-own-file-r2-C1-2). The walk's identity question is answered
    `not the same` by a stand-in, as no file system is at hand."""
    from vsdd.rules.write_scopes import (
        _batch_objects,
        _batch_requests,
        _walk_base_answers,
    )

    repo = tmp_path / "sha256"
    repo.mkdir()
    env = dict(
        os.environ,
        GIT_AUTHOR_NAME="t",
        GIT_AUTHOR_EMAIL="t@t",
        GIT_COMMITTER_NAME="t",
        GIT_COMMITTER_EMAIL="t@t",
    )

    def git(*args, **kwargs):
        return subprocess.run(
            ["git", "-C", str(repo), *args], check=True, capture_output=True,
            env=env, **kwargs,
        )

    git("init", "-q", "--object-format=sha256")
    (repo / "tally").mkdir()
    (repo / "tally" / "units.py").write_text("UNITS = 1\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "a sha256 base")
    base = git("rev-parse", "HEAD").stdout.decode().strip()
    assert len(base) == 64
    targets = ["tally/units.py", "tools/new.py"]
    payload, prefixes = _batch_requests(base, targets)
    assert prefixes == ["tally", "tools"]
    done = git("cat-file", "--batch", input=payload)
    answers = _batch_objects(done.stdout, 2 + len(prefixes))
    assert answers is not None
    verdicts = _walk_base_answers(
        answers, base, prefixes, targets, lambda *arguments: False
    )
    assert verdicts["tally/units.py"] is True
    assert verdicts["tools/new.py"] is False


# --- (ix) round five: the identity question (ORCH-657) and the walk's guards --

_ZWNJ = "\u200c"


class emulated_fs:
    """``os.stat`` and ``os.lstat`` answer for a name the emulated file
    system would resolve to another one: ``mapper`` gives the name the
    system would look up. Only a path that does not exist as typed is
    mapped (the report-taker's class,
    U/.orch/fix-create-own-file-join/r2-report-steer.py, copied)."""

    def __init__(self, mapper):
        self.mapper = mapper

    def __enter__(self):
        self.real = (os.stat, os.lstat)
        mapper = self.mapper

        def wrap(real):
            def answer(path, *args, **kwargs):
                try:
                    return real(path, *args, **kwargs)
                except FileNotFoundError:
                    text = os.fspath(path)
                    if isinstance(text, bytes):
                        raise
                    other = mapper(text)
                    if other == text:
                        raise
                    return real(other, *args, **kwargs)
            return answer

        os.stat, os.lstat = wrap(self.real[0]), wrap(self.real[1])

    def __exit__(self, *exc):
        os.stat, os.lstat = self.real


def test_an_alias_the_file_system_resolves_stays_blocked(monkeypatch, tmp_path):
    """A file system that equates more names than the walls' fold does —
    here the emulation of one that ignores U+200C in a name, as HFS+ and an
    ext4 casefold directory do: the Edit, the Write and the redirect of the
    alias of a file of the base answer ``create_only``, with the walls' fold
    off and on — the byte miss is no proof of absence when the alias and the
    base's file share an inode (finding ORCH-657; red first on the second
    round's seal 9b3cc76e0, where each alias answers exit 0). The story's
    own file passes under the same emulation."""
    from vsdd.hooks import paths

    p = _project(tmp_path, "toolchain")
    alias = "tally/uni" + _ZWNJ + "ts.py"
    for folds in (False, True):
        monkeypatch.setattr(paths, "_folds", lambda root, f=folds: f)
        with emulated_fs(lambda text: text.replace(_ZWNJ, "")):
            code, _out, err = _judged(p, alias, tool="Edit")
            _blocked(code, _out, err)
            assert "is a file the story's base holds" not in err, err
            _blocked(*_judged(p, alias))
            _blocked(*_judged_bash(p, f"printf x > {alias}"))
            _put(p, _RUNNER)
            _allow(*_judged(p, _RUNNER, tool="Edit"))


def test_a_compatibility_alias_the_file_system_resolves_stays_blocked(
    monkeypatch, tmp_path
):
    """The emulation of a system that folds compatibility forms, as a ZFS
    dataset with ``normalization=formKC`` does: the Edit, the Write and the
    redirect of ``tally/ｕnits.py`` (a fullwidth u) answer ``create_only``,
    with the walls' fold off and on — the walls' fold knows no compatibility
    forms, so the identity question answers (finding ORCH-657; red first on
    the seal, exit 0). The story's own file passes."""
    import unicodedata

    from vsdd.hooks import paths

    p = _project(tmp_path, "toolchain")
    alias = "tally/ｕnits.py"
    for folds in (False, True):
        monkeypatch.setattr(paths, "_folds", lambda root, f=folds: f)
        with emulated_fs(lambda text: unicodedata.normalize("NFKC", text)):
            code, _out, err = _judged(p, alias, tool="Edit")
            _blocked(code, _out, err)
            assert "is a file the story's base holds" not in err, err
            _blocked(*_judged(p, alias))
            _blocked(*_judged_bash(p, f"printf x > {alias}"))
            _put(p, _RUNNER)
            _allow(*_judged(p, _RUNNER, tool="Edit"))


def test_an_alias_at_a_directory_level_stays_blocked(monkeypatch, tmp_path):
    """The ignorable code point in a DIRECTORY name, under a source glob that
    classes the alias: the miss of ``ta<U+200C>lly`` is no proof the base
    lacks the directory when the file system resolves the alias to the base's
    own — the identity question is asked at a directory level too, and the
    Edit and the redirect of the alias answer ``create_only`` (finding
    ORCH-657, test 3; red first on the seal, exit 0)."""
    from vsdd.hooks import paths

    p = _project(tmp_path, "toolchain", source="**/*.py")
    alias = "ta" + _ZWNJ + "lly/units.py"
    monkeypatch.setattr(paths, "_folds", lambda root: True)
    with emulated_fs(lambda text: text.replace(_ZWNJ, "")):
        code, _out, err = _judged(p, alias, tool="Edit")
        _blocked(code, _out, err)
        assert "is a file the story's base holds" not in err, err
        _blocked(*_judged_bash(p, f"printf x > {alias}"))
        _put(p, _RUNNER)
        _allow(*_judged(p, _RUNNER, tool="Edit"))


def test_a_real_aliasing_file_system_blocks_the_alias(tmp_path):
    """A case that runs for real where the file system itself resolves the
    alias and skips elsewhere: ``os.path.lexists`` of the alias beside the
    plain name decides — where it holds (HFS+, a casefold directory), the
    Edit of the alias answers ``create_only`` with no emulation; elsewhere
    the case is skipped (finding ORCH-657, test 2)."""
    p = _project(tmp_path, "toolchain")
    alias = p.worktree / "tally" / ("uni" + _ZWNJ + "ts.py")
    if not os.path.lexists(alias):
        pytest.skip("this file system does not resolve the alias")
    _blocked(*_judged(p, "tally/uni" + _ZWNJ + "ts.py", tool="Edit"))


def _deep_lengths(prefix: int) -> list[int]:
    """The level lengths of the deep sample: sixteen components of even
    length whose resolved absolute path in the story's worktree lands at
    4,099 bytes — a few past PATH_MAX (4096) — none past NAME_MAX (255)."""
    total = 4099 - prefix - 24  # the leading slash, one a level, deep.py
    each, rest = divmod(total, 16)
    assert 0 < each <= 255 and 0 <= rest < 16
    return [each + (1 if index < rest else 0) for index in range(16)]


def _product_with_a_deep_base(root: Path) -> None:
    """The sample whose base holds ``tally/<sixteen deep directories>/deep.py``:
    built with directory-relative (dir_fd) calls only, because no absolute
    spelling of the file stays under PATH_MAX once the worktree is prefixed."""
    _product(root)
    lengths = _deep_lengths(len(str(root / ".worktrees" / STORY / "tally")))
    assert len(str(root / ".worktrees" / STORY / "tally")) + sum(
        length + 1 for length in lengths
    ) + len("deep.py") > 4096
    current = os.open(str(root / "tally"), os.O_RDONLY)
    for length in lengths:
        name = "d" * length
        os.mkdir(name, 0o755, dir_fd=current)
        below = os.open(name, os.O_RDONLY, dir_fd=current)
        os.close(current)
        current = below
    handle = os.open(
        "deep.py", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644, dir_fd=current
    )
    os.write(handle, b"DEEP = 1\n")
    os.close(handle)
    os.close(current)


def test_a_long_path_through_a_link_is_answered_by_the_block(monkeypatch, tmp_path):
    """The real ENAMETOOLONG case (finding ORCH-657, the confirmation's
    part 1, case b): the base holds a file deep under ``tally`` whose
    absolute path passes PATH_MAX, the story links the directory short as
    ``tools/s``, and through the link the walls' own stat of the alias
    answers while the walk's lstat of the resolved component answers
    nothing. The identity cannot be asked: the Edit and the Write of
    ``tools/s/de‌ep.py`` answer ``create_only``, and the story's own file
    passes under the same emulation."""
    from vsdd.hooks import paths

    if os.pathconf("/", "PC_PATH_MAX") < 4096:
        pytest.skip("no PATH_MAX pressure to speak of at 4,099 bytes here")
    p = _project(tmp_path, "toolchain", product=_product_with_a_deep_base)
    lengths = _deep_lengths(len(str(p.worktree / "tally")))
    deep_dirs = "/".join("d" * length for length in lengths)
    deep_relative = f"tally/{deep_dirs}"
    resolved = str(p.worktree / deep_relative / "deep.py")
    assert len(resolved) > os.pathconf(str(p.worktree), "PC_PATH_MAX")
    link = p.worktree / "tools" / "s"
    link.parent.mkdir(exist_ok=True)
    link_target = os.path.relpath(str(p.worktree / deep_relative), str(link.parent))
    assert len(link_target) <= os.pathconf(str(p.worktree), "PC_PATH_MAX")
    os.symlink(link_target, str(link))
    alias = "tools/s/de" + _ZWNJ + "ep.py"
    monkeypatch.setattr(paths, "_folds", lambda root: False)
    with emulated_fs(lambda text: text.replace(_ZWNJ, "")):
        code, _out, err = _judged(p, alias, tool="Edit")
        _blocked(code, _out, err)
        assert "is a file the story's base holds" not in err, err
        _blocked(*_judged(p, alias))
        _put(p, _RUNNER)
        _allow(*_judged(p, _RUNNER, tool="Edit"))


def test_an_unmeasurable_component_is_answered_by_the_block(monkeypatch, tmp_path):
    """The path's own component cannot be lstat'ed at all, while ``stat``
    answers through the emulation: the identity question answers ``None``
    and the walk does not read the miss as absence — the Edit of the alias
    answers ``create_only`` (finding ORCH-657, the confirmation's part 1,
    case a; with the old answer of ``False`` the alias is allowed — break
    row B31)."""
    from vsdd.hooks import paths

    p = _project(tmp_path, "toolchain")
    alias = "tally/uni" + _ZWNJ + "ts.py"
    component = str(
        Path(os.path.realpath(str(p.worktree))) / "tally" / ("uni" + _ZWNJ + "ts.py")
    )
    real_lstat = os.lstat

    def refusing(path, *args, **kwargs):
        if os.fspath(path) == component:
            raise PermissionError(13, "Permission denied", component)
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, "lstat", refusing)
    with emulated_fs(lambda text: text.replace(_ZWNJ, "")):
        monkeypatch.setattr(paths, "_folds", lambda root: False)
        code, _out, err = _judged(p, alias, tool="Edit")
        _blocked(code, _out, err)
        assert "is a file the story's base holds" not in err, err


def test_the_component_memo_is_keyed_by_level_and_component(monkeypatch, tmp_path):
    """Two targets of one Bash call sharing a last component at two levels —
    ``tests/uni‌ts.py``, the story's own file, and ``tally/uni‌ts.py``, the
    alias of the base's file: the memo of the component's own lstat is keyed
    by the level and the component, so the second level is still asked and
    the call answers ``create_only`` (finding ORCH-657, the confirmation's
    part 2; keyed by the component alone the alias inherits the first
    level's answer and the call is allowed — break row B32)."""
    from vsdd.hooks import paths

    p = _project(tmp_path, "toolchain")
    tested = "tests/uni" + _ZWNJ + "ts.py"
    tallied = "tally/uni" + _ZWNJ + "ts.py"
    monkeypatch.setattr(paths, "_folds", lambda root: False)
    with emulated_fs(lambda text: text.replace(_ZWNJ, "")):
        _put(p, tested)  # the story's own file at the first level
        _blocked(*_judged_bash(p, f"printf x > {tested}; printf y > {tallied}"))
        _put(p, _RUNNER)
        _allow(*_judged(p, _RUNNER, tool="Edit"))


def test_an_unsearchable_directory_is_answered_by_the_block(tmp_path):
    """A base directory the caller may not search: ``os.path.exists`` of the
    base's file behind it answers False, and a create-only holder could
    overwrite it. Asked with ``lstat``, the unmeasurable path is the
    doubtful case, and the doubtful answers keep the block: the Bash
    restoration-and-write and the Edit answer ``create_only``, and the
    story's own runner passes (finding fix-create-own-file-r3-C1-2; red
    under the old existence test — break row B33)."""
    p = _project(tmp_path, "toolchain")
    tally = p.worktree / "tally"
    os.chmod(tally, 0o600)
    try:
        _blocked(*_judged_bash(p, "chmod 755 tally && printf x > tally/units.py"))
        _blocked(*_judged(p, "tally/units.py", tool="Edit"))
        _put(p, _RUNNER)
        _allow(*_judged(p, _RUNNER, tool="Edit"))
    finally:
        os.chmod(tally, 0o755)


def test_the_storys_own_fold_twin_is_blocked(monkeypatch, tmp_path):
    """A file the story made whose name equals a base entry only under the
    walls' fold — ``tally/Units.py`` beside the base's ``tally/units.py``,
    on a file system that folds nothing, the walls' fold off: the second
    Write and the Edit answer ``create_only``, for the fold is applied on
    every file system and the base holds a name of it too (finding
    fix-create-own-file-r2-C2-2; the page names the case). Where the file
    system itself folds the write onto the base's file — the twin is then
    that file, not a second one — the case cannot stand and is skipped."""
    from vsdd.hooks import paths

    p = _project(tmp_path, "toolchain")
    # The skip is decided before the first write (finding
    # fix-create-own-file-r3-C1-1): on a folding volume the twin already
    # answers as the base's own file, and the first Write would be judged
    # before the guard is reached.
    if paths._folds(p.root) or os.path.lexists(p.worktree / "tally" / "Units.py"):
        pytest.skip("the file system folds the twin onto the base's own file")
    _allow(*_judged(p, "tally/Units.py"))
    _put(p, "tally/Units.py")  # the tool wrote what the grant allowed
    # Where the file system folds the write itself, the twin stuck to the
    # base's file and no second file is there to pin: skipped as before
    # (the casefold_emul run reads this skip and is otherwise as plain).
    if not os.path.lexists(p.worktree / "tally" / "Units.py"):
        pytest.skip("the file system folds the twin onto the base's own file")
    monkeypatch.setattr(paths, "_folds", lambda root: False)
    _blocked(*_judged(p, "tally/Units.py"))
    code, _out, err = _judged(p, "tally/Units.py", tool="Edit")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err


def _product_with_accented_directory(root) -> None:
    """The sample whose base holds ``tally/café/units.py`` with the directory
    spelled NFC."""
    import unicodedata

    _product(root)
    d = root / "tally" / unicodedata.normalize("NFC", "café")
    d.mkdir(parents=True)
    (d / "units.py").write_text("ACC = 1\n", encoding="utf-8")


def test_a_base_directory_respelled_by_a_folding_system_stays_blocked(
    monkeypatch, tmp_path
):
    """A base DIRECTORY whose worktree listing spells it otherwise than the
    tree does — ``café`` NFC in the tree, NFD on disk, the walls' fold on:
    the miss of the directory component is no proof of absence, the fold is
    asked at a directory level too, and the Edit of the NFC spelling answers
    ``create_only`` (finding fix-create-own-file-r2-C2-1, part 5a). The
    story's own file still passes."""
    import unicodedata

    from vsdd.hooks import paths

    p = _project(tmp_path, "toolchain", product=_product_with_accented_directory)
    nfc = unicodedata.normalize("NFC", "café")
    nfd = unicodedata.normalize("NFD", "café")
    (p.worktree / "tally" / nfc).rename(p.worktree / "tally" / nfd)
    monkeypatch.setattr(paths, "_folds", lambda root: True)
    code, _out, err = _judged(p, f"tally/{nfc}/units.py", tool="Edit")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err
    _put(p, _RUNNER)
    _allow(*_judged(p, _RUNNER, tool="Edit"))


def _product_with_case_twin(root) -> None:
    """The sample whose base holds ``tally/Units2.py`` beside the ordinary
    ``tally/units.py``."""
    _product(root)
    (root / "tally" / "Units2.py").write_text("TWIN = 1\n", encoding="utf-8")


def test_a_fold_twin_by_case_of_the_base_stays_blocked(monkeypatch, tmp_path):
    """A base file whose worktree listing folds only by case — the tree's
    ``Units2.py`` listed ``units2.py``, the walls' fold on: the Edit of the
    listing's spelling and of any case spelling answer ``create_only``; the
    upper-case Edit is refused by the fold at the walk, not by a byte hit
    (finding fix-create-own-file-r2-C2-1, part 5b)."""
    from vsdd.hooks import paths

    p = _project(tmp_path, "toolchain", product=_product_with_case_twin)
    (p.worktree / "tally" / "Units2.py").rename(p.worktree / "tally" / "units2.py")
    monkeypatch.setattr(paths, "_folds", lambda root: True)
    code, _out, err = _judged(p, "tally/units2.py", tool="Edit")
    _blocked(code, _out, err)
    code, _out, err = _judged(p, "tally/UNITS2.py", tool="Edit")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err
    _blocked(*_judged(p, "tally/UNITS2.py"))
    _put(p, _RUNNER)
    _allow(*_judged(p, _RUNNER, tool="Edit"))


def test_the_missing_subtree_answer_fails_closed(monkeypatch, tmp_path):
    """The batch answers ``<base>:tally`` with nothing — the stand-in serves
    the true commit body and the true root tree, and `missing` for every
    prefix: the walk answers nothing for a target below the prefix, and the
    block stands, in the standing words (finding fix-create-own-file-r2-C2-1,
    guard 1; red first under break row B24, which answers False instead)."""
    from vsdd.hooks import gitfs

    p = _project(tmp_path, "toolchain")
    base = _recorded_base(p)
    base_body = subprocess.run(
        ["git", "-C", str(p.root), "cat-file", "commit", base],
        check=True, capture_output=True,
    ).stdout
    base_tree = _rev_parse(p, base + "^{tree}")
    root_tree_body = subprocess.run(
        ["git", "-C", str(p.root), "cat-file", "tree", base_tree],
        check=True, capture_output=True,
    ).stdout

    def frame(oid: str, kind: str, body: bytes) -> bytes:
        return (
            oid.encode() + b" " + kind.encode() + b" "
            + str(len(body)).encode() + b"\n" + body + b"\n"
        )

    def missing_sub(ctx, args, cwd, stdin=None):
        lines = [line for line in (stdin or b"").split(b"\n") if line]
        stream = bytearray(frame(base, "commit", base_body))
        stream += frame(base_tree, "tree", root_tree_body)
        for line in lines[2:]:
            stream += line + b" missing\n"
        return subprocess.CompletedProcess(args, 0, bytes(stream), b"")

    monkeypatch.setattr(gitfs, "git", missing_sub)
    code, _out, err = _judged(p, _BASE_SOURCE, tool="Edit")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" not in err, err
    _blocked(*_judged(p, _BASE_SOURCE))


# --- (x) the walk's own answers, driven over synthetic answers -----------------


def _hash_obj(kind: str, body: bytes) -> str:
    """The id an object of ``kind`` and ``body`` is named by, SHA-1, as the
    rule itself hashes (a copy of ``write_scopes._hashed``)."""
    import hashlib

    return hashlib.sha1(
        kind.encode() + b" " + str(len(body)).encode() + b"\0" + body
    ).hexdigest()


def _tree_body(entries: dict[bytes, tuple[str, str]]) -> bytes:
    """A tree body: ``<mode> <name>\\0<raw id>`` per entry, ordered by name."""
    body = b""
    for name, (mode, oid) in sorted(entries.items()):
        body += mode.encode() + b" " + name + b"\0" + bytes.fromhex(oid)
    return body


_IDENT = "a" * 40
_BLOB_UNITS = _hash_obj("blob", b"UNITS = 1\n")
_BLOB_KEEPER = _hash_obj("blob", b"KEEP = 1\n")


def _synthetic_walk(
    root_entries: dict[bytes, tuple[str, str]],
    subs: dict[str, tuple[str, str, bytes] | None],
    targets: list[str],
    same,
) -> dict[str, bool | None]:
    """One walk of a synthetic SHA-1 base: the commit and its root tree are
    built and hashed in the test, ``subs`` answers ``<base>:<prefix>`` —
    ``(oid, kind, body)`` or ``None`` — and the prefixes are computed by the
    rule's own ``_batch_requests``."""
    from vsdd.rules.write_scopes import _batch_requests, _walk_base_answers

    root_body = _tree_body(root_entries)
    root_oid = _hash_obj("tree", root_body)
    commit_body = b"tree " + root_oid.encode() + b"\n\na synthetic base\n"
    base = _hash_obj("commit", commit_body)
    payload, prefixes = _batch_requests(base, targets)
    assert payload
    answers = [(base, "commit", commit_body), (root_oid, "tree", root_body)]
    answers.extend(subs.get(prefix) for prefix in prefixes)
    return _walk_base_answers(answers, base, prefixes, targets, same)


def _NOT_THE_SAME(*arguments):
    return False


def test_the_walk_answers_every_none_its_docstring_lists():
    """One row for every ``None`` the walk's docstring lists — a missing
    subtree answer; a level whose hashed body does not parse; a commit with
    no tree line; a last component held as a tree and as a gitlink; an entry
    the identity question names the same file, at the last component and at
    a directory level; a miss the identity question cannot measure; a fold
    twin, by case and by normalisation; no identity question given — and,
    beside each, a plain new name that answers False where the identity says
    no (finding fix-create-own-file-r2-C2-1)."""
    from vsdd.rules.write_scopes import _walk_base_answers

    tally_tree_body = _tree_body({b"units.py": ("100644", _BLOB_UNITS)})
    tally_oid = _hash_obj("tree", tally_tree_body)

    # a missing subtree answer
    verdicts = _synthetic_walk(
        {b"tally": ("40000", tally_oid), b"keeper.py": ("100644", _BLOB_KEEPER)},
        {"tally": None},
        ["tally/units.py", "tally/own.py", "keeper.py", "walker.py"],
        _NOT_THE_SAME,
    )
    assert verdicts["tally/units.py"] is None
    assert verdicts["tally/own.py"] is None
    assert verdicts["keeper.py"] is True
    assert verdicts["walker.py"] is False

    # a level whose hashed body does not parse
    garbage = b"garbage-without-nul"
    garbage_oid = _hash_obj("tree", garbage)
    verdicts = _synthetic_walk(
        {b"tally": ("40000", garbage_oid), b"keeper.py": ("100644", _BLOB_KEEPER)},
        {"tally": (garbage_oid, "tree", garbage)},
        ["tally/units.py", "walker.py"],
        _NOT_THE_SAME,
    )
    assert verdicts["tally/units.py"] is None
    assert verdicts["walker.py"] is False

    # a commit with no tree line
    commit_body = b"author t <t@t> 0 +0000\n\nno tree line\n"
    base = _hash_obj("commit", commit_body)
    answers = [
        (base, "commit", commit_body),
        (_IDENT, "tree", _tree_body({})),
    ]
    verdicts = _walk_base_answers(answers, base, [], ["tally/units.py"], _NOT_THE_SAME)
    assert verdicts["tally/units.py"] is None

    # a last component held as a tree and as a gitlink
    empty_tree = _hash_obj("tree", b"")
    verdicts = _synthetic_walk(
        {
            b"units": ("40000", empty_tree),
            b"vendor": ("160000", _IDENT),
            b"keeper.py": ("100644", _BLOB_KEEPER),
        },
        {},
        ["units", "vendor", "keeper.py", "walker.py"],
        _NOT_THE_SAME,
    )
    assert verdicts["units"] is None
    assert verdicts["vendor"] is None
    assert verdicts["keeper.py"] is True
    assert verdicts["walker.py"] is False

    # an entry the identity question names the same file, at the last
    # component: the alias of the base's units.py
    root_entries = {b"tally": ("40000", tally_oid)}

    def last_component(level, entry, component):
        return level == ["tally"] and entry == "units.py" and component == "twin.py"

    verdicts = _synthetic_walk(
        root_entries,
        {"tally": (tally_oid, "tree", tally_tree_body)},
        ["tally/twin.py", "tally/other.py"],
        last_component,
    )
    assert verdicts["tally/twin.py"] is None
    assert verdicts["tally/other.py"] is False

    # ... and at a directory level: the alias of the base's tally
    def directory(level, entry, component):
        return level == [] and entry == "tally" and component == "ta-wing"

    verdicts = _synthetic_walk(
        root_entries,
        {"tally": (tally_oid, "tree", tally_tree_body)},
        ["ta-wing/units.py", "tools/own.py"],
        directory,
    )
    assert verdicts["ta-wing/units.py"] is None
    assert verdicts["tools/own.py"] is False

    # a miss the identity question cannot measure: it answers None for the
    # component's level, and the miss is no answer, not a proof of absence
    # (finding ORCH-657, the confirmation's part 1)
    def unmeasurable(level, entry, component):
        if level == ["tally"] and component == "twin.py":
            return None  # the file system says nothing for this component
        return False

    verdicts = _synthetic_walk(
        root_entries,
        {"tally": (tally_oid, "tree", tally_tree_body)},
        ["tally/twin.py", "tally/other.py"],
        unmeasurable,
    )
    assert verdicts["tally/twin.py"] is None
    assert verdicts["tally/other.py"] is False

    # a fold twin by case alone, and one by normalisation alone, with the
    # identity question answering `not the same`: the fold alone is no answer
    import unicodedata

    cafe_nfc = unicodedata.normalize("NFC", "café.py")
    cafe_nfd = unicodedata.normalize("NFD", "café.py")
    verdicts = _synthetic_walk(
        {
            b"tally": ("40000", tally_oid),
            cafe_nfc.encode(): ("100644", _BLOB_KEEPER),
        },
        {"tally": (tally_oid, "tree", tally_tree_body)},
        ["tally/UNITS.py", cafe_nfd, "zzz.py"],
        _NOT_THE_SAME,
    )
    assert verdicts["tally/UNITS.py"] is None
    assert verdicts[cafe_nfd] is None
    assert verdicts["zzz.py"] is False

    # no identity question given: every miss is no answer, fail closed
    verdicts = _synthetic_walk(
        root_entries,
        {"tally": (tally_oid, "tree", tally_tree_body)},
        ["tools/own.py", "tally/units.py"],
        None,
    )
    assert verdicts["tools/own.py"] is None
    assert verdicts["tally/units.py"] is True


# --- (xi) round six: the existence question follows links ---------------------


def test_a_write_through_the_storys_dangling_link_answers_as_the_base(tmp_path):
    """A dangling link the story made — ``tools/dangle.py ->
    nothere.py`` — names a free entry, and a write through it is a write of
    a free name: the Write of the link and a redirect through it answer
    exit 0 as on the base and the second round (finding
    fix-create-own-file-r3-C2-1; on the mark the ``lstat`` of the link
    itself read an existing entry and both calls answered ``create_only``
    where no ruling gave a refusal — break row B34 puts ``lstat`` back)."""
    p = _project(tmp_path, "toolchain")
    tools = p.worktree / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    os.symlink("nothere.py", tools / "dangle.py")
    _allow(*_judged(p, "tools/dangle.py"))
    _allow(*_judged_bash(p, "printf x > tools/dangle.py"))


def test_a_write_below_a_regular_file_answers_as_the_base(tmp_path):
    """A path below a regular file is a free name — a walk over a component
    that is no directory: the Write of ``tally/units.py/x.py`` and of
    ``tools/runner.py/x.py`` answers exit 0 as on the mark and on the base
    (finding fix-create-own-file-r3-C2-1, part 2: the
    ``NotADirectoryError`` half of the free set, reached by no test before;
    dropping it blocks both — break row B35)."""
    p = _project(tmp_path, "toolchain")
    _allow(*_judged(p, "tally/units.py/x.py"))
    _put(p, _RUNNER)  # the tool wrote what the grant allowed
    _allow(*_judged(p, "tools/runner.py/x.py"))


# --- (xiii) round two of the unit: a link whose target is absent --------------


def _product_with_base_link(root: Path) -> None:
    """The sample product, and a base that tracks a link whose target is
    absent: ``tally/baselink.py -> gone.py`` committed, ``gone.py`` never
    made (finding ORCH-855)."""
    _product(root)
    (root / "tally" / "baselink.py").symlink_to("gone.py")


def test_r2_a_base_held_dangling_link_is_refused_in_every_spelling(tmp_path):
    """A dangling link the story's BASE tracks — ``tally/baselink.py ->
    gone.py``, a 120000 entry of the base — is no free name because ``stat``
    cannot resolve it: the create-only question is asked of the name where
    the link stands, and the base holds an entry there. The Write, the
    redirect, ``rm``, ``git rm -f``, ``mv`` onto the name and ``ln -sf``
    answer ``create_only`` with the base-held words (exit 0 on the mark,
    the first round's reading; finding ORCH-855, ruling (R3); red on the
    mark in every spelling)."""
    p = _project(tmp_path, "toolchain", product=_product_with_base_link)
    assert (p.worktree / "tally" / "baselink.py").is_symlink()
    code, _out, err = _judged(p, "tally/baselink.py")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" in err, err
    _blocked(*_judged_bash(p, "printf x > tally/baselink.py"))
    _blocked(*_judged_bash(p, "rm tally/baselink.py"))
    _blocked(*_judged_bash(p, "git rm -f tally/baselink.py"))
    _put(p, _RUNNER)  # the story's own mover: a file of its own to move
    _blocked(*_judged_bash(p, "mv tools/runner.py tally/baselink.py"))
    _blocked(*_judged_bash(p, "ln -sf units.py tally/baselink.py"))


def test_r2_a_reviewers_write_through_a_dangling_link_is_refused(tmp_path):
    """A dangling link in the state directory, written through by a holder
    of ``reviews:create``: no story answers the link's name, so the
    question has no answer and the block keeps it — ``create_only`` where
    the mark allowed the write (finding ORCH-855, ruling (R3): no story, no
    recorded base, no answer; the fourteen reviewer cells go back)."""
    p = _project(tmp_path, "toolchain")
    reviews = p.root / ".factory" / "reviews"
    reviews.mkdir(parents=True, exist_ok=True)
    os.symlink("nowhere.md", reviews / "R-2.md")
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["cwd"] = str(p.root)
    payload["agent_type"] = "vsdd-factory:adversary"
    payload["tool_input"]["file_path"] = str(reviews / "R-2.md")
    _blocked(
        *helpers.run_hook(payload, "gate", entries=(_rule_row(),), env=base_env(p.root))
    )


def test_r2_the_storys_committed_dangling_link_stays_allowed(tmp_path):
    """The story's own dangling link, committed in the story's branch, is
    still the story's own: the base recorded is the commit the worktree was
    cut from, and it holds no entry at the link's name — the Write answers
    exit 0 after the commit as before it (ruling (R3) keeping (R2)'s
    cell)."""
    p = _project(tmp_path, "toolchain")
    tools = p.worktree / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    os.symlink("nothere.py", tools / "dangle.py")
    _allow(*_judged(p, "tools/dangle.py"))
    _git(p, "add", "-A")
    _git(p, "commit", "-qm", "the story's own link")
    _allow(*_judged(p, "tools/dangle.py", tool="Edit"))
    _allow(*_judged_bash(p, "printf x > tools/dangle.py"))


def test_r3_a_base_held_link_whose_target_the_story_made_is_refused(tmp_path):
    """A link the story's base tracks, whose target the story has made
    since — ``tally/baselink.py -> gone.py`` in the base, ``gone.py`` a
    file of the story's own — is no free name at the link's name: the base
    question is asked of the name where the link stands AND of the place it
    lands, and an entry at either holds. The Write, the redirect, ``rm``,
    ``git rm -f``, ``mv`` away, ``mv`` onto the name and ``ln -sf`` answer
    ``create_only`` with the base-held words (exit 0 on the mark; finding
    co-final-product-18-r2-C1-1: after ``printf x > tally/gone.py`` the
    mark's reading asked the base at the target alone, the entry at the
    link's name was missed, and a create-only caller could remove, move or
    re-point it — ORCH-855's harm in two steps; break row B39 limits the
    question to dangling links again)."""
    p = _project(tmp_path, "toolchain", product=_product_with_base_link)
    _put(p, "tally/gone.py")
    assert (p.worktree / "tally" / "baselink.py").is_symlink()
    code, _out, err = _judged(p, "tally/baselink.py")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" in err, err
    _blocked(*_judged_bash(p, "printf x > tally/baselink.py"))
    _blocked(*_judged_bash(p, "rm tally/baselink.py"))
    _blocked(*_judged_bash(p, "git rm -f tally/baselink.py"))
    _put(p, _RUNNER)  # the story's own mover: a file of its own to move
    _blocked(*_judged_bash(p, "mv tally/baselink.py tools/moved-away.py"))
    _blocked(*_judged_bash(p, "mv tools/runner.py tally/baselink.py"))
    _blocked(*_judged_bash(p, "ln -sf units.py tally/baselink.py"))


def test_r2_the_storys_own_dangling_link_rides_the_one_batch(tmp_path):
    """The story's own dangling link rides the call's one batch by the name
    where it stands: beside another target of the story's own, every
    spelling answers exit 0 — two own links named by one ``rm``, two
    redirects through own links, an own file and an own link, ``mv`` onto
    the own link the story committed — and a base-held dangling link named
    beside an own file keeps the base-held words (finding
    co-final-product-18-r2-C1-2; on the mark the listing spelled the link
    by its absent target, the name missed the one batch, the second git
    call spent the budget, and the answer was ``None`` — refused; break row
    B40 lists the link by its target again)."""
    p = _project(tmp_path / "own", "toolchain")
    tools = p.worktree / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    os.symlink("nothere1.py", tools / "d1.py")
    os.symlink("nothere2.py", tools / "d2.py")
    _allow(*_judged_bash(p, "rm tools/d1.py tools/d2.py"))
    _allow(*_judged_bash(p, "printf x > tools/d1.py; printf y > tools/d2.py"))
    _put(p, "tools/f1.py")
    _allow(*_judged_bash(p, "rm tools/f1.py tools/d2.py"))
    _put(p, _RUNNER)
    os.symlink("nothere3.py", tools / "committed.py")
    _git(p, "add", "-A")
    _git(p, "commit", "-qm", "the story's own link, committed")
    _allow(*_judged_bash(p, "mv tools/runner.py tools/committed.py"))
    q = _project(tmp_path / "held", "toolchain", product=_product_with_base_link)
    _put(q, "tally/own.py")
    code, _out, err = _judged_bash(q, "rm tally/own.py tally/baselink.py")
    _blocked(code, _out, err)
    assert "is a file the story's base holds" in err, err


def test_r2_a_hard_link_to_a_dangling_link_is_answered_by_the_block(tmp_path):
    """A hard link to the base-held link, under a name of the story's own:
    the two names share one link of the file system, and the answer is the
    block — ``create_only`` — for a link of more than one name is no file
    of one link. Beside the base's own name (``tally/twinlink.py``, whose
    level the identity question already answers ``None``) the story's own
    name in a directory the base holds nothing at — ``tools/sunklink.py``,
    whose link to ``gone.py`` dangles one directory higher — is answered by
    the block only where the link-count guard stands: the ``rm`` of it
    answers ``create_only`` under the guard and exit 0 without it (finding
    co-final-product-18-r2-C1-3; break row B41 drops the guard)."""
    p = _project(tmp_path, "toolchain", product=_product_with_base_link)
    os.link(
        p.worktree / "tally" / "baselink.py",
        p.worktree / "tally" / "twinlink.py",
        follow_symlinks=False,
    )
    code, _out, err = _judged(p, "tally/twinlink.py")
    _blocked(code, _out, err)
    _blocked(*_judged_bash(p, "rm tally/twinlink.py"))
    (p.worktree / "tools").mkdir(parents=True, exist_ok=True)
    os.link(
        p.worktree / "tally" / "baselink.py",
        p.worktree / "tools" / "sunklink.py",
        follow_symlinks=False,
    )
    code, _out, err = _judged(p, "tools/sunklink.py")
    _blocked(code, _out, err)
    _blocked(*_judged_bash(p, "rm tools/sunklink.py"))
