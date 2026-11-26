# Record files that wait for a landing

A unit's findings enter the ledger when the unit lands (`rewrite/plans/widen/ORCHESTRATION.md` 4 and 5.4).
The orchestrating session's own outcome and triage files for a unit that has reported but not landed are
kept here, because `findings.py` appends any file it finds in `outcomes/` to `outcomes/ORDER` at once, ahead
of the unit's own files, and a triage entry for an id the ledger does not hold yet has nothing to attach to.

At the landing of `<key>`: move `outcomes--<name>.json` to `../outcomes/<name>.json` and
`triage--<name>.json` to `../triage/<name>.json`, then `rewrite/tools/unit.sh order` with the unit's
outcome files in written order and the orchestrating session's file last.
