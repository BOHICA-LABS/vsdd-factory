"""The smoke runner's parts that are not the command: the probe form, the
leg, discovery, the world the checks read, judging, the reports and the
destructive actions (plan widen/wave-4/e2e-smoke.md 3.1 to 3.3, D1 to D6,
5.2, 5.3).

The command is :mod:`tests.e2e.smoke.run`; one leg's child is
:mod:`tests.e2e.smoke.leg`. Every destructive action carries its proof in
its docstring and is held by a test of ``rn``.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from tests.e2e.probe import (
    collect,
    project_slug,
    refused_step_calls,
)

SMOKE = Path(__file__).resolve().parent
PROBES_DIR = SMOKE / "probes"

#: Checks applied to each leg with a ``workflow``, at judging. Empty: the
#: driver-level checks of the origin proofs (O-DRIVER) belong to
#: ``origin-proof`` (wave 5), which adds to this tuple (RE 3.2).
EVERY_SESSION: tuple = ()

STATES = ("ended", "stopped", "timed_out", "crashed", "not_run")


class ProbeError(ValueError):
    """A probe file that does not load as the form requires (5.1): the
    message names the file."""


# --------------------------------------------------------------------------
# The form (3.2)


@dataclass
class Leg:
    """One session the runner starts: the project recipe, the typed prompt,
    the tools, the caps, and the conditions. ``shares`` names the leg whose
    run directory this one joins; ``start_when`` and ``stop_when`` take the
    run directory; ``prepare`` takes it once, before the session; ``strip``
    names files removed from the run's plugin copy."""

    name: str
    recipe: str
    prompt: str
    tools: str = ""
    workflow: str = ""
    budget_usd: float = 0.5
    minutes: float = 5
    env: dict = field(default_factory=dict)
    shares: str = ""
    start_when: object = None  # callable(run_dir) -> bool
    stop_when: object = None  # callable(run_dir) -> bool
    prepare: object = None  # callable(run_dir)
    strip: tuple = ()

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Leg) and other.name == self.name

    def __hash__(self) -> int:
        return hash(self.name)


@dataclass
class SmokeProbe:
    """One probe: its number and name, its legs, and the checks that judge
    a try. A check is ``fn(world) -> Result``; ``world.legs[name]`` has
    ``run_dir``, ``evidence``, ``attempt`` and ``state``."""

    number: int
    name: str
    legs: list
    checks: list
    file: str = ""  # the probe file discover loaded it from

    @property
    def id(self) -> str:
        return f"p{self.number:02d}_{self.name}"


def discover(probes_dir: Path | None = None) -> list[SmokeProbe]:
    """Every probe file of ``probes/``, as ``PROBE``: sorted by number. A
    file that does not import, lacks ``PROBE``, repeats a name or number,
    or names an unknown recipe or leg raises ``ProbeError`` naming the
    file (5.1); a leg that sets the platform's prompt-history variable in
    its environment is refused (finding D36-18, part 1)."""
    import importlib.util

    found: dict[int, SmokeProbe] = {}
    names: dict[str, str] = {}
    # The directory may come as a string, through the argument or through a
    # caller's assignment of PROBES_DIR (the tier's child processes both).
    directory = Path(probes_dir or PROBES_DIR)
    for path in sorted(directory.glob("p*_*.py")):
        if path.name.startswith("__"):
            continue
        spec = importlib.util.spec_from_file_location(path.stem, path)
        module = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(module)
        except Exception as exc:  # a broken probe file is a refusal, not a crash
            raise ProbeError(f"{path}: the probe does not import: {exc}") from exc
        probe = getattr(module, "PROBE", None)
        if not isinstance(probe, SmokeProbe):
            raise ProbeError(f"{path}: the module defines no PROBE")
        if probe.number in found:
            raise ProbeError(f"{path}: the number {probe.number} is taken")
        if probe.name in names:
            raise ProbeError(f"{path}: the name {probe.name!r} is taken ({names[probe.name]})")
        known_recipes = _recipes()
        for leg in probe.legs:
            if leg.recipe not in known_recipes:
                raise ProbeError(f"{path}: leg {leg.name!r} names an unknown recipe {leg.recipe!r}")
            twins = [other for other in probe.legs if other.name == leg.name]
            if len(twins) > 1:
                raise ProbeError(f"{path}: the leg name {leg.name!r} repeats")
            history = "CLAUDE_CODE_" + "SKIP" + "_PROMPT_HISTORY"
            if history in leg.env:
                raise ProbeError(f"{path}: leg {leg.name!r} sets {history}")
        found[probe.number] = probe
        probe.file = str(path)
        names[probe.name] = str(path)
    return [found[number] for number in sorted(found)]


def _recipes() -> tuple:
    from tests.e2e.smoke import projects

    return projects.RECIPES


# --------------------------------------------------------------------------
# The world the checks read


@dataclass
class WorldLeg:
    """What one check reads of one leg: its run directory, the driver's
    evidence of the whole run directory, the leg's own last attempt, and
    the leg's state."""

    name: str
    run_dir: Path
    evidence: object
    attempt: object
    state: str


@dataclass
class World:
    """The judged try: a leg name to its :class:`WorldLeg`."""

    probe: SmokeProbe
    legs: dict = field(default_factory=dict)

    def leg(self, name: str) -> WorldLeg:
        return self.legs[name]


# --------------------------------------------------------------------------
# Reports


def probe_result(probe: SmokeProbe, world: World, results: list) -> dict:
    """One try's judgement: the checks' results, the prompt counts (D6),
    and the legs' outcomes."""
    legs = {}
    prompts = []
    for name, entry in world.legs.items():
        legs[name] = {
            "state": entry.state,
            "run_dir": str(entry.run_dir),
        }
        attempt = entry.attempt
        legs[name].update(
            {
                "exit_code": attempt.exit_code if attempt is not None else None,
                "session_id": attempt.session_id if attempt is not None else "",
                "cost_usd": attempt.cost_usd if attempt is not None else 0.0,
                "num_turns": attempt.num_turns if attempt is not None else 0,
                "agent_starts": _agent_starts_of(entry),
            }
        )
        prompts.extend(prompt_counts(name, entry))
    checks = [
        {"name": one.name, "group": one.group, "ok": bool(one.ok), "text": one.text}
        for one in results
    ]
    ok = all(one.ok for one in results) and all(
        one["state"] in ("ended", "stopped") for one in legs.values()
    )
    return {"legs": legs, "checks": checks, "prompts": prompts, "ok": ok}


def _agent_starts_of(entry: WorldLeg) -> int:
    if entry.attempt is None:
        return 0
    # The leg's own attempt, never a shared directory's last one (5.2).
    payload_ids = {
        payload.get("agent_id")
        for payload in (entry.attempt.payloads or [])
        if payload.get("hook_event_name") == "PreToolUse" and payload.get("agent_id")
    }
    return len(payload_ids)


def prompt_counts(name: str, entry: WorldLeg) -> list[dict]:
    """The leg's prompt count, by D6: the result's own denials (scope
    ``main``) and the step refusals of item 52 (scope ``step``). A stopped
    leg's denials are not measurable; its step refusals stand."""
    attempt = entry.attempt
    rows = []
    if attempt is None:
        rows.append({"leg": name, "scope": "main", "count": 0, "calls": [], "measurable": False})
        rows.append({"leg": name, "scope": "step", "count": 0, "calls": []})
        return rows
    stopped = entry.state == "stopped"
    denials = (attempt.result or {}).get("permission_denials") or []
    if stopped:
        rows.append(
            {"leg": name, "scope": "main", "count": 0, "calls": [], "measurable": False}
        )
    else:
        rows.append(
            {
                "leg": name,
                "scope": "main",
                "count": len(denials),
                "calls": [str(one.get("tool", "?")) for one in denials],
                "measurable": True,
            }
        )
    triples = refused_step_calls(attempt)
    # A repeated result is one refusal: the same (agent, tool, input) counted
    # once, however many records carried it (D6).
    seen: list = []
    for triple in triples:
        if triple not in seen:
            seen.append(triple)
    rows.append(
        {
            "leg": name,
            "scope": "step",
            "count": len(seen),
            "calls": [f"{one[0]}:{one[1]}" for one in seen],
        }
    )
    return rows


def report(
    probe_states: list[dict],
    claude_version: str,
    totals: dict,
    left_outside: list,
    tier: str = "cheap",
) -> dict:
    """The tier's ``report.json``: its keys on every path (3.1). A probe's
    tries are carried whole from the tier's record, each try's ``legs`` a
    list of one leg's ``name`` and 3.1's keys, beside ``checks`` and
    ``prompts`` -- the prompt counts reach the report's reader."""
    probes = []
    for one in probe_states:
        tries = []
        for trial in one.get("tries") or []:
            legs = trial.get("legs") or {}
            items = legs.items() if isinstance(legs, dict) else (
                [(one.get("name", ""), one) for one in legs]
            )
            tries.append(
                {
                    "try": trial.get("try"),
                    "ok": bool(trial.get("ok")),
                    "legs": [dict(leg, name=name) for name, leg in items],
                    "checks": list(trial.get("checks") or []),
                    "prompts": list(trial.get("prompts") or []),
                }
            )
        probes.append({"probe": one["probe"], "state": one["state"], "tries": tries})
    failed = [one["probe"] for one in probes if one["state"] == "failed"]
    not_run = [one["probe"] for one in probes if one["state"] == "not_run"]
    return {
        "tier": tier,
        "ok": not failed and not not_run and all(one["state"] == "passed" for one in probes),
        "failed": failed,
        "not_run": not_run,
        "interrupted": False,
        "claude_version": claude_version,
        "totals": totals,
        "left_outside": left_outside,
        "probes": probes,
    }


# --------------------------------------------------------------------------
# The destructive actions, each with its proof (5.3)


def attempt_session_id(run_dir: Path, attempt_dir: Path) -> str:
    """The session id the run record's entry for this attempt carries: ""
    when the record names none (5.3). The one lookup, read by
    ``session_folders`` and by the command's removal (rn::remove;
    widen-e2e-smoke-r2-C1-3)."""
    record = _read_json(Path(run_dir) / "run.json") or {}
    for entry in record.get("attempts") or []:
        if isinstance(entry, dict) and entry.get("n") == n_of(attempt_dir):
            return str(entry.get("session_id") or "")
    return ""


def session_folders(run_dir: Path, attempt_dir: Path) -> tuple[Path, list[Path]]:
    """The session records of one attempt: the home (``command.json``'s
    ``claude_home``), and the paths under ``<home>/projects/<slug>/`` that
    belong to the attempt's session id. Nothing else."""
    command = _read_json(attempt_dir / "command.json") or {}
    home = command.get("claude_home") or ""
    session_id = attempt_session_id(run_dir, attempt_dir)
    if not home or not session_id:
        return Path(""), []
    # The recorded session id is one the platform could have laid down,
    # before any path is built from it (5.3; WR-e2e-smoke-7): a session id
    # with a path separator or ``..`` in it is no session's.
    from tests.e2e.smoke import evidence as _evidence

    if not _evidence.SESSION_ID_GRAMMAR.fullmatch(session_id):
        raise ProbeError(
            f"{attempt_dir}: the session id {session_id!r} is no session's: "
            "the records stay"
        )
    slug = project_slug(Path(run_dir) / "project")
    base = Path(home) / "projects" / slug
    return Path(home), [base / session_id, base / f"{session_id}.jsonl"]


def remove_session_records(run_dir: Path, attempt_dir: Path, *, strict: bool = True) -> list[str]:
    """A judged try's session records go (5.3; finding D36-18 part 2):
    ``<home>/projects/<slug>/<sid>/`` and ``<sid>.jsonl`` only -- the
    folder's ``memory/`` stays, and so does anything else, named. Returns
    what was left under the project's slug folder.

    Every proof of 5.3 is read first, and a proof that fails is loud
    (:class:`ProbeError` naming the attempt). With ``strict`` off -- the
    courteous sweep of a resume's leftovers -- the copies proof is waived: a
    kill's leftover attempt made none; every other proof still holds, and a
    failing one is the caller's logged warning."""
    _home, paths = session_folders(run_dir, attempt_dir)
    if _home == Path("") or len(paths) != 2:
        raise ProbeError(
            f"{attempt_dir}: the session's home or id is not recorded: the records stay"
        )
    folder, transcript = paths
    # The two paths lie directly in <home>/projects/<slug>/, unresolved and
    # resolved (5.3: nothing outside it, nothing between;
    # WR-e2e-smoke-7). The session id itself was checked against the
    # grammar in ``session_folders``, before any path was built.
    base = Path(_home) / "projects" / project_slug(Path(run_dir) / "project")
    for path in paths:
        if path.parent != base or path.resolve().parent != base.resolve():
            raise ProbeError(
                f"{attempt_dir}: the session's records are not one folder and "
                "its transcript directly in the slug folder"
            )
    if folder.is_symlink() or transcript.is_symlink():
        raise ProbeError(f"{attempt_dir}: a session record is a symlink: the records stay")
    if strict and (
        not (Path(attempt_dir) / "main.jsonl").is_file()
        or (folder.is_dir() and not (Path(attempt_dir) / "platform").is_dir())
    ):
        # A judged try's transcript copy exists (D4), and its platform copy
        # too -- when the platform made the session's folder. A session with
        # no <sid>/ folder of its own (a main session that dispatched no
        # agent and no workflow) left no platform copy to miss: only the
        # transcript goes (rn::remove; WR-e2e-smoke-C1-2). A kill's
        # leftover attempt has neither -- the sweep, strict off, is not
        # held to this proof.
        raise ProbeError(
            f"{attempt_dir}: the attempt's own copies (platform/, main.jsonl) "
            "are missing: the records stay"
        )
    for path in paths:
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        elif path.is_file() and not path.is_symlink():
            path.unlink()
    return left_outside(paths[0].parent if paths else None)


def left_outside(slug_folder: Path | None) -> list[str]:
    """What a removal left under the project's slug folder, named: the
    platform's ``memory/`` chiefly (5.3)."""
    if slug_folder is None or not slug_folder.is_dir():
        return []
    return [str(path) for path in sorted(slug_folder.iterdir())]


def end_session_group(attempt_dir: Path, run_dir: Path) -> str:
    """After a crashed child: the session's group, ended by the runner
    (fact 2). The proof that the pid is a session of this run is read
    first -- ``attempt-<n>/pid`` an integer above 1, and ``ps`` shows the
    plugin flag of this run's plugin copy for it -- and a proof that fails
    kills nothing. Returns what happened: ``""``, ``"no pid"``, ``"no ps"``
    or ``"ended"``."""
    raw = (Path(attempt_dir) / "pid").read_text(encoding="utf-8").strip() if (
        Path(attempt_dir) / "pid"
    ).is_file() else ""
    if not raw or not raw.isdigit() or int(raw) <= 1:
        return "no pid"
    pid = int(raw)
    plugin_flag = f"--plugin-dir {Path(run_dir) / 'plugin'}"
    try:
        listing = subprocess.run(
            ["ps", "-o", "command=", "-p", str(pid)],
            capture_output=True,
            text=True,
            timeout=30,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return "no ps"
    if plugin_flag not in listing:
        return "no ps"
    try:
        os.killpg(os.getpgid(pid), 15)  # SIGTERM, as _terminate does first
    except (ProcessLookupError, PermissionError):
        return ""
    return "ended"


def strip_from(plugin_copy: Path, relative: str) -> Path:
    """One ``strip`` target: it must lie in ``<run dir>/plugin``, just
    copied, no symlink (5.3); returns the path removed."""
    target = (Path(plugin_copy) / relative).resolve()
    copy_root = Path(plugin_copy).resolve()
    if copy_root not in target.parents and target != copy_root:
        raise ProbeError(f"strip target escapes the plugin copy: {relative}")
    if target.is_symlink():
        raise ProbeError(f"strip target is a symlink: {relative}")
    if target.is_dir():
        shutil.rmtree(target)
    elif target.is_file():
        target.unlink()
    else:
        raise ProbeError(f"strip target is missing: {relative}")
    return target


def _read_json(path: Path) -> dict | None:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def n_of(attempt_dir: Path) -> int:
    """The attempt number of an ``attempt-<n>`` directory's own name, 0 when
    the name is none."""
    match = re.fullmatch(r"attempt-(\d+)", Path(attempt_dir).name)
    return int(match.group(1)) if match else 0


def judge_try(probe: SmokeProbe, leg_dirs: dict, states: dict) -> tuple[World, list]:
    """Judge one try: the driver's evidence per leg, the checks over the
    world -- ``EVERY_SESSION`` first, once per leg with a ``workflow`` --
    and the try's result list. In a shared run directory each leg reads
    the attempt its own final entry names (5.2)."""
    world = World(probe=probe)
    for leg in probe.legs:
        run_dir = Path(leg_dirs[leg.name])
        evidence = collect(run_dir)
        last = evidence.attempts[-1] if evidence.attempts else None
        final = _read_json(run_dir / f"leg-{leg.name}-final.json")
        if final and final.get("n") is not None and evidence.attempts:
            owned = [one for one in evidence.attempts if one.n == final["n"]]
            if owned:
                last = owned[-1]
        world.legs[leg.name] = WorldLeg(
            name=leg.name,
            run_dir=run_dir,
            evidence=evidence,
            attempt=last,
            state=states.get(leg.name, "crashed"),
        )
    results = []
    for leg in probe.legs:
        if leg.workflow:
            for check in EVERY_SESSION:
                results.append(check(world, leg.name))
    results.extend(check(world) for check in probe.checks)
    return world, results
