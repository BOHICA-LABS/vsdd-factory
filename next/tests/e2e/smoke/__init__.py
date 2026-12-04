"""The smoke tier: the probe runner and the eleven smoke probes
(plan widen/wave-4/e2e-smoke.md; spec packaging/tests-e2e.md).

Package E1, second part. The tier is one command,

    cd next && uv run --no-sync python -B tests/e2e/smoke/run.py [options],

that builds each probe's project, starts its sessions through the story
driver's ``run_attempt`` (``tests/e2e/probe.py``), judges them, tries a
failed probe once more, caps the cost and reports. No file of ``tests/e2e``
but ``tests/e2e/smoke/**`` is this unit's: the driver, the loader and the
fixtures are ``e2e-story``'s, read as built (RESOLUTIONS-e2e.md 3.1).
"""
