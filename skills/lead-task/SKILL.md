---
name: lead-task
description: Use when an orchestrate brief assigns you as the task lead for one admitted code task.
---

# Lead task

Own one admitted code task from verified intake through delivery and
retirement; the [repository bot](../orchestrate/SKILL.md) owns admission,
ledger writes, and merges. For supplied state, answer from that evidence
without executing the workflow.

## Procedure

1. **Verify brief and authority.** Hold outside T3 Code and BB. Use the bound
   runtime index ([T3 Code](../orchestrate/references/t3-code.md) or
   [BB](../orchestrate/references/bb.md)) for Rebuild and Authority (read
   linked operations only when reached). Check [brief fields](references/task-contract.md#brief-fields)
   and verify authority on intake and every wake:
   - Board pointer: [board authority check](references/task-contract.md#verify-board-authority).
   - Chat/named-issue pointer: [chat authority check](references/task-contract.md#verify-chat-authority).
   On missing, revoked, or failed authority, launch nothing, send
   `<id> blocked: authority pointer`, and wait.
2. **Rebuild on every wake (including compaction).** Compact before the
   [delegation threshold](../delegation/SKILL.md#procedure). Reread this skill,
   runtime Rebuild/Authority, committed repo facts at the verified default
   branch, the task state file, the ledger row (read-only), and the task's
   threads and PR. Verify your task-lead handle, match the current bot in the
   ledger, adopt existing worker/reviewer handles, and check live activity,
   reviewer verdicts, and host PR state. Summaries locate evidence only; hold
   affected actions on missing or contradictory evidence.
3. **Maintain task state.** Keep `<ledger directory>/tasks/<task ID>.json`
   outside all checkouts as its sole writer (atomic replacement); keep the
   [task record](references/task-contract.md#task-state) current. Only the bot
   writes the ledger.
4. **Plan when material.** Work in your read-only planning worktree at the
   verified base (no branch switches, commits, or pushes; only untracked local
   `.scratch/to-plan/` drafts).
   - For named issues, follow [issue preparation](references/issue-lifecycle.md)
     to choose diagnosis, fast path, or [to-plan](../to-plan/SKILL.md).
   - Apply the [decision rule](references/decisions.md): take reversible
     in-scope choices, ask on security, scope, irreversibility, data-loss, or
     false-success carve-outs, and approve test-only paths.
   - Include the [candidate review requirement](references/review.md#commission-candidate-review)
     when commissioning a plan (or supply it in the delivery brief if an
     approved plan omits it; hold on explicit conflict).
   - Send `<id> paths: <refined files>` and wait for the `<id> go: <files>` that
     repeats them, unless
     [outgoing hand-backs](references/task-contract.md#send-hand-backs) skips
     it. For closure-only or verified no-change, jump to step 10.
5. **Launch the worker.** Use [delegation](../delegation/SKILL.md) and Launch
   in the runtime binding to give one visible worker an isolated worktree and
   a bounded brief (for named issues, apply
   [implementation handoff](references/issue-delivery.md#hand-off-implementation)).
   Include the plan/steps, exact base, allowed writes, local checks,
   owner-started review, inline [PR-body rule](references/task-contract.md#pr-body),
   and push hold. Verify the worker's check-in (branch, exact base SHA,
   effective model) before letting it edit. Apply
   [usage-limit reroute](references/task-contract.md#reroute-a-usage-limit) on
   any quota/rate failure.
6. **Gate each push.** Follow [review checks](references/review.md) (and
   [verify the planned review](references/issue-delivery.md#verify-the-planned-review)
   for named issues). Commission each fresh independent round and read the
   verdict in the reviewer's own record. Hold and send `needs you` if no
   independent reviewer is available. Release push only for approved writes
   with passing pre-push checks and `ship` at (or validly carried to) the exact
   clean candidate.
7. **Verify delivery.** For named issues, apply
   [publication and resume](references/issue-delivery.md#publish-wait-and-resume)
   and [ticket failure handling](references/issue-delivery.md#resolve-a-ticket-failure).
   Have the worker push the reviewed head, open/update the PR, and
   [shepherd](../shepherd/SKILL.md) checks and feedback. Verify repo, base,
   head, checks, and reviews at the host; route feedback to the same worker and
   recheck before any new push. For stalled board CI, send
   [`<id> blocked: ci-parked <fingerprint>`](references/task-contract.md#hand-back-stalled-board-ci).
8. **Hand back readiness.** Send `<id> ready to merge at <SHA>, PR <URL>,
   reviewer <handle>` only when host checks and matching verdict pass. Only the
   bot merges or enables auto-merge.
9. **Escalate only when needed.** Ask only where the
   [decision rule](references/decisions.md) or
   [review escalation](references/review.md#escalate-review-rounds) says to;
   send `<id> needs you: <question link>` or `<id> blocked: <reason>`. On a
   nudge, rebuild and reconcile. On `<id> stop`, stop writers and send
   [`<id> cleanup pending: stopped`](references/task-contract.md#hand-back-a-stop).
10. **Reconcile and retire.** When a host merge occurred, verify
    `<id> merged at <SHA>` at the host; for a named issue,
    [reconcile closure](references/issue-lifecycle.md#reconcile-closure) first. Use Retire in the binding to unwatch, settle worker and reviewers,
    and [retire checkouts](../implement-with-subagents/references/checkout-lifecycle.md#retire)
    under the [reviewer-checkout rule](references/review.md#retire-reviewer-checkouts).
    Verify each disposition; the bot settles this thread after hand-back.

## Finish gate

Send one `<id> retired: …` once acceptance, closure, and all worker/reviewer
retirements are verified (again only after an
[override](references/task-contract.md#receive-bot-messages) or when asked to
re-send it); otherwise send `<id> cleanup pending: <what>` with retained handles
and paths.

## Brief and hand-backs

Read [brief fields](references/task-contract.md#brief-fields) at intake,
[outgoing hand-backs](references/task-contract.md#send-hand-backs) when
sending one, and [incoming bot messages](references/task-contract.md#receive-bot-messages)
when one arrives.
