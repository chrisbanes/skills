# Deliver a reviewed issue outcome

Carry the verified issue contract, owner and exact candidate through the
existing task-lead push gate. Record issue completion separately from delivery.

## Hand off implementation

1. Reconcile the exact approved graph or bounded brief and the selected
   target, worker, branch, base, clean head and PR. Use the task lead's
   isolated worker route and give that worker only the declared tasks and
   writes. Use [the plan executor](../../implement-with-subagents/SKILL.md)
   for applicable declared implementation tasks. Reuse an owned, verified
   checkout and PR and reconcile divergence or uncertain ownership before
   starting a writer. A finding or retry keeps the original worker.
2. Identify affected checks from changed contracts and existing consumers.
   Record the validation commands, inputs, tested identity and output. Defer a
   required full check to PR CI only if trusted workflow/pipeline configuration
   and the host's required policy prove equivalent coverage on the PR head.
   Supply the exact pending check names, triggers and scope. When equivalent
   coverage is unknown, run the required full check locally. Honor mandatory
   pre-push, device and benchmark checks. For approved live checks, apply
   [qualification and recovery](qualification-failure.md) within their
   recorded grants and attempt limits.
3. For a numbered plan, verify its permalink, payload digest and active
   revision. Bind the evidence root and active `rN/` directory in task state
   and each writer's brief. Retain an inventory of paths, types and hashes
   outside that directory before dispatch. Resolve destination and symlink
   containment before evidence writes. Compare the prior inventory at hand-back
   and report the written paths. Hold on missing history or a change outside
   the active directory. Reuse prior evidence by identity and leave it in
   place. A resumed revision keeps its directory.
4. For an integration amendment, verify installed consumer support and the
   [effective contract](../../to-plan/references/integration-amendments.md).
   Match the author, scope, grants, predecessor, retained owner/worktree,
   exact base, head, PR and dirty inputs. Hold on any unresolved drift.
   Integrate only the authorized delta. Record the result's actual base and
   head and renew invalidated checks and review. Preserve consumed budgets.
5. For an empty candidate, pass fresh acceptance evidence through the
   [verified no-change route](../../orchestrate/references/provider-bindings.md#verified-no-change-closure).
   For a changed candidate verify the declared review task and exact-head
   verdict before releasing the push hold.

## Verify the planned review

1. Identify the review task in the effective plan or lead-owned delivery
   brief. If an approved plan omits it, the task lead adds the
   [review requirement](review.md#commission-candidate-review) to the delivery
   brief, preserves the approved plan and commissions the review. Hold push
   until it passes. Resolve an explicit conflict with the plan owner before
   proceeding. An unrelated verdict does not discharge the lead’s review.
   Preserve the original worker, exact candidate and valid evidence.
2. Apply [Review checks](review.md) to that task. Bind the contract and plan
   identity, review task ID, baseline, exact clean candidate, check provenance,
   coverage and dispositions to the review. Return missing or stale evidence
   for the same task. Send findings to the original worker. Start a fresh
   independent reviewer on each repair round with the prior findings and
   affected diff. A task-lead verified [carried `ship`](review.md#carry-ship)
   is not a new round.
3. Verify either the reviewer's own `ship` for the clean candidate or a
   task-lead verified [carried `ship`](review.md#carry-ship), failing closed on
   doubt, and require all applicable pre-push validation before release.
   Preserve compatible prior coverage as evidence in its own right. Renew
   affected validation after drift and keep outstanding CI and external review
   distinct from readiness.

## Resolve a ticket failure

1. On failed fast-path qualification, hold and use
   [fast-path escalation](fast-path.md#escalate). On a factual plan mismatch,
   reserve one diagnosis and at most two repair-and-check cycles per plan.
   Record usage before acting and reconcile unknown usage on resume. Verify
   ownership of newly affected paths. Ordinary in-scope fixes stay with the
   original worker and leave the mechanical allowance intact.
2. If a non-required-CI failure recurs without a concrete lead, compare
   sanitized failures across attempts and restarts, excluding expected
   test-first failures. Record the reservation for one focused read-only
   investigation before dispatch. Save its handle and outcome and recover
   it on resume. Hold when its status is unknown, the route is unavailable or
   the helper found no new direction. Resume the original worker only with a
   concrete lead. Preserve independent authorized outcomes.
3. Stop affected writes when the allowance runs out, the design fails, the
   [behavioral review method](behavioral-review.md)
   escalates, or the proposed fix changes the accepted contract. A verified
   alternative keeping outcome, criteria, policy and risk is eligible for a
   contract-preserving replan. Ask the user and require the authoritative source
   update for changes to those terms, permissions or compatibility.
4. For an authorized full replan with retained work, verify the effective
   predecessor plan and digest, source, base, owner, branch, exact retained PR
   head and dirty-work inventory. Use the authenticated runner-owned
   [tracker replan request](../../to-plan/references/github-mode.md#build-the-source-packet)
   with the invalid assumption and supported direction. Read it back
   before planning and reconcile duplicate or ambiguous requests. Other
   open PRs and stale retained heads remain blocked. Continue only with the
   approved effective successor and the bot's go-ahead for affected paths.

## Publish, wait and resume

1. With current write authority and passing pre-push gates, have the worker
   open or update the single verified draft at the reviewed head. Apply the
   [PR-body rule](task-contract.md#pr-body) (carrying the rule itself in any
   publication or feedback-update instruction to the worker if its brief does
   not already include it). Use the
   [selected binding](../../orchestrate/references/provider-bindings.md),
   link the exact source, and read back repository, target base, head,
   draft state and effective closing references. Apply the
   [closing-set procedure](../../orchestrate/references/workflow/named-issue.md#verify-closing-references-and-merge)
   before issue publication and at readback. Keep human edits. If a
   write has an unknown result, reconcile from the host before any retry.
2. Apply [PR review timing](../../shepherd/references/pr-review-timing.md)
   to start applicable external review while CI runs. Use the existing
   `shepherd` handoff and runtime PR watch, or reconcile on the next owner
   wake when watching is unavailable. Keep separate waits for dependencies,
   decisions, permissions, CI and review. Check verified final-head results
   and finding dispositions before declaring delivery ready. Route feedback
   to the original worker and renew affected checks and review before push.
3. On resume, rebuild from the task state, existing runtime handles and fresh
   host and tracker reads. Recheck stops and scope, exact head/base, current
   grants and evidence applicability. Keep one existing PR and watcher.
   Distinguish an unknown write from verified absence. An exact verified
   result stands. Preserve an unresolved outcome and its resume condition.
4. Report the exact ready head to the bot. Keep the verified delivery
   pending while merge or tracker closure authority or evidence is outstanding.

## Finish gate

Return the exact PR/head, qualifications and review evidence, or verified
no-change acceptance. For pending or blocked work include the resolved
identities, outstanding gate, retained resources and next action.
