"""The round co-final-product-9's own tests (a last round of the
close-out, 2026-12-05): the round's guards whose entry names no test file
of their own."""

from __future__ import annotations

from tests.e2e.smoke.probes.p10_identity import SUBJECT, _is_survey_call


def test_the_smoke_probe_takes_no_leading_minus_c_pair():
    """The survey call's reader takes the relay's ``-C <dir>`` pair only
    after ``vsdd``: a command that begins with ``-C`` is no survey call
    (fix-smoke-identity-C2-1 -- no shell command begins that way, the
    workflow's relay writes ``vsdd -C <dir> ...``)."""
    assert _is_survey_call(
        "-C /srv/tier/story vsdd survey story "
        "--subject " + SUBJECT + " --json") is False
    assert _is_survey_call(
        "vsdd -C /srv/tier/story survey story "
        "--subject " + SUBJECT + " --json") is True
    assert _is_survey_call(
        "FOO=1 vsdd -C /srv/tier/story survey story "
        "--subject " + SUBJECT + " --json") is True
