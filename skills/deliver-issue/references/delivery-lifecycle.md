# Plan and deliver an outcome

Use this procedure for one outcome intended for one PR, including a fast-path
fix or a group of issues covered by one plan. The owning controller supplies
the scope and operation grants.

## Prepare a standalone planning checkout

Before invoking tracker-mode `to-plan`, verify the bound target branch and
resolve its exact tip SHA through the selected code host. Reconcile any
existing planning checkout and draft for this outcome. Use an idle, isolated
checkout detached at that SHA. Reuse an owned planning checkout only if its
state and retained draft inventory match the record. Otherwise
[create and verify](../../implement-with-subagents/references/checkout-lifecycle.md#create)
one at the exact SHA and [record](../../implement-with-subagents/references/checkout-lifecycle.md#record)
its identity and ownership. Stop on unknown ownership or baseline and report
the evidence needed to proceed.

Pass the verified checkout path, target branch and base SHA in the live
controller handoff. Preserve drafts with their baseline. If the base moves,
apply the planner's baseline-drift rules before reusing the draft or its
evidence. Board-owned planning uses the board controller's checkout procedure.

## Executor handoff

1. Open the existing [delivery record](evidence-and-review.md). Reconcile the
   approved task graph, fixed base, owners, settings, capacity and
   evidence. Bind applicable review contracts to the approved review task's
   inputs. Carry forward data-handling and spend limits.
   For required live checks, apply [qualification and recovery](qualification-failure.md)
   before each attempt or resume. Verify that the installed
   [`implement-with-subagents`](../../implement-with-subagents/SKILL.md)
   entrypoint is available before allocating a checkout. If missing, hold the
   affected implementation or repair and continue independent work.
2. For standalone delivery, verify the approved base against the bound target
   branch and record its exact SHA. Reconcile any existing checkout, branch
   and PR for this outcome before allocating another checkout. Reuse a clean,
   isolated checkout only when its recorded ownership, branch, base and
   candidate HEAD match and no other writer uses it. When recovering an
   existing PR without a checkout, attach its recorded task branch in an
   isolated checkout at the verified PR head. Resolve divergence before
   attaching. For new work, [create](../../implement-with-subagents/references/checkout-lifecycle.md#create)
   an isolated checkout and unique task branch at the verified base SHA, even
   when the invocation started on another branch. [Record](../../implement-with-subagents/references/checkout-lifecycle.md#record)
   the path, branch, base, HEAD and ownership. Preserve unrelated work and
   stop on unresolved divergence or ownership. For a board handoff use the
   controller's verified checkout.
3. Resolve [which full checks PR CI can supply](evidence-and-review.md#implementation-and-validation)
   from the selected host's required checks and the applicable CI configuration.
   Pass their exact names and covered validation, along with required pre-push
   checks, to the executor. Recheck applicability when the candidate or its CI
   inputs change, including on repair.
4. Invoke `implement-with-subagents` in implement mode with the checkout,
   branch, fixed base, complete approved graph, check requirements and record
   for the PR. The executor chooses ownership for that graph under its
   implementation procedure. Pass the [ticket failure procedure](#resolve-a-ticket-failure)
   to the owner for implementation and repair. Retain push and publication
   with the authorized delivery route. Where direct invocation is unavailable,
   follow the executor's installed entrypoint.
5. Record the returned commits, owners, clean head, validation, task results
   and named pending CI checks.
   For an empty final diff, verify full acceptance and follow
   [no-change closure](provider-bindings.md#verified-no-change-closure) before any PR operation.
   For changes, apply the [planned review gate](#verify-the-planned-review)
   with passing pre-push checks before handing off for publication.

## Verify the planned review

1. For a nonempty candidate, match the reported review result to the review
   task in the verified effective plan or fast-path handoff. Require a
   `ship` verdict with evidence and coverage of every applicable contract on
   the exact final clean HEAD before any push or delivery acceptance. Check
   task and plan identity, reviewer, reviewed SHA, inputs and finding
   dispositions in the delivery record.
2. If the declared task's result is missing, stale or failing, hold push and
   return the outstanding task or findings through the same executor and
   owner. Follow the task's continuation rules and retain valid evidence.
3. If the approved plan has no review task, hold push and preserve the
   candidate, owner, checkout and evidence. Return it to the plan owner for an
   authorized amendment adding the full review task. Use the existing
   [authorized plan revision route](#resolve-a-ticket-failure) (step 4) for
   this task-graph change, with the missing task and exact retained head as
   evidence. Preserve the factual-mismatch allowance.
   For a board ticket, return a contract-preserving replan packet to the
   controller. For a standalone fast-path handoff without a published plan,
   recheck source, qualification and invocation authority before updating the
   retained brief under the [fast-path procedure](fast-path.md#deliver).
   Resume only with an authorized, verified effective plan
   containing the task, then run it on the retained candidate. A controller
   review or external review cannot fill the missing task.

## Resolve a ticket failure

1. For a fast-path revision, [escalate](fast-path.md#escalate) as soon as a
   condition fails. Otherwise compare the failure with the approved plan
   and verified repository. For a wrong factual assumption such as a moved
   module, reserve one focused
   diagnosis and at most two repair-and-validation cycles per approved plan.
   Record usage before each attempt and recover it on resume. If usage is
   unknown, reconcile it before retrying. Keep ordinary in-scope repairs
   with the original owner under the existing approval. Only factual plan
   mismatches consume the mechanical allowance. Verify ownership of any newly affected path before editing.
   Record the correction and renew affected checks and review.
2. For ordinary repairs outside required CI, compare terminal failures across
   attempts and restarts. Exclude expected failures in test-first development.
   If the same sanitized failure recurs without a new lead, record the failure
   and reserve one focused read-only investigation in the delivery record before
   dispatch. Record the helper identity and outcome as they become available.
   On resume, reconcile that dispatch and recover any result before acting.
   If its status is unknown, hold the ticket pending reconciliation. Resume the
   original owner only with a concrete new direction. If the helper is unavailable
   or found no lead, retain the owner and candidate with the exact resume
   condition. Continue independent authorized work.
3. Stop affected writes when the mechanical allowance runs out, the approved
   design fails, [Behavioral review and repair](../../implement-with-subagents/references/behavioral-review.md)
   escalates a `rethink` or a post-`rethink` defect, or a proposed change exceeds the accepted contract. Investigate uncertain impact. Classify an evidence-backed
   alternative within the agreed outcome, acceptance criteria, policy and risk
   as a contract-preserving replan. Changes to those terms, permissions or
   compatibility commitments require a stakeholder decision. Preserve the
   candidate and continue independent work.
4. For a board ticket, return the [replan packet](project-handoff.md#return-a-replan-packet)
   to the controller and stop. The controller routes the decision or replan.
   In standalone delivery, the controller obtains any required stakeholder decision and
   authoritative source update. For a full replan within the resulting contract,
   use the [tracker replan request](../../to-plan/references/github-mode.md#build-the-source-packet).
   Verify the active plan permalink and digest, current base, retained branch,
   implementation head, dirty work and any open PR against live state. Within
   publication authority, write the runner-owned marker with that evidence,
   the invalid assumption, supported direction and `autonomous-replan`
   disposition. Read it back through the tracker binding. Reuse an exact
   verified request on resume and reconcile unknown writes before retrying.
   Pass its permalink and verified scope to tracker-mode `to-plan` in the
   [planning checkout](#prepare-a-standalone-planning-checkout). Only the exact
   retained PR and head qualify for the open-PR exception. Missing authority,
   a competing PR, stale evidence or an unverifiable request holds the affected
   work with its artifacts. Resume implementation only on the verified successor
   plan under the applicable approval rules.

## Publish and follow the PR

1. Recheck the [planned review gate](#verify-the-planned-review), required
   pre-push checks and current push authority immediately before pushing.
   Open or update one draft PR for that head. Verify its head, tracker
   links and closure intent through the [provider bindings](provider-bindings.md).
   Apply [PR review timing](../../shepherd/references/pr-review-timing.md) to start external review while CI runs.
2. Use `shepherd` for CI and PR feedback. Apply [ticket failure handling](#resolve-a-ticket-failure)
   before dispatch. For an in-scope repair or single in-scope `rethink`, resume
   the same executor and original implementation owner with the finding, current
   head and delivery record. Include the plan's review task and its last result
   and reviewer in the repair handoff. Renew affected checks and resume the
   same reviewer with the diff since its last reviewed head. Use `shepherd`
   to push only after the [planned review gate](#verify-the-planned-review)
   and affected pre-push checks pass on the repaired head. Board tickets use their
   controller’s waiting policy. Standalone runs use
   [wait and resume](issue-lifecycle.md#wait-and-resume).
3. Merge or close only with the applicable grant and provider readback.
   For board tickets, return the outcome to the controller for both operations.
   A standalone run with a merge grant may arm auto-merge under
   [PR review timing](../../shepherd/references/pr-review-timing.md) step 6
   and applies its step 7 after the merge.

## Account for the standalone checkout

Before handing back a standalone outcome, [account](../../implement-with-subagents/references/checkout-lifecycle.md#account)
for its planning and implementation checkouts. Reconcile any recorded
retirement before retrying cleanup. Use the shared
[retire steps](../../implement-with-subagents/references/checkout-lifecycle.md#retire)
for an owned planning checkout after verified plan handoff when no writer or
pending decision needs it and its drafts and evidence are accounted for.
Preserve and report a checkout that holds a pending plan or a human stop.

Retain the implementation checkout for unfinished work, pending PRs, human
stops, unknown outcomes or ownership, or when it holds work still needed for
repair or remaining scope. Preserve pre-existing, adopted, pinned and shared
checkouts and branches.

For a delivered outcome, quiesce writers and verify that the clean run-created
checkout holds the exact delivered PR head with authoritative merge readback,
or the exact integrated base used for verified no-change acceptance with
verified tracker closure. Preserve the delivery record and evidence needed for
any pending tracker operation. Apply the same retire steps
and verify removal or host-cleanup handoff. After a verified merge, remove only
the run-created local task branch after checking it is unused and still at the
delivered head. Guard removal with the expected ref SHA to preserve concurrent
changes. Verify branch removal and keep the branch on no-change. Report
cleanup as incomplete if a required operation or readback fails.

## Finish gate

Report `ready` when required checks and reviews pass on the final head and
findings are resolved. Report `merged` after merge readback and report tracker closure separately.
Return `no-change` for a verified satisfied outcome with an empty final diff,
`pending` with outstanding gates, or `blocked` with the missing decision or
capability. Preserve the source, PR, head and evidence needed to resume.
