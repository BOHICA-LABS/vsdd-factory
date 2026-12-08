---
kind: record
id: job
package: G1
sources: [BLUEPRINT.md#4.7, state.md#2.8]
---

# Job record

`local/jobs/<key>.json` and `<key>.log`, where the key is a hash of the command, its subject and the commit.
Not tracked. Fields in [[schema:job-record]].

Two further per-key locks hang beside the record. `<key>.cmd.lock` is held by the worker and inherited by
its command. The starting `attach` unlinks it before each new attempt, so a descendant that escaped an
earlier command (one that left its group with `setsid`) holds only an unlinked inode and can neither delay
the new worker's lock-taking nor authorise a kill for it. While the lock is held, a process group the
record names was born of that attempt's command; before any kill, `attach` compares the group leader's `ps`
start time with the record's time, so a number reused after the old group exited or a reboot is never
signalled. `<key>.settle.lock` is held by an `env start` call, from before the call probes the product
lock until it answers, and is never passed to the product: held, a `starting` record belongs to a live
start call; free, it is stale. `prune` leaves a key whose settle lock is held.
A record also carries `command_pgid` and `command_started` while a command of a job runs; a worker that
could not take the cmd lock records neither. It also carries `leader_start`, the start mark of the
recorded group's leader as the system gives it - on Linux `/proc/<pid>/stat` field 22, clock ticks
after the boot - written beside the `pid` at a product's start and beside `command_pgid` while a
command of a job runs, and absent or null where the system cannot tell. A stop signals the recorded
group only where a process with the recorded id is still the one born at that mark, or, that process
gone, where a living member of the recorded group holds the record's lock file open; in every other
case nothing is signalled, the record stays and the product is not reported stopped, so a group id
come round since is never taken for the product's (ORCH-1310). On a system that keeps no `/proc`
(macOS) the mark is read from the process table (`ps -o lstart=`, epoch seconds), the same source
writing and comparing it, and the member read of the second clause is told there by the system's
own `lsof`: the holders of the lock file are asked of it, where the tool does not answer nothing
is admitted, and a product whose run command left its group is ended by hand on every system.

A detached gate or delivery job, or a started product, keyed by command, subject and commit. Every long
command (`vsdd gate ...`, `vsdd story deliver`, `vsdd release`) runs its work detached, and the command
itself re-attaches: the first call starts the job, and every call waits for it and returns either the result
or `{ok: true, state: "pending", retry: "<the same command>"}`. There is no job id to carry. A product
started by `vsdd env start` is a job record with its port, process id and the caller's agent id, and is
stopped by `env stop`, by the hook runner when that agent stops, and by the checkpoint for anything left.
A product started while flags are on carries `flags`: the keys the override variable turned on
(F-KEY of [[table:flag-story-checks]]), at most 8 named in `on`, their total in `on_n`; started with the
flags off it carries no such key.

Written by any long command, the first time it is run for that key; and by `vsdd env start`.

Cap 4,000 bytes for the record. The log is cut to its last 256 KB, from a line start, under a line saying
how many bytes were dropped - the sum of every cut of that log: when its job ends; while a job's command
runs, whenever it passes twice that;
and, for a product's log, whenever a job or `env` command of the project finds it past twice that. The cap
bounds what is kept, not how fast a process writes. A cut killed between its write and its truncate can
leave stale bytes behind the kept ones. What an appending writer adds while a cut writes its payload is
carried behind the kept bytes, pass after pass, until a read finds nothing more (64 passes at most); only
what it adds between the cut's last read and its truncate can be lost; nothing decides from a log. In a log
a few bytes over its cap, cut with no `over` - the header longer than the bytes dropped - the cut returns
before any carry, and a line an appending writer adds between the late read and the payload write may be
torn there, its first bytes overwritten by the payload's end, and a line no longer than those bytes (26
at most) is overwritten whole. Kept 7
days.
