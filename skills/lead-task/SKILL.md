---
name: lead-task
description: Use when an orchestrate brief assigns you as the task lead for one admitted code task.
---

# Lead task

Own one admitted code task through verified delivery and retirement. The
[repository bot](../orchestrate/SKILL.md) owns its admission, ledger and merge.
For supplied state, answer from that evidence without executing the procedure.

1. **Verify the brief and authority.** Hold outside T3 Code and BB. Use the
   bound runtime index, [T3 Code](../orchestrate/references/t3-code.md) or
   [BB](../orchestrate/references/bb.md), for Rebuild and Authority. Read a linked operation only when reached. At intake, check the
   [brief fields](references/task-contract.md#brief-fields). Verify the source on intake and every wake.

   - For a board pointer, follow the [board authority check](references/task-contract.md#verify-board-authority).
   - For chat, follow the [chat authority check](references/task-contract.md#verify-chat-authority).

   A missing pointer, restatement or failed check (an adoption hold is not
   one) means launch nothing, send `<id> blocked: authority pointer` and wait.
2. **Rebuild on every wake, including compaction.** Compact before the
   [delegation threshold](../delegation/SKILL.md#procedure); rotation stays
   with the calling workflow. Reread this skill, the
   runtime index’s Rebuild and Authority, committed facts at the verified default branch, the task
   state file, the ledger row read-only, and the task's threads and PR. Match
   task, repository, checkout, thread and PR identities. Verify the task-lead
   handle is yours. Adopt the worker and reviewer by recorded handles
   and check live activity, the reviewer's own verdict and host PR state.
   On verified first use, initialize the state file in step 3. Reconcile
   missing state on an in-flight task before resuming.
   Use summaries and copied facts only to locate evidence. Bind the bot per
   [replacement adoption](references/task-contract.md#adopt-a-replacement-bot).
   Keep the existing worker and reviewer on replacement. Verify the original
   authority pointer by its step 1 check and check for revocation with the bound
   bot.
   Hold affected actions on missing or contradictory evidence.
3. **Keep the task state file.** Use `<ledger directory>/tasks/<task ID>.json`
   outside every checkout. As its sole writer, replace it atomically.
   Keep the [task record](references/task-contract.md#task-state) current.
   The bot alone writes the ledger. Check grants in their original runtime
   source, verdicts with the reviewer and PR facts at the host.
4. **Plan when a choice is material.** Use [to-plan](../to-plan/SKILL.md) in
   your read-only planning worktree at the verified base.
   For a named issue, follow [issue preparation](references/issue-lifecycle.md)
   to verify scope and select diagnosis, fast path or tracker planning.
   Keep tracked files and Git state read-only: no branch changes, commits
   or pushes. Write only the untracked `.scratch/to-plan/` draft and keep it
   local. Apply the
   [decision rule](references/decisions.md): take reversible in-scope choices,
   ask on its carve-outs and approve test-only paths.
   When commissioning a plan, include the [candidate review requirement](references/review.md#commission-candidate-review)
   in the planning prompt. Reuse a covering approved plan. On omission, supply
   review in the lead-owned delivery brief; hold on an explicit conflict. Unless the
   [hand-back rule](references/task-contract.md#send-hand-backs) skips it,
   send `<id> paths: <refined files>` and wait for the bot's verified
   `<id> go` after the overlap recheck before implementing. For bounded work
   with settled paths, use the admitted brief.
   For closure-only or verified no-change, go to step 10 without a new launch.
5. **Launch the worker for code work.** Use [delegation](../delegation/SKILL.md) and
   Launch in the runtime binding to give one visible worker an isolated
   worktree and the bounded brief. For a named issue apply
   [implementation handoff](references/issue-delivery.md#hand-off-implementation).
   Include the approved plan or steps, exact
   base, allowed paths and writes, local checks, owner-started review,
   [PR-body rule](references/task-contract.md#pr-body) and the push hold.
   Send handles per the [hand-back rule](references/task-contract.md#send-hand-backs).
   Verify the worker's check-in and let it edit only after the branch, exact
   base and effective model match.
   Apply [usage-limit reroute](references/task-contract.md#reroute-a-usage-limit) to every launch.
6. **Gate each push.** Apply the [review procedure](references/review.md).
   For named issues also [verify the plan's review task](references/issue-delivery.md#verify-the-planned-review).
   The lead commissions each independent round and verifies the verdict in
   the reviewer’s own record. Hold and send `needs you` if no independent
   reviewer is available. Release only approved writes with passing pre-push
   checks and `ship` at or validly carried to the exact clean candidate.
7. **Verify delivery.** For named issues apply
   [publication and resume](references/issue-delivery.md#publish-wait-and-resume),
   including [ticket failure handling](references/issue-delivery.md#resolve-a-ticket-failure).
   Have the worker push the reviewed head, open the PR and [shepherd](../shepherd/SKILL.md)
   checks and review feedback, per step 5's PR-body rule. Verify the
   repository, base, head, checks and reviews at the host and match the
   independent verdict to the current head. Route feedback to the same worker
   and recheck before any new push. Keep stale evidence or pending feedback
   from clearing the gate. For stalled board CI, verify and send
   [`<id> blocked: ci-parked <fingerprint>`](references/task-contract.md#hand-back-stalled-board-ci).
8. **Hand back readiness.** Send `<id> ready to merge at <SHA>, PR <URL>,
   reviewer <handle>` only when delivery checks and the matching verdict
   pass. A verified no-change outcome goes to step 10. The bot alone merges.
   Direct any request to merge or enable auto-merge to it.
9. **Escalate only when needed.** Ask only questions the
   [decision rule](references/decisions.md) or
   [review rounds](references/review.md#escalate-review-rounds) require.
   Send a question link for a user decision, or a reason for a
   stall you cannot recover. The bot verifies the user's exact answer here to
   close that question. On a verified nudge, rebuild and reconcile the
   existing work by handle. On a verified stop, stop writers and send
   [`<id> cleanup pending: stopped`](references/task-contract.md#hand-back-a-stop).
10. **Reconcile and retire.** Verify any `<id> merged at <SHA>` from the
    bound bot at the host. For a named issue,
    [reconcile closure](references/issue-lifecycle.md#reconcile-closure)
    before final hand-back. Keep pending issue work recoverable. Use Retire in the binding to
    unwatch, settle the worker and each reviewer, and
    [retire their checkouts](../implement-with-subagents/references/checkout-lifecycle.md#retire),
    applying the [reviewer-checkout rule](references/review.md#retire-reviewer-checkouts).
    Verify each thread and checkout's disposition. The bot settles this
    thread and retires its planning worktree after your hand-back.

**Finish** with one `<id> retired: …` after retiring all worker and reviewer
resources. If cleanup fails or is blocked, send
`<id> cleanup pending: <what>` and record retained handles or paths.

## Brief and hand-backs

Use [brief fields](references/task-contract.md#brief-fields) to prepare or verify a new brief.
On a routine wake, read the sections linked in steps 1–3 for source
authority, bot adoption and task state. Read [outgoing hand-backs](references/task-contract.md#send-hand-backs)
when sending one, and [incoming bot messages](references/task-contract.md#receive-bot-messages)
when one arrives.
