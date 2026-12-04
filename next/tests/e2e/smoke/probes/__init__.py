"""The eleven smoke probes, a file each (plan widen/wave-4/e2e-smoke.md
3.3). Each defines ``PROBE`` -- a :class:`SmokeProbe` -- and, for the
world the tests start in its place, ``WORLD``: the leg name to the plan
the scripted session reads. Each check reads a ``World`` through
``tests.e2e.smoke.evidence`` and answers a ``Result``; what it cannot
read is "not measurable" (5.1).
"""
