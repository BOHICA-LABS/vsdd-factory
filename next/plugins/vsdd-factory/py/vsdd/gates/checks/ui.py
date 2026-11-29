"""The wave gate's UI check (plan wave-checks.md, sentence 4 of the
command's page).

Due when a story of the wave has ``ui``. It runs ``commands.ui_check`` in
the shared tree and passes on exit 0; the gate does not start the product
for it.
"""

from __future__ import annotations

from . import command_row

__all__ = ["CHECK"]


def _due(scope) -> str:
    for unit in scope.stories:
        if unit.get("ui") is True:
            return ""
    return "no story of the wave has ui"


CHECK = command_row("ui", "ui_check", _due)
