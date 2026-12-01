"""The pre-1.0 importer's library (plan wave-2 importer, section 3).

``vsdd.state.imports`` is a package so the conversion table, the readers of
the old formats, the planner and the applier stay one thing each. The
command lives in ``vsdd.state.cmd_import``; everything here is also usable
as a library (``build_plan``, ``run``, ``classify``, ``render``).

The shared names of plan 3.2 live here, their one home (WR-importer-13):
``TAG``, ``IMPORT_SUBJECT``, ``REPORT_REL`` and :class:`ImportRefused`; the
modules below re-export them, so ``imports.apply`` keeps its import path.

``__all__`` is empty on purpose: the package's own names are the modules,
and a star-import must not shadow the stdlib-looking ``plan`` or ``run``.
"""

__all__: list[str] = []

#: The archive tag of the pre-1.0 state (plan 3.3's one shared name).
TAG = "factory-pre-1.0"

#: The import commit's subject, flush's message form (plan D3).
IMPORT_SUBJECT = "factory: import to the 1.0 layout"

#: The report's place under the state directory (plan 3.1).
REPORT_REL = "local/import-report.json"


class ImportRefused(Exception):
    """A refusal with its remedy (plan 3.5); the command exits 2."""
