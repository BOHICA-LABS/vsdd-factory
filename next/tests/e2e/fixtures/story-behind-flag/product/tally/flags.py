"""The flag interface of the tally sample (package F4).

One read, :func:`value`: the override variable ``TALLY_FLAGS`` first — even
set to ``{}``, the offline setting — then the applied values of the
definitions file ``flags.json`` beside this module, then the fallback
passed at the read. A read never raises into the product and opens no
connection: the source is one small file and one environment variable, and
nothing is cached, so a change takes effect at the next read (the kill
switch, README.md's "Kill switch").
"""

import json
import os
from pathlib import Path

#: The override variable ([[config:flags]], the proposal's ``override_env``):
#: a JSON object of key and value. Set — even to ``{}`` — it is the one
#: source a read serves, so a test or an operator decides in process.
OVERRIDE_ENV = "TALLY_FLAGS"

_DEFINITIONS = Path(__file__).resolve().parent / "flags.json"


def _override():
    """The parsed override mapping, ``None`` when the variable is unset or
    not JSON; a non-object JSON value is the empty mapping."""
    text = os.environ.get(OVERRIDE_ENV)
    if text is None:
        return None
    try:
        parsed = json.loads(text)
    except ValueError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _definitions():
    """The parsed definitions file, ``{}`` when it cannot be read; no
    read fails because the source cannot."""
    try:
        parsed = json.loads(_DEFINITIONS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def value(key, fallback):
    """One typed read of ``key``: the override's value for the key, else
    the definitions' entry, else ``fallback``. Never raises."""
    override = _override()
    if override is not None:
        return override.get(key, fallback)
    entry = _definitions().get(key)
    if isinstance(entry, dict) and "value" in entry:
        return entry["value"]
    return fallback
