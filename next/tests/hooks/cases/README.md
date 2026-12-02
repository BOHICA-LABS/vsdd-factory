# Rule case tables

One TOML table per rule, named `<rule>.toml` (the rule id, dashes as written),
loaded by `../test_rule_cases.py` alongside `../fixture_cases/probe.toml`.
Case format:

```toml
[[case]]
name = "what the case proves"
module = "vsdd.rules.tests_first"      # optional; must match the registry row's module
payload = "PreToolUse/edit-main.json"  # relative to ../payloads/, or "broken" for garbage
set = { "tool_input.file_path" = "/x" } # dotted overrides on the payload
expect = { outcome = "block", rule = "tests-first", code = "no_red_evidence" }
launcher = true                         # also run through the real launcher, sh, bash and dash
```

`expect.outcome` is `allow` or `block`; a block names the rule and code. The
coverage meta-test requires every shipped gate rule to have one blocking and
one allowing launcher case here.

Besides the rule tables, the directory holds `ordinary-commands.toml`, which
is not a rule table but the corpus of ordinary commands: `[[entry]]` tables
(one per command a builder session runs), run once each through the real hook
runner by `../test_ordinary_commands.py`; see
`rewrite/spec/topics/rule-testing.md` for the entry's keys and the loader. A
rule's own `<rule>.toml` may additionally carry `[[corpus_block]]` tables —
`name` (the corpus entry), `code` and `reason` — naming an entry that rule
must block and with what code; the corpus file itself carries the
`[[corpus_block]]` tables of the built rules, under a `rule` key besides.

A rule that records rather than refuses — `script-origin.toml` — is a third
grammar: `[[verdict]]` and `[[launch]]` tables, with `want` naming the
verdict's state instead of `expect.outcome`, run by
`../test_origin_verdict_cases.py`.
