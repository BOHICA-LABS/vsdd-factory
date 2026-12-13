"""The round co-final-product-505 (ORCH-2576): the four method texts the
lint's owed list named -- ci.md, observability.md, claude-md.md and
release-notes.md -- carry the command sentence, the git sentence and the
builders' bullet, and the four rows are gone.

Two halves, after the rider's order:

The tie of the measure (kept as files under
U/.check/co-final-product-505-measure on 2026-12-12): every form the two
sentences and the bullet name is played as ``vsdd-factory:devops`` and as
``vsdd-factory:technical-writer``, at ``core`` and at ``extended``, in the
landed world of ``tests/hooks/test_method_command_spelling_permits.py`` --
whose makers, helpers and lists are imported here and not copied. The four
methods' owners are devops (ci.md, observability.md) and the technical writer
(claude-md.md, release-notes.md). A form the rule answers otherwise than the
sentences say turns one of these red.

The retired state: the four methods carry each sentence exactly once and the
bullet as the last bullet of ``## Do not``, and the owed list holds no row --
the spelling lint and the builders' lint hold the four from then on.
"""

from __future__ import annotations

import re

import pytest

from tests.hooks.test_auto_allow_rows import ROW, _install_standin
from tests.hooks.test_builder_sentence_permits import (
    CAT_FORMS,
    EDIT_JUDGING,
    FULL_JUDGING,
    MKDIR_FORMS,
    ONE_LINER_FORMS,
    PATHS,
    READ_JUDGING,
    READ_ROW,
    WRITE_ROW,
    _bash,
    _fire,
    _own_cd,
    _row,
    _standpoint_cwd,
)
from tests.hooks.test_method_command_spelling_permits import (
    FORMS,
    GIT_FORMS,
    READS_BY_SCOPE,
    REFUSED_FORMS,
    SCOPES,
    TEST_COMMAND,
    VERB_LEAD,
    _configured_test_command,
    _project,
    _run,
)
from tests.hooks.test_release_notes_method_reads import FORMS as PLAYED_FORMS
from tests.lint.test_builder_sentence import (
    BULLET,
    do_not_bullets,
    shipped_methods,
)
from tests.lint.test_method_command_spelling import (
    COMMAND_SENTENCE,
    GIT_MARKER,
    GIT_SENTENCE,
    MARKER,
    configured_commands,
    owed_rows,
    spelling_violations,
)

METHODS = ("ci.md", "observability.md", "claude-md.md", "release-notes.md")

#: The four methods' owners: the seats whose rule the measure reads.
OWNER_CALLERS = ("vsdd-factory:devops", "vsdd-factory:technical-writer")

JOINT = "naming the Bash sandbox and git's line."


# --- the retired state ---------------------------------------------------------


def test_the_four_methods_carry_each_sentence_once_and_in_order():
    for name in METHODS:
        text = shipped_methods()[name]
        assert text.count(COMMAND_SENTENCE) == 1, name
        assert text.count(GIT_SENTENCE) == 1, name
        assert text.count(MARKER) == 1, name
        assert text.count(GIT_MARKER) == 1, name
        joint = JOINT + " " + COMMAND_SENTENCE + " " + GIT_SENTENCE
        assert joint in text, name


def test_the_bullet_is_the_four_methods_last_bullet():
    methods = shipped_methods()
    for name in METHODS:
        text = methods[name]
        assert text.count(BULLET) == 1, name
        bullets = do_not_bullets(text)
        assert bullets, name
        assert bullets[-1] == BULLET, name


def test_the_owed_list_holds_no_row():
    """The four rows left the list with the sentences: the lint holds the
    four from then on."""
    assert owed_rows() == []


def test_the_spelling_lint_reports_nothing_on_the_shipped_methods():
    assert spelling_violations(
        shipped_methods(), owed_rows(), configured_commands()) == []


# --- the landed sentence world, the two owners the only callers ----------------


@pytest.fixture(scope="module")
def sentence_world(tmp_path_factory):
    """The permits test's own world: the stand-ins bound, both scopes'
    projects, the configured command each prints. Imported makers, no copy."""
    tmp = tmp_path_factory.mktemp("o505-round-sentence")
    monkeypatch = pytest.MonkeyPatch()
    _install_standin(monkeypatch, tmp / "standin-plugin")
    built = {}
    for scope in SCOPES:
        root, worktree = _project(tmp, scope)
        printed = _configured_test_command(root, tmp)
        assert printed == TEST_COMMAND, (printed, TEST_COMMAND)
        built[scope] = (root, worktree, printed)
    yield tmp, built
    monkeypatch.undo()


@pytest.fixture(scope="module")
def bullet_world(tmp_path_factory):
    """The builder test's own world: the projects grow the sample [paths]."""
    tmp = tmp_path_factory.mktemp("o505-round-bullet")
    monkeypatch = pytest.MonkeyPatch()
    _install_standin(monkeypatch, tmp / "standin-plugin")
    built = {}
    for scope in SCOPES:
        root, worktree = _project(tmp, scope)
        factory = root / ".factory" / "factory.toml"
        factory.write_text(
            factory.read_text(encoding="utf-8") + PATHS, encoding="utf-8")
        printed = _configured_test_command(root, tmp)
        assert printed == TEST_COMMAND, (printed, TEST_COMMAND)
        built[scope] = (root, worktree, printed)
    yield tmp, built
    monkeypatch.undo()


@pytest.mark.parametrize("caller", OWNER_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_the_bare_form_is_permitted_for_the_owners(sentence_world, scope,
                                                   caller):
    _tmp, built = sentence_world
    root, worktree, printed = built[scope]
    decision = _run(root, f"cd '{worktree}' && {printed}", caller, root)
    assert decision is not None and decision[0] == "allow", (caller, scope,
                                                             decision)
    assert "auto-allow" in decision[1], decision


@pytest.mark.parametrize("caller", OWNER_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("fragment, suffix", FORMS)
def test_every_named_filter_is_permitted_for_the_owners(sentence_world, scope,
                                                        caller, fragment,
                                                        suffix):
    _tmp, built = sentence_world
    root, worktree, printed = built[scope]
    decision = _run(root, f"cd '{worktree}' && {printed}{suffix}", caller, root)
    assert decision is not None and decision[0] == "allow", (fragment, caller,
                                                             scope, decision)


@pytest.mark.parametrize("caller", OWNER_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("label, spelling", GIT_FORMS)
def test_every_landed_git_form_is_permitted_for_the_owners(sentence_world,
                                                           scope, caller,
                                                           label, spelling):
    _tmp, built = sentence_world
    root, worktree, _printed = built[scope]
    decision = _run(root, spelling.replace("{wt}", str(worktree)), caller, root)
    assert decision is not None and decision[0] == "allow", (label, caller,
                                                             scope, decision)
    assert "auto-allow" in decision[1], decision


@pytest.mark.parametrize("caller", OWNER_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("label, template", READS_BY_SCOPE)
def test_the_reads_by_scope_forms_for_the_owners(sentence_world, scope, caller,
                                                 label, template):
    _tmp, built = sentence_world
    root, worktree, printed = built[scope]
    command = template.replace("{wt}", str(worktree)).replace("{tc}", printed)
    decision = _run(root, command, caller, root)
    if scope == "extended":
        assert decision is not None and decision[0] == "allow", (label, caller,
                                                                 decision)
    else:
        assert decision is None, (label, caller, decision)


@pytest.mark.parametrize("caller", OWNER_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("label, template", REFUSED_FORMS)
def test_every_refused_form_gets_none_for_the_owners(sentence_world, scope,
                                                     caller, label, template):
    _tmp, built = sentence_world
    root, worktree, printed = built[scope]
    elsewhere = root.parent / f"elsewhere-{scope}"
    elsewhere.mkdir(parents=True, exist_ok=True)
    command = template.replace("{wt}", str(worktree)).replace("{tc}", printed)
    cwd = elsewhere if label == "no-cd-elsewhere" else root
    decision = _run(root, command, caller, cwd)
    assert decision is None, (label, caller, scope, decision)


# --- the bullet's three teachings, as the landed test plays them ----------------


@pytest.mark.parametrize("caller", OWNER_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("standpoint, template, where", MKDIR_FORMS)
def test_mkdir_gets_no_permit_for_the_owners(bullet_world, scope, caller,
                                             standpoint, template, where):
    _tmp, built = bullet_world
    root, worktree, _printed = built[scope]
    command = template.replace("{wt}", str(worktree))
    if where == "cd":
        command = _own_cd(command, worktree)
    decision = _bash(root, command, caller,
                     _standpoint_cwd(where, root, worktree), FULL_JUDGING)
    assert decision is None, (standpoint, caller, scope, command, decision)


@pytest.mark.parametrize("caller", OWNER_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("standpoint, template, where", ONE_LINER_FORMS)
def test_an_interpreter_one_liner_gets_no_permit_for_the_owners(
        bullet_world, scope, caller, standpoint, template, where):
    _tmp, built = bullet_world
    root, worktree, _printed = built[scope]
    command = template.replace("{wt}", str(worktree))
    if where == "cd":
        command = _own_cd(command, worktree)
    decision = _bash(root, command, caller,
                     _standpoint_cwd(where, root, worktree), FULL_JUDGING)
    assert decision is None, (standpoint, caller, scope, command, decision)


@pytest.mark.parametrize("caller", OWNER_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("standpoint, where", CAT_FORMS)
def test_cat_of_a_scratch_file_gets_no_permit_for_the_owners(
        bullet_world, scope, caller, standpoint, where):
    _tmp, built = bullet_world
    root, worktree, _printed = built[scope]
    scratch = _tmp / "scratch-area" / "note.md"
    command = f"cat '{scratch}'"
    if where == "cd":
        command = _own_cd(command, worktree)
    decision = _bash(root, command, caller,
                     _standpoint_cwd(where, root, worktree), FULL_JUDGING)
    assert decision is None, (standpoint, caller, scope, command, decision)


@pytest.mark.parametrize("caller", OWNER_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_a_scratch_file_at_the_worktree_root_is_refused_for_the_owners(
        bullet_world, scope, caller):
    _tmp, built = bullet_world
    root, worktree, _printed = built[scope]
    _root, _worktree, code, _decision, err = _fire(
        bullet_world, [WRITE_ROW],
        "Write", {"file_path": str(worktree / "scratch.py"), "content": "1\n"},
        caller, scope)
    assert code == 10, (caller, scope, code, err)
    assert "write-scopes/" in err, err
    assert "scratch files go under" in err, err


@pytest.mark.parametrize("caller", OWNER_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_a_write_under_the_temporary_directory_is_not_blocked_for_the_owners(
        bullet_world, scope, caller):
    _tmp = bullet_world[0]
    scratch = _tmp / "scratch-area" / "note.md"
    scratch.parent.mkdir(parents=True, exist_ok=True)
    tool_input = {"file_path": str(scratch), "content": "hi\n"}
    _root, _worktree, code, _decision, err = _fire(
        bullet_world, [WRITE_ROW], "Write", dict(tool_input), caller, scope)
    assert code == 0, err
    decision = _row(bullet_world, "Write", dict(tool_input), caller, scope,
                    EDIT_JUDGING, entries=[WRITE_ROW, ROW])
    assert decision is not None and decision[0] == "allow", (caller, scope,
                                                             decision)
    assert "auto-allow" in decision[1], decision


@pytest.mark.parametrize("caller", OWNER_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_the_read_back_of_a_scratch_file_is_not_blocked_for_the_owners(
        bullet_world, scope, caller):
    _tmp = bullet_world[0]
    scratch = _tmp / "scratch-area" / "note.md"
    _root, _worktree, code, _decision, err = _fire(
        bullet_world, [READ_ROW], "Read", {"file_path": str(scratch)}, caller,
        scope)
    assert code == 0, err
    decision = _row(bullet_world, "Read", {"file_path": str(scratch)}, caller,
                    scope, READ_JUDGING, entries=[READ_ROW, ROW])
    assert decision is not None and decision[0] == "allow", (caller, scope,
                                                             decision)


# --- the positive controls ------------------------------------------------------


@pytest.mark.parametrize("caller", OWNER_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_the_bare_configured_command_is_still_permitted(bullet_world, scope,
                                                        caller):
    _tmp, built = bullet_world
    root, worktree, printed = built[scope]
    decision = _bash(root, f"cd '{worktree}' && {printed}", caller, root)
    assert decision is not None and decision[0] == "allow", (caller, scope,
                                                             decision)
    assert "auto-allow" in decision[1], decision


@pytest.mark.parametrize("caller", OWNER_CALLERS)
def test_a_read_form_of_the_worktree_is_permitted(bullet_world, caller):
    _tmp, built = bullet_world
    root, worktree, _printed = built["extended"]
    decision = _bash(root, f"cat '{worktree}/src/stats.py'", caller, worktree,
                     FULL_JUDGING)
    assert decision is not None and decision[0] == "allow", (caller, decision)
    assert "auto-allow" in decision[1], decision


# --- the teaching span's played forms: one for every verb named as read --------

#: The words that open the clause behind the verbs the git sentence names as
#: read. The landed tie of the permits test spells them inline where it cuts
#: the same stretch (``test_the_git_sentence_names_the_verbs_the_rule_reads``)
#: and gives them no name to import; they are a mark in the sentence, no verb.
HEAD_CLAUSE = "(the head's id"


def _verbs_named_as_read() -> list[str]:
    """The backticked verbs the git sentence names as read, read from the
    sentence's own constant the way the landed tie reads them: the stretch
    between the permits test's lead and the clause on the head's id. No verb
    is typed here."""
    at = GIT_SENTENCE.index(VERB_LEAD) + len(VERB_LEAD)
    stretch = GIT_SENTENCE[at:GIT_SENTENCE.index(HEAD_CLAUSE, at)]
    return re.findall(r"`([^`]+)`", stretch)


def test_the_teaching_span_has_one_played_form_for_every_verb_named_as_read():
    """co-final-product-505-C1-1: the release-notes span test compares SETS
    of spans, and the played forms of the teaching span all share that one
    span, so the entry of one verb could leave the list with nothing red.
    Held here: the entries of the played forms whose span is the sentence's
    teaching span name exactly the verbs the sentence names as read, each
    once. The teaching span is read from the sentence by the walker's own
    reader and typed nowhere in this file; the verb of an entry is the word
    behind ``git -C '{wt}'`` of its played command."""
    import tests.lint.test_agents_support_files as walker

    named = _verbs_named_as_read()
    assert named, "the git sentence names no verb as read"
    assert len(named) == len(set(named)), named
    teaching = {span.strip("`") for span in walker._teaching_git_spans()}
    assert teaching, "the git sentence holds no teaching span"
    played = []
    for span, command in PLAYED_FORMS:
        if span not in teaching:
            continue
        words = command.split()
        assert words[:3] == ["git", "-C", "'{wt}'"] and len(words) > 3, command
        played.append(words[3])
    assert sorted(played) == sorted(named), (sorted(played), sorted(named))

