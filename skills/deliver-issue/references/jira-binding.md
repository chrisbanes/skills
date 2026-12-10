# Legacy Jira Cloud delivery

Not used in production.

## Binding validation

Use [the verified site, account and field mapping](../../orchestrate/references/jira-binding.md#binding-validation).

For setup, validate this binding read-only and report missing inputs or
   ambiguous mappings. Changes to Jira configuration, workflow, statuses or
   Jira project membership are unavailable. The GitHub Project migration
   applies only to the GitHub tracker.

## Scope and readiness

Use [the Jira source and dependency reads](../../orchestrate/references/jira-binding.md#scope-and-readiness). Apply [legacy readiness](#legacy-readiness).

## Legacy readiness

For board scope keep the trusted predicate identical across refreshes.
Ignore sprints. Fetch a known claimed identity separately if it disappears
from the result. If the role remains and departure is verified, block and
preserve its assignment, claim, slot and artifacts. If the role was
removed, apply stop-preserve and release capacity after quiescence. If the
separate read is inconclusive, preserve the claim as unknown. An unclaimed
departure leaves the candidate set.

Accept board candidates, including sub-tasks and epic roots, only with
their own eligible role and `parked: false`. Set `parked` by exact Backlog
status ID, or `false` for every item if no Backlog is configured. Require the
issue's human-applied agent-work role with no contradictory role for board
planning. For standalone `to-plan`, accept the selected open, non-parked
issue under the user's planning request without an agent-work label. For an
authenticated direct-issue invocation accept the root and verified open
descendants without requiring that label at initial discovery. Honor explicit
holds, prior stops, existing controller ownership and all blocker and plan
requirements in every mode. Record the observed mapped agent-work label for
an active direct or board claim. Recheck current labels before writes and on
resume; if that observed label was removed, apply
[stop and preserve](issue-lifecycle.md#establish-scope-and-authority).
A delegated board handoff inherits one item and its existing authority.
Never add or restore the agent-work label.

## Normalize and reconcile

1. For board ranking, supply the controller’s normalized ticket interface with
   stable Jira ID, canonical site-qualified browse URL, authenticated
   assignee account IDs, explicit parked state, full blockerRefs and
   openDescendants. Use a unique numeric local selection key derived from
   the immutable Jira numeric ID. Map exact configured statuses to the
   corresponding logical statuses for ranker input. A Done-category status
   is terminal on reads regardless of its ID. Keep an unknown status or
   missing type mapping out of dispatch and report it. Reconcile a retained
   claim that no longer matches before ranking, retaining its blocked slot.
2. Resolve built-in priority order from the project's priority scheme using
   the Jira v3 priority scheme/priority reads, or a trusted pinned order
   verified against the project if the scheme read is unavailable. For a
   custom single-select use its applicable field context/options and order,
   preserving option IDs across duplicate display names. If the effective
   order cannot be verified, block ranking. Put unset priority last. Resolve
   the Jira Rank field and obtain ascending order with JQL ORDER BY Rank ASC
   (use the resolved field identity if needed). Keep the scope predicate
   intact when supplying the outer ordering. Stable-sort by priority while
   retaining provider Rank order within equal priorities, then send indexed
   finite positions to `--candidate-order scope-position`. Keep original
   controller claim precedence.
3. Supply the normalized In Progress status as the claim marker and require
   runner assignment. A move to another In Progress-category status, including
   In Review, is a changed state. Block and retain a known claim without
   reverting it, even if the runner is still the assignee. Assignment alone
   can record a planning lease and never creates an implementation claim.
   Separate native blocker, stop, invalid type, selection loss and changed
   claim receipts. Apply the stop gate before plan hydration.

## Claim, release and status

1. Immediately before a write refresh configuration, identity, graph and
   ownership as relevant, with scope membership, raw status ID, labels and
   assignment. Respect the controller, lane grant and pre-existing human
   stops. Planning reservation may assign the runner while the item remains
   in To Do. Assign using PUT `/issue/{id}/assignee` with the exact account ID
   and read back. A release needs explicit lane authority and a verified
   owned lease. Transition to the configured target before clearing only the
   assignment this lease owns, and verify both effects. If a prerequisite
   changes, preserve current state and return it to reconciliation.
2. Use [the transition operation](../../orchestrate/references/jira-binding.md#status-transitions).
   A skipped claim leaves status in To Do
   and any verified assignment remains a planning lease. For a successful
   claim confirm both exact In Progress status and runner account.
3. Inspect authoritative results before retrying an ambiguous assignment,
   transition, link, marker or closure. A stale precondition blocks the
   mutation. Reuse a uniquely verified result. Retry only after proving
   absence within the active grant. Preserve unresolved effects and slot
   ownership; do not revert concurrent human changes.

## Planning marker operations

Use [the Jira marker operations](../../orchestrate/references/jira-binding.md#planning-marker-operations).

## Link and close

Use [the Jira link and close operations](../../orchestrate/references/jira-binding.md#link-and-close).

## Unavailable lanes and finish gate

Use [the Jira capability and finish gates](../../orchestrate/references/jira-binding.md#unavailable-lanes-and-finish-gate).
