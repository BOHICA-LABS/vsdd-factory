"""The ``vsdd events`` and ``vsdd obs`` internals (package T3).

Three modules:

- :mod:`vsdd.observe.log` reads the event log across days (commands/events.md 3.2).
- :mod:`vsdd.observe.queries` holds the pure computations behind every
  ``vsdd events`` query (commands/events.md 3.1).
- :mod:`vsdd.observe.stack` runs the observability stack: the registry, the
  ownership record, the compose boundary and the telemetry edit
  (commands/events.md 3.3).
"""

from __future__ import annotations
