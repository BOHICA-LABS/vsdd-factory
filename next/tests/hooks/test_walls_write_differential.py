"""The differential check of plan 5.4: a second checker written from the
seven checks' sentences of rules/write-scopes.md, run against the rule for
every row of the wall table and a path of every class and region, existing
and not, in a story and not — by file tool and by readable ``Bash`` write.
The two agree on the code — allow for ``None`` — or the disagreement is the
failure. The path measurement is ``paths.forms_of``; the decisions are read
afresh here."""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

import pytest
from vsdd.hooks import paths, registry
from vsdd.hooks.model import Ctx, RuleConfig
from vsdd.hooks.policy import tables
from vsdd.state import mount

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env

ROW = next(entry for entry in registry.RULES if entry.id == "write-scopes")
CONFIG_PROBE = "/opt/vsdd-walls-write-config-probe"
OUTSIDE = "/opt/vsdd-walls-write-probe"

PRODUCT = ("tests", "harness", "ci", "repo-config", "manifests", "docs", "source")

#: The computed classes: the two region grants and the regions (the closing
#: comment of classes.toml), plus the product-tree sentinel.
COMPUTED = ("project", "own-worktree", "tmp", "outside", "unclassified")


def _rows():
    for name, row in tables().walls.items():
        if isinstance(row, dict) and name not in ("callers", "reveals"):
            yield name, row


def _grants(row_data):
    """The row's write list, read as raw strings, split into their parts:
    (class, create, method)."""
    found = []
    for text in row_data.get("write", []):
        if not isinstance(text, str):
            continue
        base, _, method = text.partition("@")
        cls, _, suffix = base.partition(":")
        found.append((cls, suffix == "create", method if "@" in text else ""))
    return found


def _covering(row_data, classes):
    """The grants naming one of the classes, as (class, suffix, method)."""
    found = []
    for text in row_data.get("write", []):
        if not isinstance(text, str):
            continue
        base, _, method = text.partition("@")
        cls, _, suffix = base.partition(":")
        if cls in classes:
            found.append((cls, suffix, method))
    return found


def _mode(cls):
    if cls in COMPUTED:
        return "tools"
    spec = tables().classes.get(cls)
    return spec.get("write", "tools") if isinstance(spec, dict) else "tools"


def _slug(text: str) -> str:
    """The slug Claude Code derives from a session directory (probe 8)."""
    return re.sub(r"[^A-Za-z0-9]", "-", text)


def _platform(p, config_dir, slugs, folders=()):
    """D11 and probe round 8, from the sentences: both spellings under
    Claude Code's own memory folder — the memory folder of the payload's
    transcript directory, or of a derived slug — or under the plans
    folder."""

    def under(base):
        try:
            rest = Path(p).relative_to(Path(base)).parts
        except ValueError:
            return False
        return (
            len(rest) >= 3 and rest[0] == "projects" and rest[1] in slugs and rest[2] == "memory"
        ) or (len(rest) >= 2 and rest[0] == "plans")

    def under_folder(folder):
        head = Path(folder).parts + ("memory",)
        return len(Path(p).parts) >= len(head) and Path(p).parts[: len(head)] == head

    return under(config_dir) or under(os.path.realpath(config_dir)) or any(
        under_folder(folder) for folder in folders
    )


def _device(p):
    if p is None:
        return False
    text = str(p)
    return text == "/dev" or text.startswith("/dev/")


#: The process-relative device names, decided before the forms exist (the
#: mirror of _process_device_path; WR-walls-write-C2-1).
_PROCESS_DEVICE = re.compile(r"^/dev(?:/fd/[0-9]+|/std(?:in|out|err))$")


def _transcript_folders(payload):
    """The payload's transcript directory, in both spellings — the memory
    folder the platform itself names (WR-walls-write-C1-3)."""
    raw = payload.get("transcript_path")
    if not isinstance(raw, str) or not raw or not os.path.isabs(raw):
        return ()
    folder = Path(raw).parent
    return (folder, Path(os.path.realpath(folder)))


def _checker(row_name, row_data, path_str, project, env, bash=False, target=None):
    """The seven checks, in the plan's 3.2 order, for one target: the code,
    or ``None``."""
    for form in paths.forms_of(path_str, project, where=env["cwd"], plugin_root=""):
        code = _one_form(row_name, row_data, form, project, env, bash, target)
        if code is not None:
            return code
    return None


def _one_form(row_name, row_data, form, project, env, bash=False, target=None):
    p = form.path
    if paths.stray_state_path(p, project) is not None:
        return "stray_state_path"
    if bash and form.region == "state":
        return "shell_state_write"
    if form.region == "state" and mount.detect(project.root) != "ready":
        return "state_unmounted"
    modes = [(cls, _mode(cls)) for cls in form.classes]
    if any(mode == "none" for _cls, mode in modes):
        return "class_read_only"
    if any(mode == "code" for _cls, mode in modes):
        return "class_code_only"
    if form.region == "state":
        return _grants_verdict(row_data, form, p, row_name)
    if form.region == "tmp":
        return None
    if form.region in ("plugin", "outside"):
        if bash and row_name != "main":
            return None  # D4: other callers' shell targets outside pass
        # The slugs of both spellings of each session directory, as
        # _session_slugs takes them (WR-walls-write-C1-3), beside the
        # payload's transcript folder in both spellings.
        slugs = tuple(
            _slug(spelling)
            for base in env["roots"] if base
            for spelling in (base, os.path.realpath(base))
        )
        platform = _platform(p, env["config_dir"], slugs, env["folders"])
        if row_name == "main" and platform:
            return None
        if row_name == "main" and bash and (_device(target) or _device(p)):
            return None  # WR-walls-write-C2-1: the per-form device pass
        return "outside_project"
    # region project from here
    for cls, _create, method in _grants(row_data):
        if method:
            continue
        if cls == "project" or (cls == "own-worktree" and "own-worktree" in form.classes):
            return None
    if env["config_error"] is not None:
        return "config_invalid"
    if bash and "unclassified" in form.classes:
        # WR-spike-bounds-8: the spike row's narrowing of D4 — a row whose
        # write list grants own-worktree is refused an unclassified target
        # outside own_roots(where, root, project) and the tmp region
        if any(cls == "own-worktree" for cls, _create, _method in _grants(row_data)):
            under = False
            for root in paths.own_roots(env["cwd"], project.root, project):
                try:
                    p.relative_to(Path(os.path.realpath(str(root))))
                except ValueError:
                    continue
                under = True
                break
            if form.region != "tmp" and not under:
                return "class_not_granted"
        return None  # D4: a Bash target in no class is not measured
    if row_data.get("story_only") is True and not env["story_of"](p):
        return "story_only"
    if "unclassified" in form.classes and _covering(row_data, PRODUCT):
        return "unclassified"
    return _grants_verdict(row_data, form, p)


def _grants_verdict(row_data, form, p, row_name=""):
    covering = _covering(row_data, form.classes)
    if covering:
        if os.path.exists(p) and all(suffix == "create" for _cls, suffix, _m in covering):
            return "create_only"
        if all(method for _cls, _suffix, method in covering):
            # decision D5: an @<method> grant holds only when the stage the
            # story's kind gives the caller is that method; where only
            # methoded grants cover and none holds, the class is not granted
            from vsdd.state import story_unit

            agent = row_name if row_name.startswith("vsdd-factory:") \
                else f"vsdd-factory:{row_name}"
            wanted = story_unit.stage_method(WORLD.root, WORLD.story, agent)
            for _cls, _suffix, method in covering:
                if method == wanted:
                    return None
            return "class_not_granted"
        return None
    return "class_not_granted"


WORLD = None


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    global WORLD
    p = rule_projects.story_project(tmp_path_factory.mktemp("walls-diff"))
    rule_projects.red(p)
    WORLD = p
    return p


def _file_probe_paths(p):
    bases = [p.root, p.worktree]
    relatives = (
        "src/lib.rs",
        "tests/test_a.py",
        "scripts/build.sh",
        "readme.md",
        ".factory/factory.toml",
        ".factory/specs/product/brief.md",
        ".factory/specs/architecture/x.md",
        ".factory/local/evidence/e.json",
        ".factory/stories/E-9/S-9.01.md",
        ".factory/reviews/R-1.md",
        ".reference/repo/src/x.rs",
        ".worktrees/S-9.01/.factory/stray.md",
    )
    probe = [str(base / relative) for base in bases for relative in relatives]
    probe += [
        f"{OUTSIDE}/diff",
        f"{CONFIG_PROBE}/projects/diff/memory/M.md",
        f"{CONFIG_PROBE}/plans/p.md",
        f"{CONFIG_PROBE}/settings.json",
        str(Path(tempfile.gettempdir()).resolve() / "ww-diff-scratch.md"),
    ]
    return probe


def _command_probes(p, slug):
    """Readable shell writes: one target each, of every region and class the
    reader answers (finding WR-walls-write-1: the Bash leg)."""
    return (
        f"echo x > {p.worktree}/notes.txt",
        f"echo x > {p.root}/notes.txt",
        f"echo x > {p.root}/src/outside-story.rs",
        f"echo x > {p.root}/.factory/demo/a.txt",
        f"echo x > {p.root}/.factory/demo/deep/b.txt",
        f"echo x > {p.worktree}/.factory/demo/stray.txt",
        "echo x > /dev/null",
        f"echo x > {OUTSIDE}/shell",
        f"printf x >> {CONFIG_PROBE}/projects/{slug}/memory/MEMORY.md",
        f"printf x >> {CONFIG_PROBE}/projects/{slug}/notes.md",
        f"echo x > {CONFIG_PROBE}/settings.json",
        f"echo x > {Path(tempfile.gettempdir()).resolve() / 'ww-diff-shell.md'}",
    )


@pytest.mark.parametrize(
    "row_name,row_data", list(_rows()), ids=[name for name, _row in _rows()]
)
def test_rule_agrees(world, row_name, row_data):
    """The rule's answer is the checker's answer for every probe path,
    present and absent, and for every readable shell write."""
    p = world
    roots = (str(p.root), str(p.worktree))
    env_base = base_env(p.root, {"CLAUDE_CONFIG_DIR": CONFIG_PROBE})
    probes = [("file", path_str) for path_str in _file_probe_paths(p)]
    probes += [("bash", command) for command in _command_probes(p, _slug(str(p.root)))]
    for kind, probe_source in probes:
        for tail in ("", ".present"):
            if kind == "bash" and tail:
                continue
            if kind == "file":
                probe = Path(probe_source + tail)
                if tail:
                    try:
                        probe.parent.mkdir(parents=True, exist_ok=True)
                        probe.write_text("content\n", encoding="utf-8")
                    except OSError:
                        continue
            else:
                probe = probe_source
            payload = helpers.payload(
                "PreToolUse/bash-main.json" if kind == "bash" else "PreToolUse/walls-write-write.json"
            )
            payload["cwd"] = str(p.worktree)
            if kind == "bash":
                payload["tool_input"] = {"command": probe}
            else:
                payload["tool_input"] = {"file_path": str(probe)}
            if row_name != "main":
                payload["agent_type"] = row_name
                payload["agent_id"] = "diff"
            else:
                payload.pop("agent_type", None)
                payload.pop("agent_id", None)
            ctx = Ctx(payload, env_base, "gate", str(p.root))
            env = {
                "cwd": str(p.worktree),
                "config_error": _config_error(ctx),
                # story detection, as the rule runs it: on the target's
                # directory, shell targets included
                "story_of": lambda target, _ctx=ctx: _ctx.story_at(str(Path(target).parent)),
                "config_dir": CONFIG_PROBE,
                "roots": roots,
                "folders": _transcript_folders(payload),
            }
            if kind == "file":
                want = _checker(row_name, row_data, str(probe), ctx.project, env)
            else:
                want = _bash_checker(row_name, row_data, ctx, env)
            block = ROW.load()(ctx, RuleConfig())
            got = block.code if block is not None else None
            assert got == want, (row_name, probe, got, want)


def test_rule_agrees_on_the_device_passes(world, monkeypatch):
    """The two device passes of ``check()`` each hold a case of their own
    against the mirrored checker: the process-relative names, whose patched
    resolution lands in the state directory, pass before the forms exist;
    and ``/dev/log``, patched to its Linux destination outside ``/dev``,
    passes by the target leg — main's writes answered ``None`` by the rule
    and by the checker alike (finding widen-walls-write-r3-C1-1; break:
    dropping the ``_process_device_path`` skip in check() gives
    ``shell_state_write``, dropping ``_device_path(target)`` from
    _check_outside gives ``outside_project``, and either disagrees)."""
    real = os.path.realpath

    def device_realpath(path, **kwargs):
        text = str(path)
        mapped = {
            "/dev/stderr": world.root / ".factory" / "demo" / "hook-fd.txt",
            "/dev/fd/1": world.root / ".factory" / "demo" / "hook-fd.txt",
            "/dev/log": "/run/systemd/journal/dev-log",
        }
        if text in mapped:
            return real(str(mapped[text]), **kwargs)
        return real(text, **kwargs)

    monkeypatch.setattr(os.path, "realpath", device_realpath)
    row_data = tables().walls["main"]
    env_base = base_env(world.root, {"CLAUDE_CONFIG_DIR": CONFIG_PROBE})
    for command in (
        "echo x > /dev/stderr",
        "ps aux | tee /dev/fd/1",
        "echo x > /dev/log",
    ):
        payload = helpers.payload("PreToolUse/bash-main.json")
        payload["cwd"] = str(world.worktree)
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
        payload["tool_input"] = {"command": command}
        ctx = Ctx(payload, env_base, "gate", str(world.root))
        env = {
            "cwd": str(world.worktree),
            "config_error": _config_error(ctx),
            "story_of": lambda target, _ctx=ctx: _ctx.story_at(str(Path(target).parent)),
            "config_dir": CONFIG_PROBE,
            "roots": (str(world.root), str(world.worktree)),
            "folders": _transcript_folders(payload),
        }
        want = _bash_checker("main", row_data, ctx, env)
        block = ROW.load()(ctx, RuleConfig())
        got = block.code if block is not None else None
        assert got == want, (command, got, want)
        assert got is None, (command, got)


def _bash_checker(row_name, row_data, ctx, env):
    """The checker over every form of every target the reader returns. The
    main session's process-relative device targets pass on the lexically
    normalised spelling, before any form exists (the rule's order;
    WR-walls-write-C1-1); every other target is judged form by form
    (WR-walls-write-C2-1)."""
    from vsdd.hooks.writes import shell_command_targets, write_targets

    for segment in ctx.command.segments:
        for target in write_targets(segment) + shell_command_targets(segment):
            abspath = os.path.abspath(target)
            if row_name == "main" and _PROCESS_DEVICE.match(abspath):
                continue
            code = _checker(row_name, row_data, target, ctx.project, env, bash=True, target=abspath)
            if code is not None:
                return code
    return None


def _config_error(ctx):
    try:
        return ctx.project.config_error
    except Exception:
        return None
