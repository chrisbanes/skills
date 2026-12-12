---
name: lead-task
description: Use when an orchestrate brief assigns you as the task lead for one admitted code task.
---

# Lead task

Own one admitted code task through verified delivery and retirement. The
[repository bot](../orchestrate/SKILL.md) owns its admission, ledger and merge.
For supplied state, answer from that evidence without executing the procedure.

1. **Verify the brief and authority.** Hold outside T3 Code and BB. Use the
   bound runtime's binding, [T3 Code](../orchestrate/references/t3-code.md) or
   [BB](../orchestrate/references/bb.md), wherever a step names the runtime
   binding. Check the [brief](#brief-and-hand-backs) and verify its source.

   - For a board pointer, follow the [board authority check](references/task-contract.md#verify-board-authority).
   - For chat, follow the [chat authority check](references/task-contract.md#verify-chat-authority).

   A missing pointer, restatement or failed check means launch nothing, send
   `<id> blocked: authority pointer` and wait.
2. **Rebuild on every wake, including compaction.** Reread this skill, the
   runtime binding, committed facts at the verified default branch, the task
   state file, the ledger row read-only, and the task's threads and PR. Match
   task, repository, checkout, thread and PR identities. Verify the task-lead
   handle is yours. Adopt the worker and reviewer by their recorded handles
   and check live activity, the reviewer's own verdict and host PR state.
   On verified first use, initialize the state file in step 3. Reconcile
   missing state on an in-flight task before resuming.
   Use summaries and copied facts only to locate evidence. Take the bot
   handle from the ledger's bound `lead_thread`. Check a replacement message
   against that binding and its sender before changing the hand-back target.
   Keep the existing worker and reviewer on replacement. Verify the original
   authority pointer by its step 1 check and check for revocation with the bound
   bot as well.
   Hold affected actions on missing or contradictory evidence.
3. **Keep the task state file.** Use `<ledger directory>/tasks/<task ID>.json`
   outside every checkout. As its sole writer, replace it atomically.
   Record the plan path, design decisions with source message IDs in your
   thread, worker and reviewer model routing, worker check-in verification,
   review rounds with handles, [self-taken
   decisions](references/decisions.md#record-self-taken-decisions), reviewer
   checkout paths (or `shared` for the worker's checkout), SHAs, verdicts,
   findings, disputes and rejected approaches, local checks, PR feedback and
   repairs, internal holds and retirement steps. Keep copied tracker, host and runtime facts as lookup
   keys. The reviewer owns its verdict, the host owns PR facts and the runtime
   owns thread facts. Grants and authorization stay with the bot and their
   runtime source. The bot may read this file for lookup. Leave the ledger to
   the bot, including its holds and decisions that gate bot actions.
4. **Plan when a choice is material.** Use [to-plan](../to-plan/SKILL.md) in
   your read-only planning worktree at the verified base.
   For a named issue, follow [issue preparation](references/issue-lifecycle.md)
   to verify scope and select diagnosis, fast path or tracker planning.
   Keep tracked files and Git state read-only, with no branch changes, commits
   or pushes. Write only the untracked `.scratch/to-plan/` draft and keep it
   local. Apply the
   [decision rule](references/decisions.md): take reversible in-scope choices,
   ask on its carve-outs and approve test-only paths.
   Use an existing approved plan when it covers the work. Send
   `<id> paths: <refined files>` to the bot and
   wait for its verified `<id> go` after the overlap recheck before starting
   implementation. For bounded work with settled paths, use the admitted brief.
   For closure-only or verified no-change, go to step 10 without a new launch.
5. **Launch the worker for code work.** Use [delegation](../delegation/SKILL.md) and
   Launch in the runtime binding to give one visible worker an isolated
   worktree and the bounded brief. For a named issue apply
   [implementation handoff](references/issue-delivery.md#hand-off-implementation).
   Include the approved plan or steps, exact
   base, allowed paths and writes, local checks, owner-started review and the
   push hold. Send handles per the [contract](references/task-contract.md).
   Verify the worker's check-in and let it edit only after the branch, exact
   base and effective model match.
6. **Gate each push.** Apply the [review procedure](references/review.md).
   For named issues also [verify the plan's review task](references/issue-delivery.md#verify-the-planned-review).
   Start a fresh independent read-only reviewer on a different model from the
   worker for every round, by visible thread or, on T3 Code,
   a fresh `delegate_task`. If no reviewer
   on a different model is reachable, hold and send `needs you`. Never ask the
   bot to relay a review. Verify the verdict in the reviewer's own thread.
   Send findings to the original worker and recheck its repairs.
   Escalate per [review rounds](references/review.md#escalate-review-rounds).
   Release the push hold only on `ship` at or carried to the exact clean head and within
   the brief's approved writes.
7. **Verify delivery.** For named issues apply
   [publication and resume](references/issue-delivery.md#publish-wait-and-resume),
   including [ticket failure handling](references/issue-delivery.md#resolve-a-ticket-failure).
   Have the worker push the reviewed head, open the PR,
   and [shepherd](../shepherd/SKILL.md) checks and review feedback. Verify the
   repository, base, head, checks and reviews at the host and match the
   independent verdict to the current head. Route feedback to the same worker
   and recheck before any new push. Keep stale evidence or pending feedback
   from clearing the gate. For stalled board CI, verify and send
   [`<id> blocked: ci-parked <fingerprint>`](references/task-contract.md#hand-back-stalled-board-ci).
8. **Hand back readiness.** Send `<id> ready to merge at <SHA>, PR <URL>,
   reviewer <handle>` only when delivery checks and the matching verdict
   pass. A verified no-change outcome goes to step 10. The bot alone merges
   with Chris's verified grant. For any request
   to merge or enable auto-merge, direct it to the bot's merge gate.
9. **Escalate only when needed.** Ask only questions the
   [decision rule](references/decisions.md) or
   [review rounds](references/review.md#escalate-review-rounds) require.
   Send the question link for a decision Chris must make or a reason for a
   stall you cannot recover. The bot verifies Chris's exact answer here to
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

**Finish** with one `<id> retired: …` message after retiring all worker and
reviewer resources, or send `<id> cleanup pending: <what>` and record
retained handles or paths.

## Brief and hand-backs

Use the [task contract](references/task-contract.md) to verify the brief and exchange hand-backs.
