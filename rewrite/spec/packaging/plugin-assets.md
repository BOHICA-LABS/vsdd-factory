---
kind: packaging
id: plugin-assets
package: T5
sources: [state.md#2.13, BLUEPRINT.md#4.1]
---

# Plugin assets

`<plugin>/assets/` holds the files that methods copy into a project, in three directories (part of the plugin
layout, [[packaging:repo-layout]]):

- `assets/design-system/`
- `assets/demo/`
- `assets/scaffold/`

They are what remains, in 1.0, of the old system's "something copied into the product" templates: the design-system
starter (23 files), the demo tape, the demo browser test, the demo CI job and the justfile. No skill copies them.
Method files cite them by path, and the lint rule L-TEMPLATE checks that every cited path exists and that nothing
is copied from a skill's folder ([[table:lint-checks]]).

They are distinct from the artifact skeletons in `<plugin>/templates/`, one per agent-written artifact kind, which
stay inside the plugin and are stamped by `vsdd new <kind>` ([[topic:templates]]).

## The 27 files

Twenty-seven files, and no others; the engine module of [[command:export-pdf]] names the same set:

- `assets/design-system/` — the 23 files of the old design-system templates, same names and bytes:
  `components/component-registry.yaml`; `components/contracts/{alert, button, card, data-table, dropdown,
  form-field, list, modal, navigation, tabs, toast}.yaml`; `constraints.yaml`;
  `patterns/{form, layout, navigation}-patterns.yaml`; `tokens/{accessibility, colors, elevation, motion,
  sizing, spacing, typography}.json` — except `components/component-registry.yaml`, whose second line's path is
  `.factory/specs/ux/design-system/components/`, whose `generated_by` is `"vsdd-factory starter"`, and whose
  implementer line names no MCP server;
- `assets/demo/AC.tape`, from the old demo-tape template: one `Output .factory/local/media/{story}/AC-{k}.gif`;
  placeholders `{story}`, `{k}`, `{binary}`, `{command}`, `{expected}`;
- `assets/demo/AC.spec.ts`, from the old Playwright demo template: `video: 'off'`; address `{url}`; one
  screenshot a test, `{demo_dir}/AC-{k}.png`, `fullPage: false`;
- `assets/demo/demo-ci.yml`, from the old demo CI workflow, cut to five steps: checkout; checkout of branch
  `factory-artifacts` into `.factory`; `charmbracelet/vhs-action@f6d7db07a432fcd3b06772628d36a57f96d95dcf  #
  v2.1.1`; every `.factory/demo/*/*/AC-*.tape` run; `.factory/local/media/` uploaded by
  `actions/upload-artifact@v4`;
- `assets/scaffold/justfile`, new: recipes `build`, `test`, `lint`, `format-check`, `run port`, each a
  placeholder command under a comment naming its `[commands]` key of the project's `factory.toml`
  ([[table:config-keys]]).

Built by package T5 ([[package:T5]]).
