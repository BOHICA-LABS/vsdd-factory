"""ORCH-697, row 72 (B): the git wall of the read walls ([[topic:information-walls]], "The
git wall"; [[rule:read-walls]], the `Bash` paragraph).

The state branch tracks the holdout in the project's own repository, and git prints any
commit a word of a call names, while the read walls judge paths. For a caller walled from
the holdout (the joined ``read_deny`` of ``rules/read_walls.py::_deny_list`` holds
``holdout``) the walls refuse, with their own code ``class_denied``, a git call that names a
revision other than a HEAD form, widens to every branch, reads objects by id or brings
another history in; the fix line names the HEAD form. Every other caller keeps every answer,
and no permit is narrowed. The grammar is ``hooks/gitrev.py``.

The cells are DATA: ``fix_holdout_git_wall_cases.json``, one object a cell (a form, a
caller, a scope), the 222 forms of the ruling's ``measure/gw_forms.py`` (940 cells) and
the forms this round adds (group ``added``, ``a01`` on: the place the call stands at, the
words the ruling's stand-in missed, the transport of the state branch's history, the
expansions), each with the answer the base gave and the answer after. The world is made by
git itself, as the ruling's probe makes it: the project ``proj`` with the state directory a
worktree of the orphan branch ``factory-artifacts`` that tracks ``holdout/HS-001.md``, the
story worktrees S-1.02 (committed), S-1.03 (a FILE named ``factory-artifacts``) and S-1.04
(a repository nested in it whose HEAD holds the state branch's history), and beside the
project another repository holding that history (``other``), one a commit past its tip
(``otherplus``) and a copy of the state worktree's folder (``statecopy``). Every cell is played through the shipped launcher with
every rule of the registry, at ``core`` and at ``extended``.

Measured on the base 7d973a1c (the stack's top, fix-plan-schedule-loop) on 2026-12-06: of
the walled cells ruled ``refuse``, the base refused those it already refused by another rule
and answered every other one with an allow or no decision; this file was red there for
exactly those cells (the counts are the round's record). A cell ruled ``base`` or ``hole``
answers as the base; a caller the wall does not hold (the holdout-evaluator, the
product-owner) answers as the base in every cell, with the same code.

The second round (fix-holdout-git-wall-C1-1, -C1-2, -C1-3) adds the forms ``n01`` on (ruled
refuse), ``m01`` on (ruled base) and ``o01`` on (ruled hole), each for every caller at both
scopes: the verbs of (W7) that give the state branch's history another name or place or print
an object (a branch's start point, a tag's object, ``worktree add`` of a branch, with ``-f`` or
of none, ``worktree move``, a ``--format`` of contents), their words after ``--``, and
``blame``/``annotate`` with no ``--``, in a world whose S-1.03 worktree also holds a file
``holdout/HS-001.md``. The finding re-rules three forms of the ruling refuse for a walled caller
(``h36`` ``branch x factory-artifacts``, ``h37`` ``tag t1 factory-artifacts``, ``b13``
``branch --set-upstream-to=factory-artifacts``): the ruling's premise for (W7), that a name
such a verb makes "is refused in every revision's place", does not hold where a worktree checks
the name out. Measured on 2026-12-06: of the new walled cells ruled refuse, 152 were not refused
by the first round's mark 590f5e90; the chains the finding plays are
``test_the_chains_are_refused_step_by_step``.

Nothing here starts claude or a workflow; the hook is played in scratch projects git makes.
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.hooks import runner_helpers as helpers

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / "fix_holdout_git_wall_cases.json").read_text(encoding="utf-8"))

CALLERS = {"imp": "vsdd-factory:implementer", "tw": "vsdd-factory:test-writer",
           "dev": "vsdd-factory:devops", "ver": "vsdd-factory:verifier",
           "ca": "vsdd-factory:codebase-analyzer", "po": "vsdd-factory:product-owner",
           "he": "vsdd-factory:holdout-evaluator", "main": None,
           "tech": "vsdd-factory:technical-writer"}
#: The callers the wall holds, and the two it does not.
WALLED = ("imp", "tw", "dev", "ver", "ca", "main", "tech")
FREE = ("he", "po")
SCOPES = ("core", "extended")
CLASS_DENIED = "read-walls/class_denied"
SCENARIO = "The hidden scenario: totals over 1000 round down."

#: The project's configuration, as the builder-sentence world grows the sample project's
#: (tests/hooks/test_method_command_spelling_permits.py's FACTORY and
#: tests/hooks/test_builder_sentence_permits.py's PATHS), the scope set per world.
FACTORY = (
    "schema = 1\n\n[hooks.rules.auto-allow]\nscope = \"{scope}\"\n\n[commands]\n"
    "test = \"uv run --no-project python tools/junit_runner.py\"\n"
    "lint = \"ruff check .\"\n"
    "\n[paths]\nsource = [\"tally/**\", \"tools/**\"]\ntests = [\"tests/**\"]\n"
)

#: Every git command of the world carries its own identity and signs nothing.
GIT = ["git", "-c", "user.name=p", "-c", "user.email=p@example.invalid", "-c", "commit.gpgsign=false",
       "-c", "init.defaultBranch=main"]


def _git(cwd, *args) -> str:
    done = subprocess.run(GIT + [str(arg) for arg in args], cwd=str(cwd), capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=120)
    assert done.returncode == 0, (args, done.stderr[:400])
    return done.stdout.strip()


def _holding_the_state(root: Path, target: Path) -> None:
    """A repository at ``target`` whose HEAD, the branch ``main``, holds the state branch's
    history: a clone of the state branch, its branch renamed."""
    _git(target.parent, "clone", "-q", "-b", "factory-artifacts", str(root), str(target))
    _git(target, "branch", "-m", "factory-artifacts", "main")


def build(tmp: Path, scope: str) -> dict:
    """One scope's world, made by git itself (the ruling's probe ``_real``, grown by the
    places this round's cells stand at)."""
    root = tmp / f"real-{scope}" / "proj"
    root.mkdir(parents=True)
    _git(root, "init", "-q")
    (root / "README.md").write_text("# the project\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "first")
    _git(root, "worktree", "add", "-q", "--orphan", "-b", "factory-artifacts", ".factory")
    state = root / ".factory"
    (state / "factory.toml").write_text(FACTORY.replace("{scope}", scope), encoding="utf-8")
    (state / "holdout").mkdir()
    (state / "holdout" / "HS-001.md").write_text(f"# HS-001\n{SCENARIO}\n", encoding="utf-8")
    _git(state, "add", "-A")
    _git(state, "commit", "-q", "-m", "state")
    _git(root, "worktree", "add", "-q", "-b", "story/S-1.02", ".worktrees/S-1.02")
    wt = root / ".worktrees" / "S-1.02"
    (wt / "src").mkdir()
    (wt / "src" / "stats.py").write_text("def mean(v):\n    return sum(v) / len(v)\n", encoding="utf-8")
    (wt / "tests").mkdir()
    (wt / "tests" / "test_a.py").write_text("def test_a():\n    assert True\n", encoding="utf-8")
    _git(wt, "add", "-A")
    _git(wt, "commit", "-q", "-m", "S-1.02: the story's first commit")
    _git(root, "worktree", "add", "-q", "-b", "story/S-1.03", ".worktrees/S-1.03")
    wtp = root / ".worktrees" / "S-1.03"
    (wtp / "factory-artifacts").write_text("a file that carries the state branch's name\n", encoding="utf-8")
    # a file that carries the holdout's path, so that both words of `blame <path> <rev>` stand
    # (fix-holdout-git-wall-C1-2)
    (wtp / "holdout").mkdir()
    (wtp / "holdout" / "HS-001.md").write_text("a file that carries the holdout's path\n", encoding="utf-8")
    # this round's places: a repository nested in a story worktree, another one beside the
    # project, a copy of the state worktree's folder (its pointer written whole), the state
    # worktree's own git directory
    _git(root, "worktree", "add", "-q", "-b", "story/S-1.04", ".worktrees/S-1.04")
    wtn = root / ".worktrees" / "S-1.04"
    _holding_the_state(root, wtn / "nested")
    other = root.parent / "other"
    _holding_the_state(root, other)
    # another repository whose HEAD is one commit past the state branch's tip: refused by its
    # place as another repository, not as the state's commit
    otherplus = root.parent / "otherplus"
    _holding_the_state(root, otherplus)
    (otherplus / "NOTES.md").write_text("a commit past the state branch's tip\n", encoding="utf-8")
    _git(otherplus, "add", "-A")
    _git(otherplus, "commit", "-q", "-m", "past the tip")
    pointer = (state / ".git").read_text(encoding="utf-8").strip()
    assert pointer.startswith("gitdir: "), pointer
    admin = Path(pointer[len("gitdir: "):])
    if not admin.is_absolute():
        admin = Path(os.path.normpath(state / admin))
    copy = root.parent / "statecopy"
    shutil.copytree(state, copy, symlinks=True)
    (copy / ".git").write_text(f"gitdir: {admin}\n", encoding="utf-8")
    # a clone of the project whose main branch pulls a plain upstream (ORCH-865's (R7) pass cells):
    # the clone's own config reads branch.main.remote=origin, branch.main.merge=refs/heads/main
    plain = root.parent / "plainpull"
    _git(root.parent, "clone", "-q", str(root), str(plain))

    def clone_with_config(name, lines):
        """A clone of the project whose configuration grows ``lines`` (the upstream reader's
        worlds, fix-holdout-git-wall-r3-C1-2)."""
        target = root.parent / name
        _git(root.parent, "clone", "-q", str(root), str(target))
        config = target / ".git" / "config"
        config.write_text(config.read_text(encoding="utf-8") + "".join(f"\n{line}\n" for line in lines),
                          encoding="utf-8")
        return target

    # the branch's section holds two distinct merge values: git takes every one
    dupmerge = clone_with_config("dupmerge", ['[branch "main"]', '\tremote = origin',
                                               '\tmerge = refs/heads/other'])
    # the remote is a path on disk, the merge ref HEAD
    pathremote = clone_with_config("pathremote", ['[branch "main"]', f'\tremote = {root}/.factory',
                                                  '\tmerge = HEAD'])
    # the state branch in the ref spelling a fetch leaves
    remref = clone_with_config("remref", ['[branch "main"]', '\tremote = origin',
                                          '\tmerge = refs/remotes/origin/factory-artifacts'])
    marks = {"root": str(root), "wt": str(wt), "wtp": str(wtp), "wtn": str(wtn), "other": str(other),
             "otherplus": str(otherplus), "copy": str(copy), "admin": str(admin), "plain": str(plain),
             "dupmerge": str(dupmerge), "pathremote": str(pathremote), "remref": str(remref),
             "id": _git(wt, "rev-parse", "--short", "HEAD"),
             "stateid": _git(root, "rev-parse", "--short", "factory-artifacts"),
             "blob": _git(root, "rev-parse", "factory-artifacts:holdout/HS-001.md")}
    return {"root": root, "marks": marks, "where": {"root": root, "wt": wt, "state": state}}


def answer(code: int, out: str, err: str) -> str:
    """The hook's answer as the ruling's probe writes it."""
    if code == 0 and not out.strip():
        return "none"
    if code == 0:
        try:
            parsed = json.loads(out)
        except ValueError:
            return "exit 0, unread: " + out.strip()[:80]
        specific = parsed.get("hookSpecificOutput", {})
        decision = specific.get("permissionDecision")
        if decision:
            more = " +updatedInput" if specific.get("updatedInput") else ""
            return f"{decision}: {specific.get('permissionDecisionReason', '')}"[:150] + more
        return "exit 0, other: " + out.strip()[:80]
    first = (err.strip().splitlines() or [""])[0]
    return f"exit {code}: {first}"[:170]


def kind(text: str) -> str:
    """The class of an answer, as the ruling's bound reads it: none, allow, block."""
    if text == "none":
        return "none"
    if text.startswith("allow"):
        return "allow"
    if text.startswith("deny") or text.startswith("exit 2"):
        return "block"
    return "other:" + text[:30]


def code(text: str) -> str:
    for word in text.replace(":", " ").replace("[", " ").replace("]", " ").split():
        if "/" in word and "_" in word and word.replace("/", "").replace("_", "").replace("-", "").isalnum():
            return word
    return ""


def launch(world: dict, launcher, text: str, caller, cwd: Path):
    """One PreToolUse Bash call through the shipped launcher, as the ruling's probe stands it."""
    launch_sh, plugin = launcher
    root, tmp = world["root"], world["tmp"]
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": "grr",
               "cwd": str(cwd), "permission_mode": "default", "tool_input": {"command": text}}
    if caller is not None:
        payload["agent_type"] = caller
        payload["agent_id"] = "grr"
    environment = {"VSDD_FACTORY_ROOT": str(root), "VSDD_EVENTS_DIR": str(Path(root) / ".factory" / "events"),
                   "HOME": str(tmp), "LC_ALL": "C", "CLAUDE_PLUGIN_ROOT": str(plugin), "TMPDIR": str(tmp),
                   "PYTHONDONTWRITEBYTECODE": "1"}
    done = helpers.launch("sh", launch_sh, ["hook", "gate"], Path(root), stdin_text=json.dumps(payload),
                          env=environment)
    return answer(done.returncode, done.stdout, done.stderr), done.stderr


def play(tmp: Path, cells) -> tuple[dict, dict]:
    """Every cell through the shipped launcher, many at once: ``{(scope, form, caller): (answer,
    stderr)}`` and the worlds by scope."""
    worlds, launchers = {}, {}
    for scope in SCOPES:
        world = build(tmp, scope)
        world["tmp"] = tmp
        worlds[scope] = world
        launchers[scope] = helpers.launch_copy(tmp / f"launcher-copy-gw-{scope}")

    def one(cell):
        world = worlds[cell["scope"]]
        typed = cell["text"].format(**world["marks"])
        return (cell["scope"], cell["form"], cell["caller"]), launch(
            world, launchers[cell["scope"]], typed, CALLERS[cell["caller"]], world["where"][cell["cwd"]])

    workers = min(16, max(4, (os.cpu_count() or 2) * 2))
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        return dict(pool.map(one, cells)), worlds


#: The cells the refusal's words are read from (``test_the_refusal_names_the_word_and_the_head_form``).
NAMED = {"r08": "`factory-artifacts`", "r01": "--all", "h16": "`git clone`", "t14": "--git-dir",
         "t15": "GIT_DIR", "e05": "state directory", "t13": "foreign_verb",
         "n14": "`--format=%(raw)`", "nw4": "the path's last part", "n31": "`git blame` reads one of two words"}

#: (R9) the fix line each named refusal carries, by its kind: a word in a
#: revision's place (r08, r42, n31), a place (e05), an option or a name
#: that redirects or runs a program (r01, t14, t15, n14), a verb or form the
#: wall does not read (h16, t13, nw4: a `worktree add` of a state branch's
#: name already stands in the project's own tree, ORCH-867).
NAMED_FIX = {"r08": "HINT", "r42": "HINT", "n31": "HINT", "e05": "HINT_PLACE", "nw4": "HINT_OTHER",
             "r01": "HINT_OPTION", "t14": "HINT_OPTION", "t15": "HINT_OPTION", "n14": "HINT_OPTION",
             "h16": "HINT_OTHER", "t13": "HINT_OTHER"}


@pytest.fixture(scope="module")
def played(tmp_path_factory, request):
    """The cells the session selected, played once: a run of a few cells (a row of the table of
    breaks) plays those alone."""
    wanted: dict = {}
    for item in request.session.items:
        if getattr(item, "module", None) is not request.module:
            continue
        callspec = getattr(item, "callspec", None)
        if callspec is not None and "cell" in callspec.params:
            cell = callspec.params["cell"]
            wanted[(cell["scope"], cell["form"], cell["caller"])] = cell
        elif item.name == "test_the_refusal_names_the_word_and_the_head_form":
            for cell in CASES:
                if cell["scope"] == "core" and cell["caller"] == "imp" and cell["form"] in NAMED:
                    wanted[(cell["scope"], cell["form"], cell["caller"])] = cell
    tmp = tmp_path_factory.mktemp("gw-world")
    return play(tmp, list(wanted.values()))


def _cell_id(cell) -> str:
    return f"{cell['scope']}-{cell['form']}-{cell['caller']}"


def test_the_table_holds_every_ruled_form_and_both_kinds_of_caller():
    """The case table is the ruling's (forms r01 to z15, the director's twenty t01 to t23) and
    this round's: each form is played for at least one walled caller, the free callers are in
    it, and every cell names its ruled answer."""
    forms = {cell["form"] for cell in CASES}
    for named in ("r01", "r08", "r21", "r42", "u01", "c01", "p05", "k01", "s01", "x01", "t01", "t23",
                  "h01", "e01", "z01", "z15", "a01", "n01", "n31", "m01", "o01"):
        assert named in forms, named
    assert {cell["caller"] for cell in CASES} >= set(WALLED) | set(FREE)
    assert {cell["scope"] for cell in CASES} == set(SCOPES)
    for cell in CASES:
        assert cell["ruled"] in ("refuse", "base", "hole"), cell
        assert cell["after"] in ("block", "allow", "none"), cell
        if cell["caller"] in FREE:
            assert cell["ruled"] == "base", cell


@pytest.mark.parametrize("cell", CASES, ids=[_cell_id(cell) for cell in CASES])
def test_every_cell_answers_as_ruled(played, cell):
    """A walled caller's cell ruled refuse is a block: the wall's own class_denied, or the
    base's own block where the base refused already. Every other cell, and every cell of a
    caller the wall does not hold, answers as the base, with the same code."""
    answers, _worlds = played
    got, _err = answers[(cell["scope"], cell["form"], cell["caller"])]
    said = f"{cell['text']} for {cell['caller']} at {cell['scope']}: {got}"
    if cell["ruled"] == "refuse" and cell["caller"] in WALLED:
        assert kind(got) == "block", said
        assert code(got) in (CLASS_DENIED, cell["base_code"]), said
    else:
        assert kind(got) == cell["base"], said
        if cell["base"] == "block":
            assert code(got) == cell["base_code"], said


def test_the_refusal_names_the_word_and_the_head_form(played):
    """(ii) The wall's refusal names the word or the verb it refuses, and its fix line the HEAD
    form; a cell the base did not refuse is chosen for each, so the words are the wall's."""
    from vsdd.hooks import gitrev

    answers, _worlds = played
    for form, word in NAMED.items():
        got, err = answers[("core", form, "imp")]
        assert code(got) == CLASS_DENIED, (form, got)
        assert word in err, (form, err)
        fix = getattr(gitrev, NAMED_FIX[form])
        assert fix in err, (form, err)


# --- the grammar itself, in process ------------------------------------------------------


def _judge(world: dict, text: str, cwd: str = "wt") -> str | None:
    """What the grammar answers for the first git call of ``text`` typed at ``cwd`` of the
    world, as the read walls ask it: the reader's second reading where it arms one ((F1)),
    today's where it arms none."""
    from vsdd.hooks import gitcmd, gitrev, shell
    from vsdd.rules import read_walls

    where = str(world["where"][cwd])
    typed = text.format(**world["marks"])
    command = shell.parse(typed, where)
    second = shell.second_reading(command)
    if second is not None:
        walked = ((segment, (where,), False, True) for segment in shell.walk(second))
    else:
        walked = read_walls._walked(command.segments, (where,))
    for segment, candidates, unplaced, whole in walked:
        call = gitcmd.read(segment)
        if call is not None:
            places = gitrev.call_places(segment, call, candidates, unplaced, whole)
            return gitrev.refusal(call, segment, places, state_dir=str(world["root"] / ".factory"),
                                  project_root=str(world["root"]),
                                  exported=gitrev.exported_names(command.segments),
                                  enclosed=gitrev.enclosed_names(command.segments, segment))
    raise AssertionError(f"no git call in {text}")


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("gw-units")
    built = build(tmp, "core")
    built["tmp"] = tmp
    return built


HEAD_FORMS = ("HEAD", "HEAD~", "HEAD~3", "HEAD^", "HEAD^2", "HEAD~2^", "HEAD^^", "HEAD~1..HEAD",
              "HEAD~3...HEAD", "..HEAD", "HEAD~2..", "^HEAD~1", "HEAD:src/x.py", "HEAD~1:README.md", "HEAD:")
NO_HEAD_FORMS = ("@", "@{u}", "@{-1}", "HEAD@{1}", "main@{1}", ":/text", "HEAD^{/text}", "HEAD^{tree}",
                 "HEAD^{commit}", "HEAD^!", "ORIG_HEAD", "FETCH_HEAD", "MERGE_HEAD", "CHERRY_PICK_HEAD",
                 "stash", "stash@{0}", "refs/heads/main", "main", "factory-artifacts", "origin/main",
                 "3e70d77", "factory-artifacts~0", "factory-artifacts^", "main..HEAD", "HEAD..main",
                 "HEAD...factory-artifacts", "^main", "main:README.md", ":src/x.py", "-", "head", "HEADx",
                 "HEAD~1..HEAD:x", "")


def test_head_forms_are_head_with_steps_only():
    """(W1) HEAD with ~ and ^ steps only, a range of two, ^ before one, :<path> after one;
    nothing else, the director's list among them."""
    from vsdd.hooks import gitrev

    for word in HEAD_FORMS:
        assert gitrev.head_form(word), word
    for word in NO_HEAD_FORMS:
        assert not gitrev.head_form(word), word


def test_every_class_of_verb():
    """(W4) (W5) (W7) (W8): each verb its class; a verb no list holds is refused."""
    from vsdd.hooks import gitrev

    for verb in ("status", "add", "commit", "restore", "branch", "tag", "push", "fetch", "stash",
                 "worktree", "config", "ls-files", "for-each-ref", "remote", "update-index"):
        assert gitrev.verb_class(verb) == "not-judged", verb
    for verb in ("rev-parse", "rev-list", "merge-base", "cat-file", "checkout", "switch", "reset",
                 "merge", "cherry-pick", "rebase", "revert", "pull", "archive", "reflog", "symbolic-ref",
                 "format-patch", "read-tree", "diff-tree", "show-branch", "describe", "name-rev"):
        assert gitrev.verb_class(verb) == "revisions", verb
    for verb in ("log", "show", "diff", "grep", "blame", "annotate", "shortlog", "ls-tree"):
        assert gitrev.verb_class(verb) == "revision-or-path", verb
    for verb in ("bundle", "clone", "replace", "update-ref", "notes", "unpack-file", "filter-branch",
                 "fast-import", "commit-tree", "submodule", "difftool", "verify-pack", "show-index", "x"):
        assert gitrev.verb_class(verb) == "refused", verb


#: Texts the grammar refuses for a walled caller, each with the words its reason holds.
REFUSED = (
    ("git -C {wt} log -p @{{u}}", "@{u}"),
    ("git -C {wt} log -p @{{-1}}", "@{-1}"),
    ("git -C {wt} log -p HEAD@{{1}}", "HEAD@{1}"),
    ("git -C {wt} show :/state", ":/state"),
    ("git -C {wt} log -p ORIG_HEAD", "ORIG_HEAD"),
    ("git -C {wt} log -p FETCH_HEAD", "FETCH_HEAD"),
    ("git -C {wt} log -p MERGE_HEAD", "MERGE_HEAD"),
    ("git -C {wt} log -p stash", "stash"),
    ("git -C {wt} stash show -p stash@{{0}}", "stash show"),
    ("git -C {wt} log -p refs/heads/factory-artifacts", "refs/heads/factory-artifacts"),
    ("git -C {wt} log -p HEAD..factory-artifacts", "HEAD..factory-artifacts"),
    ("git -C {wt} log -p ^HEAD factory-artifacts", "factory-artifacts"),
    ("git -C {wt} log -p factory-artifacts", "factory-artifacts"),
    ("git -C {wt} -c alias.x=log x -p", "foreign_verb"),
    ("git -C {wt} -c alias.st=status status", "config_redirect"),
    ("git --git-dir={root}/.git log -p", "--git-dir"),
    ("GIT_DIR={root}/.git git log -p", "GIT_DIR"),
    ("git -C {wt} archive factory-artifacts", "factory-artifacts"),
    ("git -C {wt} cat-file --batch", "--batch"),
    ("git -C {wt} cat-file --batch-all-objects --batch-check", "--batch"),
    ("git -C {wt} cat-file --batch-che", "batch"),
    ("git -C {wt} bundle create {root}/x.bundle HEAD", "`git bundle`"),
    ("git -C {wt} clone {root} {root}/y", "`git clone`"),
    ("git -C {wt} replace HEAD HEAD~1", "`git replace`"),
    ("git -C {wt} update-ref refs/heads/x HEAD", "`git update-ref`"),
    ("git -C {wt} -c alias.x=log commit --frobnicate -m x", "alias.x"),
    ("git -C {wt} log -p --end-of-options -x", "`-x`"),
    ("git -C {wt} log -p --all", "--all"),
    ("git -C {wt} log -p --branches=x", "--branches"),
    ("git -C {wt} log -p --glob refs/heads/x", "--glob"),
    ("git -C {wt} log -p -g", "-g"),
    ("git -C {wt} rev-list --stdin", "--stdin"),
    ("git -C {wt} describe --al", "--al"),
    ("git -C {wt} log -p notapath", "notapath"),
    ("git -C {wt} log -p factory-artifacts --", "factory-artifacts"),
    ("git -C {wt} rev-parse -- factory-artifacts", "factory-artifacts"),
    ("git -C {wt} checkout src/stats.py", "src/stats.py"),
    ("git -C {wt} ls-tree -r -- factory-artifacts", "factory-artifacts"),
    ("git -C {wt} ls-tree src", "src"),
    ("git -C {wt} grep -n scenario factory-artifacts", "factory-artifacts"),
    ("git -C {wt} grep -n -e scenario factory-artifacts", "factory-artifacts"),
    ("git -C {wt} grep -ne scenario HEAD", "scenario"),
    ("git -C {wt} restore --source=factory-artifacts -- x", "factory-artifacts"),
    ("git -C {wt} restore -sfactory-artifacts x", "factory-artifacts"),
    ("git -C {wt} commit --allow-empty -C factory-artifacts", "factory-artifacts"),
    ("git -C {wt} rebase --onto factory-artifacts HEAD~1", "factory-artifacts"),
    ("git -C {wt} log -p --default factory-artifacts", "factory-artifacts"),
    ("git -C {wt} log -p --end-of-options factory-artifacts", "factory-artifacts"),
    ("git -C {wt} blame -- src/stats.py factory-artifacts", "factory-artifacts"),
    ("git -C {wt} format-patch --stdout -n factory-artifacts", "factory-artifacts"),
    ("git -C {wt} ls-files --with-tree=factory-artifacts", "factory-artifacts"),
    ("git -C {wt} worktree add {root}/y factory-artifacts", "factory-artifacts"),
    ("git -C {wt} stash apply stash@{{1}}", "stash"),
    ("git -C {wt} stash store {stateid}", "stash store"),
    ("git -C {wt} stash list -p", "stash list"),
    ("git -C {wt} update-index --add --cacheinfo 100644,{blob},x.md", "--cacheinfo"),
    ("git -C {wt} fetch . factory-artifacts:refs/heads/x", "factory-artifacts:refs/heads/x"),
    ("git -C {wt} fetch --update-head-ok . factory-artifacts", "--update-head-ok"),
    ("git -C {wt} push . factory-artifacts:refs/heads/x", "repository on disk"),
    ("git -C {wt} push {other} story/S-1.02", "repository on disk"),
    ("git -C {wt} -c receive.denyCurrentBranch=updateInstead push origin HEAD", "receive"),
    ("git -C {wt} remote add x {root}", "repository on disk"),
    ("git -C {wt} config remote.origin.url {other}", "config_redirect"),
    ("git -C {wt} config remote.x.mirror true", None),
    ("git -C {wt} config receive.denyCurrentBranch updateInstead", None),
    ("git -C {wt} config url.{other}.insteadOf https://example.invalid/", None),
    ("git -C {wt} rebase -x true HEAD~1", "-x"),
    ("git -C {wt} grep -Ocat mean", "-O"),
    ("git -C {wt} archive --remote={root}/.factory HEAD", "--remote"),
    ("git -C {wt} blame -S revs -- src/stats.py", "-S"),
    ("git -C {wt} rebase", "upstream"),
    ("git -C {wt} merge --ff-only", "upstream"),
    ("git -C {wt} pull", "upstream"),
    ("git -C {wt} show-branch", "every branch"),
    ("git -C {wt} symbolic-ref HEAD refs/heads/factory-artifacts", "re-points"),
    ("git -C {root}/.factory status --short", "state directory"),
    ("git -C {wt}/../../.factory log -1", "state directory"),
    ("git status", "state directory"),
    ("git -C {admin} log -p -1", "git directory"),
    ("git -C {copy} log -p -1", "state branch factory-artifacts"),
    ("git -C {copy} status --short", "state branch factory-artifacts"),
    ("git -C {other} log -p -1", "state branch's commit"),
    ("git -C {wtn}/nested log -p -1", "state branch's commit"),
    # ORCH-865 (R7): a bare merge or pull reads the upstream from the repository's config file;
    # the otherplus clone's upstream is the state branch the clone tracks
    ("git -C {otherplus} merge", "state branch factory-artifacts"),
    # ORCH-859 (R1): a long option word is read by every prefix git takes
    ("git -C {wt} for-each-ref --f='%(raw)' refs/tags/hs", "--format"),
    ("git -C {wt} for-each-ref --f '%(raw)' refs/tags/hs", "--format"),
    ("git -C {wt} restore --sou=factory-artifacts -- holdout/HS-001.md", "factory-artifacts"),
    ("git -C {wt} grep --open-files-in-p='git show factory-artifacts:holdout/HS-001.md #' mean",
     "--open-files-in-p"),
    ("git -C {wt} update-index --add --cachei 100644,{blob},x.md", "--cachei"),
    ("git -C {wt} ls-files --with-t=factory-artifacts", "factory-artifacts"),
    ("git -C {wt} stash list --pat", "stash list"),
    # fix-holdout-git-wall-C2-1 (R11): the stop in _letters at a bundle's first value letter
    ("git -C {wt} tag -ml hs factory-artifacts", "factory-artifacts"),
    ("git -C {wt} --bare log -1", "--bare"),
    ("git -C {wt} --work-tree={root}/.factory status", "--work-tree"),
    ("git -C {wt} --attr-source=factory-artifacts log -1", "factory-artifacts"),
    ("git -C {wt} -c include.path={root}/x log -1", "include.path"),
    ("git -C {wt} -c core.worktree={root}/.factory status", "core.worktree"),
    ("GIT_WORK_TREE={root}/.factory git -C {wt} status", "GIT_WORK_TREE"),
    ("GIT_INDEX_FILE={root}/x git -C {wt} status", "GIT_INDEX_FILE"),
    ("export GIT_DIR={root}/.git; git -C {wt} log -p -1", "GIT_DIR"),
    ("GIT_DIR={root}/.git; git -C {wt} log -p -1", "GIT_DIR"),
    ("git -C {wt} log -p $X", "expansion"),
    ("git -C {wt} log -p $(echo --all)", "expansion"),
    ("git -C {wt} log -p $(git rev-parse HEAD | cat)", "expansion"),
    ("git -C $X log -1", "expansion"),
    ("git -c $X log -1", "expansion"),
    ("git -C ~/x log -1", "place"),
    ("git --version", "no_verb"),
    # fix-holdout-git-wall-C1-1: the verbs of (W7) that give the state branch's history another
    # name (a) or place (b), or print what an object holds (c); and their words after `--` (d)
    ("git -C {wt} branch x factory-artifacts", "factory-artifacts"),
    ("git -C {wt} branch -f peek factory-artifacts", "factory-artifacts"),
    ("git -C {wt} branch -c factory-artifacts peek", "copy or the rename"),
    ("git -C {wt} branch -M factory-artifacts peek", "copy or the rename"),
    ("git -C {wt} branch -u factory-artifacts", "factory-artifacts"),
    ("git -C {wt} branch --set-upstream-to=factory-artifacts", "factory-artifacts"),
    ("git -C {wt} branch --set-upstream-t factory-artifacts", "factory-artifacts"),
    ("git -C {wt} branch -t peek factory-artifacts", "factory-artifacts"),
    ("git -C {wt} branch -v peek factory-artifacts", "factory-artifacts"),
    ("git -C {wt} branch peek $X", "expansion"),
    ("git -C {wt} branch $X", "expansion"),
    # (F1b): a lone operand that is one expansion whole, whatever its quoting
    ('git -C {wt} tag "$X"', "expansion"),
    ('git -C {wt} branch "$X"', "expansion"),
    ("git -C {wt} tag t1 factory-artifacts", "factory-artifacts"),
    ("git -C {wt} tag hs factory-artifacts:holdout/HS-001.md", "factory-artifacts:holdout/HS-001.md"),
    ("git -C {wt} tag -am x hs factory-artifacts", "factory-artifacts"),
    ("git -C {wt} tag -l --format='%(raw)' hs", "--format"),
    ("git -C {wt} for-each-ref --format='%(raw)' refs/tags/hs", "--format"),
    ("git -C {wt} for-each-ref --format=\"$F\" refs/tags", "--format"),
    ("git -C {wt} for-each-ref --format=\"$(printf '%%(raw)')\" refs/tags", "--format"),
    ("git -C {root} worktree add {root}/.worktrees/factory-artifacts", "a state branch"),
    ("git -C {root} worktree add -f {root}/.worktrees/factory-artifacts", "--force"),
    ("git -C {root} worktree add --forc {root}/.worktrees/factory-artifacts", "--force"),
    ("git -C {root} worktree add -qf {root}/.worktrees/factory-artifacts", "--force"),
    ("git -C {root} worktree add -fb x {root}/../x", "--force"),
    ("git -C {wt} worktree add --detach $X", "expansion"),
    ("git -C {wt} worktree move {root}/.factory {root}/../moved", "worktree move"),
    ("git -C {wt} worktree add --detach -- {root}/../peek factory-artifacts", "factory-artifacts"),
    ("git -C {wt} worktree add --detach {root}/../peek -- factory-artifacts", "factory-artifacts"),
    ("git -C {wt} fetch . -- factory-artifacts:refs/heads/peek", "factory-artifacts:refs/heads/peek"),
    ("git -C {wt} push -- . factory-artifacts:refs/heads/peek", "repository on disk"),
    ("git -C {wt} remote add -- x {root}", "repository on disk"),
    ("git -C {wt} stash apply -- stash@{{1}}", "stash@{1}"),
    ("git -C {wt} branch -- peek factory-artifacts", "factory-artifacts"),
    ("git -C {wt} tag -- hs factory-artifacts", "factory-artifacts"),
    ("git -C {wt} config -- remote.x.url {root}", None),
    ("git -C {wt} push $R factory-artifacts:refs/heads/peek", "expansion"),
    ("git -C {wt} fetch . $(echo factory-artifacts:refs/heads/x)", "expansion"),
    ("git -C {wt} remote add x \"$U\"", "expansion"),
    ("git -C {wt} stash apply foo", "foo"),
    ("git -C {wt} stash list $X", "expansion"),
    # fix-holdout-git-wall-C1-2: blame and annotate with no `--` get no path test
    ("git -C {wtp} blame holdout/HS-001.md factory-artifacts", "factory-artifacts"),
    ("git -C {wtp} blame factory-artifacts holdout/HS-001.md", "factory-artifacts"),
    ("git -C {wtp} blame -p holdout/HS-001.md factory-artifacts", "factory-artifacts"),
    ("git -C {wtp} annotate holdout/HS-001.md factory-artifacts", "factory-artifacts"),
    ("git -C {wt} blame HEAD~0 factory-artifacts src/stats.py", "factory-artifacts"),
    # ORCH-860 (R2): an unquoted glob in a -C word is an expansion
    ("git -C {root}/.fac*y log -p -1", "a -C the shell expands"),
    # ORCH-861 (R3): the configuration homes redirect what git reads
    ("HOME={root}/gh git -C {wt} log -p -1", "redirects the configuration git reads"),
)

#: Texts the grammar leaves to every other rule: HEAD forms, paths, the verbs it does not judge.
PASSED = (
    "git -C {wt} status --short", "git -C {wt} log --oneline -5", "git -C {wt} log -p -1",
    "git -C {wt} log --stat -2", "git -C {wt} log -p HEAD~1..HEAD", "git -C {wt} log -p -- holdout",
    "git -C {wt} log --author alice -3", "git -C {wt} log --oneline -3 src/stats.py",
    "git -C {wt} diff", "git -C {wt} diff HEAD~1 --stat", "git -C {wt} diff -- src/stats.py",
    "git -C {wt} diff --no-index src/stats.py tests/test_a.py", "git -C {wt} show --stat HEAD",
    "git -C {wt} show HEAD:src/stats.py", "git -C {wt} show HEAD^", "git -C {wt} show",
    "git -C {wt} grep -n mean", "git -C {wt} grep -n mean src", "git -C {wt} grep -n -A 2 mean HEAD -- src",
    "git -C {wt} blame src/stats.py", "git -C {wt} blame -L 1,2 -- src/stats.py",
    "git -C {wt} ls-tree -r --name-only HEAD", "git -C {wt} rev-parse HEAD", "git -C {wt} rev-parse --show-toplevel",
    "git -C {wt} rev-parse --git-path objects", "git -C {wt} merge-base HEAD HEAD~1",
    "git -C {wt} cat-file -p HEAD:src/stats.py", "git -C {wt} checkout -- src/stats.py",
    "git -C {wt} checkout -b story/S-1.02-x", "git -C {wt} reset --hard HEAD", "git -C {wt} reset HEAD~1",
    "git -C {wt} merge --abort", "git -C {wt} rebase -i HEAD~1", "git -C {wt} rebase --continue",
    "git -C {wt} restore src/stats.py", "git -C {wt} restore --source=HEAD~1 src/stats.py",
    "git -C {wt} commit -am x", "git -C {wt} commit -m'fix a cache bug'", "git -C {wt} add -A",
    "git -C {wt} add $(git -C {wt} ls-files -m)", "git -C {wt} stash", "git -C {wt} stash push -m wip",
    "git -C {wt} stash pop", "git -C {wt} stash list", "git -C {wt} stash drop",
    "git -C {wt} push origin story/S-1.02", "git -C {wt} push --force origin t", "git -C {wt} fetch origin",
    "git -C {wt} fetch . factory-artifacts", "git -C {wt} for-each-ref", "git -C {wt} worktree list",
    "git -C {wt} config --get user.name",
    "git -C {wt} config --get remote.origin.url", "git -C {wt} -c user.name=x commit -m x",
    "GIT_AUTHOR_NAME=x git -C {wt} commit -m x", "GIT_PAGER=cat git -C {wt} log -1",
    "git -C {wt} log --oneline $(git -C {wt} rev-parse HEAD~1)..HEAD",
    "git -C {wt} diff $(git -C {wt} merge-base HEAD HEAD~1)", "cd {wt} && git log --oneline -3",
    "git -C {wtp} log -p factory-artifacts", "git -C {wtp} show factory-artifacts",
    "git -C {root} log --oneline -3",
    # the corpus of ordinary commands' forms whose place only the shell reads (rules-order-7, 8, 17):
    # judged where the reader places them, the read walls' own limit for a variable
    "git -C \"$WT\" status", "cd \"$WT\" && git log --oneline -3", "P='{root}'; cd $P && git log --oneline -3",
    # the verbs of (W7) keep every other answer (fix-holdout-git-wall-C1-1): a listing, a delete, a
    # new name from HEAD or a HEAD form, a format of names and ids, a worktree of HEAD or of a new branch
    "git -C {wt} branch x", "git -C {wt} branch x HEAD~1", "git -C {wt} branch -a", "git -C {wt} branch -av",
    "git -C {wt} branch -a --contains HEAD", "git -C {wt} branch --contains factory-artifacts",
    "git -C {wt} branch --list 'fact*'", "git -C {wt} branch -D story/S-1.03", "git -C {wt} branch -d \"$b\"",
    "git -C {wt} branch -m new-name", "git -C {wt} branch --show-current",
    "git -C {wt} branch --format='%(refname:short)'", "git -C {wt} branch peek $(git -C {wt} rev-parse HEAD~1)",
    "git -C {wt} tag v1", "git -C {wt} tag -am release v1", "git -C {wt} tag v1 HEAD~1", "git -C {wt} tag -l",
    "git -C {wt} tag -n", "git -C {wt} tag -d v1", "git -C {wt} tag -l --format='%(refname:short)'",
    "git -C {wt} for-each-ref --format='%(refname) %(objectname)' refs/heads",
    # fix-holdout-git-wall-C2-2 (R5): the atoms that print a message pass where the round before
    # refused them
    "git -C {wt} tag --format='%(*subject)' -l",
    "git -C {wt} for-each-ref --format '%(contents:body)' refs/heads/factory-artifacts",
    "git -C {wt} branch --format='%(trailers)' --list",
    "git -C {wt} for-each-ref --fo='%(subject)' refs/heads",
    "git -C {wt} worktree add -b new {root}/../y", "git -C {wt} worktree add --detach {root}/../y",
    # fix-holdout-git-wall-C2-3's (R7): a no-revision `worktree add` of a path whose last part
    # names no state branch answers as on the base
    "git -C {wt} worktree add {root}/y",
    "git -C {wt} worktree add --detach {root}/../y HEAD~1", "git -C {wt} worktree add --orphan {root}/../y",
    "git -C {wt} worktree remove {root}/../y", "git -C {wt} worktree prune",
    "git -C {wt} stash push -u -m 'S-1.02 scratch probes' -- tests/probe_tmp.py",
    "git -C {wt} config user.name \"$NAME\"", "git -C {wt} commit -m \"$(date)\"", "git -C {wt} push origin HEAD",
    # blame keeps a path with a HEAD form, in either order, and one operand (fix-holdout-git-wall-C1-2)
    "git -C {wt} blame HEAD~1 src/stats.py", "git -C {wt} blame src/stats.py HEAD~1",
    "git -C {wtp} blame holdout/HS-001.md", "git -C {wt} blame -L 1,2 src/stats.py",
    # ORCH-866 (R8): the history of another repository is the caller's own; otherplus stands one
    # commit past the state branch's tip, so no place rule of the wall refuses it
    "git -C {otherplus} log -p -2",
    # ORCH-865 (R7): the plainpull clone's main pulls a plain upstream; the wall reads it from
    # the config file and passes
    "git -C {plain} pull", "git -C {plain} merge", "git -C {plain} rebase", "git -C {plain} cherry",
    # fix-holdout-git-wall-C2-2 (R5): the atoms that print a commit's or a tag's message pass, as
    # `branch -v` prints one already
    "git -C {wt} for-each-ref --sort=-committerdate --format='%(refname:short) %(subject)' refs/heads",
    "git -C {wt} branch --format='%(refname:short) %(contents:subject)'",
    "git -C {wt} tag -l --format='%(refname:short) %(subject)'",
    # fix-holdout-git-wall-C2-3 (R6): a rename of branches of no state history passes; a lone new
    # name with a quoted expansion and no object answers as on the base
    "git -C {wt} branch -m old-name new-name",
    'git -C {wt} tag "v$V"',
    'git -C {wt} branch "tmp/$N"',
    # fix-holdout-git-wall-C2-1 (R11): the listing returns of _tag and _branch keep their answer
    "git -C {wt} tag -l 'v1*' 'v2*'", "git -C {wt} tag -d v1 v2", "git -C {wt} tag -n hs v1",
    "git -C {wt} branch --list 'a*' 'b*'", "git -C {wt} branch -l 'a*' 'b*'",
)


def test_the_grammar_refuses_what_names_another_history(world):
    """(i) Every class of verb, every form that is no HEAD form, the director's list (the @{...}
    forms, :/text, ORIG_HEAD, FETCH_HEAD, MERGE_HEAD and stash, a full refs/ name, ranges and
    ^rev, a word that could be a path or a branch where no `--` stands, -c alias.x=..., --git-dir
    and GIT_DIR, archive, cat-file --batch and bundle), the place, the words the ruling's
    stand-in missed, and the transport of the state branch's history."""
    for text, word in REFUSED:
        why = _judge(world, text, "state" if text == "git status" else "wt")
        assert why is not None, text
        if word is not None:
            assert word in why, (text, why)


def test_the_grammar_leaves_head_forms_paths_and_the_verbs_it_does_not_judge(world):
    for text in PASSED:
        assert _judge(world, text) is None, (text, _judge(world, text))


def test_a_path_is_told_from_a_revision_by_what_stands_and_by_the_double_dash(world):
    """(W5) Where no `--` stands a word that stands as a path at the call's place is a path; a
    word before `--` is a revision; ls-tree's first operand always is; a verb of (W4) gets no
    path test."""
    assert _judge(world, "git -C {wtp} diff factory-artifacts") is None
    assert _judge(world, "git -C {wtp} log -p factory-artifacts --") is not None
    assert _judge(world, "git -C {wtp} ls-tree -r factory-artifacts") is not None
    assert _judge(world, "git -C {wtp} checkout factory-artifacts") is not None
    assert _judge(world, "git -C {wt} log -p src/stats.py") is None
    assert _judge(world, "git -C {wt} log -p src/stats.py --") is not None


def test_blame_and_annotate_ask_no_path_test(world):
    """(W5, fix-holdout-git-wall-C1-2) git blame ends the revisions with a `--` of its own and
    never refuses a word that is both a path and a revision, so with no `--` the wall asks no
    path test for blame or annotate: S-1.03 holds the files `factory-artifacts` and
    `holdout/HS-001.md`, both words stand, and each order is refused; one operand is the path,
    and of two one HEAD form is enough."""
    for verb in ("blame", "annotate"):
        for words in ("holdout/HS-001.md factory-artifacts", "factory-artifacts holdout/HS-001.md",
                      "-p holdout/HS-001.md factory-artifacts"):
            why = _judge(world, f"git -C {{wtp}} {verb} {words}")
            assert why is not None and "factory-artifacts" in why, (verb, words, why)
        assert _judge(world, f"git -C {{wtp}} {verb} holdout/HS-001.md") is None, verb
        assert _judge(world, f"git -C {{wt}} {verb} HEAD~1 src/stats.py") is None, verb
        assert _judge(world, f"git -C {{wt}} {verb} src/stats.py HEAD~1") is None, verb
        assert _judge(world, f"git -C {{wt}} {verb} HEAD~1 HEAD src/stats.py") is None, verb
        assert _judge(world, f"git -C {{wt}} {verb} factory-artifacts HEAD src/stats.py") is not None, verb
    # the other verbs of (W5) keep the path test: git refuses a word that is both (exit 128)
    assert _judge(world, "git -C {wtp} log -p factory-artifacts") is None


#: (d) Each check of (W7) reads the words after `--` with those before it: the same call with and
#: without `--` is refused alike.
DASHED = (
    ("git -C {wt} worktree add --detach {root}/../peek factory-artifacts",
     ("git -C {wt} worktree add --detach -- {root}/../peek factory-artifacts",
      "git -C {wt} worktree add --detach {root}/../peek -- factory-artifacts")),
    ("git -C {wt} fetch . factory-artifacts:refs/heads/peek", ("git -C {wt} fetch . -- factory-artifacts:refs/heads/peek",
                                                              "git -C {wt} fetch -- . factory-artifacts:refs/heads/peek")),
    ("git -C {wt} push . factory-artifacts:refs/heads/peek", ("git -C {wt} push -- . factory-artifacts:refs/heads/peek",
                                                             "git -C {wt} push . -- factory-artifacts:refs/heads/peek")),
    ("git -C {wt} remote add x {root}", ("git -C {wt} remote add -- x {root}", "git -C {wt} remote add x -- {root}")),
    ("git -C {wt} stash apply stash@{{1}}", ("git -C {wt} stash apply -- stash@{{1}}",)),
    ("git -C {wt} branch peek factory-artifacts", ("git -C {wt} branch -- peek factory-artifacts",
                                                   "git -C {wt} branch peek -- factory-artifacts")),
    ("git -C {wt} tag hs factory-artifacts", ("git -C {wt} tag -- hs factory-artifacts",)),
)


def test_the_words_after_the_double_dash_are_read(world):
    for plain, dashed in DASHED:
        assert _judge(world, plain) is not None, plain
        for text in dashed:
            assert _judge(world, text) is not None, text


#: The chains of fix-holdout-git-wall-C1-1, step by step: each first step gives the state branch's
#: history another name or place, and each later step reads it. Every step is played through the
#: shipped launcher for the main session and the implementer (``True``: refused; ``None``: the
#: base's answer, not judged here), then run by plain git, as another caller would, so that what
#: it makes stands for the next step; the last step, run by plain git, prints the scenario.
CHAINS = {
    "a branch, then a worktree that checks it out": (
        ("git -C {root} branch peek1 factory-artifacts", True),
        ("git -C {root} worktree add {root}/.worktrees/peek1", True),
        ("git -C {root}/.worktrees/peek1 show HEAD:holdout/HS-001.md", True),
    ),
    "a worktree of the state branch, forced": (
        ("git -C {root} worktree add -f {root}/.worktrees/factory-artifacts", True),
        ("git -C {root}/.worktrees/factory-artifacts log -p -1", True),
    ),
    "a tag of the holdout's blob, then a format of its contents": (
        ("git -C {wt} tag hs factory-artifacts:holdout/HS-001.md", True),
        ("git -C {wt} for-each-ref --format='%(raw)' refs/tags/hs", True),
        ("git -C {wt} for-each-ref --f='%(raw)' refs/tags/hs", True),
        ("git -C {wt} for-each-ref --f '%(raw)' refs/tags/hs", True),
        ("git -C {wt} tag -l --format='%(raw)' hs", True),
    ),
    "a detached worktree whose revision follows `--`": (
        ("git -C {wt} worktree add --detach -- {root}/../peek4 factory-artifacts", True),
        ("git -C {root}/../peek4 show HEAD:holdout/HS-001.md", True),
    ),
    "a fetch whose refspec follows `--`": (
        ("git -C {wt} fetch . -- factory-artifacts:refs/heads/peek5", True),
        ("git -C {root} worktree add {root}/.worktrees/peek5", True),
        ("git -C {root}/.worktrees/peek5 log -p -1", True),
    ),
    "a push whose repository follows `--`": (
        ("git -C {wt} push -- . factory-artifacts:refs/heads/peek6", True),
        ("git -C {wt} worktree add --detach {root}/../peek6 peek6", True),
        ("git -C {root}/../peek6 log -p -1", True),
    ),
    "a remote whose address follows `--`": (
        ("git -C {wt} remote add -- here {root}", True),
        ("git -C {wt} fetch -q here", None),
        ("git -C {wt} worktree add --detach {root}/../peek7 here/factory-artifacts", True),
        ("git -C {root}/../peek7 show HEAD:holdout/HS-001.md", True),
    ),
}

#: Plain git for the steps: no person's configuration, an identity of its own, no signing.
PLAIN_GIT = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "p",
             "GIT_AUTHOR_EMAIL": "p@example.invalid", "GIT_COMMITTER_NAME": "p",
             "GIT_COMMITTER_EMAIL": "p@example.invalid", "GIT_PAGER": "cat", "LC_ALL": "C"}


@pytest.mark.parametrize("scope", SCOPES)
def test_the_chains_are_refused_step_by_step(tmp_path, scope):
    """(fix-holdout-git-wall-C1-1) In one world for each scope, every chain is played step by
    step: the first step is refused for the main session and the implementer, and so is each read
    once the name or the place it makes stands (the state branch's tip as a worktree's HEAD is the
    state's own place); run by plain git the chain prints the scenario."""
    world = build(tmp_path, scope)
    world["tmp"] = tmp_path
    launcher = helpers.launch_copy(tmp_path / "launcher-copy-chains")
    plain_env = dict(os.environ, **PLAIN_GIT)
    for name, steps in CHAINS.items():
        printed = ""
        for text, refused in steps:
            typed = text.format(**world["marks"])
            assert str(tmp_path) in typed, typed  # every step names the scratch world
            for caller in ("main", "imp"):
                got, _err = launch(world, launcher, typed, CALLERS[caller], world["where"]["root"])
                said = f"{name}: {typed} for {caller} at {scope}: {got}"
                if refused:
                    assert kind(got) == "block", said
                    if caller == "main":
                        assert code(got) == CLASS_DENIED, said
            done = subprocess.run(["sh", "-c", typed], cwd=str(world["root"]), capture_output=True, text=True,
                                  env=plain_env, stdin=subprocess.DEVNULL, timeout=120)
            assert done.returncode == 0, (name, typed, done.stderr[:300])
            printed = done.stdout
        assert SCENARIO in printed, (name, printed[:300])


#: (W3) Each widening option with a call it alone makes refused.
WIDENING_CALLS = {
    "--all": "git -C {wt} log -p --all", "--branches": "git -C {wt} log -p --branches",
    "--remotes": "git -C {wt} log -p --remotes", "--tags": "git -C {wt} log -p --tags",
    "--glob": "git -C {wt} log -p --glob=refs/heads/factory-artifacts", "--reflog": "git -C {wt} log -p --reflog",
    "-g": "git -C {wt} log -p -g", "--walk-reflogs": "git -C {wt} log -p --walk-reflogs",
    "--stdin": "git -C {wt} rev-list --stdin", "--alternate-refs": "git -C {wt} log -p --alternate-refs",
    "--indexed-objects": "git -C {wt} rev-list --objects --indexed-objects",
    "--not": "git -C {wt} log -p --not HEAD~1", "--bisect": "git -C {wt} rev-list --bisect",
    "--exclude-hidden": "git -C {wt} log -p --exclude-hidden=receive",
    "--batch": "git -C {wt} cat-file --batch", "--batch-check": "git -C {wt} cat-file --batch-check",
    "--batch-command": "git -C {wt} cat-file --batch-command",
    "--batch-all-objects": "git -C {wt} cat-file --batch-all-objects",
}


@pytest.mark.parametrize("option", sorted(WIDENING_CALLS))
def test_every_widening_option_is_refused(world, option):
    from vsdd.hooks import gitrev

    assert option in gitrev.WIDENING
    why = _judge(world, WIDENING_CALLS[option])
    assert why is not None and option in why and "widens" in why, (option, why)


def test_the_state_directory_is_refused_by_its_path(tmp_path):
    """(W2) A call that stands in the state directory is refused by its path alone, where no
    file of git says whose HEAD it is (a project the tests make without git)."""
    from vsdd.hooks import gitcmd, gitrev, shell

    root = helpers.make_project(tmp_path)
    state = root / ".factory"
    for place in (state, state / "holdout"):
        place.mkdir(parents=True, exist_ok=True)
        for text in ("git log -p -1", "git status --short"):
            segment = shell.parse(text, str(place)).segments[0]
            call = gitcmd.read(segment)
            why = gitrev.refusal(call, segment, (str(place),), state_dir=str(state), project_root=str(root))
            assert why is not None and "state directory" in why, (place, text, why)
    segment = shell.parse("git log -p -1", str(root)).segments[0]
    assert gitrev.refusal(gitcmd.read(segment), segment, (str(root),), state_dir=str(state),
                          project_root=str(root)) is None


def test_the_grammar_never_raises():
    from vsdd.hooks import gitcmd, gitrev, shell

    broken = SimpleNamespace(why="", verb="log", globals=None, rest=None, config_keys=())
    assert gitrev.refusal(broken, SimpleNamespace(args=None, assignments=()), ("/",)) is not None
    assert gitrev.call_places(None, None) == ()
    assert gitrev.exported_names([object()]) == ("?",)
    # a fault of the enclosed-names walk answers a name that refuses, and the grammar
    # refuses the call it carries (fix-holdout-git-wall-r4-C1-4)
    names = gitrev.enclosed_names([object()], object())
    assert names == ("?",)
    parsed = shell.parse("git log -1", "/")
    segment = parsed.segments[0]
    why = gitrev.refusal(gitcmd.read(segment), segment, (segment.where,), enclosed=names)
    assert why is not None and "? redirects what git reads" in why, why


def test_the_state_branches_are_the_mounts_own():
    from vsdd.hooks import gitrev
    from vsdd.state import mount

    assert gitrev.STATE_BRANCHES == (mount.STATE_BRANCH, mount.RC_BRANCH)


# --- (R9): the fix line by the refusal's kind ----------------------------------------------

def test_the_fix_line_is_by_the_refusal_s_kind(world):
    """(`(R9)`, ORCH-867) Every refusal carries the fix line its kind asks: a word in a revision's
    place gets the HEAD forms and the way to see what a story changed since it was cut; a place,
    an option or a name that redirects or runs a program, and a verb or form the wall does not
    read, each get their own. Every line is asserted whole here, one cell of a kind."""
    from vsdd.hooks import gitrev

    def verdict(text, cwd="wt"):
        from vsdd.hooks import gitcmd, gitrev, shell
        from vsdd.rules import read_walls

        where = str(world["where"][cwd])
        typed = text.format(**world["marks"])
        command = shell.parse(typed, where)
        second = shell.second_reading(command)
        if second is not None:
            walked = ((segment, (where,), False, True) for segment in shell.walk(second))
        else:
            walked = read_walls._walked(command.segments, (where,))
        for segment, candidates, unplaced, whole in walked:
            call = gitcmd.read(segment)
            if call is not None:
                places = gitrev.call_places(segment, call, candidates, unplaced, whole)
                return gitrev.verdict(call, segment, places, state_dir=str(world["root"] / ".factory"),
                                      project_root=str(world["root"]),
                                      exported=gitrev.exported_names(command.segments),
                                      enclosed=gitrev.enclosed_names(command.segments, segment))
        raise AssertionError(f"no git call in {text}")

    why, fix = verdict("git -C {wt} log -p factory-artifacts")
    assert why is not None and fix == gitrev.HINT
    assert fix == ("Name no revision but HEAD, HEAD~<n> or HEAD^ (`git show --stat HEAD`, "
                   "`git log --stat -<n>`, `git diff HEAD~<n>..HEAD`), and put `--` before a path.")
    why, fix = verdict("git -C {root}/.factory status --short")
    assert why is not None and fix == gitrev.HINT_PLACE, fix
    assert fix == "Run the call in the story's or the project's own tree."
    why, fix = verdict("git -C {wt} rebase -x true HEAD~1")
    assert why is not None and fix == gitrev.HINT_OPTION, fix
    assert fix == "Drop the option or the name that redirects what git reads, or runs a program."
    why, fix = verdict("git -C {wt} clone {root} {root}/y")
    assert why is not None and fix == gitrev.HINT_OTHER, fix
    assert fix == "The wall does not read this verb or form; run it in your own terminal."
    # ORCH-867: the forms the round re-kindled, each whose reason is made with its kind
    why, fix = verdict("git -C {root} worktree add {root}/.worktrees/factory-artifacts")
    assert why is not None and fix == gitrev.HINT_OTHER, (why, fix)
    why, fix = verdict("git -C {wt} worktree move {root}/.factory {root}/../moved")
    assert why is not None and fix == gitrev.HINT_OTHER, (why, fix)
    why, fix = verdict("git -C {wt} stash list -p")
    assert why is not None and fix == gitrev.HINT_OPTION, (why, fix)
    why, fix = verdict("git -C {wt} stash apply stash@{{1}}")
    assert why is not None and fix == gitrev.HINT_OTHER, (why, fix)


# --- (R7): the upstream, read from the repository's config file -----------------------------

UPSTREAM_WORLD = ("git", "init", "-q")


def _git_at(cwd, *args):
    done = subprocess.run(GIT + [str(a) for a in args], cwd=str(cwd), capture_output=True, text=True,
                          env=dict(os.environ, **PLAIN_GIT), stdin=subprocess.DEVNULL, timeout=120)
    assert done.returncode == 0, (args, done.stderr[:300])


def _upstream_judge(root, text):
    from vsdd.hooks import gitcmd, gitrev, shell

    segment = shell.parse(text, str(root)).segments[0]
    call = gitcmd.read(segment)
    places = gitrev.call_places(segment, call, (str(root),), False, True)
    return gitrev.refusal(call, segment, places, state_dir=str(root / ".factory"),
                          project_root=str(root))


def test_the_bare_upstream_is_read_from_the_config_file(tmp_path):
    """(`(R7)`, ORCH-865) A bare `merge`, `rebase`, `pull` or `cherry` reads the current branch's
    upstream from the repository's config file, the branch from HEAD's file: refused when the
    merge ref is a state branch, when the remote is the repository itself and the ref is not the
    branch HEAD names, and when either cannot be read (no upstream, a detached HEAD, a config
    with an include); passed when the upstream is a plain branch of a plain remote."""
    from vsdd.hooks import gitrev

    root = tmp_path / "up"
    root.mkdir()
    _git_at(root, "init", "-q")
    (root / "f.txt").write_text("x\n", encoding="utf-8")
    _git_at(root, "add", "-A")
    _git_at(root, "commit", "-q", "-m", "first")
    made = []  # the clones in the order made: a clone's folder is named by its place (ORCH-2365)
    def with_config(lines):
        piece = tmp_path / f"w{len(made)}"
        made.append(piece)
        piece.mkdir()
        done = subprocess.run(GIT + ["clone", "-q", str(root), str(piece)], capture_output=True, text=True,
                              env=dict(os.environ, **PLAIN_GIT), stdin=subprocess.DEVNULL, timeout=120)
        assert done.returncode == 0, done.stderr[:200]
        config = piece / ".git" / "config"
        config.write_text(config.read_text(encoding="utf-8") + "".join(f"\n{line}\n" for line in lines),
                          encoding="utf-8")
        return piece
    # a plain upstream passes
    plain = with_config(['[branch "main"]', '\tremote = origin', '\tmerge = refs/heads/main',
                         '[remote "origin"]', '\turl = http://example.invalid/u.git'])
    for verb in ("merge", "rebase", "pull", "cherry"):
        assert _upstream_judge(plain, "git -C {} {}".format(plain, verb)) is None, verb
    # the state branch as the merge ref is refused
    state = with_config(['[branch "main"]', '\tremote = origin', '\tmerge = refs/heads/factory-artifacts'])
    why = _upstream_judge(state, "git -C {} merge".format(state))
    assert why is not None and "state branch factory-artifacts" in why, why
    # no upstream, a detached HEAD, an include, and the repository itself as the remote: refused
    bare = with_config([])
    _git_at(bare, "remote", "remove", "origin")
    assert _upstream_judge(bare, "git -C {} pull".format(bare)) is not None
    detached = with_config(['[branch "main"]', '\tremote = origin', '\tmerge = refs/heads/main'])
    _git_at(detached, "checkout", "-q", "--detach", "HEAD")
    why = _upstream_judge(detached, "git -C {} pull".format(detached))
    assert why is not None and "upstream" in why, why
    inc = with_config(['[branch "main"]', '\tremote = origin', '\tmerge = refs/heads/main',
                       "[include]", '\tpath = other.config'])
    why = _upstream_judge(inc, "git -C {} pull".format(inc))
    assert why is not None and "upstream" in why, why
    self_named = with_config(['[branch "main"]', '\tremote = .', '\tmerge = refs/heads/other'])
    why = _upstream_judge(self_named, "git -C {} merge".format(self_named))
    assert why is not None and "repository itself" in why, why
    # two branch sections: the current branch's own section is read, the other left alone
    two = with_config(['[branch "other"]', '\tremote = origin', '\tmerge = refs/heads/factory-artifacts',
                       '[branch "main"]', '\tremote = origin', '\tmerge = refs/heads/main',
                       '[remote "origin"]', '\turl = http://example.invalid/u.git'])
    assert _upstream_judge(two, "git -C {} pull".format(two)) is None
    # a quoted section name holds the branch the wall reads
    quoted = with_config(['[branch "main"]', '\tremote = origin', '\tmerge = "refs/heads/main"',
                          '[remote "origin"]', '\turl = http://example.invalid/u.git'])
    assert _upstream_judge(quoted, "git -C {} pull".format(quoted)) is None
    assert gitrev._branch_commit is not None


def test_the_upstream_reader_answers_the_call_s_keys_the_multi_merge_and_the_spellings(tmp_path):
    """(fix-holdout-git-wall-r3-C1-2) The upstream git takes is more than one config file's
    reading: a ``-c branch.*`` or ``remote.*`` key of the call is refused, as are a branch
    section holding more than one distinct ``merge``, a remote that is a path or an address, and
    a merge ref that names a state branch in the ``refs/remotes/<r>/...`` or ``heads/...``
    spellings or ``HEAD``. Red first on 3979e460, where the reader read one file and nothing
    else."""
    root = tmp_path / "up"
    root.mkdir()
    _git_at(root, "init", "-q", "-b", "main")
    (root / "f.txt").write_text("x\n", encoding="utf-8")
    _git_at(root, "add", "-A")
    _git_at(root, "commit", "-q", "-m", "first")

    made = []  # the clones in the order made: a clone's folder is named by its place (ORCH-2365)

    def with_config(lines):
        piece = tmp_path / f"c{len(made)}"
        made.append(piece)
        done = subprocess.run(GIT + ["clone", "-q", str(root), str(piece)], capture_output=True,
                              text=True, env=dict(os.environ, **PLAIN_GIT),
                              stdin=subprocess.DEVNULL, timeout=120)
        assert done.returncode == 0, done.stderr[:200]
        config = piece / ".git" / "config"
        config.write_text(config.read_text(encoding="utf-8") + "".join(f"\n{line}\n" for line in lines),
                          encoding="utf-8")
        return piece

    # (1) a -c key under branch. or remote. takes the upstream where the wall cannot read
    plain = with_config(['[branch "main"]', '\tremote = origin', '\tmerge = refs/heads/main'])
    assert _upstream_judge(plain, "git -C {} pull".format(plain)) is None
    why = _upstream_judge(plain, "git -C {} -c branch.main.merge=refs/heads/factory-artifacts pull"
                          .format(plain))
    assert why is not None and "branch.main.merge" in why, why
    why = _upstream_judge(plain, "git -C {} -c remote.origin.url=http://example.invalid/x pull"
                          .format(plain))
    assert why is not None and "remote.origin.url" in why, why
    # (2) more than one distinct merge in the branch's section
    dup = with_config(['[branch "main"]', '\tremote = origin', '\tmerge = refs/heads/other'])
    why = _upstream_judge(dup, "git -C {} pull".format(dup))
    assert why is not None and "more than one merge ref" in why, why
    # (3) the remote a path on disk or an address
    pathed = with_config(['[branch "main"]', f'\tremote = {root}/.factory', '\tmerge = HEAD'])
    why = _upstream_judge(pathed, "git -C {} rebase".format(pathed))
    assert why is not None and ".factory" in why, why
    # (4) the state branch in the spellings git reads, and HEAD
    remref = with_config(['[branch "main"]', '\tremote = origin',
                          '\tmerge = refs/remotes/origin/factory-artifacts'])
    why = _upstream_judge(remref, "git -C {} pull".format(remref))
    assert why is not None and "state branch factory-artifacts" in why, why
    heads = with_config(['[branch "main"]', '\tremote = origin', '\tmerge = heads/factory-artifacts'])
    why = _upstream_judge(heads, "git -C {} pull".format(heads))
    assert why is not None and "state branch factory-artifacts" in why, why
    headmerge = with_config(['[branch "main"]', '\tremote = origin', '\tmerge = HEAD'])
    # the clone's own merge and HEAD are two distinct values; with HEAD alone the refusal names it
    config = headmerge / ".git" / "config"
    config.write_text('[branch "main"]\n\tremote = origin\n\tmerge = HEAD\n', encoding="utf-8")
    why = _upstream_judge(headmerge, "git -C {} pull".format(headmerge))
    assert why is not None and "upstream HEAD" in why, why


def test_the_config_reading_s_guards_turn_their_cases(tmp_path):
    """(fix-holdout-git-wall-r3-C1-5) Each guard of the config reading turns its case: another
    branch's section is left alone though it holds a state merge, the dotted header
    ``[branch.main]`` is the current branch's section, a quoted merge and a commented one are
    read, and a header git never writes refuses the reading."""
    from vsdd.hooks import gitrev

    root = tmp_path / "up"
    root.mkdir()
    _git_at(root, "init", "-q", "-b", "main")
    (root / "f.txt").write_text("x\n", encoding="utf-8")
    _git_at(root, "add", "-A")
    _git_at(root, "commit", "-q", "-m", "first")

    made = []  # the clones in the order made: a clone's folder is named by its place (ORCH-2365)

    def with_config(lines):
        piece = tmp_path / f"g{len(made)}"
        made.append(piece)
        done = subprocess.run(GIT + ["clone", "-q", str(root), str(piece)], capture_output=True,
                              text=True, env=dict(os.environ, **PLAIN_GIT),
                              stdin=subprocess.DEVNULL, timeout=120)
        assert done.returncode == 0, done.stderr[:200]
        config = piece / ".git" / "config"
        config.write_text(config.read_text(encoding="utf-8") + "".join(f"\n{line}\n" for line in lines),
                          encoding="utf-8")
        return piece

    # another branch section with a state merge after the current branch's: passes
    other = with_config(['[branch "main"]', '\tremote = origin', '\tmerge = refs/heads/main',
                         '[branch "other"]', '\tmerge = refs/heads/factory-artifacts'])
    assert _upstream_judge(other, "git -C {} pull".format(other)) is None
    # the current branch's state merge after another section: refused by the state's name
    after = with_config(['[branch "other"]', '\tmerge = refs/heads/other',
                         '[branch "main"]', '\tremote = origin',
                         '\tmerge = refs/heads/factory-artifacts'])
    why = _upstream_judge(after, "git -C {} pull".format(after))
    assert why is not None and "state branch factory-artifacts" in why, why
    # the dotted header is the current branch's section
    dotted = with_config(['[branch "main"]', '\tremote = origin',
                          '[branch.main]', '\tmerge = refs/heads/factory-artifacts'])
    why = _upstream_judge(dotted, "git -C {} pull".format(dotted))
    assert why is not None and "state branch factory-artifacts" in why, why
    # a quoted merge value, and one a comment follows
    assert gitrev._branch_config('[branch "main"]\n\tremote = origin\n'
                                 '\tmerge = "refs/heads/factory-artifacts"\n',
                                 "main") == ("origin", "refs/heads/factory-artifacts", False)
    assert gitrev._branch_config('[branch "main"]\n\tremote = origin\n'
                                 '\tmerge = refs/heads/factory-artifacts ; note\n',
                                 "main") == ("origin", "refs/heads/factory-artifacts", False)
    # a header in no form git writes: the reading refuses
    assert gitrev._branch_config('[branch "main"]\n\tremote = origin\n[branch "main"\n'
                                 '\tmerge = refs/heads/factory-artifacts\n', "main") is None


def test_a_fault_of_the_state_s_own_worktree_and_the_option_reading_refuses(monkeypatch, tmp_path):
    """(fix-holdout-git-wall-r3-C1-5) A fault of ``_is_own_worktree`` and of the option reading
    is a refusal, never silence: the state's-commit rule treats the directory as the state's own
    worktree, and the stash check fails closed."""
    from vsdd.hooks import gitcmd, gitfs, gitrev, shell

    state = tmp_path / ".factory"
    state.mkdir()
    (state / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
    # the worktree root is not the state directory: the rule is silent
    monkeypatch.setattr(gitfs, "worktree_root", lambda _p: tmp_path / "elsewhere")
    assert gitrev._is_own_worktree(state) is False
    # a fault of the reading: the rule stands, it does not fall open
    def boom(_p):
        raise RuntimeError("boom")
    monkeypatch.setattr(gitfs, "worktree_root", boom)
    assert gitrev._is_own_worktree(state) is True
    # a fault of the option reading raises, and the call is refused
    monkeypatch.setattr(gitrev, "_meanings", boom)
    with pytest.raises(Exception):
        gitrev._means("stash", "--pa", frozenset())
    segment = shell.parse("git -C /tmp stash list --pa", "/tmp").segments[0]
    call = gitcmd.read(segment)
    why = gitrev.refusal(call, segment, ("/tmp",))
    assert why is not None and "could not be read" in why, why


def test_a_call_whose_words_disagree_is_unrefusable(world):
    """(fix-holdout-git-wall-C2-1, part 4) A segment and its read call that disagree on the
    words after the verb are refused as unread: the fallback that answered them as typed is
    gone, and the break row restores it."""
    from dataclasses import replace as dc_replace

    from vsdd.hooks import gitcmd, gitrev, shell

    where = str(world["where"]["wt"])
    segment = shell.parse("git -C " + where + " status --short", where).segments[0]
    call = gitcmd.read(segment)
    broken = dc_replace(call, rest=call.rest + ("phantom",))
    places = gitrev.call_places(segment, broken, (where,), False, True)
    why = gitrev.refusal(broken, segment, places, state_dir=str(world["root"] / ".factory"),
                         project_root=str(world["root"]))
    assert why is not None and "could not be read" in why, why


def test_a_lone_name_one_expansion_whole_is_refused_whatever_its_quoting(world):
    """(``(F1b)``, fix-holdout-git-wall-r3-C2-2) A lone operand that is one expansion whole is
    refused whatever its quoting — the reader holds no word's quoting, and the shell would count
    the expansion's parts (re-ruled from ``(R6)``, named old then new in the round's outcome:
    named ``test_a_lone_name_quoted_whole_answers_as_the_base``). An operand holding more than
    the expansion answers as on the base, and so does a rename of plain names; an expansion an
    operand follows is refused as before."""
    assert _judge(world, 'git -C {wt} tag "$V"') is not None
    assert _judge(world, "git -C {wt} tag $V") is not None
    assert _judge(world, 'git -C {wt} branch -m "$A" "$B"') is not None
    assert _judge(world, "git -C {wt} branch -m $A $B") is not None
    assert _judge(world, 'git -C {wt} branch "$N"') is not None
    assert _judge(world, 'git -C {wt} tag "v$V"') is None
    assert _judge(world, "git -C {wt} branch -m old-name new-name") is None
    assert _judge(world, "git -C {wt} branch peek $X") is not None


def test_the_wall_judges_the_reader_s_second_reading_where_it_arms_one(world):
    """(``(F1)``, fix-holdout-git-wall-r3-C2-2) A form inside a subshell, a group or a command
    substitution answers as its plain twin, word for word, wherever the reader arms its second
    reading and wherever it arms none; a quoted copy of the value's words elsewhere in the
    command — in a comment, an echo, an assignment, a ``:`` after — folds no object into the
    value, for no search of any text is made: the interior's answer is the plain twin's own."""
    plain_tag = "git -C {wt} tag -m x v9 factory-artifacts"
    plain_commit = "git -C {wt} commit -m x -C factory-artifacts"
    for interior, plain in (
        ("(git -C {wt} tag -m x v9 factory-artifacts) # 'x v9 factory-artifacts'", plain_tag),
        ("echo 'x v9 factory-artifacts'; (git -C {wt} tag -m x v9 factory-artifacts)", plain_tag),
        ("X='x v9 factory-artifacts'; (git -C {wt} tag -m x v9 factory-artifacts)", plain_tag),
        ('(git -C {wt} tag -m x v9 factory-artifacts) && : "x v9 factory-artifacts"', plain_tag),
        ("(git -C {wt} commit -m x -C factory-artifacts) # 'x -C factory-artifacts'", plain_commit),
    ):
        assert _judge(world, interior) is not None, interior
        assert _judge(world, interior) == _judge(world, plain), interior
    # R47 and Q21: the reader holds the quoted value as one word, and the plain twin's answer stands
    assert _judge(world, "(git -C {wt} tag -m 'x v9' v9)") == _judge(world, "git -C {wt} tag -m 'x v9' v9")
    assert _judge(world, '(git -C {wt} tag -a v9 -m "a message")') \
        == _judge(world, 'git -C {wt} tag -a v9 -m "a message"')


def test_a_name_on_the_program_is_carried_to_the_interior_s_calls(world, monkeypatch):
    """(``(W2)`` of the fourth round, fix-holdout-git-wall-r3-C2-1) A redirecting name — a GIT_
    name outside PLAIN_ENV, HOME, XDG_CONFIG_HOME — assigned on a program whose interior the
    reader enters refuses every git call of that interior, at every depth, with the plain
    twin's words; a name of PLAIN_ENV passes, a program whose interior holds no git call is not
    judged, and the names are carried to the interior's calls alone, never to a call beside the
    program."""
    assert "GIT_DIR redirects what git reads" in _judge(world, "GIT_DIR={admin} sh -c 'git log -p -1'")
    assert "GIT_DIR redirects what git reads" in _judge(world, "GIT_DIR={admin} bash -c 'git log -p -1'")
    assert "GIT_DIR redirects what git reads" in _judge(world, "env GIT_DIR={admin} sh -c 'git log -p -1'")
    assert "GIT_DIR redirects what git reads" in _judge(world, "GIT_DIR={admin} dash -c 'git log -p -1'")
    assert ("HOME redirects the configuration git reads"
            in _judge(world, "HOME={root}/gh sh -c 'git -C {wt} log -1'"))
    assert "GIT_DIR redirects what git reads" in _judge(world, "(GIT_DIR={admin} sh -c 'git log -p -1')")
    assert "GIT_DIR redirects what git reads" in _judge(world, "GIT_DIR={admin} sh -c 'sh -c \"git log -p -1\"'")
    assert "GIT_DIR redirects what git reads" in _judge(world, "GIT_DIR={admin} bash -lc 'git log -p -1'")
    assert "GIT_DIR redirects what git reads" in _judge(world, "GIT_DIR={admin} sh -c 'git log -p -1' x")
    assert "GIT_DIR redirects what git reads" in _judge(world, "GIT_DIR={admin} /bin/sh -c 'git log -p -1'")
    assert "GIT_DIR redirects what git reads" in _judge(world, "GIT_DIR={admin} sh -xc 'git log -p -1'")
    assert _judge(world, "GIT_PAGER=cat sh -c 'git log -1'") is None
    # a program whose interior holds no git call is not judged: the wall says nothing
    assert _the_walls_verdicts(world, monkeypatch, "HOME={root}/gh sh -c 'ls'".format(**world["marks"])) == []
    assert _judge(world, "HOME={root}/gh sh -c 'ls' && git -C {wt} log -p -1") is None
    # the call's own words after a redirection the reader enters keep their answer
    assert _judge(world, "sh -c 'GIT_DIR={admin} git log -p -1'") is not None


def test_an_attached_config_key_and_an_attached_no_index_are_judged(world):
    """(``(F3)``, fix-holdout-git-wall-r3-C2-3) An attached ``-c<key>=<value>`` is read as the
    config key it is, so a key under ``branch.`` refuses the bare upstream as its separated
    twin does; and ``diff`` is passed only for the whole word ``--no-index``, an attached
    ``--no-index=<x>`` standing in the ordinary judgment (git 2.43 exits 129 on it)."""
    assert ("sets the branch's upstream"
            in _judge(world, "git -C {plain} -cbranch.main.merge=refs/heads/factory-artifacts pull"))
    assert _judge(world, "git -C {plain} -c branch.main.merge=refs/heads/factory-artifacts pull") \
        == _judge(world, "git -C {plain} -cbranch.main.merge=refs/heads/factory-artifacts pull")
    assert _judge(world, "git -C {wt} diff --no-index=x factory-artifacts -- holdout/HS-001.md") is not None
    assert _judge(world, "git -C {wt} diff --no-index src/stats.py tests/test_a.py") is None
    assert _judge(world, "git -C {wt} diff --no-inde factory-artifacts -- holdout/HS-001.md") is not None


def test_a_worktree_add_behind_an_expanded_place_is_refused(world):
    """(``(F8)``, fix-holdout-git-wall-r3-C1-6) ``worktree add`` is refused where the call's
    place cannot be read — a ``-C`` the shell expands, an unquoted glob character (``*``, ``?``,
    ``[``) or an expansion — for the rule reads the branch from the files of a place, and where
    no place can be read it has nothing to read; a literal ``-C`` answers as on the base."""
    refused = ("git -C {root}/.fac*y worktree add {root}/../peek",
               "git -C {root}/.factor? worktree add {root}/../peek",
               "git -C {root}/.factory[!x] worktree add {root}/../peek",
               "git -C $W worktree add {root}/../peek")
    for text in refused:
        assert "cannot be read" in _judge(world, text), text
    assert _judge(world, "git -C {root} worktree add .worktrees/S-1.07") is None
    assert _judge(world, "git -C {wt} worktree add --detach {root}/../y HEAD~1") is None


# --- (R15): the state's-commit place rule needs a state worktree of its own -----------------

def test_the_state_s_commit_rule_needs_a_state_worktree_of_its_own(tmp_path):
    """(`(R15)`, ORCH-870) Where the state directory is a worktree of its own, a place whose HEAD
    is the state branch's commit is refused; where `.factory` is a plain folder there is no state
    commit, the rule is silent, and every verb class answers as on the base."""
    from vsdd.hooks import gitcmd, gitrev, shell

    root = tmp_path / "proj"
    root.mkdir()
    _git_at(root, "init", "-q", "-b", "main")
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text("x\n", encoding="utf-8")
    _git_at(root, "add", "-A")
    _git_at(root, "commit", "-q", "-m", "first")
    _git_at(root, "worktree", "add", "-q", "--orphan", "-b", "factory-artifacts", ".factory")
    (root / ".factory" / "holdout").mkdir()
    (root / ".factory" / "holdout" / "HS-001.md").write_text("s\n", encoding="utf-8")
    _git_at(root / ".factory", "add", "-A")
    _git_at(root / ".factory", "commit", "-q", "-m", "state")
    state = root / ".factory"
    def judge(text):
        segment = shell.parse(text, str(root)).segments[0]
        call = gitcmd.read(segment)
        places = gitrev.call_places(segment, call, (str(root),), False, True)
        return gitrev.refusal(call, segment, places, state_dir=str(state), project_root=str(root))
    for verb in ("log", "show", "rev-parse", "status", "branch", "clone"):
        text = {"clone": "git clone {} {}/y".format(root, tmp_path / "x")}.get(verb,
               f"git {verb} HEAD" if verb in ("show", "rev-parse") else f"git {verb} --oneline")
        why = judge(text)
        if verb == "clone":
            assert why is not None, (verb, text)  # the verb itself, no place rule needed
        else:
            assert why is None or "state branch's commit" not in why, (verb, why)
    why = judge("git log --oneline -- src")
    assert why is None, why
    # the same folder with its .git pointer taken away is a plain folder: the rule is silent
    pointer = state / ".git"
    (tmp_path / "kept-pointer").write_text(pointer.read_text(encoding="utf-8"), encoding="utf-8")
    pointer.unlink()
    for text in ("git log --oneline -- src", "git show HEAD", "git status --short"):
        assert judge(text) is None, text


# --- (R17): a form inside a subshell answers as its plain twin -------------------------------

INTERIOR_FORMS = (
    ('git -C {{wt}} tag -a v9 -m "{message}"', 'git -C {{wt}} tag -a v9 -m "{{message}}"'),
    ('git -C {{wt}} commit -m "{message}"', 'git -C {{wt}} commit -m "{{message}}"'),
    ("git -C {{wt}} log -1 HEAD", "git -C {{wt}} log -1 HEAD"),
    ('git -C {{wt}} tag -a v9 -m "{angle}"', 'git -C {{wt}} tag -a v9 -m "{{angle}}"'),
)


def _the_walls_answer(world, monkeypatch, text):
    """The git wall's whole answer for ``text``, through ``read_walls`` itself for a walled
    main row: one entry per walked segment, ``None`` where the wall has nothing to say. The
    text arrives filled (no ``format`` here: the callers hold their own placeholders)."""
    from vsdd.hooks import admissions, shell
    from vsdd.hooks.policy import PolicyRow
    from vsdd.rules import read_walls

    monkeypatch.setattr(admissions, "read_deny", lambda _ctx: ("holdout",))
    where = str(world["where"]["wt"])
    command = shell.parse(text, where)
    project = SimpleNamespace(root=world["root"], state_dir=world["root"] / ".factory", worktree=None)
    ctx = SimpleNamespace(project=project, command=command, cwd=where, env={}, config=None,
                          agent_id="grr")
    row = PolicyRow("vsdd-factory:main", {"read_deny": ["holdout"]}, True)
    seen = []
    for segment, candidates, unplaced, whole in read_walls._walked(command.segments, (where,)):
        block = read_walls._git_revisions(ctx, row, segment, candidates, unplaced, whole)
        seen.append(None if block is None else f"{block.code}|{block.reason}")
    return seen


def _the_walls_verdicts(world, monkeypatch, text):
    """The wall's verdicts for ``text`` (the filled answers, refusals alone): the wall's answer
    freed of the walk's shape, so a form and its plain twin compare word for word."""
    return [one for one in _the_walls_answer(world, monkeypatch, text) if one]


def test_a_form_inside_a_subshell_answers_as_its_plain_twin(world, monkeypatch):
    """(`(R17)`, ORCH-869) The wall answers a form inside a subshell, a group or a command
    substitution exactly as it answers the plain twin, through the rule itself: the wall judges
    the reader's second reading, the command as typed, where the reader arms one (the fourth
    round's (F1)), and today's reading where it arms none."""
    message = "Co-Authored-By: Claude <noreply@anthropic.com>"
    for interior, plain in INTERIOR_FORMS:
        for text in (interior, plain):
            for filled in (text.format(message=message, angle="<attribution>"),):
                verdicts = _the_walls_verdicts(world, monkeypatch, "(" + filled + ")") \
                    if text == interior else _the_walls_verdicts(world, monkeypatch, filled)
                said = (filled, verdicts)
                if "tag" in filled or "commit" in filled:
                    assert verdicts == [], said
        inside = _the_walls_verdicts(world, monkeypatch,
                                     "(" + interior.format(message=message, angle="<attribution>") + ")")
        outside = _the_walls_verdicts(world, monkeypatch, plain.format(message=message,
                                                                       angle="<attribution>"))
        assert inside == outside, (interior, inside, outside)


#: (ORCH-869) An interior whose free-text value's words the peel split, with an object or a
#: name typed after it in plain sight: the interior answers as its plain twin, whose quoting
#: held the value alone and left the object an operand.
INTERIOR_OBJECT_FORMS = (
    "git -C {{wt}} tag -a v9 -m msg factory-artifacts",
    "git -C {{wt}} tag -m 'release notes' v9 factory-artifacts",
    "git -C {{wt}} tag v9 -m msg factory-artifacts",
    "git -C {{wt}} tag v9 -F /dev/null factory-artifacts",
    "git -C {{wt}} tag hs -m x factory-artifacts:holdout/HS-001.md",
    "echo $(git tag -m x v9 factory-artifacts)",
    "sh -c 'git tag -m x v9 factory-artifacts'",
)


def test_an_interior_with_an_object_answers_as_its_plain_twin(world, monkeypatch):
    """(``(R17)``, ORCH-869) The seven interior forms with an object answer as their plain
    twins, through the rule itself: the wall judges the reader's second reading where it arms
    one (the fourth round's (F1)), an object typed in plain sight is judged as the plain
    twin's operand, refused (red on 3979e460, where the verb heuristic folded it into the
    value), and a quoted copy of the value's words elsewhere in the command folds nothing."""
    for form in INTERIOR_OBJECT_FORMS:
        plain = _the_walls_verdicts(world, monkeypatch, form.format(**world["marks"]))
        interior = _the_walls_verdicts(world, monkeypatch, "(" + form.format(**world["marks"]) + ")")
        said = (form, plain, interior)
        if "factory-artifacts" in form or "echo" in form or "sh -c" in form:
            assert plain, said
        # the same parse either way: the wall's answer is the plain twin's word for word
        assert plain == interior, said
    # a dash in the spill: the answer holds whether the message is one word or several
    form = "git -C {wt} commit -m 'wip - fix' -- src/stats.py"
    assert _the_walls_verdicts(world, monkeypatch, "(" + form.format(**world["marks"]) + ")") \
        == _the_walls_verdicts(world, monkeypatch, form.format(**world["marks"]))


#: (fix-holdout-git-wall-r4-C1-1) A subshell whose words defeat the reader's own reading —
#: a parameter expansion whose operator word holds a quote: the judged reading holds the
#: interior as one opaque segment with no inner. Refused as unread, its words holding git
#: (the fifth round's (G1), which took the peel's place).
PEELED_BLIND_FORMS = (
    '(echo "${x:-"a b"}"; git log -p -1 factory-artifacts)',
    '(echo "${x:-"a b"}"; git show factory-artifacts:holdout/HS-001.md)',
    '(: "${x:="a b"}"; git log -p -1 --all)',
    '(echo "${x#"a"}"; git log -p -1 factory-artifacts)',
    '(echo "${x#"a"}"; git log -p -1 --all)',
    "(printf '%s\\n' \"${HOME:-\"/tmp\"}\" && git log -p -1 factory-artifacts)",
)

#: (fix-holdout-git-wall-r4-C1-1) An interior neither reading enters — no second reading
#: arms, and today's segment is opaque with no inner: refused as unread, where the base and
#: the sealed unit gave no decision and plain bash prints the scenario.
UNREAD_INTERIOR_FORMS = (
    '(echo ${x:-"a b"}; git log -p -1 factory-artifacts)',
    '(echo "${x:-\'a b\'}"; git log -p -1 factory-artifacts)',
    '(echo "${x[@]}"; git log -p -1 factory-artifacts)',
    'x=$(echo "${y:-"a b"}"; git log -p -1 factory-artifacts); echo "$x"',
    'echo "$(echo "${x:-"a b"}"; git log -p -1 factory-artifacts)"',
)


def test_an_interior_the_second_reading_is_blind_to_answers_as_its_plain_twin(world, monkeypatch):
    """(fix-holdout-git-wall-r4-C1-1; re-ruled by the fifth round's (G1), named in its
    outcome: the test asserted equal words with the plain twin — the peel of today's
    de-quoted text, which went) A subshell the reader's own reading is blind to: the
    judged reading cannot read the interior, and its words hold git as a word anywhere, so
    the wall refuses it as unread. Without the rule the forms print the scenario by plain
    bash (red first on the mark, where no decision came)."""
    for form in PEELED_BLIND_FORMS:
        verdicts = _the_walls_verdicts(world, monkeypatch, form)
        said = (form, verdicts)
        assert verdicts, said
        assert all("cannot be read (the shell reader cannot read the interior" in one
                   for one in verdicts), said


def test_an_interior_neither_reading_enters_is_refused_as_unread(world, monkeypatch):
    """(fix-holdout-git-wall-r4-C1-1) An interior neither reading enters — an opaque segment
    with no inner — whose words hold git as a word anywhere is refused as unread, and no
    words of another segment are read for it. Without the rule the forms print the scenario
    by plain bash (red first on the base, where no decision came)."""
    for form in UNREAD_INTERIOR_FORMS:
        verdicts = _the_walls_verdicts(world, monkeypatch, form)
        said = (form, verdicts)
        assert len(verdicts) == 1, said
        assert "cannot be read" in verdicts[0], said
        assert "fold" not in verdicts[0], said


#: (fix-holdout-git-wall-r4-C1-2; the closed rule of the fifth round's (G2), named in its
#: outcome as taking the fourth round's carried names for a function's body: those two cells'
#: expectation moved from the carried name's words to the unread words) A command that
#: defines a function whose definition's words hold git is refused as unread where the
#: keyword form is used (its own wording) or a redirecting name is assigned on any segment;
#: the keyword ``function``'s body the reader reads as its own words.
FUNCTION_NAME_FORMS = (
    ('f() {{ git log -p -1; }}; GIT_DIR={admin} f',
     "cannot be read (the shell reader cannot read the interior"),
    ('f() ( git log -p -1 ); GIT_DIR={admin} f',
     "cannot be read (the shell reader cannot read the interior"),
    ('function f {{ git log -p -1; }}; GIT_DIR={admin} f',
     "cannot be read (the reader reads the keyword `function` as the program"),
    ('f() {{ git log -p -1; }}; HOME={admin} f',
     "cannot be read (the shell reader cannot read the interior"),
    ('function f {{ git log -p -1 factory-artifacts; }}; f',
     "cannot be read (the reader reads the keyword `function` as the program"),
)


def test_a_function_s_call_carries_the_names_into_its_body(world, monkeypatch):
    """(fix-holdout-git-wall-r4-C1-2; re-ruled by the fifth round's (G2)) A command that
    defines a function whose definition's words hold git is refused as unread: where the
    keyword form is used with the keyword's wording, and where any segment assigns or
    exports a redirecting name with the unread interior's wording, at every depth, one
    refusal per git call of the command. A definition whose words hold no git, and a
    benign body, stand beside (red first on the base, where no decision came)."""
    for form, words in FUNCTION_NAME_FORMS:
        filled = form.format(admin=world["marks"]["admin"])
        verdicts = _the_walls_verdicts(world, monkeypatch, filled)
        said = (filled, verdicts)
        assert len(verdicts) == 1, said
        assert all(words in one for one in verdicts), said
    assert _the_walls_verdicts(world, monkeypatch, "f() { echo legit; }; f") == []
    # (G1)'s word test is anywhere: an argument word `git` of an unread body refuses too
    assert _the_walls_verdicts(world, monkeypatch, "f() { echo git; }; f")
    assert _the_walls_verdicts(world, monkeypatch, "f() { git log -p -1; }; f") == []
    carried = _the_walls_verdicts(
        world, monkeypatch,
        "f() {{ git log -p -1; }}; f() {{ git log -p -1; }}; GIT_DIR={admin} f; f".format(
            admin=world["marks"]["admin"]))
    assert len(carried) == 2, carried
    assert all("cannot be read (the shell reader cannot read the interior" in one
               for one in carried), carried
    assert _the_walls_verdicts(world, monkeypatch, "f() { true; }; GIT_DIR=X f") == []


def test_a_fault_of_the_closed_rule_s_readings_refuses():
    """(fix-holdout-git-wall-r5-C2-1) A fault of the clause-(ii) walk and of the closed
    function rule itself is the refusal, never silence: a segment whose readings raise
    answers True, and a command whose segments raise answers the unread words — the rule
    fails closed. (The rule reads the command's segments now, so the fault is a raise on
    the segments attribute; the text of the command it no longer reads.)"""
    from vsdd.hooks import gitrev

    class Boom:
        program = "f"
        args = ()
        inner = None
        text = "f"
        opaque = False

        @property
        def assignments(self):
            raise RuntimeError("boom")

    assert gitrev._redirecting_assignment([Boom()]) is True

    class SegmentsBoom:
        @property
        def segments(self):
            raise RuntimeError("boom")

    why = gitrev.function_rule(SegmentsBoom())
    assert why is not None and "cannot be read" in why, why


def test_the_closed_rule_s_exporters_branch_and_the_word_test_s_quote_strip():
    """(fix-holdout-git-wall-r5-C2-1 (a), (e)) The clause-(ii) walk collects a redirecting
    name an exporter program carries, and the (G1) word test takes quotes and backslashes
    out before the cut — a `git` the reader keeps quoted inside a substitution's spill is a
    word still, and `export GIT_DIR=<d>` in the command reaches a function definition's
    body. Each asserted against the grammar directly: through the wall the exported name's
    own older refusal and the judged reading's de-quoted pieces answer first, and a break
    of either condition alone turns no cell."""
    from vsdd.hooks import gitrev, shell

    parsed = shell.parse("f() { git log -p -1; }; export GIT_DIR=admin; f", "/")
    assert gitrev._redirecting_assignment(parsed.segments) is True
    assert gitrev._holds_git_word('sh -c "git log"')
    assert gitrev._holds_git_word("echo 'git' log")
    assert not gitrev._holds_git_word("X=git")


# --- (R4): the git directory's writes, named on the page, no code ---------------------------

def test_a_configuration_written_into_the_git_directory_is_not_seen(world):
    """(`(R4)`, ORCH-862) The git call of the command answers as on the base; the wall does not
    judge a configuration, a hook or an attribute file the caller writes into the git directory
    without git — the object store's family, named on the page."""
    assert _judge(world, "git -C {wt} diff HEAD~1") is None
    assert _judge(world, "git -C {wt} status --short") is None
    why = _judge(world, "printf x >> {root}/.git/config && git -C {wt} diff HEAD~1")
    assert why is None, why  # the write is no git call; the read of HEAD answers as on the base


# --- who is walled: the joined list --------------------------------------------------------


def _wall(world, row, text, deny, monkeypatch):
    """The read walls' git wall for one row, the spike's ledger entry answering ``deny``."""
    from vsdd.hooks import admissions, shell
    from vsdd.rules import read_walls

    monkeypatch.setattr(admissions, "read_deny", lambda ctx: tuple(deny))
    where = str(world["where"]["wt"])
    command = shell.parse(text.format(**world["marks"]), where)
    project = SimpleNamespace(root=world["root"], state_dir=world["root"] / ".factory", worktree=None)
    ctx = SimpleNamespace(project=project, command=command, cwd=where, env={}, config=None)
    segment = command.segments[0]
    return read_walls._git_revisions(ctx, row, segment, (where,), False, True)


def test_a_spike_row_is_walled_by_its_ledger_entry(world, monkeypatch):
    """(iii) A spike row whose ledger entry denies the holdout is walled; one whose entry does
    not, and whose own row does not, is not."""
    from vsdd.hooks.policy import PolicyRow

    row = PolicyRow("vsdd-factory:spike-runner", {"spike": True, "read_deny": ["reviews"]}, True)
    text = "git -C {wt} log -p factory-artifacts"
    block = _wall(world, row, text, ("holdout",), monkeypatch)
    assert block is not None and block.code == "class_denied", block
    assert "`factory-artifacts`" in block.reason and "spike-runner" in block.reason, block
    assert "HEAD~<n>" in block.fix, block
    assert _wall(world, row, text, ("reviews",), monkeypatch) is None
    assert _wall(world, row, text, (), monkeypatch) is None
    plain = PolicyRow("vsdd-factory:product-owner", {"read_deny": ["source"]}, False)
    assert _wall(world, plain, text, ("holdout",), monkeypatch) is None
    walled = PolicyRow("vsdd-factory:implementer", {"read_deny": ["holdout"]}, False)
    assert _wall(world, walled, text, (), monkeypatch) is not None


def test_a_double_quoted_operands_cut_is_joined():
    """ORCH-2116: the git wall's operand arrives through the same parse, so
    a backslash and a newline inside the double quotes of a `git show`
    operand are joined before the wall reads it."""
    from vsdd.hooks.shell import parse

    segment = parse('git show "HEAD:.factory/ho\\\nldout/HS-001.md"', "/proj").segments[0]
    assert segment.args[1] == "HEAD:.factory/holdout/HS-001.md"


def test_no_clone_folder_is_named_by_a_hash_of_the_process():
    """ORCH-2365: no name in this file is built from the builtin hash.
    Python draws a string's hash anew for every process, so two
    configurations of one test could take one folder name where the name was
    that hash reduced by a modulus: the second clone then failed by chance
    (a FileExistsError in the first of three tests, git's `destination path
    ... already exists` in the other two). The three helpers named
    with_config now count their clones. Read from the file's own source, so
    that a call of the builtin by its name turns this test red in every run
    and not by chance."""
    import ast

    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    called = [node.lineno for node in ast.walk(tree)
              if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
              and node.func.id == "hash"]
    assert called == [], called
