"""ORCH-539 (fix-decompose-story-cuts, rounds 1 and 2): the outline's
method says what a story is cut by. Step 3 of ``methods/decompose.md``
gained, on its own line, the cut of a contract into stories: a story with
a red gate is behaviour with its own tests (its test-writer writes them at
its tests stage), so the outline cuts a contract into no story of tests
alone and no story whose only work is the export or the wiring of
behaviour another story of the outline delivers: that work rides in the
story that delivers the behaviour; a contract is given to more than one
story only where each delivers a part of it the others do not, and each
title says which; a bug is one ``fix`` story. Round 2 (the confirmation's
C1-1) scopes the definition to stories with a red gate and takes the
documentation out of the refusal: a docs story whose only work documents
a contract another story of the outline delivers is required by the
Feature flags paragraph of the same file, by the flag-duties table and by
the built F-READY check (``runbook_lacking``, py/vsdd/flags/plan_checks.py),
and the first wording forbade it word for word. Without the line a plan
that cut one contract into the code, its export and a story of tests alone
passed every gate, and the wave stopped at the story of tests alone, whose
red gate found no red test on the delivered base (the brownfield ingest
leg's S-1.01, S-1.02, S-1.03).

The unit's second round (ORCH-567, ORCH-545, ORCH-559, the confirmation's
C2-1) adds, beside that line, the two sentences of the step-2 line: a
readiness chore is what the task names, built by ``devops`` (the scaffold,
the harness, the CI), and carries no documentation, with a README, a guide
or any file of ``paths.docs`` that the spec asks for a ``docs`` story of
the outline, and no chore's title says that the product builds, installs
or is published where ``build`` is empty; and it carries the multi-story
clause whole, with its ``only where each delivers``. The cases of this
lint tie the sentences to the shipped policy tables, the plan gate's
readiness lacks and the configuration schema, each carrier once with its
operator word; they judge the one shipped text and derive nothing.

The lint was written red on the sealed round dde46d10: its step-2 cases
fail that round's step-2 line, which holds neither sentence yet. The
frame case of the round 1 pin went out after that red, by the ruling of
ORCH-567, as the same class went out of fix-story-kind-words at its join
(ORCH-557). The cases of the round-3 additions were written red on the
sealed round 1df71887, whose step-2 line named the manifest's keys
whatever the project's path classes hold.

Round 3 (ORCH-586, its part (c), the greenfield leg rehearse-x-green-1)
ties the build sentence's manifest arm to the project's path classes: the
step-2 line names the manifest's keys only where ``paths.manifests``
(``paths`` of the same ``config --json`` call) names a manifest, and
where it names none the scaffold is the layout and an import the test
command runs, so a scaffold of a project whose approved toolchain carries
``manifests = []`` asks for no manifest and no packaging metadata. The
arm's carriers, the class key behind ``paths.manifests`` and the walls
grant that lets the chore's builder write a manifest where a class holds
it are held as the other cases hold theirs.
"""

from __future__ import annotations

import json

from tests.tree import tree_path

#: The outline's method: the lint reads its step-2 and step-3 lines.
METHOD = tree_path("next/plugins/vsdd-factory/methods/decompose.md")

#: The step-3 line of the outline's method.
STEP = "3. Per epic its stories:"

#: The step-2 line of the outline's method (the epic line), one in the file.
STEP_TWO = "2. An epic a capability:"

#: The plugin directory, the tree's own.
PLUGIN = tree_path("next/plugins/vsdd-factory")

#: The shipped configuration schema, whose ``commands`` keys the step-2
#: sentences name.
CONFIG_SCHEMA = PLUGIN / "schemas" / "config.schema.json"

#: The words that carry the meaning of the cut, each once on the step-3
#: line: what a story with a red gate is, the two refusals (tests alone;
#: the export or the wiring of another story's behaviour, with its ``no``),
#: the rider that sends the refused work into the delivering story, the
#: multi-story clause, the title rule, and the bug's one story.
CARRIERS = (
    "a story with a red gate is behaviour with its own tests",
    "no story of tests alone",
    "no story whose only work is the export or the wiring of behaviour "
    "another story of the outline delivers",
    "that work rides in the story that delivers the behaviour",
    "a contract is given to more than one story only where each delivers "
    "a part of it the others do not",
    "each title says which",
    "a bug is one `fix` story",
    "a contract that states one rule over functions, commands or files "
    "that other stories create (an error rule, an input rule, a naming "
    "rule; any contract that holds for several functions) goes to each "
    "of those stories for its own surface and to no story of its own, "
    "before them or after them",
    "stories that write the same module declare an order between them by "
    "`depends_on` unless their dependencies already place them in "
    "different waves",
)

#: Words a prohibition on the step-3 line must not name. The line could be
#: read to forbid the readiness chores of ``E-0`` or a ``docs``, ``chore``
#: or ``harness`` story of work that is nobody else's only where such a
#: word stands in a clause of prohibition; the line names none of the
#: three -- the simplest discriminator, held here so a later edit does not
#: reintroduce the misread.
FORBIDDEN_WORDS = ("chore", "docs", "harness")


def _step_line() -> str:
    """The step-3 line of the outline's method, one in the file."""
    lines = METHOD.read_text(encoding="utf-8").split("\n")
    found = [line for line in lines if line.startswith(STEP)]
    assert len(found) == 1, found
    return found[0]


def test_outline_cuts_contract_into_behaviour_stories():
    """Step 3 carries the cut, each carrier word once on its line: a story
    with a red gate is behaviour with its own tests, no story of tests
    alone, no story whose only work is the export or the wiring of another
    story's behaviour, that work rides in the story that delivers the
    behaviour, clauses only the one story delivers are the ground for a
    second story, each title says which, and a bug is one ``fix``
    story."""
    line = _step_line()
    for carrier in CARRIERS:
        assert line.count(carrier) == 1, (carrier, line)


def test_no_story_kind_word_stands_in_a_prohibition():
    """The kinds the cut could be read to forbid are not named on the
    step-3 line: the line names none of ``chore``, ``docs`` nor
    ``harness``, so no clause of it prohibits the readiness chores of
    ``E-0`` or a story of work that is nobody else's."""
    line = _step_line()
    named = [word for word in FORBIDDEN_WORDS if word in line]
    assert named == [], (named, line)


def test_step_names_no_documentation():
    """Step 3 names no ``documentation``: the docs story of the Feature
    flags paragraph -- a ``docs`` story for the runbook, citing the flag's
    ``kill_switch`` contract, which the built F-READY check
    (``runbook_lacking`` in py/vsdd/flags/plan_checks.py) demands of every
    flagged story's chain -- is a story whose only work documents
    behaviour another story of the outline delivers, and step 3 must
    leave room for it."""
    line = _step_line()
    assert "documentation" not in line, line


def test_step_still_names_clone_and_port_kinds():
    """The control: step 3 still sends a clone to a ``facade`` story and a
    port to a ``port`` story, each named once on the line."""
    line = _step_line()
    assert line.count("`facade`") == 1, line
    assert line.count("`port`") == 1, line


#: The carriers of the round-2 sentence on the step-2 line, each with its
#: operator word (the class of the first round's C1-2 and of C2-1): the
#: chores line the round inherits, the chore builder the shipped policy
#: names, the refusal of documentation in a readiness chore, the runbook's
#: story named where it stands, and the refusal of documentation the spec
#: does not ask for.
STEP_TWO_CARRIERS = (
    "the readiness chores in `E-0`, each alone in a wave before every "
    "other story: no story owes a declared dependency on one.",
    "A readiness chore is what the task names, built by `devops`",
    "and carries no documentation",
    "beside the runbook's story of the Feature flags paragraph",
    "plans no documentation the spec does not ask for",
)

#: ORCH-559's sentence, whole, with the manifest arm ORCH-586 conditions
#: on the project's path classes: the freedom a chore's title keeps where
#: the approved toolchain's build command is empty, and what the scaffold
#: is on either side of `paths.manifests`.
BUILD_CLAUSE = (
    "Where `build` is empty (`commands` of `vsdd -C <project dir> config --json`) "
    "no chore's title says that the product builds, installs or is published: "
    "the scaffold is the layout, the manifest's keys where `paths.manifests` "
    "names a manifest (`paths` of the same call), and an import the test "
    "command runs; where it names none the scaffold is the layout and an "
    "import the test command runs."
)

#: ORCH-545's sentence, whole: what a readiness chore is and carries, what
#: of the documentation the spec asks for becomes a ``docs`` story of the
#: outline, and the refusal of documentation the spec does not ask for.
READINESS_CLAUSE = (
    "A readiness chore is what the task names, built by `devops` "
    "(the scaffold, the harness, the CI), and carries no documentation: "
    "a README, a guide, any file of `paths.docs` that the spec asks for is "
    "a `docs` story of the outline (its green gate runs `docs_check`); "
    "beside the runbook's story of the Feature flags paragraph the outline "
    "plans no documentation the spec does not ask for."
)

#: The two carriers of the build sentence's manifest arm on the step-2
#: line, each with its operator words (ORCH-586's part (c), the
#: greenfield leg rehearse-x-green-1): the manifest's keys asked only
#: where the project's path classes name a manifest, and the arm for a
#: project whose classes name none.
MANIFEST_CARRIERS = (
    "the manifest's keys where `paths.manifests` names a manifest "
    "(`paths` of the same call)",
    "where it names none the scaffold is the layout and an import "
    "the test command runs",
)

#: The unconditioned words of the sealed second round: once the line
#: carries the conditioned arm they stand no more, for a criterion that
#: asks for a file no `paths` class holds can be met by no agent of any
#: story.
UNCONDITIONED_WORDS = "the manifest's keys and an import"


def _step_two_line() -> str:
    """The step-2 line of the outline's method, one in the file."""
    lines = METHOD.read_text(encoding="utf-8").split("\n")
    found = [line for line in lines if line.startswith(STEP_TWO)]
    assert len(found) == 1, found
    return found[0]


def _story_kinds() -> dict:
    """The shipped story-kind rows, keyed by id, through the plugin's loader."""
    from vsdd.policy import load

    artifacts = load("artifacts")
    return {row["id"]: row for row in artifacts["story-kind"]}


def test_step_two_sentence_carriers_stand_once_with_their_operator_words():
    """The round-2 sentence stands once on the step-2 line, each carrier
    with its operator word: no clause of it may lose the word that makes it
    a restriction."""
    line = _step_two_line()
    for carrier in STEP_TWO_CARRIERS:
        assert line.count(carrier) == 1, (carrier, line)


def test_build_clause_stands_on_step_two():
    """ORCH-559's sentence stands once on the step-2 line with its operator
    words, and names the scaffold's two arms: where the project's
    `paths.manifests` names a manifest the scaffold is the layout, the
    manifest's keys and an import the test command runs, and where it
    names none the scaffold is the layout and an import the test command
    runs."""
    line = _step_two_line()
    assert line.count(BUILD_CLAUSE) == 1, line


def test_manifest_arm_carriers_stand_once_with_their_operator_words():
    """ORCH-586: each carrier of the manifest arm stands once on the step-2
    line with its operator words, and the unconditioned words of the
    sealed second round stand no more -- the manifest's keys are asked of
    a scaffold only where `paths.manifests` names a manifest, and where it
    names none the scaffold is the layout and an import the test command
    runs."""
    line = _step_two_line()
    for carrier in MANIFEST_CARRIERS:
        assert line.count(carrier) == 1, (carrier, line)
    assert UNCONDITIONED_WORDS not in line, line


def test_manifest_token_follows_the_shipped_tables():
    """ORCH-586, both directions: the token the step-2 line names is the
    manifests class's ``from_config`` key of the shipped classes table,
    read through the plugin's loader, so the sentence follows the table;
    ``manifests`` is a key of ``paths`` in the shipped configuration
    schema; and the chore row's implement agent holds the write class
    ``manifests`` in the shipped walls -- a classes table that names the
    key otherwise, a schema without the key, or a walls row that took the
    class from the chore's builder turns this red until the sentence
    follows."""
    from vsdd.policy import load

    line = _step_two_line()
    classes = load("classes")
    token = f"`{classes['manifests']['from_config']}`"
    assert line.count(token) == 1, (token, line)
    schema = json.loads(CONFIG_SCHEMA.read_text(encoding="utf-8"))
    paths = schema["properties"]["paths"]["properties"]
    assert "manifests" in paths, sorted(paths)
    walls = load("walls")
    builder = _story_kinds()["chore"]["implement_agent"]
    assert f"built by `{builder}`" in line, line
    grants = walls[f"vsdd-factory:{builder}"]["write"]
    assert any(entry.split(":")[0] == "manifests" for entry in grants), (
        builder,
        grants,
        line,
    )


def test_readiness_clause_stands_on_step_two():
    """ORCH-545's sentence stands once on the step-2 line, whole, with its
    restriction word: only documentation the spec asks for becomes a
    ``docs`` story of the outline, so the sentence fails when the word is
    dropped or turned."""
    line = _step_two_line()
    assert line.count(READINESS_CLAUSE) == 1, line


def test_step_two_documents_the_kind_whose_agent_the_walls_grant_docs():
    """ORCH-545: the kind the step-2 sentence gives documentation to is the
    kind whose implement agent the shipped walls grant the ``docs`` class,
    read through the plugin's loader, in both directions -- a second builder
    granted ``docs``, or the ``docs`` kind given an agent whose row does
    not hold the class, turns this red until the sentence follows. The
    agent the line names as the chores' builder is the chore kind's
    implement agent, whose walls row holds no ``docs`` class."""
    line = _step_two_line()
    kinds = _story_kinds()
    from vsdd.policy import load

    walls = load("walls")

    def holds_docs(agent):
        grants = walls[f"vsdd-factory:{agent}"]["write"]
        return any(entry.split(":")[0] == "docs" for entry in grants)

    holders = sorted(
        kind for kind, row in kinds.items() if holds_docs(row["implement_agent"])
    )
    assert "`docs` story of the outline" in line, line
    assert holders == ["docs"], (holders, line)
    chore_builder = kinds["chore"]["implement_agent"]
    assert f"built by `{chore_builder}`" in line, line
    assert holds_docs(chore_builder) is False, (chore_builder, line)


def test_step_two_readiness_names_are_the_plan_gates_lacks():
    """ORCH-545: the three names in the parenthesis are the readiness lacks
    of the shipped plan gate, read out of ``vsdd.gates.planlib
    .READINESS_ORDER`` -- never retyped -- in its order, in both directions:
    a lack added to the tuple, or one of the three taken from the line,
    turns this red until the parenthesis follows."""
    from vsdd.gates.planlib import READINESS_ORDER

    line = _step_two_line()
    marker = "built by `devops` ("
    start = line.index(marker) + len(marker)
    inner = line.index(")", start)
    named = [
        (piece[len("the "):] if piece.startswith("the ") else piece).lower()
        for piece in line[start:inner].split(", ")
    ]
    assert named == [str(one).lower() for one in READINESS_ORDER], (
        named,
        READINESS_ORDER,
    )


def test_step_two_paths_docs_is_the_docs_class_key():
    """ORCH-545: the ``paths.docs`` the sentence names is the docs class's
    ``from_config`` key of the shipped classes table, so the sentence
    follows the table and not the other way."""
    from vsdd.policy import load

    line = _step_two_line()
    docs = load("classes")["docs"]
    assert f"`{docs['from_config']}`" in line, line


def test_step_two_command_tokens_are_shipped_schema_keys():
    """ORCH-545 and ORCH-559: ``docs_check`` and ``build`` are keys of
    ``commands`` in the shipped configuration schema, the shipped docs
    kind's note names the check, and the step-2 line carries the token."""
    line = _step_two_line()
    schema = json.loads(CONFIG_SCHEMA.read_text(encoding="utf-8"))
    commands = schema["properties"]["commands"]["properties"]
    assert "build" in commands, sorted(commands)
    assert "docs_check" in commands, sorted(commands)
    assert "`docs_check`" in line, line
    kinds = _story_kinds()
    assert "docs_check" in kinds["docs"]["note"], kinds["docs"]["note"]
