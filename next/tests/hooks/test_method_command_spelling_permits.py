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
2026-12-04.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_auto_allow_rows import _install_standin, ROW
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
GIT_FORMS = (
    ("git-add", "git -C '{wt}' add src/stats.py"),
    ("git-commit", "git -C '{wt}' commit -m story-leg"),
    ("git-status", "git -C '{wt}' status --short"),
    ("git-diff", "git -C '{wt}' diff"),
    ("git-log-head", "git -C '{wt}' log -1 --format=%H"),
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
    # the verbs the git sentence leaves to the ordinary prompt: the sentence
    # names no permit for them, at every scope (git-rm, git-mv and
    # git-restore stand here: the round fix-git-write-rows moves them later,
    # from its own base)
    ("git-rm", "git -C '{wt}' rm src/stats.py"),
    ("git-mv", "git -C '{wt}' mv src/stats.py src/stats2.py"),
    ("git-restore", "git -C '{wt}' restore src/stats.py"),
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
    test-writer run through the real hook runner."""
    tmp = tmp_path_factory.mktemp("story-world")
    monkeypatch = pytest.MonkeyPatch()
    _install_standin(monkeypatch, tmp / "standin-plugin")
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
        monkeypatch.undo()


def _run(root: Path, command: str, caller: str, cwd: Path):
    """One PreToolUse bash call of ``caller`` through the real hook runner."""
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
    hook: each key permitted at both scopes; `rm`, `mv` and `restore`
    getting none at both scopes; `rev-parse HEAD` and `show` getting none
    at core and the rule's permit at extended (READS_BY_SCOPE, ORCH-442)."""
    at = GIT_SENTENCE.index(VERB_LEAD) + len(VERB_LEAD)
    span = GIT_SENTENCE[at:GIT_SENTENCE.index("(the head's id", at)]
    named = re.findall(r"`([^`]+)`", span)
    assert len(named) == len(set(named)), named
    assert set(named) == set(auto_allow.GIT), (named, sorted(auto_allow.GIT))
