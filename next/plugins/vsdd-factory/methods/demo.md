# demo

## When
The `evidence` step, and its second pass `evidence-<n>`. Records the evidence the demo gate reads: one artifact per user-visible criterion, captured from the product itself.

## Inputs
The story path; the worktree path; the criteria to show; the evidence directory, the unit's `demo_dir`, which is the directory the demo gate reads (none given: `blocked`, kind `other`); how to start the product. Project commands run as `cd <worktree> && ...`, from `vsdd -C <project dir> config --json`; run that command as the whole command of its own Bash call. A project command is the whole command of its own Bash call, typed exactly as `cd <worktree> && <the command as the configuration prints it>`: nothing before it, and nothing after it but ` 2>&1` and one filter the approval rule reads (`| tail -n <N>`, `| head -n <N>`, `| wc -l`, `| grep <one pattern>`); no `;`, no `||`, no `echo $?` (the exit code is in the tool's answer), no redirect to a file. Use paths as given. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone; run it as the whole command of its own Bash call. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Start the product: `vsdd -C <project dir> env start --subject <story> --json`, as the whole command of its own Bash call, gives the `url`. `ok` false, or `ready` false, means `blocked`, with its `error` or the `log` it names.
2. Per user-visible criterion: write the script `AC-<k>.sh`, `.tape` or `.spec.ts` into the evidence directory; run it as `cd <worktree> && ...`, output captured in the temporary directory (a Bash write into `.factory/` is blocked); write that output, unchanged, as `AC-<k>.txt`; a screen that is the evidence becomes `AC-<k>.png` through the browser tool's `filename` argument — a route not yet proven in this environment, so if the file does not land in the evidence directory, report the criterion in `criteria_missing` with that reason instead of faking it. A terminal script may start from `assets/demo/AC.tape` and a browser script from `assets/demo/AC.spec.ts`, in the plugin directory (the parent of this file's `methods` folder): Read it, fill every placeholder, and Write your copy into the evidence directory.
3. The gate writes `report.md` itself from the files in the evidence directory, one line a criterion. A criterion the product cannot show is named in `criteria_missing` with its reason and is not faked.
4. Cap each file at the `[demo-evidence]` row of the artifact table; never write `report.md`: the gate writes it.

## Do not
- Write outside the evidence directory and the temporary directory (enforced).
- Edit a transcript after the fact.
- Keep video.

## Finish
- Run the closing command as given (`gate demo`); again while it prints state `pending`.
- On `passed: false` act on `failures`, and run again, twice at most; return the last output.
- Commit nothing: evidence is state the tool commits.

## Result
`step` unchanged. `head` is the closing gate's `sha`; with no gate run, the worktree's commit. `gates` holds the last output of each gate command, unchanged, one entry a gate. `data` is `{}`. `criteria_with_evidence`, and `criteria_missing` with the reason, go in `summary`, at most 600 characters. A stop is `needs_spike` with `spike_request`, or `blocked` with a reason and a kind: `spec_gap` (the spec is wrong or silent), `environment` (a person must supply an input or a tool), `conflict`, else `other`.
