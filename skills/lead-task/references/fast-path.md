# Fast path

Skip `to-plan` (never validation, independent review, or authority) for a
small, well-understood issue whose source already settles the contract.

## Qualify

Every condition must hold; on any doubt, use `to-plan`:

1. Verified tracker item with concrete, testable acceptance criteria, current
   readiness/authority ([board](task-contract.md#verify-board-authority) or
   named-issue), and all blockers delivered in the baseline.
2. Known fix location and cause (not unknown, flaky, or under investigation).
3. No open design/stakeholder choice or design artifact (e.g., `.pen`).
4. No public/shared contract, ADR, persistence/migration, security, privacy, or
   permission boundary change.
5. No device, benchmark, or live-qualification gate outside repo checks.
6. No existing `to-plan` plan other than its own `Fast path` revision.
7. Sanity check: roughly three files or fewer (never overrides 1–6).

Record the evidence, a digest of the source's normalized contract text (goal,
scope, constraints, acceptance), and a brief plan (files, approach, checks) in
task state; recheck before push and acceptance.

## Deliver

1. Use the verified source as the contract and put one bounded implementation
   task plus the [integrated-candidate review task](review.md#commission-candidate-review)
   (distinct ID, dependent on implementation and pre-push checks) in the
   worker's brief.
2. Deliver via the [task-lead procedure](../SKILL.md) and include the brief
   plan and fast-path classification in the PR description.

## Escalate

If any condition fails at resume, review, or feedback, hold writes, record the
failed condition and retained branch/head/PR, and switch to tracker-mode
`to-plan` (attaching escalation evidence to the PR description if one exists
within write scope). Keep work held until the successor plan is approved.
