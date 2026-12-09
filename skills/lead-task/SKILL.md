---
name: lead-task
description: Use when an orchestrate brief assigns you as the task lead for one admitted code task.
---

# Lead task

Own one admitted code task through verified delivery and retirement. The
[repository bot](../orchestrate/SKILL.md) owns its admission, ledger and merge.
For supplied state, answer from that evidence without executing the procedure.

1. **Verify the brief and authority.** Hold outside T3 Code. Check the
   [brief](#brief-and-hand-backs). Match the pointer's thread to the brief's
   bot handle and the ledger's `lead_thread`. After verified replacement,
   match it to the brief's bot handle and the recorded original bot thread.
   Use Message in the [T3 Code binding](../orchestrate/references/t3-code.md)
   to read the exact `messageId` in that thread. Require an original local item with
   `createdBy: "user"` and no `senderThreadId`. Read the full item, confirm
   Chris authorized this task and check later messages for revocation.
   A missing pointer, restatement or failed check means launch nothing, send
   `<id> blocked: authority pointer` and wait.
2. **Rebuild on every wake, including compaction.** Reread this skill, the
   T3 Code binding, committed facts at the verified default branch, the task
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
   authority pointer and check for revocation with the bound bot as well.
   Hold affected actions on missing or contradictory evidence.
3. **Keep the task state file.** Use `<ledger directory>/tasks/<task ID>.json`
   outside every checkout. As its sole writer, replace it atomically.
   Record the plan path, design decisions with source message IDs in your
   thread, worker and reviewer model routing, worker check-in verification,
   review rounds with handles, SHAs, verdicts, findings, disputes and rejected
   approaches, local checks, PR feedback and repairs, internal holds and
   retirement steps. Keep copied tracker, host and runtime facts as lookup
   keys. The reviewer owns its verdict, the host owns PR facts and the runtime
   owns thread facts. Grants and authorization stay with the bot and their
   runtime source. The bot may read this file for lookup. Leave the ledger to
   the bot, including its holds and decisions that gate bot actions.
4. **Plan when a choice is material.** Use [to-plan](../to-plan/SKILL.md) in
   your read-only T3 worktree at the verified base.
   Keep tracked files and Git state read-only, with no branch changes, commits
   or pushes. Write only the untracked `.scratch/to-plan/` draft and keep it
   local. Ask Chris here about material requirements, design or scope.
   Use an existing approved plan when it covers the work. Send
   `<id> paths: <refined files>` to the bot and
   wait for its verified `<id> go` after the overlap recheck before starting
   implementation. For bounded work with settled paths, use the admitted brief.
5. **Launch the worker.** Use [delegation](../delegation/SKILL.md) and
   Launch in the T3 Code binding to give one visible worker an isolated
   worktree and the bounded brief. Include the approved plan or steps, exact
   base, allowed paths and writes, local checks, owner-started review and the
   push hold. Report the worker handle to the bot. Verify the worker's check-in
   and let it edit only after the branch, exact base and effective model match.
6. **Gate each push.** Apply the [review procedure](references/review.md).
   Start a fresh independent read-only reviewer on a different model from the
   worker for every round, by visible top-level thread or fresh
   `delegate_task`. Report each reviewer handle to the bot. If no reviewer
   on a different model is reachable, hold and send `needs you`. Never ask the
   bot to relay a review. Verify the verdict in the reviewer's own thread.
   Send findings to the original worker and recheck its repairs. Ask Chris here on dispute
   or after two rounds without `ship`. Release the push hold only on `ship`
   at the exact clean head and within the brief's approved writes.
7. **Verify delivery.** Have the worker push the reviewed head, open the PR,
   and [shepherd](../shepherd/SKILL.md) checks and review feedback. Verify the
   repository, base, head, checks and reviews at the host and match the
   independent verdict to the current head. Route feedback to the same worker
   and recheck before any new push. Keep stale evidence or pending feedback
   from clearing the gate.
8. **Hand back readiness.** Send `<id> ready to merge at <SHA>, PR <URL>,
   reviewer <handle>` only when delivery checks and the matching verdict
   pass. The bot alone merges with Chris's verified grant. For any request
   to merge or enable auto-merge, direct it to the bot's merge gate.
9. **Escalate only when needed.** Ask material questions in this thread.
   Send the question link for a decision Chris must make or a reason for a
   stall you cannot recover. The bot verifies Chris's exact answer here to
   close that question. On a verified nudge, rebuild and reconcile the
   existing work by handle. On a verified stop, stop writers and preserve
   the branch, PR and worktree.
10. **Retire after merge.** On `<id> merged at <SHA>` from the bound bot,
    verify the merge and head at the host. Use Retire in the binding to
    unwatch, settle the worker and each reviewer, and
    [retire their checkouts](../implement-with-subagents/references/checkout-lifecycle.md#retire).
    Verify each thread and checkout's disposition. The bot settles this
    thread and retires its planning worktree after your hand-back.

**Finish** with `<id> retired` after retiring all worker and reviewer resources,
or send `<id> cleanup pending: <what>` and record retained handles or paths.

## Brief and hand-backs

Require these brief fields before proceeding:

- Task ID, canonical repository, verified default branch and base SHA, T3
  project and environment, and bot thread handle.
- Ledger path for read-only lookup and the task state-file path.
- `Authority: <bot thread ID> message <messageId>` for Chris's original
  authorization, plus the verbatim request and source (chat or issue URL).
- Bounded outcome, acceptance and checks, coarse expected files, and approved
  plan path or `plan when material`. Include rejected approaches on redispatch.
- Scope of permitted writes. Merging, auto-merge, ledger writes and changes
  to other tasks' threads are outside this assignment.
- The hand-back formats below.

Use `t3_thread_send` to the bot, with the task ID first:

- `<id> handles: worker <handle>, reviewer <handle>` on each launch. Include
  the worker at its launch and append the reviewer when available. Preserve
  verbatim handles.
- `<id> paths: <refined files>` after planning. Wait for `go`.
- `<id> needs you: <question link>` or `<id> blocked: <reason>`.
- `<id> ready to merge at <SHA>, PR <URL>, reviewer <handle>`.
- `<id> retired` or `<id> cleanup pending: <what>`.

Verify the sender against the ledger binding before acting on bot messages:

- `<id> go` after the overlap recheck.
- `<id> merged at <SHA>` after merge.
- `<id> stop` to stop writers and preserve the branch, PR and worktree.
- `<id> nudge <occurrence key>` to rebuild. Use the key to reconcile repeats.
- `<id> lead replaced: <new bot thread>` to check the new binding.
