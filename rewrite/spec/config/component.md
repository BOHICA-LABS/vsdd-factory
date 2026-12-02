---
kind: config
id: component
package: S1
sources: [state.md#2.12]
---
# [[component]]

Optional: a repository with more than one toolchain. Its commands override `[commands]`, the file travels
with the pushed state branch, and a change to it is announced by the configuration fingerprint
([[record:config-fingerprint]]). Keys, types and defaults: [[table:config-keys]].

No gate reads a component's commands yet: a `[[component]]` that sets one of the command keys fails that
check with a line naming the component commands. The keys are the wave gate's `commands.mutation`,
`commands.fidelity` and `commands.ui_check` ([[command:gate-wave]]); the release gate's `commands.mutation`,
`commands.proofs`, `commands.fuzz`, `commands.docs_check` and `commands.ui_check`
([[command:gate-release]]); the sweep's `commands.audit`, `commands.bench` and `commands.fidelity`
([[command:gate-sweep]]). Each of them fails its check when the check is due, with the component line, and
when component commands are built the gates' command rows read them and the refusal goes.
