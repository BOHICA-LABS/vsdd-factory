"""The round co-final-product-518 (one entry: fix-hook-caller-C1-1, one
pass): the decoder of the auto-allow rule takes a single-quoted token of one
run only, so it never accepts a token its lexer cannot hand it and never
gives a word the shell would not; the cross test draws the joined form and
states the promise as the pattern's one-run subset; the twin test's docstring
credits the permit of a plain ``vsdd`` call to ``is_vsdd_call``. A command
holding an apostrophe-joined word is asked, never auto-allowed, except a
plain ``vsdd`` call. The narrow second pass measures the claims: the rule's
own answer stands beside the hook's allow in the twin's world, the proof of
the joined word's refusal is laid in the case worlds where the one-run twin
is permitted, and the lexer's own refusal is asserted."""

from __future__ import annotations

import json

#: The apostrophe-joined form the published one-argument pattern takes
#: (widen-prelude-r5-C1-1): two single-quoted runs joined by an escaped
#: quote; the shell's word is ``a'b``.
JOIN_FORM = "'a'\\''b'"

#: The twin test's folder name, apostrophe and all: every quoted word of a
#: path that holds it is written as quoted runs joined by an escaped quote.
TWIN_FOLDER = "Bob's é x"


def test_the_decoder_takes_one_run_only():
    """``_decode`` refuses the joined form and its assignment twin — the base
    stripped the outer pair of quotes alone and gave a word the shell does
    not — and the lexer refuses the form before it, so ``read_command`` is
    ``None``; the lexer's own refusal is asserted beside the reader's, for a
    ``read_command`` of ``None`` alone does not say which of the two refused;
    every other answer stands as on the base: the one-run controls, the
    double-quoted branch, the ``=`` prefix and the wide reading of the git
    rows."""
    from vsdd.rules import auto_allow

    # the joined form: refused by the reader and by the decoder alike
    assert auto_allow.read_command("ls " + JOIN_FORM) is None
    # the lexer's own refusal, which read_command's None does not isolate
    assert auto_allow._tokenise("ls " + JOIN_FORM) == []
    assert auto_allow._decode(JOIN_FORM) is None
    assert auto_allow._decode("x=" + JOIN_FORM) is None
    # the one-run controls answer as on the base
    assert auto_allow._decode("'ab'") == "ab"
    assert auto_allow._decode("x='ab'") == "x=ab"
    assert auto_allow._decode("''") == ""
    assert auto_allow._decode("ab") == "ab"
    calls = auto_allow.read_command("ls 'ab' x='cd' bar")
    assert calls is not None and len(calls) == 1
    assert calls[0].args == ("ab", "x=cd", "bar")
    # the double-quoted branch and the wide git reading stand
    assert auto_allow._decode('"x"') == "x"
    assert auto_allow._decode('a="y z"') == "a=y z"
    assert auto_allow.read_command('ls "x"') is not None
    assert auto_allow._decode("HEAD~2^2", rev_words=True) == "HEAD~2^2"
    assert auto_allow.read_command("git log HEAD~2^2") is not None
    assert auto_allow.read_command("git log --oneline HEAD") is not None


def test_through_the_hook_the_twin_world_keeps_its_answers(tmp_path):
    """In the landed twin test's world the ``vsdd`` call with the joined word
    keeps exit 0 and its marker — the landed test replayed whole, its
    builders imported and not copied; the hook's allow for the clerk's
    ``vsdd`` call is the hook core's answer for the caller marker and is not
    asserted by this test; the rule's own permit is asserted. Behind the
    replay, what the clerk meets: the rule's own answer for the ``vsdd`` call
    is a permit whose reason is ``auto-allow (off): vsdd`` — the plain-vsdd
    reading, not the command forms — and the auto-allow row alone gives a
    sibling that is no ``vsdd`` call, holding the joined word of the twin's
    own project, no decision: it is asked. No word gets a permit from a
    command form in this world — the project's scope is off, it holds no
    story worktree and the clerk's row runs the tool alone — so these cells
    say what the clerk meets and are no proof of the reading; the proof is
    the case-worlds test."""

    from tests.hooks import runner_helpers as helpers
    from tests.hooks import test_auto_allow_inputs as twin
    from tests.hooks.test_runner import base_env, bash_call
    from vsdd.hooks.model import Ctx
    from vsdd.rules import auto_allow

    twin.test_widen_c1_1_clerk_relays_pass_and_mark_with_auto_allow_aboard(
        tmp_path
    )

    project = helpers.make_project(tmp_path / TWIN_FOLDER)
    word = "'" + str(project).replace("'", "'\\''") + "'"
    # the rule's own answer for the twin's first template, as the twin's
    # clerk, on a context of the twin's own payload and environment with the
    # configuration the project itself gives the rule
    vsdd_payload = bash_call(project, "vsdd -C {word} status --json".format(word=word))
    vsdd_payload["agent_id"] = "agent-aa"
    vsdd_payload["agent_type"] = "vsdd-factory:clerk"
    ctx = Ctx(vsdd_payload, base_env(project), "gate", str(project))
    answer = auto_allow.check(ctx, ctx.project.rule_config("auto-allow"))
    assert answer is not None, answer
    assert answer.reason == "auto-allow (off): vsdd", answer.reason

    # the sibling takes the joined word of the twin's own project; the
    # auto-allow row alone gives it no decision
    payload = bash_call(project, "ls " + word)
    payload["agent_id"] = "agent-aa"
    payload["agent_type"] = "vsdd-factory:clerk"
    code, out, err = helpers.run_hook(
        payload, "gate", entries=(twin.ROW,), env=base_env(project)
    )
    assert code == 0, err
    decision = None
    if out.strip():
        decision = (
            json.loads(out)
            .get("hookSpecificOutput", {})
            .get("permissionDecision")
        )
    assert decision is None, out  # no decision: the sibling is asked


def test_in_the_case_worlds_the_one_run_twin_is_permitted_and_the_joined_twin_is_asked(
    tmp_path, monkeypatch
):
    """The proof of the joined word's refusal, in the case project of the
    landed rows test laid by its own builder twice: under the test's folder,
    whose path holds a blank and an accent and no apostrophe, so every quoted
    word of it is ONE RUN, and under the twin test's folder name, which holds
    an apostrophe, so every quoted word of its path is the joined form. The
    stand-in providers are installed as the landed fixture ``project``
    installs them.
    Each cell is asked of the rule's own function, the caller the
    implementer: at ``extended`` the sibling ``ls`` on the quoted worktree
    gets the one-run permit ``auto-allow (extended): read`` and the joined
    twin gets no decision; at ``core`` the corpus's own ``rules-order-11``,
    as the landed loader lays it in each world, gets ``auto-allow (core):
    command, filter`` and its joined twin none. The joined-world assertions
    go red when the reader is taught the joined form: the joined twin then
    answers as the one-run twin."""

    from tests.hooks import test_auto_allow_rows as rows_test
    from tests.hooks.test_ordinary_commands import corpus
    from vsdd.hooks.model import Ctx, RuleConfig
    from vsdd.rules import auto_allow

    rows_test._write_standin_tree(tmp_path / "standin-plugin")
    rows_test._install_standin(monkeypatch, tmp_path / "standin-plugin")

    def ask(root, worktree, command, scope):
        """The rule's own answer, the context as the landed ``_ctx`` lays it
        (the same payload keys and environment, its ``cwd`` the cell's own
        folder: the worktree for a cell of the worktree)."""
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "session_id": "s",
            "cwd": str(worktree),
            "permission_mode": "default",
            "tool_input": {"command": command},
            "agent_type": "vsdd-factory:implementer",
            "agent_id": "a",
        }
        judged = ["write-scopes", "gate-guard", "merge-guard", "read-walls", "secrets"]
        env = {"VSDD_FACTORY_ROOT": str(root), "AA_JUDGING": json.dumps(judged)}
        ctx = Ctx(payload, env, "gate", str(root))
        return auto_allow.check(ctx, RuleConfig(options={"scope": scope}))

    for scope, permitted_reason in (
        ("extended", "auto-allow (extended): read"),
        ("core", "auto-allow (core): command, filter"),
    ):
        one_run_root, one_run_wt = rows_test.make_case_project(
            tmp_path / scope, scope
        )
        joined_root, joined_wt = rows_test.make_case_project(
            tmp_path / scope / TWIN_FOLDER, scope
        )
        if scope == "extended":
            # the round's own spelling: the sibling `ls` on the quoted
            # worktree of each world
            one_run_command = "ls '" + str(one_run_wt).replace("'", "'\\''") + "'"
            joined_command = "ls '" + str(joined_wt).replace("'", "'\\''") + "'"
        else:
            # the corpus's own entry, as the landed loader lays it in each
            # world (an apostrophe in the worktree's path is laid as the
            # escaped-quote join)
            laid = {
                entry["name"]: entry["command"]
                for entry in corpus(root=str(one_run_root), wt=str(one_run_wt))
            }
            laid_joined = {
                entry["name"]: entry["command"]
                for entry in corpus(root=str(joined_root), wt=str(joined_wt))
            }
            one_run_command = laid["rules-order-11"]
            joined_command = laid_joined["rules-order-11"]
        one_run = ask(one_run_root, one_run_wt, one_run_command, scope)
        assert one_run is not None, one_run  # the one-run twin's permit
        assert one_run.reason == permitted_reason, one_run.reason
        joined = ask(joined_root, joined_wt, joined_command, scope)
        assert joined is None, joined  # the joined twin: asked, never allowed
