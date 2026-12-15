# Prepare a named issue outcome

Deliver the exact outcome the bot admitted. The tracker owns issue facts
and label events. The runtime owns user messages. A linked issue is evidence
until admitted.

1. Check the [brief fields](task-contract.md#brief-fields) and match the live ledger and
   assigned worktree. For chat and named-issue intake, verify the original
   user message through the runtime binding. For board intake, independently
   recheck the exact issue and `LabeledEvent` under the
   [board authority check](task-contract.md#verify-board-authority). Hold
   on unknown authority and apply the stop procedure on verified removal.
   Refresh the supplied tracker and host identities, root and outcome scope,
   complete dependencies, existing owner, holds, selected target and exact
   baseline through the [provider bindings](../../orchestrate/references/provider-bindings.md).
   A missing or foreign owner, unknown hold, incomplete graph or changed scope
   holds affected action. Return competing legacy claims to their controller.
   Keep the existing claim and artifacts available for reconciliation.
2. Resolve current acceptance and whether any required outcome needs code.
   For a closure-only brief verify acceptance directly against integrated
   behavior. Start no implementation worker. If parent acceptance still needs
   code, return that missing outcome to the bot for admission.
3. Reuse a verified approved plan and its effective amendment chain. Verify
   author, digest, approval and current base. Apply the [delivery review gate](issue-delivery.md#verify-the-planned-review)
   to its review terms. Reconcile
   an unverifiable chain before requesting another plan. Apply the
   [decision rule](decisions.md) to unresolved acceptance, design or scope.
4. For a bug with clear expected behavior, no current plan and a speculative
   fix, apply [bug diagnosis](bug-diagnosis.md) before choosing the delivery
   route. Apply the [fast-path conditions](fast-path.md#qualify) to a bounded
   change with settled acceptance. Otherwise use
   [tracker-mode planning](../../to-plan/SKILL.md) with the verified named-issue
   handoff, target branch and SHA in the read-only planning worktree.
   Keep the untracked draft local until separately authorized to publish.
   Require the applicable user decision and plan approval, and preserve all
   marker and effective-contract checks.
5. Report refined paths and wait for the bot's verified go-ahead as the
   [task contract](task-contract.md#send-hand-backs) requires. A matching retained scoped outcome keeps
   its implementation owner. Verify exclusive path ownership before extending
   that worker's brief.

## Finish gate

Return the bounded brief, verified plan or closure-only outcome for the exact
scope. On a blocker preserve the source, owner, checkout, artifacts and required
next evidence. Continue other admitted work only through its own task lead.

## Reconcile closure

1. Verify the exact issue and dependency set and the separate closure grant
   against its original user message, including later limits, user stops and
   owner changes. If a required grant or decision is missing, ask the user here
   and hand back the pending action. Tracker and runtime evidence can verify
   facts. They cannot extend the brief.
2. For merged work verify the delivered head/base through the selected host.
   Independently read back all intended native closures. For a deferred
   close, verify complete, fresh integrated acceptance and all required
   descendant and blocker outcomes before using the tracker operation.
   For no-change, first reconcile retained PRs or unknown merges and verify
   current integrated acceptance and dependencies. Use the
   [provider's no-change closure route](../../orchestrate/references/provider-bindings.md#verified-no-change-closure)
   with no PR or merge operation. A closure-only parent must satisfy its
   own criteria on the integrated branch.
3. Reconcile unknown closes or attribution from the authoritative resulting
   state before any retry. Keep verified merge evidence if the issue is
   still open. Return unintended closures through authorized recovery,
   preserving concurrent human changes. Never merge again to repair closure.
4. Record the exact issue, checked baseline, acceptance evidence,
   independent closure readback, pending operation and any follow-up or eval
   proposals in task state. Apply checkout retirement only to eligible
   resources. On a verified no-change path, require a clean run-owned
   checkout at the accepted baseline with no unpublished work. Preserve its
   branch and skip PR unwatch when there is no PR. A closure-only lead has
   no worker or reviewer checkouts. Then send the single
   [`retired` hand-back](task-contract.md#send-hand-backs) once closure is verified and
   retirement is complete, or `cleanup pending: closure <reason>` when closure
   is pending, retaining the thread and evidence needed to finish it. Record
   the receipt in task state.

### Finish gate

Finish closure only once complete acceptance and terminal tracker readback
are verified. Report the exact outstanding grant, state or attribution if held.
