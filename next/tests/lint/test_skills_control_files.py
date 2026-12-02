"""Package K1 lint: the four skill files of the `skills-control` unit
(plan ``rewrite/plans/widen/wave-3/skills-control.md`` sections 2, 7, frame
``wave-3/ORDER.md`` section 10).

The unit's own reader (frame F-i) lives in
``tests/unit/test_skills_control_support.py``; every check here is a function
of the four file texts, so each is shown loud by mutating a copy.

- f1 the frontmatter: keys in the frame's order, the roster's mode, the
  description caps, 150 lines, one file a folder;
- f2 the pinned sentences N1 to N20, P1, and the frame's sentences, each once
  in its file, and loud when dropped (each of the review's breaks is one
  parametrised case);
- f3 `decide`'s body is the plan's, character for character;
- f4 the frame's shapes: three fence kinds, the `sh` lines bare `vsdd`
  commands granted to the main row, the `text` lines person-only, the spans
  registered, `Workflow` named in `drive` alone, the plugin variable in its
  one `text` line, no `--repo`, no team passage, no `rewrite/` path;
- f5 the scopes `setup` names are the rule's;
- f6 the five shipped-lint functions find nothing, the mentions given each
  body less its blocks;
- f7 every `sh` line is a corpus entry.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

from tests.lint import shipped_lint as SL
from tests.lint.test_roster_lint import load_roster
from tests.unit import test_skills_control_support as KS
from vsdd.cli.dispatch import commands
from vsdd.hooks import caller, shell
from vsdd.hooks.policy import tables as policy_tables
from vsdd.rules import auto_allow as AA
from vsdd.rules import gate_guard as GG

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
CORPUS = NEXT / "tests" / "hooks" / "cases" / "ordinary-commands.toml"

NAMES = ("status", "setup", "decide", "drive")

#: Names a skill file may reference that no folder on this tree ships yet,
#: each with the unit that ships it (the launch notes' small table; ORCH-41/42 b).
LATER: dict[str, str] = {
    "brief": "skills-authoring",
    "author": "skills-authoring",
    "review": "skills-authoring",
    "defer": "skills-authoring",
    "plan": "wf-plan",
    "ingest": "wf-ingest",
    "spec": "wf-spec",
}

#: The one launcher text line, the single place a plugin variable may stand.
LAUNCHER_LINE = 'sh "${CLAUDE_PLUGIN_ROOT}/bin/vsdd" import --auto-allow <scope>'

#: Every form of a plugin variable (the skills-tools review's ruling).
PLUGIN_VARIABLE = re.compile(r"\$\{?CLAUDE_[A-Z0-9_]+")

SH_SENTENCE = (
    "An `sh` line is run as one Bash call that holds that line, "
    "its placeholders filled, and nothing else."
)
REFUSED_SENTENCE = (
    "A line that is refused, denied or not approved is not run again in any "
    "other form: say which line was not approved and stop."
)
#: The base form of the closing clause. No file pins it: all four files relay
#: what a command printed, so each pins a relaying form below. Kept only as
#: the mutation of the break test (WR-skills-control-C1-1).
RELAY_BASE = (
    "The answer ends with what this skill relays, and names no command, skill "
    "or workflow that this file does not name."
)
RELAY_OUTPUT = (
    "The answer ends with what this skill relays, and names no command, skill "
    "or workflow that neither this file nor the output of a command it ran names."
)
RELAY_CONTEXT = (
    "The answer ends with what this skill relays, and names no command, skill "
    "or workflow that neither this file, the context you were given, nor the "
    "output of a command it ran names."
)
FAILURE_SENTENCE = (
    "A command that exits 127, exits with a code this page does not name, or "
    "prints no JSON object where `--json` was given, could not run: show what "
    "it printed and stop. Do not call `vsdd` another way, search for it, or do "
    "its work by hand. If a hook blocks a call, do what its `Instead:` line says."
)
P1_LINES = (
    "Method: conventions.",
    "Project directory: <project dir>.",
    "Architecture directory: <project dir>/.factory/specs/architecture.",
    "Task: copy the build conventions of <project dir>/CLAUDE.md into "
    "conventions.md, leave CLAUDE.md as it is, and list in your summary each "
    "line you copied.",
    "This is an on-demand task: no change request, delta record, outline, "
    "findings or closing command is given.",
)

#: The pinned sentences per file (N1 to N20 of the plan; the frame's). Each
#: is held once, word for word, white space folded.
PINNED: dict[str, dict[str, str]] = {
    "status": {
        "N1": "Add `--fix` only when the person typed it, or when a factory "
        "message in this session named `/vsdd-factory:status --fix` as its fix.",
        "N2": "Do not start the next command yourself.",
        "N3": "in single quotes, reworded so that it holds no single quote; never a credential",
        "F-c": SH_SENTENCE,
        "refused": REFUSED_SENTENCE,
        "relay": RELAY_OUTPUT,
        "F-f": FAILURE_SENTENCE,
    },
    "setup": {
        "N4": "Never choose for the person. With no answer, stop: nothing has been written.",
        "N5": "say that this build cannot set a hub up, and stop: nothing has been written",
        "N6": "Write none of them and ask no scope question.",
        "N7": "Only a person may run it, in their own terminal, in this directory.",
        "N8": "No tool call can write `.factory/factory.toml`.",
        "N9": "the factory relies on the repository's own protection",
        "N10": "never that it is fine",
        "N11": "make no call that changes the repository's rules on the host",
        "N12": "under the name `storybook`",
        "N13": "A person creates the remote and sets `delivery.mode`: setup does neither.",
        "N14": "each only if it is there word for word",
        "N15": "the factory's agents never read `CLAUDE.md`, and an unattended session "
        "may not load it, so nothing a factory run needs may live only there",
        "N20": "Without it, a commit whose message carries Claude Code's trailer is "
        "refused by the factory's git rule. With it, a line the model writes itself, "
        "such as 'Generated with Claude Code', is still refused: the commit is made "
        "again without it.",
        "exit-1": "An exit 1 with `condition` `legacy` or `unmounted` is that answer.",
        "scope-off": "`off` approves none of them: each such call asks.",
        "scope-core": "`core` approves the build and test commands of `[commands]` "
        "and of each `[[component]]`",
        "scope-extended": "`extended` approves the other configured commands too, "
        "never `test_report`, and the read-only commands inside the caller's own "
        "worktree, and is recommended for unattended runs",
        "F-c": SH_SENTENCE,
        "refused": REFUSED_SENTENCE,
        "relay": RELAY_OUTPUT,
        "F-f": FAILURE_SENTENCE,
    },
    "decide": {
        "F-c": SH_SENTENCE,
        "refused": REFUSED_SENTENCE,
        "relay": RELAY_CONTEXT,
    },
    "drive": {
        "N16": "Call the Workflow tool with exactly two keys: `name`, which is "
        "`vsdd-factory:` followed by the workflow's name, and `args`, which is "
        "`next.args`. Never pass `script` or `scriptPath`.",
        "N17": "Anything else: no `next`, another `kind`, a Workflow call that was "
        "refused or gave no result",
        "N18": "Count the runs in a row whose result does not say `progress: true`. "
        "At two, run `vsdd driver off`",
        "N19": "Start nothing that `next` did not name.",
        "second-status": "`vsdd status --json` again; tell the person each open decision",
        "off-on-failure": "When a failure this section names stops the loop after "
        "step 1 succeeded, run `vsdd driver off`; the pause of step 3 is no failure "
        "and leaves the flag paused.",
        "F-c": SH_SENTENCE,
        "refused": REFUSED_SENTENCE,
        "relay": RELAY_OUTPUT,
        "F-f": FAILURE_SENTENCE,
    },
}

FRONT_KEYS = {
    "status": ["name", "description", "argument-hint"],
    "setup": ["name", "description", "argument-hint", "disable-model-invocation"],
    "decide": ["name", "description", "argument-hint", "disable-model-invocation"],
    "drive": ["name", "description", "disable-model-invocation"],
}

DESCRIPTIONS = {
    "status": "Shows where this vsdd-factory project stands, what is in flight, "
    "each problem with the command that fixes it, and the exact next command. Use "
    "it for the project's state or next step, and to save a standing instruction "
    "the person gives.",
    "setup": "Makes this project a factory project, mounts factory state on a "
    "fresh clone, or prepares the import of pre-1.0 state.",
    "decide": "Settle a factory decision that is waiting on you.",
    "drive": "Runs the factory pipeline from where it stands, one workflow after "
    "another, until a person is needed.",
}

HINTS = {
    "status": "[--fix]",
    "setup": "[--hub]",
    "decide": "<id> <choice> [key=value ...] [-- note]",
}

#: `decide`'s body, character for character (plan 3.4: the skeleton's three
#: lines, then the block; the ask clause and the closing sentences the launch
#: notes add).
DECIDE_BODY = (
    "\nThe hook runner has already recorded this decision, or refused it and told the person why.\n"
    "Do not run `vsdd decide`. Relay the recorded decision and the next command from "
    "the context you were given,\n"
    "in at most three lines.\n"
    "\n"
    "If no such context was given, nothing was recorded: say so. The person types the "
    "command again.\n"
    "\n"
    "If the context says the driver was paused at this decision, run these two lines.\n"
    "An `sh` line is run as one Bash call that holds that line, its placeholders "
    "filled, and nothing else. Unless the scope allows the call, it asks for the "
    "person's approval.\n"
    "\n"
    "```sh\n"
    "vsdd driver on\n"
    "vsdd status --json\n"
    "```\n"
    "\n"
    "Then carry on as `/vsdd-factory:drive` does from its step 3, with the `next` of "
    "that reply. If those steps\n"
    "are no longer in front of you, ask the person to type `/vsdd-factory:drive`.\n"
    "\n"
    "A line that is refused, denied or not approved is not run again in any other "
    "form: say which line was not approved and stop. The answer ends with what this "
    "skill relays, and names no command, skill or workflow that neither this file, "
    "the context you were given, nor the output of a command it ran names.\n"
)

DRIVE_ROWS = (
    "`kind` is `workflow`",
    "`kind` is `human`; `next.args.decisions` lists ids",
    "`kind` is `human`; no ids",
    "`kind` is `done`",
)


def _texts(skills: Path | None = None) -> dict[str, str]:
    return {name: KS.skill_text(name, skills) for name in NAMES}


def _drop_sentence(text: str, sentence: str) -> str:
    """The text with the sentence's first words removed, so a check that
    folds white space no longer finds it."""
    head = " ".join(KS.fold(sentence).split()[:5])
    pattern = re.compile(r"\s+".join(re.escape(word) for word in head.split()))
    found = pattern.search(text)
    if not found:  # pragma: no cover - the mutation always matches
        raise AssertionError(f"cannot drop {head!r} from the file")
    return text[: found.start()] + text[found.end():]


def _registered() -> set[tuple[str, ...]]:
    return set(commands())


def _grant_is_main(line: str) -> bool:
    """The filled `sh` line, judged by gate-guard's own reader as the main
    session's call, is granted."""
    command = shell.parse(line, "/tmp")
    segment = command.segments[0]
    call = GG.tool_call(segment)
    if call is None:
        return False
    policy = policy_tables()
    row = policy.row("")
    decision = GG.decide_tool_call(call, row, policy.walls)
    return getattr(decision, "verdict", "") == "granted"


def _person_only(line: str) -> bool:
    command = shell.parse(line, "/tmp")
    call = GG.tool_call(command.segments[0])
    if call is None:
        return False
    policy = policy_tables()
    decision = GG.decide_tool_call(call, policy.row(""), policy.walls)
    return getattr(decision, "verdict", "") == "person_only"


# --------------------------------------------------------------------------
# f1: the frontmatter


def _frontmatter_problems(texts: dict[str, str]) -> list[str]:
    """f1's frame half as a function of the texts: the keys in the frame's
    order and the frame's values."""
    from vsdd.frontmatter import split

    problems: list[str] = []
    for name in NAMES:
        front, _body = split(texts[name])
        if list(front) != FRONT_KEYS[name]:
            problems.append(f"{name}: keys {list(front)}")
            continue
        if front["name"] != name:
            problems.append(f"{name}: name {front['name']}")
        if KS.fold(str(front["description"])) != KS.fold(DESCRIPTIONS[name]):
            problems.append(f"{name}: description")
        if "argument-hint" in FRONT_KEYS[name] and front["argument-hint"] != HINTS[name]:
            problems.append(f"{name}: argument-hint")
        if name == "status":
            if "disable-model-invocation" in front:
                problems.append(f"{name}: disable-model-invocation present")
            if len(str(front["description"])) > 400:
                problems.append(f"{name}: description over 400")
        elif front["disable-model-invocation"] is not True:
            problems.append(f"{name}: disable-model-invocation")
    return problems


def test_frontmatter():
    roster = load_roster()
    skills_dir = PLUGIN / "skills"
    assert _frontmatter_problems(_texts()) == []
    for name in NAMES:
        front, body = KS.skill(name)
        assert roster["skills"][name] == ("both" if name == "status" else "person")
        assert len(body.split("\n")) <= 150, name
        entries = sorted(p.name for p in (skills_dir / name).iterdir())
        assert entries == ["SKILL.md"], (name, entries)


# --------------------------------------------------------------------------
# f2: the pinned sentences, each once, and loud when dropped


def _pinned_cases():
    return [(name, key) for name in NAMES for key in PINNED[name]]


def _pinned_problems(texts: dict[str, str]) -> list[str]:
    """f2 as a function of the texts: every pinned sentence once in its file."""
    problems: list[str] = []
    for name in NAMES:
        folded = KS.fold(texts[name])
        for key, sentence in PINNED[name].items():
            count = folded.count(KS.fold(sentence))
            if count == 0:
                problems.append(f"{name}.{key} missing")
            elif count > 1:
                problems.append(f"{name}.{key} held {count} times")
    return problems


@pytest.mark.parametrize(["name", "key"], _pinned_cases())
def test_pinned_sentence_is_loud(name, key):
    """The sentence is in its file once; with it dropped from a copy, the
    pinned check fails (the review's break, one case a sentence)."""
    texts = _texts()
    assert _pinned_problems(texts) == [], (name, key)
    sentence = PINNED[name][key]
    mutated = dict(texts)
    mutated[name] = _drop_sentence(texts[name], sentence)
    assert _pinned_problems(mutated), (name, key)


def test_setup_relay_break_base_clause_restored():
    """WR-skills-control-C1-1's break: with `setup`'s relaying clause written
    back as the base form, which ignores what a command printed, the pinned
    check fails for the setup-relay case."""
    texts = _texts()
    assert _pinned_problems(texts) == [], "setup.relay"
    mutated = dict(texts)
    mutated["setup"] = texts["setup"].replace(RELAY_OUTPUT, RELAY_BASE)
    assert mutated["setup"] != texts["setup"]
    assert "setup.relay missing" in _pinned_problems(mutated), _pinned_problems(mutated)


def test_prompt_block_p1():
    """P1 stands in `setup`'s `prompt` block, labelled lines each ending in
    a full stop; with its directory line dropped the block check fails."""
    lines = [line for line in KS.blocks(KS.skill("setup")[1], "prompt") if line.strip()]
    assert tuple(lines) == P1_LINES, lines
    for line in lines:
        assert line.endswith("."), line


def test_failure_section_last():
    """F-f: every main-session file but `decide` ends with the section;
    `decide` holds none."""
    for name in NAMES:
        _front, body = KS.skill(name)
        if name == "decide":
            assert "## If something fails" not in body
            continue
        head, _sep, tail = body.partition("## If something fails")
        assert head and tail.strip(), name
        assert KS.fold(FAILURE_SENTENCE) in KS.fold(tail), name


# --------------------------------------------------------------------------
# f3: decide's body


def test_decide_body_character_for_character():
    _front, body = KS.skill("decide")
    assert body == DECIDE_BODY


# --------------------------------------------------------------------------
# f4: the frame's shapes


def test_blocks_are_three_kinds():
    for name in NAMES:
        _front, body = KS.skill(name)
        for fence in KS.body_less_blocks(body).split("\n"):
            stripped = fence.lstrip()
            if stripped.startswith("```"):
                assert stripped[3:].strip() in ("sh", "text", "prompt"), (name, fence)


def test_sh_lines_are_granted_vsdd_calls():
    registered = _registered()
    for name in NAMES:
        _front, body = KS.skill(name)
        for line in KS.blocks(body, "sh"):
            filled = KS.fill(line, root="/tmp/pro j")
            assert "-C" not in filled, (name, filled)
            assert caller.is_vsdd_call(shell.parse(filled, "/tmp")), (name, filled)
            words = tuple(filled.split()[1:])
            heads = {words[:k] for k in range(1, len(words) + 1)}
            assert heads & (registered | set(KS.NOT_BUILT)), (name, filled)
            assert _grant_is_main(filled), (name, filled)


def test_text_lines_are_person_only():
    """A `text` line that runs `vsdd` is a person-only form, judged by the
    gate's own reader."""
    for name in NAMES:
        _front, body = KS.skill(name)
        for line in KS.blocks(body, "text"):
            if line.strip().startswith("vsdd"):
                assert _person_only(line.strip()), (name, line)


def test_spans_name_registered_commands():
    registered = _registered() | set(KS.NOT_BUILT)
    for name in NAMES:
        _front, body = KS.skill(name)
        for span in KS.spans(body):
            if not re.match(r"vsdd(\s|$)", span):
                continue
            words = tuple(
                w for w in span.split()[1:] if not w.startswith("-") and not w.startswith("<")
            )
            if not words:  # a lone `vsdd` mention: no command to name
                continue
            heads = {words[:k] for k in range(1, len(words) + 1)}
            assert heads & registered, (name, span)


def test_workflow_named_in_drive_alone():
    for name in NAMES:
        _front, body = KS.skill(name)
        if name == "drive":
            assert "Workflow" in body
        else:
            assert "Workflow" not in body, name


def test_arguments_line():
    for name in NAMES:
        _front, body = KS.skill(name)
        count = body.count("$ARGUMENTS")
        if name in ("status", "setup"):
            assert count == 1, name
            assert KS.fold("Arguments: $ARGUMENTS") in KS.fold(body)
        else:
            assert count == 0, name


def test_plugin_variable_in_one_text_line():
    """No form of a plugin variable anywhere in a body, blocks included,
    but the one launcher `text` line, which the test names by its text."""
    allowed = KS.fold(LAUNCHER_LINE)
    seen = 0
    for name in NAMES:
        _front, body = KS.skill(name)
        for line in body.split("\n"):
            if KS.fold(line) == allowed and name == "setup":
                seen += 1
                continue
            hit = PLUGIN_VARIABLE.search(line)
            assert hit is None, (name, line)
    assert seen == 1, seen


def test_named_skills_and_workflows_exist():
    """Every `/vsdd-factory:<name>` (and every `vsdd-factory:<name>` given as
    a Workflow name) is a folder under `skills/`, a script under
    `workflows/`, an agent file, or a key of LATER (ORCH-41/42 b): the two
    typed runs died naming commands that do not exist."""
    problems = _named_reference_problems(_texts())
    assert problems == []


def test_named_reference_breaks():
    """The review's breaks: a renamed skill, a named workflow that no unit
    ships, and a misspelt decide are each found by the check; with them, the
    confirmation's three shapes (an agent's name in the slash form, a dotted
    name, a capitalised name) are each found (WR-skills-control-C1-2)."""
    texts = _texts()
    assert _named_reference_problems(texts) == []
    renamed = dict(texts)
    renamed["status"] = texts["status"].replace("/vsdd-factory:drive", "/vsdd-factory:settle")
    assert _named_reference_problems(renamed), "settle"
    # A named workflow no unit ships — a name computed here to be absent from
    # skills/, workflows/, agents/ and LATER, so no later unit's landing can
    # make the case pass by shipping it (the wave-4 review's WR-wf-wave-11).
    injected_name = "no-such-command-0"
    while (
        (PLUGIN / "skills" / injected_name).is_dir()
        or (PLUGIN / "workflows" / f"{injected_name}.js").is_file()
        or (PLUGIN / "agents" / f"{injected_name}.md").is_file()
        or injected_name in LATER
    ):
        injected_name = f"no-such-command-{int(injected_name.rsplit('-', 1)[1]) + 1}"
    injected = dict(texts)
    injected["drive"] = texts["drive"] + f"\nSee `/vsdd-factory:{injected_name}`.\n"
    assert _named_reference_problems(injected), injected_name
    misspelt = dict(texts)
    misspelt["decide"] = texts["decide"].replace("/vsdd-factory:drive", "/vsdd-factory:drives")
    assert _named_reference_problems(misspelt), "drives"
    agent_slash = dict(texts)
    agent_slash["status"] = texts["status"] + "\nSee `/vsdd-factory:architect`.\n"
    assert _named_reference_problems(agent_slash), "architect"
    dotted = dict(texts)
    dotted["status"] = texts["status"] + "\nSee `/vsdd-factory:story.js`.\n"
    assert _named_reference_problems(dotted), "story.js"
    caps = dict(texts)
    caps["status"] = texts["status"] + "\nSee `/vsdd-factory:Wave`.\n"
    assert _named_reference_problems(caps), "Wave"


def _named_reference_problems(texts: dict[str, str]) -> list[str]:
    """Every `vsdd-factory:<name>` reference is a name on the tree, read by
    its whole span (up to a backtick, a space or the end of the word). The
    slash form is a command: a skills/ folder, a workflows/ script or a LATER
    key, lower-case letters, digits and hyphens. The bare form is what the
    Agent tool is handed: an agents/<name>.md answers it too
    (WR-skills-control-C1-2)."""
    problems: list[str] = []
    for name, text in texts.items():
        slash = sorted(set(re.findall(r"/vsdd-factory:([^\s`]+)", text)))
        bare = sorted(set(re.findall(r"(?<!/)vsdd-factory:([^\s`]+)", text)))
        for kind, refs, allow_agents in (("slash", slash, False), ("bare", bare, True)):
            for ref in refs:
                problem = _one_reference_problem(ref, allow_agents)
                if problem:
                    problems.append(f"{name}: {kind} {problem}")
    return problems


def _one_reference_problem(ref: str, allow_agents: bool) -> str:
    if not re.fullmatch(r"[a-z0-9-]+", ref):
        return f"vsdd-factory:{ref} is not lower-case letters, digits and hyphens"
    if ref in LATER:
        return ""
    if (
        (PLUGIN / "skills" / ref).is_dir()
        or (PLUGIN / "workflows" / f"{ref}.js").is_file()
        or (allow_agents and (PLUGIN / "agents" / f"{ref}.md").is_file())
    ):
        return ""
    return f"/vsdd-factory:{ref} is not on the tree"


def test_no_repo_hint_no_team_passage_no_rewrite():
    for name in NAMES:
        text = KS.skill_text(name)
        assert "--repo" not in text, name
        assert "team.enabled" not in text and "[team]" not in text, name
        assert "config set team" not in text, name
        assert "rewrite/" not in text, name


# --------------------------------------------------------------------------
# f5: the scopes


def test_setup_names_rule_scopes():
    _front, body = KS.skill("setup")
    named = {word for word in ("off", "core", "extended") if re.search(rf"`{word}`", body)}
    assert named == set(AA.SCOPES), named
    # the two meanings of WB-auto-allow-6 are pinned in step 3 (f2 holds them
    # loud); this asserts the scopes are the rule's, all three of them
    assert "off" in AA.SCOPES and "core" in AA.SCOPES and "extended" in AA.SCOPES


# --------------------------------------------------------------------------
# f6: the shipped lint functions find nothing


def test_shipped_lint_functions_are_clean():
    roster = load_roster()
    plugin = PLUGIN
    assert SL.skill_problems(plugin, roster) == []
    assert SL.budget_problems(plugin, roster) == []
    texts = {f"skills/{name}/SKILL.md": KS.skill(name)[1] for name in NAMES}
    stripped = {}
    for label, body in texts.items():
        blocks_removed = KS.body_less_blocks(body)
        stripped[label] = blocks_removed
    names = SL.command_names(SL.COMPLETE)
    assert SL.mention_problems(stripped, names) == []
    assert SL.root_path_problems(stripped, plugin) == []
    assert SL.dead_word_problems(stripped, SL.dead_words()) == []


# --------------------------------------------------------------------------
# f7: the corpus


def _corpus_commands() -> set[str]:
    data = tomllib.loads(CORPUS.read_text(encoding="utf-8"))
    return {entry["command"] for entry in data.get("entry", [])}


def test_every_sh_line_is_a_corpus_entry():
    have = _corpus_commands()
    lines: list[str] = []
    for name in NAMES:
        _front, body = KS.skill(name)
        lines.extend(KS.blocks(body, "sh"))
    for line in lines:
        filled = KS.fill(line, root="/tmp/pro j é")
        assert filled in have, filled


def test_repos_scan_is_still_unregistered():
    """The NOT_BUILT command is unregistered; when hub-run registers it, the
    test fails naming SC-3 (the exception's shelf life)."""
    assert ("repos", "scan") not in _registered(), "SC-3: repos scan is registered; lift NOT_BUILT"


# --------------------------------------------------------------------------
# the named breaks: each check is loud on the mutation it is built for


def test_frontmatter_break_allowed_tools():
    """Break: adding an `allowed-tools` key breaks the frame's key order."""
    texts = _texts()
    mutated = dict(texts)
    mutated["status"] = texts["status"].replace(
        "argument-hint:", "allowed-tools: Bash\nargument-hint:", 1
    )
    assert mutated["status"] != texts["status"]
    assert _frontmatter_problems(mutated), "the added key must break the key order"


def test_frame_break_misspelt_span_after_block():
    """Break: a misspelt `vsdd` command in backticks after a block is found."""
    for name in NAMES:
        _front, body = KS.skill(name)
        stripped = KS.body_less_blocks(body)
        assert SL.mention_problems(
            {f"skills/{name}/SKILL.md": stripped + "\nAfter. `vsdd nosuch` here.\n"},
            SL.command_names(SL.COMPLETE),
        ), name


def _drive_rows_problems(texts: dict[str, str]) -> list[str]:
    """The five table conditions of `drive`, in the plan's order, as a
    function of the texts."""
    body = texts["drive"]
    rows = [line for line in body.split("\n") if line.startswith("| `kind` is")
            or line.startswith("| Anything else")]
    if len(rows) != 5:
        return [f"drive: {len(rows)} rows, not 5"]
    prefixes = [KS.fold(row) for row in DRIVE_ROWS] + [KS.fold(PINNED["drive"]["N17"])]
    positions = []
    for want in prefixes:
        hits = [i for i, line in enumerate(rows) if want[:40] in KS.fold(line)]
        if not hits:
            return [f"drive: no row for {want[:40]}"]
        positions.append(hits[0])
    if positions != sorted(positions):
        return [f"drive: rows out of order {positions}"]
    return []


def test_drive_table_five_conditions_in_order():
    """`drive`'s table: the five conditions in the plan's order; with a row
    dropped from a copy, the order check fails."""
    texts = _texts()
    assert _drive_rows_problems(texts) == []

    _front, body = KS.skill("drive")
    lines = body.split("\n")
    rows = [line for line in lines if line.startswith("| `kind` is")
            or line.startswith("| Anything else")]
    for index, drop in enumerate(rows):
        mutated = dict(texts)
        mutated["drive"] = "\n".join(line for line in lines if line != drop)
        assert _drive_rows_problems(mutated), index


# --------------------------------------------------------------------------
# the architect method (WR-skills-control-17): the qualification of its
# Inputs clause is left-for-builder for agents-architect (A2b) and is held by
# A2b's own method tests; this unit's lint pins no wording of that file
# (WR-skills-control-C1-3 removed the non-strict xfail here).
