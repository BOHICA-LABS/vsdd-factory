"""The ``hooks.*`` rows of ``vsdd doctor`` (plan doctor.md D4).

``hooks.live`` reads the caller marker of the very call: run through the
Bash tool by the main session, the hook runner left a marker and the key in
the environment; a call the runner cannot mark reads like hooks off, and
that is a fail with M1.
"""

from __future__ import annotations

from .table import Line

__all__ = ["live", "selftest_row"]

_NO_MARKER = ("no caller marker: the hooks did not run for this call. "
              "Run `vsdd doctor` alone. If that fails too the hooks are off: "
              "enable the plugin, remove `disableAllHooks` and "
              "`VSDD_FACTORY_HOOKS=off`, restart Claude Code.")


def live(env) -> list:
    """D4: key and marker ok; key without marker, a corrupt marker, or no
    key on a terminal unmeasured; no key off a terminal fail (M1)."""
    key = env.inv.caller_key
    if key:
        from ..state import callers
        from ..state.store import StoreCorrupt

        try:
            marker = callers.caller(key, project=env.root)
        except StoreCorrupt:
            return [Line("hooks.live", "unmeasured",
                         "the caller marker of this call is corrupt")]
        if marker:
            return [Line("hooks.live", "ok",
                         "the hooks ran for this call "
                         f"(agent {marker.get('agent_type') or 'main'})")]
        return [Line("hooks.live", "unmeasured",
                     "a caller key is set but no marker answers: the marker is spent")]
    if env.terminal:
        return [Line("hooks.live", "unmeasured",
                     "in a terminal the hooks cannot be checked; run vsdd doctor "
                     "through the Bash tool")]
    return [Line("hooks.live", "fail", _NO_MARKER)]


def selftest_row(env) -> list:
    """The gates' selftest (3.2): every case blocked or passing is ok; exit 1
    fails naming each case that was not blocked; a refusal unmeasures."""
    from ..cli import cmd_hooks
    from ..cli.dispatch import Refuse

    try:
        result, code = cmd_hooks.selftest(env.plugin_root, dict(env.environ))
    except Refuse as exc:
        return [Line("hooks.selftest", "unmeasured", f"the selftest refused: {exc}")]
    except OSError as exc:
        return [Line("hooks.selftest", "unmeasured", f"the selftest could not run: {exc}")]
    if code == 0:
        return [Line("hooks.selftest", "ok", _summary(result))]
    off = [f"{one.get('rule')}:{one.get('code')} ({one.get('status')})"
           for one in result.get("cases", []) if one.get("status") != "blocked"]
    return [Line("hooks.selftest", "fail",
                 "the selftest failed: " + ", ".join(off) if off else
                 f"the selftest failed with exit {code}",
                 fix="run vsdd hooks selftest to see every case")]


def _summary(result: dict) -> str:
    cases = result.get("cases", [])
    gates = result.get("gates", [])
    return f"the selftest ran {len(cases)} cases over {len(gates)} gates, all blocked as asked"
