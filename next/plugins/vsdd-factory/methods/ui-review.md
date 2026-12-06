# ui-review

## When
The spec loop on the UX files: `review-ui-l1-p<pass>` of a `spec` and a `feature` run, `review-ui-reviewer-l<loop>-p<pass>` of a `wave` gate and of a `verify`; the `accessibility` and `design-drift` sweeps of a `maintain` run; the lens `ui` of an on-demand review.

## Inputs
The lens; a subject, a URL, or neither when the UX files are under review; the UX spec and design system paths; the items to account for; the claims to verify. Use paths as given; build none. An id becomes a path with `vsdd -C <project dir> path <id>`, which prints the path alone. A required input that is missing means `blocked`, not a substitute.

On an on-demand review the UX spec and design system paths are what Glob finds under `<project dir>/.factory/specs/ux`, else none; the claims to verify are none, as the prompt's last line declares.

## Steps
1. Read the UX files the lens names. With a product: Start the product: `vsdd -C <project dir> env start --subject <subject> --head <commit> --json`, or the start command the task gives, as the whole command of its own Bash call, gives the `url`; `ok` false, or `ready` false, means `blocked`, with its `error` or the `log` it names. A product started for a wave or a system runs the commit named; the step that needs it starts it, and none relies on one an earlier step started. Open `http` addresses only. With no browser tool, the Playwright command line where installed; with neither, an item that needs a browser is `not_checkable`, with that reason.
2. By lens: `accessibility`, keyboard, names and roles, contrast; `visual`, the design system's tokens, the screen files; `responsive`, the breakpoints the UX files name; `heuristics`, the ten usability heuristics, with no product over the UX files; `completeness`, every screen and state named can be reached; `design drift`, a value written out where a token exists, by the Storybook tools, else Storybook's `index.json`.
3. Per claim, read the file: `resolved`, `not_resolved` or `withdrawn`.
4. Shape each finding: `scope` `spec` for the UX files, else as the task says; `owner` `ux-designer` for the UX files, `demo-recorder` for the final demo, else `implementer`; category `accessibility` or `ux`; `location.path` relative to the tree root, under `.factory/` relative to the project root, a file you read: the screen file, or the source that renders it, with lines and a `quote` copied from the file (a hook checks it); `spec_ref`, or `repro`, when critical or high: the address, the viewport and the steps.
5. Per item to account for, those not yet covered first: one `coverage` entry, `item` the item copied, `state` `checked`, `not_checkable` with the reason in `note`, or `skipped` with the reason in `note`. The store refuses a `coverage` entry without the three keys.
6. Only when the task gives a report path (an on-demand review): Write the report there, once, as a new file: frontmatter with the one key `commit`, the commit reviewed; then one section a finding, the most severe first; at most 16,000 bytes. With team use on, the path already holds the report's skeleton: read it, then write the report over it. Screenshots stay in the temporary directory; the report names them. Measurements go in `summary`.

## Do not
- Decide pass or fail: that is the workflow's arithmetic.
- Open a `file:` address in the browser; read the file instead.
- Fix anything.
- Report what you did not read.

## Finish
Before returning: every finding carries its key, its `owner`, a location with lines and a quote copied from the file, its severity and its category, and every item to account for has its `coverage` entry. `reviewed_sha` is the commit the task names as reviewed, copied; of a range, its second commit. Stop it the same way: `vsdd -C <project dir> env stop`. No closing command: a reviewer runs no gate.

## Result
`step` unchanged. `head` is empty: you run no git. `gates` is empty: a reviewer runs no gate. `data` holds `reviewed_sha`, `findings`, `claim_checks` and `coverage`. Other facts go in `summary`, at most 600 characters: measurements are labelled lines of it. A stop is `blocked`, kind `reviewer_blocked`, with the reason. When the step's schema is sweep data (a maintenance sweep): `data` holds `sweep`, the sweep's name from the task, `findings`, and `fixable`, the keys of the findings a mechanical change fixes.
