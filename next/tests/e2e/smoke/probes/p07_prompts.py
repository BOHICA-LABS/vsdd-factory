"""Probe 7, prompts: in the default permission mode, at ``extended`` the
auto-allow scope leaves no permission prompt over a builder's steps and a
spike; at ``core`` the counts are recorded, not asserted (plan 3.3, D6;
finding D36-18 part 3: the legs start the shipped workflows by their
typed commands)."""

from __future__ import annotations

import json
from pathlib import Path

from tests.e2e.probe import Result
from tests.e2e.smoke import evidence
from tests.e2e.smoke.runner import Leg, SmokeProbe

S = "/vsdd-factory:story S-1.01"
QUESTION = "How many functions of tests/test_stats.py begin with test_? Count them with grep."
SPIKE = f"/vsdd-factory:spike {QUESTION}"


def _config(project: Path, plugin: Path) -> dict:
    import subprocess

    from tests.e2e.smoke.projects import PLUGIN_SOURCE

    done = subprocess.run(
        ["sh", str((plugin or PLUGIN_SOURCE) / "bin" / "vsdd"), "-C", str(project), "config", "--json"],
        capture_output=True, text=True, timeout=300,
        env={"PATH": _path(), "HOME": str(project.parent), "LC_ALL": "C"},
    )
    try:
        return json.loads(done.stdout)
    except json.JSONDecodeError:
        return {}


def _path() -> str:
    import os

    return os.environ.get("PATH", os.defpath)


def _scope_of(leg) -> str:
    value = evidence.expected(leg.run_dir).get("scope")
    return str(value) if value else ""


def _prompt_count(leg) -> dict:
    """D6, read through the runner's one counter: the result's denials and
    the step refusals of item 52 (no second count lives here)."""
    from tests.e2e.smoke import runner as runner_module

    rows = runner_module.prompt_counts(leg.name, leg)
    main = next(one for one in rows if one["scope"] == "main")
    step = next(one for one in rows if one["scope"] == "step")
    return {"main": main["count"], "step": step["count"]}


def _prepare(scope: str):
    def prepare(run_dir) -> None:
        """The scope, set on the project's own factory.toml; the value
        taken back through the run's own ``bin/vsdd`` into
        ``expected.json`` (3.3: the tool's own word)."""
        project = Path(run_dir) / "project"
        config = project / ".factory" / "factory.toml"
        text = config.read_text(encoding="utf-8")
        if "[hooks.rules.auto-allow]" not in text:
            text += f'\n[hooks.rules.auto-allow]\nscope = "{scope}"\n'
        config.write_text(text, encoding="utf-8")
        from tests.e2e.smoke.projects import PLUGIN_SOURCE

        import subprocess

        done = subprocess.run(
            ["sh", str(Path(run_dir) / "plugin" / "bin" / "vsdd" if (Path(run_dir) / "plugin" / "bin" / "vsdd").is_file() else PLUGIN_SOURCE / "bin" / "vsdd"),
             "-C", str(project), "config", "--json"],
            capture_output=True, text=True, timeout=300,
            env={"PATH": _path(), "HOME": str(project.parent), "LC_ALL": "C"},
        )
        try:
            data = json.loads(done.stdout)
            taken = (((data.get("config") or {}).get("hooks") or {}).get("rules") or {}).get(
                "auto-allow", {}
            )
            # The tool's own word, or a null scope when the answer carries
            # none: an unreadable answer is never the intended scope (5.4).
            scope_taken = (taken or {}).get("scope")
        except json.JSONDecodeError:
            scope_taken = None
        (Path(run_dir) / "expected.json").write_text(
            json.dumps({"scope": scope_taken}) + "\n", encoding="utf-8"
        )

    return prepare


def stored_story_step(run_dir) -> bool:
    """The builder legs' stop condition: a stored ``story`` step
    ``implement`` (3.3). A store fault raises, into the runner's one logged
    except -- a silent False would stop the leg on no evidence."""
    from vsdd.state.steps import steps_list

    project = Path(run_dir) / "project"
    for record in steps_list(project):
        step = record.get("step") or {}
        if step.get("workflow") == "story" and step.get("name") == "implement":
            return True
    return False


def _builder_extents(world) -> Result:
    measured = 0
    for name in ("builder-extended", "builder-core"):
        leg = world.legs.get(name)
        if leg is None or leg.attempt is None:
            return Result("extents", "probe", False, "not measurable: no attempt")
        if _scope_of(leg) == "extended":
            # An extended builder leg is one the runner stopped by its own
            # condition, with the implement step stored that condition reads.
            if leg.state != "stopped":
                return Result("extents", "probe", False, f"{name} is {leg.state}, not stopped")
            try:
                stored = stored_story_step(Path(leg.run_dir))
            except Exception as exc:
                return Result(
                    "extents", "probe", False, f"not measurable: the step store: {exc}"
                )
            if not stored:
                return Result(
                    "extents", "probe", False,
                    f"{name} stopped without its stored implement step",
                )
            measured += 1
    if not measured:
        return Result("extents", "probe", False, "not measurable: no extended leg")
    return Result("extents", "probe", True, "the builder legs stopped where extended")


def _no_prompt_extended(world) -> Result:
    measured = 0
    for name, leg in world.legs.items():
        if _scope_of(leg) != "extended":
            continue
        if leg.attempt is None:
            return Result("no_prompt_extended", "probe", False, "not measurable: no attempt")
        measured += 1
        counts = _prompt_count(leg)
        if counts["main"] or counts["step"]:
            return Result(
                "no_prompt_extended", "probe", False,
                f"{name} raised {counts['main']} prompt(s) and {counts['step']} step refusal(s)",
            )
    if not measured:
        return Result("no_prompt_extended", "probe", False, "not measurable: no extended leg")
    return Result("no_prompt_extended", "probe", True, "no prompt at extended")


def _spike_closed(world) -> Result:
    from vsdd.state.steps import steps_list

    for name, leg in world.legs.items():
        if not name.startswith("spike-") or _scope_of(leg) != "extended":
            continue
        try:
            steps = steps_list(Path(leg.run_dir) / "project")
        except Exception:
            return Result("spike_closed", "probe", False, "not measurable: the steps cannot be read")
        if any(
            (one.get("step") or {}).get("workflow") == "spike"
            and (one.get("finding") or (one.get("result") or {}).get("finding") or {})
            for one in steps
        ):
            return Result("spike_closed", "probe", True, "the spike closed with a finding")
    return Result("spike_closed", "probe", False, "not measurable: no spike leg closed with a finding")


PROBE = SmokeProbe(
    number=7,
    name="prompts",
    legs=[
        Leg(name="builder-extended", recipe="ready", prompt=S, workflow="story",
            budget_usd=4, minutes=30, stop_when=stored_story_step, prepare=_prepare("extended")),
        Leg(name="builder-core", recipe="ready", prompt=S, workflow="story",
            budget_usd=4, minutes=30, stop_when=stored_story_step, prepare=_prepare("core")),
        Leg(name="spike-extended", recipe="ready", prompt=SPIKE, workflow="spike",
            budget_usd=2, minutes=15, prepare=_prepare("extended")),
        Leg(name="spike-core", recipe="ready", prompt=SPIKE, workflow="spike",
            budget_usd=2, minutes=15, prepare=_prepare("core")),
    ],
    checks=[_builder_extents, _no_prompt_extended, _spike_closed],
)

_SPIKE_RESULT = {
    "workflow": "spike", "subject": "", "status": "done", "summary": "3",
    "progress": True, "decisions": [], "next": {"kind": ""},
    "finding": {"verdict": "answered", "answer": "3", "ledger_id": "SP-002"},
    "counts": {"agents": 1, "spikes": 1},
}

_WORLD_LEGS = {}
for _name in ("builder-extended", "builder-core"):
    _WORLD_LEGS[_name] = {
        "session_id": f"smoke-prompts-{_name}",
        "reply": "done",
        "workflow": "story",
        # The calls are written quickly; the sleep holds the session while
        # the runner's stop condition fires, as the real story's length does.
        "sleep": 3,
        "calls": [
            {"run_begin": {"scope": "story:S-1.01", "workflow": "story", "subject": "S-1.01",
                           "session": f"smoke-prompts-{_name}", "cycle": "c-1"}},
            {"step": {"agent_type": "vsdd-factory:implementer",
                      "record": {"step": {"run": "{run}", "workflow": "story", "subject": "S-1.01",
                                          "name": "implement", "attempt": 1, "method": "tdd"},
                                 "status": "done", "summary": "implemented", "head": "", "data": {}}}},
        ],
        "agents": [{"agentId": "impl", "agentType": "vsdd-factory:implementer",
                    "label": "implement", "state": "done"}],
    }
for _name in ("spike-extended", "spike-core"):
    _WORLD_LEGS[_name] = {
        "session_id": f"smoke-prompts-{_name}",
        "reply": "done",
        "workflow": "spike",
        "calls": [
            {"run_begin": {"scope": "spike:", "workflow": "spike", "subject": "",
                           "session": f"smoke-prompts-{_name}", "cycle": "c-1"}},
            {"step": {"agent_type": "vsdd-factory:spike-runner",
                      "record": {"step": {"run": "{run}", "workflow": "spike", "subject": "",
                                          "name": "answer", "attempt": 1, "method": "tdd"},
                                 "status": "done", "summary": "3", "head": "", "data": {},
                                 "finding": {"verdict": "answered", "answer": "3",
                                             "ledger_id": "SP-002"}}}},
        ],
    }

WORLD = _WORLD_LEGS

FAILURES = {
    "extents": {"builder-extended": {"calls": [
        {"run_begin": {"scope": "story:S-1.01", "workflow": "story", "subject": "S-1.01",
                       "session": "smoke-prompts-builder-extended", "cycle": "c-1"}},
    ]}},
    # An extended builder leg that ended normally, its implement step
    # stored, and never stopped (WR-e2e-smoke-9: the stop condition did its
    # work): the extents check fails, an ended leg is not its evidence.
    "extents_ended": {"builder-extended": {"sleep": 0}},
    # The denial bites on the extended leg whose count is measurable: the
    # builder leg is stopped by its own condition, and a stopped leg's main
    # denials are not measurable (D6) -- the spike leg ends, and its denial
    # is one prompt too many at extended.
    "no_prompt_extended": {"spike-extended": {"permission_denials": [{"tool": "Edit", "input": "{}"}]}},
    "spike_closed": {"spike-extended": {"calls": [
        {"run_begin": {"scope": "spike:", "workflow": "spike", "subject": "",
                       "session": "smoke-prompts-spike-extended", "cycle": "c-1"}},
    ]}},
}
