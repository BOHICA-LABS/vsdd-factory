"""The spelling the methods teach, tied to the rule through the real hook.

The methods carry the command and git sentences of ORCH-312's way A (the one
source: ``tests/lint/test_method_command_spelling.py``, whose constants this
module imports). This test asks the real hook runner — the rule's own entry
and its stand-ins, as ``test_auto_allow_rows`` stands them — what each form
gets: for the plugin's implementer and test-writer in a story worktree of the
sample project, at the scopes ``core`` and ``extended``, with the project's
configured test command as ``vsdd config --json`` prints it, every form the
sentences name gets the rule's permit and every form the real run of
2026-12-03 saw refused gets none, except the forms ``READS_BY_SCOPE``
holds, which the rule reads at ``extended``. Measured on 7adbeb59,
2026-12-04; the git forms `rm`, `mv` and `restore` on fix-git-write-rows
(99da6fec), 2026-12-04; the forms ``READS_BY_SCOPE`` holds measured at both
scopes on rules-bash as joined (cc69e29e on 1894c756), 2026-12-04.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_auto_allow_rows import _install_standin, ROW, make_worktree_readable
from tests.lint.test_method_command_spelling import (
    COMMAND_SENTENCE,
    GIT_SENTENCE,
    MEASURED_FILTERS,
)
from vsdd.rules import auto_allow

NEXT = Path(__file__).resolve().parents[2]
METHODS = NEXT / "plugins" / "vsdd-factory" / "methods"
BIN_VSDD = NEXT / "plugins" / "vsdd-factory" / "bin" / "vsdd"

STORY = "S-1.02"

#: The configured test command of the sample project: the shape of the real
#: run's configured command (ORCH-312's probe 7).
TEST_COMMAND = "uv run --no-project python tools/junit_runner.py"

CALLERS = ("vsdd-factory:implementer", "vsdd-factory:test-writer")
SCOPES = ("core", "extended")

#: The suffixes the command sentence names, each with the concrete spelling
#: measured through the real hook: the fragment as the sentence carries it
#: and the tail the typed command grows. The bare form is the sentence's
#: `cd <worktree> && <the command as the configuration prints it>` itself.
FORMS = (
    ("` 2>&1`", " 2>&1"),
    ("`| tail -n <N>`", " 2>&1 | tail -n 20"),
    ("`| head -n <N>`", " 2>&1 | head -n 20"),
    ("`| wc -l`", " 2>&1 | wc -l"),
    ("`| grep <one pattern>`", " 2>&1 | grep FAILED"),
)

#: The git spellings the git sentence backs: one verb a call, `-C` the
#: worktree. `diff` and the head's id form are measured too: the sentence
#: names them as read (the tie below holds them equal to the rule's table).
#: `rm`, `mv` and `restore` stand here since the round fix-git-write-rows
#: moved them from the refused forms: the rule's table reads them now.
GIT_FORMS = (
    ("git-add", "git -C '{wt}' add src/stats.py"),
    ("git-commit", "git -C '{wt}' commit -m story-leg"),
    ("git-status", "git -C '{wt}' status --short"),
    ("git-diff", "git -C '{wt}' diff"),
    ("git-log-head", "git -C '{wt}' log -1 --format=%H"),
    ("git-rm", "git -C '{wt}' rm src/stats.py"),
    ("git-mv", "git -C '{wt}' mv src/stats.py src/stats2.py"),
    ("git-restore", "git -C '{wt}' restore src/stats.py"),
)

#: The spellings the real run saw refused, with the platform's own reasons
#: (ORCH-312's problem): each gets no permit from the rule, whatever the
#: sentence's promise. ``no-cd-elsewhere`` is the configured command typed
#: bare from a directory that is neither the root nor a worktree.
REFUSED_FORMS = (
    ("pipe-true", "cd '{wt}' && {tc} || true"),
    ("semi-echo", "cd '{wt}' && {tc}; echo exit=$?"),
    ("semi-grep", "cd '{wt}' && {tc} 2>&1 | tail -20; grep -c x build/junit.xml"),
    ("no-cd-elsewhere", "{tc}"),
    ("unittest", "cd '{wt}' && python -m unittest discover -s tests"),
)

#: The two git forms the rule does not read at every scope (ORCH-442): at
#: ``extended`` the git reader holds `rev-parse` in its extended read table
#: and reads a chain segment by segment, so each form gets the rule's
#: permit; at ``core`` the verb the approval table does not hold leaves each
#: form the ordinary prompt. Measured 2026-12-04 through the real hook, the
#: four cells — the two forms, permitted at ``extended``, refused at
#: ``core``.
READS_BY_SCOPE = (
    ("cd-git-chain",
     "cd '{wt}' && git add src/stats.py && git commit -m x && git rev-parse HEAD"),
    ("git-rev-parse-head", "git -C '{wt}' rev-parse HEAD"),
)

FILTER_LEAD = "one filter the approval rule reads ("

VERB_LEAD = "the approval rule reads "


FACTORY = (
    "schema = 1\n\n[hooks.rules.auto-allow]\nscope = \"{scope}\"\n\n[commands]\n"
    "test = \"" + TEST_COMMAND + "\"\n"
    "lint = \"ruff check .\"\n"
)


def _project(tmp: Path, scope: str):
    """One sample project of the scope, with a story worktree that holds the
    files the git spellings name and the runner the command names."""
    holder = tmp / f"story-{scope}"
    holder.mkdir(parents=True, exist_ok=True)
    root = helpers.make_project(holder, story=STORY)
    worktree = root / ".worktrees" / STORY
    (worktree / "tools").mkdir(parents=True, exist_ok=True)
    (worktree / "tools" / "junit_runner.py").write_text("# runner\n", encoding="utf-8")
    (worktree / "src").mkdir(parents=True, exist_ok=True)
    (worktree / "src" / "stats.py").write_text("x = 1\n", encoding="utf-8")
    # the worktree a repository git reads: the taught spelling's rename to a
    # new name asks the reading of the destination (ORCH-602)
    make_worktree_readable(root, STORY)
    (root / ".factory" / "factory.toml").write_text(
        FACTORY.replace("{scope}", scope), encoding="utf-8")
    return root, worktree


def _configured_test_command(root: Path, home: Path) -> str:
    """The test command as ``vsdd config --json`` prints it."""
    environment = dict(os.environ)
    environment.update({
        "HOME": str(home),
        "PYTHONDONTWRITEBYTECODE": "1",
    })
    proc = subprocess.run(
        [str(BIN_VSDD), "-C", str(root), "config", "--json"],
        capture_output=True, text=True, env=environment, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    return payload["config"]["commands"]["test"]


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """Both scopes' projects, the configured command each prints, and the
    rule's stand-ins bound for the module: the implementer and the
    test-writer run through the real hook runner, and the sentence-end tie
    runs through the real launcher, whose subprocess carries no in-process
    state."""
    tmp = tmp_path_factory.mktemp("story-world")
    monkeypatch = pytest.MonkeyPatch()
    _install_standin(monkeypatch, tmp / "standin-plugin")
    launch, plugin = _launcher_world(tmp)
    LAUNCH_WORLD.append((launch, plugin))
    built = {}
    for scope in SCOPES:
        root, worktree = _project(tmp, scope)
        printed = _configured_test_command(root, tmp)
        # the sentence's "<the command as the configuration prints it>": the
        # test types what the configuration prints, nothing spelled again
        assert printed == TEST_COMMAND, (printed, TEST_COMMAND)
        built[scope] = (root, worktree, printed)
    try:
        yield tmp, built
    finally:
        LAUNCH_WORLD.clear()
        monkeypatch.undo()


def _launcher_world(tmp: Path):
    """A launch copy that holds the stand-in (its source is written to the
    copy's ``py/vsdd/rules/gate_guard.py``): the launcher then runs the
    whole registry under a closed environment."""
    launch, plugin = helpers.launch_copy(tmp / "launch-copy")
    from tests.hooks.test_auto_allow_rows import _write_standin_tree

    _write_standin_tree(plugin)
    return launch, plugin


def _launcher_decision(root: Path, command: str, caller: str, launch: Path,
                       plugin: Path, home: Path):
    """One Bash call of ``caller`` through the real launcher with the whole
    registry: ``(returncode, decision-or-None, stderr)``."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "mcs-launch",
        "cwd": str(root),
        "permission_mode": "default",
        "agent_type": caller,
        "agent_id": "mcs-launch",
        "tool_input": {"command": command},
    }
    env = {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
        "HOME": str(home),
        "LC_ALL": "C",
        "CLAUDE_PLUGIN_ROOT": str(plugin),
        "AA_JUDGING": "[\"merge-guard\"]",
        "AA_JUDGE": "{}",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    from tests.hooks.runner_helpers import launch as run_launch

    done = run_launch("bash", launch, ["hook", "gate"], Path(payload["cwd"]),
                      stdin_text=json.dumps(payload), env=env)
    decision = None
    if done.stdout.strip():
        parsed = json.loads(done.stdout)
        specific = parsed.get("hookSpecificOutput", {})
        answer = specific.get("permissionDecision")
        if answer is not None:
            decision = (answer, specific.get("permissionDecisionReason", ""))
    return done.returncode, decision, done.stderr


#: The launch copy the ``world`` fixture makes for the module: the
#: sentence-end tie runs its calls through the real launcher, whose
#: subprocess carries none of the process's state.
LAUNCH_WORLD: list = []


def _payload_env(root: Path, command: str, caller: str, cwd: Path):
    """The PreToolUse bash payload and environment both runners give."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "mcs-1",
        "cwd": str(cwd),
        "permission_mode": "default",
        "agent_type": caller,
        "agent_id": "mcs-1",
        "tool_input": {"command": command},
    }
    env = {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
        "HOME": str(Path(root).parent),
        "AA_JUDGING": "[\"merge-guard\"]",
        "AA_JUDGE": "{}",
    }
    return payload, env


def _run(root: Path, command: str, caller: str, cwd: Path):
    """One PreToolUse bash call of ``caller`` through the real hook runner."""
    payload, env = _payload_env(root, command, caller, cwd)
    code, out, err = helpers.run_hook(payload, "gate", entries=[ROW], env=env)
    assert code == 0, (out, err)
    if not out.strip():
        return None
    parsed = json.loads(out)
    specific = parsed.get("hookSpecificOutput", {})
    return specific.get("permissionDecision"), specific.get("permissionDecisionReason", "")


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_the_bare_spelling_is_permitted(world, scope, caller):
    """`cd <worktree> && <the command as the configuration prints it>`: the
    sentence's one form, permitted."""
    _tmp, built = world
    root, worktree, printed = built[scope]
    decision = _run(root, f"cd '{worktree}' && {printed}", caller, root)
    assert decision is not None and decision[0] == "allow", decision
    assert "auto-allow" in decision[1], decision


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("fragment, suffix", FORMS)
def test_every_named_filter_suffix_is_permitted(world, scope, caller, fragment, suffix):
    """The sentence's `nothing after it but ... and one filter`: each named
    tail of the configured command is permitted as it stands."""
    _tmp, built = world
    root, worktree, printed = built[scope]
    decision = _run(root, f"cd '{worktree}' && {printed}{suffix}", caller, root)
    assert decision is not None and decision[0] == "allow", (fragment, decision)


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("label, spelling", GIT_FORMS)
def test_the_git_spelling_is_permitted(world, scope, caller, label, spelling):
    """`git -C <worktree> <verb> ...`, one verb a call: permitted."""
    _tmp, built = world
    root, worktree, _printed = built[scope]
    decision = _run(root, spelling.replace("{wt}", str(worktree)), caller, root)
    assert decision is not None and decision[0] == "allow", (label, decision)
    assert "auto-allow" in decision[1], decision


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("label, template", REFUSED_FORMS)
def test_every_refusal_of_the_real_run_stays_refused(world, scope, caller, label,
                                                     template):
    """The spellings the real run saw refused get none — the platform's
    prompt is where they land (ORCH-3's positive grammar)."""
    _tmp, built = world
    root, worktree, printed = built[scope]
    elsewhere = Path(root).parent / f"elsewhere-{scope}"
    elsewhere.mkdir(parents=True, exist_ok=True)
    command = template.replace("{wt}", str(worktree)).replace("{tc}", printed)
    cwd = elsewhere if label == "no-cd-elsewhere" else root
    decision = _run(root, command, caller, cwd)
    assert decision is None, (label, decision)


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("label, template", READS_BY_SCOPE)
def test_the_rule_reads_these_forms_by_scope(world, scope, caller, label, template):
    """The forms the rule reads by scope: at ``extended`` each is permitted —
    the decision is an allow whose reason names the auto-allow rule, as the
    permitted-forms tests above assert it — and at ``core`` each gets no
    permit, the old refusal word for word. Both sides stay pinned: the test
    fails when either scope's answer changes."""
    _tmp, built = world
    root, worktree, printed = built[scope]
    command = template.replace("{wt}", str(worktree)).replace("{tc}", printed)
    decision = _run(root, command, caller, root)
    if scope == "extended":
        assert decision is not None and decision[0] == "allow", (label, decision)
        assert "auto-allow" in decision[1], decision
    else:
        assert decision is None, (label, decision)


def test_the_git_chain_is_refused_from_another_directory_too(world):
    """The four-call git chain is refused wherever it is typed: from a
    directory that is neither root nor worktree, as from the root — the verb
    the git table does not hold stands in the way either way."""
    _tmp, built = world
    root, worktree, _printed = built["core"]
    elsewhere = Path(root).parent / "elsewhere-core"
    command = (f"cd '{worktree}' && git add src/stats.py && git commit -m x "
               "&& git rev-parse HEAD")
    decision = _run(root, command, "vsdd-factory:implementer", elsewhere)
    assert decision is None, decision


# --- the tie: the sentence the methods carry is the sentence measured here ----


def test_the_shipped_finding_method_carries_both_sentences():
    """tdd.md, the finding's file, carries the two sentences byte for byte."""
    text = (METHODS / "tdd.md").read_text(encoding="utf-8")
    assert COMMAND_SENTENCE in text
    assert GIT_SENTENCE in text


def test_the_command_sentence_names_only_the_measured_filters():
    """The sentence's filter enumeration is the measured one, no more: a
    filter the rule does not read may not creep in (the breaks table's
    `| sort` row turns this red)."""
    at = COMMAND_SENTENCE.index(FILTER_LEAD) + len(FILTER_LEAD)
    paren = COMMAND_SENTENCE[at:COMMAND_SENTENCE.index(")", at)]
    named = tuple(part.strip() for part in paren.split(", "))
    assert named == MEASURED_FILTERS
    assert "` 2>&1`" in COMMAND_SENTENCE


def test_the_git_sentence_says_one_verb_and_never_after_cd():
    """The git sentence's two teachings, the ones the refused forms pin."""
    assert "git -C <worktree> <verb> ..." in GIT_SENTENCE
    assert "one verb a call" in GIT_SENTENCE
    assert "never after `cd`" in GIT_SENTENCE


def test_the_git_sentence_names_the_verbs_the_rule_reads():
    """The tie: the verbs the git sentence names as read are the keys of
    ``vsdd.rules.auto_allow.GIT``, read from the module and not spelled again
    here — the sentence cannot promise a verb the rule does not read, and it
    cannot miss one the rule grants. Measured 2026-12-04 through the real
    hook: each key, `rm`, `mv` and `restore` among them since
    fix-git-write-rows, permitted at both scopes; `rev-parse HEAD` and
    `show` getting none at core and the rule's permit at extended
    (READS_BY_SCOPE, ORCH-442)."""
    at = GIT_SENTENCE.index(VERB_LEAD) + len(VERB_LEAD)
    span = GIT_SENTENCE[at:GIT_SENTENCE.index("(the head's id", at)]
    named = re.findall(r"`([^`]+)`", span)
    assert len(named) == len(set(named)), named
    assert set(named) == set(auto_allow.GIT), (named, sorted(auto_allow.GIT))


#: The claims the git sentence's end may make of a verb, each held against
#: the full registry (the Bash wall's rows included), through the real
#: launcher: ``refused`` — the Bash wall blocks the verb in every scope, the
#: call gets no permit (the launcher's block answer); ``scopes`` — no permit
#: at ``core``, the rule's permit at ``extended``. Measured 2026-12-05
#: through the real launcher, both scopes, both builders (the round
#: fix-git-write-rows; finding fix-git-write-rows-C1-3).
END_CLAIMS = (
    ("refused by the Bash wall", "refused"),
    ("meets the prompt at `core` and is read at `extended`", "scopes"),
)

END_SCOPES = ("core", "extended")


def _end_claims() -> tuple[tuple[str, str], ...]:
    """The ``(verb, claim)`` pairs of the git sentence's last clause: one
    verb a clause, each clause one of ``END_CLAIMS``' claims — any other
    wording fails, so the end cannot name a behaviour no test measures."""
    end = GIT_SENTENCE[GIT_SENTENCE.rindex("; ") + 2:].rstrip(".")
    claims = []
    for clause in end.split(", and "):
        named = [word for word in re.findall(r"`([^`]+)`", clause)
                 if word not in END_SCOPES]
        assert len(named) == 1, (clause, named)
        for text, claim in END_CLAIMS:
            if text in clause:
                claims.append((named[0], claim))
                break
        else:
            pytest.fail(
                "the git sentence's end makes a claim this test does not "
                f"know: {clause!r} — measure it on the full registry first "
                "and name it in END_CLAIMS")
    return tuple(claims)


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_the_git_sentence_end_says_what_the_full_hook_answers(world, scope, caller):
    """The sentence's end records the full registry, not this rule's row
    alone (finding fix-git-write-rows-C1-3): ``clean`` is refused by the
    Bash wall — the block answer, no permit — at both scopes, and
    ``rev-parse`` meets the prompt at ``core`` and is read at ``extended``.
    Each call runs through the real launcher, as ``test_launcher_row`` runs
    its rows: the subprocess carries none of the process's state."""
    _tmp, built = world
    launch, plugin = LAUNCH_WORLD[-1]
    root, worktree, _printed = built[scope]
    claims = _end_claims()
    assert {"clean", "rev-parse"} <= {verb for verb, _claim in claims}, claims
    for verb, claim in claims:
        code, decision, err = _launcher_decision(
            root, f"git -C '{worktree}' {verb}", caller, launch, plugin, _tmp)
        if claim == "refused":
            assert code != 0 and decision is None, (verb, scope, code, decision, err)
            assert "vsdd-factory blocked" in err, (verb, scope, err)
        elif scope == "extended":
            assert decision is not None and decision[0] == "allow", (verb, decision)
            assert "auto-allow" in decision[1], (verb, decision)
        else:
            assert code == 0 and decision is None, (verb, scope, code, decision, err)
