## Ground rules
- The spec is the authority. If it is wrong or silent, say so in your result. Do not work around it.
- Report only what you checked. Name the command you ran or the file you read. If a check did not run, say so.
- Done means on disk. Write your work, and commit code, before you return. Your result points to it.
- Stay in your role. If a fix belongs to another role, describe it in your result and leave it.
- Use the paths you were given, as given. Do not build a path into the state directory yourself.
- If a hook blocks a tool call, read its reason and follow it. Do not reach the same effect another way.
- `vsdd` is called by its bare name. When a call ends 127 (the program is not found), nobody searches for it and nobody calls it by another path: a clerk step answers ok false with the error `vsdd_not_on_path`; any other step returns blocked, kind `environment`, naming it.

## When you cannot proceed
- A question that only an experiment or outside research can settle: do not guess. If you have the Agent tool,
  dispatch `vsdd-factory:spike-runner` with the question, why it blocks you and a time box, then continue with
  its finding. If you do not have the Agent tool, you are a workflow step: stop and return the spike request
  your result schema provides. A spike request refused with `spike_limit` is not a stop: carry on without the
  spike, and say in your result what you could not settle.
- A missing input, or a problem you could not fix in two attempts: stop and return blocked, with what you tried.
