# Worker path: BB and T3 rows admitted before task leads or recorded `path: worker`. Removed in #266.

## Gate each push

The worker implements, checks and commits locally,
then returns `branch <name>, head <SHA>, local checks <state>`. On the
worker-started route, it sends that handback after `ship` with
`, reviewer <verbatim handle>` appended. Put one
independent read-only review task in the plan or bounded brief. Follow
[review checks and relay](../../../lead-task/references/review.md) for the brief,
behavioral review, routing and any lead relay required by the worker runtime.
Require a SHA-bound `ship`, `fix-first` or `rethink`.
Only the reviewer may withdraw its finding.
Send repairs to the original worker and follow the planned review route for
rechecks. Apply the
[review-round rule](../../../lead-task/references/review.md#escalate-review-rounds)
with the bot as owner. The bot records the tie-break decision in the task's
ledger row. It files follow-ups from its review record per
[follow-ups](follow-ups.md). Require ship on the exact clean head before every
push.

## Verify delivery

Handbacks wake the recorded lead for the existing
task. Verify sender and row, then take the pending local review or PR
verification step. A handback grants no authority.
The worker pushes the reviewed commit, opens the PR, returns
`PR <full URL>, head <SHA>, checks and reviews <state>`, and
[shepherds](../../../shepherd/SKILL.md) CI and feedback. Any delivery PR body
write or later rewrite follows the
[PR-body rule](../../../lead-task/references/task-contract.md#pr-body) carried
in the worker's brief, without holding delivery if the skill is absent. Check local
handbacks against the checkout and PR handbacks against the host's repository,
base, head, checks and reviews. Read the reviewer's thread for the matching
verdict. Return stale evidence or an actionable finding to its owner.

## Finish code work against the effective done rule

Verify merge at the host,
persist the outcome, settle worker and reviewer and apply
[checkout retirement](../../../implement-with-subagents/references/checkout-lifecycle.md#retire).
Verify disposition in the runtime inventory. Keep cleanup pending on failure.
On abandonment keep the branch and settle both threads; settling may remove the
worktree, so copy its work first through Retire in the runtime binding, where
the binding copies.
