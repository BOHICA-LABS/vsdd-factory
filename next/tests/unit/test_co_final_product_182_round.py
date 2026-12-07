"""The close-out's round co-final-product-182: the read walls' reader reads
``--max-depth=<value>`` and ``--min-depth=<value>`` of the session's own grep
as the recursion they are (finding ORCH-1079, on the orchestrating session's
ruling (M1) to (M5) of 01:12 on 2026-12-07), and the platform page's last
paragraph says what the orchestrating session's answer files hold (finding
ORCH-1080; words of the page, guarded by the docstrings and by
rewrite/spec/topics/hook-platform-facts.md itself).

In a Claude Code session the bare word ``grep`` is a shell function that
runs the Claude Code binary as ugrep 7.8.4. Beside ``--depth`` and a digit
1 to 9 in a short option or cluster (the round of co-final-product-137), the
program takes two more long options that turn its recursion on:
``--max-depth=<value>`` and ``--min-depth=<value>``, whatever the value —
measured by the orchestrating session in its own ``Bash`` tool on 2026-12-07
(answers orch-1079-measure-answers-3.txt, -4.txt and -5.txt; NO agent of the
build repeats that measurement, and no play here runs the bare words
``grep`` or ``find``: every command below is handed to the hook as text, in
process). Measured on the base 252cd7fd through this hook:
``grep --max-depth=2 attacker .factory`` passed for all five caller worlds
where ``grep -r attacker .factory`` was refused ``read-walls/ancestor_search``
(13 cells an option at the state directory, above it, with no operand, at a
holdout file and at a plain file for the two reviewers: 39 cells). Measured
through the reader alone on the same base, the eight recursing forms the
ruling names (``--depth=1,2``, ``--depth=,2``, ``-d recurse``,
``-drecurse``, ``--directories=recurse``, ``-R``,
``--dereference-recursive``, ``--recursive``) answer as their ``-r`` twin in
every cell (260 forms over five worlds, no fault): they are pinned below,
each answering as its twin.

Every assertion is an equality of two answers asked in the same test — the
code and the rule's tag — never a copied table of codes: a depth form
against its plain twin, a control against the plain command. The bound of
the ruling (M3): no cell the base refuses may pass that its ``-r`` twin does
not, and no cell may turn but a form that holds one of the two options with
``=``, equal to its twin.

The product lines this file guards carry one break row each in
next/tests/unit/co_final_product_182_breaks.json."""

from __future__ import annotations

import itertools
import json
import os
import re
import subprocess

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_walls_read_rule import (
    HOLDOUT_EVALUATOR,
    IMPLEMENTER,
    SCENARIO_REVIEWER,
    fire,
    make,
    tool_payload,
)
from vsdd.hooks import reads
from vsdd.hooks.shell import Segment, parse

TAG = re.compile(r"\b([a-z][a-z-]+/[a-z_]+)\b")


# --- the hook runner: five caller worlds, the read-walls row and the whole
# --- registry, in process (the landed walls' test file's own helpers)


def _five_worlds(tmp_path):
    """The implementer, the main session, the walled main session, the
    holdout-evaluator and the scenario-reviewer, on a project that holds the
    holdout scenario, product code, a plain file and the lists of targets."""
    plain = make(tmp_path / "plain")
    walled = make(tmp_path / "walled", wall=True)
    for project in (plain, walled):
        (project / "d").write_text("attacker\n", encoding="utf-8")
        (project / "roots.txt").write_text(".factory\n", encoding="utf-8")
        (project / "list.txt").write_text(
            ".factory/holdout/HS-001.md\n", encoding="utf-8"
        )
    return [
        ("impl", plain, IMPLEMENTER),
        ("main", plain, None),
        ("main-walled", walled, None),
        ("he", plain, HOLDOUT_EVALUATOR),
        ("sr", plain, SCENARIO_REVIEWER),
    ]


def _cell(asked, fired, project, agent, mode, command):
    """One answer of the hook: the exit code and the refusal's tag, asked
    once per (mode, world, command) and remembered — the world keyed by its
    project and its agent together, so no world is served another world's
    cached answer (finding co-final-product-182-C1-1: four of the five
    worlds share one project object), and every ``(id(project), agent)``
    pair actually asked recorded in ``fired``. ``row`` is the read-walls
    row alone, ``full`` the whole registry."""
    memo = (mode, id(project), agent, command)
    if memo in asked:
        return asked[memo]
    fired.add((id(project), agent))
    payload = tool_payload("Bash", {"command": command}, agent=agent)
    kw = {} if mode == "row" else {"entries": None}
    code, _out, err = fire(project, payload, **kw)
    tag = TAG.search(err or "")
    asked[memo] = cell = [code, tag.group(1) if tag else ""]
    return cell


def _assert_equal(asked, fired, project, agent, mode, form, twin):
    got = _cell(asked, fired, project, agent, mode, form)
    want = _cell(asked, fired, project, agent, mode, twin)
    assert got == want, (
        f"[{mode}] {form!r} answers {got}, its plain twin {twin!r} "
        f"answers {want}"
    )


#: The spellings of the two options the orchestrating session measured
#: (2026-12-07, answers -3 and -4): each with ``-r`` in the option's place,
#: which is what the reader must answer for the form. The composite rows put
#: ``-r`` where one of the two options stands, the other option riding the
#: same call beside it.
MAX_MIN_SPELLINGS = (
    ("--max-depth=2", "-r"),
    ("--max-depth=1", "-r"),
    ("--max-depth=10", "-r"),
    ("--max-depth=0", "-r"),
    ("--max-depth=x", "-r"),
    ("--max-depth=", "-r"),
    ("--min-depth=1", "-r"),
    ("--min-depth=2", "-r"),
    ("--min-depth=3", "-r"),
    ("--min-depth=0", "-r"),
    ("--min-depth=x", "-r"),
    ("--min-depth=1 --max-depth=3", "-r --max-depth=3"),
    ("-s --max-depth=2", "-s -r"),
    ("--directories=skip --max-depth=2", "--directories=skip -r"),
    ("-d skip --max-depth=2", "-d skip -r"),
)

#: The targets of the measured forms: the state directory, above it, below
#: it, a holdout file, a product file, a plain file, and no operand.
TARGETS = (
    ("at", ".factory"),
    ("above", "."),
    ("below", ".factory/holdout"),
    ("hfile", ".factory/holdout/HS-001.md"),
    ("pfile", "src/lib.rs"),
    ("plain-d", "d"),
    ("none", ""),
)


def test_max_depth_and_min_depth_answer_as_their_minus_r_twin(tmp_path):
    """``--max-depth=<value>`` and ``--min-depth=<value>``, whatever the
    value (a number, 0, a word, the empty value), and the two options behind
    ``-s``, ``--directories=skip``, ``-d skip`` and each other, answer — in
    all five caller worlds at the read-walls row and with the whole registry
    — exactly what the same command with ``-r`` in the option's place
    answers (the ruling's (M1); 15 spellings x 7 targets x 5 worlds x 2
    registry modes, 1,050 pairs; measured on the base 252cd7fd on
    2026-12-07, where the form passed wherever its twin was refused). Break:
    one of the two options out of the option words of
    :func:`vsdd.hooks.reads._is_recursive`, or its value read as a number
    alone."""
    worlds = _five_worlds(tmp_path)
    asked: dict = {}
    fired: set = set()
    checked = 0
    for _world, project, agent in worlds:
        for opt, twin_opt in MAX_MIN_SPELLINGS:
            for _tname, target in TARGETS:
                form = " ".join(x for x in ("grep", opt, "attacker", target) if x)
                twin = " ".join(
                    x for x in ("grep", twin_opt, "attacker", target) if x
                )
                for mode in ("row", "full"):
                    _assert_equal(
                        asked, fired, project, agent, mode, form, twin
                    )
                    checked += 1
    # Guard (finding co-final-product-182-C1-1): the memo keys the answer on
    # the agent beside the project, so every world's answers were asked in
    # person; with the agent out of the key four of the five worlds read the
    # implementer's cache and only two of the five pairs stand here.
    assert fired == {(id(project), agent) for _w, project, agent in worlds}
    assert checked == 1050  # measured as 1050, base 252cd7fd, 2026-12-07


#: The two options at every other place of the call where the preparation's
#: table asked them (behind the operands, behind ``-e``'s pattern, as
#: ``-e``'s pattern, behind ``--``, between other options, in ``sh -c``, a
#: subshell, ``nohup``, ``timeout``, before a pipe, quoted), each with its
#: ``-r`` twin at the same place. The thirteenth row of the preparation
#: (index 13) rides here beside its assignment ``N=2`` with the option's
#: value a literal; the row after it holds the preparation's real
#: substitution ``--max-depth=$N`` — the word the parse keeps, a value not
#: expanded here — which answers what its ``-r`` twin answers, measured in
#: the five worlds (finding co-final-product-182-C1-2).
PLACES = (
    ("grep attacker .factory {opt}", "grep attacker .factory -r"),
    ("grep -e attacker {opt} .factory", "grep -e attacker -r .factory"),
    ("grep -e {opt} .factory", "grep -e -r .factory"),
    ("grep -- {opt} .factory", "grep -- -r .factory"),
    ("grep -n {opt} -i attacker .factory", "grep -n -r -i attacker .factory"),
    ("sh -c 'grep {opt} attacker .factory'", "sh -c 'grep -r attacker .factory'"),
    ("(grep {opt} attacker .factory)", "(grep -r attacker .factory)"),
    ("nohup grep {opt} attacker .factory", "nohup grep -r attacker .factory"),
    ("timeout 5 grep {opt} attacker .factory", "timeout 5 grep -r attacker .factory"),
    ("grep {opt} attacker .factory | head", "grep -r attacker .factory | head"),
    ("cat d | grep {opt} attacker", "cat d | grep -r attacker"),
    ("grep '{opt}' attacker .factory", "grep '-r' attacker .factory"),
    ('grep "{opt}" attacker .factory', 'grep "-r" attacker .factory'),
    ("N=2; grep {opt} attacker .factory", "N=2; grep -r attacker .factory"),
    ("grep attacker '{opt}' .factory", "grep attacker '-r' .factory"),
    ("N=2; grep --max-depth=$N attacker .factory", "N=2; grep -r attacker .factory"),
)


def test_the_two_options_at_every_other_place_of_the_call(tmp_path):
    """The two options stand where the preparation's table asked them and
    answer there, in all five caller worlds at the read-walls row and with
    the whole registry, what their ``-r`` twin answers at the same place
    (2 options x 16 places x 5 worlds x 2 registry modes, 320 pairs; the
    quoted forms hand the quoted word the shell keeps as one word; the
    substitution row holds the option's word with the value ``$N``, which
    the parse keeps unexpanded). Break: the place of the option in the
    words read — an option read only before the operands — or a value led
    by ``$`` shunned."""
    worlds = _five_worlds(tmp_path)
    asked: dict = {}
    fired: set = set()
    checked = 0
    for _world, project, agent in worlds:
        for opt in ("--max-depth=2", "--min-depth=1"):
            for form_tpl, twin_tpl in PLACES:
                form = form_tpl.format(opt=opt)
                twin = twin_tpl.format(opt=opt)
                for mode in ("row", "full"):
                    _assert_equal(
                        asked, fired, project, agent, mode, form, twin
                    )
                    checked += 1
    # Guard (finding co-final-product-182-C1-1), as in the tests above.
    assert fired == {(id(project), agent) for _w, project, agent in worlds}
    assert checked == 320  # measured as 320, base 252cd7fd + this pass, 2026-12-07


#: The controls: the forms the program refuses or answers as the plain
#: command, which the reader must not read as a recursion — the blank form
#: (the value as the next word: the program answers 'missing argument', exit
#: 2, nothing read), an abbreviation, ugrep's two-word spellings --maxdepth
#: and -maxdepth (measured refused, answers -4), egrep and fgrep, the
#: system's GNU programs, which keep the base's reading, rgrep, which is
#: grep -r to the reader, and the trailing ``--depth``, which stays as the
#: round of co-final-product-137 left it.
CONTROLS = (
    ("grep --max-depth 2 attacker {}", "grep attacker {}"),
    ("grep --min-depth 1 attacker {}", "grep attacker {}"),
    ("grep --max-dep=2 attacker {}", "grep attacker {}"),
    ("grep --maxdepth=2 attacker {}", "grep attacker {}"),
    ("grep -maxdepth 2 attacker {}", "grep attacker {}"),
    ("egrep --max-depth=2 attacker {}", "egrep attacker {}"),
    ("egrep --min-depth=1 attacker {}", "egrep attacker {}"),
    ("fgrep --max-depth=2 attacker {}", "fgrep attacker {}"),
    ("fgrep --min-depth=1 attacker {}", "fgrep attacker {}"),
    ("rgrep --max-depth=2 attacker {}", "rgrep attacker {}"),
    ("rgrep --min-depth=1 attacker {}", "rgrep attacker {}"),
    ("grep attacker {} --depth", "grep attacker {}"),
)

CONTROL_TARGETS = (".factory", "src/lib.rs", "d")


def test_the_not_read_forms_answer_as_the_plain_command(tmp_path):
    """The blank form, the abbreviations, ``--maxdepth``, ``-maxdepth``,
    ``egrep``'s and ``fgrep``'s and ``rgrep``'s calls with the two options,
    and a trailing ``--depth``, answer as the plain command answers — in all
    five caller worlds at the read-walls row and with the whole registry
    (12 controls x 3 targets x 5 worlds x 2 registry modes, 360 pairs,
    measured). Break: the blank form read — the reader taking the next word
    of ``--max-depth`` as the value the program refuses."""
    worlds = _five_worlds(tmp_path)
    asked: dict = {}
    fired: set = set()
    checked = 0
    for _world, project, agent in worlds:
        for form_tpl, plain_tpl in CONTROLS:
            for target in CONTROL_TARGETS:
                form = form_tpl.format(target)
                plain = plain_tpl.format(target)
                for mode in ("row", "full"):
                    _assert_equal(
                        asked, fired, project, agent, mode, form, plain
                    )
                    checked += 1
    # Guard (finding co-final-product-182-C1-1), as in the tests above.
    assert fired == {(id(project), agent) for _w, project, agent in worlds}
    assert checked == 360  # measured as 360, base 252cd7fd, 2026-12-07


def test_the_reader_alone_answers_the_measured_cells():
    """The reader itself, in process, on the literal commands of the
    orchestrating session's answer files: the two options with a value
    behind ``=`` are a recursion for every program whose name is grep,
    whatever the value (0, a word, the empty value — a value the program
    refuses reads no file); the blank form, the abbreviations and
    ``--maxdepth`` are not; egrep and fgrep keep the base's reading; a
    trailing ``--depth`` stays as the unit of co-final-product-137 left it.
    Break: any rule of the two options out or widened."""
    recursing = (
        "grep --max-depth=2 attacker .factory",
        "grep --max-depth=0 attacker .factory",
        "grep --max-depth=x attacker .factory",
        "grep --max-depth= attacker .factory",
        "grep --min-depth=1 attacker .factory",
        "grep --min-depth=0 attacker .factory",
        "grep --min-depth=1 --max-depth=3 attacker .factory",
        "grep -s --max-depth=2 attacker .factory",
        "grep --directories=skip --max-depth=2 attacker .factory",
        "grep -d skip --min-depth=1 attacker .factory",
        "/usr/bin/grep --max-depth=2 attacker .factory",
        "command grep --min-depth=1 attacker .factory",
    )
    for command in recursing:
        segment = parse(command, "/proj").segments[0]
        assert reads._is_recursive(segment), command
    plain = (
        "grep --max-depth 2 attacker .factory",
        "grep --min-depth 1 attacker .factory",
        "grep --max-dep=2 attacker .factory",
        "grep --maxdepth=2 attacker .factory",
        "grep -maxdepth 2 attacker .factory",
        "grep attacker .factory --depth",
        "egrep --max-depth=2 attacker .factory",
        "fgrep --min-depth=1 attacker .factory",
        "grep attacker .factory",
    )
    for command in plain:
        segment = parse(command, "/proj").segments[0]
        assert not reads._is_recursive(segment), command


# --- the generated walk, in process ---------------------------------------
#
#: The tokens of the walk: the two options with and without a value behind
#: ``=``, the refused spellings beside them, the depth words of the earlier
#: round and the plain words of a grep's command line.
WALK_TOKENS = (
    "--max-depth=2",
    "--min-depth=1",
    "--max-depth",
    "2",
    "--max-dep=2",
    "--maxdepth=2",
    "--depth=2",
    "-r",
    "--",
    "attacker",
    ".factory",
    "-s",
)


def _twin(tokens: tuple[str, ...]) -> tuple[str, ...]:
    """The plain twin of a list: ``-r`` in the place of each of the two
    options read with a value behind ``=`` (the ruling's (M1): the form
    answers what ``-r`` answers at the same place), every other word
    standing. A list without one of the two options is its own twin."""
    return tuple(
        "-r" if token in ("--max-depth=2", "--min-depth=1") else token
        for token in tokens
    )


def _segment(tokens: tuple[str, ...]) -> Segment:
    return Segment(
        text="",
        joiner="",
        assignments=(),
        program="grep",
        args=tokens,
        redirects=(),
        where="/proj",
        opaque=False,
    )


def test_the_max_min_depth_walk_agrees_with_its_minus_r_twin():
    """Over every ordered list of up to three tokens of :data:`WALK_TOKENS`
    (12 tokens: 12 + 144 + 1,728 = 1,884 lists — measured, base 252cd7fd +
    this round, 2026-12-07), :func:`vsdd.hooks.reads._is_recursive` answers
    for each list what it answers for the list with ``-r`` in the place of
    each of the two options: behind the operands, behind ``--``, beside the
    refused spellings, doubled, in every order the words can stand. Break:
    one of the two options out of the option words, or its value read as a
    number alone."""
    walked = 0
    divergent = []
    for size in (1, 2, 3):
        for combo in itertools.product(WALK_TOKENS, repeat=size):
            twin = _twin(combo)
            if reads._is_recursive(_segment(combo)) != reads._is_recursive(
                _segment(twin)
            ):
                divergent.append((combo, twin))
            walked += 1
    assert walked == 12 + 12**2 + 12**3  # 1,884: the walk is not empty
    assert divergent == [], divergent[:16]


# --- through the real launcher --------------------------------------------
#
#: The launch cells: the state directory, the five caller worlds, the two
#: options and the blank-form control, each beside its twin. The launcher
#: (sh py/launch.sh hook gate, the whole registry) answers a refusal with
#: exit 2 and the rule's tag in its text.


SID = "11111111-2222-3333-4444-555555555555"


def _launch(project, command, agent, scratch):
    """The real launcher's answer to one command: [exit code, the refusal's
    tag]. The stand-ins of the person's real claude program stand first on
    the PATH the launch sees, and its environment carries no CLAUDE or VSDD
    variable of the caller."""
    standbin = scratch / "standbin"
    standbin.mkdir(exist_ok=True)
    for name in ("claude", "claude-code"):
        standin = standbin / name
        if not standin.exists():
            standin.write_text(
                "#!/bin/sh\necho \"$0 '$*'\" >> "
                "\"${VSDD_STANDIN_LOG:?}\"; exit 127\n",
                encoding="utf-8",
            )
            standin.chmod(0o755)
    home = scratch / "home"
    home.mkdir(exist_ok=True)
    payload = {
        "cwd": str(project),
        "effort": "medium",
        "hook_event_name": "PreToolUse",
        "permission_mode": "default",
        "prompt_id": "p-1",
        "session_id": SID,
        "tool_input": {"command": command},
        "tool_name": "Bash",
        "tool_use_id": "toolu_1",
        "transcript_path": f"{home}/.claude/projects/-scratch-proj/{SID}.jsonl",
    }
    if agent:
        payload.update({"agent_id": "agent-7", "agent_type": agent})
    env = {
        k: v
        for k, v in os.environ.items()
        if not (k.startswith("CLAUDE") or k.startswith("VSDD"))
    }
    env.update(
        {
            "CLAUDE_PLUGIN_ROOT": str(helpers.PLUGIN),
            "CLAUDE_PROJECT_DIR": str(project),
            "HOME": str(home),
            "XDG_CACHE_HOME": str(scratch / "cache"),
            "PYTHONDONTWRITEBYTECODE": "1",
            "VSDD_STANDIN_LOG": str(scratch / "standins.log"),
            "PATH": f"{standbin}{os.pathsep}{env.get('PATH', '')}",
        }
    )
    x = subprocess.run(
        ["sh", str(helpers.PLUGIN / "py" / "launch.sh"), "hook", "gate"],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=str(project),
        env=env,
        timeout=180,
    )
    said = x.stderr.strip() or x.stdout.strip()
    tags = sorted(set(re.findall(r"\[([a-z-]+/[a-z_]+) b-[0-9a-f]+\]", said)))
    return [x.returncode, ",".join(tags)]


def test_through_the_real_launcher(tmp_path):
    """Through the real launcher (sh py/launch.sh hook gate), each of the
    two options at the state directory answers, for every one of the five
    caller worlds, what its ``-r`` twin answers there, and the blank form
    answers what the plain command answers (the ruling's (M5); 5 worlds x 3
    pairs of a form and its twin, 30 launch cells, each world's cell asked
    in person — the memo keys the world by its agent beside its project,
    finding co-final-product-182-C1-1; measured on the base 252cd7fd on
    2026-12-07, where the two options passed and their twins were refused).
    Break: one of the two options out of the option words of
    :func:`vsdd.hooks.reads._is_recursive`, or the agent out of the memo's
    key."""
    scratch = tmp_path / "launch-scratch"
    scratch.mkdir()
    worlds = _five_worlds(tmp_path)
    asked: dict = {}
    fired: set = set()

    def cell(agent, project, command):
        memo = (id(project), agent, command)
        if memo not in asked:
            fired.add((id(project), agent))
            asked[memo] = _launch(project, command, agent, scratch)
        return asked[memo]

    for _name, project, agent in worlds:
        for form, twin in (
            ("grep --max-depth=2 attacker .factory", "grep -r attacker .factory"),
            ("grep --min-depth=1 attacker .factory", "grep -r attacker .factory"),
            ("grep --max-depth 2 attacker .factory", "grep attacker .factory"),
        ):
            assert cell(agent, project, form) == cell(agent, project, twin), (
                f"{form!r} answers other than its twin {twin!r}"
            )
    # Guard (finding co-final-product-182-C1-1), as in the tests above.
    assert fired == {(id(project), agent) for _w, project, agent in worlds}
    assert asked  # the walk is not empty


def test_the_eight_measured_recursion_forms_pin_as_their_twin(tmp_path):
    """The eight recursing forms the ruling measured into the reader before
    this round — ``--depth=1,2``, ``--depth=,2``, ``-d recurse``,
    ``-drecurse``, ``--directories=recurse``, ``-R``,
    ``--dereference-recursive``, ``--recursive`` (the ruling's (M2): every
    one already refused as its twin is pinned — measured on the base
    252cd7fd on 2026-12-07, each as its ``-r`` twin in every cell, 260
    forms) — answer, in all five caller worlds at the read-walls row and
    with the whole registry, what their ``-r`` twin answers (8 forms x 7
    targets x 5 worlds x 2 registry modes, 560 pairs). Break: any of the
    eight readings out of the reader — the pins turn red with the twin."""
    worlds = _five_worlds(tmp_path)
    asked: dict = {}
    fired: set = set()
    checked = 0
    eight = (
        ("--depth=1,2", "-r"),
        ("--depth=,2", "-r"),
        ("-d recurse", "-r"),
        ("-drecurse", "-r"),
        ("--directories=recurse", "-r"),
        ("-R", "-r"),
        ("--dereference-recursive", "-r"),
        ("--recursive", "-r"),
    )
    for _world, project, agent in worlds:
        for opt, twin_opt in eight:
            for _tname, target in TARGETS:
                form = " ".join(x for x in ("grep", opt, "attacker", target) if x)
                twin = " ".join(
                    x for x in ("grep", twin_opt, "attacker", target) if x
                )
                for mode in ("row", "full"):
                    _assert_equal(
                        asked, fired, project, agent, mode, form, twin
                    )
                    checked += 1
    # Guard (finding co-final-product-182-C1-1), as in the tests above.
    assert fired == {(id(project), agent) for _w, project, agent in worlds}
    assert checked == 560  # measured as 560, base 252cd7fd, 2026-12-07
