# holdout-eval

## When
The `review-holdout-b<i>-l<loop>-p<pass>` step of a `wave` gate and of a `verify`; the reviews of a `multi` run; the re-run half of a `maintain` run's scenario-freshness sweep.

## Inputs
The scenario ids; the subject. The file of a scenario is the path given, or `<id>.md` in the scenario directory given; with neither, `blocked`. Use paths as given; build none. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read each scenario: its steps and its expected outcomes.
2. Start the product: `vsdd -C <project dir> env start --subject <subject> --head <commit> --json`, or the start command the task gives, as the whole command of its own Bash call, gives the `url`; `ok` false, or `ready` false, means `blocked`, with its `error` or the `log` it names. A product started for a wave or a system runs the commit named; the step that needs it starts it, and none relies on one an earlier step started.
3. Do the scenario's steps against the running product only: the browser tools at the `url`, `curl`, or the product's command the scenario names; with no browser tool, the Playwright command line where installed.
4. `satisfaction` is the share of the scenario's expected outcomes observed, 0 to 1; `must_pass` is copied from its frontmatter; `ran` is false, with `satisfaction` 0, when you could not exercise it.
5. Per scenario under 1, one `symptoms` entry: `observed` and `expected` as a user would say them: no scenario text, no path, no contract id.

## Do not
- Decide pass or fail: that is the workflow's arithmetic.
- Read the product's source, tests or specifications; search over the tree; run git.
- Return findings: the scores are the finding; the tool builds them.

## Finish
Before returning: one `scores` entry per scenario, whatever happened. Stop it the same way: `vsdd -C <project dir> env stop`. No closing command: a reviewer runs no gate.

## Result
`step` unchanged. `head` is empty: you run no git. `gates` is empty: a reviewer runs no gate. `data` holds `scores` and `symptoms`. `summary` carries no scenario text. A stop is `blocked`, kind `reviewer_blocked`, with the reason.
