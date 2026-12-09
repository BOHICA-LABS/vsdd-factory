"""The rule model: outcome types, the rule declaration and ``Ctx``
([[topic:rule-model]]).

HD1: the registry row is the rule's one declaration; there is no decorator. An
import crash must become the rule's declared failure, which needs ``kind`` and
``fail`` before the module loads, so the declaration lives as data in
:mod:`vsdd.hooks.registry` and the rule module holds only ``check``.

``Ctx`` is built once per call; the derived fields are computed on first use
and cached. Fields the design does not settle are decided in the step 3 plan
(hook-runner.md 3.2): payload fields, project subclassing, target/where
resolution, story and spike detection, and the row lookup. The one field of
H4 (``new_content``) still raises :class:`ContextUnavailable` until its
package builds; ``classes`` of the second part of H1 is built
(``paths.classes_of``).
"""

from __future__ import annotations

import importlib
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping

from .. import config as _config
from .. import events as _events
from .. import project as _project

__all__ = [
    "Block",
    "Advise",
    "Context",
    "Permit",
    "Rewrite",
    "RuleConfig",
    "RuleEntry",
    "Ctx",
    "ContextUnavailable",
    "EVENT_RULE_BLOCK",
    "EVENT_RULE_ADVISE",
    "EVENT_RULE_WOULD_BLOCK",
    "EVENT_RULE_ERROR",
    "EVENT_RULE_TIMEOUT",
    "EVENT_RUNNER_CALL",
    "EVENT_RUNNER_LATE",
    "EVENT_RUNNER_SLOW",
    "EVENT_REWRITE_DISCARDED",
    "EVENT_CONFIG_INVALID",
    "EVENT_CONFIG_CHANGED",
    "EVENT_POLICY_INVALID",
    "EVENT_LOCK_RELEASED",
    "EVENT_RUNNER_LIVENESS_ERROR",
    "EVENT_AGENT_START",
    "EVENT_AGENT_STOP",
    "EVENT_SESSION_END",
    "EVENT_COMPACTION_START",
    "EVENT_COMPACTION_FLUSH_FAILED",
    "EVENT_WORKFLOW_LAUNCHED",
    "EVENT_WORKFLOW_LAUNCH_UNREAD",
    "MAIN_WALL_KEY",
    "MAIN_WALL_RELAXED_READ",
    "MAIN_WALL_RELAXED_WRITE",
    "DEFAULT_STRENGTH",
    "DEFAULT_SCOPE",
    "SelfCase",
    "relax_class",
]


# --- the event types the runner writes --------------------------------------
#
# One constant each, so the writer's spellings hang from one definition
# (tables/event-types.toml is the machine copy of the table; plan 3.1's note
# on L2-catchup-fix-3).

EVENT_RULE_BLOCK = "rule.block"              # a rule's Block is emitted
EVENT_RULE_ADVISE = "rule.advise"            # a rule's Advise is delivered
EVENT_RULE_WOULD_BLOCK = "rule.would_block"  # a Block relaxed at advise strength
EVENT_RULE_ERROR = "rule.error"              # a rule crashed
EVENT_RULE_TIMEOUT = "rule.timeout"          # a rule ran out of time
EVENT_RUNNER_CALL = "runner.call"            # every call, when DEBUG=1
EVENT_RUNNER_SLOW = "runner.slow"            # a call took over 300 ms
EVENT_RUNNER_LATE = "runner.late"            # a launch that started late (ORCH-161)
EVENT_REWRITE_DISCARDED = "rewrite.discarded"  # a second Rewrite of one call, dropped
EVENT_CONFIG_INVALID = "config.invalid"      # the project configuration is invalid
EVENT_CONFIG_CHANGED = "config.changed"      # a gate-bearing configuration section changed
EVENT_POLICY_INVALID = "policy.invalid"      # a policy table is invalid
EVENT_LOCK_RELEASED = "lock.released"        # a run-lock entry released at session end
EVENT_RUNNER_LIVENESS_ERROR = "runner.liveness_error"  # the lock liveness duty faulted
EVENT_AGENT_START = "agent.start"            # a factory agent or workflow step starts
EVENT_AGENT_STOP = "agent.stop"              # an agent stops; its products were stopped
EVENT_SESSION_END = "session.end"            # a session ended; the log was pruned
EVENT_COMPACTION_START = "compaction.start"  # around a compaction
EVENT_COMPACTION_FLUSH_FAILED = "compaction.flush_failed"  # the flush before a compaction failed
EVENT_WORKFLOW_LAUNCHED = "workflow.launched"  # a Workflow launch was recorded
EVENT_WORKFLOW_LAUNCH_UNREAD = "workflow.launch_unread"  # a launch could not be read or written

#: The main wall ([[topic:rule-model]], decision D6 of the widening): the
#: ``[hooks] main_session_wall`` key of the governing project. ``False``
#: relaxes the wall row's ``relaxed_by`` read and write classes, by the two
#: tuples here — read_deny loses ``holdout``, write gains the ``spec-*``
#: classes — and the relaxation is announced at the session start.
MAIN_WALL_KEY = "hooks.main_session_wall"
#: The key's section and field, derived once: the configuration read of the
#: wall spells them through this split, never beside it.
MAIN_WALL_SECTION, MAIN_WALL_FIELD = MAIN_WALL_KEY.split(".")
MAIN_WALL_RELAXED_READ = ("holdout",)
MAIN_WALL_RELAXED_WRITE = ("spec-product", "spec-arch", "spec-ux")

#: The configuration defaults one spelling each ([[topic:rule-tuning]]): the
#: strength a rule with no configured table runs at, and the scope
#: ``auto-allow`` answers with when none is set. Derived (WR-config-set-F2-1)
#: from ``vsdd.config``'s public pair — the loader reads the same names, and
#: the ``vsdd rules`` table reads these — so a strength or scope changed in
#: the configuration's home changes here too, and no third literal is
#: spelled anywhere. The identity is held by this unit's tests
#: (``test_tx_config_defaults_derived``); the loader's answers are tied in
#: fact by ``test_scope_default_ties_to_loader``.
DEFAULT_STRENGTH = _config.DEFAULT_STRENGTH
DEFAULT_SCOPE = _config.DEFAULT_SCOPE


# --- outcomes -------------------------------------------------------------

@dataclass(frozen=True)
class Block:
    """Stop the action. ``reason`` says what was attempted and why it is not
    allowed; ``fix`` names the correct route; ``looked``, what the rule
    examined to reach the block, lands in the ``rule.block`` event, where
    ``vsdd explain`` reads it (D6)."""

    code: str
    reason: str
    fix: str = ""
    looked: str = ""


@dataclass(frozen=True)
class Advise:
    """Allow, and tell the model something."""

    code: str
    message: str


@dataclass(frozen=True)
class Context:
    """Add context (briefing, compaction instructions); ``system`` becomes the
    platform's ``systemMessage``."""

    text: str
    system: str = ""


@dataclass(frozen=True)
class Permit:
    """``PreToolUse`` only: skip the permission prompt for this call."""

    reason: str


@dataclass(frozen=True)
class Rewrite:
    """Return ``updatedInput`` for the call: the whole replacement input.

    Taken once per call from a rule whose row sets ``rewrites`` (HD10), and
    from the runner itself for a ``vsdd`` Bash call, to add the marker's key
    to the command ([[record:caller-marker]]).
    """

    tool_input: dict
    reason: str


@dataclass(frozen=True)
class RuleConfig:
    """What the project's ``[hooks.rules.<id>]`` table configures. ``strength``
    is ``block``, ``advise`` or ``off``; a locked rule always gets ``block``.
    ``options`` holds the rule's other keys. The default is
    :data:`DEFAULT_STRENGTH`, one spelling (WR-session-rules-C2-1)."""

    strength: str = DEFAULT_STRENGTH
    options: Mapping[str, object] = field(default_factory=dict)


class ContextUnavailable(Exception):
    """A context field whose owning package has not built it (``new_content``
    of H4). Reading it inside a rule is that rule's crash."""


@dataclass(frozen=True)
class RuleEntry:
    """One rule's declaration (HD1). ``on`` maps the rule to (event, tool
    atoms) pairs; an empty atom tuple means every call of the event. ``module``
    defaults to ``vsdd.rules.<id with dashes as underscores>``."""

    id: str
    on: tuple[tuple[str, tuple[str, ...]], ...]
    kind: str  # "gate" | "advisor" | "recorder"
    fail: str  # "closed" | "open"
    locked: bool = False
    spike_exempt: bool = False
    rewrites: bool = False  # may return Rewrite; step-results only
    summary: str = ""
    module: str = ""
    tunable: bool = True  # False is the rule table's "Relax: No" (D2)

    def load(self) -> Callable:
        """Import the rule module and return its ``check``. Called inside the
        rule's own ``try``, so an import crash is that rule's error. The
        module name is :attr:`module_name`, its one spelling
        (WR-session-rules-C2-1)."""
        module = importlib.import_module(self.module_name)
        return module.check

    @property
    def module_name(self) -> str:
        """The module a rule's ``check`` is imported from: ``module`` when the
        row sets it, else ``vsdd.rules.<id with dashes as underscores>``."""
        return self.module or ("vsdd.rules." + self.id.replace("-", "_"))


def relax_class(entry: RuleEntry) -> str:
    """The relaxation class of one row, one spelling for the two readers that
    show it (D6): ``vsdd explain``'s record and ``vsdd rules``' table.
    ``locked`` overrides ``fixed``: a locked rule is locked wherever it is
    declared, and a locked row is not tunable besides."""
    if entry.locked:
        return "locked"
    if not entry.tunable:
        return "fixed"
    return "tunable"


@dataclass(frozen=True)
class SelfCase:
    """One gate's selftest case ([[command:hooks-selftest]], 3.6): the rule's
    id, the code the gate must block with, the payload to send through the
    launcher, and the files the case's project starts with. Strings hold
    ``{root}`` for the case project, replaced before the run. A gate whose
    module defines ``SELFTEST_CASES`` carries its cases there; the fenced
    slice rules' cases live in ``registry.SELFTEST`` as rows of this class."""

    rule: str
    code: str
    payload: dict
    files: Mapping[str, str] = field(default_factory=dict)


# --- the context ----------------------------------------------------------

_FILE_TOOL_FIELDS = (
    ("Read", "file_path"),
    ("Edit", "file_path"),
    ("Write", "file_path"),
    ("MultiEdit", "file_path"),
    ("NotebookEdit", "notebook_path"),
    ("Grep", "path"),
    ("Glob", "path"),
)


class Ctx:
    """Everything one call gives a rule ([[topic:rule-model]] 2.5).

    Direct fields are read straight from the payload (a missing string is
    ``""``); ``mode`` is the launch mode and ``root`` the session project root
    the launcher exports. Derived fields compute on first use.
    """

    def __init__(self, payload: dict, env: Mapping[str, str], mode: str, root: str | None):
        self.raw: dict = payload
        self.mode = mode
        self.root = root
        self.event: str = payload.get("hook_event_name", "") or ""
        self.tool: str = payload.get("tool_name", "") or ""
        tool_input = payload.get("tool_input")
        self.tool_input: dict = dict(tool_input) if isinstance(tool_input, dict) else {}
        self.cwd: str = payload.get("cwd", "") or ""
        self.permission_mode: str = payload.get("permission_mode", "") or ""
        #: the call's environment, as the launcher handed it over.
        self.env: dict = dict(env)
        #: the wall-clock start of the call; ``log`` reports ``ms`` against it.
        self.started = time.monotonic()
        #: one git subprocess per rule (hooks.md 2.4); the loop resets it.
        self._git_used = False
        #: the verdict of the rule ``script-origin`` (decision D36): ``None``
        #: until that rule sets it, and only it; the runner's marker duty
        #: copies it into the caller marker when it is not ``None``.
        self.origin: dict | None = None
        self._cache: dict = {}

    # -- payload fields ----------------------------------------------------

    @property
    def session_id(self) -> str:
        return self.raw.get("session_id", "") or ""

    @property
    def agent_type(self) -> str:
        return self.raw.get("agent_type", "") or ""

    @property
    def agent_id(self) -> str:
        return self.raw.get("agent_id", "") or ""

    @property
    def prompt_command(self) -> str:
        """The typed command of a ``UserPromptExpansion`` call: the payload's
        ``command_name``; ``""`` when absent or no string (plan 3.3)."""
        value = self.raw.get("command_name")
        return value if isinstance(value, str) else ""

    @property
    def prompt_args(self) -> str:
        """The typed command's arguments: the payload's ``command_args``;
        ``""`` when absent or no string (plan 3.3)."""
        value = self.raw.get("command_args")
        return value if isinstance(value, str) else ""

    # -- derived, cached ----------------------------------------------------

    @property
    def target_literal(self) -> Path | None:
        """The absolute path the call names, symlinks unresolved. ``None``
        when the event-tool combination names no file field."""
        cached = self._cache.get("target_literal")
        if cached is _MISSING:
            return None
        if cached is not None:
            return cached
        field_name = None
        for tool, name in _FILE_TOOL_FIELDS:
            if self.tool == tool:
                field_name = name
                break
        value = self.tool_input.get(field_name) if field_name else None
        if not isinstance(value, str) or not value:
            if self.tool in ("Grep", "Glob") and self.cwd:
                # path or cwd: a Grep/Glob with no path names the call's cwd.
                path = Path(os.path.abspath(self.cwd))
                self._cache["target_literal"] = path
                return path
            self._cache["target_literal"] = _MISSING
            return None
        path = Path(value)
        if not path.is_absolute():
            base = self.cwd or os.getcwd()
            path = Path(base) / path
        path = Path(os.path.abspath(path))
        self._cache["target_literal"] = path
        return path

    @property
    def target(self) -> Path | None:
        """``target_literal`` with symlinks resolved."""
        literal = self.target_literal
        if literal is None:
            return None
        return Path(os.path.realpath(literal))

    @property
    def project(self):
        """The governing project: found from ``target``, else ``cwd``, else
        the session root; an outside path falls back to the session's project
        ([[topic:rule-model]]). A :class:`vsdd.project.Project` subclass, so a
        state function that takes a project takes it."""
        return self.project_at(self.target) if self.target is not None else self.project_at(None)

    def project_at(self, path) -> "_HookProject":
        """The governing project for ``path`` (``None`` falls back to ``cwd``,
        then the session root)."""
        key = ("project", str(path) if path is not None else None)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        roots = []
        if path is not None:
            roots.append(path)
        if self.cwd:
            roots.append(Path(self.cwd))
        if self.root:
            roots.append(Path(self.root))
        found = None
        focused = None
        for start in roots:
            found = _project.find_project_root(start, home=_home(self.env))
            if found is not None:
                focused = start
                break
        if found is None and self.root:
            # The launcher guarantees this is an initialised project; detect
            # for the worktree facts, never adopting a home-rooted state.
            found = Path(self.root)
        project = (
            _HookProject.build(
                found,
                self.env,
                classify_at=focused,
                agent_type=self.agent_type,
                agent_id=self.agent_id,
                cwd=self.cwd,
            )
            if found is not None
            else None
        )
        self._cache[key] = project
        return project

    @property
    def command(self):
        """For ``Bash``: the parsed command, the names its own assignments
        give threaded over the finished parse ([[topic:rule-model]];
        ORCH-616)."""
        if self.tool != "Bash":
            return None
        cached = self._cache.get("command")
        if cached is None:
            from . import shell

            cached = shell.parse(str(self.tool_input.get("command", "")), self.cwd or os.getcwd())
            from . import writes  # one import inside the function, as shell's

            cached = writes.thread_names(cached)
            self._cache["command"] = cached
        return cached

    @property
    def where(self) -> str:
        """The call's effective directory: the directory of ``target``, else
        ``cwd``. A ``Bash`` command has one ``where`` per segment. The
        question of the target is an ``os.path`` one, not a pathlib
        predicate: the target may carry a word past the file-name limit,
        which raises on Python 3.11 to 3.13 where ``os.path`` answers
        ``False`` (finding ci-longname-C1-2)."""
        if self.tool == "Bash":
            return self.cwd
        target = self.target
        if target is not None:
            return str(target if os.path.isdir(target) else target.parent)
        return self.cwd

    @property
    def story(self) -> str | None:
        """The story whose branch is checked out in the worktree that contains
        ``where``, if any."""
        return self.story_at(self.where)

    def story_at(self, directory) -> str | None:
        """The story id for one directory (a segment's ``where``). Kept on
        this call's own context, one detection a distinct directory: the
        walls' rules ask it of every judged path, and a literal the read
        reader's threading adds must not pay a fresh walk of the tree each
        time (ORCH-1644, (R2)) — the answer cannot move mid-call, nothing a
        gate call judges changes the tree it is judged in."""
        if not directory:
            return None
        key = ("story_at", str(directory))
        found = self._cache.get(key, _MISSING)
        if found is not _MISSING:
            return found
        detected = _project.detect(directory)
        if detected is None or detected.worktree is None:
            self._cache[key] = None
            return None
        if detected.worktree.kind == "story":
            answer = detected.worktree.id
        else:
            answer = None
        self._cache[key] = answer
        return answer

    @property
    def in_spike(self) -> bool:
        """The caller's row is the spike row, or the worktree that contains
        ``where`` is a spike."""
        if self.row.spike:
            return True
        return self.spike_at(self.where)

    def spike_at(self, directory) -> bool:
        """Whether one directory (a segment's ``where``) sits in a spike.
        Kept on this call's own context beside ``story_at`` (ORCH-1644)."""
        if not directory:
            return False
        key = ("spike_at", str(directory))
        found = self._cache.get(key, _MISSING)
        if found is not _MISSING:
            return found
        detected = _project.detect(directory)
        answer = detected is not None and detected.in_spike
        self._cache[key] = answer
        return answer

    def branch_at(self, directory):
        """The checked-out branch of the worktree that holds ``directory``."""
        if not directory:
            return None
        from . import gitfs

        return gitfs.branch(directory)

    @property
    def row(self):
        """The wall-table row for ``agent_type`` (hooks.md 2.7). When the main
        session's wall is relaxed (``[hooks] main_session_wall = false``), the
        row named ``main`` whose ``relaxed_by`` is :data:`MAIN_WALL_KEY` is
        returned with :data:`MAIN_WALL_RELAXED_READ` dropped from
        ``read_deny`` and :data:`MAIN_WALL_RELAXED_WRITE` added to ``write``;
        no other row changes."""
        cached = self._cache.get("row")
        if cached is None:
            from . import policy

            try:
                cached = self._relaxed_main_wall(policy.tables().row(self.agent_type))
            except Exception as exc:  # a missing table is the reading rule's crash
                cached = _RowFault(exc)
                self._cache["row_fault"] = exc
            self._cache["row"] = cached
        fault = self._cache.get("row_fault")
        if fault is not None:
            raise fault
        return cached

    def _relaxed_main_wall(self, row):
        """The wall-relaxed ``main`` row, when the wall is off (3.5): the one
        relaxation, :func:`_relaxed_row`."""
        return _relaxed_row(row, lambda: self.main_session_wall)

    @property
    def main_session_wall(self) -> bool:
        """``[hooks] main_session_wall`` of the call's governing project;
        ``True`` with no project or an invalid configuration — the wall stands
        unless the project relaxed it (3.5). A fault of the configuration read
        (a missing section, a value ``bool`` rejects, a project walk that
        cannot read the filesystem) stands the wall too: relaxing it is the
        project configuration's own act."""
        try:
            project = self.project
        except (KeyError, TypeError, ValueError, OSError):
            return True
        return _wall_stands(project)

    @property
    def blocked(self) -> bool:
        """A ``Block`` already stands among the call's outcomes; the runner
        keeps it current before each rule (3.5)."""
        return bool(self._cache.get("blocked"))

    def judges(self, rule_id: str) -> bool:
        """Whether the rule ``rule_id`` is judging this call: the rows
        selected for the call hold a row with that id, of kind ``gate`` and
        fail ``closed``, that applies at strength ``block`` (3.5). ``False``
        for any other id and on any exception."""
        try:
            from . import main as _runner

            entry = next(
                (item for item in self._cache.get("selection", ()) if item.id == rule_id),
                None,
            )
            if entry is None:
                return False
            if entry.kind != "gate" or entry.fail != "closed":
                return False
            if not _runner.applies(entry, self):
                return False
            return _runner.rule_config(entry, self).strength == "block"
        except Exception:
            return False

    @property
    def classes(self) -> tuple[str, ...]:
        """The path classes that contain ``target`` (hook-runner-b 3.1);
        ``()`` when the call names no file. Class matching tests both forms
        (rule-model 2.5), so the literal goes to ``paths.classes_of``, which
        returns the union of the literal and the resolved form's classes. A
        policy table that does not load raises
        :class:`~vsdd.hooks.policy.PolicyInvalid`: the reading rule's
        crash."""
        literal = self.target_literal
        if literal is None:
            return ()
        return self.classes_of(literal)

    def classes_of(self, path, where=None) -> tuple[str, ...]:
        """The path classes of any path, the same function as
        ``paths.classes_of``; ``where`` defaults to the payload ``cwd`` for
        the computed ``own-worktree`` class. The answer is memoised on this
        call's own context — the class question asks the same things of every
        path of one call (the project, the configuration and the policy
        tables), and one question a distinct path per call is what the read
        reader's threaded words need it to cost (ORCH-1644, sentence B): the
        memo lives on this ``Ctx`` and nowhere else, so a second hook call in
        the same process answers by its own configuration. The shipped class
        table itself is parsed once for the call and handed down
        (:meth:`_class_table`, ORCH-1644 (T1)), so a word of many distinct
        paths costs the call one parse of the table, not one a path."""
        key = ("classes_of", str(path), str(where or self.cwd))
        store = self._cache
        cached = store.get(key)
        if cached is not None:
            return cached
        from . import paths

        answer = paths.classes_of(path, self.project, where=where or self.cwd,
                                  plugin_root=self.env.get("CLAUDE_PLUGIN_ROOT", ""),
                                  classes=self._class_table())
        store[key] = answer
        return answer

    def _class_table(self) -> dict | None:
        """The shipped class table, parsed once for this hook call and kept
        on the call's own context (ORCH-1644, (T1)); ``None`` with no
        project, which the class question answers without the table. A fault
        of the load is ``PolicyInvalid``, worded as
        :func:`vsdd.hooks.paths._product_classes` words the fault of the
        table ``path_class`` loads itself. The table lives on this ``Ctx``
        and nowhere else: a second hook call in the same process parses its
        own — no module, class or function holds a store between calls."""
        if self.project is None:
            return None
        key = ("classes_table",)
        table = self._cache.get(key)
        if table is None:
            from ..policy import load as _load_table
            from .policy import PolicyInvalid

            try:
                table = _load_table("classes")
            except (OSError, ValueError) as exc:  # FileNotFoundError, TOMLDecodeError
                raise PolicyInvalid(f"the class table does not load: {exc}") from exc
            self._cache[key] = table
        return table

    @property
    def new_content(self) -> str:
        """The content a Write/Edit/MultiEdit would leave (plan 3.4, H4's
        promise): ``vsdd.hooks.edits`` computes it from the tool, the tool
        input and the target, once a call — a cached exception is raised again
        at each read. Only a ``ModuleNotFoundError`` naming
        ``vsdd.hooks.edits`` becomes :class:`ContextUnavailable`; any other
        fault (``edits`` raising, a module without ``result``) leaves the
        property: the reading rule's crash."""
        key = "new_content"
        if key in self._cache:
            cached = self._cache[key]
            if isinstance(cached, Exception):
                raise cached
            return cached
        try:
            try:
                from . import edits  # inside itself: H4's module, built beside the rules
            except ModuleNotFoundError as exc:
                if exc.name == "vsdd.hooks.edits":
                    raise ContextUnavailable(_NEW_CONTENT_ABSENT) from exc
                raise
            except ImportError as exc:
                # The from-import of a missing submodule: CPython converts the
                # ModuleNotFoundError of the from-list into this ImportError,
                # naming the package.
                if exc.name == "vsdd.hooks" and "cannot import name 'edits'" in str(exc):
                    raise ContextUnavailable(_NEW_CONTENT_ABSENT) from exc
                raise
            value = edits.result(self.tool, self.tool_input, self.target)
        except Exception as exc:
            self._cache[key] = exc
            raise
        self._cache[key] = value
        return value

    # -- services ------------------------------------------------------------

    def log(self, type_: str, severity: str = "info", **fields) -> bool:
        """Add one event to the session project's log: ``agent_type``,
        ``agent_id``, ``event``, ``tool`` and ``ms`` added here. Every field
        passes through the secret-value mask of the call before the log's own
        redactor and its command cut see it (plan 3.6, rules-secrets D4).
        Write errors are swallowed — the decision is never changed by a log
        fault. A field the caller names wins over the automatic one."""
        automatic = {
            "agent_type": self.agent_type,
            "agent_id": self.agent_id,
            "event": self.event,
            "tool": self.tool,
            "ms": int((time.monotonic() - self.started) * 1000),
        }
        automatic.update(fields)
        # The mask never fails open (WR-hook-core-2): a fault while it is
        # computed still leaves the log with no raw field of the call — the
        # wholesale mask walks every leaf of every field, nested values
        # included, not only the fields that are themselves strings.
        try:
            secrets = _events.secret_values(self.env)
        except Exception:
            secrets = None  # the mask could not be computed: mask wholesale
        if secrets is None:
            automatic = {key: _events.mask_all(value) for key, value in automatic.items()}
        elif secrets:
            automatic = {
                key: _events.redact_values(value, secrets) for key, value in automatic.items()
            }
        try:
            log = self._event_log()
            if log is None:
                return False
            return log.log(type_, severity, **automatic)
        except Exception:
            return False  # the event log cannot take a call down with it

    def _event_log(self):
        if self.root is None:
            return None
        key = "event_log"
        cached = self._cache.get(key)
        if cached is None:
            # One home (WR-hook-core-9): the answer comes from
            # events.events_dir_of over the call's environment, never a
            # second read of os.environ beside it.
            directory = _events.events_dir_of(self.env, self.root)
            if directory is None:
                return None
            session = self.session_id or "unknown"
            cached = _events.EventLog(directory, session)
            self._cache[key] = cached
        return cached

    def git_budget_reset(self) -> None:
        """Reset the one-git-subprocess budget; the loop does it per rule."""
        self._git_used = False

    def git_budget_mark_used(self) -> None:
        """Record that this rule has spent its one git subprocess."""
        self._git_used = True

    @property
    def git_budget_used(self) -> bool:
        return self._git_used


_NEW_CONTENT_ABSENT = (
    "ctx.new_content is built by H4 (hooks/edits.py); until then a rule that "
    "reads it is quarantinable"
)

_MISSING = object()


class _RowFault:
    """A wall row that could not be loaded; re-raised on read."""

    def __init__(self, exc: Exception):
        self.exc = exc


def _home(env: Mapping[str, str]) -> str | None:
    home = env.get("HOME")
    return home or None


def _wall_stands(project) -> bool:
    """``[hooks] main_session_wall`` of one project: ``True`` with no project,
    an invalid configuration or a fault of the read (3.5) — the one reading,
    for :attr:`Ctx.main_session_wall` and the carrier of the walled
    worktrees."""
    try:
        if project is None:
            return True
        if project.config_error is not None:
            return True
        return bool(project.config.get(MAIN_WALL_SECTION, MAIN_WALL_FIELD))
    except (KeyError, TypeError, ValueError, OSError):
        return True


def _relaxed_row(row, wall):
    """The wall-relaxed ``main`` row, when the wall is off (3.5). A row with
    another name or another ``relaxed_by`` is never relaxed, and ``wall`` —
    a function, called only for the main row — is not read for it."""
    if row.name != "main":
        return row
    if row.data.get("relaxed_by") != MAIN_WALL_KEY:
        return row
    if wall():
        return row
    data = dict(row.data)
    data["read_deny"] = [
        name for name in data.get("read_deny", ()) if name not in MAIN_WALL_RELAXED_READ
    ]
    data["write"] = list(data.get("write", ())) + list(MAIN_WALL_RELAXED_WRITE)
    from .policy import PolicyRow

    return PolicyRow(row.name, data, row.spike)


class _HookProject(_project.Project):
    """The governing project a rule sees: the state design's ``Project`` plus
    what rules read — the hooks directory, the project configuration with its
    fault record, and the policy tables (plan 3.2) — and, from this unit, the
    spike runner's own worktrees (plan 3.5)."""

    @classmethod
    def build(
        cls,
        root,
        env: Mapping[str, str],
        classify_at=None,
        agent_type: str = "",
        agent_id: str = "",
        cwd: str = "",
    ) -> "_HookProject | None":
        base = _project.find_project_root(root, home=_home(env))
        if base is None:
            return None
        focus = classify_at if classify_at is not None else root
        worktree = _project.containing_worktree(focus, root=base)
        detected = _project.detect(focus)
        branch = detected.branch if detected is not None else None
        if detected is not None and detected.worktree is not None and worktree is None:
            # A story or spike recognised from its branch outside .worktrees.
            worktree = detected.worktree
        return cls(
            root=base,
            state_dir=base / _project.FACTORY_DIR,
            worktree=worktree,
            branch=branch,
            env=dict(env),
            agent_type=agent_type,
            agent_id=agent_id,
            cwd=cwd,
        )

    def __init__(
        self,
        root: Path,
        state_dir: Path,
        worktree,
        branch,
        env: dict,
        agent_type: str = "",
        agent_id: str = "",
        cwd: str = "",
    ):
        super().__init__(root=root, state_dir=state_dir, worktree=worktree, branch=branch)
        object.__setattr__(self, "_env", env)
        object.__setattr__(self, "_agent_type", agent_type or "")
        object.__setattr__(self, "_agent_id", agent_id or "")
        object.__setattr__(self, "_cwd", cwd or "")
        object.__setattr__(self, "_cache", {})
        object.__setattr__(self, "_config_loaded", False)

    # -- the spike runner's ledger worktree (plan 3.5) ------------------------

    @property
    def own_worktrees(self) -> tuple[Path, ...] | None:
        """The worktrees this caller's wall row confines it to (promise P15
        to ``spike-bounds``): ``None`` for every row that is not the spike
        row; for the spike row ``()``, or the one resolved worktree of the
        runner's open ledger entry. Computed once a call for each project."""
        key = "own_worktrees"
        if key in self._cache:
            return self._cache[key]
        value = self._compute_own_worktrees()
        self._cache[key] = value
        return value

    def _compute_own_worktrees(self):
        from . import policy

        try:
            # The row through policy.tables(), never Ctx.row: that reads
            # Ctx.project for the main row — a recursion (session-rules 3.5).
            row = policy.tables().row(self._agent_type)
        except Exception:
            return None  # a fault of the row
        if not row.spike:
            return None
        agent_id = self._agent_id
        if not agent_id:
            return ()
        from ..state.store import StoreCorrupt

        try:
            import vsdd.state  # inside: the facade builds its name table once

            spike_entry = getattr(vsdd.state, "spike_entry", None)
            if spike_entry is None:
                return ()
            entry = spike_entry(self, agent_id, self._cwd)
        except StoreCorrupt:
            return ()
        if (
            isinstance(entry, dict)
            and entry.get("agent") == agent_id
            and entry.get("verdict") == ""
            and isinstance(entry.get("worktree"), str)
            and entry["worktree"]
        ):
            return (Path(os.path.realpath(Path(self.root) / entry["worktree"])),)
        return ()

    # -- the kept worktrees of walled spikes (amendment of spike-walled) ------

    @property
    def walled_worktrees(self):
        """The kept worktrees of walled spikes this caller is walled out of,
        as (resolved root, ledger id) pairs: ``()`` for a caller whose wall
        row does not deny ``holdout``; the spike row's caller keeps the
        worktree of an entry that names its agent id. ``None`` when the
        walled place of the ledger cannot be read. Computed once a call for
        each project."""
        key = "walled_worktrees"
        if key in self._cache:
            return self._cache[key]
        value = self._compute_walled_worktrees()
        self._cache[key] = value
        return value

    def _compute_walled_worktrees(self):
        from . import policy
        from ..state import spikes
        from ..state.store import StoreCorrupt

        try:
            # as own_worktrees reads it, and wall-relaxed as Ctx.row is
            row = _relaxed_row(policy.tables().row(self._agent_type), lambda: _wall_stands(self))
        except Exception:
            return ()  # a fault of the row is the reading rule's crash
        if "holdout" not in (row.get("read_deny") or ()):
            return ()
        runner = self._agent_id if row.spike else ""
        try:
            roots = spikes.walled_worktrees(self)
        except StoreCorrupt:
            return None
        return tuple(
            (path, ident) for path, ident, agents in roots
            if not (runner and runner in agents)
        )

    # -- cached extras -------------------------------------------------------

    @property
    def hooks_dir(self) -> Path:
        """``<state>/local/hooks`` — the runner's own store: caller markers,
        spike admissions."""
        return self.state_dir / "local" / "hooks"

    @property
    def config(self) -> "_config.Config":
        """The project configuration; the defaults when it does not parse, so
        a broken file relaxes nothing and ``config_error`` says why."""
        self._load_config_once()
        return self._cache["config"]

    @property
    def config_error(self) -> Exception | None:
        """Why :attr:`config` fell back to the defaults, when it did."""
        self._load_config_once()
        return self._cache["config_error"]

    def _load_config_once(self) -> None:
        cache = self._cache
        if cache.get("_config_loaded"):
            return
        path = self.state_dir / _project.CONFIG_NAME
        error = None
        try:
            loaded = _config.load(path)
        except _config.ConfigError as exc:
            loaded = _config.loads("schema = 1\n")
            error = exc
        except (OSError, UnicodeDecodeError) as exc:
            # A file the reader cannot decode is an unreadable file, never a
            # runner crash: the invalid-configuration notice says it.
            loaded = _config.loads("schema = 1\n")
            error = _config.ConfigError(f"cannot read {path}: {exc}")
        cache["config"] = loaded
        cache["config_error"] = error
        cache["_config_loaded"] = True

    @property
    def policy(self):
        """The shipped policy tables; raises :class:`policy.PolicyInvalid`
        when one is missing or invalid."""
        from . import policy

        return policy.tables()

    def rule_config(self, rule_id: str) -> RuleConfig:
        """The ``[hooks.rules.<id>]`` table of one rule: its strength and the
        remaining keys. A locked rule always gets ``block``. A rule whose own
        table is faulty resets to its defaults (SL1-47); any other key fault
        already reset the whole configuration in :mod:`vsdd.config`. Every
        default reads :data:`DEFAULT_STRENGTH`, on the no-table path too
        (WR-hook-core-4)."""
        try:
            table = self.config.get("hooks", "rules")
        except (KeyError, TypeError):
            table = None
        entry = table.get(rule_id) if isinstance(table, dict) else None
        if not isinstance(entry, dict):
            return RuleConfig(DEFAULT_STRENGTH)
        options = {key: value for key, value in entry.items() if key != "strength"}
        strength = entry.get("strength", DEFAULT_STRENGTH)
        if strength not in ("block", "advise", "off"):
            return RuleConfig(DEFAULT_STRENGTH, options=options)
        return RuleConfig(strength=strength, options=options)
