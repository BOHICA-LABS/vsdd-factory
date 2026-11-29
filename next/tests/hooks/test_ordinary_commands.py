"""The corpus of ordinary commands (widen wave 1, ORDER.md section 3, items
2, 4 and 5; seam 1): the commands an ordinary builder session runs, held in
one file so that one run of the real hook runner with the whole registered
rule table stands for them all.

The corpus lives in ``tests/hooks/cases/ordinary-commands.toml`` as an array
of ``[[entry]]`` tables with four keys — ``name`` (unique), ``command``,
``where`` (``root`` or ``worktree``) and ``caller`` (an agent_type; ``""`` is
the main session). An entry the registered rules are expected to block is
named by a ``[[corpus_block]]`` table with ``name``, ``code`` and ``reason``,
standing either in the corpus file itself (with a ``rule`` key, for the
fenced tables of the built rules) or in the ``TH/cases/<rule>.toml`` of the
rule that blocks. Rule units run an entry as other callers in their own
tests; this file runs each entry once, as its own caller, through the real
hook runner with the full registry, in one surveyed story with red evidence
built by ``tests.hooks.rule_projects``.
"""

from __future__ import annotations

import re
import tempfile
import tomllib
from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.unit import test_registers_spikes_support as rs_sup

CORPUS = Path(__file__).resolve().parent / "cases" / "ordinary-commands.toml"
CASES = CORPUS.parent
PLACEHOLDERS = ("{root}", "{wt}", "{plugin}", "{tmp}")

#: The person-only forms a corpus entry never carries (ORDER.md section 3,
#: item 4): subcommand forms the wall table reserves for the person at the
#: keyboard, so no rule test may stand them in an agent's mouth. `import`
#: counts unless it carries --dry-run.
PERSON_ONLY_FORMS = (
    ("decide",),
    ("config", "set"),
    ("cycle", "close"),
    ("lock", "release", "--force"),
    ("init", "--fresh"),
    ("import",),
    ("obs", "up", "--adopt"),
)


def corpus(*, root=None, wt=None, plugin=None, tmp=None) -> list[dict]:
    """The one loader of the corpus: the entries in file order, each a new
    dict of the four keys, every placeholder for which an argument is given
    replaced by it. `plugin` defaults to the repository's plugin directory
    (``runner_helpers.PLUGIN``) and `tmp` to the resolved system temporary
    directory; ``{root}`` and ``{wt}`` are left as written when not given."""
    if plugin is None:
        plugin = str(helpers.PLUGIN)
    if tmp is None:
        tmp = str(Path(tempfile.gettempdir()).resolve())
    table = tomllib.loads(CORPUS.read_text(encoding="utf-8"))
    entries = []
    for entry in table.get("entry", []):
        command = entry["command"]
        for placeholder, value in (
            ("{root}", root), ("{wt}", wt), ("{plugin}", plugin), ("{tmp}", tmp),
        ):
            if value is not None:
                command = command.replace(placeholder, value)
        entries.append({
            "name": entry["name"],
            "command": command,
            "where": entry["where"],
            "caller": entry["caller"],
        })
    return entries


def expected_blocks() -> list[dict]:
    """Every ``[[corpus_block]]`` table of the case files: the rule named by
    the table's own ``rule`` key or, when the table stands in another file,
    by the file's name. A table carries exactly ``name``, ``code`` and
    ``reason`` — plus ``rule`` in the corpus file itself, whose tables are
    fenced — and a table without them fails here, naming its file and
    table."""
    blocks = []
    for path in sorted(CASES.glob("*.toml")):
        own_rule_key = path == CORPUS
        keys = {"name", "code", "reason"} | ({"rule"} if own_rule_key else set())
        for block in tomllib.loads(path.read_text(encoding="utf-8")).get("corpus_block", []):
            assert set(block) == keys, (
                f"{path.name}: [[corpus_block]] {block.get('name', '?')!r} "
                f"must carry exactly {sorted(keys)}, not {sorted(block)}"
            )
            resolved = dict(block)
            if not own_rule_key:
                resolved["rule"] = path.stem
            resolved["file"] = path.name
            blocks.append(resolved)
    return blocks


def _person_only_form(command: str) -> str | None:
    """The person-only form the command carries, or ``None``."""
    words = command.split()
    if not words or words[0] != "vsdd":
        return None
    rest = words[1:]
    for form in PERSON_ONLY_FORMS:
        head, *flags = form
        if rest[:1] != [head]:
            continue
        if head == "import":
            if "--dry-run" not in rest:
                return " ".join(form)
            continue
        if all(flag in rest for flag in flags):
            return " ".join(form)
    return None


def test_entries_are_unique_and_whole():
    """Every entry carries the four keys, a unique name, a where the runner
    knows, and no person-only form."""
    entries = corpus()
    assert entries, "the corpus holds no entry"
    names = [entry["name"] for entry in entries]
    assert len(names) == len(set(names))
    for entry in entries:
        assert set(entry) == {"name", "command", "where", "caller"}, entry
        assert entry["where"] in ("root", "worktree"), entry
        assert entry["command"] == entry["command"].strip(), entry
        assert _person_only_form(entry["command"]) is None, entry


def test_loader_leaves_placeholders_as_written():
    """With no argument the loader is still a valid call: ``{plugin}`` and
    ``{tmp}`` take their defaults and ``{root}`` and ``{wt}`` are left as
    written."""
    raw = tomllib.loads(CORPUS.read_text(encoding="utf-8"))["entry"]
    filled = {entry["name"]: entry["command"] for entry in corpus(
        root="/corpus/root", wt="/corpus/wt",
        plugin="/corpus/plugin", tmp="/corpus/tmp",
    )}
    left = {entry["name"]: entry["command"] for entry in corpus()}
    for entry in raw:
        every = filled[entry["name"]]
        nowhere = left[entry["name"]]
        for placeholder in PLACEHOLDERS:
            assert placeholder not in every, (entry["name"], every)
        assert "{plugin}" not in nowhere and "{tmp}" not in nowhere, (entry["name"], nowhere)
        if "{root}" in entry["command"] or "{wt}" in entry["command"]:
            assert "{root}" in nowhere or "{wt}" in nowhere, (entry["name"], nowhere)
        if "{plugin}" in entry["command"]:
            assert str(helpers.PLUGIN) in nowhere, (entry["name"], nowhere)
        if "{tmp}" in entry["command"]:
            assert str(Path(tempfile.gettempdir()).resolve()) in nowhere, (entry["name"], nowhere)


def test_loader_returns_fresh_dicts():
    """Each call builds new dicts: a caller mutating one never bends
    another's view of the corpus."""
    first = corpus()
    again = corpus()
    assert [entry["name"] for entry in first] == [entry["name"] for entry in again]
    first[0]["command"] = "mutated"
    assert again[0]["command"] != "mutated"


@pytest.fixture(scope="module")
def surveyed(tmp_path_factory):
    """The one test project: a surveyed story with red evidence, built with
    ``rule_projects`` and read by every entry, and one open spike entry bound
    to the corpus runner's agent id, so the spike-runner entries that are no
    opening command run as the runner with an open entry runs (finding
    widen-spike-bounds-r3-C2-1)."""
    p = rule_projects.story_project(tmp_path_factory.mktemp("corpus-project"))
    rule_projects.red(p)
    run_id, key = rs_sup.prepare(p.root, "Corpus spike", agent_type="vsdd-factory:implementer")
    env = rs_sup.marker_for(p.root, agent_id="corpus", cwd=p.root)
    code, reply = rs_sup.spike(
        p.root, "spike", "open", "--run", run_id, "--step", key, "--json", environ=env
    )
    assert code == 0, reply
    return p


def _payload(p, entry):
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(p.worktree if entry["where"] == "worktree" else p.root)
    payload["tool_input"] = {"command": entry["command"]}
    if entry["caller"]:
        payload["agent_type"] = entry["caller"]
        # the openings run as the runner with no entry: no ledger entry is
        # bound to their agent id, so the no-entry branch of the rule's table
        # is measured here (finding widen-spike-bounds-r4-C1-1); every other
        # caller fires as the agent the fixture opened an entry for
        from tests.hooks.test_spike_bounds_corpus import OPENINGS

        payload["agent_id"] = "corpus-unopened" if entry["name"] in OPENINGS else "corpus"
    else:
        payload.pop("agent_id", None)
        payload.pop("agent_type", None)
    return payload


def test_ordinary_commands_run_unblocked(surveyed):
    """Each entry runs once, as its own caller, through the real hook runner
    with the full registry: no block — except an entry a ``[[corpus_block]]``
    names, which must block with exactly that ``<rule>/<code>``: the block
    tags read out of the stderr are the set the tables name, no shorter tag
    and no other rule. A block table naming no entry fails here, so a
    renamed entry drags its table with it."""
    p = surveyed
    entries = corpus(root=str(p.root), wt=str(p.worktree))
    blocks = expected_blocks()
    names = {entry["name"] for entry in entries}
    for block in blocks:
        assert block["name"] in names, (
            f"{block['file']}: {block['rule']}/{block['code']} names no corpus entry"
        )
    for entry in entries:
        named = [block for block in blocks if block["name"] == entry["name"]]
        code, _out, err = helpers.run_hook(_payload(p, entry), "gate", env=base_env(p.root))
        if not named:
            assert code == 0, (entry["name"], err)
        else:
            assert code == 10, (entry["name"], err)
            tags = set(re.findall(r"\[([a-z0-9-]+)/([a-z0-9_]+) b-[0-9a-f]+\]", err))
            expected = {(block["rule"], block["code"]) for block in named}
            assert tags == expected, (entry["name"], sorted(tags), sorted(expected), err)
