# Worker path

Applies to rows recorded `path: worker` (tasks running on the worker path or legacy pre-task-lead rows).

## Gate each push

Worker commits locally, runs local checks, and returns
`branch <name>, head <SHA>, local checks <state>` (plus `, reviewer <handle>`
on worker-started review). Follow
[review checks](../../../lead-task/references/review.md) and
[round escalation](../../../lead-task/references/review.md#escalate-review-rounds)
with the bot as owner (record tie-breaks, with the task ID, in the ledger's
`self_decisions`; file follow-ups per [follow-ups](follow-ups.md)). Require
`ship` at the exact clean head before every push, and apply
[overrides](ledger-gates.md#match-overrides) of a tie-break first.

## Verify delivery

Verify sender and row on each hand-back (a hand-back grants no authority).
Worker pushes, opens/updates the PR per the inline
[PR-body rule](../../../lead-task/references/task-contract.md#pr-body), returns
`PR <full URL>, head <SHA>, checks and reviews <state>`, and
[shepherds](../../../shepherd/SKILL.md) CI and feedback. Verify repo, base,
head, checks, and reviewer verdict in the reviewer's thread before merging.

## Finish code work against the effective done rule

Verify merge at the host, persist outcome, settle worker and reviewer, and
retire checkouts per
[checkout lifecycle](../../../implement-with-subagents/references/checkout-lifecycle.md#retire).
On abandonment keep the branch, back up scratch/patches before settling via
Retire, and keep cleanup pending on any failure.
