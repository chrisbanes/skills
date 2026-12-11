# Fast path

Use this for a small, well-understood change whose source already settles the
contract. It skips `to-plan`, not validation, independent review or authority.

## Qualify

Qualify only when every condition holds; otherwise use the full path. When in
doubt, use the full path.

1. The source is a verified tracker item with concrete and testable acceptance
   criteria as written. Confirm the binding-defined readiness gate with a
   verified direct invocation grant for named-issue intake or a
   [verified board authority pointer](task-contract.md#verify-board-authority)
   for board intake. Every blocker is complete with its required outcome in
   the baseline.
2. The fix location is known from the source or bounded inspection. The root
   cause is not unknown, flaky, intermittent or still under investigation.
3. No design decision, stakeholder choice or design artifact (such as a `.pen`
   file) is open or touched.
4. It changes no public or shared contract, ADR, persistence or migration,
   security, privacy or permission boundary.
5. It needs no device, benchmark, live-qualification or other gate that the
   repository's checks cannot run.
6. No `to-plan` plan or plan chain exists for the source other than its own
   runner-authored `Fast path` revision; reuse any other.
7. The expected change touches about three files or fewer. Size is a sanity
   check only; a small diff that fails conditions 1–6 does not qualify.

Record the classification once in the delivery record: each condition's
evidence, the contract digest (a digest of the source's normalized
contract-bearing text: goal, scope, constraints and acceptance criteria), and
a brief plan naming files, approach and checks. Before push and acceptance,
recompute it; a change is a failed condition.

## Deliver

1. Use the verified source as the bounded contract. Record the classification,
   source digest, intended paths and checks in task state.
2. Put one bounded implementation task and the full
   [integrated-candidate review task](../../to-plan/references/plan-templates.md#integrated-candidate-review-task)
   in the brief. Give the review task a distinct ID and dependencies on the
   implementation and pre-push evidence. Fill in the inputs and link the
   method, applying the task-lead review route on each round.
3. Pass the source, reviewed scope, target, checks and push hold to the worker
   through the [task-lead procedure](../SKILL.md). Put the brief plan and
   classification in the PR description if a PR is opened.

## Escalate

Recheck qualification at resume and before push or acceptance. Hold writes
when a condition fails, including after review or PR feedback. Record the
failed condition, original owner, branch, exact head and any retained PR.
Use tracker-mode `to-plan` with the recorded escalation and verified retained
work. If a PR exists, attach the escalation evidence in its description only
within the caller's write grant and use the planner's exact PR/head exception.
Keep affected work held until its verified successor contract is approved.
