# Platform probes, round 10

Probes of Claude Code 2.1.332 behaviours the 1.0 rewrite leans on: workflow steps, budget, parallel
width, structured step output, hook environments, worktree search, clears, argument delivery. Nine
legs ran on 2026-11-27; this folder is the round's record and is meant to be committed.

- `CHECK.md` is the independent check of the round and holds over each group's `RESULTS.md` wherever
  the two differ. The `steps/` and `skills/` `RESULTS.md` files open with "Corrected by the check" for
  their own corrections; `session/RESULTS.md` was written after the check, under it.
- Groups: `steps/` (P10-13 the step run record, P10-4 the script's `budget`, P10-5 `parallel()` width,
  P10-6 open step schemas), `skills/` (P10-1 `$ARGUMENTS` delivery, P10-10 typed command args),
  `session/` (P10-7 hook processes' environment, P10-8 Grep over a kept worktree, P10-9 sessions
  cleared mid-run). Method in each group's `COMMANDS.md`.
- Not run, rightly (CHECK.md sections 1 and 6): P10-2 and P10-3 (their plans are Built), P10-11 (the
  push waits for the user), P10-12 (a repository the user names).
- Added by the completion pass before commit: the steps group's plugin, launcher and reducers, and the
  two corrected P10-5 scripts that actually ran; the session group's `COMMANDS.md`, `RESULTS.md`,
  P10-7 and P10-8 evidence, B2 pane leg, restored pane scripts and removed-names lists, whole plugin
  copy and P10-7 probe scripts; the
  "Corrected by the check" heads; this README.
- Redacted by the completion pass: the home directory's name, 73 places in four steps files (written
  `<home>` in platform project slugs) and in every newly copied file (written `$HOME` or `~` in paths
  and `<home>` in platform project slugs; in the two copied reducers the home is read as
  `os.environ["HOME"]` and the project slug literal keeps `<home>`, so those lines differ from what
  ran); `credential_expires_at` removed from the copied result files. Never recorded anywhere here: a
  whole transcript, a status line, a value of any removed environment variable, a whole shell PATH.
