"""Package A2b hooks: the walls rows of the two planners and the places the
fourteen methods write (plan ``rewrite/plans/widen/wave-2/agents-architect.md``
section 7, H1 to H4, and the place measurement of the unit's launch note).

Every case runs the real hook runner in process with the whole shipped rule
registry -- the runner's default ``entries`` -- through a story-ready project
(``rule_projects.story_project``), as the agent units' hook tests do. One
kind of case runs on a project with a real ``init`` and no approved spec:
the writes of the specification set, which the ``artifacts`` rule freezes
once the spec decision is approved, and which the architect writes before
it is. Every interpolated path of a command is quoted with ``shlex.quote``
(this environment's temp path may hold a space, K6).

- H1 o1 and o2: the read commands and the three closing commands pass, each
  alone, under the whole registry;
- H1 o3: the architect's writes of the specification set and the
  story-writer's writes of an epic and a story pass, on the fresh project;
- H1 o4 and H2: each ``(enforced)`` bullet of the two agent files is
  exercised by an allow row and a refusal with its exact tag -- the
  tool-only shell (``gate-guard/tool_only``), the write scopes
  (``write-scopes/class_not_granted``), the holdout read and the dispatch
  (``read-walls/class_denied``, ``read-walls/dispatch_denied``);
- H4: every flag the methods name -- in a command span, or a backticked
  ``--`` span of ``## Finish``, riding the Finish's own command -- is an
  option of the real command (``Command.configure``);
- the places: for every file pattern the methods cite, a file written there
  by the method's agent passes the hooks, and ``vsdd validate`` answers
  nothing like ``unknown_artifact_path`` -- the sample paths come from the
  registry through the unit lint's citation table, never typed here.
"""

from __future__ import annotations

import argparse
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.lint.test_agents_architect_files import CITATIONS, rel_for, sample
from tests.unit import _repo
from vsdd.cli import dispatch

ARCH = "vsdd-factory:architect"
SW = "vsdd-factory:story-writer"

BIN_VSDD = helpers.PLUGIN / "bin" / "vsdd"

#: Minimal registrations of the kinds the methods cite: one valid file of
#: the kind, as the ``artifacts`` rule's own write-time check takes it.
CONTENT: dict[str, str] = {
    "architecture-overview": "---\ntitle: Topology\n---\nSingle process: the plugin's own commands.\n",
    "subsystem": "---\nid: SS-01\ntitle: Core\nstatus: active\n---\nThe core.\n",
    "module-map": '[[module]]\nname = "core"\npaths = ["src/**"]\nsubsystem = "SS-01"\ncriticality = "high"\npure = false\n',
    "adr": "---\nid: ADR-001\ntitle: Queue\nstatus: proposed\n---\nOne queue.\n",
    "dependencies": "[[edge]]\nfrom = \"a\"\nto = \"b\"\n",
    "toolchain": ('[commands]\ntest = "pytest"\ntest_report = "junit:report.xml"\n'
                  '\n[paths]\ntests = ["tests/**"]\nmanifests = ["pyproject.toml"]\n'),
    "verification-property": "---\nid: VP-001\ntitle: Balance\nstatus: draft\ncontracts: []\nmethod: manual\n---\nThe balance holds.\n",
    "assessment-service-clones": "---\ntitle: Clones\nkind: service-clones\n---\nNone.\n",
    "assessment-clone": "---\ntitle: Ledger clone\nkind: clone\n---\nFacade.\n",
    "assessment-port": "---\ntitle: Port\nkind: port\n---\nPort notes.\n",
    "assessment-verification": "---\ntitle: Verification\nkind: verification\n---\nPer module.\n",
    "assessment-data-model": "---\ntitle: Data\nkind: data-model\n---\nEntities.\n",
    "project-conventions": "---\ntitle: Conventions\n---\nRules.\n",
    "review-rules": "---\ntitle: Review rules\n---\nRules.\n",
    "asset": "graph TD; A-->B;\n",
    "epic": "---\nid: E-1\ntitle: Epic one\ncycle: c-1\nstatus: open\n---\nThe epic.\n",
    "story": ("---\nid: S-1.01\ntitle: One\nstatus: draft\ncycle: c-1\nkind: feature\n"
              "contracts: []\npriority: P1\ncriticality: low\n---\n"
              "## Acceptance criteria\n### AC-1 (BC-1.1.001)\nIt works.\n"),
}

#: The assessment files' inner key: the citation's file name decides.
_ASSESSMENT_CONTENT = {
    "service-clones.md": "assessment-service-clones",
    "verification.md": "assessment-verification",
    "data-model.md": "assessment-data-model",
}


def _content_for(kind: str, rel: str) -> str:
    if kind == "assessment":
        key = _ASSESSMENT_CONTENT.get(rel.rsplit("/", 1)[-1], "assessment-clone")
        if "port-" in rel:
            key = "assessment-port"
        return CONTENT[key]
    return CONTENT[kind]


def _places() -> list[tuple[str, str, str]]:
    """(rel, agent, content) for every kind the methods cite, the rel built
    from the registry through the lint's citation table, plus the story
    file the story-writer writes. A place under the stories directory is
    the story-writer's; the rest the architect's."""
    picked: dict[str, tuple[str, str]] = {}
    for _, cited, kind in CITATIONS:
        rel = rel_for(kind, sample(cited))
        agent = SW if rel.startswith(".factory/stories/") else ARCH
        picked.setdefault(rel, (agent, _content_for(kind, rel)))
    picked.setdefault(
        ".factory/stories/E-1/S-1.01.md", (SW, CONTENT["story"]))
    return [(rel, agent, content) for rel, (agent, content) in picked.items()]


def _payload(root, agent_type, tool, tool_input) -> dict:
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "sess-agents-architect",
        "agent_id": "agent-a2b",
        "agent_type": agent_type,
        "cwd": str(root),
        "permission_mode": "default",
        "tool_input": tool_input,
    }


def _run(root, agent_type, tool, tool_input):
    return helpers.run_hook(_payload(root, agent_type, tool, tool_input), "gate", env=base_env(root))


def _allowed(root, agent_type, tool, tool_input):
    code, _out, err = _run(root, agent_type, tool, tool_input)
    assert code == 0, (agent_type, tool, err)


def _blocked(root, agent_type, tool, tool_input, tag):
    code, _out, err = _run(root, agent_type, tool, tool_input)
    assert code == 10, (agent_type, tool, err)
    assert tag in err, (tag, err)


@pytest.fixture(scope="module")
def story_root(tmp_path_factory):
    """The story-ready state mount, with ``[paths]`` so source exists."""
    project = rule_projects.story_project(tmp_path_factory.mktemp("agents-architect"))
    return project.root


@pytest.fixture(scope="module")
def fresh_root(tmp_path_factory):
    """A real init, no approved spec: the specification set is not frozen."""
    return _repo.make_project(tmp_path_factory.mktemp("agents-architect-fresh"))


def _vsdd(root: Path, *args: str, tmp: Path):
    path_parts = ["/usr/local/bin", "/usr/bin", "/bin"]
    for tool in (shutil.which("uv"), sys.executable):
        if tool:
            parent = str(Path(tool).parent)
            if parent not in path_parts:
                path_parts.insert(0, parent)
    env = {"PATH": ":".join(path_parts), "HOME": str(tmp)}
    return subprocess.run([str(BIN_VSDD), "-C", str(root), *args],
                          capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)


class TestOrdinaryCalls:
    """H1: the allowed rows of o1 to o4."""

    def test_o1_reads(self, story_root):
        q = shlex.quote(str(story_root))
        for agent in (ARCH, SW):
            for command in (
                f"vsdd -C {q} path S-9.01 --json",
                f"vsdd -C {q} list adr --json",
                f"vsdd -C {q} validate .factory/specs/architecture/overview.md --json",
                f"vsdd -C {q} refs BC-1.01.001 --json",
                f"vsdd -C {q} coverage --json",
                f"vsdd -C {q} config --json",
            ):
                _allowed(story_root, agent, "Bash", {"command": command})

    def test_o2_closings(self, story_root):
        q = shlex.quote(str(story_root))
        _allowed(story_root, ARCH, "Bash",
                 {"command": f"vsdd -C {q} gate spec --only architecture --wait 540 --json"})
        _allowed(story_root, ARCH, "Bash",
                 {"command": f"vsdd -C {q} feature route --run r1 "
                             "--delta-file /tmp/delta-r1.json --wait 540 --json"})
        _allowed(story_root, SW, "Bash",
                 {"command": f"vsdd -C {q} gate plan --story S-1.01 --run r1 --wait 540 --json"})

    def test_o3_the_specification_set_writes(self, fresh_root):
        """The architect writes the specification set before the spec
        decision approves it; the story-writer writes an epic and a story."""
        for rel, agent, content in _places():
            tool_input = {"file_path": str(fresh_root / rel), "content": content}
            _allowed(fresh_root, agent, "Write", tool_input)

    def test_o3_edit_rows(self, fresh_root):
        """o3's Edit rows (WR-agents-architect-5): a file its writer wrote,
        its writer edits; the write scopes judge Edit as a write."""
        overview = fresh_root / ".factory/specs/architecture/overview.md"
        modules = fresh_root / ".factory/specs/architecture/modules.toml"
        story = fresh_root / ".factory/stories/E-1/S-1.01.md"
        epic = fresh_root / ".factory/stories/E-1/epic.md"
        writes = (
            (ARCH, overview, CONTENT["architecture-overview"]),
            (ARCH, modules, CONTENT["module-map"]),
            (SW, story, CONTENT["story"]),
            (SW, epic, CONTENT["epic"]),
        )
        edits = (
            (ARCH, overview, "Single process", "One process"),
            (ARCH, modules, '"core"', '"core2"'),
            (SW, story, "It works.", "It holds."),
            (SW, epic, "The epic.", "The epic, told."),
        )
        for agent, path, content in writes:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            _allowed(fresh_root, agent, "Write",
                     {"file_path": str(path), "content": content})
        for agent, path, old, new in edits:
            _allowed(fresh_root, agent, "Edit",
                     {"file_path": str(path), "old_string": old, "new_string": new})

    def test_o3_the_delta_file_write(self, fresh_root):
        """o3's delta row: the architect's Write of the delta file in the
        temporary directory passes -- the walls' tmp region (D7 keeps /tmp)."""
        _allowed(fresh_root, ARCH, "Write",
                 {"file_path": "/tmp/delta-r1.json", "content": "{}"})

    def test_o4_dispatch_and_reads(self, story_root):
        for agent in (ARCH, SW):
            _allowed(story_root, agent, "Agent",
                     {"subagent_type": "vsdd-factory:spike-runner", "prompt": "go"})
        _allowed(story_root, ARCH, "Read",
                 {"file_path": str(story_root / ".factory/specs/product/contracts/1.01/BC-1.01.001.md")})
        _allowed(story_root, ARCH, "Read",
                 {"file_path": str(story_root / ".factory/specs/architecture/SS-01.md")})
        _allowed(story_root, SW, "Read",
                 {"file_path": str(story_root / ".factory/stories/E-9/S-9.01.md")})


class TestViolations:
    """H2: each refusal by its tag, after its twin that may."""

    def test_b1_the_tool_only_shell(self, story_root):
        q = shlex.quote(str(story_root))
        _allowed(story_root, ARCH, "Bash", {"command": f"vsdd -C {q} path S-9.01 --json"})
        # The b1 twins, both callers (WR-agents-architect-5): `ls` for the
        # architect and the piped `vsdd` for the story-writer too.
        _blocked(story_root, ARCH, "Bash", {"command": "ls ."}, "gate-guard/tool_only")
        _blocked(story_root, SW, "Bash", {"command": "ls ."}, "gate-guard/tool_only")
        _blocked(story_root, SW, "Bash", {"command": f"vsdd -C {q} path S-9.01 | cat"},
                 "gate-guard/tool_only")
        _blocked(story_root, ARCH, "Bash", {"command": f"vsdd -C {q} path S-9.01 | cat"},
                 "gate-guard/tool_only")

    def test_b1_crossed_closings(self, story_root):
        q = shlex.quote(str(story_root))
        _blocked(story_root, ARCH, "Bash",
                 {"command": f"vsdd -C {q} gate plan --story S-1.01 --run r1 --wait 540 --json"},
                 "gate-guard/not_granted")
        _blocked(story_root, SW, "Bash",
                 {"command": f"vsdd -C {q} feature route --run r1 "
                             "--delta-file /tmp/delta-r1.json --wait 540 --json"},
                 "gate-guard/not_granted")

    def test_b2_write_scopes(self, story_root):
        _blocked(story_root, ARCH, "Write",
                 {"file_path": str(story_root / ".factory/stories/E-1/S-1.01.md"),
                  "content": "x"}, "write-scopes/class_not_granted")
        _blocked(story_root, SW, "Write",
                 {"file_path": str(story_root / ".factory/specs/architecture/overview.md"),
                  "content": "x"}, "write-scopes/class_not_granted")
        for agent in (ARCH, SW):
            _blocked(story_root, agent, "Write",
                     {"file_path": str(story_root / "src/a.py"), "content": "x"},
                     "write-scopes/class_not_granted")

    def test_b3_reads_and_dispatch(self, story_root):
        holdout = str(story_root / ".factory/holdout/HS-001.md")
        for agent in (ARCH, SW):
            _blocked(story_root, agent, "Read", {"file_path": holdout}, "read-walls/class_denied")
            _blocked(story_root, agent, "Agent",
                     {"subagent_type": "vsdd-factory:implementer", "prompt": "go"},
                     "read-walls/dispatch_denied")
        _allowed(story_root, ARCH, "Read",
                 {"file_path": str(story_root / ".factory/specs/architecture/SS-01.md")})
        _allowed(story_root, SW, "Agent",
                 {"subagent_type": "vsdd-factory:spike-runner", "prompt": "go"})


class TestEnforcedBulletsBacked:
    """H3: every ``(enforced)`` bullet is exercised by a row of this file.
    The mapping is keyed by each enforced bullet's exact text, to the test
    rows that block its violation or allow its obedience
    (WR-agents-architect-6); a bullet the map does not name is named."""

    #: Each enforced bullet's exact text -> the backing rows, as (test
    #: class, test method) pairs of this file.
    MAPPING = {
        "You write architecture files only (enforced).": [
            (TestViolations, "test_b2_write_scopes"),
            (TestOrdinaryCalls, "test_o3_the_specification_set_writes"),
        ],
        "You write epics and stories only (enforced).": [
            (TestViolations, "test_b2_write_scopes"),
            (TestOrdinaryCalls, "test_o3_the_specification_set_writes"),
        ],
        "Your shell runs single `vsdd` calls only (enforced).": [
            (TestViolations, "test_b1_the_tool_only_shell"),
            (TestOrdinaryCalls, "test_o1_reads"),
        ],
        "An experiment is a spike, not a shell command (enforced).": [
            (TestViolations, "test_b1_the_tool_only_shell"),
            (TestOrdinaryCalls, "test_o4_dispatch_and_reads"),
        ],
        "You cannot read holdout scenarios, and you start no agent but the spike runner (enforced).": [
            (TestViolations, "test_b3_reads_and_dispatch"),
            (TestOrdinaryCalls, "test_o4_dispatch_and_reads"),
        ],
    }

    @classmethod
    def _unbacked(cls, bullets: list[str]) -> list[str]:
        return [b for b in bullets if "(enforced)" in b and b not in cls.MAPPING]

    def _bullets(self, agent: str) -> list[str]:
        text = (helpers.PLUGIN / "agents" / f"{agent}.md").read_text(encoding="utf-8")
        rules = text.split("## Rules", 1)[1].split("## ", 1)[0]
        return [line.strip()[2:] for line in rules.splitlines() if line.strip().startswith("- ")]

    def test_every_enforced_bullet_maps(self):
        for agent in ("architect", "story-writer"):
            enforced = [b for b in self._bullets(agent) if "(enforced)" in b]
            assert enforced, agent
            missing = self._unbacked(enforced)
            assert not missing, (agent, missing)
            for bullet in enforced:
                for cls, test_name in self.MAPPING[bullet]:
                    assert callable(getattr(cls, test_name, None)), (bullet, cls, test_name)

    def test_marking_plain_guidance_enforced_is_named(self):
        """Loudness (the break of H3): rule (d) of the story-writer, marked
        ``(enforced)`` by a scratch copy, is named unbacked by the same
        predicate."""
        text = (helpers.PLUGIN / "agents" / "story-writer.md").read_text(encoding="utf-8")
        marked = text.replace(
            "- Every criterion names one contract in its heading.",
            "- Every criterion names one contract in its heading (enforced).")
        rules = marked.split("## Rules", 1)[1].split("## ", 1)[0]
        bullets = [line.strip()[2:] for line in rules.splitlines() if line.strip().startswith("- ")]
        unbacked = self._unbacked(bullets)
        assert any("Every criterion" in b for b in unbacked), unbacked


class TestClosingFlagsExist:
    """H4: the flags the methods name are options of the real commands. A
    backticked ``--`` span of ``## Finish`` rides the command of the
    Finish's own vsdd/gate span -- the closing instruction names its flags
    outside the command span (WR-agents-architect-2)."""

    def _options(self, key: tuple[str, ...]) -> set[str]:
        """The option strings of one registered command, the dispatcher's
        global flags included, as its parser is assembled."""
        command = dispatch.commands()[key]
        parser = argparse.ArgumentParser()
        parser.add_argument("--json", action="store_true")
        parser.add_argument("--wait")
        if command.configure is not None:
            command.configure(parser)
        return set(parser._option_string_actions)

    def _span_key(self, span: str) -> tuple[str, ...] | None:
        """The longest registered key whose words the span carries, from the
        first command word on (the ``-C`` directory pair is no command
        word)."""
        tokens = span.split()
        if tokens and tokens[0] == "vsdd":
            tokens = tokens[1:]
        best, best_len = None, -1
        for position, token in enumerate(tokens):
            for key in dispatch.commands():
                if (len(key) > best_len
                        and tokens[position:position + len(key)] == list(key)):
                    best, best_len = key, len(key)
        return best

    def _span_flags(self, text: str) -> dict[tuple[str, ...], list[str]]:
        """The --tokens of every vsdd span, by the command the span names,
        plus the backticked ``--`` spans of ``## Finish``, attributed to the
        command of the Finish's vsdd/gate span when the Finish names one."""
        flags: dict[tuple[str, ...], list[str]] = {}
        for span in re.findall(r"`([^`]+)`", text):
            if not re.match(r"(?:vsdd|gate)(?:\s|$)", span):
                continue
            named = [token for token in span.split() if token.startswith("--")]
            if named:
                flags.setdefault(self._span_key(span) or (), []).extend(named)
        finish = text.split("## Finish", 1)[-1].split("\n## ", 1)[0]
        keys = {self._span_key(span) for span in re.findall(r"`([^`]+)`", finish)
                if re.match(r"(?:vsdd|gate)(?:\s|$)", span)}
        keys.discard(None)
        if len(keys) == 1:
            target = keys.pop()
            for span in re.findall(r"`([^`]+)`", finish):
                if span.startswith("--"):
                    flags.setdefault(target, []).append(span.split()[0])
        return flags

    def _flag_problems(self, text: str) -> list[str]:
        """H4 as one predicate: every named flag is an option of the real
        command it rides (the loudness tests pass broken texts through
        this)."""
        problems = []
        commands = dispatch.commands()
        for key, named in self._span_flags(text).items():
            if key not in commands:
                problems.append(f"{key}: no registered command")
                continue
            options = self._options(key)
            problems.extend(f"{key}: {flag} is no option" for flag in named if flag not in options)
        return problems

    def test_the_three_closing_flags(self):
        assert "--only" in self._options(("gate", "spec"))
        assert "--story" in self._options(("gate", "plan"))
        assert "--run" in self._options(("gate", "plan"))
        assert "--run" in self._options(("feature", "route"))
        assert "--delta-file" in self._options(("feature", "route"))

    def test_every_named_flag_is_an_option(self):
        text = (helpers.PLUGIN / "methods" / "delta-analysis.md").read_text(encoding="utf-8")
        flags = self._span_flags(text)
        assert ("feature", "route") in flags, "delta-analysis.md names no feature route flags"
        assert self._flag_problems(text) == []

    def test_a_dropped_delta_file_flag_is_named(self):
        """Loudness (the break of H4): the Finish's own flag span edited on
        the real file, `--delta` where the option is `--delta-file`, is
        named by the predicate."""
        text = (helpers.PLUGIN / "methods" / "delta-analysis.md").read_text(encoding="utf-8")
        assert "`--delta-file <that file>`" in text
        broken = text.replace("`--delta-file <that file>`", "`--delta <that file>`")
        problems = self._flag_problems(broken)
        assert any("--delta" in p for p in problems), problems


class TestPlacesPassHooksAndValidate:
    """The launch note's place measurement: a file the method's agent writes
    at a stated place passes the hooks, and ``vsdd validate`` answers no
    ``unknown_artifact_path`` for it."""

    def test_every_stated_place(self, fresh_root, tmp_path):
        places = _places()
        assert places, "the citation table names no place"
        for rel, agent, content in places:
            _allowed(fresh_root, agent, "Write",
                     {"file_path": str(fresh_root / rel), "content": content})
            target = fresh_root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            proc = _vsdd(fresh_root, "validate", rel, "--json", tmp=tmp_path)
            assert proc.returncode == 0, (rel, proc.stdout + proc.stderr)
            assert "unknown_artifact_path" not in proc.stdout + proc.stderr, rel
