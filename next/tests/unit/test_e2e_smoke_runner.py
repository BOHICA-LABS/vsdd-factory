"""The smoke runner's tests (plan widen/wave-4/e2e-smoke.md 7, ``rn``).

Every test drives the scripted double (``tests/unit/e2e_smoke_world.py``)
through the real command ``tests/e2e/smoke/run.py`` and the real leg child
``tests/e2e/smoke/leg.py``; no test starts ``claude``, and no test runs a
real probe of the platform. Waits are bounded by 120 seconds; nothing
asserts that something took less than a time.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tests.e2e.probe import platform_slug
from tests.e2e.smoke import runner

WORLD = Path(__file__).resolve().parent / "e2e_smoke_world.py"
NEXT = WORLD.parents[2]
REPO_PLUGIN = NEXT / "plugins" / "vsdd-factory"

SMOKE_JSON = "smoke.json"
FLAG = "--no-session-persistence"
HISTORY_VAR = "CLAUDE_CODE_SKIP_PROMPT_HISTORY"

TESTABLE = '''"""A probe the runner tests shape to their need (rn)."""

from pathlib import Path

from tests.e2e.probe import Result
from tests.e2e.smoke.runner import Leg, SmokeProbe

TOKEN_REPLY = {reply!r}
MINUTES = {minutes!r}
BUDGET = {budget!r}
CAPS = {caps!r}
STOP_AT_ONCE = {stop_at_once!r}
STOP_RAISE = {stop_raise!r}
RAISE = {raise_condition!r}
FAIL_EXIT = {fail_exit!r}
TRIES_FAIL = {tries_fail!r}
SCATTER = {scatter!r}
STRIP = {strip!r}
SID = {sid!r}
TOOLS = {tools!r}
NO_SESSION_FOLDER = {no_folder!r}


def _condition(run_dir) -> bool:
    if RAISE:
        raise RuntimeError("the condition broke")
    if STOP_AT_ONCE:
        return True
    return Path(run_dir, "project", "readied").is_file()


def _stop(run_dir) -> bool:
    if STOP_RAISE:
        raise RuntimeError("the stop broke")
    return True


def _try_of(run_dir) -> int:
    part = Path(run_dir).parts[-2] if len(Path(run_dir).parts) > 1 else ""
    digits = part.rsplit(".", 1)[-1]
    return int(digits) if digits.isdigit() else 0


def _passes(world) -> Result:
    leg = world.legs["one"]
    if leg.attempt is None:
        return Result("measured", "probe", False, "not measurable: no attempt")
    if FAIL_EXIT and _try_of(leg.run_dir) in TRIES_FAIL:
        return Result("measured", "probe", False, "the shaped failure")
    return Result("measured", "probe", True, "the probe's own word")


def _second_condition(run_dir) -> bool:
    return Path(run_dir, "project", "readied").is_file()


_LEGS = [
    Leg(name="one", recipe="bare", prompt="reply done", tools=TOOLS,
        budget_usd=BUDGET, minutes=MINUTES, strip=STRIP,
        stop_when=_stop if (STOP_AT_ONCE or STOP_RAISE) else None,
        start_when=_condition if RAISE else None),
]
if CAPS:
    _LEGS.append(Leg(name="two", recipe="bare", prompt="reply done", tools="Read",
                     budget_usd=CAPS[1], minutes=MINUTES, shares="one",
                     start_when=_second_condition))
PROBE = SmokeProbe(number=90, name="shaped", legs=_LEGS, checks=[_passes])

WORLD = {{
    "one": {{"session_id": SID, "no_session_folder": NO_SESSION_FOLDER,
            "reply": TOKEN_REPLY,
            "exit_code": 0,
            "exit_code_by_try": {{str(one): FAIL_EXIT for one in TRIES_FAIL}},
            "sleep": (30 if STOP_AT_ONCE else {sleep!r}), "calls": {extra_calls!r},
            "scatter": (["readied"] if SCATTER else []), "cost_usd": 0.05}},
    "two": {{"session_id": "smoke-shaped-two", "reply": TOKEN_REPLY, "calls": [],
            "cost_usd": 0.05}},
}}

FAILURES = {{}}
'''


def world_claude(tmp_path: Path) -> Path:
    """The tests' ``--claude`` binary: a wrapper that runs the world."""
    wrapper = tmp_path / "world-claude.sh"
    wrapper.write_text(
        f"#!/bin/sh\nexec '{sys.executable}' -B '{WORLD}' \"$@\"\n", encoding="utf-8"
    )
    wrapper.chmod(0o755)
    return wrapper


@pytest.fixture()
def smoke_env(tmp_path, monkeypatch):
    """The tests' environment: a temporary HOME, a scratch Claude home, a
    clean git configuration (7). Each test file keeps its own fixture, over
    this one shared setup."""
    return smoke_environment(tmp_path, monkeypatch)


def smoke_environment(tmp_path, monkeypatch):
    """The shared setup behind every test file's ``smoke_env`` fixture."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    # The caches a started command writes follow HOME and XDG_CACHE_HOME
    # (WR-origin-proof-22): both stand in the test's own tree, so a command
    # the tests start never lays a uv cache or a bytecode cache beside it.
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("LC_ALL", "C")
    monkeypatch.delenv("VSDD_TEST_TIER", raising=False)
    return home


def shaped_probe_dir(tmp_path: Path, count: int = 1, **plan) -> Path:
    """The tests' own probes directory, ``count`` shaped probes. A second
    directory in one test is numbered, never shared."""
    base = tmp_path / "probes"
    probes = base
    index = 0
    while probes.exists():
        index += 1
        probes = tmp_path / f"probes{index}"
    probes.mkdir()
    plan.setdefault("reply", "done")
    plan.setdefault("minutes", 5)
    plan.setdefault("budget", 0.5)
    plan.setdefault("caps", ())
    plan.setdefault("stop_at_once", False)
    plan.setdefault("stop_raise", False)
    plan.setdefault("raise_condition", False)
    plan.setdefault("fail_exit", 0)
    plan.setdefault("tries_fail", ())
    plan.setdefault("scatter", False)
    plan.setdefault("sleep", 0)
    plan.setdefault("strip", ())
    plan.setdefault("sid", "smoke-shaped-one")
    plan.setdefault("extra_calls", [])
    plan.setdefault("no_folder", False)
    plan.setdefault("tools", "Read")
    for index in range(count):
        text = TESTABLE.format(**plan)
        text = text.replace("number=90", f"number={90 + index}")
        text = text.replace('name="shaped"', f'name="shaped{index or ""}"')
        text = text.replace('name="one"', f'name="one{index or ""}"') if index else text
        text = text.replace('world.legs["one"]', f'world.legs["one{index or ""}"]') if index else text
        text = text.replace('"one": {{"session_id"', f'"one{index or ""}": {{"session_id"') if index else text
        (probes / f"p{90 + index}_shaped.py").write_text(text, encoding="utf-8")
    return probes


def run_tier(
    tmp_path, monkeypatch, probes_dir: Path, probes=(), extra=(), tier_dir=None
) -> tuple[int, Path]:
    """One call of the command, in process, with the world as the session."""
    from tests.e2e.smoke import runner as runner_module
    from tests.e2e.smoke import run as run_module

    # WR-origin-proof-22: the discovery of a tier imports every shipped
    # probe, and a probe's module may start a command whose environment
    # names HOME = <its working directory's parent>. The working directory
    # is the test's own folder, so that HOME is the test's own too, and no
    # command lays a cache beside the tree. What each started command was
    # given, the guard test below asserts.
    probe_cwd = tmp_path / "tier-cwd"
    probe_cwd.mkdir(exist_ok=True)
    monkeypatch.chdir(probe_cwd)
    monkeypatch.setattr(runner_module, "PROBES_DIR", probes_dir)
    arguments = [
        *[str(one) for one in probes],
        "--dir", str(tier_dir or (tmp_path / "tier")),
        "--jobs", "4",
        "--plugin", str(REPO_PLUGIN),
        "--claude", str(world_claude(tmp_path)),
        "--claude-home", str(tmp_path / "claude"),
        *extra,
    ]
    code = run_module.main(arguments)
    return code, (tier_dir or tmp_path / "tier")


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def start_tier_child(tmp_path: Path, script: Path) -> subprocess.Popen:
    """The tier's child process, as every child-starting test starts it
    (rn::interrupt): the working directory is the test's own folder, never
    the tree's ``next/`` -- the shipped probes' import-time calls derive a
    HOME from the working directory's parent (p06_tool builds its WORLD
    from a ``vsdd --version`` taken at the import), and a child at
    ``next/`` lays a uv cache at the tree's root (WR-origin-proof-22). The
    child scripts put ``next/`` on ``sys.path`` themselves."""
    cwd = tmp_path / "tier-cwd"
    cwd.mkdir(exist_ok=True)
    return subprocess.Popen(
        [sys.executable, "-B", str(script)],
        cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        env={**os.environ, "HOME": str(tmp_path / "home"),
             "CLAUDE_CONFIG_DIR": str(tmp_path / "claude")},
    )


def test_the_tier_starts_every_command_under_the_tests_temp_home(
        smoke_env, tmp_path, monkeypatch):
    """WR-origin-proof-22's guard: every command a smoke tier starts from
    this process -- the shipped probes' import-time plugin calls, made
    while the tier discovers them, among them -- is started with HOME and
    XDG_CACHE_HOME under the test's own temp folder, never with the tree's
    root or the caller's own home. The audit hook sees this process's own
    starts only, never a child's or a grandchild's, so the stand-in ``sh``
    and ``uv`` first on the PATH log what each descendant was given: the
    guard also runs the child test_interrupt_shared_rows starts, with the
    shipped probes, and reads the log. The hook cannot be removed; a flag
    gates it off after the run. The tree's root is other runs' ground as
    well, so no test watches it for folders."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    homes_log = tmp_path / "descendant-homes.log"
    real_uv = shutil.which("uv")
    assert real_uv, "the guard needs the machine's own uv to stand in for"

    def stand_in(target: str) -> str:
        return (
            "#!/bin/sh\n"
            "printf 'home=%s\\nxdg=%s\\n' \"${HOME-}\" \"${XDG_CACHE_HOME-}\""
            f" >> {json.dumps(str(homes_log))}\n"
            f"exec {json.dumps(target)} \"$@\"\n"
        )

    sh_double = bin_dir / "sh"
    sh_double.write_text(stand_in("/bin/sh"), encoding="utf-8")
    sh_double.chmod(0o755)
    uv_double = bin_dir / "uv"
    uv_double.write_text(stand_in(real_uv), encoding="utf-8")
    uv_double.chmod(0o755)
    monkeypatch.setenv(
        "PATH", str(bin_dir) + os.pathsep + os.environ.get("PATH", ""))

    seen = []
    measuring = [True]

    def hook(event, args):
        if not measuring[0] or event != "subprocess.Popen":
            return
        env = args[3] if len(args) > 3 and isinstance(args[3], dict) else dict(os.environ)
        seen.append((str(args[0]) if args else "", env))

    sys.addaudithook(hook)
    try:
        code, _tier = run_tier(tmp_path, monkeypatch, runner.PROBES_DIR,
                               probes=("inert",), tier_dir=tmp_path / "tier-home")
        assert code == 0
        # The same child test_interrupt_shared_rows starts, under the
        # stand-ins: a tier of the shipped probes whose discovery imports
        # every one of them.
        tier = tmp_path / "tier-shared-guard"
        child = tmp_path / "shared-guard-child.py"
        child.write_text(
            "import sys\n"
            f"sys.path.insert(0, {str(NEXT / 'plugins' / 'vsdd-factory' / 'py')!r})\n"
            f"sys.path.insert(0, {str(NEXT)!r})\n"
            "from tests.e2e.smoke import runner, run\n"
            f"runner.PROBES_DIR = {str(runner.PROBES_DIR)!r}\n"
            "sys.exit(run.main([\n"
            "    'identity', '--dir', %r, '--jobs', '2',\n"
            "    '--plugin', %r, '--claude', %r, '--claude-home', %r,\n"
            "]))\n" % (str(tier), str(REPO_PLUGIN), str(world_claude(tmp_path)),
                       str(tmp_path / "claude")),
            encoding="utf-8",
        )
        process = start_tier_child(tmp_path, child)
        try:
            pid_file = tier / "p10_identity.1" / "first" / "attempt-2" / "pid"
            deadline = time.monotonic() + 120
            while time.monotonic() < deadline and not pid_file.is_file():
                if process.poll() is not None:
                    break
                time.sleep(0.25)
        finally:
            # The interrupt, as the interrupt test gives it: the driver ends
            # its group and answers 130. The descendants have logged by the
            # discovery, before any session ran.
            process.send_signal(signal.SIGTERM)
            process.wait(timeout=120)
    finally:
        measuring[0] = False  # the hook cannot be removed, only gated
    assert seen, "the audit hook saw no started command: nothing is measured"
    started = [one for one in seen if one[0]]

    def under_the_test(home):
        home = Path(str(home))
        return home == tmp_path or tmp_path in home.parents

    with_explicit_home = [env for _exe, env in started if "HOME" in env]
    assert with_explicit_home, (
        "no started command was given an explicit HOME: the guard measures nothing"
    )
    strangers = [
        (exe[:120], env.get("HOME") if "HOME" in env else "<no HOME>")
        for exe, env in started
        if "HOME" not in env or not under_the_test(env["HOME"])
    ]
    assert not strangers, strangers[:4]
    strangers_cache = [
        (exe[:120], env.get("XDG_CACHE_HOME"))
        for exe, env in started
        if env.get("XDG_CACHE_HOME") and not under_the_test(env["XDG_CACHE_HOME"])
    ]
    assert not strangers_cache, strangers_cache[:4]

    # What the descendants of the started child were given, logged by the
    # stand-ins: every HOME under the test's own folder, and a started
    # environment without a HOME is a failure of its own name.
    logged = {}
    if homes_log.exists():
        for line in homes_log.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            logged.setdefault(key, []).append(value)
    homes = logged.get("home", [])
    assert homes, "the stand-ins logged no descendant start: nothing is measured"
    homeless = [one for one in homes if not one]
    assert not homeless, (
        f"a descendant was started with no HOME in its environment: {homeless[:2]}")
    strangers_descendants = [one for one in homes if not under_the_test(one)]
    assert not strangers_descendants, strangers_descendants[:4]
    strangers_cache_d = [
        one for one in logged.get("xdg", []) if one and not under_the_test(one)
    ]
    assert not strangers_cache_d, strangers_cache_d[:4]


# --------------------------------------------------------------------------
# rn::paths


def test_paths(smoke_env, tmp_path, monkeypatch):
    """3.1's table on a real run of the shipped probes: exit code, keys and
    types; each leg's ``command.json`` and the environment the world
    records; the promises of 3.3 (D36-18 part 1); ``VSDD_TEST_TIER``."""
    monkeypatch.setenv("SMOKE_CALLER_PROOF", "1")
    # The caller's own history variable is set, and the session's
    # environment strips it (D36-18 part 1; break B2: the driver passes it
    # on) -- the caller sets it here so the strip has something to strip.
    monkeypatch.setenv(HISTORY_VAR, "1")
    code, tier = run_tier(tmp_path, monkeypatch, runner.PROBES_DIR,
                          probes=("prompts",), tier_dir=tmp_path / "tier-paths")
    assert code == 0
    report = read_json(tier / "report.json")
    for key in ("tier", "ok", "failed", "not_run", "interrupted", "claude_version",
                "totals", "left_outside", "probes"):
        assert key in report, key
    assert report["ok"] is True and report["interrupted"] is False
    # report.json's probes carry the tries, each with its legs (a list, one
    # leg's name and 3.1's keys), checks and prompts (3.1, AU-P2-14 part 2).
    entries = {one["probe"]: one for one in report["probes"]}
    assert set(entries) == {"prompts"}
    assert entries["prompts"]["tries"], (
        "report.json carries no tries: the reader sees no legs, checks or prompts"
    )
    for trial in entries["prompts"]["tries"]:
        assert isinstance(trial["legs"], list) and trial["legs"]
        for leg in trial["legs"]:
            assert isinstance(leg["name"], str) and leg["name"]
            assert leg["state"] in ("ended", "stopped", "timed_out", "crashed", "not_run")
            assert leg["exit_code"] is None or isinstance(leg["exit_code"], int)
            assert isinstance(leg["session_id"], str)
            assert isinstance(leg["cost_usd"], (int, float))
            assert isinstance(leg["num_turns"], int)
            assert isinstance(leg["agent_starts"], int)
        for prompt in trial["prompts"]:
            assert isinstance(prompt["leg"], str)
            assert prompt["scope"] in ("main", "step")
            assert isinstance(prompt["count"], int)
            assert isinstance(prompt["calls"], list)
        for check in trial["checks"]:
            assert isinstance(check["name"], str) and isinstance(check["ok"], bool)
    for name, state in read_json(tier / "smoke.json")["probes"].items():
        for trial in state["tries"]:
            for leg_name, leg in trial["legs"].items():
                command = read_json(Path(leg["run_dir"]) / "attempt-1" / "command.json")
                argv = " ".join(command["argv"])
                assert FLAG not in argv, leg_name
                assert HISTORY_VAR not in argv, leg_name
                if name == "prompts":
                    # a tool-less leg names no --allowedTools (3.3's promise)
                    if "builder-extended" in leg["run_dir"]:
                        assert "--allowedTools" not in argv
    # The environment the world recorded: the caller's own variable is on,
    # the platform's history variable is not, the tier override is set.
    capture = next((Path(one["run_dir"]) / "world"
                    for state in read_json(tier / "smoke.json")["probes"].values()
                    for trial in state["tries"] for one in trial["legs"].values()), None)
    assert capture is not None
    environment = read_json(capture / "environment.json")
    assert HISTORY_VAR not in environment
    assert environment.get("SMOKE_CALLER_PROOF") == "1"
    assert environment.get("VSDD_TEST_TIER") == "sonnet:low"


# --------------------------------------------------------------------------
# rn::flags, rn::discover, rn::refusals


def test_flags(smoke_env, tmp_path, monkeypatch):
    """Each flag of 3.1: --list, --jobs, --total, --keep-sessions and the
    probe selection do what the command's help says."""
    code, _ = run_tier(tmp_path, monkeypatch, runner.PROBES_DIR, extra=("--list",),
                       tier_dir=tmp_path / "tier-list")
    assert code == 0
    # --help: argparse's own exit 0 stands (rn::flags; WR-e2e-smoke-C1-4)
    from tests.e2e.smoke import run as run_module

    assert run_module.main(["--help"]) == 0
    listing = runner.discover()
    assert any(probe.name == "inert" for probe in listing)
    # A selected probe, a job bound of one, a total that covers it.
    code, tier = run_tier(tmp_path, monkeypatch, runner.PROBES_DIR,
                          probes=("inert",), extra=("--jobs", "1", "--total", "30"),
                          tier_dir=tmp_path / "tier-one")
    assert code == 0
    smoke = read_json(tier / "smoke.json")
    assert set(smoke["probes"]) == {"inert"}
    # No --dir: the tier lies under the HOME's cache (PR3-1), never under a
    # temporary tree -- the temporary HOME proves whose cache it is.
    from tests.e2e.smoke import run as run_module

    code = run_module.main([
        "inert", "--plugin", str(REPO_PLUGIN), "--claude", str(world_claude(tmp_path)),
        "--claude-home", str(tmp_path / "claude"),
    ])
    assert code == 0
    default = tmp_path / "home" / ".cache" / "vsdd-factory" / "e2e"
    assert default.is_dir() and list(default.iterdir())
    # --keep-sessions keeps the records a judged try would remove.
    code, tier = run_tier(tmp_path, monkeypatch, runner.PROBES_DIR,
                          probes=("inert",), extra=("--keep-sessions",),
                          tier_dir=tmp_path / "tier-kept")
    assert code == 0
    record = read_json(next((tier / "p01_inert.1").glob("*/attempt-1/command.json")))
    home = Path(record["claude_home"])
    slug = platform_slug(next((tier / "p01_inert.1").glob("*/project")))
    session = read_json(tier / "smoke.json")["probes"]["inert"]["tries"][0]["legs"]["read"]["session_id"]
    assert (home / "projects" / slug / session).is_dir()


def test_discover(tmp_path):
    """A new file under ``probes/`` is a probe; the failures of 5.1 are
    loud and name the file."""
    probes = shaped_probe_dir(tmp_path)
    found = runner.discover(probes_dir=probes)
    assert [one.id for one in found] == ["p90_shaped"]
    # no PROBE
    (probes / "p91_empty.py").write_text("x = 1\n", encoding="utf-8")
    with pytest.raises(runner.ProbeError, match="p91_empty"):
        runner.discover(probes_dir=probes)
    (probes / "p91_empty.py").unlink()
    # a repeated number
    (probes / "p91_twin.py").write_text(
        "from tests.e2e.smoke.runner import SmokeProbe\n"
        "PROBE = SmokeProbe(number=90, name='twin', legs=[], checks=[])\n",
        encoding="utf-8",
    )
    with pytest.raises(runner.ProbeError, match="90 is taken"):
        runner.discover(probes_dir=probes)
    (probes / "p91_twin.py").unlink()
    # an unknown recipe
    (probes / "p92_recipe.py").write_text(
        "from tests.e2e.smoke.runner import Leg, SmokeProbe\n"
        "PROBE = SmokeProbe(number=92, name='recipe', "
        "legs=[Leg(name='one', recipe='mystery', prompt='')], checks=[])\n",
        encoding="utf-8",
    )
    with pytest.raises(runner.ProbeError, match="mystery"):
        runner.discover(probes_dir=probes)
    (probes / "p92_recipe.py").unlink()
    # a leg that sets the history variable is refused (D36-18 part 1)
    (probes / "p93_hist.py").write_text(
        "from tests.e2e.smoke.runner import Leg, SmokeProbe\n"
        "PROBE = SmokeProbe(number=93, name='hist', "
        "legs=[Leg(name='one', recipe='bare', prompt='', env={'"
        + HISTORY_VAR + "': '1'})], checks=[])\n",
        encoding="utf-8",
    )
    with pytest.raises(runner.ProbeError, match=HISTORY_VAR):
        runner.discover(probes_dir=probes)
    (probes / "p93_hist.py").unlink()
    # a file that does not import
    (probes / "p94_broken.py").write_text("def broken(:\n", encoding="utf-8")
    with pytest.raises(runner.ProbeError, match="does not import"):
        runner.discover(probes_dir=probes)
    (probes / "p94_broken.py").unlink()


def test_refusals(smoke_env, tmp_path, monkeypatch, capsys):
    """R1: an unknown probe, ``--jobs 0``, a missing or too-old claude,
    build drift, a ``--dir`` the loader refuses, a running tier -- each
    refused with exit 2 before anything is made, and each remedy works.
    Four more of 5.1: a bad option, an ill-shaped smoke.json, an unparsable
    smoke.json, ``--assert-only`` with nothing to assert, and ``--jobs``
    below a probe's concurrent legs (WR-e2e-smoke-21)."""
    from tests.e2e.smoke import run as run_module

    probes = shaped_probe_dir(tmp_path)
    monkeypatch.setattr(runner, "PROBES_DIR", probes)
    arguments = lambda extra: [  # noqa: E731
        "--dir", str(tmp_path / "tier"), "--claude", str(world_claude(tmp_path)),
        "--claude-home", str(tmp_path / "claude"), "--plugin", str(REPO_PLUGIN), *extra,
    ]

    # an unknown probe
    assert run_module.main([*arguments([]), "mystery"]) == 2
    # --jobs 0
    assert run_module.main([*arguments([]), "--jobs", "0"]) == 2
    # --slow: a factor the legs' minutes cannot take is refused beside the
    # R1 refusals, before anything is made (e2e-smoke-owed-C1-3): zero makes
    # the time cap 0, which the driver reads as none, a negative one ends
    # every leg at once, and only a positive finite number stretches.
    for factor in ("0", "-1", "nan"):
        assert run_module.main([*arguments([]), "--slow", factor]) == 2, factor
        assert "no positive finite factor" in capsys.readouterr().err
    assert not (tmp_path / "tier" / SMOKE_JSON).exists()
    # a bad option: a refusal, never a raised SystemExit
    assert run_module.main([*arguments([]), "--nope"]) == 2
    # an ill-shaped record: a probe whose state is not a smoke state is a
    # refusal naming the file, never a KeyError
    shaped = tmp_path / "tier-shape"
    shaped.mkdir()
    (shaped / SMOKE_JSON).write_text(json.dumps({"probes": {"shaped": {}}}), encoding="utf-8")
    assert run_module.main([*arguments([]), "--dir", str(shaped)]) == 2
    assert "not a smoke tier's record" in capsys.readouterr().err
    # an unparsable record
    (shaped / SMOKE_JSON).write_text("{not json", encoding="utf-8")
    assert run_module.main([*arguments([]), "--dir", str(shaped)]) == 2
    # --assert-only reads records only: an absent binary is no refusal, an
    # empty record is, and it names itself
    assert run_module.main([
        *arguments([]), "--assert-only", "--dir", str(tmp_path / "tier-assert-empty"),
        "--claude", str(tmp_path / "absent"),
    ]) == 2
    assert "no probe to assert" in capsys.readouterr().err
    # --jobs below a probe's concurrent legs: probe shaped holds a waiting
    # leg when it carries a second, condition-gated leg
    paired = shaped_probe_dir(tmp_path, caps=(0.5, 0.5))
    monkeypatch.setattr(runner, "PROBES_DIR", paired)
    paired_dir = tmp_path / "tier-paired"
    paired_dir.mkdir()
    assert run_module.main([
        "shaped", "--dir", str(paired_dir), "--jobs", "1",
        "--claude", str(world_claude(tmp_path)),
        "--claude-home", str(tmp_path / "claude"), "--plugin", str(REPO_PLUGIN),
    ]) == 2
    assert "below the 2 legs" in capsys.readouterr().err
    monkeypatch.setattr(runner, "PROBES_DIR", probes)  # discovery again
    # claude missing
    assert run_module.main([*arguments([]), "--claude", str(tmp_path / "absent")]) == 2
    # claude below the roster's floor
    old = tmp_path / "old-claude.sh"
    old.write_text("#!/bin/sh\necho 'world-claude 0.1.2'\n", encoding="utf-8")
    old.chmod(0o755)
    assert run_module.main([*arguments([]), "--claude", str(old)]) == 2
    # build drift: on a fresh tier without --plugin, before anything is made
    from unittest.mock import patch as mock_patch

    from tests.e2e import run as driver

    drift_args = ["--dir", str(tmp_path / "tier"), "--claude", str(world_claude(tmp_path)),
                  "--claude-home", str(tmp_path / "claude")]
    with mock_patch.object(driver, "build_drift", lambda: "generated drift"):
        assert run_module.main(drift_args) == 2
        assert not (tmp_path / "tier" / SMOKE_JSON).exists()
    # a --dir the loader refuses: the remedy is the good --dir beside it
    bad = tmp_path / "a dir'with a quote"
    assert run_module.main([
        "--claude", str(world_claude(tmp_path)), "--claude-home", str(tmp_path / "claude"),
        "--dir", str(bad),
    ]) == 2
    assert not bad.exists()
    # a running tier: the pid is alive, the remedy is the kill it names
    tier = tmp_path / "tier"
    tier.mkdir()
    smoke = tier / "smoke.json"
    smoke.write_text(json.dumps({"probes": {}, "running": {"pid": os.getpid(), "children": []}}), encoding="utf-8")
    assert run_module.main([*drift_args]) == 2
    smoke.write_text(json.dumps({"probes": {}, "running": {}, "totals": {"cost_usd": 0.0},
                                 "total_usd": 30.0}), encoding="utf-8")
    # the remedy: the same command now runs
    assert run_module.main([*drift_args]) == 0


# --------------------------------------------------------------------------
# rn::retry, rn::total


def test_retry(smoke_env, tmp_path, monkeypatch):
    """A probe failing its first try is tried once more, in a second
    directory; no third try; a new directory does not inherit."""
    probes = shaped_probe_dir(tmp_path, fail_exit=0)
    code, tier = run_tier(tmp_path, monkeypatch, probes, probes=("shaped",),
                          tier_dir=tmp_path / "tier-retry")
    assert code == 0
    smoke = read_json(tier / "smoke.json")
    assert smoke["probes"]["shaped"]["state"] == "passed"
    assert len(smoke["probes"]["shaped"]["tries"]) == 1
    # A probe that fails both tries: exit 1, exactly two tries, no third,
    # and both tries' session records are gone (5.3: every judged try).
    probes_fail = shaped_probe_dir(tmp_path, fail_exit=1, tries_fail=(1, 2))
    code, tier = run_tier(tmp_path, monkeypatch, probes_fail, probes=("shaped",),
                          tier_dir=tmp_path / "tier-fail")
    assert code == 1
    smoke = read_json(tier / "smoke.json")
    assert len(smoke["probes"]["shaped"]["tries"]) == 2
    assert smoke["probes"]["shaped"]["state"] == "failed"
    assert (tier / "p90_shaped.1").is_dir() and (tier / "p90_shaped.2").is_dir()
    assert not (tier / "p90_shaped.3").exists()
    # both tries' session records are gone from the home (5.3: every judged
    # try): each try's sid, read from the smoke record, left no folder and
    # no transcript behind (WR-e2e-smoke-7).
    for name in ("p90_shaped.1", "p90_shaped.2"):
        run_dir = tier / name / "one"
        command = read_json(run_dir / "attempt-1" / "command.json")
        slug = platform_slug(run_dir / "project")
        folder = Path(command["claude_home"]) / "projects" / slug
        for entry in read_json(run_dir / "run.json")["attempts"]:
            sid = entry["session_id"]
            assert sid, name
            assert not (folder / sid).exists(), name
            assert not (folder / f"{sid}.jsonl").exists(), name
    # fail, pass: the second try is the probe's second directory, and the
    # probe passes at it (rn::retry's worked example).
    probes_mixed = shaped_probe_dir(tmp_path, fail_exit=1, tries_fail=(1,))
    code, tier = run_tier(tmp_path, monkeypatch, probes_mixed, probes=("shaped",),
                          tier_dir=tmp_path / "tier-mixed")
    assert code == 0
    smoke = read_json(tier / "smoke.json")
    assert smoke["probes"]["shaped"]["state"] == "passed"
    assert len(smoke["probes"]["shaped"]["tries"]) == 2
    assert (tier / "p90_shaped.2").is_dir()
    # A new directory runs the probe again from try 1.
    code, fresh = run_tier(tmp_path, monkeypatch, probes_fail, probes=("shaped",),
                           tier_dir=tmp_path / "tier-fresh")
    assert len(read_json(fresh / "smoke.json")["probes"]["shaped"]["tries"]) == 2


def test_total(smoke_env, tmp_path, monkeypatch, capsys):
    """Booked plus caps equal to the total runs, a cent more is not_run; a
    stopped leg books its cap; a judged try's reservation is released, so
    the retry is measured against what was booked, not booked twice."""
    # Two shaped probes, each cap 0.5: with a total of 1.0 the two caps
    # equal the total and both run; with a cent less the second is not run.
    probes = shaped_probe_dir(tmp_path, count=2)
    both = ("shaped", "shaped1")
    code, tier = run_tier(tmp_path, monkeypatch, probes, probes=both,
                          extra=("--total", "1.0"), tier_dir=tmp_path / "tier-eq")
    assert code == 0
    smoke = read_json(tier / "smoke.json")
    assert smoke["probes"]["shaped"]["state"] == "passed"
    assert smoke["probes"]["shaped1"]["state"] == "passed"
    code, tier = run_tier(tmp_path, monkeypatch, probes, probes=both,
                          extra=("--total", "0.99"), tier_dir=tmp_path / "tier-cent")
    assert code == 1
    smoke = read_json(tier / "smoke.json")
    assert smoke["probes"]["shaped"]["state"] == "passed"
    assert smoke["probes"]["shaped1"]["state"] == "not_run"
    assert read_json(tier / "report.json")["not_run"] == ["shaped1"]
    # A stopped leg books its cap: a cap of 0.5 books 0.5, so a total of
    # 0.5 leaves nothing for a second probe.
    probes_stop = shaped_probe_dir(tmp_path, stop_at_once=True, budget=0.5)
    code, tier = run_tier(tmp_path, monkeypatch, probes_stop, probes=("shaped",),
                          extra=("--total", "0.5"), tier_dir=tmp_path / "tier-stop")
    assert code == 0
    smoke = read_json(tier / "smoke.json")
    leg = smoke["probes"]["shaped"]["tries"][-1]["legs"]["one"]
    assert leg["state"] == "stopped"
    assert leg["cost_usd"] == 0.5
    # The worked example (rn::total): cap 0.5, the first try failing at
    # 0.05 booked, a total of 1.0 -- booked 0.05 and the released
    # reservation give the second try, which the booked-twice form refuses.
    probes_retry = shaped_probe_dir(tmp_path, fail_exit=1, tries_fail=(1,), budget=0.5)
    code, tier = run_tier(tmp_path, monkeypatch, probes_retry, probes=("shaped",),
                          extra=("--total", "1.0"), tier_dir=tmp_path / "tier-retry")
    assert code == 0  # the second try passes at its own directory
    smoke = read_json(tier / "smoke.json")
    assert smoke["probes"]["shaped"]["state"] == "passed"
    assert len(smoke["probes"]["shaped"]["tries"]) == 2
    # A retry the total refuses: its try's legs are not_run, the probe goes
    # into not_run with them, and the remedy is printed (R2).
    probes_short = shaped_probe_dir(tmp_path, fail_exit=1, tries_fail=(1, 2), budget=0.5)
    code, tier = run_tier(tmp_path, monkeypatch, probes_short, probes=("shaped",),
                          extra=("--total", "0.5"), tier_dir=tmp_path / "tier-short")
    assert code == 1
    smoke = read_json(tier / "smoke.json")
    state = smoke["probes"]["shaped"]
    assert state["state"] == "not_run"
    assert len(state["tries"]) == 2
    assert all(leg["state"] == "not_run" for leg in state["tries"][1]["legs"].values())
    printed = capsys.readouterr().err
    assert "pass --total <more>" in printed, printed
    assert read_json(tier / "report.json")["not_run"] == ["shaped"]


# --------------------------------------------------------------------------
# rn::sequence, rn::shared_dir


def test_sequence(smoke_env, tmp_path, monkeypatch):
    """B starts after A's condition holds; a raising condition is false and
    logged; the legs' order is the probe's (rn::sequence)."""
    probes = shaped_probe_dir(tmp_path, raise_condition=True)
    code, tier = run_tier(tmp_path, monkeypatch, probes, probes=("shaped",),
                          tier_dir=tmp_path / "tier-raise")
    assert code == 1  # the leg never started: judged as it stands
    smoke = read_json(tier / "smoke.json")
    assert any("raised" in warning for warning in smoke.get("warnings", []))
    # The ordering, over a real condition (rn::sequence): leg two waits for
    # the marker leg one's world scatters at its session's end. Without the
    # scatter the condition never holds: two is not_run and starts no
    # attempt -- the one thing legs started at once cannot give.
    probes_wait = shaped_probe_dir(tmp_path, caps=(0.5, 0.5), scatter=False)
    code, tier = run_tier(tmp_path, monkeypatch, probes_wait, probes=("shaped",),
                          tier_dir=tmp_path / "tier-wait")
    assert code == 1
    smoke = read_json(tier / "smoke.json")
    legs = smoke["probes"]["shaped"]["tries"][-1]["legs"]
    assert legs["two"]["state"] == "not_run"
    assert not (tier / "p90_shaped.1" / "one" / "attempt-2").exists()
    # With the scatter the condition holds at one's end: two runs at the
    # shared directory's second attempt and the probe passes.
    probes_ordered = shaped_probe_dir(tmp_path, caps=(0.5, 0.5), scatter=True)
    code, tier = run_tier(tmp_path, monkeypatch, probes_ordered, probes=("shaped",),
                          tier_dir=tmp_path / "tier-order")
    assert code == 0
    smoke = read_json(tier / "smoke.json")
    assert smoke["probes"]["shaped"]["state"] == "passed"
    assert (tier / "p90_shaped.1" / "one" / "attempt-2").is_dir()
    record = read_json(tier / "p90_shaped.1" / "one" / "run.json")
    assert len(record["attempts"]) == 2


def test_stop_warns(smoke_env, tmp_path, monkeypatch):
    """A stop condition that raises is false and logged, and the leg still
    ends -- at its own end, the stop deciding nothing (5.1;
    WR-e2e-smoke-18)."""
    probes = shaped_probe_dir(tmp_path, stop_raise=True, sleep=1)
    code, tier = run_tier(tmp_path, monkeypatch, probes, probes=("shaped",),
                          tier_dir=tmp_path / "tier-stopwarn")
    assert code == 0  # the leg ended and the probe passed
    smoke = read_json(tier / "smoke.json")
    assert any(
        "a stop condition of p90_shaped.one raised" in one
        for one in smoke.get("warnings", [])
    ), smoke.get("warnings")
    assert smoke["probes"]["shaped"]["tries"][-1]["legs"]["one"]["state"] == "ended"


def test_shared_dir(smoke_env, tmp_path, monkeypatch):
    """Two legs in one run directory (probe 10): two attempts, each leg's
    ``--max-budget-usd`` its own cap; the first's entry is a stop."""
    code, tier = run_tier(tmp_path, monkeypatch, runner.PROBES_DIR, probes=("identity",),
                          tier_dir=tmp_path / "tier-shared")
    assert code == 0
    smoke = read_json(tier / "smoke.json")["probes"]["identity"]
    first = smoke["tries"][-1]["legs"]["first"]
    second = smoke["tries"][-1]["legs"]["second"]
    assert first["state"] == "stopped"
    first_command = read_json(Path(first["run_dir"]) / "attempt-1" / "command.json")
    second_command = read_json(Path(second["run_dir"]) / "attempt-2" / "command.json")
    first_argv = " ".join(first_command["argv"])
    second_argv = " ".join(second_command["argv"])
    assert "--max-budget-usd 2.0" in first_argv or "--max-budget-usd 2" in first_argv
    assert "--max-budget-usd 1.0" in second_argv or "--max-budget-usd 1" in second_argv
    assert first["run_dir"] == second["run_dir"]
    record = read_json(Path(first["run_dir"]) / "run.json")
    assert len(record["attempts"]) == 2
    entry = record["attempts"][-1]
    assert entry["killed"] is True and entry["kill"] == "stopped"
    # Every path the report names as left exists, and the shared directory's
    # two session records are not among them: what stays is named once, after
    # the run directory's last removal (widen-e2e-smoke-r2-C2-2). Probe 10's
    # world leaves only memory/ -- named, but nothing here to prove it with.
    report = read_json(tier / "report.json")
    # Every path the report names as left is a bare path, never a refusal's
    # sentence (a path, a colon and words: run.py::_remove_records writes
    # the refusal into left_outside by design -- ORCH-823). A refusal here
    # means a child died mid-write, so the tier's warnings are shown with it.
    refusals = [
        one for one in report["left_outside"]
        if one.startswith("/") and ": " in one
    ]
    assert refusals == [], refusals + (read_json(tier / "smoke.json").get("warnings") or [])
    for one in report["left_outside"]:
        if one.startswith("/") and ": " not in one:
            assert Path(one).exists(), one
    assert "smoke-identity-second" not in "\n".join(report["left_outside"])
    # The attempt each leg took is written into the trial's leg row at its
    # spawn: the one key every later read of the run record goes by
    # (widen-e2e-smoke-r2-C1-2).
    assert smoke["tries"][-1]["legs"]["first"]["attempt"] == 1
    assert smoke["tries"][-1]["legs"]["second"]["attempt"] == 2
    # A crashed second leg whose child ended before its driver recorded an
    # attempt: the leg reads back crashed at 0.0, from the entry with its
    # own n and no other -- never the shared record's last entry, the first
    # leg's (widen-e2e-smoke-r2-C1-2).
    from types import SimpleNamespace

    from tests.e2e.smoke import run as run_module

    crashed_dir = tmp_path / "run-second-crashed"
    crashed_dir.mkdir()
    (crashed_dir / "run.json").write_text(json.dumps({"attempts": [
        {"n": 1, "session_id": "smoke-share-one", "cost_usd": 0.2},
    ]}), encoding="utf-8")
    unit = SimpleNamespace(jobs={}, trial={})
    unit.jobs["second"] = {
        "attempt": 2,
        "run_dir": str(crashed_dir),
        "process": SimpleNamespace(returncode=1),
    }
    run_module._read_back_leg(unit, SimpleNamespace(name="second"))
    job = unit.jobs["second"]
    assert job["state"] == "crashed"
    assert job["session_id"] == ""
    assert job["cost_usd"] == pytest.approx(0.0)


# --------------------------------------------------------------------------
# rn::crash, rn::interrupt, rn::resume


def test_crash(smoke_env, tmp_path, monkeypatch):
    """A child whose session fails leaves the leg crashed, and the runner
    ends its session's group; the group of a live session is ended only
    with its proof, and a failing proof kills nothing (rn::crash)."""
    probes = shaped_probe_dir(tmp_path, fail_exit=1, tries_fail=(1, 2))
    code, tier = run_tier(tmp_path, monkeypatch, probes, probes=("shaped",),
                          tier_dir=tmp_path / "tier-crash")
    assert code == 1
    smoke = read_json(tier / "smoke.json")
    assert smoke["probes"]["shaped"]["tries"][-1]["legs"]["one"]["state"] == "crashed"
    # The runner ended the crashed child's session group, and logged it.
    assert any("session group" in warning for warning in smoke.get("warnings", []))


def test_crash_with_stale_final(smoke_env, tmp_path, monkeypatch):
    """A stale final entry of an earlier, ended run, beside a child that
    crashes on a strip target that is missing: the spawn removes the stale
    evidence, and the child's own non-zero exit makes the leg crashed,
    whatever the stale entry said (5.1; WR-e2e-smoke-5)."""
    tier = tmp_path / "tier-stale"
    stale_dir = tier / "p90_shaped.1" / "one"
    stale_dir.mkdir(parents=True)
    (stale_dir / "leg-one-final.json").write_text(json.dumps(
        {"n": 1, "exit_code": 0, "session_id": "smoke-earlier-run", "killed": False,
         "kill": "", "cost_usd": 0.05, "timed_out": False},
    ), encoding="utf-8")
    # The earlier run's own attempt, booked healthy in the run record: what
    # the read-back would believe when the child's own exit is ignored.
    (stale_dir / "run.json").write_text(json.dumps(
        {"attempts": [{"n": 1, "session_id": "smoke-earlier-run", "exit_code": 0,
                       "killed": False, "kill": "", "cost_usd": 0.05}],
         "cost_usd": 0.05, "warnings": []},
    ), encoding="utf-8")
    # The tier's record of the earlier run stands: the resume runs the
    # probe anew in the first try's directory, where the stale file waits.
    (tier / SMOKE_JSON).write_text(json.dumps(
        {"probes": {}, "totals": {"cost_usd": 0.0}, "total_usd": 30.0, "running": {}},
    ), encoding="utf-8")
    probes = shaped_probe_dir(tmp_path, strip=("py/absent.sh",))
    code, tier = run_tier(tmp_path, monkeypatch, probes, probes=("shaped",),
                          tier_dir=tier)
    assert code == 1  # both tries crashed, the probe failed
    smoke = read_json(tier / "smoke.json")
    state = smoke["probes"]["shaped"]
    assert state["state"] == "failed"
    for trial in state["tries"]:
        assert trial["legs"]["one"]["state"] == "crashed"
    # The stale entry went at the spawn, before the child ran.
    assert not (tier / "p90_shaped.1" / "one" / "leg-one-final.json").is_file()


def test_crash_group_proofs(smoke_env, tmp_path, monkeypatch):
    """The group end, by its proofs, over a session that lives (rn::crash):
    the world with a sleeping plan, its own group, the run's plugin flag in
    its command line."""
    world_dir = tmp_path / "world-sleep"
    world_dir.mkdir()
    (world_dir / "sleeper.json").write_text(
        json.dumps({"sleep": 30, "session_id": "smoke-sleep"}), encoding="utf-8")
    real_run = tmp_path / "run-real"
    (real_run / "plugin").mkdir(parents=True)
    attempt = tmp_path / "attempt-x"
    attempt.mkdir()

    def live_session(plugin_dir: Path):
        return subprocess.Popen(
            [sys.executable, "-B", str(WORLD), "-p", "hi",
             "--plugin-dir", str(plugin_dir)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env={**os.environ, "SMOKE_WORLD": str(world_dir), "SMOKE_LEG": "sleeper",
                 "CLAUDE_CONFIG_DIR": str(tmp_path / "claude")},
            start_new_session=True,
        )

    def ps_shows(pid: int) -> bool:
        return bool(subprocess.run(
            ["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True,
        ).stdout.strip())

    # A session of another plugin: the ps proof fails, and nothing is killed.
    stranger = live_session(tmp_path / "another-plugin")
    (attempt / "pid").write_text(str(stranger.pid), encoding="utf-8")
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline and not ps_shows(stranger.pid):
        time.sleep(0.25)
    assert runner.end_session_group(attempt, real_run) == "no ps"
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and stranger.poll() is None:
        time.sleep(0.25)
    assert stranger.poll() is None  # the failing proof killed nothing
    # The ps proof reads the plugin of THIS run: the session is ended.
    live = live_session(real_run / "plugin")
    (attempt / "pid").write_text(str(live.pid), encoding="utf-8")
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline and not ps_shows(live.pid):
        time.sleep(0.25)
    assert runner.end_session_group(attempt, real_run) == "ended"
    live.wait(timeout=30)
    assert live.poll() is not None  # the session is gone
    # A pid that is no integer above 1 kills nothing.
    (attempt / "pid").write_text("0", encoding="utf-8")
    assert runner.end_session_group(attempt, real_run) == "no pid"
    if stranger.poll() is None:  # the stranger sleeps on: ended by its pid
        stranger.kill()
        stranger.wait(timeout=30)
    # The leg's own attempt, recorded at its spawn, is the one whose group
    # ends: in a shared run directory the highest-numbered attempt is the
    # other leg's (5.1 row 2; WR-e2e-smoke-C1-5).
    from types import SimpleNamespace

    from tests.e2e.smoke import run as run_module

    shared = tmp_path / "run-shared"
    (shared / "plugin").mkdir(parents=True)
    own = live_session(shared / "plugin")
    other = live_session(shared / "plugin")
    own_attempt = shared / "attempt-1"
    other_attempt = shared / "attempt-2"
    own_attempt.mkdir(parents=True, exist_ok=True)
    other_attempt.mkdir(parents=True, exist_ok=True)
    (own_attempt / "pid").write_text(str(own.pid), encoding="utf-8")
    (other_attempt / "pid").write_text(str(other.pid), encoding="utf-8")
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline and not (ps_shows(own.pid) and ps_shows(other.pid)):
        time.sleep(0.25)
    unit = SimpleNamespace(
        probe=SimpleNamespace(id="p90_shaped"),
        jobs={"one": {"run_dir": str(shared), "attempt": 1}},
    )
    smoke: dict = {}
    run_module._end_session_group(smoke, unit, SimpleNamespace(name="one"))
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline and own.poll() is None:
        time.sleep(0.25)
    assert own.poll() is not None  # the leg's own group: ended
    assert other.poll() is None    # the other leg's attempt: alive
    assert any("session group in attempt-1" in one for one in smoke.get("warnings", []))
    if other.poll() is None:
        other.kill()
        other.wait(timeout=30)
    # A leg recorded for an attempt that is not there: the leg made no
    # attempt of its own -- the directory's only attempt is the other leg's
    # (probe 10's shared run directory), and its session stays alive
    # (WR-e2e-smoke-C1-5).
    lone = tmp_path / "run-lone"
    (lone / "plugin").mkdir(parents=True)
    keeper = live_session(lone / "plugin")
    only = lone / "attempt-1"
    only.mkdir()
    (only / "pid").write_text(str(keeper.pid), encoding="utf-8")
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline and not ps_shows(keeper.pid):
        time.sleep(0.25)
    unit = SimpleNamespace(
        probe=SimpleNamespace(id="p90_shaped"),
        jobs={"one": {"run_dir": str(lone), "attempt": 2}},
    )
    log: dict = {}
    run_module._end_session_group(log, unit, SimpleNamespace(name="one"))
    time.sleep(1.0)
    assert keeper.poll() is None  # attempt-1's session: alive, not the leg's
    assert any("made no attempt of its own" in one for one in log.get("warnings", []))
    keeper.kill()
    keeper.wait(timeout=30)
    # A leg with nothing recorded at all -- no attempt in its job, no final
    # entry -- ends nothing either, and the warning says so
    # (widen-e2e-smoke-r2-C2-3).
    unrecorded = tmp_path / "run-none"
    (unrecorded / "plugin").mkdir(parents=True)
    waiter = live_session(unrecorded / "plugin")
    blank = unrecorded / "attempt-1"
    blank.mkdir()
    (blank / "pid").write_text(str(waiter.pid), encoding="utf-8")
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline and not ps_shows(waiter.pid):
        time.sleep(0.25)
    unit = SimpleNamespace(
        probe=SimpleNamespace(id="p90_shaped"),
        jobs={"one": {"run_dir": str(unrecorded)}},
    )
    log_none: dict = {}
    run_module._end_session_group(log_none, unit, SimpleNamespace(name="one"))
    time.sleep(1.0)
    assert waiter.poll() is None  # nothing recorded: nothing is ended
    assert any("made no attempt of its own" in one for one in log_none.get("warnings", []))
    waiter.kill()
    waiter.wait(timeout=30)


def test_the_group_end_proof_reads_the_whole_line_under_columns(
        smoke_env, tmp_path, monkeypatch):
    """The ps proof is read at ps's own unlimited width (-ww, ORCH-1952):
    with COLUMNS=40 in the environment the proof's read is not cut before
    the ``--plugin-dir`` path that ends the command line, and a session of
    this run whose line is longer than the width is still ended. A plain
    read cuts at COLUMNS even into a pipe (procps), the proof fails closed
    as ``no ps`` and the crashed session's group is left running; one
    ``-w`` alone cuts at procps' 132-column floor, so the flag stands past
    column 132 here and the line ends with exactly this run's plugin path
    (held by the row cfp400-end-session-group-ps-width in
    e2e_smoke_breaks.json). The group's own signal is taken by a recorder
    of ``os.killpg`` -- no real signal leaves the test -- and the child is
    ended in the finally through its own handle. The test sets COLUMNS
    itself, so it holds on every interpreter -- among them Ubuntu's
    3.12.3, whose readline puts COLUMNS=80 into the process without a
    terminal."""
    world_dir = tmp_path / "world-columns"
    world_dir.mkdir()
    (world_dir / "sleeper.json").write_text(
        json.dumps({"sleep": 30, "session_id": "smoke-columns"}), encoding="utf-8")
    real_run = tmp_path / "run-columns-real"
    real_run.mkdir()
    attempt = tmp_path / "attempt-columns"
    attempt.mkdir()
    # the command line to read: a 150-character prompt carries the flag
    # past procps' 132-column single -w floor, and the line ENDS with this
    # run's own plugin path -- the place a cut line loses its proof
    own_plugin = real_run / "plugin"
    killed = []
    live = subprocess.Popen(
        [sys.executable, "-B", str(WORLD), "-p", "p" * 150,
         "--plugin-dir", str(own_plugin)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        env={**os.environ, "SMOKE_WORLD": str(world_dir), "SMOKE_LEG": "sleeper",
             "CLAUDE_CONFIG_DIR": str(tmp_path / "claude")},
        start_new_session=True,
    )
    try:
        (attempt / "pid").write_text(str(live.pid), encoding="utf-8")
        seen = ""
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            seen = subprocess.run(
                ["ps", "-ww", "-o", "command=", "-p", str(live.pid)],
                capture_output=True, text=True,
            ).stdout.strip()
            if seen.endswith(str(own_plugin)):
                break
            time.sleep(0.25)
        assert seen.endswith(str(own_plugin)), seen  # this run's own line
        # the flag stands past column 132, where a single -w still cuts
        assert seen.index("--plugin-dir") > 132, seen
        # the child inherits COLUMNS=40 from this process (monkeypatched)
        monkeypatch.setenv("COLUMNS", "40")
        with monkeypatch.context() as quiet:
            # the recorder stands in place of the group's signal: it
            # records and passes nothing on
            quiet.setattr(runner.os, "killpg",
                          lambda group, sig: killed.append((group, sig)))
            assert runner.end_session_group(attempt, real_run) == "ended"
        assert killed == [(os.getpgid(live.pid), signal.SIGTERM)], killed
    finally:
        if live.poll() is None:
            live.kill()
            live.wait(timeout=30)


def test_interrupt(smoke_env, tmp_path, monkeypatch):
    """An interrupt ends the children, the report says interrupted, and the
    command exits 130 (rn::interrupt). The tier runs as a child process of
    this one -- the test's own process is never signalled -- and the
    SIGTERM goes to the child once its leg's session is live, whose world
    sleeps 30, so the signal cannot arrive at a tier already done."""
    probes = shaped_probe_dir(tmp_path, minutes=5, stop_at_once=False, sleep=30)
    tier = tmp_path / "tier-i"
    child = tmp_path / "interrupt-child.py"
    child.write_text(
        "import sys\n"
        f"sys.path.insert(0, {str(NEXT)!r})\n"
        "from tests.e2e.smoke import runner, run\n"
        f"runner.PROBES_DIR = {str(probes)!r}\n"
        "sys.exit(run.main([\n"
        "    'shaped', '--dir', %r, '--jobs', '1',\n"
        "    '--plugin', %r, '--claude', %r, '--claude-home', %r,\n"
        "]))\n" % (str(tier), str(REPO_PLUGIN), str(world_claude(tmp_path)),
                   str(tmp_path / "claude")),
        encoding="utf-8",
    )
    process = start_tier_child(tmp_path, child)
    # The leg's session, live: the driver's pid file of the first attempt.
    pid_file = tier / "p90_shaped.1" / "one" / "attempt-1" / "pid"
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline and not pid_file.is_file():
        if process.poll() is not None:
            break  # the tier ended on its own: the assert below says so
        time.sleep(0.25)
    assert pid_file.is_file(), (
        f"the tier's session never started: exit {process.poll()}, "
        f"stderr {process.stderr.read() if process.poll() is not None else b''!r}"
    )
    # The signal is the child's alone.
    process.send_signal(signal.SIGTERM)
    code = process.wait(timeout=120)
    assert code == 130, code
    report = read_json(tier / "report.json")
    assert report["interrupted"] is True


def test_resume(smoke_env, tmp_path, monkeypatch, capsys):
    """After a kill of the runner: the refused command names the living
    child and its remedy; the resume closes the killed try with its booked
    cost, runs the rest anew in a new directory, keeps the judged tries,
    removes what was left and counts the totals (rn::resume)."""
    from tests.e2e.smoke import run as run_module

    # The shaped probe fails its first try (the child crashes with it), and
    # its second try naps, so the runner is killed mid-try-2: the record
    # then holds a judged try one and an unjudged try two with a live child.
    probes = shaped_probe_dir(tmp_path, sleep=10, fail_exit=1, tries_fail=(1,))
    # The resume's calls run in this process: they discover through the
    # module global, which knows the shaped probes only when told.
    monkeypatch.setattr(runner, "PROBES_DIR", probes)
    tier = tmp_path / "tier-r"
    child = tmp_path / "resume-child.py"
    child.write_text(
        "import sys\n"
        f"sys.path.insert(0, {str(NEXT)!r})\n"
        "from tests.e2e.smoke import runner, run\n"
        f"runner.PROBES_DIR = {str(probes)!r}\n"
        "sys.exit(run.main([\n"
        "    'shaped', '--dir', %r, '--jobs', '1',\n"
        "    '--plugin', %r, '--claude', %r, '--claude-home', %r,\n"
        "]))\n" % (str(tier), str(REPO_PLUGIN), str(world_claude(tmp_path)),
                   str(tmp_path / "claude")),
        encoding="utf-8",
    )
    process = start_tier_child(tmp_path, child)
    pid_file = tier / "p90_shaped.2" / "one" / "attempt-1" / "pid"
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline and not pid_file.is_file():
        if process.poll() is not None:
            break  # the tier ended on its own: the asserts below say so
        time.sleep(0.25)
    assert pid_file.is_file()
    # The kill of the runner: abrupt, no report, the record's running block
    # left standing.
    os.kill(process.pid, signal.SIGKILL)
    process.wait(timeout=30)
    smoke = read_json(tier / "smoke.json")
    child_pid = (smoke.get("running") or {}).get("children", [])[0]
    assert child_pid and (smoke.get("running") or {}).get("pid")
    # The first resume is refused while the recorded child lives, and the
    # remedy it names is the kill that works.
    arguments = [
        "shaped", "--dir", str(tier), "--plugin", str(REPO_PLUGIN),
        "--claude", str(world_claude(tmp_path)), "--claude-home", str(tmp_path / "claude"),
    ]
    assert run_module.main(arguments) == 2
    assert f"kill {child_pid}" in capsys.readouterr().err
    os.kill(child_pid, signal.SIGTERM)  # the remedy, as a person types it
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline and _pid_alive(child_pid):
        time.sleep(0.25)
    # The killed try's booked cost, as the driver lays it down: the world's
    # session completed and booked before the runner died. The session's
    # records lie under the sid the attempt names; a memory note beside
    # them.
    run_dir = tier / "p90_shaped.2" / "one"
    record = read_json(run_dir / "run.json")
    record["attempts"] = [{
        "n": 1, "session_id": "smoke-leftbehind", "exit_code": 0, "killed": True,
        "kill": "stopped", "seconds": 1.0, "cost_usd": 0.05, "agent_starts": 0,
        "timed_out": False, "watch_error": "",
    }]
    (run_dir / "run.json").write_text(json.dumps(record), encoding="utf-8")
    # The closed leg's printed cost, read from the attempt's own result
    # record (ORCH-315): a closed leg whose attempt printed 0.07 is booked
    # 0.07 printed, not 0.0.
    result_file = run_dir / "attempt-1" / "result.json"
    result_file.write_text(json.dumps({"total_cost_usd": 0.07}), encoding="utf-8")
    # The world's own records of the interrupted try (session
    # smoke-shaped-one) stand under this try's folder; the rewrite above
    # supersedes that identity, and the sweep of the closed try takes what
    # its record names. The superseded records go with the rewrite, so the
    # third try's id is alone in the home, as a real run's ids are
    # (ORCH-310: the records are found by the session id).
    slug = platform_slug(run_dir / "project")
    superseded = tmp_path / "claude" / "projects" / slug
    for orphan in (superseded / "smoke-shaped-one",
                   superseded / "smoke-shaped-one.jsonl"):
        if orphan.is_dir() and not orphan.is_symlink():
            shutil.rmtree(orphan)
        elif orphan.exists() or orphan.is_symlink():
            orphan.unlink()
    session = tmp_path / "claude" / "projects" / slug / "smoke-leftbehind"
    session.mkdir(parents=True, exist_ok=True)
    (session / "a-record.json").write_text("{}\n", encoding="utf-8")
    (tmp_path / "claude" / "projects" / slug / "smoke-leftbehind.jsonl").write_text(
        "{}\n", encoding="utf-8")
    memory = session.parent / "memory"
    memory.mkdir(parents=True, exist_ok=True)
    (memory / "note.md").write_text("a memory note\n", encoding="utf-8")
    # The resume: the killed try closed with its booked cost, the probe's
    # third try in a new directory.
    monkeypatch.setenv("SMOKE_CALLER_PROOF", "1")
    assert run_module.main(arguments) == 0
    smoke = read_json(tier / "smoke.json")
    state = smoke["probes"]["shaped"]
    assert state["state"] == "passed"
    assert [one["try"] for one in state["tries"]] == [1, 2, 3]
    assert state["tries"][0]["judged"] is True
    assert state["tries"][1]["judged"] is True and state["tries"][1]["closed"] is True
    assert state["tries"][1]["legs"]["one"]["cost_usd"] == 0.05
    # the printed sum is the attempt's own result's (ORCH-315)
    assert state["tries"][1]["legs"]["one"]["printed_usd"] == pytest.approx(0.07)
    # The closed leg's state comes from the entry its one key names: the
    # planted leg was killed stopped, and no row carries a state outside
    # 3.1's five (widen-e2e-smoke-r2-C2-1).
    assert state["tries"][1]["legs"]["one"]["state"] == "stopped"
    for one in state["tries"]:
        for leg in one["legs"].values():
            assert leg["state"] in runner.STATES, (one["try"], leg)
    assert (tier / "p90_shaped.2").is_dir() and (tier / "p90_shaped.3").is_dir()
    booked = round(sum(
        float(leg["cost_usd"])
        for one in state["tries"] for leg in one["legs"].values()
    ), 4)
    assert smoke["totals"]["cost_usd"] == pytest.approx(booked)
    # The sweep took the killed try's session records; memory/ stays, named.
    assert not session.exists()
    assert not (tmp_path / "claude" / "projects" / slug / "smoke-leftbehind.jsonl").exists()
    assert (session.parent / "memory").is_dir()
    assert any("memory" in one for one in smoke.get("left_outside", []))
    # Every path the sweep named as left exists: what stays is named once,
    # after the run directory's last removal (widen-e2e-smoke-r2-C2-2).
    for one in smoke.get("left_outside", []):
        if one.startswith("/") and ": " not in one:
            assert Path(one).exists(), one
    # Another resume judges nothing again: the probe judged twice is done.
    assert run_module.main(arguments) == 0
    assert len(read_json(tier / "smoke.json")["probes"]["shaped"]["tries"]) == 3
    # A probe that failed both tries is judged whole: the resume runs no
    # third try for it (5.2: a probe judged twice is finished).
    probes_f = shaped_probe_dir(tmp_path, fail_exit=1, tries_fail=(1, 2))
    monkeypatch.setattr(runner, "PROBES_DIR", probes_f)
    tier_f = tmp_path / "tier-rf"
    arguments_f = [
        "shaped", "--dir", str(tier_f), "--plugin", str(REPO_PLUGIN),
        "--claude", str(world_claude(tmp_path)), "--claude-home", str(tmp_path / "claude"),
    ]
    assert run_module.main(arguments_f) == 1
    state_f = read_json(tier_f / "smoke.json")["probes"]["shaped"]
    assert [one["try"] for one in state_f["tries"]] == [1, 2]
    assert state_f["state"] == "failed"
    assert run_module.main(arguments_f) == 1  # the resume, not a third try
    state_f = read_json(tier_f / "smoke.json")["probes"]["shaped"]
    assert [one["try"] for one in state_f["tries"]] == [1, 2]
    assert state_f["state"] == "failed"
    assert not (tier_f / "p90_shaped.3").exists()
    # An unparsable smoke.json is refused (5.1).
    (tier / "smoke.json").write_text("{not json", encoding="utf-8")
    assert run_module.main(arguments) == 2


def _pid_alive(pid) -> bool:
    try:
        os.kill(int(pid), 0)
    except (ProcessLookupError, TypeError, ValueError):
        return False
    return True


def test_resume_cost_after_interrupt(smoke_env, tmp_path, monkeypatch):
    """An interrupt (SIGTERM, the graceful path) followed by a resume
    counts the booked spend once: the closed try's legs carry their own
    attempts' cost, replaced, never added to the read-back the interrupt's
    record already carries, and the record's totals equal what the run
    records booked (5.2; WR-e2e-smoke-6)."""
    from tests.e2e.smoke import run as run_module

    probes = shaped_probe_dir(tmp_path, sleep=5)
    monkeypatch.setattr(runner, "PROBES_DIR", probes)
    tier = tmp_path / "tier-interrupt"
    child = tmp_path / "cost-interrupt-child.py"
    child.write_text(
        "import sys\n"
        f"sys.path.insert(0, {str(NEXT)!r})\n"
        "from tests.e2e.smoke import runner, run\n"
        f"runner.PROBES_DIR = {str(probes)!r}\n"
        "sys.exit(run.main([\n"
        "    'shaped', '--dir', %r, '--jobs', '1',\n"
        "    '--plugin', %r, '--claude', %r, '--claude-home', %r,\n"
        "]))\n" % (str(tier), str(REPO_PLUGIN), str(world_claude(tmp_path)),
                   str(tmp_path / "claude")),
        encoding="utf-8",
    )
    process = start_tier_child(tmp_path, child)
    pid_file = tier / "p90_shaped.1" / "one" / "attempt-1" / "pid"
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline and not pid_file.is_file():
        if process.poll() is not None:
            break
        time.sleep(0.25)
    assert pid_file.is_file(), f"the tier's session never started: {process.poll()}"
    process.send_signal(signal.SIGTERM)
    assert process.wait(timeout=120) == 130
    # The resume: the interrupted try closes with its booked cost, the
    # probe's second try runs and passes.
    monkeypatch.setenv("SMOKE_CALLER_PROOF", "1")
    arguments = [
        "shaped", "--dir", str(tier), "--plugin", str(REPO_PLUGIN),
        "--claude", str(world_claude(tmp_path)), "--claude-home", str(tmp_path / "claude"),
    ]
    assert run_module.main(arguments) == 0
    smoke = read_json(tier / "smoke.json")
    state = smoke["probes"]["shaped"]
    assert [one["try"] for one in state["tries"]] == [1, 2]
    assert state["tries"][0].get("closed") is True
    # What the run records booked, over every leg directory of every try.
    booked = 0.0
    for trial in state["tries"]:
        for leg in trial["legs"].values():
            record = read_json(Path(leg["run_dir"]) / "run.json")
            booked += sum(
                float(one.get("cost_usd") or 0.0) for one in record["attempts"]
            )
    assert smoke["totals"]["cost_usd"] == pytest.approx(round(booked, 4)), (
        f"totals {smoke['totals']['cost_usd']} booked {booked}"
    )
    # An interrupted attempt's own records, kept for the closed try's
    # reader: the leg's cost is the attempt's, once, not twice.
    closed_leg = state["tries"][0]["legs"]["one"]
    closed_attempts = read_json(Path(closed_leg["run_dir"]) / "run.json")["attempts"]
    assert closed_leg["cost_usd"] == pytest.approx(
        sum(float(one.get("cost_usd") or 0.0) for one in closed_attempts)
    )


def test_interrupt_shared_rows(smoke_env, tmp_path, monkeypatch):
    """An interrupt's unjudged try carries each leg's spawn attempt in its
    row -- first 1, second 2 in the shared run directory of probe 10
    (widen-e2e-smoke-r2-C1-2): the rows were written at the spawn, and no
    judging read the job's numbers back over them."""
    tier = tmp_path / "tier-shared-i"
    child = tmp_path / "shared-interrupt-child.py"
    child.write_text(
        "import sys\n"
        f"sys.path.insert(0, {str(NEXT / 'plugins' / 'vsdd-factory' / 'py')!r})\n"
        f"sys.path.insert(0, {str(NEXT)!r})\n"
        "from tests.e2e.smoke import runner, run\n"
        f"runner.PROBES_DIR = {str(runner.PROBES_DIR)!r}\n"
        "sys.exit(run.main([\n"
        "    'identity', '--dir', %r, '--jobs', '2',\n"
        "    '--plugin', %r, '--claude', %r, '--claude-home', %r,\n"
        "]))\n" % (str(tier), str(REPO_PLUGIN), str(world_claude(tmp_path)),
                   str(tmp_path / "claude")),
        encoding="utf-8",
    )
    process = start_tier_child(tmp_path, child)
    # Live while both legs' children run: the second's pid file is written
    # at its spawn, before its session records anything.
    pid_file = tier / "p10_identity.1" / "first" / "attempt-2" / "pid"
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline and not pid_file.is_file():
        if process.poll() is not None:
            break
        time.sleep(0.25)
    assert pid_file.is_file(), (
        f"the shared directory's second attempt never started: exit {process.poll()}"
    )
    process.send_signal(signal.SIGTERM)
    assert process.wait(timeout=120) == 130
    smoke = read_json(tier / "smoke.json")
    legs = smoke["probes"]["identity"]["tries"][0]["legs"]
    assert legs["first"]["attempt"] == 1
    assert legs["second"]["attempt"] == 2


def test_resume_killed_first_try_still_gets_two(smoke_env, tmp_path, monkeypatch):
    """A kill during the probe's FIRST try, a resume whose try 2 fails: the
    probe still gets its two judged tries -- try 3 runs, and only a probe
    judged twice ends failed (R2, 5.2; WR-e2e-smoke-C1-1)."""
    from tests.e2e.smoke import run as run_module

    probes = shaped_probe_dir(tmp_path, sleep=5, fail_exit=1, tries_fail=(1, 2, 3))
    monkeypatch.setattr(runner, "PROBES_DIR", probes)
    tier = tmp_path / "tier-k1"
    child = tmp_path / "k1-child.py"
    child.write_text(
        "import sys\n"
        f"sys.path.insert(0, {str(NEXT)!r})\n"
        "from tests.e2e.smoke import runner, run\n"
        f"runner.PROBES_DIR = {str(probes)!r}\n"
        "sys.exit(run.main([\n"
        "    'shaped', '--dir', %r, '--jobs', '1',\n"
        "    '--plugin', %r, '--claude', %r, '--claude-home', %r,\n"
        "]))\n" % (str(tier), str(REPO_PLUGIN), str(world_claude(tmp_path)),
                   str(tmp_path / "claude")),
        encoding="utf-8",
    )
    process = start_tier_child(tmp_path, child)
    pid_file = tier / "p90_shaped.1" / "one" / "attempt-1" / "pid"
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline and not pid_file.is_file():
        if process.poll() is not None:
            break
        time.sleep(0.25)
    assert pid_file.is_file(), f"the tier's session never started: {process.poll()}"
    # The kill of the runner during try 1; its live child is ended by hand.
    os.kill(process.pid, signal.SIGKILL)
    process.wait(timeout=30)
    smoke = read_json(tier / "smoke.json")
    child_pid = (smoke.get("running") or {}).get("children", [])[0]
    os.kill(child_pid, signal.SIGTERM)
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline and _pid_alive(child_pid):
        time.sleep(0.25)
    # The resume: try 1 closed unjudged, then the probe's two judged tries.
    # The total covers the closed try's booked cap besides the two judged
    # tries (the default is two tries of every probe at the legs' caps; the
    # kill's booking stands beside them, ORCH-315).
    monkeypatch.setenv("SMOKE_CALLER_PROOF", "1")
    arguments = [
        "shaped", "--dir", str(tier), "--plugin", str(REPO_PLUGIN),
        "--claude", str(world_claude(tmp_path)), "--claude-home", str(tmp_path / "claude"),
        "--total", "2",
    ]
    assert run_module.main(arguments) == 1
    state = read_json(tier / "smoke.json")["probes"]["shaped"]
    assert [one["try"] for one in state["tries"]] == [1, 2, 3], state["tries"]
    assert state["tries"][0].get("closed") is True
    assert state["tries"][1]["judged"] is True and not state["tries"][1].get("closed")
    assert state["tries"][2]["judged"] is True
    assert state["state"] == "failed"


def test_resume_shared_directory_costs(smoke_env, tmp_path, monkeypatch):
    """A probe-10-shaped trial a kill left unjudged in a shared run
    directory, closed by the resume: the two legs book the run record's
    attempts between them, once each, and sum to its spend -- the SIGKILL
    record (rows at 0, each leg's final entry) and the SIGTERM one (the
    second leg's read-back is the first leg's entry) alike (5.2;
    WR-e2e-smoke-6)."""
    from tests.e2e.smoke import run as run_module

    def planted_tier(
        tier: Path, *, second_final: bool, second_sid: str,
        single_attempt: bool = False, same_n: bool = False,
        never_spawned: bool = False, reverse_order: bool = False,
        plant_records: bool = False,
    ) -> float:
        run_dir = tier / "p90_shaped.1" / "one"
        (run_dir / "attempt-1").mkdir(parents=True)
        (run_dir / "attempt-2").mkdir(parents=True)
        (run_dir / "project").mkdir()
        claude = tier / "claude"
        for attempt in (run_dir / "attempt-1", run_dir / "attempt-2"):
            (attempt / "command.json").write_text(
                json.dumps({"claude_home": str(claude)}), encoding="utf-8")
        if plant_records:
            # Both sessions' records under one slug folder, the platform's
            # memory/ beside them (widen-e2e-smoke-r2-C2-2): the resume's
            # sweep takes both sessions, and names what stays once, after
            # the run directory's last removal.
            base = claude / "projects" / platform_slug(run_dir / "project")
            for sid in ("smoke-share-one", "smoke-share-two"):
                (base / sid).mkdir(parents=True)
                (base / f"{sid}.jsonl").write_text("", encoding="utf-8")
            (base / "memory").mkdir()
        rows = [
            {"n": 1, "session_id": "smoke-share-one", "exit_code": 0, "cost_usd": 0.2},
            {"n": 2, "session_id": "smoke-share-two", "cost_usd": 0.3},
        ]
        if single_attempt or never_spawned:
            # The second leg's child ended before its driver recorded an
            # attempt: the record holds the first leg's entry only.
            rows = rows[:1]
        (run_dir / "run.json").write_text(
            json.dumps({"attempts": rows}), encoding="utf-8")
        (run_dir / "leg-one-final.json").write_text(json.dumps(
            {"n": 1, "exit_code": 0, "session_id": "smoke-share-one",
             "cost_usd": 0.2}), encoding="utf-8")
        if second_final:
            (run_dir / "leg-two-final.json").write_text(json.dumps(
                {"n": 2, "exit_code": 0, "session_id": "smoke-share-two",
                 "cost_usd": 0.3}), encoding="utf-8")

        def row(attempt: int) -> dict:
            # the attempt each spawn recorded, written into the trial's leg
            # rows (widen-e2e-smoke-r2-C1-2); the read-back an interrupt's
            # record carries is at 0
            return {"state": "crashed", "run_dir": str(run_dir),
                    "session_id": second_sid if attempt == 2 else "smoke-share-one",
                    "cost_usd": 0.0, "attempt": attempt}

        legs = {"one": row(1)}
        if never_spawned:
            # a row with no recorded n and no final entry: a leg that made
            # no attempt (widen-e2e-smoke-r2-C1-2)
            legs["two"] = {"state": "crashed", "run_dir": str(run_dir),
                           "session_id": "", "cost_usd": 0.0}
        elif single_attempt:
            legs["two"] = row(2)
            # a third leg of the planting, whose n the record holds no
            # entry for (widen-e2e-smoke-r2-C2-1: an n with no entry is
            # a crashed leg)
            legs["three"] = row(3)
            # the read-backs the interrupt's record carries: the rows' last
            # read was the first leg's entry, 0.2
            for one in legs.values():
                one["cost_usd"] = 0.2
        elif same_n:
            # two rows that record the same n: the entry is booked once
            # (widen-e2e-smoke-r2-C1-2)
            legs["two"] = row(1)
        else:
            legs["two"] = row(2)
        if reverse_order:
            legs = {"two": legs["two"], "one": legs["one"]}
        trial = {
            "try": 1, "ok": False, "judged": False, "legs": legs,
        }
        (tier / SMOKE_JSON).write_text(json.dumps({
            "probes": {"shaped": {"number": 90, "state": "", "tries": [trial]}},
            "totals": {"cost_usd": 0.0}, "total_usd": 30.0, "running": {},
        }), encoding="utf-8")
        return round(sum(float(one.get("cost_usd") or 0.0) for one in rows), 4)

    probes = shaped_probe_dir(tmp_path, caps=(0.5, 0.5), scatter=False)
    monkeypatch.setattr(runner, "PROBES_DIR", probes)
    arguments = [
        "shaped", "--dir", str(tier_dir := tmp_path / "tier-kill"),
        "--plugin", str(REPO_PLUGIN),
        "--claude", str(world_claude(tmp_path)), "--claude-home", str(tmp_path / "claude"),
    ]
    # as a SIGKILL leaves it: two attempts, two final entries; both
    # sessions' records planted under one slug folder
    spend = planted_tier(tier_dir, second_final=True, second_sid="smoke-share-two",
                         plant_records=True)
    assert run_module.main(arguments) == 1
    state = read_json(tier_dir / SMOKE_JSON)["probes"]["shaped"]
    closed = state["tries"][0]
    assert closed.get("closed") is True
    legs = closed["legs"]
    assert legs["one"]["cost_usd"] == pytest.approx(0.2)
    assert legs["two"]["cost_usd"] == pytest.approx(0.3)
    for leg in legs.values():
        assert leg["state"] in runner.STATES, leg
    booked = round(sum(float(one["cost_usd"]) for one in legs.values()), 4)
    assert booked == pytest.approx(spend)
    # the resume's sweep names what stays once, after the run directory's
    # last removal: every absolute path in left_outside exists, the
    # platform's memory/ is among them, and no record of the second
    # session -- which the directory's second removal took -- is named
    # (widen-e2e-smoke-r2-C2-2)
    left = read_json(tier_dir / SMOKE_JSON).get("left_outside") or []
    for one in left:
        if one.startswith("/") and ": " not in one:
            assert Path(one).exists(), one
    assert "smoke-share-two" not in "\n".join(left), left
    assert any(Path(one).name == "memory" for one in left if one.startswith("/")), left
    # as a SIGTERM leaves it: each row carries its own spawn attempt, and
    # the second leg's stale read-back session id names attempt 1 in vain --
    # the one key is the attempt (widen-e2e-smoke-r2-C1-2)
    tier_term = tmp_path / "tier-term"
    spend = planted_tier(tier_term, second_final=False, second_sid="smoke-share-one")
    monkeypatch.setattr(runner, "PROBES_DIR", probes)
    assert run_module.main([
        "shaped", "--dir", str(tier_term), "--plugin", str(REPO_PLUGIN),
        "--claude", str(world_claude(tmp_path)), "--claude-home", str(tmp_path / "claude"),
    ]) == 1
    state = read_json(tier_term / SMOKE_JSON)["probes"]["shaped"]
    legs = state["tries"][0]["legs"]
    assert legs["one"]["cost_usd"] == pytest.approx(0.2)
    assert legs["two"]["cost_usd"] == pytest.approx(0.3)
    booked = round(sum(float(one["cost_usd"]) for one in legs.values()), 4)
    assert booked == pytest.approx(spend)
    # as the record an interrupt leaves when the second leg's child ended
    # before its driver recorded an attempt: one attempt in the record,
    # each row its own attempt number from the spawn -- the second leg's n
    # has no entry, the third leg's neither: one leg ended and two crashed,
    # and the legs sum to the record's 0.2, once
    # (widen-e2e-smoke-r2-C1-2, widen-e2e-smoke-r2-C2-1)
    tier_lone = tmp_path / "tier-lone"
    spend = planted_tier(tier_lone, second_final=False, second_sid="smoke-share-one",
                         single_attempt=True)
    assert spend == pytest.approx(0.2)
    monkeypatch.setattr(runner, "PROBES_DIR", probes)
    assert run_module.main([
        "shaped", "--dir", str(tier_lone), "--plugin", str(REPO_PLUGIN),
        "--claude", str(world_claude(tmp_path)), "--claude-home", str(tmp_path / "claude"),
    ]) == 1
    state = read_json(tier_lone / SMOKE_JSON)["probes"]["shaped"]
    legs = state["tries"][0]["legs"]
    assert legs["one"]["cost_usd"] == pytest.approx(0.2)
    assert legs["two"]["cost_usd"] == pytest.approx(0.0)
    assert legs["one"]["state"] == "ended"
    assert legs["two"]["state"] == "crashed"
    assert legs["three"]["state"] == "crashed"
    booked = round(sum(float(one["cost_usd"]) for one in legs.values()), 4)
    assert booked == pytest.approx(spend)
    # two rows that record the same n: the directory's entry is booked
    # once, whatever both rows say (widen-e2e-smoke-r2-C1-2)
    tier_twice = tmp_path / "tier-twice"
    planted_tier(tier_twice, second_final=True, second_sid="smoke-share-one",
                 same_n=True)
    monkeypatch.setattr(runner, "PROBES_DIR", probes)
    assert run_module.main([
        "shaped", "--dir", str(tier_twice), "--plugin", str(REPO_PLUGIN),
        "--claude", str(world_claude(tmp_path)), "--claude-home", str(tmp_path / "claude"),
    ]) == 1
    legs = read_json(tier_twice / SMOKE_JSON)["probes"]["shaped"]["tries"][0]["legs"]
    assert legs["one"]["cost_usd"] == pytest.approx(0.2)
    assert legs["two"]["cost_usd"] == pytest.approx(0.0)
    # a never-spawned leg books nothing, whatever order the rows stand in:
    # run.json [n 1], leg-one-final n 1, rows one {attempt 1} and two {no
    # attempt}; one 0.2 and two 0.0 in the order (one, two) and in the
    # order (two, one) alike (widen-e2e-smoke-r2-C1-2)
    for order in ("one", "two"):
        tier_order = tmp_path / f"tier-order-{order}"
        planted_tier(tier_order, second_final=False, second_sid="",
                     never_spawned=True, reverse_order=(order == "two"))
        monkeypatch.setattr(runner, "PROBES_DIR", probes)
        assert run_module.main([
            "shaped", "--dir", str(tier_order), "--plugin", str(REPO_PLUGIN),
            "--claude", str(world_claude(tmp_path)), "--claude-home", str(tmp_path / "claude"),
        ]) == 1
        legs = read_json(tier_order / SMOKE_JSON)["probes"]["shaped"]["tries"][0]["legs"]
        assert legs["one"]["cost_usd"] == pytest.approx(0.2), order
        assert legs["two"]["cost_usd"] == pytest.approx(0.0), order
        assert legs["one"]["state"] == "ended", order
        assert legs["two"]["state"] == "not_run", order


def test_rebuild_without_marker(smoke_env, tmp_path, monkeypatch):
    """A project a stranger left, with no ``.built`` marker, is not
    adopted: the leg child rebuilds, and a build that cannot take the
    occupied ground crashes the leg loudly -- the session never runs on a
    stranger's project (5.2; leg.py _loaded, WR-e2e-smoke-6)."""
    tier = tmp_path / "tier-marker"
    # Both tries' directories hold a stranger's project: a try cannot pass
    # on a rebuild the build refuses to make.
    for try_number in (1, 2):
        stranger = tier / f"p90_shaped.{try_number}" / "one" / "project"
        stranger.mkdir(parents=True)
        (stranger / "STRANGER.txt").write_text("a stranger's project\n", encoding="utf-8")
    # The tier's record of the earlier run stands: the resume runs the
    # probe anew in the first try's directory, over the stranger's project.
    (tier / SMOKE_JSON).write_text(json.dumps(
        {"probes": {}, "totals": {"cost_usd": 0.0}, "total_usd": 30.0, "running": {}},
    ), encoding="utf-8")
    probes = shaped_probe_dir(tmp_path)
    code, tier = run_tier(tmp_path, monkeypatch, probes, probes=("shaped",),
                          tier_dir=tier)
    assert code == 1  # both tries crashed: the build refuses the occupied ground
    smoke = read_json(tier / "smoke.json")
    for trial in smoke["probes"]["shaped"]["tries"]:
        assert trial["legs"]["one"]["state"] == "crashed"
    # no marker was laid, and the stranger's tree stands, unbuilt upon
    assert not (tier / "p90_shaped.1" / "one" / ".built").is_file()
    assert (tier / "p90_shaped.1" / "one" / "project" / "STRANGER.txt").is_file()


# --------------------------------------------------------------------------
# rn::remove, rn::strip, rn::assert_only


def test_remove(smoke_env, tmp_path, monkeypatch):
    """5.3's removal, each proof holding: the home, the slug, the session
    id's grammar, no symlink, the copies exist; memory/ stays, named."""
    code, tier = run_tier(tmp_path, monkeypatch, runner.PROBES_DIR, probes=("inert",),
                          tier_dir=tmp_path / "tier-remove")
    assert code == 0
    trial = read_json(tier / "smoke.json")["probes"]["inert"]["tries"][-1]
    leg = trial["legs"]["read"]
    run_dir = Path(leg["run_dir"])
    command = read_json(run_dir / "attempt-1" / "command.json")
    home = Path(command["claude_home"])
    slug = platform_slug(run_dir / "project")
    session_id = leg["session_id"]
    assert re.fullmatch(r"[A-Za-z0-9-]{8,}", session_id)
    folder = home / "projects" / slug
    assert not (folder / session_id).exists()      # the folder went
    assert not (folder / f"{session_id}.jsonl").exists()
    assert not (folder / session_id).is_symlink()
    assert (folder / "memory").is_dir()            # memory/ stays, named
    report = read_json(tier / "report.json")
    assert any("memory" in one for one in report["left_outside"])
    # The copies exist: the platform copy and the main transcript (D4).
    assert (run_dir / "attempt-1" / "platform").is_dir()
    assert (run_dir / "attempt-1" / "main.jsonl").is_file()


def test_remove_proofs(smoke_env, tmp_path, monkeypatch):
    """Each proof of 5.3, failed in turn through ``remove_session_records``:
    a sid outside the grammar, a symlinked record, a judged try's missing
    copy, a home the attempt does not name -- each keeps the records and
    raises (WR-e2e-smoke-7)."""
    from tests.e2e.smoke.runner import remove_session_records

    plants = iter(range(1000))

    def planted(session_id="abcdefgh-1234", symlink="", home=True, copies=True):
        run_dir = tmp_path / f"run-{next(plants)}"
        attempt = run_dir / "attempt-1"
        attempt.mkdir(parents=True)
        # One home per planting: the records are found by the session id
        # under exactly one project folder of the home (ORCH-310), so one
        # scenario's session id must not stand in another scenario's home.
        claude_home = tmp_path / f"home-{next(plants)}"
        if home:
            (attempt / "command.json").write_text(
                json.dumps({"claude_home": str(claude_home)}), encoding="utf-8")
        (run_dir / "run.json").write_text(json.dumps(
            {"attempts": [{"n": 1, "session_id": session_id}]}), encoding="utf-8")
        slug = platform_slug(run_dir / "project")
        base = claude_home / "projects" / slug
        base.mkdir(parents=True, exist_ok=True)
        (base / "memory").mkdir(exist_ok=True)  # the slug folder's own memory/
        folder = base / session_id
        folder.mkdir(parents=True, exist_ok=True)
        transcript = base / f"{session_id}.jsonl"
        transcript.write_text("[]\n", encoding="utf-8")
        if symlink == "folder":
            folder.rmdir()
            folder.symlink_to(base / "memory", target_is_directory=True)
        elif symlink == "transcript":
            transcript.unlink()
            transcript.symlink_to(base / "memory", target_is_directory=True)
        elif symlink == "outside":
            folder.rmdir()
            (tmp_path / "outside-house").mkdir(parents=True, exist_ok=True)
            folder.symlink_to(tmp_path / "outside-house", target_is_directory=True)
        if copies:
            (attempt / "platform").mkdir()
            (attempt / "main.jsonl").write_text("[]\n", encoding="utf-8")
        return run_dir, attempt, base

    # a sid outside the grammar: nothing is removed
    run_dir, attempt, base = planted(session_id="short")
    with pytest.raises(runner.ProbeError, match="no session's"):
        remove_session_records(run_dir, attempt)
    assert (base / "short").exists() and (base / "short.jsonl").exists()
    # a recorded session id with separators and '..' in it (the WR-e2e-smoke-7
    # plant): the grammar is read on the recorded id before any path is
    # built, the refusal comes with the victim folder and its transcript --
    # which the planted id would have pointed at, outside the slug folder --
    # standing, and the slug folder's own pair stands with them
    victim = tmp_path / "victim" / "abcdefgh-1234"
    run_dir, attempt, base = planted(session_id="../../../victim/abcdefgh-1234")
    assert victim.is_dir() and victim.with_suffix(".jsonl").is_file()
    with pytest.raises(runner.ProbeError, match="no session's"):
        remove_session_records(run_dir, attempt)
    assert victim.is_dir() and victim.with_suffix(".jsonl").is_file()
    assert not (base / "abcdefgh-1234").exists()  # no path was built, none removed
    # a symlinked folder, and a symlinked transcript: nothing is removed
    for target in ("folder", "transcript"):
        run_dir, attempt, base = planted(symlink=target)
        with pytest.raises(runner.ProbeError, match="symlink"):
            remove_session_records(run_dir, attempt)
        assert (base / "abcdefgh-1234").is_symlink() or (
            base / "abcdefgh-1234.jsonl").is_symlink()
    # a session folder symlinked to a folder OUTSIDE the slug folder: the
    # resolved half of the containment proof refuses it, and the outside
    # folder stands (widen-e2e-smoke-r2-C2-3)
    run_dir, attempt, base = planted(symlink="outside")
    with pytest.raises(runner.ProbeError, match="directly in the slug folder"):
        remove_session_records(run_dir, attempt)
    assert (tmp_path / "outside-house").is_dir()
    assert (base / "abcdefgh-1234.jsonl").is_file()
    # a judged try's attempt without its copies: nothing is removed
    run_dir, attempt, base = planted(copies=False)
    with pytest.raises(runner.ProbeError, match="copies"):
        remove_session_records(run_dir, attempt)
    assert (base / "abcdefgh-1234").exists() and (base / "abcdefgh-1234.jsonl").exists()
    # a home the attempt does not name: nothing is removed
    run_dir, attempt, base = planted(home=False)
    with pytest.raises(runner.ProbeError, match="home or id"):
        remove_session_records(run_dir, attempt)
    # the good road, over the planted records: the pair goes, memory/ stays
    run_dir, attempt, base = planted()
    left = remove_session_records(run_dir, attempt)
    assert not (base / "abcdefgh-1234").exists()
    assert not (base / "abcdefgh-1234.jsonl").exists()
    assert (base / "memory").is_dir() and any("memory" in one for one in left)
    # the containment proof alone (WR-e2e-smoke-7): a session_folders answer
    # whose paths do not lie in the slug folder raises, and nothing is
    # removed -- the stranger's pair stands
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    stranger = elsewhere / "abcdefgh-1234"
    stranger.mkdir()
    stranger_jsonl = elsewhere / "abcdefgh-1234.jsonl"
    stranger_jsonl.write_text("[]\n", encoding="utf-8")
    run_dir, attempt, base = planted()
    monkeypatch.setattr(
        runner, "session_folders",
        lambda *args, **kwargs: (
            str(tmp_path / "home-stranger"), [stranger, stranger_jsonl]),
    )
    with pytest.raises(runner.ProbeError, match="directly in the slug folder"):
        remove_session_records(run_dir, attempt)
    assert stranger.is_dir() and stranger_jsonl.is_file()
    assert (base / "abcdefgh-1234").exists() and (base / "abcdefgh-1234.jsonl").exists()


def test_remove_at_closer(smoke_env, tmp_path, monkeypatch):
    """A try the closer judges -- one leg ran, its partner never started --
    still removes the started leg's records (5.3; WR-e2e-smoke-7)."""
    probes = shaped_probe_dir(tmp_path, caps=(0.5, 0.5), scatter=False)
    code, tier = run_tier(tmp_path, monkeypatch, probes, probes=("shaped",),
                          tier_dir=tmp_path / "tier-closer")
    assert code == 1  # the second leg never started: judged as it stands
    smoke = read_json(tier / "smoke.json")["probes"]["shaped"]
    legs = smoke["tries"][-1]["legs"]
    assert legs["two"]["state"] == "not_run"
    run_dir = Path(legs["one"]["run_dir"])
    command = read_json(run_dir / "attempt-1" / "command.json")
    slug = platform_slug(run_dir / "project")
    sid = legs["one"]["session_id"]
    assert sid
    folder = Path(command["claude_home"]) / "projects" / slug
    assert not (folder / sid).exists() and not (folder / f"{sid}.jsonl").exists()


def test_remove_weak_session(smoke_env, tmp_path, monkeypatch):
    """A session the platform kept beside no folder of its own -- only its
    transcript -- still loses its records, and the tier ends with its
    report (rn::remove; WR-e2e-smoke-C1-2); a session id outside the
    grammar keeps its records, and the refusal stands in the warnings and
    in the report's left_outside, on every path."""
    # the main-only session: no <sid>/ folder, so no platform copy
    probes = shaped_probe_dir(tmp_path, no_folder=True)
    code, tier = run_tier(tmp_path, monkeypatch, probes, probes=("shaped",),
                          tier_dir=tmp_path / "tier-weak")
    assert code == 0
    report = read_json(tier / "report.json")
    assert "probes" in report and "left_outside" in report
    run_dir = tier / "p90_shaped.1" / "one"
    command = read_json(run_dir / "attempt-1" / "command.json")
    slug = platform_slug(run_dir / "project")
    sid = read_json(tier / "smoke.json")["probes"]["shaped"]["tries"][-1]["legs"]["one"]["session_id"]
    base = Path(command["claude_home"]) / "projects" / slug
    assert not (base / f"{sid}.jsonl").exists()   # the transcript went
    assert not (base / sid).exists()
    assert (run_dir / "attempt-1" / "main.jsonl").is_file()
    # a session id outside the grammar: the records stay, the refusal is
    # logged, and the tier still ends with its report
    probes_sid = shaped_probe_dir(tmp_path, sid="AB")
    code, tier = run_tier(tmp_path, monkeypatch, probes_sid, probes=("shaped",),
                          tier_dir=tmp_path / "tier-sid")
    assert code in (0, 1)
    report = read_json(tier / "report.json")
    assert "probes" in report and "left_outside" in report
    command = read_json(tier / "p90_shaped.1" / "one" / "attempt-1" / "command.json")
    base = Path(command["claude_home"]) / "projects" / platform_slug(
        tier / "p90_shaped.1" / "one" / "project")
    assert (base / "AB").is_dir() and (base / "AB.jsonl").is_file()
    smoke = read_json(tier / "smoke.json")
    assert any("the records stay" in one and "no session's" in one
               for one in smoke.get("warnings", [])), smoke.get("warnings")
    assert any("no session's" in one for one in smoke.get("left_outside", []))


def test_remove_records_skip_and_refusal(tmp_path):
    """An attempt the run record names no session id for is passed over --
    no warning, no removal; the recorded attempt loses its records; a
    removal's refusal is logged in the warnings and in the left_outside and
    never ends the command (rn::remove; WR-e2e-smoke-C1-2)."""
    from types import SimpleNamespace

    from tests.e2e.smoke import run as run_module

    run_dir = tmp_path / "run"
    (run_dir / "attempt-1").mkdir(parents=True)
    (run_dir / "attempt-2").mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps({"attempts": [
        {"n": 1},  # no session id recorded: passed over
        {"n": 2, "session_id": "smoke-recorded"},
    ]}), encoding="utf-8")
    claude = tmp_path / "claude"
    (run_dir / "attempt-2" / "command.json").write_text(
        json.dumps({"claude_home": str(claude)}), encoding="utf-8")
    (run_dir / "attempt-2" / "platform").mkdir()
    (run_dir / "attempt-2" / "main.jsonl").write_text("[]\n", encoding="utf-8")
    base = claude / "projects" / platform_slug(run_dir / "project")
    (base / "smoke-recorded").mkdir(parents=True)
    (base / "smoke-recorded.jsonl").write_text("[]\n", encoding="utf-8")
    (base / "memory").mkdir()
    unit = SimpleNamespace(
        probe=SimpleNamespace(name="shaped", legs=[SimpleNamespace(name="one")]),
        jobs={"one": {"session_id": "smoke-recorded", "run_dir": str(run_dir)}},
    )
    smoke: dict = {}
    run_module._remove_records(unit, smoke, SimpleNamespace(keep_sessions=False))
    assert not (base / "smoke-recorded").exists()
    assert not (base / "smoke-recorded.jsonl").exists()
    assert any("memory" in one for one in smoke.get("left_outside", []))
    # the passed-over attempt left no refusal in the warnings
    assert not any("home or id" in one for one in smoke.get("warnings", []))
    # a removal whose proof refuses: the sentence stands in both records
    (base / "short").mkdir()
    (base / "short.jsonl").write_text("[]\n", encoding="utf-8")
    (run_dir / "attempt-2" / "command.json").write_text(
        json.dumps({"claude_home": str(claude)}), encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({"attempts": [
        {"n": 1},
        {"n": 2, "session_id": "short"},
    ]}), encoding="utf-8")
    unit.jobs["one"]["run_dir"] = str(run_dir)
    smoke = {}
    run_module._remove_records(unit, smoke, SimpleNamespace(keep_sessions=False))
    assert (base / "short").is_dir() and (base / "short.jsonl").is_file()
    assert any("the records stay" in one and "no session's" in one
               for one in smoke.get("warnings", []))
    assert any("no session's" in one for one in smoke.get("left_outside", []))


def test_strip(smoke_env, tmp_path, monkeypatch):
    """``strip`` removes its target from the run's plugin copy only (5.3)."""
    code, tier = run_tier(tmp_path, monkeypatch, runner.PROBES_DIR, probes=("broken",),
                          tier_dir=tmp_path / "tier-strip")
    assert code == 0
    smoke = read_json(tier / "smoke.json")["probes"]["broken"]
    for trial in smoke["tries"]:
        for leg in trial["legs"].values():
            plugin = Path(leg["run_dir"]) / "plugin"
            assert (plugin / "py").is_dir()
            assert not (plugin / "py" / "launch.sh").is_file()
            assert (REPO_PLUGIN / "py" / "launch.sh").is_file()  # the source untouched


def test_assert_only(smoke_env, tmp_path, monkeypatch):
    """``--assert-only`` judges the kept tries again from their records and
    starts nothing (rn::assert_only) -- for the workflow probe too, whose
    judged try's removal took the session folder the run record's
    ``scriptPath`` names: the check then reads the attempt's own platform
    copy in the run directory (D4; widen-e2e-smoke-r2-C1-1)."""
    code, tier = run_tier(tmp_path, monkeypatch, runner.PROBES_DIR,
                          probes=("inert", "workflow"),
                          tier_dir=tmp_path / "tier-ao")
    assert code == 0
    before = read_json(tier / "smoke.json")["probes"]["inert"]["tries"][-1]["legs"]["read"]
    attempts = len(list((Path(before["run_dir"])).glob("attempt-*")))
    spike_run = Path(
        read_json(tier / "smoke.json")["probes"]["workflow"]["tries"][-1]
        ["legs"]["spike"]["run_dir"]
    )
    record_file = next((spike_run / "attempt-1" / "platform" / "workflows").glob("wf_*.json"))
    script_path = json.loads(record_file.read_text(encoding="utf-8"))["scriptPath"]
    assert not Path(script_path).is_file()  # the removal took it (5.3)
    platform_copy = (spike_run / "attempt-1" / "platform" / "workflows" / "scripts"
                     / f"spike-{record_file.stem}.js")
    assert platform_copy.is_file()  # the attempt's own copy stands
    from tests.e2e.smoke import run as run_module

    code = run_module.main([
        "--dir", str(tier), "--assert-only", "--plugin", str(REPO_PLUGIN),
        "--claude", str(world_claude(tmp_path)), "--claude-home", str(tmp_path / "claude"),
    ])
    assert code == 0
    after = len(list((Path(before["run_dir"])).glob("attempt-*")))
    assert attempts == after
    report = read_json(tier / "report.json")
    workflow_report = next(one for one in report["probes"] if one["probe"] == "workflow")
    checks = workflow_report["tries"][-1]["checks"]
    ran = next(one for one in checks if one["name"] == "workflow_ran")
    assert ran["ok"], ran
    report = read_json(tier / "report.json")
    assert report["ok"] is True


# --------------------------------------------------------------------------
# ORCH-310: the session's records are found by the session id

def test_records_found_by_session_id(smoke_env, tmp_path, monkeypatch):
    """A run directory whose path holds an underscore AND a dot -- every try
    directory of the tier does (``p<nn>_<name>.<try>``): the main transcript
    is copied, the session's records are found by the session id and
    removed, and ``left_outside`` names nothing that was removed. The
    platform 2.1.336 names the project's session folder with every
    character that is no letter or digit a ``-``; the tier builds no folder
    name (ORCH-310)."""
    probes = shaped_probe_dir(tmp_path)
    code, tier = run_tier(tmp_path, monkeypatch, probes, tier_dir=tmp_path / "tier-slug")
    assert code == 0, read_json(tier / "smoke.json")["probes"]["shaped"]["tries"][-1]
    smoke = read_json(tier / "smoke.json")
    trial = smoke["probes"]["shaped"]["tries"][-1]
    run_dir = Path(trial["legs"]["one"]["run_dir"])
    # the try directory of the tier: p<nn>_<name>.<try>
    assert "_" in run_dir.parent.name and "." in run_dir.parent.name, run_dir
    assert (run_dir / "attempt-1" / "main.jsonl").is_file()
    home = tmp_path / "claude"
    hits = list((home / "projects").glob(f"*/{read_json(run_dir / 'run.json')['attempts'][-1]['session_id']}*"))
    assert not hits, hits
    report = read_json(tier / "report.json")
    assert report["left_outside"] == []


def test_two_project_folders_refuse_removal(smoke_env, tmp_path, monkeypatch):
    """The session id standing under two project folders of the same home is
    no guess: the removal refuses, naming both paths (ORCH-310)."""
    home = tmp_path / "claude"
    run_dir = tmp_path / "run"
    (run_dir / "attempt-1").mkdir(parents=True)
    session_id = "smoke-twofolders"
    for folder in ("first", "second"):
        base = home / "projects" / folder
        base.mkdir(parents=True)
        (base / f"{session_id}.jsonl").write_text("{}\n", encoding="utf-8")
        (base / session_id).mkdir()
    (run_dir / "attempt-1" / "command.json").write_text(json.dumps({
        "argv": [], "cwd": str(run_dir), "claude_home": str(home), "removed_env": [],
    }), encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({
        "attempts": [{"n": 1, "session_id": session_id, "exit_code": 0}],
        "cost_usd": 0.0,
    }), encoding="utf-8")
    import pytest

    from tests.e2e.smoke.runner import ProbeError

    with pytest.raises(ProbeError) as raised:
        runner.remove_session_records(run_dir, run_dir / "attempt-1")
    text = str(raised.value)
    assert "more than one" in text
    assert f"first/{session_id}.jsonl" in text
    assert "second" in text


# --------------------------------------------------------------------------
# ORCH-315: the two sums, the default total, --slow

def test_totals_carry_both_sums(smoke_env, tmp_path, monkeypatch):
    """A tier with one designedly stopped leg reports apart what the sessions
    printed and what the tier booked against its total: they differ by the
    stopped leg's cap, less the cost its sessions reported (ORCH-315)."""
    probes = shaped_probe_dir(tmp_path, stop_at_once=True, budget=0.5)
    code, tier = run_tier(tmp_path, monkeypatch, probes, tier_dir=tmp_path / "tier-sums")
    assert code == 0, read_json(tier / "smoke.json")["probes"]["shaped"]["tries"][-1]
    smoke = read_json(tier / "smoke.json")
    trial = smoke["probes"]["shaped"]["tries"][-1]
    assert trial["legs"]["one"]["state"] == "stopped"
    assert trial["legs"]["one"]["cost_usd"] == 0.5  # booked at its whole cap
    assert trial["legs"]["one"]["printed_usd"] == 0.0  # it printed none
    totals = smoke["totals"]
    assert totals["cost_usd"] == 0.5
    assert totals["printed_usd"] == 0.0
    report = read_json(tier / "report.json")
    assert report["totals"]["cost_usd"] == 0.5
    assert report["totals"]["printed_usd"] == 0.0


def test_default_total_sizes_two_tries(smoke_env, tmp_path, monkeypatch):
    """The default total is the legs' caps summed for two tries of every
    probe, not a constant typed beside them (ORCH-315); ``--total`` still
    overrides it."""
    from tests.e2e.smoke.run import _two_tries_total

    probes = shaped_probe_dir(tmp_path)
    code, tier = run_tier(tmp_path, monkeypatch, probes, tier_dir=tmp_path / "tier-def")
    assert code == 0, read_json(tier / "smoke.json")["probes"]["shaped"]["tries"][-1]
    smoke = read_json(tier / "smoke.json")
    assert smoke["total_usd"] == _two_tries_total(_shaped_only(tmp_path, probes)), \
        smoke["total_usd"]
    code, tier = run_tier(tmp_path, monkeypatch, probes, extra=("--total", "30"),
                          tier_dir=tmp_path / "tier-override")
    assert read_json(tier / "smoke.json")["total_usd"] == 30.0


def _shaped_only(tmp_path, probes: Path):
    from tests.e2e.smoke import runner as runner_module

    saved = runner_module.PROBES_DIR
    runner_module.PROBES_DIR = probes
    try:
        return runner_module.discover()
    finally:
        runner_module.PROBES_DIR = saved


def test_slow_stretches_minutes_only(smoke_env, tmp_path, monkeypatch):
    """``--slow`` multiplies every leg's minutes for a loaded model server
    and no dollar cap (ORCH-315): the factor rides to the leg's child, the
    time cap stretches, the caps and the total stay as they are. A designed
    stop books the leg's own cap -- not the factor times it."""
    from tests.e2e.smoke.leg import _seconds
    from tests.e2e.smoke.runner import Leg as SmokeLeg

    leg = SmokeLeg(name="one", recipe="bare", prompt="", budget_usd=0.5, minutes=5)
    assert _seconds(leg, 1.0) == 300.0
    assert _seconds(leg, 2.0) == 600.0
    probes = shaped_probe_dir(tmp_path, stop_at_once=True, budget=0.5)
    code, tier = run_tier(tmp_path, monkeypatch, probes, extra=("--slow", "2"),
                          tier_dir=tmp_path / "tier-slow")
    assert code == 0, read_json(tier / "smoke.json")["probes"]["shaped"]["tries"][-1]
    smoke = read_json(tier / "smoke.json")
    assert smoke["slow"] == 2.0
    trial = smoke["probes"]["shaped"]["tries"][-1]
    assert trial["legs"]["one"]["state"] == "stopped"
    # the designed stop books the cap, the factor never touches a dollar
    assert trial["legs"]["one"]["cost_usd"] == 0.5
    assert trial["legs"]["one"]["printed_usd"] == 0.0
    report = read_json(tier / "report.json")
    assert report["totals"]["cost_usd"] == 0.5
    assert report["totals"]["printed_usd"] == 0.0


# --------------------------------------------------------------------------
# ORCH-314: the world refuses the session tools as the platform does

def test_the_world_refuses_a_session_tool(smoke_env, tmp_path, monkeypatch):
    """A scripted session asked for a session tool is refused the way the
    platform refuses a disallowed tool: the leg's own tools allow the call
    -- ``ListAgents`` named on ``--allowedTools`` -- so only the
    ``--disallowedTools`` pair refuses it, its denial record carrying
    ``tool_name`` with the call's id and input, and its refusing transcript
    record carrying the platform's reason ``disallowedTool``
    (ORCH-314, ORCH-316)."""
    probes = shaped_probe_dir(
        tmp_path, tools="Read,ListAgents",
        extra_calls=[{"tool": "ListAgents", "input": {"command": "who"}}],
    )
    code, tier = run_tier(tmp_path, monkeypatch, probes, tier_dir=tmp_path / "tier-tool")
    assert code == 0, read_json(tier / "smoke.json")["probes"]["shaped"]["tries"][-1]
    smoke = read_json(tier / "smoke.json")
    run_dir = Path(smoke["probes"]["shaped"]["tries"][-1]["legs"]["one"]["run_dir"])
    result = read_json(run_dir / "attempt-1" / "result.json")
    denials = result["permission_denials"]
    assert [one["tool_name"] for one in denials] == ["ListAgents"], denials
    assert denials[0]["tool_use_id"] == "tool-000"
    assert denials[0]["tool_input"] == {"command": "who"}
    # the refusing record on the main transcript: the platform's reason
    records = [
        json.loads(line)
        for line in (run_dir / "attempt-1" / "main.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line
    ]
    refused = [
        one for one in records
        if one.get("permissionDecision", {}).get("reasonCode") == "disallowedTool"
        and any(
            item.get("tool_use_id") == "tool-000"
            for item in (one.get("message") or {}).get("content") or []
            if isinstance(item, dict)
        )
    ]
    assert len(refused) == 1, records[-2:]
    report = read_json(tier / "report.json")
    prompts = report["probes"][0]["tries"][-1]["prompts"]
    main = next(one for one in prompts if one["scope"] == "main")
    assert main["count"] == 1
    assert main["calls"][0].startswith("ListAgents:")


# --------------------------------------------------------------------------
# ORCH-310: the copy's exactly-one rule, the record's warning on the record

def test_two_project_folders_warn_in_the_tier(smoke_env, tmp_path, monkeypatch):
    """Two project folders of one home holding the session id: the leg
    child copies nothing -- no ``attempt-1/main.jsonl`` -- and the reason
    naming both paths reaches the tier's record (ORCH-310)."""
    home = tmp_path / "claude"
    for folder in ("first", "second"):
        base = home / "projects" / folder
        base.mkdir(parents=True, exist_ok=True)
        (base / "smoke-shaped-one.jsonl").write_text("{}\n", encoding="utf-8")
        (base / "smoke-shaped-one").mkdir()
    probes = shaped_probe_dir(tmp_path)
    code, tier = run_tier(tmp_path, monkeypatch, probes, tier_dir=tmp_path / "tier-warn")
    assert code == 0, read_json(tier / "smoke.json")["probes"]["shaped"]["tries"][-1]
    trial = read_json(tier / "smoke.json")["probes"]["shaped"]["tries"][-1]
    run_dir = Path(trial["legs"]["one"]["run_dir"])
    # the copy is absent, and the reason names both paths in the record
    assert not (run_dir / "attempt-1" / "main.jsonl").exists()
    warnings = read_json(tier / "smoke.json").get("warnings", [])
    assert any(
        "more than one project folder" in one and "first" in one and "second" in one
        for one in warnings
    ), warnings


def test_session_folder_removed_without_transcript(tmp_path):
    """A closed try whose session made its folder and no transcript -- a
    kill leaves exactly that: the resume's courteous sweep takes the
    folder, found by the session id beside the transcripts' parents
    (e2e-smoke-owed-C1-4)."""
    from tests.e2e.smoke.runner import remove_session_records

    home = tmp_path / "claude"
    run_dir = tmp_path / "run"
    (run_dir / "attempt-1").mkdir(parents=True)
    session_id = "smoke-folderonly"
    base = home / "projects" / platform_slug(run_dir / "project")
    (base / session_id).mkdir(parents=True)
    (base / "memory").mkdir(parents=True)
    (run_dir / "attempt-1" / "command.json").write_text(json.dumps({
        "argv": [], "cwd": str(run_dir), "claude_home": str(home), "removed_env": [],
    }), encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({
        "attempts": [{"n": 1, "session_id": session_id}], "cost_usd": 0.0,
    }), encoding="utf-8")
    left = remove_session_records(run_dir, run_dir / "attempt-1", strict=False)
    assert not (base / session_id).exists()
    assert (base / "memory").is_dir()
    assert any("memory" in one for one in left)


def test_left_outside_names_surviving_paths_only(tmp_path):
    """A closed try whose leg recorded a session id and made no record: the
    courteous sweep of the resume removes nothing and names nothing -- the
    report's left_outside names only surviving paths, where the no-folder
    refusal of a judged try's removal would name an attempt that left
    nothing (e2e-smoke-owed-C2-1)."""
    from tests.e2e.smoke.runner import remove_session_records
    from tests.e2e.smoke.run import _left_of

    home = tmp_path / "claude"
    run_dir = tmp_path / "run"
    (run_dir / "attempt-1").mkdir(parents=True)
    session_id = "smoke-norecord"
    (run_dir / "attempt-1" / "command.json").write_text(json.dumps({
        "argv": [], "cwd": str(run_dir), "claude_home": str(home), "removed_env": [],
    }), encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({
        "attempts": [{"n": 1, "session_id": session_id}], "cost_usd": 0.0,
    }), encoding="utf-8")
    (home / "projects").mkdir(parents=True)
    smoke: dict = {}
    left = _left_of(run_dir, run_dir / "attempt-1", smoke, strict=False)
    assert left == []
    assert smoke.get("left_outside", []) == []
    # the sweep's engine itself answers nothing for a session whose
    # records no project folder of the home holds
    assert remove_session_records(run_dir, run_dir / "attempt-1", strict=False) == []


def test_judged_removal_refuses_no_project_folder(tmp_path):
    """A judged try's removal of a session whose records stand nowhere is
    still loud: the ProbeError names the no-project-folder refusal, while
    the courteous sweep of the same shape stays silent
    (fix-smoke-identity-C1-2)."""
    from tests.e2e.smoke.runner import ProbeError, remove_session_records

    home = tmp_path / "claude"
    run_dir = tmp_path / "run"
    (run_dir / "attempt-1").mkdir(parents=True)
    session_id = "smoke-norecord"
    (run_dir / "attempt-1" / "command.json").write_text(json.dumps({
        "argv": [], "cwd": str(run_dir), "claude_home": str(home), "removed_env": [],
    }), encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({
        "attempts": [{"n": 1, "session_id": session_id}], "cost_usd": 0.0,
    }), encoding="utf-8")
    (home / "projects").mkdir(parents=True)
    with pytest.raises(ProbeError) as raised:
        remove_session_records(run_dir, run_dir / "attempt-1", strict=True)
    assert "stand in no project folder" in str(raised.value), raised.value


def test_transcript_symlink_found_not_followed(tmp_path):
    """A symlinked transcript is found by the one lookup and never
    followed: the removal refuses it (5.3), and the leg child copies
    nothing, its warning returned for the tier's record
    (e2e-smoke-owed-C1-6)."""
    from types import SimpleNamespace

    from tests.e2e.smoke.leg import _copy_main_transcript

    home = tmp_path / "claude"
    session_id = "smoke-symlinked"
    base = home / "projects" / platform_slug(tmp_path / "project")
    base.mkdir(parents=True)
    target = base / "elsewhere.jsonl"
    target.write_text("[]\n", encoding="utf-8")
    transcript = base / f"{session_id}.jsonl"
    transcript.symlink_to(target)
    found = runner.session_records(home, session_id)
    assert found == [transcript], found
    attempt_dir = tmp_path / "attempt-1"
    attempt_dir.mkdir()
    (attempt_dir / "command.json").write_text(
        json.dumps({"claude_home": str(home)}), encoding="utf-8")
    attempt = SimpleNamespace(session_id=session_id, directory=attempt_dir)
    warning = _copy_main_transcript(tmp_path, attempt)
    assert "symlink" in warning, warning
    assert not (attempt_dir / "main.jsonl").exists()
    assert transcript.is_symlink()


# --------------------------------------------------------------------------
# ORCH-315: the not_run sentence carries both sums

def test_not_run_sentence_names_both_sums(smoke_env, tmp_path, monkeypatch, capsys):
    """A probe not run for the total: the closing line prints the booked
    sum and the sessions' printed sum apart (ORCH-315)."""
    probes = shaped_probe_dir(tmp_path, count=2)
    code, tier = run_tier(
        tmp_path, monkeypatch, probes, probes=("shaped", "shaped1"),
        tier_dir=tmp_path / "tier-notrun", extra=("--total", "0.5"),
    )
    assert code == 1
    smoke = read_json(tier / "smoke.json")
    booked = smoke["totals"]["cost_usd"]
    printed = smoke["totals"]["printed_usd"]
    assert booked > 0, smoke["totals"]
    err = capsys.readouterr().err
    assert "pass --total" in err, err
    assert f"the total of {booked} dollars is booked" in err, err
    assert f"({printed} printed by the sessions)" in err, err
