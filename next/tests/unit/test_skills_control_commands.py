"""Package K1 unit: the lines of the four skill files run as the main
session runs them (plan ``rewrite/plans/widen/wave-3/skills-control.md``
sections 2, 7).

- W1/W2 the status skill: `vsdd status` and `--fix` as printed, the note
  line, the refusals of a project with no state and of a 201-character note;
- W3 the drive and decide skills: the driver flag's journey through a pause,
  the typed decide through the real hook, the resume, the off;
- W4 the Workflow call of the drive table, permitted at scope `core`;
- W5 the setup skill: one case a condition, in a project whose path holds a
  space and an é, the import's `planned` on a mounted pre-1.0 project, the
  label mount of a fresh clone;
- W6 the doctor lines the setup skill names and the shim under the test's
  HOME; the offers: the settings Write accepted, then blocked with
  `disableAllHooks`; the architect dispatch with the plan's prompt P1;
- B1 the person-only lines; B2 the hub stop;
- the measurement: every `sh` line's gate answer (allow, ask, deny) through
  the full registry, the main session the caller, and the ask clause beside
  each answered-ask line.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.unit import importer_layouts, story_ready
from tests.unit import test_skills_control_support as KS
from tests.unit._repo import set_keys
from vsdd.cli import dispatch

CYCLE = "c-1"
SESSION = "s-1"

ALL_LINES = [
    "vsdd status",
    "vsdd status --fix",
    "vsdd status --json",
    "vsdd note 'Keep reviews under 400 lines, é included.'",
    "vsdd driver on",
    "vsdd driver pause spec.S-9.01",
    "vsdd driver off",
    "vsdd repos scan --list",
    "vsdd init --auto-allow core",
    "vsdd init --auto-allow core --hub web=../web",
    "vsdd init",
    "vsdd init --label 'Ada laptop'",
    "vsdd init --remote origin",
    "vsdd init --remote origin --label 'Ada laptop'",
    "vsdd import --dry-run",
    "vsdd config --json",
    "vsdd doctor",
    "vsdd doctor --install-shim",
]

ALLOWED_AT_OFF = ("vsdd status", "vsdd status --json", "vsdd config --json")

# the setup skill's hub line, which the gate answers ask as a session types
# it (filled with one member): its owner and ask-clause carrier is the
# skill's placeholder form, whose fill names it (ORCH-1201)
FILLED_OWNER = {
    "vsdd init --auto-allow core --hub web=../web":
        "vsdd init --auto-allow core --hub <members>",
}


def _vsdd(root, *words, tty=False, env=None):
    """One in-process run of the real dispatcher; (exit, payload-or-{})."""
    out, err = __import__("io").StringIO(), __import__("io").StringIO()
    environ = env if env is not None else KS._environment(root)
    code = dispatch.main(
        ["-C", str(root), *words, "--json"], stdout=out, stderr=err,
        stdin_tty=tty, environ=environ,
    )
    text = out.getvalue()
    data = json.loads(text) if text.strip() else {}
    return code, data


def _git(root, *words):
    subprocess.run(
        ["git", *words], cwd=str(root), capture_output=True, text=True, check=True
    )


@pytest.fixture()
def ready(tmp_path):
    """A story-ready project whose path holds a space and an é."""
    return story_ready.make_project(tmp_path / "pro j é")


# ---------------------------------------------------------------------------
# W1: the status skill


def test_status_ready_fix_and_none(ready, tmp_path):
    code, err, sh_code, out, verdict = KS.as_main(ready, "vsdd status")
    assert (code, verdict) == (0, "allow"), (err, out)
    assert sh_code == 0
    assert "Next" in out, out[-500:]

    code, err, sh_code, out, verdict = KS.as_main(ready, "vsdd status --fix")
    assert (code, verdict) == (0, "ask"), (err,)
    assert sh_code == 0, out[-500:]

    # a project with no state: exit 2 naming the setup skill
    none_root = tmp_path / "no state é"
    none_root.mkdir()
    _git(none_root, "init", "-q")
    proc = KS.run_sh(none_root, "vsdd status")
    assert proc.returncode == 2, proc.stdout[-300:]
    assert "/vsdd-factory:setup" in proc.stdout + proc.stderr, (proc.stdout[-300:], proc.stderr[-300:])


def test_status_legacy_is_exit_1(tmp_path):
    root = importer_layouts.legacy_project(tmp_path)
    proc = KS.run_sh(root, "vsdd status")
    assert proc.returncode == 1, proc.stdout[-300:]
    combined = proc.stdout + proc.stderr
    assert "/vsdd-factory:setup" in combined, combined[-300:]


def test_status_unmounted_is_exit_1(tmp_path):
    """W1's unmounted case: a clone that holds the state branch it has not
    mounted answers exit 1 with condition unmounted."""
    from vsdd.state.mount import STATE_BRANCH

    origin = tmp_path / "origin é.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    base = tmp_path / "base é"
    base.mkdir()
    _git(base, "init", "-q")
    _git(base, "config", "user.email", "base@example.com")
    _git(base, "config", "user.name", "Base")
    code, data = _vsdd(base, "init", "--auto-allow", "core")
    assert code == 0, data
    _git(base, "remote", "add", "origin", str(origin))
    _git(base, "push", "-q", "origin", STATE_BRANCH)
    clone = tmp_path / "clone é"
    subprocess.run(
        ["git", "clone", "-q", str(origin), str(clone)], check=True, capture_output=True
    )
    _git(clone, "config", "user.email", "clone@example.com")
    _git(clone, "config", "user.name", "Clone")
    code, data = _vsdd(clone, "status", "--json")
    assert code == 1 and data.get("condition") == "unmounted", (code, data)
    proc = KS.run_sh(clone, "vsdd status")
    assert proc.returncode == 1, (proc.stdout[-300:], proc.stderr[-300:])
    assert "not mounted" in proc.stdout + proc.stderr, proc.stdout[-300:]


def _sh(root: Path, line: str):
    proc = KS.run_sh(root, line)
    return proc.returncode, proc.stdout + proc.stderr


# ---------------------------------------------------------------------------
# W2: the note


def test_note_stored_whole_and_cap(ready):
    line = "vsdd note 'Keep reviews under 400 lines, é included.'"
    _code, err, sh_code, out, verdict = KS.as_main(ready, line)
    assert verdict == "ask"
    assert sh_code == 0, (out, err)
    stored = _notes(ready)
    assert "Keep reviews under 400 lines, é included." in stored, stored

    long_note = "vsdd note '%s'" % ("x" * 201)
    _code, err, sh_code, out, _verdict = KS.as_main(ready, long_note)
    assert sh_code == 1, (out, err)
    assert "200" in out or "200" in err, (out[-300:], err[-300:])
    remedy = "vsdd note 'x'"
    _code, _err, sh_code, out, _verdict = KS.as_main(ready, remedy)
    assert sh_code == 0, out
    assert "x" in _notes(ready)


def _notes(root) -> str:
    from vsdd.state import notes as notes_module

    return json.dumps(notes_module.notes_list(root), ensure_ascii=False)


# ---------------------------------------------------------------------------
# W3: drive and decide


def test_drive_loop_and_decide_resume(ready):
    flag = _flag(ready)
    assert flag.get("state", "") in ("", "off"), flag

    _code, err, sh_code, out, verdict = KS.as_main(ready, "vsdd driver on")
    assert (sh_code, verdict) == (0, "ask"), (out, err)
    assert _flag(ready).get("state") == "on"

    _code, err, sh_code, out, _verdict = KS.as_main(ready, "vsdd status --json")
    assert sh_code == 0
    payload = json.loads(out)
    assert "next" in payload, payload

    # the route's real next objects fit drive's table rows (3.5)
    from vsdd.state.route import next_step as route_next

    assert KS.row_of(route_next(ready)) == 1, route_next(ready)
    assert KS.row_of({"kind": "workflow", "command": "Wave", "args": {}}) == 5
    assert KS.row_of({"kind": "workflow", "command": "story.js", "args": {}}) == 5
    assert KS.row_of({}) == 5

    # opened as the product opens a spec decision: no subject, so the
    # record carries the place key (T-ORDER)
    from vsdd.state.decisions import decision_open as _store_open

    opened = _store_open(ready, cycle=CYCLE, kind="spec", packet="# spec")
    ident = str(opened["id"])

    _code, err, sh_code, out, verdict = KS.as_main(ready, f"vsdd driver pause {ident}")
    assert (sh_code, verdict) == (0, "ask"), (out, err)
    paused = _flag(ready)
    assert paused.get("state") == "paused" and paused.get("at") == ident, paused

    # the second status --json of the human-with-ids row: the decision and
    # its packet are in that reply (D7: step 2's reply predates the run)
    _code, _err, sh_code, out, _verdict = KS.as_main(ready, "vsdd status --json")
    assert sh_code == 0
    second = json.loads(out)
    packets = {row["id"]: str(row.get("packet", "")) for row in second.get("decisions", [])}
    assert ident in packets and packets[ident], (ident, second.get("decisions"))
    # ORCH-107: the state — the cycle's own spec decision `spec.S-9.01` open,
    # no earlier row matching — answers the last row, human with the ids
    # (row 2), where the base's guard held (row 3, human without ids).
    assert KS.row_of(second.get("next", {})) == 2, second.get("next")
    # the ids are the row's own answer, the story's id and no other (the
    # sync of ORCH-194: row 16's qualified spelling must not pass for it)
    assert second.get("next", {}).get("args", {}).get("decisions") == [ident], (
        second.get("next"))

    context = _typed_decide(ready, ident, "approve variant=B")
    assert "The driver was paused at this decision." in context, context

    _code, _err, sh_code, out, _verdict = KS.as_main(ready, "vsdd driver on")
    assert sh_code == 0
    assert _flag(ready).get("state") == "on"

    _code, _err, sh_code, out, _verdict = KS.as_main(ready, "vsdd driver off")
    assert sh_code == 0
    after = _flag(ready)
    assert after.get("state", "") in ("", "off"), after


def _flag(root) -> dict:
    from vsdd.state.driver import driver_read

    return driver_read(root)


def _typed_decide(root, ident: str, choice: str) -> str:
    """The typed decide through the real hook: the context the model gets."""
    from vsdd.hooks import registry

    row = next(entry for entry in registry.RULES if entry.id == "decisions")
    payload = {
        "hook_event_name": "UserPromptExpansion",
        "session_id": SESSION,
        "cwd": str(root),
        "permission_mode": "default",
        "expansion_type": "slash_command",
        "command_name": "vsdd-factory:decide",
        "command_args": f"{ident} {choice}",
        "prompt": f"/vsdd-factory:decide {ident} {choice}",
    }
    code, out, err = helpers.run_hook(payload, "gate", entries=(row,), env=base_env(root))
    assert code == 0, (code, err, out)
    return json.dumps(json.loads(out))


# ---------------------------------------------------------------------------
# W4: the Workflow call


def test_workflow_call_permitted_at_core(ready):
    config = ready / ".factory" / "factory.toml"
    text = config.read_text(encoding="utf-8")
    assert text.count("[hooks.rules.auto-allow]") == 1
    config.write_text(text.replace('scope = "off"', 'scope = "core"'), encoding="utf-8")
    payload = helpers.payload("PreToolUse/auto-allow-workflow.json")
    payload["cwd"] = str(ready)
    payload["tool_input"] = {"name": "vsdd-factory:story", "args": {}}
    code, out, err = helpers.run_hook(payload, "gate", env=base_env(ready))
    assert code == 0, (out, err)
    decision = json.loads(out)["hookSpecificOutput"]["permissionDecision"]
    assert decision == "allow", (out, err)

    with_script = dict(payload["tool_input"])
    with_script["script"] = "/tmp/elsewhere.js"
    payload["tool_input"] = with_script
    code, out, err = helpers.run_hook(payload, "gate", env=base_env(ready))
    assert code == 0, (out, err)
    body = json.loads(out)["hookSpecificOutput"] if out.strip() else {}
    assert body.get("permissionDecision") != "allow", (out, err)


# ---------------------------------------------------------------------------
# W5: the setup skill, a case a condition


def test_setup_conditions(tmp_path):
    root = tmp_path / "pro j é"
    root.mkdir()
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "config", "user.name", "Test")

    # no state: the scope question answered, init creates and mounts
    code, data = _vsdd(root, "init", "--auto-allow", "core")
    assert code == 0, data
    assert data["state"] == "ready" and data["created"] is True, data

    # ready: init again changes nothing here
    code, data = _vsdd(root, "init")
    assert code == 0, data
    assert data["created"] is False, data

    # the scope the skill shows is the scope the configuration carries
    code, config = _vsdd(root, "config", "--json")
    assert code == 0
    scope = _scope_of(config)
    assert scope == "core", config

    # legacy: the import dry run plans
    legacy = importer_layouts.legacy_project(tmp_path)
    code, data = importer_layouts.run_import(legacy, "--dry-run", tty=True)
    assert code == 0, data
    assert data["state"] == "planned", data


def _scope_of(config) -> str:
    hooks = config.get("config", {}).get("hooks", {})
    return str(hooks.get("rules", {}).get("auto-allow", {}).get("scope", ""))


#: The words the setup steps name that are not keys of the replies: the
#: condition and state values, the commands the steps read beside the reply,
#: and one literal answer. The list is closed (WR-skills-control-6): a
#: backticked snake-case word outside it must be a key of the step's reply,
#: so renaming a key in a step fails test_setup_keys_are_the_replies.
VALUE_WORDS = frozenset({
    # the values of `condition` (step 2) and of the import's and init's state
    "none", "unmounted", "legacy", "ready", "partial", "blocked",
    # the program's own name, read in step 6
    "vsdd",
    # the commands beside the replies that steps 8 and 2 read
    "init", "config",
    # a check's literal answer, named in step 8
    "ok",
})


def _step_text(name: str, number: int) -> str:
    _front, body = KS.skill(name)
    for step in _steps_and_rows(body):
        if step.startswith(f"{number}."):
            return step
    raise AssertionError(f"{name}: no step {number}")


def _assert_step_names_reply_keys(number: int, step: str, *replies) -> None:
    """The closed rule (WR-skills-control-6): every backticked snake-case
    word of the step is a key of one of the step's measured replies, or a
    word of VALUE_WORDS. There is no third shelf: a renamed key fails."""
    keys: set[str] = set()
    for reply in replies:
        keys.update(reply)
    unknown = sorted(
        word for word in set(re.findall(r"`([a-z_]+)`", step))
        if word not in keys and word not in VALUE_WORDS
    )
    assert not unknown, (number, unknown)


def test_setup_keys_are_the_replies(ready, tmp_path):
    """Tc::setup, the keys, closed: every backticked snake-case word of steps
    2, 5, 6 and 8 is a key of that step's measured reply or a word of
    VALUE_WORDS; `condition` is asserted for legacy and ready as for none and
    unmounted; the session's blocked import --dry-run is fail closed
    (ORCH-195: no key, no terminal), its reply names the withheld count in
    `next` and the step names it (the plan's breaks, renaming
    `unclassed_count`, `condition` or `next` in setup, each fail a leg); step
    5 is judged against its own two init replies, so renaming `team` in step
    5 fails a leg too."""
    # none: exit 2 with no condition (step 2 counts it as none)
    none_root = tmp_path / "none é"
    none_root.mkdir()
    _git(none_root, "init", "-q")
    _git(none_root, "config", "user.email", "test@example.com")
    _git(none_root, "config", "user.name", "Test")
    code, data = _vsdd(none_root, "status", "--json")
    assert code == 2 and "condition" not in data, (code, data)

    # step 2 names `condition` and the five values of the condition
    step2 = _step_text("setup", 2)
    for word in ("condition", "none", "unmounted", "legacy", "ready", "partial"):
        assert f"`{word}`" in step2, word

    # ready: the condition, and the keys step 8 names are keys of init's reply
    code, ready_status = _vsdd(ready, "status", "--json")
    assert code == 0 and ready_status.get("condition") == "ready", ready_status
    code, init_reply = _vsdd(ready, "init")
    assert code == 0 and init_reply.get("state") == "ready", init_reply
    step8 = _step_text("setup", 8)
    for key in ("detected", "undetected", "checks", "unclassed", "unclassed_count", "leftovers"):
        assert f"`{key}`" in step8, key
    _assert_step_names_reply_keys(8, step8, init_reply)
    code, config = _vsdd(ready, "config", "--json")
    assert code == 0 and "config" in config, config

    # legacy: the condition of status --json, then the keys step 6 names are
    # keys of import --dry-run's planned reply. The session's call carries
    # no key (no factory.toml, no marker: D24) and is no terminal, so it is
    # fail closed (ORCH-195): the step names the lists that still carry
    # something to show -- counts, worktrees, report -- and the withheld
    # sentence of `next`, and tells the person their own terminal names the
    # files. left_out, nonconforming and not_imported are no longer named:
    # every entry of theirs a session is shown carries a digest where a
    # path stood, and a list shown as digests alone is nothing to show.
    legacy = importer_layouts.legacy_project(tmp_path / "legacy é")
    code, legacy_status = _vsdd(legacy, "status", "--json")
    assert code == 1 and legacy_status.get("condition") == "legacy", legacy_status
    code, planned = _vsdd(legacy, "import", "--dry-run")
    assert code == 0 and planned.get("state") == "planned", planned
    assert "withheld" in planned["next"], planned["next"]
    step6 = _step_text("setup", 6)
    for key in ("counts", "worktrees", "report"):
        assert f"`{key}`" in step6, key
    assert "`blocked`" in step6 and "`next`" in step6, step6

    # a blocked import --dry-run: an uncommitted file in the legacy project's
    # mounted state; the reply names it and step 6 names the key
    blocked = importer_layouts.legacy_project(tmp_path / "blocked é")
    (blocked / ".factory" / "extra-old.md").write_text("uncommitted\n", encoding="utf-8")
    code, blocked_reply = _vsdd(blocked, "import", "--dry-run")
    assert code == 1 and blocked_reply.get("state") == "blocked", blocked_reply
    assert blocked_reply.get("uncommitted"), blocked_reply
    _assert_step_names_reply_keys(6, step6, planned, blocked_reply)

    # a clone that joins by two remotes: step 5's unmounted reply lists remotes
    from vsdd.state.mount import STATE_BRANCH

    origin = tmp_path / "origin é.git"
    other = tmp_path / "other é.git"
    for bare in (origin, other):
        subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    base = tmp_path / "base é"
    base.mkdir()
    _git(base, "init", "-q")
    _git(base, "config", "user.email", "base@example.com")
    _git(base, "config", "user.name", "Base")
    code, data = _vsdd(base, "init", "--auto-allow", "core")
    assert code == 0, data
    _git(base, "remote", "add", "origin", str(origin))
    _git(base, "remote", "add", "upstream", str(other))
    _git(base, "push", "-q", "origin", STATE_BRANCH)
    _git(base, "push", "-q", "upstream", STATE_BRANCH)
    clone = tmp_path / "clone é"
    subprocess.run(
        ["git", "clone", "-q", str(origin), str(clone)], check=True, capture_output=True
    )
    _git(clone, "config", "user.email", "clone@example.com")
    _git(clone, "config", "user.name", "Clone")
    _git(clone, "remote", "add", "upstream", str(other))
    _git(clone, "fetch", "-q", "upstream")
    code, unmounted_init = _vsdd(clone, "init", "--label", "Ada laptop")
    assert code == 1 and unmounted_init.get("state") == "unmounted", (code, unmounted_init)
    assert unmounted_init.get("remotes"), unmounted_init
    step5 = _step_text("setup", 5)
    assert "`remotes`" in step5 and "`state`" in step5 and "`notice`" in step5 \
        and "`team`" in step5, step5
    code, data = _vsdd(clone, "status", "--json")
    assert code == 1 and data.get("condition") == "unmounted", (code, data)
    _assert_step_names_reply_keys(2, step2, ready_status, legacy_status, data)

    # the mounted reply of the same step carries notice and team
    code, mounted = _vsdd(clone, "init", "--remote", "origin", "--label", "Ada laptop")
    assert code == 0 and mounted.get("state") == "ready", mounted
    assert mounted.get("notice") and mounted.get("team"), mounted
    # step 5 is judged against its own two init replies, never against the
    # status reply standing in for the unmounted one (WR-skills-control-6 c)
    _assert_step_names_reply_keys(5, step5, unmounted_init, mounted)


def test_setup_mounts_fresh_clone(tmp_path):
    """A fresh clone whose remote holds the state: `init --label` mounts."""
    from vsdd.state.mount import STATE_BRANCH

    origin = tmp_path / "origin é.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    base = tmp_path / "base é"
    base.mkdir()
    _git(base, "init", "-q")
    _git(base, "config", "user.email", "base@example.com")
    _git(base, "config", "user.name", "Base")
    code, data = _vsdd(base, "init", "--auto-allow", "core")
    assert code == 0, data
    _git(base, "remote", "add", "origin", str(origin))
    _git(base, "push", "-q", "origin", STATE_BRANCH)

    clone = tmp_path / "clone é"
    subprocess.run(
        ["git", "clone", "-q", str(origin), str(clone)], check=True, capture_output=True
    )
    _git(clone, "config", "user.email", "clone@example.com")
    _git(clone, "config", "user.name", "Clone")
    code, data = _vsdd(clone, "init", "--remote", "origin", "--label", "Ada laptop")
    assert code == 0, data
    assert data["state"] == "ready", data
    assert "notice" in data and "remotes" in data and "team" in data, data


def test_setup_outside_a_repository(tmp_path):
    bare = tmp_path / "bare é"
    bare.mkdir()
    code, _data = _vsdd(bare, "status")
    assert code == 2
    code, _data = _vsdd(bare, "init")
    assert code == 2


# ---------------------------------------------------------------------------
# W6: doctor and the offers


def test_doctor_lines_and_shim(ready, tmp_path):
    set_keys(ready, "delivery", mode="pr")
    home = tmp_path / "home é"
    home.mkdir()
    env = KS._environment(ready)
    env["HOME"] = str(home)
    code, data = _vsdd(ready, "doctor", "--json", env=env)
    assert code in (0, 1), data
    lines = {(row["id"], row["status"]) for row in data["checks"]}
    ids = {row["id"] for row in data["checks"]}
    for wanted in ("delivery.mode", "delivery.branches", "project.storybook",
                   "machine.attribution", "machine.shim"):
        assert any(one == wanted or one.startswith(wanted + ".") for one in ids), wanted
    # no host tool on the path: the branch lines are unmeasured, never silent
    assert any(the_id.startswith("delivery.branches") and status == "unmeasured"
               for the_id, status in lines), lines

    code, data = _vsdd(ready, "doctor", "--install-shim", "--json", env=env)
    assert code == 0, data
    install = data.get("shim") or {}
    target = str(install.get("path", ""))
    assert target and str(home) in target, (data, str(home))
    assert (home / ".local" / "bin" / "vsdd").is_file()


def test_offer_settings_write_and_architect_dispatch(ready):
    settings = ready / ".claude" / "settings.json"
    settings.parent.mkdir(exist_ok=True)
    good = {"attribution": {"commit": "", "pr": ""}}
    payload = helpers.payload("PreToolUse/gate-guard-write.json")
    payload["cwd"] = str(ready)
    payload["tool_input"] = {"file_path": str(settings), "content": json.dumps(good)}
    code, _out, err = helpers.run_hook(payload, "gate", env=base_env(ready))
    assert code == 0, err

    blocked = {"attribution": {"commit": "", "pr": ""}, "disableAllHooks": True}
    payload["tool_input"] = {"file_path": str(settings), "content": json.dumps(blocked)}
    code, _out, err = helpers.run_hook(payload, "gate", env=base_env(ready))
    assert code == 10, err
    assert "gate-guard/" in err, err

    # the architect dispatch: the agent file and method file are there, the
    # prompt of setup step 11(c) passes as the main session's Agent call
    agent = (KS.PLUGIN / "agents" / "architect.md").read_text(encoding="utf-8")
    assert "conventions" in agent
    assert (KS.PLUGIN / "methods" / "conventions.md").is_file()
    assert (KS.PLUGIN / "templates" / "project-conventions.md").is_file()
    assert (KS.PLUGIN / "templates" / "review-rules.md").is_file()

    prompt = "\n".join([
        "Method: conventions.",
        "Project directory: /tmp/pro j é.",
        "Architecture directory: /tmp/pro j é/.factory/specs/architecture.",
        "Task: copy the build conventions of /tmp/pro j é/CLAUDE.md into "
        "conventions.md, leave CLAUDE.md as it is, and list in your summary each "
        "line you copied.",
        "This is an on-demand task: no change request, delta record, outline, "
        "findings or closing command is given.",
    ])
    payload = helpers.payload("PreToolUse/walls-read-agent.json")
    payload.pop("agent_type", None)
    payload["cwd"] = str(ready)
    payload["session_id"] = SESSION
    payload["tool_input"] = {"subagent_type": "vsdd-factory:architect", "prompt": prompt}
    code, _out, err = helpers.run_hook(payload, "gate", env=base_env(ready))
    assert code == 0, err


# ---------------------------------------------------------------------------
# B1: the person-only lines


def test_person_only_lines(ready):
    for line in ("vsdd import --auto-allow core", "vsdd decide spec approve"):
        payload = helpers.payload("PreToolUse/bash-main.json")
        payload["cwd"] = str(ready)
        payload["tool_input"] = {"command": line}
        code, _out, err = helpers.run_hook(payload, "gate", env=base_env(ready))
        assert code == 10, (line, err)
        assert "person_only" in err, (line, err)

    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(ready)
    payload["tool_input"] = {"command": "vsdd import --dry-run"}
    code, _out, err = helpers.run_hook(payload, "gate", env=base_env(ready))
    assert code == 0, err


def test_person_import_runs_and_launcher_form(tmp_path):
    legacy = importer_layouts.legacy_project(tmp_path / "one")
    code, data = importer_layouts.run_import(legacy, "--auto-allow", "core", tty=True)
    assert code == 0, data

    fresh = importer_layouts.legacy_project(tmp_path / "two")
    env = KS._environment(fresh)
    env["CLAUDE_PLUGIN_ROOT"] = str(KS.PLUGIN)
    proc = subprocess.run(
        ['sh', '-c', '"${CLAUDE_PLUGIN_ROOT}/bin/vsdd" import --dry-run'],
        cwd=str(fresh), env=env, capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, proc.stdout[-300:]
    assert json.loads(proc.stdout)["state"] in ("planned", "blocked"), proc.stdout


# ---------------------------------------------------------------------------
# B2: the hub stop


def _project_files(root) -> dict:
    """The listing test_hub_scan_stops holds either side of the refused scan: the project's own
    tree outside `.git` and `.factory/local/` and the hook's own event log (`VSDD_EVENTS_DIR`);
    of `.git` what a scan could move and git does not change by itself: the directory, `HEAD`, the
    worktrees' names, every ref by name and value, loose or packed; git's own transients
    (objects/, gc.pid, logs/) left out (ORCH-623)."""
    listed: dict = {}
    # the hook's own event log (runner.slow under load) is not the scan's doing:
    # the test environment points VSDD_EVENTS_DIR inside the project, today at
    # <project>/events (tests/hooks/test_runner.py::base_env)
    try:
        events_rel = str(Path(base_env(root)["VSDD_EVENTS_DIR"]).relative_to(root))
    except ValueError:
        events_rel = ""  # the event log lies outside the project: nothing to skip
    for path in sorted(root.rglob("*")):
        rel = str(path.relative_to(root))
        if rel == ".git" or rel.startswith(".git/"):
            continue
        # the hook's own caller-marker store is not the scan's doing
        if rel.startswith(".factory/local/"):
            continue
        if events_rel and (rel == events_rel or rel.startswith(events_rel + "/")):
            continue
        listed[rel] = None

    git = root / ".git"
    listed[".git"] = None
    head = git / "HEAD"

    # every ref by name and what it points at, however git stores it: git moves
    # a ref's line between a loose file under refs/ and packed-refs by itself
    # (gc, pack-refs) while the ref itself has not moved.
    values: dict = {}
    packed = git / "packed-refs"
    if packed.is_file():
        for line in packed.read_text(encoding="utf-8", errors="surrogateescape").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("^"):
                continue
            value, _, name = line.partition(" ")
            values[name] = value
    loose = git / "refs"
    if loose.is_dir():
        for path in sorted(loose.rglob("*")):
            # a name ending '.lock' is no ref (git check-ref-format: no
            # component of a ref's path may end '.lock'): the lock files git
            # writes and removes under refs/ are its own transients
            if path.is_file() and not any(
                part.endswith(".lock") for part in path.relative_to(loose).parts
            ):
                values[f"refs/{path.relative_to(loose)}"] = path.read_text(
                    encoding="utf-8", errors="surrogateescape"
                ).strip()

    listed[".git/HEAD"] = (
        head.read_text(encoding="utf-8", errors="surrogateescape")
        if head.is_file() else None
    )
    for name, value in sorted(values.items()):
        listed[f".git/ref {name}"] = value

    worktrees = git / "worktrees"
    if worktrees.is_dir():
        for path in sorted(worktrees.iterdir()):
            listed[f".git/worktrees/{path.name}"] = None
    return listed


def test_hub_scan_stops(ready):
    before = _project_files(ready)
    _code, err, sh_code, out, _verdict = KS.as_main(ready, "vsdd repos scan --list")
    assert sh_code == 0, out[-300:]
    assert _project_files(ready) == before


# ---------------------------------------------------------------------------
# the measurement of every sh line


def test_gate_answers_of_every_line(ready):
    verdicts = KS.answers(ready, ALL_LINES)
    for line in ALL_LINES:
        expected = "allow" if line in ALLOWED_AT_OFF else "ask"
        assert verdicts[line] == expected, (line, verdicts[line])

    # the setup skill's hub line as a session types it (the placeholder
    # filled with one member) is one plain call of the tool and is asked;
    # the unfilled placeholder form is no plain call and the gate guard
    # refuses it not_alone (ORCH-1201, way (A))
    unfilled = "vsdd init --auto-allow core --hub <members>"
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(ready)
    payload["tool_input"] = {"command": unfilled}
    hook_code, out, err = helpers.run_hook(payload, "gate", env=base_env(ready))
    assert hook_code != 0, (unfilled, err)
    assert "gate-guard/not_alone" in err + out, (unfilled, err + out)

    # a line answered ask says in its step that it asks for the person's
    # approval: the numbered step or table row that names the line carries
    # the clause, never the file's intro (ORCH-41 a)
    owners = _line_owners()
    for line in ALL_LINES:
        if verdicts[line] != "ask":
            continue
        # the filled hub line's owner is the skill's placeholder form's: the
        # lookup is strict, no line is skipped silently (ORCH-1201)
        key = KS.fill(FILLED_OWNER.get(line, line), root="")
        for name in sorted(owners[key]):
            missing = _clause_missing(name, key)
            assert not missing, (line, name, missing)


def _line_owners() -> dict[str, set[str]]:
    owners: dict[str, set[str]] = {}
    for name in KS.NAMES:
        _front, body = KS.skill(name)
        for line in KS.blocks(body, "sh"):
            owners.setdefault(KS.fill(line, root=""), set()).add(name)
    return owners


def _steps_and_rows(body: str) -> list[str]:
    """The numbered steps and the table rows of a skill body, each as one
    text; the fenced blocks are taken out first."""
    out: list[str] = []
    current: str | None = None
    for line in KS.body_less_blocks(body).split("\n"):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            current = None
            continue
        if re.match(r"^\d+\.\s", stripped) or stripped.startswith("|"):
            if current:
                out.append(current)
            current = stripped
        elif current is not None:
            current = f"{current} {stripped}"
    if current:
        out.append(current)
    return out


def _block_intros(body: str) -> list[tuple[str, list[str]]]:
    """For each fenced block, the paragraph immediately above it and the
    block's own lines."""
    out: list[tuple[str, list[str]]] = []
    paragraph: list[str] = []
    above: list[str] = []
    inner: list[str] = []
    inside = False
    for line in body.split("\n"):
        stripped = line.strip()
        if stripped.startswith("```"):
            if inside:
                out.append((" ".join(above[-1:]), inner))
                inner, inside = [], False
            else:
                if paragraph:
                    above.append(" ".join(paragraph))
                    paragraph = []
                inside = True
            continue
        if inside:
            if stripped:
                inner.append(stripped)
            continue
        if stripped:
            paragraph.append(stripped)
        elif paragraph:
            above.append(" ".join(paragraph))
            paragraph = []
    return out


def _clause_missing(name: str, line: str, body: str | None = None) -> str:
    """Empty when the step or row naming the ask line carries the ask
    clause. The paragraph introducing a block is the carrier only in a file
    with no numbered step or table row at all (`decide`): in a file with
    steps, an ask line that no step or row names is itself a failure, and
    the intro — which always holds the clause — never answers for it
    (WR-skills-control-3). A step or row names a line only when it holds
    the line's whole placeholder form as one backticked span: a prefix of
    the line, shared with a longer line a step does name, names nothing
    (WR-skills-control-C2-1)."""
    if body is None:
        _front, body = KS.skill(name)
    raws = [raw for raw in KS.blocks(body, "sh") if KS.fill(raw, root="") == line]
    if not raws:
        return f"{name} holds no sh line for {line}"
    steps = _steps_and_rows(body)
    if not steps:
        for intro, inner in _block_intros(body):
            if any(raw in inner for raw in raws):
                if KS.ASK_CLAUSE not in KS.fold(intro):
                    return f"no ask clause in the paragraph introducing the block of {line!r}"
                return ""
        return f"no block of {name} holds {line!r}"
    carriers: list[str] = []
    for raw in raws:
        wanted = KS.fold(raw)
        for step in steps:
            held = {KS.fold(span) for span in re.findall(r"`([^`]+)`", step)}
            if wanted in held and step not in carriers:
                carriers.append(step)
    if carriers:
        for step in carriers:
            if KS.ASK_CLAUSE not in KS.fold(step):
                return f"no ask clause in the step naming the line: {step[:80]}"
        return ""
    return f"no numbered step or table row names {line!r} in {name}"


def test_ask_clause_break_stub_step_gets_reported():
    """WR-skills-control-3's break: with status's step 2 written back as a
    stub that names no line, the check reports the line even though the
    block's intro paragraph carries the clause."""
    _front, body = KS.skill("status")
    stubbed = "\n".join(
        "2. Run the line." if line.startswith("2. ") else line for line in body.split("\n")
    )
    assert stubbed != body
    assert _clause_missing("status", "vsdd status --fix", stubbed), "stub step 2 not reported"
    assert not _clause_missing("status", "vsdd status --fix", body)


def test_ask_clause_breaks_pin_the_whole_span_rule():
    """WR-skills-control-C2-1's breaks: a step written back as 'Run the
    line.' is answered for by no other step, though a step beside it names a
    longer line that shares its leading words (setup step 11 names
    `vsdd doctor --install-shim`; drive's rows name `vsdd driver pause
    <decision id>` and `vsdd driver off`)."""
    for name, number, line in (
        ("setup", 9, "vsdd doctor"),
        ("drive", 1, "vsdd driver on"),
    ):
        _front, body = KS.skill(name)
        stubbed = "\n".join(
            f"{number}. Run the line." if one.startswith(f"{number}. ") else one
            for one in body.split("\n")
        )
        assert stubbed != body
        assert _clause_missing(name, line, stubbed), f"stub step {number} not reported"
        assert not _clause_missing(name, line, body)
