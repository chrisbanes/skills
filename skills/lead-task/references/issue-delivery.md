# Deliver a named issue outcome

## Hand off implementation

1. Use [`implement-with-subagents`](../../implement-with-subagents/SKILL.md)
   with one approved PR's task graph and apply
   [implementation ownership](../../delegation/references/subagent-selection.md#implementation-ownership).
   Brief the worker with the approved plan/fast-path contract, target branch
   and exact base SHA, allowed writes, inline [PR-body rule](task-contract.md#pr-body),
   and push hold.
2. Identify affected checks from changed contracts and consumers. Defer a
   required full check to PR CI only when trusted CI/host config proves
   equivalent coverage on the PR head (name the pending checks and trigger);
   otherwise run it locally. Apply
   [live qualification](qualification-failure.md) only when the source requires
   asynchronous or persistent live qualification.
3. For a numbered plan, verify permalink, payload digest, and active revision;
   bind its `rN/` evidence directory in task state and briefs.
4. For an empty candidate, use
   [verified no-change closure](../../orchestrate/references/provider-bindings.md#verified-no-change-closure).
   For a changed candidate, verify the declared review task and exact-head
   `ship` before releasing the push hold.

## Verify the planned review

1. Confirm the plan declares an independent review task; if omitted, add
   [candidate review](review.md#commission-candidate-review) in the delivery
   brief (hold on explicit conflict with the plan owner).
2. Run [review checks](review.md) with fresh independent reviewers per round,
   routing repairs to the original worker. Verify the reviewer's own `ship` (or
   [carried `ship`](review.md#carry-ship)) and pre-push checks at the exact
   clean candidate before push.

## Resolve a ticket failure

1. Allow routine in-scope fixes with the original worker without consuming the
   mechanical plan-mismatch budget (one focused diagnosis + two repair cycles).
   Verify ownership of any newly affected path.
2. If a non-required-CI failure recurs without a concrete lead, dispatch at
   most one focused read-only investigation, save its handle/outcome, and
   resume the original worker only with a concrete lead (hold if none).
3. Stop affected writes when the budget runs out, the design fails,
   [behavioral review](behavioral-review.md) escalates, or the fix changes the
   accepted contract. Contract-preserving alternatives can replan; changes to
   outcome, policy, or permissions require a user decision and source update.
4. For an authorized full replan with retained work, post the runner-owned
   [tracker replan request](../../to-plan/references/github-mode.md#build-the-source-packet)
   naming the retained PR/head and invalid assumption, verify readback, and
   continue only with the approved successor plan and bot `go`.

## Publish, wait and resume

1. Once pre-push gates pass, have the worker open or update one PR at the
   reviewed head per the [PR-body rule](task-contract.md#pr-body), applying
   [closing-reference verification](../../orchestrate/references/workflow/named-issue.md#verify-closing-references-and-merge)
   and preserving human edits. Reconcile unknown writes from the host before
   retrying.
2. Apply [PR review timing](../../shepherd/references/pr-review-timing.md) to
   start external review during CI, and use `shepherd` / runtime PR watch
   (reconciling on wake if watching is unavailable). Route feedback to the
   original worker and recheck before any new push.
3. On resume, rebuild from task state, runtime handles, and fresh host/tracker
   reads; keep the existing PR and watcher. Report `ready to merge` to the bot
   only when final-head checks, review verdict, and finding dispositions pass.
