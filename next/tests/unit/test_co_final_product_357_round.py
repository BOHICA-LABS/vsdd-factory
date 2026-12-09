"""The close-out round co-final-product-357, the last round's entries on
the write side of the walls' reader, one behind the unit
co-final-product-303: the holes of the walls the record left (ORCH-1792, the
link maker one of whose words the reader cannot read; ORCH-1793, the output
word of ``patch``), the remainder of the unit's own classes (the shred that
writes through the link; the move into a place the command itself makes; the
link classes of the one resolver; the bundled ``-t``), the redirect on a call
that acts on the link itself (ORCH-1770), the write judged at every pair of
the landing (ORCH-1771), the removers behind ``xargs`` and ``busybox``
(ORCH-1700's write-reader half) — every form run through the real hook
entry, the write-scopes rule alone and the whole registry, red first and
green on the mark, each with its row of the round's table of breaks."""

from __future__ import annotations

import os
import re

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.unit import story_ready
from vsdd.hooks import registry
from vsdd.hooks.shell import parse
from vsdd.hooks.writes import _thread_command, write_targets

STORY = "S-9.01"
DEVOPS = "vsdd-factory:devops"
IMPLEMENTER = "vsdd-factory:implementer"

#: The six callers the rider of ORCH-1700's write-reader half names, the
#: agent_type payloads of the walls' own rows; ``None`` is the main session.
CALLERS = (
    None,
    IMPLEMENTER,
    "vsdd-factory:test-writer",
    "vsdd-factory:adversary",
    DEVOPS,
    "vsdd-factory:other",
)


def _create_only_project(tmp_path_factory):
    """The create-only chore story built once, project and survey: the
    fixture of the round behind the unit."""
    from tests.unit import story_ready as ready

    def product(root):
        tally = root / "tally"
        tally.mkdir(parents=True, exist_ok=True)
        (tally / "units.py").write_text("UNITS = 1\n", encoding="utf-8")
        tests_dir = root / "tests"
        tests_dir.mkdir(exist_ok=True)
        (tests_dir / "test_units.py").write_text(
            "def test_units():\n    assert True\n", encoding="utf-8")

    root = ready.make_project(tmp_path_factory.mktemp("cfp357"), product=product)
    rule_projects.set_kind(root, STORY, "chore")
    rule_projects.set_keys(root, "paths", source=["tally/**", "*.py"],
                           tests=["tests/**", "tools/**"], harness=["fuzz/**"])
    surveyed = rule_projects.survey(root, STORY)
    rule_projects.set_front(root, STORY, "impl_method", "toolchain")
    return rule_projects.StoryProject(
        root=root, story=STORY, worktree=root / ".worktrees" / STORY,
        run=surveyed["run_id"], session=story_ready.SESSION)


@pytest.fixture(scope="module")
def create_only(tmp_path_factory):
    """A chore story whose base holds files of the source and the tests
    class, and whose builder carries the create-only grants of the
    toolchain method — the fixture of the round behind the unit."""
    return _create_only_project(tmp_path_factory)


@pytest.fixture()
def create_only_fresh(tmp_path_factory):
    """A create-only story of one test's own: the forms judged with no link
    a neighbouring test's command left standing on the same tree."""
    return _create_only_project(tmp_path_factory)


@pytest.fixture(scope="module")
def story(tmp_path_factory):
    """A project at whose root the main session's forms are judged, the
    state tree of the walls' own fixture beside it."""
    project = rule_projects.story_project(tmp_path_factory.mktemp("cfp357-root"))
    rule_projects.red(project)
    return project


def _rule_row():
    return next(entry for entry in registry.RULES if entry.id == "write-scopes")


def _run(project, command, agent=None, whole=False):
    """One judged bash call through the real hook entry: ``whole`` through
    the whole registry, else the write-scopes rule alone."""
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(project.worktree if getattr(project, "worktree", None)
                         and agent else project.root)
    if agent:
        payload["agent_type"] = agent
        payload["agent_id"] = "round-test"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    payload["tool_input"] = {"command": command}
    entries = None if whole else (_rule_row(),)
    code, _out, err = helpers.run_hook(payload, "gate", entries=entries,
                                       env=base_env(project.root))
    tags = sorted(set(re.findall(r"\b(write-scopes/[a-z_0-9]+)\b", err or "")))
    return code, tags


def _judge(create_only, command, agent=DEVOPS, whole=False):
    """The answer of one judged call in the story's worktree: (exit, codes)."""
    (create_only.worktree / "tools").mkdir(exist_ok=True)
    (create_only.worktree / "tally").mkdir(exist_ok=True)
    (create_only.worktree / "tally" / "other.py").write_text(
        "OTHER = 1\n", encoding="utf-8")
    (create_only.worktree / "tools" / "n").mkdir(exist_ok=True)
    (create_only.worktree / "tools" / "n" / "units.py").write_text(
        "N = 1\n", encoding="utf-8")
    (create_only.worktree / "tools" / "dir").mkdir(exist_ok=True)
    standing = create_only.worktree / "tools" / "slq.py"
    if not standing.is_symlink():
        os.symlink("../tally/units.py", standing)
    return _run(create_only, command, agent, whole)


# --- ORCH-1792: a link maker one of whose words the reader cannot read --------

UNREAD_MAKER_FORMS = (
    ("substitution", "ln -s ../tally/units.py tools/i6.py $(true) && echo x > tools/i6.py"),
    ("backtick", "ln -s ../tally/units.py tools/i7.py `true` && echo x > tools/i7.py"),
    ("name_never_set", "ln -s ../tally/units.py tools/i8.py $NOTSET && echo x > tools/i8.py"),
    ("option_from_a_substitution",
     "ln $(printf -- -s) ../tally/units.py tools/i9.py && echo x > tools/i9.py"),
)


@pytest.mark.parametrize("label,command", UNREAD_MAKER_FORMS,
                         ids=[one[0] for one in UNREAD_MAKER_FORMS])
def test_a_link_maker_holding_an_unread_word_and_a_write_behind_it(create_only,
                                                                   label,
                                                                   command):
    """A link maker one of whose words the reader cannot read whole, with a
    write behind it by a relative target, is refused for the caller under
    the create-only grant, the sentence naming the step that works
    (ORCH-1792, the clause the ruling (F-3) widened)."""
    code, tags = _judge(create_only, command)
    assert code == 10, (label, tags)
    assert "write-scopes/create_only" in tags, (label, tags)


def test_the_unread_makers_class_wall_twin(create_only):
    """The implementer's source grant is a full one, and the row is walled
    all the same: the write behind the unread link maker is refused for a
    caller under a class wall, the sentence naming the step that works
    (co-final-product-357-C1-4, the ruling (T2)) — never left unblocked
    because one full grant covers the landing."""
    code, tags = _judge(create_only,
                        "ln -s ../tests/test_units.py tally/x.py $(true) "
                        "&& echo x > tally/x.py", agent=IMPLEMENTER)
    assert code == 10, (tags,)
    assert "write-scopes/unread_link" in tags, tags


def test_the_unread_maker_controls_hold(create_only):
    """No control moved: a link maker with such a word and no write behind
    it stays exit 0, the plain readable twin keeps its refusal, and a link
    to a new name of the story's own stays exit 0."""
    code, tags = _judge(create_only, "ln -s ../tally/units.py tools/in.py $(true)")
    assert code == 0, (tags,)
    assert tags == [], tags
    code, tags = _judge(create_only,
                        "ln -s ../tally/units.py tools/ic.py && echo x > tools/ic.py")
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags
    code, tags = _judge(create_only,
                        "ln -s nothere.py tools/iu.py && echo x > tools/iu.py")
    assert code == 0, (tags,)
    assert tags == [], tags
    # the same answers through the whole registry
    code, tags = _judge(create_only, "ln -s ../tally/units.py tools/in2.py $(true)",
                        whole=True)
    assert code == 0, (tags,)
    code, tags = _judge(
        create_only,
        "ln -s ../tally/units.py tools/ic2.py $(true) && echo x > tools/ic2.py",
        whole=True)
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags


# --- ORCH-1793: the output word of patch ---------------------------------------

PATCH_SPELLINGS = (
    ("separate", "patch -o {out} tools/u0.py tools/p.diff"),
    ("fused", "patch -o{out} tools/u0.py tools/p.diff"),
    ("long_separate", "patch --output {out} tools/u0.py tools/p.diff"),
    ("long_equals", "patch --output={out} tools/u0.py tools/p.diff"),
)


@pytest.mark.parametrize("label,template", PATCH_SPELLINGS,
                         ids=[one[0] for one in PATCH_SPELLINGS])
def test_patchs_output_word_is_a_write_target(create_only, label, template):
    """The file patch's output option names is a write target of the call in
    each of its four spellings: through the command's own link the write is
    judged at the link's target, and a base file by its own name is refused
    (ORCH-1793; the original the call keeps stays a target beside it)."""
    code, tags = _judge(
        create_only,
        "ln -s ../tally/units.py tools/po.py && " + template.format(out="tools/po.py"))
    assert code == 10, (label, tags)
    assert "write-scopes/create_only" in tags, (label, tags)
    code, tags = _judge(create_only, template.format(out="tally/units.py"))
    assert code == 10, (label, tags)
    assert "write-scopes/create_only" in tags, (label, tags)


def test_patchs_output_through_a_standing_link_and_its_controls(create_only):
    """The output word through a link that already stands is refused as the
    write through the standing link is; a patch with no output option and an
    output no wall covers answer as they answered (the controls)."""
    (create_only.worktree / "tools").mkdir(exist_ok=True)
    os.symlink("../tally/units.py", create_only.worktree / "tools" / "slp.py")
    code, tags = _judge(create_only,
                        "patch --output=tools/slp.py tools/u0.py tools/p.diff")
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags
    code, tags = _judge(create_only, "patch tools/n/units.py tools/p.diff")
    assert code == 0, (tags,)
    code, tags = _judge(create_only,
                        "patch --output=tools/new-out.py tools/u0.py tools/p.diff")
    assert code == 0, (tags,)
    code, tags = _judge(create_only, "patch tools/n/units.py tools/p.diff",
                        whole=True)
    assert code == 0, (tags,)
    code, tags = _judge(
        create_only,
        "ln -s ../tally/units.py tools/pop.py && patch --output=tools/pop.py "
        "tools/u0.py tools/p.diff", whole=True)
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags


# --- ORCH-1770: the pass-over of a call that acts on the link itself -----------

REDIRECT_FORMS = (
    ("rm", "ln -s ../tally/units.py tools/rr.py && rm -f nothing > tools/rr.py"),
    ("git", "ln -s ../tally/units.py tools/rg.py && git status > tools/rg.py"),
    ("mv", "ln -s ../tally/units.py tools/rm2.py && mv nothing nowhere 2> tools/rm2.py"),
    ("unlink", "ln -s ../tally/units.py tools/ru.py && unlink nothing 2> tools/ru.py"),
    ("shred", "ln -s ../tally/units.py tools/rs.py && shred -u nothing 2> tools/rs.py"),
)


@pytest.mark.parametrize("label,command", REDIRECT_FORMS,
                         ids=[one[0] for one in REDIRECT_FORMS])
def test_a_redirect_on_a_call_that_acts_on_the_link_itself(create_only, label,
                                                           command):
    """A redirect's target is no operand of the call that acts on the link
    itself: the write through the command's own link is judged at the
    link's target, create_only (ORCH-1770)."""
    code, tags = _judge(create_only, command)
    assert code == 10, (label, tags)
    assert "write-scopes/create_only" in tags, (label, tags)


def test_the_redirects_class_wall_twin_and_controls(create_only):
    """The class wall's twin answers class_not_granted, and every call that
    acts on the link itself by its own operands keeps its answer (the
    controls of ORCH-1770)."""
    code, tags = _judge(create_only,
                        "ln -s ../tests/test_units.py tally/x.py && "
                        "rm -f nothing > tally/x.py", agent=IMPLEMENTER)
    assert code == 10, (tags,)
    assert "write-scopes/class_not_granted" in tags, tags
    for command in ("ln -s ../tally/units.py tools/a.py && rm tools/a.py",
                    "ln -s ../tally/units.py tools/a.py && mv tools/a.py tools/b.py",
                    "ln -s ../tally/units.py tools/a.py && unlink tools/a.py",
                    "ln -s ../tally/units.py tools/a.py && git rm -f tools/a.py"):
        code, tags = _judge(create_only, command)
        assert code == 0, (command, tags)
        assert tags == [], tags
    (create_only.worktree / "tools").mkdir(exist_ok=True)
    os.symlink("../tally/units.py", create_only.worktree / "tools" / "slr.py")
    code, tags = _judge(create_only, "rm -f nothing > tools/slr.py")
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags


# --- ORCH-1771: every pair of the longest landing -------------------------------

def test_a_write_is_judged_at_every_pair_of_the_landing(create_only):
    """A link whose source is a name the command gave two literals is judged
    at the target of every pair of the landing, not at the first registered
    one alone (ORCH-1771): the base file the second literal names is kept."""
    command = ("T=../nothere.py; true && T=../tally/units.py; "
               'ln -s "$T" tools/nr.py && echo x > tools/nr.py')
    code, tags = _judge(create_only, command)
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags
    threaded = _thread_command(parse(command, str(create_only.worktree)))
    targets = write_targets(threaded.segments[-1])
    assert str(create_only.worktree / "tally" / "units.py") in targets, targets
    assert str(create_only.worktree / "nothere.py") in targets, targets
    code, tags = _judge(
        create_only,
        "T=../tally/units.py; true && T=../nothere.py; "
        'ln -s "$T" tools/nr2.py && echo x > tools/nr2.py')
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags
    code, tags = _judge(
        create_only,
        'T=nothere2.py; true && T=nothere3.py; '
        'ln -s "$T" tools/nr3.py && echo x > tools/nr3.py')
    assert code == 0, (tags,)
    assert tags == [], tags


# --- ORCH-1697: a move into a place the command itself makes --------------------

MADE_PLACE_FORMS = (
    ("link_landing_main",
     "ln -s .factory st && pushd st >/dev/null && echo x >> holdout/HS-001.md"),
    ("mkdir_landing_main",
     "mkdir -p .factory/new && pushd .factory/new >/dev/null && echo x > f.md"),
    ("git_directory_form",
     "mkdir -p .git/hooks2 && pushd .git/hooks2 >/dev/null && echo x > pre-commit"),
)


@pytest.mark.parametrize("label,command", MADE_PLACE_FORMS,
                         ids=[one[0] for one in MADE_PLACE_FORMS])
def test_a_move_into_a_place_the_command_itself_makes(story, label, command):
    """A move's directory is kept where it exists at the judging or where an
    earlier segment of the same command makes it — a folder a ``mkdir``
    names, a landing of the links overlay, the move then resolved through
    the link to its target (ORCH-1697): each form answers what its ``cd``
    twin answers, the door's form among them."""
    (story.root / "src").mkdir(exist_ok=True)
    code, tags = _run(story, command)
    assert code == 10, (label, tags)


def test_a_move_into_a_landing_of_the_devops_links_tool(create_only):
    """The create-only builder's move into a landing of the links overlay
    its own command makes is judged at the target beside the landing: the
    base's units.py is refused create_only (ORCH-1697)."""
    code, tags = _judge(create_only,
                        "ln -s ../tally tools/t; pushd tools/t >/dev/null; "
                        "echo x > units.py")
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags


def test_the_made_place_bound_holds(story, create_only):
    """The bound of the cure: ``pushd -n`` and a pushd of a folder nothing
    makes stay as they are, and the placed twin of the state form keeps its
    refusal (no write refused in its placed form passes unplaced)."""
    code, tags = _run(story, "pushd -n .factory >/dev/null; echo x > f.md")
    assert code == 0, (tags,)
    code, tags = _run(story, "pushd nowhere-made >/dev/null && echo x > f.md")
    assert code == 0, (tags,)
    code, tags = _run(story, "cd .factory && echo x >> holdout/HS-001.md")
    assert code == 10, (tags,)
    assert "write-scopes/shell_state_write" in tags, tags
    code, tags = _judge(create_only, "cd tally && echo x > units.py")
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags


# --- ORCH-1698: the link classes the one resolver answers -----------------------

RESOLVER_FORMS = (
    ("cp_into_a_made_landing", "ln -s ../tally tools/dl && cp tools/n/units.py tools/dl"),
    ("install_into_a_made_landing",
     "ln -s ../tally tools/dl2 && install tools/n/units.py tools/dl2"),
    ("mv_into_a_made_landing", "ln -s ../tally tools/dl4 && mv tools/n/units.py tools/dl4"),
    ("rsync_into_a_made_landing", "ln -s ../tally tools/dl3 && rsync tools/n/units.py tools/dl3"),
    ("cp_into_a_made_landing_slash",
     "ln -s ../tally tools/dl5 && cp tools/n/units.py tools/dl5/"),
    ("ln_over_a_made_landing",
     "ln -s ../tally tools/dl6 && ln -sf ../nothere/units.py tools/dl6"),
    ("a_chain_of_links",
     "ln -s ../tally tools/t && ln -s ../../tally/units.py tools/t/u.py && echo x > tools/t/u.py"),
    ("several_sources_into_a_folder",
     "ln -s ../../tally/units.py ../../tally/other.py tools/dir && echo x > tools/dir/units.py"),
    ("a_moved_link_carries_its_target",
     "ln -s ../tally/units.py tools/am.py && mv tools/am.py tools/bm.py && echo x > tools/bm.py"),
    ("a_copied_standing_link_carries_its_target",
     "cp -P tools/slq.py tools/cc.py && echo x > tools/cc.py"),
    ("rsync_keeping_a_standing_link",
     "rsync -l tools/slq.py tools/rc.py && echo x > tools/rc.py"),
    ("a_made_folder_answered_as_a_folder",
     "mkdir -p dq && ln -s ../tally dq && echo x > dq/tally/units.py"),
    ("busybox_ln", "busybox ln -s ../tally/units.py tools/bg.py && echo x > tools/bg.py"),
    ("an_unread_source",
     'ln -s "$SRC" tools/us.py && echo x > tools/us.py'),
)


@pytest.mark.parametrize("label,command", RESOLVER_FORMS,
                         ids=[one[0] for one in RESOLVER_FORMS])
def test_the_link_classes_the_resolver_answers(create_only, label, command):
    """The class of ORCH-954 answered by one resolver: a landing whose
    target is a folder answers as a folder for cp, mv, install, ln, rsync
    and ``rm -r``'s question; the overlay resolves through itself; every
    source of a several-sources link into a folder is a pair; a moved or
    link-kept link registers the new name; a made landing folder is read;
    ``busybox ln`` is read as ln; a source the reader cannot read is
    refused (ORCH-1698)."""
    code, tags = _judge(create_only, command)
    assert code == 10, (label, tags)
    assert "write-scopes/create_only" in tags, (label, tags)


def test_the_resolvers_controls_hold(create_only):
    """No control moved: a link to a new name of the story's own, the rm and
    mv of the link itself and the two-call form answer as they stood; the
    implementer's class wall takes the link's target the resolver adds."""
    (create_only.worktree / "tools").mkdir(exist_ok=True)
    for command in ("ln -s nothere2.py tools/kn.py && echo x > tools/kn.py",
                    "ln -s ../tally/units.py tools/kq.py && rm tools/kq.py",
                    "ln -s ../tally/units.py tools/km.py && mv tools/km.py tools/km2.py",
                    "ln -s ../tally/units.py tools/ku.py && unlink tools/ku.py"):
        code, tags = _judge(create_only, command)
        assert code == 0, (command, tags)
        assert tags == [], tags
    os.symlink("../tally/units.py", create_only.worktree / "tools" / "kt.py")
    code, tags = _judge(create_only, "printf 'x\\n' > tools/kt.py")
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags
    code, tags = _judge(create_only,
                        "ln -s ../tally tools/kl && cp tools/n/units.py tools/kl",
                        agent=IMPLEMENTER)
    assert code == 10, (tags,)
    assert "write-scopes/class_not_granted" in tags, tags


# --- the residual C2-1: shred writes through the link ---------------------------

SHRED_FORMS = (
    ("shred_u", "ln -s ../tally/units.py tools/sc5.py && shred -u tools/sc5.py"),
    ("shred_zu", "ln -s ../tally/units.py tools/sc7.py && shred -zu tools/sc7.py"),
    ("shred_plain", "ln -s ../tally/units.py tools/sc8.py && shred tools/sc8.py"),
)


@pytest.mark.parametrize("label,command", SHRED_FORMS,
                         ids=[one[0] for one in SHRED_FORMS])
def test_shred_writes_through_the_link(create_only, label, command):
    """``shred`` with and without its remove letter writes the file through
    the link: the call is no longer read as one that acts on the link
    itself, and the write through the command's own link is judged at the
    link's target, create_only (the residual co-final-product-303-C2-1)."""
    code, tags = _judge(create_only, command)
    assert code == 10, (label, tags)
    assert "write-scopes/create_only" in tags, (label, tags)


def test_shreds_controls_hold(create_only):
    """The calls that act on the link itself keep their answers beside the
    shred cure, and the two-call shred through a standing link is refused
    as it was."""
    for command in ("ln -s ../tally/units.py tools/sw.py && rm tools/sw.py",
                    "ln -s ../tally/units.py tools/swn.py && unlink tools/swn.py",
                    "ln -s ../tally/units.py tools/swg.py && git rm -f tools/swg.py",
                    "ln -s ../tally/units.py tools/swm.py && mv tools/swm.py tools/swm2.py"):
        code, tags = _judge(create_only, command)
        assert code == 0, (command, tags)
        assert tags == [], tags
    (create_only.worktree / "tools").mkdir(exist_ok=True)
    os.symlink("../tally/units.py", create_only.worktree / "tools" / "sws.py")
    code, tags = _judge(create_only, "shred -u tools/sws.py")
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags


# --- the residual C2-3: a bundled -t --------------------------------------------

BUNDLED_T_FORMS = (
    ("cp_ft", "cp -ft {dst} {src}"),
    ("mv_ft", "mv -ft {dst} {src}"),
    ("ln_st", "ln -st {dst} {src}"),
    ("install_dt", "install -Dt {dst} {src}"),
    ("cp_at", "cp -at {dst} {src}"),
    ("ln_vt", "ln -vt {dst} {src}"),
)


@pytest.mark.parametrize("label,template", BUNDLED_T_FORMS,
                         ids=[one[0] for one in BUNDLED_T_FORMS])
def test_a_bundled_target_directory_is_read(create_only, label, template):
    """A ``-t`` bundled behind other letters is read as the directory
    option with the next word for its value (the residual
    co-final-product-303-C2-3): the state-directory form is refused
    shell_state_write and the base-file form create_only, as its separate
    ``-t`` twin answers."""
    code, tags = _judge(create_only, template.format(dst=".factory/demo",
                                                     src="/tmp/a.txt"),
                        agent=DEVOPS)
    assert code == 10, (label, tags)
    code, tags = _judge(create_only, template.format(dst="tally",
                                                     src="/tmp/units.py"))
    assert code == 10, (label, tags)
    assert "write-scopes/create_only" in tags, (label, tags)


def test_the_bundled_t_states_and_reader(create_only, story):
    """The main session's ``cp -ft`` into the state directory answers
    shell_state_write as its separate twin does; ``ln -st`` makes the
    landing the reader judges; the fused spelling is read; ``rsync``'s
    ``-t`` is ``--times`` and takes no value."""
    code, tags = _run(story, "cp -ft .factory/demo /tmp/a.txt")
    assert code == 10, (tags,)
    assert "write-scopes/shell_state_write" in tags, tags
    code, tags = _run(story, "cp -t .factory/demo /tmp/a.txt")
    assert code == 10, (tags,)
    assert "write-scopes/shell_state_write" in tags, tags
    code, tags = _judge(create_only,
                        "ln -st tools ../tally/units.py && printf x > tools/units.py")
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags
    held = _thread_command(parse("cp -ft d s", "/wt")).segments[0]
    assert list(write_targets(held)) == ["/wt/d/s"]
    held = _thread_command(parse("ln -st d s", "/wt")).segments[0]
    assert list(write_targets(held)) == ["/wt/d/s"]
    held = _thread_command(parse("cp -ftd s", "/wt")).segments[0]
    assert list(write_targets(held)) == ["/wt/d/s"]
    held = _thread_command(parse("rsync -t a b", "/wt")).segments[0]
    assert list(write_targets(held)) == ["/wt/a/b"]


# --- ORCH-1700's write-reader half: removers behind xargs and busybox -----------

REMOVERS = (
    "unlink .factory/factory.toml",
    "xargs unlink .factory/factory.toml",
    "busybox unlink .factory/factory.toml",
    "shred .factory/factory.toml",
    "xargs shred .factory/factory.toml",
    "busybox shred .factory/factory.toml",
)


@pytest.mark.parametrize("agent", CALLERS, ids=lambda one: one or "main")
@pytest.mark.parametrize("command", REMOVERS, ids=[
    "unlink", "xargs-unlink", "busybox-unlink", "shred", "xargs-shred",
    "busybox-shred"])
def test_a_remover_behind_a_wrapper_is_read_as_the_plain_one(story, command,
                                                             agent):
    """A remover behind ``xargs`` and behind ``busybox`` is read as the
    plain one for every caller the rider names (ORCH-1700's write-reader
    half, through the whole registry): each form answers what its plain
    twin answers."""
    plain = " ".join(part for part in command.split()
                     if part not in ("xargs", "busybox"))
    code, tags = _run(story, command, agent, whole=True)
    base_code, base_tags = _run(story, plain, agent, whole=True)
    assert code == 10, (command, agent, tags)
    assert base_code == 10, (plain, agent, base_tags)
    assert tags == base_tags, (command, agent, tags, base_tags)


def test_the_wrapper_limits_hold(story):
    """The controls of the wrapper cure: an interpreter's own delete is
    named in the limits' words, and the tmp forms pass as they did. (The
    limit of the standard input stays: an operand the wrapper takes from
    its stdin is not read, and the test no longer pins the stdin-fed
    ``xargs unlink`` of a state file as allowed
    (co-final-product-357-C1-6).)"""
    code, tags = _run(story, "unlink /tmp/vsdd-357-wrapper.txt", whole=True)
    assert code == 0, (tags,)


XARGS_OPTION_FORMS = (
    ("n_separate", "xargs -n 1 unlink .factory/factory.toml",
     "unlink .factory/factory.toml"),
    ("P_separate", "xargs -P 4 rm .factory/factory.toml",
     "rm .factory/factory.toml"),
    ("d_separate", "xargs -d , unlink .factory/factory.toml",
     "unlink .factory/factory.toml"),
    ("max_chars", "xargs --max-chars 100 unlink .factory/factory.toml",
     "unlink .factory/factory.toml"),
    ("e_flag", "xargs -e unlink .factory/factory.toml",
     "unlink .factory/factory.toml"),
    ("i_flag", "xargs -i unlink .factory/factory.toml",
     "unlink .factory/factory.toml"),
)


@pytest.mark.parametrize("label,command,plain", XARGS_OPTION_FORMS,
                         ids=[one[0] for one in XARGS_OPTION_FORMS])
def test_an_xargs_option_with_a_value_hides_no_remover(story, label, command,
                                                       plain):
    """An ``xargs`` option that takes its value in the word after it
    (``-n 1``, ``-P 4``, ``-d ,``, ``--max-chars 100``) hides the remover no
    more: the wrapper form answers what the plain remover answers
    (ORCH-1700, through the whole registry)."""
    code, tags = _run(story, command, whole=True)
    assert code == 10, (label, tags)
    base_code, base_tags = _run(story, plain, whole=True)
    assert base_code == 10, (label, plain, base_tags)
    assert tags == base_tags, (label, tags, base_tags)


@pytest.mark.parametrize("label,command,agent,expected", (
    ("main_rule_alone", "echo a | xargs echo > .factory/factory.toml",
     None, "write-scopes/shell_state_write"),
    ("main_whole", "ls | xargs -n1 echo >> .factory/holdout/HS-001.md",
     None, "write-scopes/shell_state_write"),
    ("devops", "echo a | xargs echo > tally/units.py",
     DEVOPS, "write-scopes/create_only"),
    ("implementer", "echo a | xargs echo > .factory/factory.toml",
     IMPLEMENTER, "write-scopes/stray_state_path"),
))
def test_the_wrappers_redirect_targets_are_judged(create_only, label, command,
                                                  agent, expected):
    """The xargs reading keeps the segment's own redirect targets beside the
    wrapped call's: a write through the wrapper's redirects is judged as on
    the base (co-final-product-357-C1-2)."""
    code, tags = _judge(create_only, command, agent=agent,
                        whole=label.endswith("whole"))
    assert code == 10, (label, tags)
    assert expected in tags, (label, tags)


def test_the_reader_gives_both_targets_of_the_wrapper(tmp_path):
    """The xargs branch returns the segment's redirect targets and the
    wrapped call's: the reader names both (co-final-product-357-C1-2)."""
    moved = _thread_command(parse("xargs rm gone.txt > out.txt", str(tmp_path)))
    targets = write_targets(moved.segments[0])
    assert str(tmp_path / "out.txt") in targets, targets
    assert str(tmp_path / "gone.txt") in targets, targets


def test_a_relative_write_behind_an_unread_move_resolved_at_its_place(create_only):
    """A relative write behind a move after an unread link maker is resolved
    at the segment's own place and placements, not at the caller's working
    directory (ORCH-1792, the checker's case): the cd and pushd forms are
    refused as their unplaced twin is."""
    code, tags = _judge(
        create_only,
        "ln -s ../tally/units.py tools/e1.py $(true) && cd tools && echo x > e1.py")
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags
    code, tags = _judge(
        create_only,
        "ln -s ../tally/units.py tools/e2.py $(true) && pushd tools >/dev/null"
        " && echo x > e2.py")
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags


def test_the_unread_names_and_controls(create_only):
    """A link whose name the reader cannot read whole — a name the command
    never set, a loop variable's or a brace's landing — leaves the later
    unread-word write to the clause (ORCH-1698's (f), the checker): refused
    for the create-only builder, a landing of no class answering
    ``unread_link`` and one of the tests class ``create_only``, the link
    maker with no write staying exit 0."""
    forms = (
        ('ln -s ../tally/units.py "$N" && echo x > "$N"', "the_name",
         "write-scopes/unread_link"),
        ('ln -s ../tally/units.py "tools/$N" && echo x > "tools/$N"',
         "the_name_under_tools", "write-scopes/create_only"),
        ("for n in fa; do ln -s ../tally/units.py tools/$n.py; done; "
         "echo x > tools/fa.py", "a_loop_variables_landing",
         "write-scopes/create_only"),
        ("ln -s ../tally/units.py tools/{fb,fc}.py && echo x > tools/fb.py",
         "a_braces_landing", "write-scopes/create_only"),
    )
    for command, label, tag in forms:
        code, tags = _judge(create_only, command)
        assert code == 10, (label, tags)
        assert tag in tags, (label, tags)
    code, tags = _judge(create_only, 'ln -s ../tally/units.py "$N"')
    assert code == 0, (tags,)
    assert tags == [], tags


# --- ORCH-1698's (2): the walled half of the unread-word write ------------------

IMPL_UNREAD_WORD_FORMS = (
    ("name_at_the_root", 'ln -s tests/test_units.py "$N" && echo x > "$N"'),
    ("source_name_at_the_root", 'ln -s ../tally/units.py "$N" && echo x > "$N"'),
    ("source_under_tools", 'ln -s ../tally/units.py "tools/$N" && echo x > "tools/$N"'),
)


@pytest.mark.parametrize("label,command", IMPL_UNREAD_WORD_FORMS,
                         ids=[one[0] for one in IMPL_UNREAD_WORD_FORMS])
def test_the_walled_half_of_the_unread_word_write(create_only_fresh, label,
                                                  command):
    """The implementer's write by an unread word behind the link maker is
    refused ``unread_link`` — rule alone and through the whole registry —
    though its own full source grant covers the landing's place, and the
    main session's same forms answer 0 (ORCH-1698's (2), the ruling (T2)):
    never no block for a walled row because one full grant covers the
    landing."""
    code, tags = _judge(create_only_fresh, command, agent=IMPLEMENTER)
    assert code == 10, (label, tags)
    assert "write-scopes/unread_link" in tags, (label, tags)
    code, tags = _judge(create_only_fresh, command, agent=IMPLEMENTER, whole=True)
    assert code == 10, (label, tags)
    assert "write-scopes/unread_link" in tags, (label, tags)
    code, tags = _judge(create_only_fresh, command, agent=None)
    assert code == 0, (label, tags)
    assert tags == [], (label, tags)


# --- co-final-product-357-C1-4 (1) and (3): the landings of no class ------------

NO_CLASS_LANDING_FORMS = (
    ("notes_txt", "ln -s tests/test_units.py notes.txt $(true) && echo x > notes.txt"),
    ("notes2_txt", 'ln -s "$(echo tests/test_units.py)" notes2.txt && echo x > notes2.txt'),
    ("docs_txt", 'ln -s "$(echo tally/units.py)" docs.txt && echo x > docs.txt'),
)


def test_an_unclassified_landing_is_refused_unread_link(create_only_fresh):
    """Devops', the implementer's and the test-writer's landings of no class
    are each refused ``unread_link`` — rule alone and through the whole
    registry — while the main session and a caller of no page answer 0; the
    sentence names the landing and the step that works, no class the landing
    is not in (co-final-product-357-C1-4 (1) and (3), the ruling (T2))."""
    for label, command in NO_CLASS_LANDING_FORMS:
        for agent in (DEVOPS, IMPLEMENTER, "vsdd-factory:test-writer"):
            code, tags = _judge(create_only_fresh, command, agent=agent)
            assert code == 10, (label, agent, tags)
            assert "write-scopes/unread_link" in tags, (label, agent, tags)
            code, tags = _judge(create_only_fresh, command, agent=agent, whole=True)
            assert code == 10, (label, agent, tags)
            assert "write-scopes/unread_link" in tags, (label, agent, tags)
        for agent in (None, "vsdd-factory:other"):
            code, tags = _judge(create_only_fresh, command, agent=agent)
            assert code == 0, (label, agent, tags)
    # the sentence: the landing is named, the step that works is named, and
    # no class the landing is not in (C1-4 (3))
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(create_only_fresh.worktree)
    payload["agent_type"] = DEVOPS
    payload["agent_id"] = "round-test"
    payload["tool_input"] = {"command": NO_CLASS_LANDING_FORMS[0][1]}
    code, out, err = helpers.run_hook(payload, "gate", entries=(_rule_row(),),
                                      env=base_env(create_only_fresh.root))
    text = (out or "") + (err or "")
    assert code == 10, (code, text)
    assert "notes.txt is written behind it" in text, text
    assert "Make the link in a call of its own." in text, text
    assert "may only create files in the" not in text, text


# --- the checker's second look: the resolver, the carriers, the clause's row -----

CHAIN_FORMS = (
    ("a_source_through_the_first_link",
     "ln -s ../tally tools/ct && ln -s ct/units.py tools/cu.py"
     " && echo x > tools/cu.py"),
    ("a_link_beneath_a_link",
     "ln -s ../tally tools/cv && ln -s cv tools/cw && echo x > tools/cw/units.py"),
    ("a_chain_of_three_links",
     "ln -s ../tally tools/c1 && ln -s c1 tools/c2 && ln -s c2 tools/c3"
     " && echo x > tools/c3/units.py"),
)


@pytest.mark.parametrize("label,command", CHAIN_FORMS,
                         ids=[one[0] for one in CHAIN_FORMS])
def test_the_chains_landings_are_resolved(create_only, label, command):
    """The overlay resolves through itself: a second link whose source names
    the first link's landing, and a link made beneath a link, are judged at
    the base's file (ORCH-1698's (b), the checker)."""
    code, tags = _judge(create_only, command)
    assert code == 10, (label, tags)
    assert "write-scopes/create_only" in tags, (label, tags)


def test_the_chains_targets_are_resolved_to_the_end(tmp_path):
    """The three-link chain's write is judged at the first link's target:
    the resolver's walk runs the overlay's own hops to the end, and the
    chain of three links is a case of the reader's own answer
    (co-final-product-357-C2-2's chain)."""
    root = tmp_path / "proj"
    (root / "tally").mkdir(parents=True)
    (root / "tally" / "units.py").write_text("UNITS = 1\n", encoding="utf-8")
    (root / "tools").mkdir()
    moved = _thread_command(parse(
        "ln -s ../tally tools/c1 && ln -s c1 tools/c2 && ln -s c2 tools/c3"
        " && echo x > tools/c3/units.py", str(root)))
    targets = write_targets(moved.segments[3])
    assert str(root / "tally" / "units.py") in targets, targets


REVERSED_CHAIN_FORMS = (
    ("a_reversed_chain_of_two_links",
     "ln -s r8 tools/r9.py && ln -s ../tally/units.py tools/r8"
     " && echo x > tools/r9.py"),
    ("a_reversed_chain_of_three_links",
     "ln -s r5 tools/r6 && ln -s r4 tools/r5 && ln -s ../tally tools/r4"
     " && echo x > tools/r6/units.py"),
)


@pytest.mark.parametrize("label,command", REVERSED_CHAIN_FORMS,
                         ids=[one[0] for one in REVERSED_CHAIN_FORMS])
def test_the_reversed_chains_are_resolved(create_only, label, command):
    """A chain whose links are made in the reverse order — each link's own
    source naming a landing registered after it — is judged at the base's
    file as the forward chain is: every pair's target is resolved through
    the whole overlay when the write is judged
    (co-final-product-357-r2-C1-3)."""
    code, tags = _judge(create_only, command)
    assert code == 10, (label, tags)
    assert "write-scopes/create_only" in tags, (label, tags)


def test_the_reversed_chains_targets_are_resolved_to_the_end(tmp_path):
    """The reader's own answer of the reversed chains: the write through the
    chain reaches the base's file, whose pairs the registration alone never
    resolved (co-final-product-357-r2-C1-3)."""
    root = tmp_path / "proj"
    (root / "tally").mkdir(parents=True)
    (root / "tally" / "units.py").write_text("UNITS = 1\n", encoding="utf-8")
    (root / "tools").mkdir()
    moved = _thread_command(parse(
        "ln -s r5 tools/r6 && ln -s r4 tools/r5 && ln -s ../tally tools/r4"
        " && echo x > tools/r6/units.py", str(root)))
    targets = write_targets(moved.segments[3])
    assert str(root / "tally" / "units.py") in targets, targets
    moved = _thread_command(parse(
        "ln -s r8 tools/r9.py && ln -s ../tally/units.py tools/r8"
        " && echo x > tools/r9.py", str(root)))
    targets = write_targets(moved.segments[2])
    assert str(root / "tally" / "units.py") in targets, targets


def test_rsync_dash_a_keeps_the_links(create_only):
    """``rsync -a`` implies ``-l``: a copy that keeps the links it reads
    registers the new name (ORCH-1698's (d), the checker), where its
    ``cp -a`` twin answers as it always did."""
    code, tags = _judge(
        create_only, "rsync -a tools/slq.py tools/ra.py && echo x > tools/ra.py")
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags
    code, tags = _judge(
        create_only, "cp -a tools/slq.py tools/ca.py && echo x > tools/ca.py")
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags


CARRIER_LINK_SHAPES = (
    ("cp_al", "cp -al tally/units.py tools/hl.py && echo x > tools/hl.py"),
    ("cp_Rl", "cp -Rl tally tools/hl3 && echo x > tools/hl3/units.py"),
    ("cp_lR", "cp -lR tally tools/hl4 && echo x > tools/hl4/units.py"),
    ("cp_dl", "cp -dl tally/units.py tools/hl10.py && echo x > tools/hl10.py"),
    ("cp_Rs", "cp -Rs {wt}/tally tools/hl5 && echo x > tools/hl5/units.py"),
    ("cp_as", "cp -as {wt}/tally/units.py tools/hl6.py && echo x > tools/hl6.py"),
)


@pytest.mark.parametrize("label,template", CARRIER_LINK_SHAPES,
                         ids=[one[0] for one in CARRIER_LINK_SHAPES])
def test_a_cp_with_a_link_shape_keeps_it(create_only, label, template):
    """A ``cp`` whose keeper letters ride with a link shape keeps the shape:
    ``-l`` and ``-s`` make the link they make, and the write through it is
    judged at the link's target (co-final-product-357-C1-3)."""
    command = template.format(wt=create_only.worktree)
    code, tags = _judge(create_only, command)
    assert code == 10, (label, tags)
    assert "write-scopes/create_only" in tags, (label, tags)


def test_the_shapes_twins_hold(create_only):
    """No control moved: the plain link shapes answer as they did."""
    worktree = str(create_only.worktree)
    for command in ("cp -l tally/units.py tools/tw1.py && echo x > tools/tw1.py",
                    f"cp -rs {worktree}/tally tools/tw2"
                    " && echo x > tools/tw2/units.py",
                    f"cp -s {worktree}/tally/units.py tools/tw3.py"
                    " && echo x > tools/tw3.py"):
        code, tags = _judge(create_only, command)
        assert code == 10, (command, tags)
        assert "write-scopes/create_only" in tags, (command, tags)


def test_the_clause_leaves_a_full_grant_alone(create_only, story):
    """A caller a full grant of the project class covers — the main
    session, a caller of no page — stands behind neither a create-only
    grant nor a class wall: the clause is silent where its plain twin
    answers 0; a walled row whose own full grant covers the landing is
    refused all the same (co-final-product-357-C1-4, the ruling (T2))."""
    for command in (
        'ln -sfn "$(pwd)/build" out && echo x > out/log.txt',
        "ln -s tally/units.py tools/m6.py $(true) && echo x > tools/m6.py",
    ):
        code, tags = _run(story, command)
        assert code == 0, (command, tags)
        assert "write-scopes" not in " ".join(tags), (command, tags)
    code, tags = _judge(
        create_only,
        "ln -s units.py tally/y.py $(true) && echo x > tally/y.py",
        agent=IMPLEMENTER)
    assert code == 10, (tags,)
    assert "write-scopes/unread_link" in tags, tags
    # the create-only builder's forms keep their refusal with the step that
    # works named (the devops forms of the ORCH-1792 entry)


# --- the reader's own record the landed rows measure -----------------------------

def test_the_readings_reach_the_pairs(tmp_path):
    """A name the command gave a literal reaches the overlay as a pair: the
    landing and its target are one reading of the link maker's words
    (ORCH-954's named source)."""
    root = tmp_path / "proj"
    (root / "tally").mkdir(parents=True)
    (root / "tally" / "units.py").write_text("UNITS = 1\n", encoding="utf-8")
    (root / "tools").mkdir()
    moved = _thread_command(parse(
        'T=../tally/units.py; ln -s "$T" tools/ns.py && echo x > tools/ns.py',
        str(root)))
    targets = write_targets(moved.segments[2])
    assert str(root / "tally" / "units.py") in targets, targets


def test_the_walk_records_the_placed_directories(tmp_path):
    """A placed directory stands among the candidates the later segments'
    writes are judged at (ORCH-879)."""
    root = tmp_path / "proj"
    (root / ".factory" / "demo").mkdir(parents=True)
    moved = _thread_command(parse(
        "pushd .factory >/dev/null && echo x >> demo/a.txt", str(root)))
    assert str(root) in moved.segments[1].placements
    assert str(root / ".factory") in moved.segments[1].placements


def test_the_walk_judges_at_the_longest_landing(tmp_path):
    """A write two parts beneath a directory link is judged at the link's
    target with the path beneath it carried, not at the link's target
    itself (ORCH-954's longest landing)."""
    root = tmp_path / "proj"
    (root / "tally").mkdir(parents=True)
    (root / "tally" / "units.py").write_text("UNITS = 1\n", encoding="utf-8")
    (root / "tools").mkdir()
    moved = _thread_command(parse(
        "ln -s ../tally tools/t && ln -s ../../tally/units.py tools/t/y.py"
        " && echo x > tools/t/y.py", str(root)))
    targets = write_targets(moved.segments[2])
    assert str(root / "tally" / "units.py") in targets, targets


# --- the reader's own answers the classes ride on -------------------------------

def test_the_overlay_records_the_rounds_landings():
    """The reader's own record, beside the wall: an unplaced write behind an
    unread link maker carries the landing the maker leaves, a ``mkdir``'s
    folder stands for the walk, and a carried link registers its new name."""
    th = _thread_command(parse("ln -s ../tally/units.py tools/g.py $(true) "
                               "&& echo x > tools/g.py", "/wt"))
    assert th.segments[1].unread_links == ("/wt/tools/g.py", "/wt/$(true)")
    assert write_targets(th.segments[1]) == ("/wt/tools/g.py",)
    th = _thread_command(parse("mkdir -p .factory/new && pushd .factory/new "
                               ">/dev/null && echo x > f.md", "/wt"))
    assert th.segments[2].placements == ("/wt", "/wt/.factory/new")
    th = _thread_command(parse("ln -s ../tally/units.py tools/a.py && "
                               "mv tools/a.py tools/b.py && echo x > tools/b.py",
                               "/wt"))
    assert th.segments[2].links == (
        ("/wt/tools/a.py", "/wt/tally/units.py"),
        ("/wt/tools/b.py", "/wt/tally/units.py"))


# --- the pass's cures: rsync's long spellings, the xargs both-ways reading,
# --- the bundled -t differential ---------------------------------------------

LONG_RSYNC_FORMS = (
    "rsync --archive tools/slq.py tools/rd.py && echo x > tools/rd.py",
    "rsync --links tools/slq.py tools/rl.py && echo x > tools/rl.py",
)


def test_rsyncs_long_spellings_keep_the_links(create_only):
    """``rsync --archive`` and ``--links`` keep the links their short
    letters keep: the copy registers the new name and the write through it
    is judged at the link's target, create_only (ORCH-1698's (3), the
    ruling (T3) — one table of the spellings, the letters ``l`` and ``a``
    and the long names)."""
    for command in LONG_RSYNC_FORMS:
        code, tags = _judge(create_only, command)
        assert code == 10, (command, tags)
        assert "write-scopes/create_only" in tags, (command, tags)


def test_rsyncs_regular_file_control_holds(create_only):
    """The control of the keeper's row: ``rsync -a`` of a regular file
    registers no name, and the write after the copy is the ordinary create
    its ``cp -a`` twin answers (co-final-product-357-C2-2's control)."""
    code, tags = _judge(
        create_only, "rsync -a tally/units.py tools/rx.py && echo x > tools/rx.py")
    assert code == 0, (tags,)
    assert tags == [], tags


UNKNOWN_XARGS_FORMS = (
    "xargs --process-slot-var V rm .factory/factory.toml",
    "xargs -J % rm .factory/factory.toml",
    "xargs -S 255 rm .factory/factory.toml",
    "xargs -R 2 rm .factory/factory.toml",
    "xargs --max-lines rm .factory/factory.toml",
)


@pytest.mark.parametrize("agent", (None, DEVOPS), ids=("main", "devops"))
@pytest.mark.parametrize("command", UNKNOWN_XARGS_FORMS,
                         ids=("slot_var", "J", "S", "R", "max_lines"))
def test_an_unknown_xargs_option_hides_no_remover(story, command, agent):
    """An ``xargs`` option word the tables do not know as a plain flag is
    read both ways, as a flag and as an option with a separate value, and
    the targets of both readings are judged; the options whose value is
    optional and joined never take a separate word — every spelling answers
    what the plain remover of the same file answers (ORCH-1700, ORCH-1981,
    the ruling (T4), through the whole registry)."""
    plain = " ".join(
        part for part in command.split()
        if part not in ("xargs", "--process-slot-var", "-J", "-S", "-R",
                        "--max-lines", "V", "%", "255", "2"))
    code, tags = _run(story, command, agent, whole=True)
    assert code == 10, (command, agent, tags)
    base_code, base_tags = _run(story, plain, agent, whole=True)
    assert base_code == 10, (plain, agent, base_tags)
    assert tags == base_tags, (command, agent, tags, base_tags)


PLAIN_FLAG_XARGS_FORMS = (
    ("i", "xargs -i echo rm .factory/factory.toml"),
    ("e", "xargs -e echo rm .factory/factory.toml"),
    ("l", "xargs -l echo rm .factory/factory.toml"),
    ("eof", "xargs --eof echo rm .factory/factory.toml"),
    ("replace", "xargs --replace echo rm .factory/factory.toml"),
    ("zero", "xargs -0 echo rm .factory/factory.toml"),
    ("r", "xargs -r echo rm .factory/factory.toml"),
)


@pytest.mark.parametrize("label,command", PLAIN_FLAG_XARGS_FORMS,
                         ids=[one[0] for one in PLAIN_FLAG_XARGS_FORMS])
def test_a_plain_flag_xargs_option_takes_no_separate_word(story, label, command):
    """A word of the plain-flag table — the plain flags and the
    optional-and-joined value options — is read as a flag alone: the word
    after it is the program, which writes nothing, where the wrapped remover
    answers as the plain one (co-final-product-357-r2-C1-1, the ruling
    (T4))."""
    code, tags = _run(story, command)
    assert code == 0, (label, tags)
    assert tags == [], (label, tags)
    for wrapped in ("xargs -i rm .factory/factory.toml",
                    "xargs --max-lines rm .factory/factory.toml"):
        code, tags = _run(story, wrapped)
        plain_code, plain_tags = _run(story, "rm .factory/factory.toml")
        assert code == 10, (wrapped, tags)
        assert tags == plain_tags, (wrapped, tags, plain_tags)


BUNDLED_DIFFERENTIAL = (
    ("cp_ft", "cp -ft", "cp -f -t", ".factory/demo", "/tmp/a.txt"),
    ("cp_at", "cp -at", "cp -a -t", ".factory/demo", "/tmp/a.txt"),
    ("cp_st", "cp -st", "cp -s -t", ".factory/demo", "/tmp/a.txt"),
    ("mv_ft", "mv -ft", "mv -f -t", ".factory/demo", "/tmp/a.txt"),
    ("ln_st", "ln -st", "ln -s -t", ".factory/demo", "/tmp/a.txt"),
    ("ln_vt", "ln -vt", "ln -v -t", ".factory/demo", "/tmp/a.txt"),
    ("install_Dt", "install -Dt", "install -D -t", ".factory/demo", "/tmp/a.txt"),
    ("cp_ft_tally", "cp -ft", "cp -f -t", "tally", "/tmp/units.py"),
    ("cp_at_tally", "cp -at", "cp -a -t", "tally", "/tmp/units.py"),
    ("cp_st_tally", "cp -st", "cp -s -t", "tally", "/tmp/units.py"),
    ("mv_ft_tally", "mv -ft", "mv -f -t", "tally", "/tmp/units.py"),
    ("ln_st_tally", "ln -st", "ln -s -t", "tally", "/tmp/units.py"),
    ("ln_vt_tally", "ln -vt", "ln -v -t", "tally", "/tmp/units.py"),
    ("install_Dt_tally", "install -Dt", "install -D -t", "tally", "/tmp/units.py"),
    # the seven kinds the ruling (N5) names, by their own words, with the
    # plain twins TW1, TW7, TW3, TW9, TW5, TW16 and TW18 of cells-supp.json
    ("tw1_cp_ft_tally_u0", "cp -ft", "cp -f -t", "tally", "tools/u0.py"),
    ("tw7_cp_at_tally_u0", "cp -at", "cp -a -t", "tally", "tools/u0.py"),
    ("tw3_ln_st_tally_u0", "ln -st", "ln -s -t", "tally", "tools/u0.py"),
    ("tw9_ln_vt_tally_u0", "ln -vt", "ln -v -t", "tally", "tools/u0.py"),
    ("tw5_install_Dt_tally_u0", "install -Dt", "install -D -t", "tally",
     "tools/u0.py"),
    ("tw16_cp_ft_tools", "cp -ft", "cp -f -t", "tools", "tally/units.py"),
    ("tw18_cp_ft_tests", "cp -ft", "cp -f -t", "tests", "tally/units.py"),
)


@pytest.mark.parametrize("label,bundled,plain,dst,src", BUNDLED_DIFFERENTIAL,
                         ids=[one[0] for one in BUNDLED_DIFFERENTIAL])
def test_the_bundled_t_answers_as_its_plain_twin(story, label, bundled, plain,
                                                 dst, src):
    """A bundled target-directory letter reads as the option with the next
    word for its value: every bundled form answers what its plain twin
    answers, for every caller the round's tests name (the ruling (T6),
    through the whole registry, in the story's world)."""
    for agent in CALLERS:
        code, tags = _run(story, f"{bundled} {dst} {src}", agent, whole=True)
        twin_code, twin_tags = _run(story, f"{plain} {dst} {src}", agent,
                                    whole=True)
        assert (code, tags) == (twin_code, twin_tags), (label, agent, dst)


@pytest.mark.parametrize("label,bundled,plain,dst,src", BUNDLED_DIFFERENTIAL,
                         ids=[one[0] for one in BUNDLED_DIFFERENTIAL])
def test_the_bundled_t_answers_as_its_plain_twin_in_the_story(create_only,
                                                              label, bundled,
                                                              plain, dst, src):
    """The same differential in the create-only world: every bundled form
    answers what its plain twin answers, for every caller the round's tests
    name (the ruling (T6))."""
    for agent in CALLERS:
        code, tags = _judge(create_only, f"{bundled} {dst} {src}", agent=agent)
        twin_code, twin_tags = _judge(create_only, f"{plain} {dst} {src}",
                                      agent=agent)
        assert (code, tags) == (twin_code, twin_tags), (label, agent, dst)
