---
kind: packaging
id: plugin-manifest
package: B1
sources: [packaging.md#2.4, BLUEPRINT.md#2.3]
---

# `plugin.json`

The complete file, delivered by package B1:

```json
{
  "name": "vsdd-factory",
  "displayName": "VSDD Factory",
  "version": "1.0.0",
  "description": "Verified Spec-Driven Development for Claude Code: specifications, stories, test-first delivery, adversarial review, holdout evaluation and release gating, run by workflows and enforced by hooks.",
  "author": { "name": "Bohica Labs", "url": "https://github.com/bohica-labs" },
  "homepage": "https://github.com/bohica-labs/vsdd-factory#readme",
  "repository": "https://github.com/bohica-labs/vsdd-factory",
  "license": "MIT",
  "keywords": ["vsdd", "spec-driven", "tdd", "sdlc", "workflows", "adversarial-review"],
  "icon": "./.claude-plugin/icon.png",
  "documentationUrl": "https://github.com/bohica-labs/vsdd-factory/tree/main/docs",
  "supportUrl": "https://github.com/bohica-labs/vsdd-factory/issues",
  "engines": { "claude-code": ">=2.1.331" },
  "network": {
    "hosts": [
      "api.perplexity.ai", "mcp.tavily.com", "mcp.context7.com", "registry.npmjs.org",
      "github.com", "api.github.com", "*.githubusercontent.com",
      "*.docker.io", "*.docker.com"
    ]
  },
  "userConfig": {
    "perplexity_api_key": {
      "type": "string", "sensitive": true,
      "title": "Perplexity API key",
      "description": "Lets research agents search with Perplexity. Optional: leave empty to work without it."
    },
    "tavily_api_key": {
      "type": "string", "sensitive": true,
      "title": "Tavily API key",
      "description": "Lets research agents search and extract with Tavily. Optional."
    },
    "context7_api_key": {
      "type": "string", "sensitive": true,
      "title": "Context7 API key",
      "description": "Lets agents fetch current library documentation from Context7. Optional."
    }
  }
}
```

Every field, and every field left out:

- `name` — `vsdd-factory`. Unchanged. It is the namespace of every agent, skill and workflow, and must never be
  renamed.
- `displayName` — `VSDD Factory`. Shown in the interface only.
- `version` — `1.0.0`. Changed only by a release pull request ([[packaging:plugin-release]]). While it is
  unchanged, installed copies do not update, by platform design.
- `description` — rewritten: it no longer promises brownfield-to-release in one sentence of jargon.
- `author`, `homepage`, `repository` — `bohica-labs`. Decision D29 of [[doc:decisions]]: use "Bohica Labs" and
  `bohica-labs` URLs; no directory submission for 1.0, so the icon can be a placeholder.
- `license` — `MIT`. Unchanged.
- `keywords` — six. Discovery only.
- `icon` — `./.claude-plugin/icon.png`. A generated square 512 px PNG. Read only by Anthropic's directory, never by
  Claude Code.
- `documentationUrl`, `supportUrl` — GitHub links. Read only by the directory. Harmless otherwise.
- `engines` — `>=2.1.331`. The floor (D10). Claude Code versions before 2.1.76 reject a manifest that has this key
  at all; they are far below the floor. The same number is recorded in `tests/lint/roster.toml` under
  `[platform]`, and the CI matrix reads it from there.
- `network.hosts` — nine entries. Descriptive only: the platform says this field allows and blocks nothing. The
  table below says what reaches each host.
- `userConfig` — three optional secrets. `sensitive: true` stores each value in the system credential store, once
  per user, so all projects share them. Each is exported to hook processes as
  `CLAUDE_PLUGIN_OPTION_PERPLEXITY_API_KEY` and so on, and is substituted into `.mcp.json` as
  `${user_config.perplexity_api_key}`. None is `required`, so the plugin works with no keys.
- `$schema` — omitted. No verified URL for it, and Claude Code ignores it.
- `defaultEnabled`, `dependencies`, `metadata`, `privacyPolicyUrl`, `termsOfServiceUrl`, `channels`, `types`,
  `lspServers`, `outputStyles`, `commands`, `experimental` — omitted. Defaults are right or the feature is unused.
- `agents`, `skills`, `workflows`, `hooks`, `mcpServers` — omitted. The default locations are used. Setting `agents`
  or `workflows` replaces the default scan and gains nothing.

`claude plugin validate --profile directory` reports `PRIVACY_URL_MISSING` for the omitted `privacyPolicyUrl`,
accepted for 1.0 (decision D29).

Hosts and what reaches them:

| Host | Reached by | When |
|---|---|---|
| `api.perplexity.ai`, `mcp.tavily.com`, `mcp.context7.com` | the three research servers in `.mcp.json` | when an agent researches |
| `registry.npmjs.org` | `npx`, which starts the Perplexity and Playwright servers and fetches the set-up packages of `vsdd export-pdf` and `vsdd render-diagram` | first start of each |
| `github.com`, `api.github.com` | `git` and `gh` commands that agents run for pull requests | story delivery |
| `*.githubusercontent.com`, and `github.com` again | `uv python install 3.12`, the command the launcher's floor message gives a person when no Python at the floor is installed (`msg_py_floor` in `py/launch.sh`); the launcher itself downloads nothing (`--offline --no-python-downloads`) | at most once per machine |
| `*.docker.io`, `*.docker.com` | `vsdd obs up` pulling images | only if the observability stack is started |

The shipped Python reaches no host. A lint test forbids it from importing `socket`, `ssl`, `http`, `urllib.request`,
`ftplib` and `smtplib`, so this is true by construction. Browser tools reach whatever site the project under test
names; that cannot be declared. Three person-run downloads the table leaves out, each run once per machine.
One: the browser the Playwright server drives. With no option, @playwright/mcp@0.0.86 drives the installed
Google Chrome (channel chrome). When none is installed, its error tells a person to run
`npx playwright install chrome`, which downloads Chrome from `dl.google.com` through Playwright's install
script. Playwright's own CDN (`cdn.playwright.dev`) serves the browsers it builds (`--browser chromium`,
`firefox`, `webkit`), which the plugin's entry does not select. Two: the set-up of `vsdd export-pdf`, whose
exit 2 names it — `npx -y playwright@1.65.1 install --no-remove --only-shell chromium`, about 220 MB
([[command:export-pdf]]) — and which downloads Playwright's headless shell from `cdn.playwright.dev` or its
mirror. Three: the set-up of `vsdd render-diagram`, whose exit 2 names it —
`npx -y @mermaid-js/mermaid-cli@12.2.0 --version`, about 1.3 GB ([[command:render-diagram]]) — which brings
its peer Puppeteer and the browser Puppeteer installs. Whether a download a person runs belongs in
`network.hosts` is the user's question.

## `.mcp.json`

`.mcp.json` is packaged by this design, but its list of servers belongs to the agents-skills design
([[topic:research-and-browser-tools]]). The default, taken from the configuration the user already runs:

```json
{
  "mcpServers": {
    "perplexity": { "command": "npx", "args": ["-y", "@perplexity-ai/mcp-server@<exact>"],
                    "env": { "PERPLEXITY_API_KEY": "${user_config.perplexity_api_key}" } },
    "tavily":     { "type": "http", "url": "https://mcp.tavily.com/mcp/",
                    "headers": { "Authorization": "Bearer ${user_config.tavily_api_key}" } },
    "context7":   { "type": "http", "url": "https://mcp.context7.com/mcp",
                    "headers": { "CONTEXT7_API_KEY": "${user_config.context7_api_key}" } },
    "playwright": { "command": "npx", "args": ["-y", "@playwright/mcp@<exact>"] }
  }
}
```

The Playwright entry carries no option. The pinned server (`@playwright/mcp@0.0.86`) refuses `file:` addresses and
file access outside the workspace roots by default, so the bundled server cannot be used to read a file around an
information wall; its one documented option on the subject, `--allow-unrestricted-file-access`, loosens that, and
L-MCP rejects it, and the variable of the same effect ([[table:lint-checks]]). Probe 33 ([[doc:platform]]) confirms on the running server that a `file:`
address is refused. The hook's own check of navigation addresses applies whichever server a session ends up with, so
the wall does not rest on the server's default alone.

Three things the agents-skills designer must know, all from the platform documentation. First, a plugin server's
tools are named `mcp__plugin_vsdd-factory_<server>__<tool>`. Second, if the user or the project already has a server
at the same command or URL, the plugin's copy is dropped as a duplicate and the surviving tools carry the other
name, so tool names are not stable across machines. Whether the user's own Playwright server survives beside the
bundled one, and with which options, is probe 33 of [[doc:platform]]. Third, for a project-scoped install, each
bundled server needs a one-time approval per project.

Package versions are pinned exactly; a lint test rejects `@latest`. Lint L-MAN checks the manifest fields
([[table:lint-checks]]); `claude plugin validate --strict` is clean at package B1 but for the known warnings of the
validate job's judge ([[packaging:ci]]), each named with the date it was accepted. The first of them — accepted on
2026-12-03, first given by Claude Code 2.1.336 — says that the catalog of claude.ai refuses a plugin with files in its
`bin/` folder, though Claude Code loads it: the plugin keeps `bin/vsdd`, for the design puts the command on a session's
PATH through it and every skill, agent and hook text calls `vsdd` by name, so publishing to that catalog — the command
moved out of `bin/` and called by path everywhere — is a decision of its own, not a correction.
