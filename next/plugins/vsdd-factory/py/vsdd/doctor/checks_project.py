"""The ``project.*`` rows of ``vsdd doctor`` (plan doctor.md 3.2, D7).

Six rows over the condition, the configuration, the event log, the
detection's field checks, the test report's JUnit paths, and the Storybook
server. Each speaks for one thing and never raises; what cannot be measured
is a line, never exit 2 (D1).
"""

from __future__ import annotations

import json
from pathlib import Path

from . import proc
from .table import Line

__all__ = ["config_row", "detect", "events", "state", "storybook", "test_report"]

_DETECT_ROWS = ("run-port", "path-classes")

_MESSAGE_CAP = 10


def state(env) -> list:
    """The five conditions of the state directory; ``ready`` and ``none``
    are ok (3.2)."""
    condition = env.condition
    if condition in ("ready", "none"):
        return [Line("project.state", "ok", f"the project's condition is {condition}")]
    if condition in ("legacy", "unmounted"):
        return [Line("project.state", "warn",
                     f"the project's condition is {condition}",
                     fix="/vsdd-factory:setup")]
    return [Line("project.state", "fail", "the state directory is not mounted "
                 f"(condition {condition})",
                 fix="/vsdd-factory:status --fix")]


def config_row(env) -> list:
    """The project configuration: the loader's own text on a fault (3.2)."""
    if env.config_error:
        return [Line("project.config", "fail",
                     f"factory.toml does not load: {env.config_error}")]
    return [Line("project.config", "ok", "factory.toml loads")]


def events(env) -> list:
    """The event log is writable (command doctor.md): a probe write into the
    events directory the hooks use."""
    from ..hooks import main as hook_main
    from .checks_sandbox import SANDBOX_FIX

    directory = hook_main.events_dir_of(dict(env.environ), env.root)
    if directory is None:
        return [Line("project.events", "unmeasured",
                     "no events directory is set for this project")]
    fault = proc.probe_write(directory)
    if fault:
        return [Line("project.events", "fail",
                     f"the event log is not writable ({fault})",
                     fix=SANDBOX_FIX.format(path=directory))]
    return [Line("project.events", "ok", f"the event log at {directory} is writable")]


def detect(env) -> list:
    """The detection's ``run-port`` and ``path-classes`` fields (3.2): a
    ``missing`` port and unclassed files are warns with the field's message;
    the unclassed files are named on the ``path-classes`` line only
    (WR-doctor-17)."""
    from ..state import detection

    report = detection.check_fields(env.root, config=env.config)
    by_id = {str(one.get("id")): one for one in report.get("checks", [])}
    out = []
    for ident in _DETECT_ROWS:
        one = by_id.get(ident, {})
        status = str(one.get("status", "unmeasured"))
        message = str(one.get("message", ""))
        if status in ("ok", "unset"):
            text = message or ("commands.run is not set" if ident == "run-port"
                               else f"the {ident} field checks out")
            out.append(Line(f"project.detect.{ident}", "ok", text))
            continue
        if status == "unmeasured":
            out.append(Line(f"project.detect.{ident}", "unmeasured",
                            message or f"the {ident} field was not measured"))
            continue
        detail = message or f"the {ident} field wants attention"
        if ident == "path-classes":
            unclassed = [str(item) for item in report.get("unclassed", [])][:_MESSAGE_CAP]
            if unclassed:
                detail = f"{message} ({', '.join(unclassed)})"
        out.append(Line(f"project.detect.{ident}", "warn", detail,
                        fix="name the files in [paths] in .factory/factory.toml"
                        if ident == "path-classes" else
                        "free the port or set commands.run in .factory/factory.toml"))
    return out


def test_report(env) -> list:
    """D7: the configured report's cases must name their files."""
    from ..gates import junit
    from ..gates.gatelib import report_relative, tracked_of_class
    from ..state.gitrun import GitError

    relative = report_relative(env.config)
    if not relative:
        return [Line("project.test-report", "warn",
                     "no test report is configured",
                     fix='set commands.test_report to "junit:<path>" in '
                         ".factory/factory.toml")]
    path = Path(env.root) / relative
    if not path.is_file():
        return [Line("project.test-report", "unmeasured",
                     f"no report is at {relative}: run the tests once")]
    try:
        cases = junit.read_report(path)
    except junit.JUnitError as exc:
        return [Line("project.test-report", "warn", f"the report at {relative} "
                     f"is not readable as JUnit ({exc})")]
    if not cases:
        return [Line("project.test-report", "unmeasured",
                     f"the report at {relative} holds no test case")]
    try:
        tests_files = tracked_of_class(env.root, env.config, "tests")
    except GitError as exc:
        # a git fault is not a readable report that names no file (WR-doctor-12):
        # the case cannot be judged, so it is unmeasured, never a wrong warn
        return [Line("project.test-report", "unmeasured",
                     f"the tests class was not measured ({exc})")]
    except OSError as exc:
        # the same for a fault of the filesystem: silent emptiness would read
        # every case fileless and warn wrongly (WR-doctor-12)
        return [Line("project.test-report", "unmeasured",
                     f"the tests class was not measured ({exc})")]
    if proc.report_names_files(cases.values(), tests_files):
        return [Line("project.test-report", "ok",
                     f"the report at {relative} names the file of its cases")]
    return [Line("project.test-report", "warn",
                 f"the report at {relative} does not say which file a failed case is",
                 fix='record file="<path>" in the test report, or make the classname '
                     "spell a path of the tests class")]


def storybook(env) -> list:
    """The project's Storybook server (3.2): only ``<root>/.mcp.json`` is
    read (M5)."""
    ui = False
    try:
        ui = bool(env.config.data.get("project", {}).get("ui", False))
    except AttributeError:
        ui = False
    if not ui:
        return [Line("project.storybook", "skipped",
                     "the project builds no interface: no Storybook is needed")]
    path = Path(env.root) / ".mcp.json"
    document = None
    if path.is_file():
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return [Line("project.storybook", "unmeasured",
                         f"{path} is there but is not a JSON object ({exc})")]
        document = value if isinstance(value, dict) else None
        if document is None:
            return [Line("project.storybook", "unmeasured",
                         f"{path} is there but is not a JSON object")]
    servers = (document or {}).get("mcpServers")
    if not isinstance(servers, dict) or "storybook" not in servers:
        return [Line("project.storybook", "warn",
                     "the project's Storybook server is not registered",
                     fix="register the project's Storybook server as `storybook`; "
                         f"only {path} is read")]
    return [Line("project.storybook", "ok",
                 "the project's Storybook server is registered as `storybook`")]
