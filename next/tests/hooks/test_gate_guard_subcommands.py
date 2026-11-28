"""The subcommand half of the gate-guard rule (plan widen wave 1,
gate-guard.md section 7, s1 to s7): the reader of a ``vsdd`` call, the
decision against the wall table's ``[callers]`` groups and the person-only
list, the ties to the spec table, and the tool's own backstop."""

from __future__ import annotations

import io
import itertools
import json
import re
import shlex
import tomllib

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, bash_call
from vsdd.hooks import policy, registry, shell
from vsdd.rules import gate_guard as gg

ROW = {row.id: row for row in registry.RULES}["gate-guard"]

TAG_RE = re.compile(r"\[(gate-guard/[a-z_]+) b-")


def tags_of(err: str) -> list[str]:
    return TAG_RE.findall(err)


def decide(cmd: str, agent_type: str = "") -> gg.Decision:
    """One decision of one command as one caller, on the shipped table."""
    segment = shell.parse(cmd, "/tmp").segments[0]
    call = gg.tool_call(segment)
    tables = policy.tables()
    row = tables.row(agent_type)
    return gg.decide_tool_call(call, row, tables.walls)


def run(cmd: str, agent_type: str = "", project=None):
    """One gate call of the unit's row in a factory project."""
    payload = bash_call(project, cmd)
    if agent_type:
        payload["agent_type"] = agent_type
        payload["agent_id"] = "agent-1"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(project))
    return code, err


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    """One bare factory project for the module's hook calls."""
    return helpers.make_project(tmp_path_factory.mktemp("gate-guard-project"))


# --- s1: the worked examples -----------------------------------------------------


WORKED_EXAMPLES = [
    # (caller, command, verdict, entry)
    ("", "vsdd status", "granted", "status"),
    ("", "vsdd status --fix", "granted", "status --fix"),
    ("vsdd-factory:clerk", "vsdd status --fix", "granted", "status --fix"),
    ("vsdd-factory:clerk", "vsdd gate red --story S", "granted", "gate"),
    ("vsdd-factory:implementer", "vsdd gate red --story S", "granted", "gate red"),
    ("vsdd-factory:clerk", "vsdd gate red extra", "granted", "gate"),
    ("vsdd-factory:test-writer", "vsdd gate red --refreeze", "granted", "gate red --refreeze"),
    ("vsdd-factory:architect", "vsdd gate spec --only prd", "granted", "gate spec --only"),
    ("vsdd-factory:clerk", "vsdd gate spec", "granted", "gate"),
    ("", "vsdd import --dry-run x", "granted", "import --dry-run"),
    ("", "vsdd --version", "granted", "--version"),
    ("vsdd-factory:implementer", "vsdd status --fix", "not_granted", "status"),
    ("vsdd-factory:implementer", "vsdd status --fi", "not_granted", "status"),
    ("vsdd-factory:implementer", "vsdd survey 'a$'", "not_granted", ""),
    ("vsdd-factory:clerk", "vsdd gate red --refreeze", "not_granted", "gate"),
    ("vsdd-factory:clerk", "vsdd gate plan --story S", "not_granted", "gate"),
    ("vsdd-factory:architect", "vsdd gate spec", "not_granted", ""),
    ("", "vsdd checkpoint", "not_granted", ""),
    ("", "vsdd frobnicate", "not_granted", ""),
    ("vsdd-factory:holdout-evaluator", "vsdd status", "not_granted", ""),
    ("", "vsdd import x", "person_only", "import"),
    ("", "vsdd lock release --forc", "person_only", "lock release --force"),
    ("", "vsdd config set a b", "person_only", "config set"),
    ("vsdd-factory:clerk", "vsdd init --fresh", "person_only", "init --fresh"),
    ("", "vsdd", "none", ""),
]


@pytest.mark.parametrize("agent_type,cmd,verdict,entry", WORKED_EXAMPLES, ids=[
    f"{agent or 'main'}:{cmd}" for agent, cmd, _v, _e in WORKED_EXAMPLES
])
def test_s1_worked_examples(agent_type, cmd, verdict, entry):
    decided = decide(cmd, agent_type)
    assert decided.verdict == verdict, (cmd, agent_type, decided)
    assert decided.entry == entry, (cmd, agent_type, decided)


def test_s1_break_a_flagless_entry_grants_a_restricted_flag():
    """The break behind s1: if a flagless entry granted a restricted call,
    the implementer's ``status --fix`` would come back granted."""
    segment = shell.parse("vsdd status --fix", "/tmp").segments[0]
    call = gg.tool_call(segment)
    tables = policy.tables()
    row = tables.row("vsdd-factory:implementer")
    # the read group's flagless "status" alone must not grant --fix
    assert gg.decide_tool_call(call, row, tables.walls).verdict == "not_granted"


# --- s2: an oracle written from D2's sentences ------------------------------------


def _tokens(text: str) -> list[str]:
    return [t for t in text.split(" ") if t]


def _split(text: str) -> tuple[list[str], str]:
    ts = _tokens(text)
    at = next((k for k, t in enumerate(ts) if t.startswith("-")), len(ts))
    return ts[:at], (ts[at] if at < len(ts) else "")


def _fits(call_words, entry_words, entry_flag, option, call_flags) -> bool:
    """D2's match, spelled from the sentences: the entry's words are a prefix
    of the call's and the call carries its flag; an entry with no words
    matches only a call with no words whose option equals it."""
    if not entry_words:
        return bool(option) and option == entry_flag
    if len(call_words) < len(entry_words):
        return False
    if list(call_words[: len(entry_words)]) != entry_words:
        return False
    if not entry_flag:
        return True
    return any(len(f) >= 3 and entry_flag.startswith(f) for f in call_flags)


def _oracle(words, flags, option, cut, row_data, callers) -> tuple[str, str, tuple]:
    caller_entries = [t for texts in callers.get("callers", {}).values() for t in texts]
    everything = caller_entries + list(gg.HUMAN_ONLY)

    def matches(text):
        ew, ef = _split(text)
        return _fits(words, ew, ef, option, flags)

    if not words and not flags and not option and not cut:
        return ("none", "", ())
    if cut:
        for text in everything:
            ew, _flag = _split(text)
            if len(ew) > len(words) and ew[: len(words)] == list(words):
                return ("unreadable", "", ())
    human = [t for t in gg.HUMAN_ONLY if matches(t)]
    if human:
        best = max(human, key=len)
        longer = any(
            len(_tokens(t)) > len(_tokens(best)) and matches(t) for t in caller_entries
        )
        if not longer:
            return ("person_only", best, ())
    matching = [t for t in everything if _split(t)[0] and matches(t)]
    restricted = {_split(t)[1] for t in matching if _split(t)[1]}
    held = row_data.get("vsdd")
    if held is None:
        held = ["read"]
    granting = []
    best_grant, best_len = "", -1
    for group in held:
        grants = False
        for text in callers.get("callers", {}).get(group, []):
            ew, ef = _split(text)
            if not _fits(words, ew, ef, option, flags):
                continue
            if restricted - {ef}:
                continue  # the entry does not name every restricted flag
            grants = True
            if len(_tokens(text)) > best_len:
                best_grant, best_len = text, len(_tokens(text))
        if grants:
            granting.append(group)
    if granting:
        return ("granted", best_grant, tuple(granting))
    best_match, best_len = "", -1
    for group in held:
        for text in callers.get("callers", {}).get(group, []):
            ew, ef = _split(text)
            if _fits(words, ew, ef, option, flags) and len(_tokens(text)) > best_len:
                best_match, best_len = text, len(_tokens(text))
    return ("not_granted", best_match, ())


def _walls_rows_with_empty():
    walls = policy.tables().walls
    rows = [
        (name, data)
        for name, data in walls.items()
        if isinstance(data, dict) and name not in ("callers", "reveals")
    ]
    rows.append(("empty-vsdd", {"vsdd": []}))
    return rows


def _s2_calls():
    """The calls of the enumeration: each entry's words, their prefixes and
    one extra word, with each subset of the flags of entries sharing the
    first word, an unknown flag and abbreviations."""
    callers = policy.tables().walls["callers"]
    every = [t for texts in callers.values() for t in texts] + list(gg.HUMAN_ONLY)
    calls = []
    for text in every:
        words, flag = _split(text)
        if not words:
            # an entry with no words: the option equals its flag
            calls.append(([], [], flag, False))
            calls.append(([], [], flag, True))
            continue
        lengths = range(1, len(words) + 1)
        word_lists = [words[:k] for k in lengths] + [words + ["more"]]
        kin_flags = sorted({
            _split(other)[1]
            for other in every
            if _split(other)[1] and _split(other)[0][:1] == words[:1]
        })
        flag_sets = [
            list(combo)
            for size in range(len(kin_flags) + 1)
            for combo in itertools.combinations(kin_flags, size)
        ]
        for word_list in word_lists:
            for flags in flag_sets:
                calls.append((word_list, flags, "", False))
                calls.append((word_list, flags, "", True))
            abbreviated = sorted({
                f[:3] for f in flags if len(f) > 3
            } | {f[:-1] for f in flags if len(f) > 4})
            if abbreviated and tuple(abbreviated) not in {tuple(f) for f in flag_sets}:
                calls.append((word_list, abbreviated, "", False))
        unknown = flags + ["--zzz"]
        calls.append((word_list, unknown, "", False))
    return calls


def test_s2_oracle_agrees():
    """The oracle of D2's sentences agrees with the decision, for every row
    and one with ``vsdd = []``, over the enumeration of calls."""
    tables = policy.tables()
    callers = tables.walls
    checked = 0
    for name, row_data in _walls_rows_with_empty():
        row = policy.PolicyRow(name, row_data, False)
        for words, flags, option, cut in _s2_calls():
            call = gg.ToolCall(tuple(words), tuple(flags), option, cut)
            decided = gg.decide_tool_call(call, row, callers)
            wanted = _oracle(list(words), list(flags), option, cut, row_data, callers)
            assert (decided.verdict, decided.entry, decided.groups) == wanted, (
                name, words, flags, option, cut, decided, wanted
            )
            checked += 1
    assert checked > 1000


# --- s3: person-only, every entry, every row ---------------------------------------


def _agent_rows() -> list[str]:
    walls = policy.tables().walls
    return [name for name in walls if name.startswith("vsdd-factory:")]


def test_s3_person_only_every_entry_every_row(project):
    """R1: each HUMAN_ONLY entry is person_only for every row, main
    included; main's ``lock release`` without the flag passes first."""
    code, err = run("vsdd lock release", "", project=project)
    assert code == 0, err
    rows = ["", "workflow-subagent", *_agent_rows()]
    assert len(rows) >= 15
    for agent_type in rows:
        for entry in gg.HUMAN_ONLY:
            code, err = run(f"vsdd {entry}", agent_type, project=project)
            assert code == 10, (agent_type, entry, err)
            assert tags_of(err) == ["gate-guard/person_only"], (agent_type, entry, err)


# --- s4: the ties --------------------------------------------------------------------


def test_s4_tables_tie():
    """HUMAN_ONLY equals the design's copy in [[table:callers]]; no group
    holds a person-only entry; every group a row names exists; PLUGIN_NAME is
    the manifest's name."""
    spec_table = helpers.NEXT.parent / "rewrite" / "spec" / "tables" / "callers.toml"
    design = tomllib.loads(spec_table.read_text(encoding="utf-8"))
    assert tuple(gg.HUMAN_ONLY) == tuple(design["HUMAN_ONLY"])

    walls = policy.tables().walls
    callers = walls["callers"]
    for group, entries in callers.items():
        for text in entries:
            assert text not in gg.HUMAN_ONLY, (group, text)
    for name, data in walls.items():
        if not isinstance(data, dict) or name in ("callers", "reveals"):
            continue
        for group in data.get("vsdd", []):
            assert group in callers, (name, group)

    manifest = json.loads(
        (helpers.PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
    )
    assert manifest["name"] == gg.PLUGIN_NAME
    assert (gg.PLUGIN_ROOT / "py" / "vsdd" / "rules" / "gate_guard.py").exists()


def test_s4_governed_tie():
    """GOVERNED equals the design's copy in [[table:callers]], beside the
    HUMAN_ONLY tie (finding WR-walls-read-15: only the person-only list had
    one)."""
    from vsdd.rules import merge_guard

    spec_table = helpers.NEXT.parent / "rewrite" / "spec" / "tables" / "callers.toml"
    design = tomllib.loads(spec_table.read_text(encoding="utf-8"))
    assert tuple(merge_guard.GOVERNED) == tuple(design["GOVERNED"])


def test_s4_note_names_the_code_homes():
    """No file of the plugin pairs 'hooks/model.py' with HUMAN_ONLY: the
    lists' homes are ``HUMAN_ONLY`` in ``vsdd/rules/gate_guard.py`` and
    ``GOVERNED`` in ``vsdd/rules/merge_guard.py`` (GG-2)."""
    offenders = [
        str(path.relative_to(helpers.PLUGIN))
        for path in (helpers.PLUGIN / "py" / "vsdd").rglob("*")
        if path.is_file()
        and path.suffix in (".py", ".toml")
        and "hooks/model.py" in path.read_text(encoding="utf-8")
        and "HUMAN_ONLY" in path.read_text(encoding="utf-8")
    ]
    assert offenders == [], offenders


@pytest.mark.xfail(
    reason="WR-gate-guard-11: the tests-first and ordinary-commands tables "
    "put the substituted {worktree}/{wt} into shell text unquoted, so a root "
    "with a space in it breaks the case (merged with the fixer's F1-2 and "
    "F1-3; the files are walls-write's and seam-1's, the loaders' own)"
)
def test_wr11_foreign_tables_quote_the_placeholders():
    """A substituted path must survive as one shell word: the templates name
    the path inside `sed -i 's/a/b/' {worktree}/...` and `git -C {wt}`
    without quotes, so a spaced project root splits. Shown, not fixed: the
    tables and both loaders belong to other units."""
    from tests.hooks.test_ordinary_commands import corpus
    from tests.hooks.test_rule_tables import substitute

    spaced = "/channel dir/root"
    leg5 = [
        entry for entry in corpus(root=spaced, wt=spaced)
        if entry["name"] == "probe-git-add-commit-leg5"
    ][0]
    assert spaced in shlex.split(leg5["command"]), leg5["command"]

    table = tomllib.loads(
        (helpers.NEXT / "tests" / "hooks" / "cases" / "tests-first.toml")
        .read_text(encoding="utf-8")
    )
    case = next(
        case for case in table["case"] if "sed on source before red" in case["name"]
    )
    command = substitute(case["set"], {"worktree": spaced})["tool_input.command"]
    assert spaced in shlex.split(command), command


# --- s5: the reader and the decision shape -------------------------------------------


def _call(args: list[str]) -> gg.ToolCall:
    segment = shell.parse("vsdd " + " ".join(args), "/nowhere").segments[0]
    return gg.tool_call(segment)


def test_s5_reader_and_decision_shape():
    assert gg.is_tool_program("vsdd") and gg.is_tool_program("/x/vsdd")
    assert not gg.is_tool_program("vsddx") and not gg.is_tool_program("git")

    call = _call(["-C", "dir", "status"])
    assert call.words == ("status",) and not call.cut  # a leading -C is dropped
    assert _call(["status", "--json", "--fix=1"]).words == ("status",)
    assert _call(["status", "--json", "--fix=1"]).flags == ("--json", "--fix")
    assert _call(["--version"]).option == "--version"
    assert _call([]).option == ""
    other = shell.parse("git status", "/nowhere").segments[0]
    assert gg.tool_call(other) is None  # None for another program
    cut = _call(["gate", "$X"])
    assert cut.words == ("gate",) and cut.cut
    decided = _call(["survey", "a$"])
    assert decided.words == ("survey",) and decided.cut
    # the cut ends the words, not the reading: the later -- arguments are
    # still read into flags, cut at = (3.2)
    late = _call(["status", "$X", "--fix"])
    assert late.words == ("status",) and late.cut
    assert late.flags == ("--fix",)
    late = _call(["lock", "release", "$X", "--force", "--json=1"])
    assert late.words == ("lock", "release") and late.cut
    assert late.flags == ("--force", "--json")

    inc = _call(["refs", "--include-walled"])
    assert gg.carries(inc, "--include-walled")
    assert gg.carries(_call(["refs", "--inc"]), "--include-walled")
    assert gg.carries(_call(["refs", "--in"]), "--include-walled")
    assert not gg.carries(_call(["refs", "--include-walled"]), "--in")
    # a flag of fewer than three characters abbreviates nothing
    assert not gg.carries(gg.ToolCall(("refs",), ("-i",), "", False), "--include-walled")
    # a flag's readability is judged on its part before '=' (3.2): an
    # unreadable value keeps the readable flag and cuts the reading, an
    # unreadable flag name adds nothing
    valued = _call(["status", "--fix=$X"])
    assert valued.flags == ("--fix",) and valued.cut
    assert valued.words == ("status",)
    unclear = _call(["status", "--fi$X"])
    assert unclear.flags == () and unclear.cut
    forced = _call(["lock", "release", "--force=$X"])
    assert forced.flags == ("--force",) and forced.cut
    walled = _call(["refs", "--include-walled=$X"])
    assert walled.flags == ("--include-walled",) and walled.cut


def test_s5_verdict_keys():
    walls = {
        "callers": {
            "g2": ["status --fix", "extra"],
            "g1": ["status", "status --fix"],
        }
    }
    row = policy.PolicyRow("probe", {"vsdd": ["g2", "g1"]}, False)
    decided = gg.decide_tool_call(gg.ToolCall(("status",), (), "", False), row, walls)
    assert decided.verdict == "granted" and decided.groups == ("g1",)
    assert decided.entry == "status"
    flagged = gg.decide_tool_call(
        gg.ToolCall(("status",), ("--fix",), "", False), row, walls
    )
    assert flagged.verdict == "granted" and flagged.groups == ("g2", "g1")
    assert flagged.entry == "status --fix"
    # the three keys of the other verdicts
    assert gg.decide_tool_call(gg.ToolCall((), (), "", False), row, walls).verdict == "none"
    unreadable = gg.decide_tool_call(
        gg.ToolCall((), (), "", True), row, walls
    )
    assert unreadable.verdict == "unreadable" and unreadable.entry == ""
    # cut after the longest entry: decided on the words read
    decided_cut = gg.decide_tool_call(
        gg.ToolCall(("status",), (), "", True), row, walls
    )
    assert decided_cut.verdict == "granted"
    person = gg.decide_tool_call(
        gg.ToolCall(("decide",), (), "", False), row, walls
    )
    assert person.verdict == "person_only" and person.groups == ()


def test_s5_unreadable_versus_decided():
    # "gate $X": a longer entry could still match -> unreadable, passes
    assert decide("vsdd gate $X", "").verdict == "unreadable"
    assert decide("vsdd $X", "").verdict == "unreadable"
    # after the longest entry: decided on the words read
    decided = decide("vsdd survey 'a$'", "vsdd-factory:implementer")
    assert decided.verdict == "not_granted"
    assert decide("vsdd status '*'", "").verdict == "granted"


# --- s6: the remedies work ------------------------------------------------------------


def _instead_line(err: str) -> str:
    for line in err.splitlines():
        if line.startswith("Instead: "):
            return line[len("Instead: "):]
    return ""


def test_s6_no_entries_fix_line():
    """A row with ``vsdd = []``: the remedy names no entry (3.3)."""
    row = policy.PolicyRow("empty-handed", {"vsdd": []}, False)
    assert gg._not_granted_fix(row) == "This caller may run no vsdd subcommand."


def test_s6_fix_lines_work(project):
    # not_granted: the fix line names this row's entries, and one passes
    code, err = run("vsdd status --fix", "vsdd-factory:implementer", project=project)
    assert code == 10
    entries = _instead_line(err).removeprefix("This caller may run: ").rstrip(".").split(", ")
    read_and_story_gate = {
        "gate demo", "gate green", "gate red", "list", "path", "refs", "status",
        "review show",
        "coverage", "validate", "config", "explain", "rules", "--version",
        # walls.toml's read group gained the two help flags (wave 1, row R3).
        "--help", "-h",
    }
    assert set(entries) == read_and_story_gate, entries
    code, err = run(f"vsdd {entries[0]}", "vsdd-factory:implementer", project=project)
    assert code == 0, err

    # tool_only: the clerk runs the tool alone
    code, err = run("vsdd status | head", "vsdd-factory:clerk", project=project)
    assert code == 10 and _instead_line(err).startswith("Run it alone:")
    code, err = run("vsdd status", "vsdd-factory:clerk", project=project)
    assert code == 0, err

    # vsdd_variable: the call without the assignment passes
    code, err = run("VSDD_DEBUG=1 vsdd status", "", project=project)
    assert code == 10 and _instead_line(err) == "Run it without that assignment."
    code, err = run("vsdd status", "", project=project)
    assert code == 0, err

    # tool_bypass: the tool called by name passes
    code, err = run("python3 -m vsdd.cli status", "", project=project)
    assert code == 10 and _instead_line(err).startswith("Call the tool by name:")
    code, err = run("vsdd status", "", project=project)
    assert code == 0, err

    # settings_disables: the file written without the change passes
    payload = helpers.payload("PreToolUse/gate-guard-write.json")
    payload["cwd"] = str(project)
    payload["tool_input"] = {
        "file_path": str(project / ".claude" / "settings.json"),
        "content": '{"disableAllHooks": true}',
    }
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(project))
    assert code == 10
    assert _instead_line(err) == "Write the file without that change."
    payload["tool_input"]["content"] = '{"enabledPlugins": {}}'
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(project))
    assert code == 0, err

    # settings_unmeasured: the whole file, written with the Write tool
    payload = bash_call(
        project,
        f"echo x > {shlex.quote(str(project / '.claude' / 'settings.local.json'))}",
    )
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(project))
    assert code == 10
    assert _instead_line(err) == "Write the whole file with the Write tool, as valid JSON."
    payload = helpers.payload("PreToolUse/gate-guard-write.json")
    payload["cwd"] = str(project)
    payload["tool_input"] = {
        "file_path": str(project / ".claude" / "settings.local.json"),
        "content": '{"enabledPlugins": {}}',
    }
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(project))
    assert code == 0, err


# --- s7: the tool's own backstop -------------------------------------------------------


_BACKSTOP_COMMANDS = (("decide", ("decide", "D-1", "yes")),
                      ("lock release --force", ("lock", "release", "--force")))


@pytest.mark.parametrize("entry,argv", _BACKSTOP_COMMANDS, ids=[e for e, _a in _BACKSTOP_COMMANDS])
def test_s7_backstop_person_only_in_the_tool(tmp_path, entry, argv):
    """Each person-only entry whose command resolves at this tree: the tool
    itself refuses a caller that carries a marker, whatever the hook did."""
    from tests.unit._repo import make_project
    from vsdd.cli.dispatch import main as dispatch_main

    root = make_project(tmp_path / entry.replace(" ", "-"))
    err = io.StringIO()
    code = dispatch_main(
        list(argv),
        cwd=str(root),
        environ={"VSDD_CALLER": "k123", "HOME": str(tmp_path)},
        stdout=io.StringIO(),
        stderr=err,
        stdin_tty=True,
    )
    assert code == 2, err.getvalue()
    assert "only a person may run it" in err.getvalue(), err.getvalue()
