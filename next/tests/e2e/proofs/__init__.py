"""The proof drivers (E3, E4; plan widen/wave-6/proof-drivers.md).

One command (:mod:`tests.e2e.proofs.run`) plays a *proof*: it builds a
recipe's project, then follows a *script* -- a TOML data file holding the
turns a person types first, then a loop that reads ``vsdd status --json``
and types a decision's answer or ``/vsdd-factory:drive``. Every session is
a :func:`tests.e2e.probe.run_attempt`, so O-DRIVER judges each. One record,
``proof.json`` (:mod:`tests.e2e.proofs.record`), is written after every
act. No builder and no test starts a real ``claude`` session.
"""
