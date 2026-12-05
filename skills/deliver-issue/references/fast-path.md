# Fast path

Use this for a small, well-understood change whose source already settles the
contract. It skips `to-plan`, not validation, independent review or authority.

## Qualify

Qualify only when every condition holds; otherwise use the full path. When in
doubt, use the full path.

1. The source is a verified tracker item passing its binding-defined readiness
   gate (including a verified direct invocation grant), whose acceptance criteria are concrete
   and testable as written, and
   every blocker is complete with its required outcome in the baseline.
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

1. Treat the source as the approved contract. Do not invoke `to-plan` or wait
   for plan publication approval. Standalone, the explicit request and the
   tracker readiness gate approve it.
2. Write the bounded change and its checks as the implementation task. Copy
   the full [integrated-candidate review task](../../to-plan/references/plan-templates.md#integrated-candidate-review-task)
   into the brief plan with a distinct ID and dependencies on implementation
   and required pre-push evidence. Fill in the review inputs, including the
   verified board review contracts when applicable, and resolve the method
   link so the reviewer can retrieve it.
3. Pass the source and complete brief plan in the
   [executor handoff](delivery-lifecycle.md#executor-handoff). For Project work,
   the controller publishes and verifies that task graph in its fast-path
   revision before handoff.
4. Put the brief plan and classification in the PR description.

## Escalate

Stop writes as soon as any condition fails during implementation, review or PR
feedback. Do not finish by flagging the growth in the PR. Preserve the branch,
commits, PR and evidence, and record which condition failed and why.

- Standalone: record the escalation (failed condition, branch and head) in the
  delivery record and, when a PR exists, in its description. Invoke
  `to-plan` in the [verified planning checkout](delivery-lifecycle.md#prepare-a-standalone-planning-checkout)
  with the retained work as evidence. Honor its gates before continuing.
- Project: return a replan packet to the controller under its
  [replan packet contract](project-handoff.md#return-a-replan-packet),
  citing the fast-path plan revision as the active plan.
