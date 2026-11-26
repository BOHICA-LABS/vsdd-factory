"""``vsdd story deliver`` — local-mode delivery (package G4a).

The one merge onto the integration branch: the refusal list, the verdict
matched to the head, the merge in the detached integration worktree, the move
of the target branch, the record in the story closure and the cleanup, with
resumption after a kill at any point (commands/story-deliver.md).

Modules: :mod:`vsdd.delivery.cmd_story_deliver` (the command),
:mod:`vsdd.delivery.deliver` (the job's work function), :mod:`vsdd.delivery.checks`
(the refusal list) and :mod:`vsdd.delivery.local` (git that can run the
project's hooks, the branch move, the conflict merge-in and the intent file).
"""
