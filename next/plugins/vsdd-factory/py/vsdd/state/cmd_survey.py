"""The ``vsdd survey`` command (state-core.md 3.1, rule 2 of ORDER.md: a
relayed command prints every field of its schema on every exit).

The body runs in :mod:`vsdd.state.survey`; this module holds the ``Command``
with its parser, checks the returned object against the shipped
``survey.schema.json``, and raises ``Refuse`` for a violation.
"""

from __future__ import annotations

from ..cli.dispatch import Command, Refuse, Reply
from .store import schema_of
from . import survey as _survey

_SUMMARY = "first step of every workflow: check preconditions, open a run, take the lock"


def _configure(parser) -> None:
    parser.add_argument("workflow", help="the workflow to start")
    parser.add_argument("--subject", default="", help="the unit id (a story id; a change-request id for feature)")
    parser.add_argument("--repo", default=None,
                        help="the member of a hub the survey runs at (hub-state)")
    parser.add_argument("--stage", default="",
                        help="a due stage of the hub (survey multi)")
    parser.add_argument("--cycle", default=None, help="the cycle to run in; must be the one open cycle")
    parser.add_argument("--request-uri", dest="request_uri", default=None,
                        help="percent-encoded free text: the feature request to take (feature)")
    parser.add_argument("--guidance-uri", dest="guidance_uri", default=None,
                        help="percent-encoded guidance text (spec, plan, ingest)")
    parser.add_argument("--question-uri", dest="question_uri", default=None,
                        help="percent-encoded question text (spike)")
    parser.add_argument("--amend", action="store_true",
                        help="run the amendment the open cycle is waiting for (feature)")
    parser.add_argument("--intent", default="",
                        help="feature, enhancement, bug-fix, deprecation or port (feature)")
    parser.add_argument("--severity", default="",
                        help="critical, high, medium or low (feature)")
    parser.add_argument("--report-only", action="store_true",
                        help="report and take no lock (maintain)")


def _run(inv, args) -> Reply:
    output, code = _survey.run_survey(inv, args)
    # A pending answer is the gates' own object, not a survey (plan
    # survey-2.md 3.1, D2): the clerk re-runs the retry line and the survey
    # schema gains no field for it.
    if output.get("state") == "pending" and output.get("ok") is True:
        problems = _pending_violations(output)
        if problems:
            raise Refuse("the pending object fails its schema: " + "; ".join(problems))
        return Reply.of(output, code)
    problems = _violations(output)
    if problems:
        raise Refuse("the survey object fails its schema: " + "; ".join(problems))
    return Reply.of(output, code)


def _pending_violations(output: dict) -> list[str]:
    from ..schema import validate
    from .store import registry, schema_of

    return [str(problem) for problem in validate(output, schema_of("pending-output"), registry())]


def _violations(output: dict) -> list[str]:
    from ..schema import validate
    from .store import registry

    return [str(problem) for problem in validate(output, schema_of("survey"), registry())[:5]]


COMMANDS = (
    Command(
        words=("survey",),
        summary=_SUMMARY,
        run=_run,
        needs="initialised",
        output="survey",
        failure={"next": {"kind": "human", "command": "", "args": {}}},
        configure=_configure,
    ),
)
