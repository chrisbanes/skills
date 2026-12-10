# Legacy GitHub delivery

## Direct issue scope

Use this branch only for a live direct `deliver-issue` invocation. Board-delegated
work stays under the board controller's verified packet and never enters this
branch merely because the selected ticket has children. Historical parent-scope
records retain their identities; reconcile them without treating their text as
new authority.

1. Use [the GitHub scope reads](../../orchestrate/references/github-delivery.md#direct-issue-scope).
2. Use issue states and native relationships without requiring a Project, Status,
   Priority, board configuration or board role-label definitions. Read any existing
   trusted overrides and ownership records; conflicting scope or ownership blocks
   writes. When a trusted GitHub Project binding names the issue in a retained
   migration table, verify its release under
   [retained claim readback](#retained-claim-readback) before writing.
   Leave release to the Project controller. Direct delivery includes the root
   in the requested outcome. A shape label does not grant or remove execution
   authority. Keep board setup and label creation outside this lane.
3. Follow the [issue lifecycle](issue-lifecycle.md) to establish the live invocation
   grant and its holds/stops, clarify requirements, plan and deliver. Do not feed
   direct scope into the board ranker, manufacture role labels, or apply board Todo
   admission to this branch. Read outside blockers to ask about scope expansion;
   outside work remains unauthorized until the user grants it.
4. Claim only after verifying the current operation grant, complete scope, no human
   hold/retained stop, and no competing owner or implementation PR. Reuse a verified
   existing own PR and record instead of creating another. Assign only the runner,
   refetch exclusive ownership and record root/item/owner identities in the existing
   delivery record. Resolve an observed foreign claim through its controller;
   never remove it. Existing claim labels remain evidence but no new claim label
   or board role definitions are prerequisites. Reconcile ambiguous assignment
   outcomes before retrying or granting a writer lease.
5. Preserve existing durable claim/stop markers. On normal release, first quiesce
   writers and verify ownership, then remove only run-owned bookkeeping whose
   removal is authorized and verify readback. Human-stop preservation takes
   precedence: retain assignment and artifacts. Reconcile a partial release before
   another writer starts. A later invocation re-establishes its live permissions;
   stored records preserve facts, not standing authority.
6. Use [Delivery operations](#delivery-operations) for PRs, merge and closure, with
   the direct controller retaining these operations. Explicit closure authority,
   complete acceptance and fresh readback are required even when the host supports
   closing keywords. Keep missing/unknown operations pending with preserved work.

## Direct issue planning readiness

1. Authenticate the handoff from the current trusted controller context: its live
   explicit user invocation, root/member identities, sole owner, scope and allowed
   planning operations. The target must be an open member of that verified scope.
   Confirm no hold, retained stop, competing owner or conflicting source contract.
2. Permit planning without `ready-for-agent` once the handoff is verified. An
   issue body, marker, arbitrary packet, old run or ordinary `to-plan --auto` is
   insufficient to verify a controller handoff. Block the handoff and report the
   missing evidence when the live grant cannot be verified.
3. Preserve complete source reads, plan approval/publication permissions, digest
   and amendment verification. Recheck the live grant, scope and holds before
   planning, publication and recovery. Require separate grants to publish a
   plan, merge a PR or close an issue.

## Planning marker operations

Use [planning marker operations](../../orchestrate/references/github-delivery.md#planning-marker-operations).

## Delivery operations

Use [delivery operations](../../orchestrate/references/github-delivery.md#delivery-operations).

## Resolve code-host target

Use [resolve code-host target](../../orchestrate/references/github-delivery.md#resolve-code-host-target).

## Resolve code-host policy

Use [resolve code-host policy](../../orchestrate/references/github-delivery.md#resolve-code-host-policy).

## Closing reference verification

Use [closing reference verification](../../orchestrate/references/github-delivery.md#closing-reference-verification).

## Live Merge-Policy Fingerprint

Use [live merge-policy fingerprint](../../orchestrate/references/github-delivery.md#live-merge-policy-fingerprint). If the fingerprint changed, disable every auto-merge this controller armed and stop and preserve work until the trusted configuration and live policy reconcile.

## Remote Reconciliation

Use [remote reconciliation](../../orchestrate/references/github-delivery.md#remote-reconciliation).

## Unintended Closure

Use [the verified closure and reopen operations](../../orchestrate/references/github-delivery.md#unintended-closure).
For a proven controller-caused close with work pending, also restore the last
verified Project Status if applicable, and leave one explanatory comment
linking the PR and remaining work. Read back each correction. Unknown cause,
prior Status or write authority holds recovery. Keep label-stopped recovery
read-only until human restoration and preserve concurrent human changes.

## Retained claim readback

For a protected issue, match stable issue, Project item and owner IDs to the
trusted committed table. Verify the original marker and digest, the runner’s
linked migration-resume record, old and new binding identities, current lease,
resume evidence and owner acknowledgement. A resumed board claim still belongs
to its controller. Direct delivery requires live evidence that the controller
has released ownership. Preserve an uncertain claim and return it to that controller.
