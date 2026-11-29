"""Package A4 lint: the ten widened methods of the builders and their agents.

Held by the plan rewrite/plans/widen/wave-2/agents-builders.md (sections 3
and 7): the frame of the ten under the rows of its section 3.1, the exact
method lists of the three agent files, the sibling rule (## Finish to end of
file equals the sibling's), the common sentences C1 to C5, the write lines
against the wall table, the grants of ``walls.toml``, the configuration keys
through the real launcher, the unplaced id, the Storybook tools, the words
and subcommands, and the measure-nothing rule.

The rows of section 3.1 (gates, data, builder set) stay here until
``lint-close`` takes them into ``test_agent_files``; this module runs the
checker of that file under them (no second frame check), with
``unittest.mock.patch``. The one homes of the shared sentences C1 to C5 and
of ``KEYS`` are here, as constants, and no test reads ``rewrite/spec``.
"""

from __future__ import annotations

import contextlib
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from unittest import mock

from tests.unit import _repo

_LINT = Path(__file__).resolve().parent
if str(_LINT) not in sys.path:
    sys.path.insert(0, str(_LINT))
import test_agent_files as af  # noqa: E402

METHODS = af.PLUGIN / "methods"
AGENTS = af.PLUGIN / "agents"
WALLS = af.PLUGIN / "py" / "vsdd" / "policy" / "walls.toml"
LAUNCH_SH = af.PLUGIN / "py" / "launch.sh"

#: The rows of the plan's section 3.1 -- the unit's exact view of the three
#: agents' method sets, in the order the agent files list them.
SET: dict[str, list[str]] = {
    "test-writer": ["failing-tests", "regression-test", "equivalence-tests", "test-fixes", "ui-tests", "e2e-tests"],
    "implementer": ["tdd", "fix-findings", "port-translation", "ui-implementation", "data-migration", "sdk-generation", "service-clone"],
    "verifier": ["proofs", "fuzzing", "mutation", "security-scan", "performance", "clone-fidelity", "fix-findings"],
}
AGENT_OF: dict[str, str] = {}
for _agent, _methods in SET.items():
    for _method in _methods:
        AGENT_OF.setdefault(_method, _agent)

TEN = ["ui-tests", "e2e-tests", "ui-implementation", "data-migration", "sdk-generation",
       "fuzzing", "mutation", "security-scan", "performance", "clone-fidelity"]
E = TEN + ["proofs"]
SIBLING = {
    "ui-tests": "failing-tests", "e2e-tests": "failing-tests",
    "ui-implementation": "tdd", "data-migration": "tdd", "sdk-generation": "tdd",
    "fuzzing": "proofs", "mutation": "proofs", "security-scan": "proofs",
    "performance": "proofs", "clone-fidelity": "proofs",
}
#: The closing gate of each of the ten (section 3.1), until ``lint-close``.
GATES: dict[str, str] = {m: ("red" if AGENT_OF[m] == "test-writer" else "green") for m in TEN}
#: The data schema of each of the ten; the two tests methods return ``{}``.
DATAS: dict[str, list[str]] = {m: ["implement-data"] for m in TEN if AGENT_OF[m] != "test-writer"}

#: The configuration keys each method names in ``## Inputs`` (section 3.4).
KEYS: dict[str, list[str]] = {
    "ui-tests": ["paths.tests"],
    "e2e-tests": ["commands.run", "paths.tests"],
    "ui-implementation": ["commands.ui_check"],
    "data-migration": ["paths.source"],
    "sdk-generation": ["paths.source"],
    "fuzzing": ["commands.fuzz", "paths.harness"],
    "mutation": ["commands.mutation", "mutation.kill_rate", "paths.harness", "paths.tests"],
    "security-scan": ["commands.scan", "paths.harness"],
    "performance": ["commands.bench", "paths.harness"],
    "clone-fidelity": ["commands.fidelity", "paths.harness"],
}

# C1 to C5, the plan's section 3.3, word for word.
C1 = "A command or glob missing from `factory.toml`: `blocked`, kind `environment`, naming the line to add."
C3 = "An id the tool cannot place means `blocked`, kind `spec_gap`, naming the id."
C3_ANCHOR = "which prints the path alone; run it as the whole command of its own Bash call."
C4 = ("With no Storybook tool, read Storybook's `index.json` instead; with neither, work from the "
      "screens and the components that exist, and say so in `summary`.")
C2_WRITE = {
    "test-writer": "- Write outside `paths.tests`, but for a stub in `paths.source` before the red gate (enforced).",
    "implementer": "- Write outside `paths.source` and `paths.manifests` (enforced).",
    "verifier": "- Write outside `paths.harness` and `paths.tests` (enforced).",
}
#: C5, the measure-nothing bullet, formatted with the method's command key
#: (the plan's 3.3; the keys of WR-agents-builders-2).
C5 = "Run `commands.{key}` yourself: a gate runs it as a job."
C5_KEY = {
    "fuzzing": "fuzz",
    "mutation": "mutation",
    "security-scan": "scan",
    "performance": "bench",
    "clone-fidelity": "fidelity",
}
#: The commands item of each method's sibling (the plan's 3.3: the head of
#: ``## Inputs`` is the sibling's list plus the entry's inputs and ``KEYS``),
#: kept beside the keys so the build, test and lint commands stay named.
COMMAND_ITEM = {
    "ui-tests": "the test file globs and commands",
    "e2e-tests": "the test file globs and commands",
    "ui-implementation": "the commands and path globs",
    "data-migration": "the commands and path globs",
    "sdk-generation": "the commands and path globs",
    "fuzzing": "the harness globs and commands",
    "mutation": "the harness globs and commands",
    "security-scan": "the harness globs and commands",
    "performance": "the harness globs and commands",
    "clone-fidelity": "the harness globs and commands",
}
#: Step 1 of each of the ten, as the plan's section 3.4 gives it (WR-agents-builders-3).
FIRST_STEP = {
    "ui-tests": "Read the story, each `AC-<N>`, its contract, the screens.",
    "e2e-tests": "Read the story, each `AC-<N>`, and its contract.",
    "ui-implementation": "Read the story, the contracts and the conventions; run the suite and see the frozen tests fail. And the screens.",
    "data-migration": "Read the story, the contracts and the conventions; run the suite and see the frozen tests fail.",
    "sdk-generation": "Read the story, the contracts and the conventions; run the suite and see the frozen tests fail. And the description.",
    "fuzzing": "Read the story and each property id; read the clause of the spec each property pins.",
    "mutation": "Read the story and the modules it names.",
    "security-scan": "Read the story and each property id; read the clause of the spec each property pins.",
    "performance": "Read the story and each budget it names.",
    "clone-fidelity": "Read the story, the service's contract, the recording, the fake.",
}


def _method(name: str) -> str:
    return (METHODS / f"{name}.md").read_text(encoding="utf-8")


def _agent(name: str) -> str:
    return (AGENTS / f"{name}.md").read_text(encoding="utf-8")


def _walls() -> dict:
    return tomllib.loads(WALLS.read_text(encoding="utf-8"))


def _under_rows(methods: dict):
    """``af.method_file_problems`` under the rows of section 3.1."""
    with contextlib.ExitStack() as stack:
        stack.enter_context(mock.patch.dict(af.METHOD_GATE, dict(GATES)))
        stack.enter_context(mock.patch.dict(af.METHOD_DATA, dict(DATAS)))
        stack.enter_context(mock.patch.object(af, "BUILDER_METHODS", af.BUILDER_METHODS | set(TEN)))
        stack.enter_context(mock.patch.object(af, "COMMITTING_METHODS", af.COMMITTING_METHODS | set(TEN)))
        return af.method_file_problems(methods)


def _do_not_bullets(text: str) -> list[str]:
    return [ln[2:].strip() for ln in af.section(text, "## Do not").splitlines() if ln.startswith("- ")]


def write_line_problems(name: str, text: str, table: dict) -> list[str]:
    """The write line of one method against the row of ``walls.toml`` (D2, R2)."""
    problems: list[str] = []
    bullets = [b for b in _do_not_bullets(text) if b.startswith("Write outside ")]
    if len(bullets) != 1:
        return [f"methods/{name}.md: one write line expected in ## Do not, found {len(bullets)}"]
    classes = {tok.split(".", 1)[1] for tok in re.findall(r"`(paths\.[a-z_]+)`", bullets[0])}
    if classes != {c.split(".", 1)[1] for c in re.findall(r"`(paths\.[a-z_]+)`", C2_WRITE[AGENT_OF[name]])}:
        problems.append(f"methods/{name}.md: its write line is not the agent's write line of the plan's 3.3")
    row = table.get(f"vsdd-factory:{AGENT_OF[name]}")
    if row is None:
        return problems + [f"vsdd-factory:{AGENT_OF[name]} has no row in walls.toml"]
    granted = {w.split(":", 1)[0] for w in row.get("write", [])}
    outside = classes - granted
    if outside:
        problems.append(
            f"methods/{name}.md writes {sorted(outside)}, outside the write of the agent's row in "
            "walls.toml; extend walls.toml and the need rows together"
        )
    return problems


def grant_problems(table: dict) -> list[str]:
    """W3: every vsdd command the ten name is in a group the agent's row holds."""
    needs: dict[str, set] = {}
    for name in TEN:
        need = needs.setdefault(AGENT_OF[name], set())
        need.add("config")
        need.add("path")
        need.add(f"gate {GATES[name]}")
    problems: list[str] = []
    callers = table.get("callers")
    if callers is None:
        return ["walls.toml has no [callers] table"]
    for agent, need in needs.items():
        row = table.get(f"vsdd-factory:{agent}")
        if row is None:
            problems.append(f"vsdd-factory:{agent} has no row in walls.toml")
            continue
        groups = row.get("vsdd")
        if not groups:
            problems.append(f"vsdd-factory:{agent} holds no vsdd groups in its row")
            continue
        held: set = set()
        for group in groups:
            held |= set(callers.get(group, []))
        missing = sorted(need - held)
        if missing:
            problems.append(f"vsdd-factory:{agent} holds no group granting {', '.join(missing)}")
    return problems


def _config_object(root) -> dict:
    proc = _cli(root, "config", "--json")
    assert proc.returncode == 0, (proc.returncode, proc.stdout, proc.stderr)
    import json

    return json.loads(proc.stdout)


def _cli(root, *args: str) -> subprocess.CompletedProcess:
    import os

    environ = {
        "HOME": str(Path(root).parent),
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "LC_ALL": "C",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
    }
    return subprocess.run(
        ["sh", str(LAUNCH_SH), "cli", *args],
        cwd=str(root),
        env=environ,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=120,
    )


class TestAgentsBuilders:
    def test_frame(self):
        """Each of the ten exists, is within the 60-line budget, and is clean
        under the rows of 3.1; an absent file is named, never skipped."""
        on_disk = {p.stem: p.read_text(encoding="utf-8") for p in METHODS.glob("*.md")}
        missing = [name for name in TEN if name not in on_disk]
        assert missing == [], f"method files absent: {missing}"
        for name in TEN:
            assert len(on_disk[name].splitlines()) <= 60, f"methods/{name}.md is over the 60-line budget"
        problems = _under_rows({name: on_disk[name] for name in TEN})
        assert problems == [], "\n".join(problems)

    def test_frame_bites(self):
        """fuzzing.md with `test_defects` out of backticks is reported under the
        rows of 3.1 and not without them."""
        broken = _method("fuzzing").replace("`test_defects`", "test_defects")
        assert af.method_file_problems({"fuzzing": broken}) == []
        with mock.patch.dict(af.METHOD_DATA, {"fuzzing": ["implement-data"]}):
            problems = af.method_file_problems({"fuzzing": broken})
        assert any("`test_defects`" in p for p in problems), problems

    def test_lists(self):
        """The three agent files list exactly the rows of 3.1, in order."""
        for agent, methods in SET.items():
            listed = af.listed_methods(_agent(agent))
            assert listed == methods, (agent, listed)

    def test_reader(self):
        """``listed_methods`` keeps a name with a digit (seam 2, SA-d)."""
        assert af.listed_methods("## Method\nYour methods: `e2e-tests`, `tdd`.\n") == ["e2e-tests", "tdd"]

    def test_table(self):
        """The shipped table lies within 3.1's rows, and any row the shipped
        tables already hold for one of the ten is 3.1's (WR-agents-builders-6)."""
        for agent, methods in SET.items():
            assert set(af.AGENT_METHODS[agent]) <= set(methods), agent
        for name in TEN:
            if name in af.METHOD_GATE:
                assert af.METHOD_GATE[name] == GATES[name], name
            if name in af.METHOD_DATA:
                assert af.METHOD_DATA[name] == DATAS[name], name
        text = _method("mutation")
        assert "mutation" in af.METHOD_OWNERS and af.ID_FORM["verifier"] == "path"
        assert af.method_file_problems({"mutation": text}) == []

    def test_siblings(self):
        """From ## Finish to the end each file equals its sibling, and holds the
        sibling's common Inputs sentences."""
        for name in TEN:
            text = _method(name)
            at = text.find("## Finish")
            assert at > 0, name
            sibling = _method(SIBLING[name])
            sat = sibling.find("## Finish")
            assert text[at:] == sibling[sat:], f"methods/{name}.md departs from its sibling"
            sibling_tail = af.section(_method(SIBLING[name]), "## Inputs").strip()
            opener = "Run that command " if SIBLING[name] != "proofs" else "run that command "
            tail = sibling_tail[sibling_tail.find(opener):]
            mine = " ".join(af.section(text, "## Inputs").split())
            assert COMMAND_ITEM[name] in mine, f"methods/{name}.md lost the sibling's commands item"
            for sentence in (s.strip() for s in tail.split(". ") if s.strip()):
                assert " ".join(sentence.split()) in mine, f"methods/{name}.md lost: {sentence[:60]}"

    def test_sentences(self):
        """C1 in E; C3 in the ten, after its anchor; C4 in the two; R5's three."""
        for name in E:
            text = _method(name)
            assert C1 in text, name
            steps = af.section(text, "## Steps").rstrip()
            assert steps.endswith(C1), name
        for name in TEN:
            steps = [ln for ln in af.section(_method(name), "## Steps").splitlines() if ln.strip()]
            assert " ".join(steps[0].split()) == f"1. {FIRST_STEP[name]}", name
            inputs = " ".join(af.section(_method(name), "## Inputs").split())
            at = inputs.find(C3_ANCHOR)
            assert at >= 0, name
            assert inputs.find(C3) == at + len(C3_ANCHOR) + 1, name
        for name in ("ui-tests", "ui-implementation"):
            assert C4 in _method(name), name
        assert "Connect to a data store the test run did not start." in _method("data-migration")
        assert "Edit a generated file by hand." in _method("sdk-generation")
        assert "`vsdd env start` is not yours" in _method("e2e-tests")
        # WR-agents-builders-2, part (2): step 2 wires the command to the
        # harness and states that the harness exits non-zero on a mismatch.
        assert "`commands.fidelity` is that harness, and it exits non-zero on a mismatch." in (
            af.section(_method("clone-fidelity"), "## Steps")
        )
        # WR-agents-builders-C1-2: the launcher refuses an unfilled fuzz
        # command ({seconds}, limits.fuzz_seconds), so the file states the hole.
        assert "`commands.fuzz`, which holds `{seconds}`, the time box the runner fills" in (
            af.section(_method("fuzzing"), "## Inputs")
        )

    def test_write_lines(self):
        """One write line a file, of the agent's 3.3 classes, within the row's
        write in walls.toml; a manifests line for the verifier is reported, a
        tests line is not."""
        table = _walls()
        for name in TEN:
            problems = write_line_problems(name, _method(name), table)
            assert problems == [], (name, problems)
        verifier_line = af.section(_method("fuzzing"), "## Do not")
        manifested = _method("fuzzing").replace(verifier_line, "## Do not\n- Write outside `paths.manifests` (enforced).\n")
        assert any("outside the write" in p and "manifests" in p
                   for p in write_line_problems("fuzzing", manifested, table))
        tested = _method("fuzzing").replace(verifier_line, "## Do not\n- Write outside `paths.tests` (enforced).\n")
        assert not any("outside the write" in p for p in write_line_problems("fuzzing", tested, table))

        # WR-agents-builders-4: the guard branches, each reached and asserted.
        stripped = _method("fuzzing").replace(verifier_line, "## Do not\n")
        assert write_line_problems("fuzzing", stripped, table) == [
            "methods/fuzzing.md: one write line expected in ## Do not, found 0"
        ]
        c2 = C2_WRITE["verifier"]
        doubled = _method("fuzzing").replace(c2, c2 + "\n" + c2)
        assert write_line_problems("fuzzing", doubled, table) == [
            "methods/fuzzing.md: one write line expected in ## Do not, found 2"
        ]
        rowless = dict(table)
        del rowless["vsdd-factory:verifier"]
        assert write_line_problems("fuzzing", _method("fuzzing"), rowless) == [
            "vsdd-factory:verifier has no row in walls.toml"
        ]
        assert write_line_problems("fuzzing", tested, table) == [
            "methods/fuzzing.md: its write line is not the agent's write line of the plan's 3.3"
        ]

        # WR-agents-builders-5: C2 first, word for word and in place; C5 second.
        for name in TEN:
            bullets = _do_not_bullets(_method(name))
            assert bullets[0] == C2_WRITE[AGENT_OF[name]][2:], name
        for name, key in C5_KEY.items():
            assert _do_not_bullets(_method(name))[1] == C5.format(key=key), name

    def test_grants(self):
        """W3 over the real table; a copy without story-gate in the verifier's
        row is reported."""
        assert grant_problems(_walls()) == []
        copy = _walls()
        row = dict(copy["vsdd-factory:verifier"])
        row["vsdd"] = [g for g in row["vsdd"] if g != "story-gate"]
        copy["vsdd-factory:verifier"] = row
        problems = grant_problems(copy)
        assert any("gate green" in p for p in problems), problems
        # WR-agents-builders-4: the three guard branches.
        nocallers = _walls()
        del nocallers["callers"]
        assert grant_problems(nocallers) == ["walls.toml has no [callers] table"]
        nogroups = _walls()
        bare = dict(nogroups["vsdd-factory:verifier"])
        del bare["vsdd"]
        nogroups["vsdd-factory:verifier"] = bare
        assert grant_problems(nogroups) == ["vsdd-factory:verifier holds no vsdd groups in its row"]
        norow = _walls()
        del norow["vsdd-factory:verifier"]
        assert grant_problems(norow) == ["vsdd-factory:verifier has no row in walls.toml"]

    def test_config_keys(self, tmp_path):
        """Through ``launch.sh cli``: every paths./commands./mutation. token of E
        resolves under ``config``, none begins ``config.``, each method names its
        KEYS, and a set key is shown by the printed object."""
        root = _repo.make_project(tmp_path)
        obj = _config_object(root)
        cfg = obj["config"]
        tokens: list[str] = []
        for name in E:
            found = re.findall(r"`((?:paths|commands|mutation)\.[a-z0-9_.]+)`", _method(name))
            assert found, name
            tokens.extend(found)
        for token in tokens:
            assert not token.startswith("config."), token
            node = cfg
            for part in token.split("."):
                assert isinstance(node, dict) and part in node, token
                node = node[part]
        for name, keys in KEYS.items():
            inputs = af.section(_method(name), "## Inputs")
            for key in keys:
                assert f"`{key}`" in inputs, (name, key)
        _repo.set_keys(root, "commands", proofs="make proofs")
        again = _config_object(root)
        assert again["config"]["commands"]["proofs"] == "make proofs"

    def test_unplaced(self, tmp_path):
        """Through ``launch.sh cli``: an id ``vsdd path`` cannot place exits
        non-zero and prints a ``vsdd path:`` line."""
        root = _repo.make_project(tmp_path)
        proc = _cli(root, "path", "SCR-404")
        assert proc.returncode != 0, (proc.returncode, proc.stdout)
        assert "vsdd path:" in proc.stdout + proc.stderr, (proc.stdout, proc.stderr)

    def test_storybook(self):
        """W4: every Storybook tool a method names is in its agent's tools line."""
        for name in TEN:
            text = _method(name)
            frontmatter = _agent(AGENT_OF[name]).split("---")[1]
            line = next(ln for ln in frontmatter.splitlines() if ln.startswith("tools:"))
            for tool in re.findall(r"mcp__storybook__([a-z-]+)", text):
                assert f"mcp__storybook__{tool}" in line, (name, tool)

    def test_words(self):
        """No dead word, every named subcommand registered, no toolchain name."""
        paths = {f"methods/{name}.md": _method(name) for name in E}
        assert af.word_problems(paths) == []
        assert af.subcommand_problems(paths) == []
        for word in ("cargo", "npm", "pytest", "semgrep"):
            for path, text in paths.items():
                assert word not in text, (path, word)

    def test_no_measure(self):
        """C5 with the method's own key in the five (WR-agents-builders-2)."""
        for name, key in C5_KEY.items():
            bullets = _do_not_bullets(_method(name))
            assert C5.format(key=key) in bullets, name

