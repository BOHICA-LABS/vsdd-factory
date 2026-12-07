"""Shared machinery for the runner's tests (plan 3.7).

The hook runner's tests do not need the state design's fixture factories: a
hook needs ``factory.toml`` and nothing else, so :func:`make_project` writes
only that. A test that needs real state starts from
``tests.unit._repo.make_project`` (S1's), which runs the real ``init``.

:func:`launch_copy` copies the plugin's ``py/`` tree, injects fixture rule
entries at the ``# <<< rules`` anchor of the copied registry, and returns the
copied launcher, so the launcher tests run the real shell under sh, bash and
dash with the real uv.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from vsdd.hooks import main as hook_main
from vsdd.hooks.model import RuleEntry

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
PAYLOADS = Path(__file__).resolve().parent / "payloads"

PROBE_TABLE = Path(__file__).resolve().parent / "fixture_cases" / "probe.toml"


def make_project(tmp: Path, *, story: str | None = None, branch: str | None = None) -> Path:
    """One factory project: ``factory.toml`` and, when asked, a story or spike
    worktree (a name starting ``spike-``) whose ``.git`` is a linked-worktree
    pointer with the branch checked out — file-backed, so ``vsdd.project``
    classifies it without a process."""
    root = Path(tmp) / "factory-project"
    (root / ".factory").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    if story is not None:
        if branch is None:
            if story.startswith("spike-"):
                branch = f"spike/{story[len('spike-'):]}"
            else:
                branch = f"story/{story}"
        _linked_worktree(root, story, branch)
    return root


def _linked_worktree(root: Path, name: str, branch: str) -> None:
    """A minimal linked worktree: ``HEAD`` through a ``gitdir`` pointer file.

    The worktree is one git itself would make: ``HEAD`` carries the branch
    under ``refs/heads/``, the form git writes and the only one the product's
    branch reader answers (ORCH-705), and the git directory carries git's
    ``commondir`` pointer to the shared store — without it git refuses the
    world at all, and every by-branch reading the helper's worlds feed ran
    against a worktree without a branch.
    """
    worktree = root / ".worktrees" / name
    worktree.mkdir(parents=True, exist_ok=True)
    git_dir = root / ".git" / "worktrees" / name
    git_dir.mkdir(parents=True, exist_ok=True)
    (worktree / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    (git_dir / "gitdir").write_text(f"{worktree / '.git'}\n", encoding="utf-8")
    (git_dir / "commondir").write_text("../..\n", encoding="utf-8")
    head = f"ref: refs/heads/{branch}\n" if branch else "0" * 40 + "\n"
    (git_dir / "HEAD").write_text(head, encoding="utf-8")


def payload(name: str, **changes) -> dict:
    """One recorded payload, with dotted ``changes`` applied
    (``set = {"agent_type" = ...}`` in the case tables). The name is relative
    to ``payloads/``, with or without ``.json``."""
    if not name.endswith(".json"):
        name += ".json"
    text = (PAYLOADS / name).read_text(encoding="utf-8")
    value = json.loads(text)
    for dotted, replacement in changes.items():
        target = value
        parts = dotted.split(".")
        for part in parts[:-1]:
            target = target[part]
        target[parts[-1]] = replacement
    return value


def run_hook(payload_value, mode: str, *, entries=None, env: dict | None = None,
             env_only: bool = False, stdout=None, stderr=None) -> tuple[int, str, str]:
    """One hook call in process; returns (code, stdout, stderr). With
    ``env_only`` the call sees only ``env`` (and the bytecode switch), never
    the ambient environment — WR-auto-allow-F1-2, for a launcher test that
    must not inherit a variable the test does not name."""
    import io

    out, err = io.StringIO(), io.StringIO()
    if env_only:
        environment = dict(env or {})
        environment.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    else:
        environment = os.environ.copy()
        environment["PYTHONDONTWRITEBYTECODE"] = "1"  # no bytecode anywhere: the call is in process
        if env:
            environment.update(env)
    text = payload_value if isinstance(payload_value, str) else json.dumps(payload_value)
    code = hook_main.run(mode, text, environment, entries=entries, stdout=stdout or out, stderr=stderr or err)
    return code, (stdout or out).getvalue(), (stderr or err).getvalue()


def launch_copy(tmp: Path, rules: list[tuple[dict, str]] | None = None) -> tuple[Path, Path]:
    """Copy the plugin's ``py/`` tree into ``tmp/plugin`` and inject rule rows.

    ``rules`` pairs a row dictionary (the ``RuleEntry`` fields, with ``module``
    defaulting to ``vsdd.rules.<id>``) with that rule module's source; the
    module is written under the copy's ``vsdd/rules/`` and the row lands at
    the ``# <<< rules`` anchor of the copied registry. Returns (launch.sh,
    plugin root).
    """
    plugin = Path(tmp) / "plugin"
    shutil.copytree(PLUGIN / "py", plugin / "py")
    # The runner reads the shipped schemas beside the py tree (the event
    # schema is loaded at import), so the copy carries them too.
    shutil.copytree(PLUGIN / "schemas", plugin / "schemas")
    registry_copy = plugin / "py" / "vsdd" / "hooks" / "registry.py"
    text = registry_copy.read_text(encoding="utf-8")
    anchor = "# <<< rules"
    rows = []
    for row, source in rules or []:
        module_name = row.get("module", "vsdd.rules." + row["id"].replace("-", "_"))
        if source is not None:
            leaf = module_name.rsplit(".", 1)[-1]
            (plugin / "py" / "vsdd" / "rules" / f"{leaf}.py").write_text(source, encoding="utf-8")
        # The row lands whole, module key included: an injected row may point
        # at a module whose name the id does not imply.
        entry = ", ".join(f"{key}={value!r}" for key, value in row.items())
        rows.append(f"    RuleEntry({entry}),")
    inserted = text.replace(anchor, "\n".join(rows) + ("\n    " if rows else "") + anchor, 1)
    registry_copy.write_text(inserted, encoding="utf-8")
    launch = plugin / "py" / "launch.sh"
    launch.chmod(0o755)
    return launch, plugin


def launch(interpreter: str, launch_sh: Path, argv: list[str], cwd: Path, *,
           stdin_text: str = "", env: dict | None = None,
           project: Path | None = None, env_only: bool = False) -> subprocess.CompletedProcess:
    """Run one launcher under one interpreter, real uv included.

    ``CLAUDE_PROJECT_DIR`` is set to ``project or cwd``, ``VSDD_EVENTS_DIR``
    defaults to that project's events directory, and ``XDG_CACHE_HOME`` to
    that project's cache (ORCH-19), so a test's notion of the project is the
    launcher child's (S4B-rules-3); a key given in ``env`` wins over all
    three. With ``env_only`` the child inherits nothing from the ambient
    environment (WR-auto-allow-F1-2): it starts from ``env`` alone, plus the
    three keys above and the bytecode switch."""
    where = Path(project) if project is not None else Path(cwd)
    if env_only:
        environment = dict(env or {})
        environment.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    else:
        environment = os.environ.copy()
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
    # The keys this helper sets lose to a key given in `env`: the default
    # mode merges `env` afterwards (WR-hook-core-12), and the env_only mode,
    # which started from `env`, defaults them (widen-lint-r3-C1-1).
    if env_only:
        environment.setdefault("CLAUDE_PROJECT_DIR", str(where))
    else:
        environment["CLAUDE_PROJECT_DIR"] = str(where)
    environment.setdefault("VSDD_EVENTS_DIR", str(where / ".factory" / "local" / "events"))
    # ORCH-19: the launcher writes its bytecode under the cache folder the
    # environment names, in a tree that mirrors each source path. A test's
    # launcher copy sits under the test's own temporary folder, so its cache
    # goes there too and the person's real cache is untouched. The assignment
    # beats an inherited value (WR-lint-2); with `env_only` a key given in
    # ``env`` keeps its place, and where none is given the key is set
    # nonetheless: no child of this helper writes into the person's cache.
    cache = str(where / ".factory" / "local" / "cache")
    if env_only:
        environment.setdefault("XDG_CACHE_HOME", cache)
    else:
        environment["XDG_CACHE_HOME"] = cache
    if not env_only and env:
        environment.update(env)
    return subprocess.run(
        [interpreter, str(launch_sh), *argv],
        cwd=Path(cwd),
        input=stdin_text,
        capture_output=True,
        text=True,
        env=environment,
        timeout=120,
    )


def rule_module(name: str, check) -> object:
    """A throw-away rule module registered in ``sys.modules`` as
    ``vsdd.rules.<name>`` and returned, so a fixture rule needs no file.
    ``check`` is the callable the module exposes as ``check``, or its source,
    compiled into the module (a source text also feeds ``launch_copy``)."""
    import types

    full = f"vsdd.rules.{name}"
    module = types.ModuleType(full)
    module.__dict__["__name__"] = full
    if isinstance(check, str):
        compile(check, f"{name}.py", "exec")
        exec(compile(check, f"{name}.py", "exec"), module.__dict__)
    else:
        module.check = check
    sys.modules[full] = module
    return module


def entries_for(*rules: tuple[str, str, dict]) -> tuple[RuleEntry, ...]:
    """Helper for tests: (id, module suffix, overrides) to a RuleEntry tuple."""
    built = []
    for identifier, module, overrides in rules:
        fields = dict(
            id=identifier,
            on=(("PreToolUse", ("Bash",)),),
            kind="gate",
            fail="closed",
            module=module,
        )
        fields.update(overrides)
        built.append(RuleEntry(**fields))
    return tuple(built)


def root_markers(root: Path) -> list[Path]:
    return sorted((root / ".factory" / "local" / "hooks" / "calls").glob("*.json"))
