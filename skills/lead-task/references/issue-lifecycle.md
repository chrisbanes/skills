# Prepare a named issue outcome

Deliver the exact outcome admitted by the bot. Trackers own issue facts/labels;
runtimes own user messages; linked issues stay evidence until admitted.

1. Verify [brief fields](task-contract.md#brief-fields), authority
   ([chat](task-contract.md#verify-chat-authority) or
   [board](task-contract.md#verify-board-authority)), and live tracker/host
   state (scope, dependencies, holds, target branch, exact base SHA) via
   [provider bindings](../../orchestrate/references/provider-bindings.md). Hold
   on missing/foreign owners, unknown holds, incomplete graphs, or changed
   scope.
2. For a closure-only brief, verify acceptance directly against integrated
   behavior without launching a worker (return missing code outcomes to the bot
   for admission).
3. Reuse any verified approved plan (check author, digest, approval, current
   base) and apply the [planned review gate](issue-delivery.md#verify-the-planned-review).
   Apply the [decision rule](decisions.md) to unresolved scope/design choices.
4. For an unexplained bug with no plan, run [bug diagnosis](bug-diagnosis.md)
   first. Take the [fast path](fast-path.md#qualify) when all conditions hold;
   otherwise run tracker-mode [`to-plan`](../../to-plan/SKILL.md) in the
   read-only planning worktree at the verified target branch and SHA (keep the
   draft local until authorized to publish).
5. Send `<id> paths: …` and wait for the matching `<id> go: …` per
   [outgoing hand-backs](task-contract.md#send-hand-backs). Reuse an existing
   owner for matching retained scope after confirming exclusive path ownership.

## Reconcile closure

1. Verify the issue, dependencies, and separate closure grant against the
   user's original message (ask in-thread and hold if missing).
2. For merged work, verify delivered head/base at the host and read back native
   closures. For deferred or closure-only parent closes, verify fresh
   integrated acceptance and required child/blocker outcomes before closing.
   For verified no-change, apply every user override first, reconcile any
   retained PRs, confirm integrated acceptance on a clean checkout at the
   accepted baseline, and use the
   [provider no-change closure route](../../orchestrate/references/provider-bindings.md#verified-no-change-closure).
3. Reconcile unknown closes from authoritative tracker state before retrying;
   never re-merge to repair closure.
4. Record baseline, acceptance evidence, closure readback, and proposals in
   task state. Retire eligible worker/reviewer resources, then send one
   [`retired` hand-back](task-contract.md#send-hand-backs) once closure and
   retirement are verified (or `cleanup pending: closure <reason>` if pending).
   If an override refuses a no-change `retired` after you closed the issue,
   resume the work and leave the issue closed until the user grants
   [reopening](../../orchestrate/references/workflow/ledger-gates.md#match-overrides).
