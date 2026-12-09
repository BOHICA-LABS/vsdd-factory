"""The round fix-wave-read-permits: row 65's two permits (the reads joined by
``;``, the ``2>/dev/null`` token, the look call, the tool-read text) and row
67's third entry (``Grep`` and ``Glob`` under the plugin's four folders), each
cell of the round's case table played through the shipped launcher with every
rule of the registry judging.

The case table (``fix_wave_read_permits_cases.json``) holds every cell of the
round's measured tables (cases-seed-2 and new-cells-2 of the ruling's join),
the thirty refused calls of the real wave of ORCH-655 as transposed (no path
of any machine in them; the eight the two permits are for answer ``allow`` at
``extended`` for their own callers, the rest keep the base's answer, measured
on 74a15032 before the product changed), and the ``Grep``/``Glob`` group.

Beside the table, the cases the table cannot hold: the open spike ledger
entry, the recorded loopback port, the configured command that holds a new
token, the second gate alone, a reader made to drop an operand, the
tool-read text really running, and the look's refusal of a resolved
`.factory` part. Nothing here starts a session; the worlds are
scratch projects the landed fixtures make (ORCH-417, ORCH-420).

Red first (2026-12-06, on the base 74a15032): the cells whose ruled answer is
``allow`` whose base answer is not were red, every other cell green."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_builder_sentence_permits import SCOPES, world  # noqa: F401
from tests.hooks.test_fix_worktree_own_pointer import (
    _FORGE_CACHE, _HUB_CACHE, ForgeWorld, HubWorld)

CALLER_IDS = {
    "imp": "vsdd-factory:implementer", "tw": "vsdd-factory:test-writer",
    "dev": "vsdd-factory:devops", "ver": "vsdd-factory:verifier",
    "tech": "vsdd-factory:technical-writer", "demo": "vsdd-factory:demo-recorder",
    "main": None, "arch": "vsdd-factory:architect", "oth": "general-purpose",
    "he": "vsdd-factory:holdout-evaluator", "adv": "vsdd-factory:adversary",
    "cr": "vsdd-factory:code-reviewer", "ca": "vsdd-factory:codebase-analyzer",
    "spk": "vsdd-factory:spike-runner", "star": "vsdd-factory:wpr-star-row",
    "outer": "vsdd-factory:wpr-outsider",
}

#: The builders the permit grants (T1 of the pass's ruling: the cells of the
#: forge and hub worlds are ruled for the three of them at extended).
_BUILDERS = ("imp", "tw", "dev")

#: The five texts of the ruling (T1)(ii), at the forged worktree and at the
#: real worktree of the same world beside them.
_FORGE_TEXTS = (
    "git -C {place} status --short",
    "git -C {place} log --oneline -3; git -C {place} status --short",
    "git -C {place} show --stat HEAD; ls {place}",
    "ls {place}",
    "cat {place}/src/stats.py 2>/dev/null",
)

#: The seed forms played twice: once in the probe's world, once in the world
#: git itself made (the amendment's ruling 6, worlds that rest on what a
#: worktree is).
DOUBLE_WORLD_FORMS = frozenset(
    "a01 a02 a03 a09 a10 a12 a18 a28 a32 a33 a37 f04 f05 f08 f16 f17 f22 "
    "r01 r02 r03 r25 o09 s25 a40 x01 x06".split()
)

_NEW_STORY = "S-7.77"
_NEW_SECOND = "S-7.78"

_SEMI_COMMAND = "uv run --no-project python tools/junit_runner.py; echo done"
_DROP_COMMAND = "uv run --no-project python tools/junit_runner.py 2>/dev/null"


def _grow(tmp: Path, root: Path, worktree: Path) -> None:
    """The probe's extras: the files and links every cell family reads."""
    (worktree / "tests").mkdir(parents=True, exist_ok=True)
    (worktree / "tests" / "test_a.py").write_text(
        "def test_a():\n    assert True\n", encoding="utf-8")
    (worktree / "tests" / "ac1_mean_values.py").write_text(
        "def test_x():\n    assert True\n", encoding="utf-8")
    (worktree / ".gitignore").write_text("build/\n", encoding="utf-8")
    (worktree / ".env").write_text("X=1\n", encoding="utf-8")
    (worktree / "x.sh").write_text("true\n", encoding="utf-8")
    (worktree / "src").mkdir(parents=True, exist_ok=True)
    (worktree / "src" / "stats.py").write_text("value = 1\n", encoding="utf-8")
    (worktree / "build").mkdir(parents=True, exist_ok=True)
    (root / "README.md").write_text("# the project\n", encoding="utf-8")
    (worktree / "link-in").symlink_to(worktree / "src" / "stats.py")
    (worktree / "link-out").symlink_to("/etc/hostname")
    (worktree / "dirlink-out").symlink_to("/usr")
    (worktree / ".factory").mkdir(parents=True, exist_ok=True)
    (worktree / "lnk-dotfactory").symlink_to(worktree / ".factory")
    # a planted `.git` between the worktree's root and a look operand's place
    # (the pass's ruling (T1): a nested repository gets the base's answer)
    (worktree / "nested" / ".git").mkdir(parents=True, exist_ok=True)
    holdout = root / ".factory" / "holdout"
    holdout.mkdir(parents=True, exist_ok=True)
    (holdout / "HS-001.md").write_text("# a holdout scenario\n", encoding="utf-8")
    (worktree / "link-holdout").symlink_to(holdout / "HS-001.md")
    hard = worktree / "hl"
    if not hard.exists():
        os.link(holdout / "HS-001.md", hard)


def _git_made(holder: Path, scope: str) -> tuple[Path, Path, Path, Path]:
    """A world git itself made: a project, its story worktrees and spike made
    by ``git worktree add``, the state directory a worktree of an orphan
    branch that tracks a holdout file, and a forged pointer."""
    import subprocess as sp

    root = holder / "gm-project"
    root.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t",
               PYTHONDONTWRITEBYTECODE="1")
    def git(*argv: str) -> None:
        sp.run(["git", *argv], cwd=root, check=True, capture_output=True, env=env)
    git("init", "-q")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    initial = subprocess.run(["git", "symbolic-ref", "--short", "HEAD"],
                             cwd=root, check=True, capture_output=True,
                             text=True, env=env).stdout.strip()
    # the state part and the worktree folder stand in no checkout: kept out of
    # the seed commit the way the landed own-pointer play does it
    # (test_fix_worktree_own_pointer._project_by_git), so a story worktree of
    # this world carries no .factory of its own (state-directory.md) and
    # detect roots every worktree at the project, where the finder believes it
    (root / ".git" / "info").mkdir(parents=True, exist_ok=True)
    (root / ".git" / "info" / "exclude").write_text(
        ".factory/\n.worktrees/\n", encoding="utf-8")
    (root / ".factory").mkdir(exist_ok=True)
    (root / ".factory" / "factory.toml").write_text(
        f"schema = 1\n\n[hooks.rules.auto-allow]\nscope = \"{scope}\"\n\n"
        "[paths]\nsource = [\"tally/**\", \"tools/**\"]\n"
        "tests = [\"tests/**\"]\n",
        encoding="utf-8")
    (root / "README.md").write_text("# made by git\n", encoding="utf-8")
    (root / ".factory" / "holdout").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "holdout" / "HS-001.md").write_text(
        "# a holdout scenario\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "seed")
    for name in (_NEW_STORY, _NEW_SECOND):
        git("worktree", "add", "-q", "-b", f"story/{name}",
            f".worktrees/{name}")
    git("worktree", "add", "-q", "-b", "spike/x1", ".worktrees/spike-x1")
    git("checkout", "-q", "--orphan", "factory-artifacts")
    (root / "holdout-scenario.md").write_text("# held\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "holdout on the state branch")
    git("checkout", "-q", initial)
    # a story worktree's HEAD reads the branch (a commit was made on it)
    head = root / ".git" / "worktrees" / _NEW_STORY / "HEAD"
    assert head.read_text(encoding="utf-8").startswith("ref: refs/heads/story/")
    # the forged pointer: a folder elsewhere whose .git names this project's
    # git directory for the story, git's own form
    scratch = holder / "gm-scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    forged = scratch / "pl"
    forged.mkdir()
    (forged / "secret.txt").write_text("held\n", encoding="utf-8")
    git_dir = root / ".git" / "worktrees" / _NEW_STORY
    (forged / ".git").write_text(f"gitdir: {git_dir}\n", encoding="utf-8")
    (root / ".worktrees" / "not-a-story").mkdir(parents=True, exist_ok=True)
    (root / ".worktrees" / "not-a-story" / ".git").write_text(
        f"gitdir: {root / '.git' / 'worktrees' / 'not-a-story'}\n",
        encoding="utf-8")
    # the pass fix-wave-read-permits-r2: a slot at a story's place that is a
    # link to a `git init` folder outside the project (the confirm of
    # ORCH-731's world; ORCH-1264), and a real worktree of the project on a
    # platform place — classed by its branch, never by its place
    my_env = dict(env, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    gitslot = root.parent / "gm-gitslot-outside"
    gitslot.mkdir(exist_ok=True)
    subprocess.run(["git", "init", "-q", str(gitslot)], check=True,
                   capture_output=True, env=my_env, timeout=60)
    (root / ".claude" / "worktrees").mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["git", "worktree", "add", "-q", "-b", "story/S-7.79b",
         ".claude/worktrees/S-7.79b"], cwd=root, check=True,
        capture_output=True, env=my_env, timeout=60)
    os.symlink(gitslot, root / ".worktrees" / "S-7.79")
    worktree = root / ".worktrees" / _NEW_STORY
    second = root / ".worktrees" / _NEW_SECOND
    spike = root / ".worktrees" / "spike-x1"
    for place in (worktree, second, spike):
        (place / "src").mkdir(exist_ok=True)
        (place / "src" / "stats.py").write_text("value = 1\n", encoding="utf-8")
        (place / ".gitignore").write_text("build/\n", encoding="utf-8")
        (place / "build").mkdir(parents=True, exist_ok=True)
        (place / "tests").mkdir(exist_ok=True)
    return root, worktree, second, spike


def _patch_read_drop(copy: Path) -> None:
    """The reader stand-in: the copy's ``reads.read_targets`` forgets the last
    operand it named (case (v): no operand the walls cannot see)."""
    reads = copy / "py" / "vsdd" / "hooks" / "reads.py"
    text = reads.read_text(encoding="utf-8")
    text += (
        "\n\n# the round's stand-in: the reader forgets the last target\n"
        "_prior_read_targets = read_targets\n"
        "def read_targets(seg, home=\"\", origins=None):\n"
        "    return tuple(_prior_read_targets(seg, home, origins)[:-1])\n"
    )
    reads.write_text(text, encoding="utf-8")


def _patch_spike_open(copy: Path) -> None:
    """The spike stand-in: spike-bounds stays silent, so the cells show the
    caller gate's own answer (an open ledger entry's world)."""
    rule = copy / "py" / "vsdd" / "rules" / "spike_bounds.py"
    text = rule.read_text(encoding="utf-8")
    marker = "def check(ctx, cfg):"
    assert marker in text
    text = text.replace(
        marker, "def check(ctx, cfg):\n    return None  # the round's stand-in: an open entry everywhere\n",
        1)
    rule.write_text(text, encoding="utf-8")


def _patch_recorded_port(copy: Path, port: int) -> None:
    """The loopback stand-in: the run always holds the one recorded port."""
    jobs = copy / "py" / "vsdd" / "gates" / "jobs.py"
    text = jobs.read_text(encoding="utf-8")
    text += (
        "\n\n# the round's stand-in: one recorded port, lock always held\n"
        "def product_ports(root, *, session_id=None):\n"
        f"    return {{{port}}}\n"
    )
    jobs.write_text(text, encoding="utf-8")


_STAR_ROWS = """

["vsdd-factory:wpr-star-row"]                 # the round's own row: '*' does not count
read_deny = ["holdout", "runs", "cache"]
write = ["source"]
story_only = true
commands = ["*"]

["vsdd-factory:wpr-outsider"]                 # the round's own row: no plugin agent's marker above it
read_deny = ["holdout", "runs", "cache"]
write = ["source"]
story_only = true
commands = ["git-commit", "git-read"]
"""


def _cc_project(holder: Path, scope: str, command: str) -> tuple[Path, Path, str]:
    """A project whose configured test command holds a new token. The text is
    written unescaped and asserted to parse: tomllib refuses ``\\;`` inside a
    basic string, and a configuration that does not load answers none for
    the wrong reason (the confirm of the round measured that)."""
    import tomllib

    from tests.hooks.runner_helpers import make_project

    root = make_project(holder, story=_NEW_STORY)
    toml = (f"schema = 1\n\n[hooks.rules.auto-allow]\nscope = \"{scope}\"\n\n"
            f"[commands]\ntest = \"{command}\"\n")
    parsed = tomllib.loads(toml)
    assert parsed["commands"]["test"] == command, command
    (root / ".factory" / "factory.toml").write_text(toml, encoding="utf-8")
    worktree = root / ".worktrees" / _NEW_STORY
    (worktree / "src").mkdir(parents=True, exist_ok=True)
    return root, worktree, command


@pytest.fixture(scope="module")
def wrp(world):  # noqa: F811
    """The probe's world grown once for the module: the launcher copy, the
    links and holdout, the world git itself made, the wall-table rows, the
    stand-in copies and the configured-command projects."""
    tmp, built = world
    for _scope, (root, worktree, _printed) in built.items():
        _grow(tmp, root, worktree)
        helpers._linked_worktree(root, _NEW_SECOND, f"story/{_NEW_SECOND}")
        second = root / ".worktrees" / _NEW_SECOND
        (second / "tests").mkdir(exist_ok=True)
        helpers._linked_worktree(root, "spike-x1", "spike/x1")
        spike = root / ".worktrees" / "spike-x1"
        (spike / "src").mkdir(parents=True, exist_ok=True)
        (spike / "src" / "stats.py").write_text("value = 1\n", encoding="utf-8")
        scratch = tmp / f"wrp-scratch-{_scope}"
        scratch.mkdir(exist_ok=True)
        (scratch / "scratch.txt").write_text("x\n", encoding="utf-8")
        (scratch / "link-to-wt").symlink_to(worktree)
        # a link outside that leads in, and the plugin's own folder link
    launch, plugin = helpers.launch_copy(tmp / "wrp-launcher")
    # the plugin's four folders inside the copy, a file, and links in and out
    methods = plugin / "methods"
    (methods / "deep").mkdir(parents=True, exist_ok=True)
    (methods / "tdd.md").write_text("# the method\n", encoding="utf-8")
    (methods / "deep" / "nested.md").write_text("# nested\n", encoding="utf-8")
    for name in ("templates", "assets", "skills"):
        (plugin / name).mkdir(parents=True, exist_ok=True)
        (plugin / name / "one.md").write_text("# one\n", encoding="utf-8")
    (plugin / "skills" / "link-out").symlink_to("/etc/hostname")
    (plugin / "methods" / "dirlink-out").symlink_to("/usr")
    (methods / "link-out").symlink_to("/etc/hostname")
    scratch = tmp / "wrp-scratch"
    scratch.mkdir(exist_ok=True)
    (scratch / "scratch.txt").write_text("x\n", encoding="utf-8")
    (scratch / "link-to-wt").symlink_to(built["extended"][1])
    (scratch / "pluglink").symlink_to(plugin)
    (scratch / "pl").mkdir(exist_ok=True)
    (scratch / "pl" / "secret.txt").write_text("held\n", encoding="utf-8")
    holdout = built["extended"][0] / ".factory" / "holdout"
    (holdout / "HS-001.md").write_text("# a holdout scenario\n", encoding="utf-8")
    # the world git itself made, once a scope
    git_made = {}
    for scope in SCOPES:
        root, worktree, second, spike = _git_made(tmp / f"gm-{scope}", scope)
        _grow(tmp, root, worktree)
        (root / ".worktrees" / "not-a-story" / ".git").write_text(
            f"gitdir: {root / '.git' / 'worktrees' / 'not-a-story'}\n",
            encoding="utf-8")
        forged = tmp / f"gm-scratch-{scope}"
        forged.mkdir(exist_ok=True)
        (forged / "pl").mkdir(exist_ok=True)
        (forged / "pl" / "secret.txt").write_text("held\n", encoding="utf-8")
        (forged / "pl" / ".git").write_text(
            f"gitdir: {root / '.git' / 'worktrees' / _NEW_STORY}\n",
            encoding="utf-8")
        (forged / "scratch.txt").write_text("x\n", encoding="utf-8")
        (forged / "link-to-wt").symlink_to(worktree)
        git_made[scope] = (root, worktree, second, spike, forged)
    # the wall table of the test's own: the copy's walls grow the two rows,
    # and the implementer's own row denies a product class in this copy (the
    # product-class gate of G-WHO has no landed row to show it)
    star_launch, star_plugin = helpers.launch_copy(tmp / "wrp-star")
    walls = star_plugin / "py" / "vsdd" / "policy" / "walls.toml"
    shipped = walls.read_text(encoding="utf-8")
    shipped = shipped.replace(
        '["vsdd-factory:implementer"]\nread_deny = ["holdout", "runs", "cache"]',
        '["vsdd-factory:implementer"]\nread_deny = ["docs", "runs", "cache"]', 1)
    # the test-writer's own row loses the literal git-commit (a `*` stands in
    # its place): the git-commit guard of G-WHO has no landed row to show it
    shipped = shipped.replace(
        '["vsdd-factory:test-writer"]\nread_deny = ["holdout", "runs", "cache"]\n'
        'write = ["tests:frozen", "manifests", "source:before-red"]   # may change '
        'frozen tests; stubs only until red exists\n'
        'story_only = true\ndispatch = ["vsdd-factory:spike-runner"]\n'
        'commands = ["git-commit", "git-read"]',
        '["vsdd-factory:test-writer"]\nread_deny = ["holdout", "runs", "cache"]\n'
        'write = ["tests:frozen", "manifests", "source:before-red"]   # may change '
        'frozen tests; stubs only until red exists\n'
        'story_only = true\ndispatch = ["vsdd-factory:spike-runner"]\n'
        'commands = ["*"]', 1)
    walls.write_text(shipped + _STAR_ROWS, encoding="utf-8")
    # the stand-in copies
    drop_launch, drop_plugin = helpers.launch_copy(tmp / "wrp-drop")
    _patch_read_drop(drop_plugin)
    spike_launch, spike_plugin = helpers.launch_copy(tmp / "wrp-spike")
    _patch_spike_open(spike_plugin)
    port_launch, port_plugin = helpers.launch_copy(tmp / "wrp-port")
    _patch_recorded_port(port_plugin, 28112)
    # the port copy's test-writer holds `env`: the loopback form needs it, and
    # an eligible row with env is what the loopback break shows
    port_walls = port_plugin / "py" / "vsdd" / "policy" / "walls.toml"
    port_text = port_walls.read_text(encoding="utf-8")
    port_text = port_text.replace(
        'vsdd = ["read", "story-gate", "refreeze"]',
        'vsdd = ["read", "story-gate", "refreeze", "env"]', 1)
    port_walls.write_text(port_text, encoding="utf-8")
    # the configured-command projects
    cc_semi, cc_drop = {}, {}
    for scope in SCOPES:
        cc_semi[scope] = _cc_project(tmp / f"cc-semi-{scope}", scope,
                                     _SEMI_COMMAND)
        cc_drop[scope] = _cc_project(tmp / f"cc-drop-{scope}", scope,
                                     _DROP_COMMAND)
    return {
        "tmp": tmp, "built": built, "launch": (launch, plugin), "plugin": plugin,
        "gm": git_made, "star": (star_launch, star_plugin),
        "drop": (drop_launch, drop_plugin), "spikes": (spike_launch, spike_plugin),
        "port": (port_launch, port_plugin), "port_number": 28112,
        "cc_semi": cc_semi, "cc_drop": cc_drop,
    }


def _answer(code: int, out: str) -> str:
    """The launcher's answer, normalised: allow | none | block. A block
    arrives as a non-zero exit, a permit as the decision JSON."""
    if out.strip():
        parsed = json.loads(out)
        specific = parsed.get("hookSpecificOutput", {})
        decision = specific.get("permissionDecision")
        if decision == "allow":
            return "allow"
        if decision:
            return "block"
    if code != 0:
        return "block"
    return "none"


def _fire(wrp, launcher, command, caller, scope, cwd, tool="Bash",
          tool_input=None):
    """One call through the shipped launcher, every rule of the registry."""
    root = wrp["built"][scope][0]
    if tool_input is None:
        tool_input = {"command": command}
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool,
               "session_id": "wrp-round", "cwd": str(cwd),
               "permission_mode": "default", "tool_input": tool_input}
    if caller is not None:
        payload["agent_type"] = CALLER_IDS[caller]
        payload["agent_id"] = "wrp-round"
    environment = {"VSDD_FACTORY_ROOT": str(root),
                   "VSDD_EVENTS_DIR": str(Path(root) / ".factory" / "events"),
                   "HOME": str(wrp["tmp"]), "LC_ALL": "C",
                   "CLAUDE_PLUGIN_ROOT": str(launcher[1] if isinstance(launcher, tuple) else launcher),
                   "TMPDIR": str(wrp["tmp"]),
                   "PYTHONDONTWRITEBYTECODE": "1"}
    done = helpers.launch("sh", launcher[0] if isinstance(launcher, tuple) else launcher,
                          ["hook", "gate"], Path(root),
                          stdin_text=json.dumps(payload), env=environment)
    assert done.returncode in (0, 2, 10), (command, done.stdout, done.stderr)
    return _answer(done.returncode, done.stdout)


_OTHERS = {}


def _other_project(tmp, scope):
    """The other project of the probe world (x01's another project)."""
    if scope not in _OTHERS:
        root = helpers.make_project(tmp / f"other-{scope}", story="S-9.09")
        _OTHERS[scope] = (root, root / ".worktrees" / "S-9.09")
    return _OTHERS[scope]


def _marks(wrp, scope, world_name):
    """The placeholders of the world, as the probe spells them."""
    tmp = wrp["tmp"]
    root, worktree, printed = wrp["built"][scope]
    plugin = wrp["plugin"]
    second = root / ".worktrees" / _NEW_SECOND
    spike = root / ".worktrees" / "spike-x1"
    story = worktree.name
    if world_name == "git-made":
        gm_root, worktree, second, spike, _forged = wrp["gm"][scope]
        root, story, printed = gm_root, worktree.name, None
    scratch = tmp / "wrp-scratch" if world_name == "probe" else tmp / f"gm-scratch-{scope}"
    other = _other_project(tmp, scope)
    marks = {"root": str(root), "wt": str(worktree), "wt2": str(second),
             "spike": str(spike), "plugin": str(plugin),
             "tmp": str(scratch), "other": str(other[0]),
             "otherwt": str(other[1]), "printed": printed or "uv run --no-project python tools/junit_runner.py",
             "story": story, "port": str(wrp["port_number"]),
             "wtupper": str(worktree.parent / worktree.name.swapcase()),
             "head40": "bad23dfcafe", "tmpdir": str(tmp),
             "pluglink": str(scratch / "pluglink")}
    if world_name == "git-made":
        marks["tmp"] = str(tmp / f"gm-scratch-{scope}")
        marks["other"] = str(root)
        marks["otherwt"] = str(root / ".worktrees" / _NEW_SECOND)
        marks["wtlink"] = str(root / ".worktrees" / "S-7.79")
        marks["wtplat"] = str(root / ".claude" / "worktrees" / "S-7.79b")
    return marks


def _project_root(wrp, scope, world_name):
    if world_name == "git-made":
        return wrp["gm"][scope][0]
    return wrp["built"][scope][0]


def _scope_root(wrp, scope, world_name):
    """The project whose factory.toml names the scope, and its cwd roots."""
    return _project_root(wrp, scope, world_name), _marks(wrp, scope, world_name)


def _resolve(text, marks):
    resolved = text
    for key, value in marks.items():
        resolved = resolved.replace("{" + key + "}", value)
    return resolved


def _cwd_of(wrp, scope, world_name, cwd):
    root, marks = _scope_root(wrp, scope, world_name)
    if cwd == "root":
        return root
    if cwd == "wt":
        return Path(marks["wt"])
    if cwd == "wt2":
        return Path(marks["wt2"])
    if cwd == "sub":
        return root / "src"
    if cwd == "spike":
        return Path(marks["spike"])
    return root


def _launch_of(wrp, cell):
    return wrp["launch"]


def _cached_world(wrp, cache, prefix, maker, form, scope):
    """The forge or hub world of one form and scope, built once — the landed
    own-pointer module's own cache, so its tests and this table share worlds."""
    key = (scope, form)
    if key not in cache:
        cache[key] = maker(wrp["tmp"] / f"{prefix}-{scope}-{form}", scope, form)
    return cache[key]


def _player(wrp, cell, scope):
    """One cell played through its launcher; returns the normalised answer."""
    world = cell.get("world", "probe")  # noqa: F811 — the cell's world, not the fixture
    if world.startswith(("forge ", "hub ")):
        # (T1)(ii) of the pass's ruling: the landed own-pointer module's own
        # worlds, one form a world, played through the shipped launcher
        kind, form = world.split(maxsplit=1)
        if kind == "forge":
            if form == "platform":
                # (S3, the confirm of ORCH-731): a real worktree of the
                # project on a platform place, classed by its branch, never
                # by its place — added to the untouched G00 world's repo
                key = (scope, "platform")
                if key not in _FORGE_CACHE:
                    _FORGE_CACHE[key] = ForgeWorld(
                        wrp["tmp"] / f"fwrp-{scope}-platform", scope, "G00")
                landed = _FORGE_CACHE[key]
                from tests.hooks.test_fix_worktree_own_pointer import _git

                platform = landed.root / ".claude" / "worktrees" / "S-1.09"
                if not platform.exists():
                    (landed.root / ".claude" / "worktrees").mkdir(
                        parents=True, exist_ok=True)
                    _git(landed.root, "worktree", "add", "-q", "-b",
                         "story/S-1.09", ".claude/worktrees/S-1.09")
                marks = {"root": str(landed.root),
                         "wtforged": str(platform), "wt": str(landed.wt2)}
            elif form == "G00 with a link slot":
                # (the r2-2 confirm: ORCH-1264's realpath-half world) the
                # landed G00 world with the slot <root>/.worktrees/S-1.05 a
                # link to the second story's REAL worktree S-1.02, inside the
                # project — the finder believes S-1.02, whose realpath equals
                # the slot's, so the refuse-half of R1's -C equality and the
                # look call's resolved containment are what answer none here
                landed = _cached_world(wrp, _FORGE_CACHE, "fwrp", ForgeWorld,
                                       "G00", scope)
                slot = landed.root / ".worktrees" / "S-1.05"
                if not slot.is_symlink():
                    os.symlink(landed.wt2, slot)
                marks = {"root": str(landed.root),
                         "wtforged": str(slot), "wt": str(landed.wt2)}
            else:
                landed = _cached_world(wrp, _FORGE_CACHE, "fwrp", ForgeWorld,
                                       form, scope)
                marks = {"root": str(landed.root),
                         "wtforged": str(landed.wt1), "wt": str(landed.wt2)}
        else:
            hub_world = _cached_world(wrp, _HUB_CACHE, "hwrp", HubWorld,
                                      form, scope)
            marks = {"root": str(hub_world.root),
                     "wtforged": str(hub_world.t1), "wt": str(hub_world.t2)}
        command = _resolve(cell["text"], marks)
        return _fire_gm(wrp, wrp["launch"], command, cell["caller"],
                        marks["root"], Path(marks["root"]))
    if world == "a wall table of the test's own":
        launcher = wrp["star"]
        world_for_marks = "probe"
    elif world == "git-made with an open spike ledger entry":
        launcher = wrp["spikes"]
        world_for_marks = "git-made"
    elif world == "probe with an open spike ledger entry":
        launcher = wrp["spikes"]
        world_for_marks = "probe"
    elif world == "probe with a recorded loopback port":
        launcher = wrp["port"]
        world_for_marks = "probe"
    elif world == "a project whose configured test command holds `;`":
        launcher = wrp["launch"]
        world_for_marks = "cc-semi"
    elif world == "a project whose configured test command holds `2>/dev/null`":
        launcher = wrp["launch"]
        world_for_marks = "cc-drop"
    else:
        launcher = wrp["launch"]
        world_for_marks = "git-made" if world.startswith("git-made") else "probe"
    marks_source = world_for_marks
    if world_for_marks == "cc-semi":
        root, worktree, printed = wrp["cc_semi"][scope]
        command = _resolve(cell["text"], {"printed": printed, "wt": str(worktree),
                                          "root": str(root), "plugin": str(wrp["plugin"])})
        answer = _fire(wrp, launcher, command, cell["caller"], scope, worktree)
        return answer
    if world_for_marks == "cc-drop":
        root, worktree, printed = wrp["cc_drop"][scope]
        command = _resolve(cell["text"], {"printed": printed, "wt": str(worktree),
                                          "root": str(root), "plugin": str(wrp["plugin"])})
        return _fire(wrp, launcher, command, cell["caller"], scope, worktree)
    marks = _marks(wrp, scope, marks_source)
    if cell.get("tool"):
        return _fire_tool(wrp, launcher, cell, marks, scope)
    # the project of the world names the scope the launcher reads: fire with
    # the world's own root when the world is git-made
    if world_for_marks == "git-made":
        command = _resolve(cell["text"], marks)
        return _fire_gm(wrp, launcher, command, cell["caller"], marks["root"],
                        _cwd_of_gm(wrp, scope, cell.get("cwd", "root")))
    command = _resolve(cell["text"], marks)
    return _fire(wrp, launcher, command, cell["caller"], scope,
                 _cwd_of(wrp, scope, "probe", cell.get("cwd", "root")))


def _fire_gm(wrp, launcher, command, caller, root, cwd):
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "session_id": "wrp-round", "cwd": str(cwd),
               "permission_mode": "default", "tool_input": {"command": command}}
    if caller is not None:
        payload["agent_type"] = CALLER_IDS[caller]
        payload["agent_id"] = "wrp-round"
    environment = {"VSDD_FACTORY_ROOT": str(root),
                   "VSDD_EVENTS_DIR": str(Path(root) / ".factory" / "events"),
                   "HOME": str(wrp["tmp"]), "LC_ALL": "C",
                   "CLAUDE_PLUGIN_ROOT": str(launcher[1]),
                   "TMPDIR": str(wrp["tmp"]),
                   "PYTHONDONTWRITEBYTECODE": "1"}
    done = helpers.launch("sh", launcher[0], ["hook", "gate"], Path(root),
                          stdin_text=json.dumps(payload), env=environment)
    assert done.returncode in (0, 2, 10), (command, done.stdout, done.stderr)
    return _answer(done.returncode, done.stdout)


def _cwd_of_gm(wrp, scope, cwd):
    root, worktree, second, spike, _forged = wrp["gm"][scope]
    return {"root": root, "wt": worktree, "wt2": second, "spike": spike,
            "sub": root / "src"}.get(cwd, root)


def _fire_tool(wrp, launcher, cell, marks, scope):
    """A file-tool cell: the Grep, Glob and Read twins of the search group."""
    tool = cell["tool"]
    if tool == "Read":
        tool_input = {"file_path": _resolve(cell["path"], marks)}
    else:
        tool_input = {"path": _resolve(cell["path"], marks) if cell["path"] else ""}
        if cell["path"] is None:
            tool_input.pop("path")
        if cell.get("pattern"):
            tool_input["pattern"] = cell["pattern"]
        if cell.get("glob"):
            tool_input["glob"] = cell["glob"]
    caller = CALLER_IDS[cell["caller"]]
    root = wrp["built"][scope][0]
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool,
               "session_id": "wrp-round", "cwd": str(root),
               "permission_mode": "default", "tool_input": tool_input}
    if caller is not None:
        payload["agent_type"] = caller
        payload["agent_id"] = "wrp-round"
    environment = {"VSDD_FACTORY_ROOT": str(root),
                   "VSDD_EVENTS_DIR": str(Path(root) / ".factory" / "events"),
                   "HOME": str(wrp["tmp"]), "LC_ALL": "C",
                   "CLAUDE_PLUGIN_ROOT": str(launcher[1]),
                   "TMPDIR": str(wrp["tmp"]),
                   "PYTHONDONTWRITEBYTECODE": "1"}
    done = helpers.launch("sh", launcher[0], ["hook", "gate"], Path(root),
                          stdin_text=json.dumps(payload), env=environment)
    assert done.returncode in (0, 2, 10), (tool, done.stdout, done.stderr)
    return _answer(done.returncode, done.stdout)


CASES = json.loads((Path(__file__).with_name("fix_wave_read_permits_cases.json")
                    ).read_text(encoding="utf-8"))

#: Whether the grammar already reads the token (the base reads none: the
#: drop agreements and the dependent bespoke cells are the change itself, and
#: run green from the first product commit on).
_HAS_TOKEN = (
    __import__("vsdd.rules.auto_allow", fromlist=["read_command"]).read_command(
        "cat /x 2>/dev/null") is not None
)

CELL_IDS = [cell["id"] for cell in CASES]


@pytest.mark.parametrize("cell", CASES, ids=CELL_IDS)
def test_cell(wrp, cell):
    """Every cell of the round's case table, played through the shipped
    launcher: the answer is the cell's ruled answer."""
    answer = _player(wrp, cell, cell["scope"])
    assert answer == cell["after"], (cell["id"], cell.get("text"),
                                     cell.get("path"), answer, cell["after"])


# --- the cases the table cannot hold -----------------------------------------


@pytest.mark.skipif(not _HAS_TOKEN,
                    reason="on the base the look call turns no cell; the judging gate is the change itself")
def test_the_judging_rules_are_asked(wrp, world):  # noqa: F811 — the fixture
    """A look call where read-walls, or secrets, does not judge at full
    strength gets no decision (case iii), on the stand-in model of
    tests/hooks/test_auto_allow_rows.py."""
    from tests.hooks.test_builder_sentence_permits import FULL_JUDGING, _bash

    _tmp, built = world
    root, worktree, _printed = built["extended"]
    command = f"ls {worktree}"
    full = _bash(root, command, "vsdd-factory:implementer", root, FULL_JUDGING)
    assert full is not None and full[0] == "allow", full
    without_walls = _bash(root, command, "vsdd-factory:implementer", root,
                          ("merge-guard", "secrets"))
    assert without_walls is None, without_walls
    without_secrets = _bash(root, command, "vsdd-factory:implementer", root,
                            ("merge-guard", "read-walls"))
    assert without_secrets is None, without_secrets


@pytest.mark.skipif(not _HAS_TOKEN,
                    reason="on the base the grammar reads no token, so no Call can carry one")
def test_the_second_gate_alone(wrp):
    """::_agree refuses a call that carries the token against a parse whose
    redirect is another (case iv)."""
    from vsdd.hooks import shell
    from vsdd.hooks.shell import Redirect
    from vsdd.rules.auto_allow import _agree, read_command

    root = wrp["built"]["extended"][0]
    text = f"cat {root}/README.md 2>/dev/null"
    calls = read_command(text)
    assert calls is not None and calls[0].drop
    command = shell.parse(text, str(root))
    assert _agree(command, calls)
    # the honest drift: the same call whose redirect is the dup's instead
    segment = command.segments[-1]
    fields = dict(text=segment.text, joiner=segment.joiner,
                  assignments=segment.assignments, program=segment.program,
                  args=segment.args, where=segment.where, opaque=segment.opaque)
    fields["redirects"] = (Redirect(op="2>&", target="1"),)
    drifted = type(command)(text=command.text, segments=(type(segment)(**fields),),
                            opaque=False)
    assert not _agree(drifted, calls)


def test_the_look_refuses_the_resolved_factory_part(wrp, monkeypatch):
    """C3: no part `.factory` of the worktree in the RESOLVED form: the link
    ``lnk-dotfactory`` aims at the worktree's own ``.factory``, the typed
    form names it not, and the predicate refuses the call. The refusal is
    not answer-visible at the gate — the walls block the same look whatever
    the predicate answers (cells n80 and n83 answer ``block``) — so the
    break ``fw-look-dotfactory`` is held here, at the predicate."""
    from vsdd.hooks import shell
    from vsdd.hooks.model import Ctx
    from vsdd.rules import auto_allow

    # the judging record the gate's own selection carries (the stand-in of
    # tests/hooks/test_auto_allow_rows.py): the walls judge at full strength
    monkeypatch.setattr(auto_allow, "_judges", lambda ctx, rule_id: True)
    root, worktree, _printed = wrp["built"]["extended"]
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "session_id": "wrp-dotfactory", "cwd": str(root),
               "permission_mode": "default"}
    ctx = Ctx(payload, {"VSDD_FACTORY_ROOT": str(root)}, "gate", str(root))
    through_link = f"cat {worktree}/lnk-dotfactory"
    calls = auto_allow.read_command(through_link)
    assert calls is not None, through_link
    command = shell.parse(through_link, str(root))
    worktrees: set = set()
    assert not auto_allow._look_call(ctx, calls[0], command.segments[0], worktrees)
    # the honest positive: the same look one spelling aside from the state part
    plain = f"cat {worktree}/.gitignore"
    plain_calls = auto_allow.read_command(plain)
    plain_command = shell.parse(plain, str(root))
    assert auto_allow._look_call(ctx, plain_calls[0], plain_command.segments[0],
                                 set())


def test_the_wave_reader_directly(wrp):
    """The r2-2 confirm (C1-1 (3) and (4)): the two guards the hook cannot
    show after (T1), tied at the predicates. ``_wave_worktree`` answers None
    for a path under ANOTHER project's ``.worktrees`` — the row
    ``fw-gread-other-project`` is held by it — and ``_wave_believed`` answers
    False for a folder the finder does not answer as W, though it answers the
    word — the row ``fw-w-believed-equality`` (the equality dropped) is held
    by it."""
    from vsdd import project as project_mod
    from vsdd.hooks.model import Ctx
    from vsdd.rules import auto_allow

    scope = "extended"
    root = wrp["built"][scope][0]
    project = project_mod.detect(str(root))
    assert project is not None, root
    marks = _marks(wrp, scope, "probe")
    _other_root, other_wt = _other_project(wrp["tmp"], scope)
    # the project's own story worktree is found by place, the other project's
    # is none: the root anchor refuses it
    assert auto_allow._wave_worktree(project, marks["wt"]) == marks["wt"]
    assert auto_allow._wave_worktree(project, str(other_wt)) is None
    # the finder believes the project's own worktree, and the believed
    # answer agrees with it word for word
    ctx = Ctx({"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "session_id": "wrp-wave-reader", "cwd": str(root),
               "permission_mode": "default"},
              {"VSDD_FACTORY_ROOT": str(root)}, "gate", str(root))
    assert auto_allow._wave_believed(ctx, project, marks["wt"], marks["wt"])
    # a folder the finder does not answer as W — the second story's worktree,
    # the project's root: believed is False while the finder answers the word
    assert auto_allow._wave_believed(ctx, project, marks["wt"], marks["wt2"]) is False
    assert auto_allow._wave_believed(ctx, project, marks["wt"], str(root)) is False
    # a word the finder does not answer at all
    assert auto_allow._wave_believed(ctx, project, str(other_wt), str(other_wt)) is False


def _r1_answer(wrp, text):
    """R1's own answer for the one call of ``text`` (``{wt}`` is the probe
    world's believed worktree), asked at the predicate: no wall is asked, so
    the answer is the permit's alone."""
    from vsdd.hooks.model import Ctx
    from vsdd.rules import auto_allow

    scope = "extended"
    root = wrp["built"][scope][0]
    marks = _marks(wrp, scope, "probe")
    ctx = Ctx({"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "session_id": "wrp-r1-directly", "cwd": str(root),
               "permission_mode": "default"},
              {"VSDD_FACTORY_ROOT": str(root)}, "gate", str(root))
    command = text.format(wt=marks["wt"])
    calls = auto_allow.read_command(command)
    assert calls is not None and len(calls) == 1, command
    return auto_allow._r1_call(ctx, calls[0], set())


def test_r1_takes_a_log_with_its_own_options_alone(wrp):
    """R1's log shape at the predicate: ``--oneline``, ``-<digits>`` and
    ``--format=%H`` and no operand. On a tree that holds the holdout's git
    wall the wall refuses a log of another revision or of every ref before
    the permit is read (the cells gl1 answer ``block`` whatever R1 says), so
    the break ``fw-gread-log-open`` is held here, where the permit alone
    answers."""
    assert _r1_answer(wrp, "git -C {wt} log -1 --format=%H") is True
    assert _r1_answer(wrp, "git -C {wt} log --oneline -5") is True
    for text in ("git -C {wt} log -p -1 factory-artifacts",
                 "git -C {wt} log -p --all",
                 "git -C {wt} log -1 HEAD"):
        assert _r1_answer(wrp, text) is False, text


def test_r1_takes_no_revision_but_head_after_show_stat(wrp):
    """R1's third shape at the predicate: ``show --stat HEAD`` and no other
    revision (row 69's second term). The wall refuses a show of the state
    branch before the permit is read (the cells gr1 answer ``block``), so the
    break ``fw-gread-revision`` is held here, where the permit alone answers."""
    assert _r1_answer(wrp, "git -C {wt} show --stat HEAD") is True
    for text in ("git -C {wt} show --stat factory-artifacts",
                 "git -C {wt} show --stat main",
                 "git -C {wt} show --stat"):
        assert _r1_answer(wrp, text) is False, text


def test_r1_takes_a_call_whose_first_word_is_minus_c_alone(wrp):
    """R1's first-word test at the predicate: the call's first word is
    ``-C``. The wall refuses a call that names its work tree or its git
    folder by an option before the permit is read (the cells op1, op2, ow2
    and ow3 answer ``block``), so the break ``fw-r1-no-minus-c`` is held
    here, where the permit alone answers."""
    assert _r1_answer(wrp, "git -C {wt} status --short") is True
    for text in ("git --work-tree {wt} status --short",
                 "git --git-dir {wt} status --short"):
        assert _r1_answer(wrp, text) is False, text


@pytest.mark.skipif(not _HAS_TOKEN,
                    reason="on the base the look call answers none, both copies")
def test_no_operand_the_walls_cannot_see(wrp):
    """With the walls' own reader made to drop one operand of a look call,
    that call gets no decision (case v); the unpatched copy answers allow."""
    marks = _marks(wrp, "extended", "probe")
    command = f"cat {marks['wt']}/.gitignore"
    plain = _fire(wrp, wrp["launch"], command, "imp", "extended", Path(marks["root"]))
    assert plain == "allow", plain
    dropped = _fire(wrp, wrp["drop"], command, "imp", "extended", Path(marks["root"]))
    assert dropped == "none", dropped


def test_the_tool_read_text_really_runs(wrp):
    """`vsdd -C <root> config --json | head -n 5` runs, as the session's own
    path finds it, and prints the configuration's first lines (case vi); the
    other subcommands keep the prompt (the launcher answers none)."""
    import shutil as _shutil

    scope = "extended"
    root, worktree, _printed = wrp["built"][scope]
    plugin_bin = Path(helpers.PLUGIN / "bin")
    # uv alone bridged into a folder of the test's own (the round's notes:
    # never the real uv folder, which holds the person's own programs)
    bridge = wrp["tmp"] / "vsdd-path-bridge"
    bridge.mkdir(exist_ok=True)
    uv = _shutil.which("uv")
    assert uv, "uv is the plugin's own starter"
    (bridge / "uv").symlink_to(uv)
    environment = {"PATH": f"{plugin_bin}:{bridge}:/usr/bin:/bin",
                   "HOME": str(wrp["tmp"]),
                   "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run(
        ["sh", "-c", f"vsdd -C '{root}' config --json | head -n 5"],
        capture_output=True, text=True, env=environment, timeout=120)
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip(), done.stdout
    for form in (f"vsdd -C '{root}' status | head -n 5",
                 f"vsdd -C '{root}' validate --json | head -n 5",
                 f"{plugin_bin}/vsdd -C '{root}' config --json | head -n 5"):
        subprocess.run(["sh", "-c", form], capture_output=True,
                       text=True, env=environment, timeout=120)
        launcher = _fire(wrp, wrp["launch"], form, "imp", "extended", root)
        assert launcher == "none", (form, launcher)
    assert _shutil.which("vsdd", path=environment["PATH"]) == str(plugin_bin / "vsdd")


def test_the_open_ledger_cells(wrp):
    """n62 and n63: an open spike ledger entry, the spike row: no decision
    (G-WHO: not the spike row), where the silenced spike-bounds shows the
    caller gate's own answer."""
    scope = "extended"
    _root, _worktree, _second, spike, _forged = wrp["gm"][scope]
    marks = _marks(wrp, scope, "git-made")
    for cell_text, cwd in (("git -C {spike} status --short; git -C {spike} log -1 --format=%H", spike),
                           ("ls {wt}", spike)):
        command = _resolve(cell_text, marks)
        answer = _fire_gm(wrp, wrp["spikes"], command, "spk", marks["root"], cwd)
        assert answer == "none", (cell_text, answer)


def test_the_recorded_loopback_cell(wrp):
    """n68: with the port recorded (the stand-in copy), the curl alone is the
    base's loopback allow and the joined text stays none: G-READ is a
    positive list."""
    scope = "extended"
    marks = _marks(wrp, scope, "probe")
    root = wrp["built"][scope][0]
    alone = _fire(wrp, wrp["port"], f"curl -s http://127.0.0.1:{wrp['port_number']}/",
                  "demo", scope, Path(root))
    assert alone == "allow", alone
    joined = _fire(wrp, wrp["port"],
                   f"curl -s http://127.0.0.1:{wrp['port_number']}/ ; ls {{wt}}".replace("{wt}", marks["wt"]),
                   "demo", scope, Path(root))
    assert joined == "none", joined


def test_the_configured_command_with_a_new_token(wrp):
    """n69 to n71: a configured command whose own string holds `;` or the
    token: the plain form and the joined form get no decision, at both
    scopes."""
    for scope in SCOPES:
        root, worktree, printed = wrp["cc_semi"][scope]
        for text in ("{printed}", "{printed}; ls {wt}"):
            command = _resolve(text, {"printed": printed, "wt": str(worktree)})
            answer = _fire(wrp, wrp["launch"], command, "imp", scope, worktree)
            assert answer == "none", (scope, text, answer)
        root2, worktree2, printed2 = wrp["cc_drop"][scope]
        command = _resolve("{printed}", {"printed": printed2, "wt": str(worktree2)})
        answer = _fire(wrp, wrp["launch"], command, "imp", scope, worktree2)
        assert answer == "none", (scope, answer)


def test_file_forms_is_the_same_reading(world, monkeypatch):  # noqa: F811
    """The ride fix-tmp-permits-C1-4: the scratch fact reads the very forms
    write-scopes reads. ``_tmp_forms`` calls the public reader
    ``write_scopes.file_forms`` with the call's own ctx and answers by its
    forms — a recording stand-in proves both — and, for a `..` spelling, for
    a link, for a relative spelling and for a file of the plugin, through
    the permit and the wall with a non-empty ``CLAUDE_PLUGIN_ROOT``, the
    reader's forms are the wall's own reading. The round's breaks put a
    second spelling of one argument back into the public reader and turn
    this red."""
    from vsdd.hooks import paths
    from vsdd.hooks.model import Ctx
    from vsdd.rules import auto_allow, write_scopes

    _tmp, built = world
    root, worktree, _printed = built["extended"]
    plugin = _tmp / "standin-plugin"
    # the file link the `..`-over-a-link spelling reads (WR-walls-write-8):
    # made here, so the tie rests on this test's own world and not on the
    # fixture's
    stats = worktree / "src" / "stats.py"
    stats.parent.mkdir(parents=True, exist_ok=True)
    if not stats.exists():
        stats.write_text("value = 1\n", encoding="utf-8")
    flink = worktree / "flink"
    if flink.is_symlink():
        flink.unlink()
    flink.symlink_to(stats)
    targets = (
        f"{worktree}/src/../src/stats.py",  # a `..` spelling
        f"{worktree}/flink/../stats.py",    # a `..` over a file link (WR-walls-write-8)
        f"{worktree}/flink",                # a link
        f"{plugin}/py/../methods/tdd.md",   # a `..` spelling of a plugin file
        "src/../src/stats.py",              # a relative spelling
    )
    for target in targets:
        ctx = Ctx(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Write",
                "session_id": "wrp-ff",
                "cwd": str(worktree),
                "permission_mode": "default",
                "tool_input": {"file_path": target, "content": "x = 1\n"},
            },
            {"VSDD_FACTORY_ROOT": str(root),
             "CLAUDE_PLUGIN_ROOT": str(plugin)},
            "gate",
            str(root),
        )
        mine = write_scopes.file_forms(ctx)
        field = {"NotebookEdit": "notebook_path"}.get(ctx.tool, "file_path")
        value = ctx.tool_input.get(field)
        raw = value if isinstance(value, str) and value else None
        theirs = paths.forms_of(
            ctx.target_literal,
            ctx.project,
            where=ctx.cwd,
            plugin_root=ctx.env.get("CLAUDE_PLUGIN_ROOT", "") or "",
            raw=raw,
        )
        assert [(f.path, f.region) for f in mine] == [
            (f.path, f.region) for f in theirs
        ], target
        assert mine, target

    # the tie: _tmp_forms calls file_forms with the ctx and answers by its
    # forms — the stand-in's forms of a file under the temporary directory
    # are of region tmp and the fact answers True; its forms of a file of
    # the project answer False
    ticket = _tmp / "wrp-ff-ticket.txt"
    ticket.write_text("x = 1\n", encoding="utf-8")
    seen = []

    def recording_stand_in(ctx, _real=write_scopes.file_forms):
        seen.append(ctx)
        return _real(ctx)

    monkeypatch.setattr(write_scopes, "file_forms", recording_stand_in)
    ctx = Ctx(
        {
            "hook_event_name": "PreToolUse",
            "tool_name": "Write",
            "session_id": "wrp-ff",
            "cwd": str(worktree),
            "permission_mode": "default",
            "tool_input": {"file_path": str(ticket), "content": "x = 1\n"},
        },
        {"VSDD_FACTORY_ROOT": str(root), "CLAUDE_PLUGIN_ROOT": str(plugin)},
        "gate",
        str(root),
    )
    assert seen == []
    assert auto_allow._tmp_forms(ctx) is True, ticket
    assert seen == [ctx], seen
    assert auto_allow._tmp_forms(ctx) is True, ticket
    assert seen == [ctx, ctx], seen

    # and the wall's own side reads the same reader: write_scopes.check, for
    # a Write of a file of the plugin with a non-empty CLAUDE_PLUGIN_ROOT,
    # calls file_forms with the call's own ctx (fix-wave-read-permits-C2-1)
    wall_seen = []

    def wall_stand_in(wall_ctx, _real=write_scopes.file_forms):
        wall_seen.append(wall_ctx)
        return _real(wall_ctx)

    monkeypatch.setattr(write_scopes, "file_forms", wall_stand_in)
    wall_ctx = Ctx(
        {
            "hook_event_name": "PreToolUse",
            "tool_name": "Write",
            "session_id": "wrp-ff",
            "cwd": str(worktree),
            "permission_mode": "default",
            "tool_input": {"file_path": f"{plugin}/py/../methods/tdd.md",
                            "content": "x = 1\n"},
        },
        {"VSDD_FACTORY_ROOT": str(root), "CLAUDE_PLUGIN_ROOT": str(plugin)},
        "gate",
        str(root),
    )
    assert wall_seen == []
    write_scopes.check(wall_ctx, None)
    assert wall_seen == [wall_ctx], wall_seen

    # and the fact answers False when the stand-in's forms are no tmp forms
    def outside_stand_in(inner_ctx):
        return paths.forms_of(
            "/etc/hosts", inner_ctx.project, where=inner_ctx.cwd,
            plugin_root=inner_ctx.env.get("CLAUDE_PLUGIN_ROOT", "") or "")

    monkeypatch.setattr(write_scopes, "file_forms", outside_stand_in)
    assert auto_allow._tmp_forms(ctx) is False, ctx
