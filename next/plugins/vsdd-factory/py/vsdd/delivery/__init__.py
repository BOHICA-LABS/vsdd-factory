"""``vsdd story deliver`` and ``vsdd story new-fix`` (packages G4a, G4b).

The delivery: the refusal list, the governed need a delivery measures and
waits on, the verdict matched to the head, the merge in the detached
integration worktree, the move of the target branch, the record in the story
closure and the cleanup, with resumption after a kill at any point
(commands/story-deliver.md, topics/governed-delivery.md). ``new-fix`` writes
the fix stories of a wave, a verify or a maintenance run and admits each
(commands/story-new-fix.md).

Modules: :mod:`vsdd.delivery.cmd_story_deliver` (the deliver command),
:mod:`vsdd.delivery.deliver` (the job's work function),
:mod:`vsdd.delivery.checks` (the refusal list and message builders),
:mod:`vsdd.delivery.governed` (the measured need, the hotfix target push and
``close_pull``), :mod:`vsdd.delivery.dependencies` (the manifest readers and
the approved list), :mod:`vsdd.delivery.newfix` (the fix stories of one run),
:mod:`vsdd.delivery.cmd_story_new_fix` (the new-fix command),
:mod:`vsdd.delivery.local` (git that can run the project's hooks, the branch
move, the conflict merge-in and the intent file) and :mod:`vsdd.delivery.pr`
(the pull-request sequence).
"""
