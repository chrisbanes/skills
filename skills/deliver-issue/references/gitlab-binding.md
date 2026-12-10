# Legacy GitLab delivery

Not used in production.

## Configuration

Read the controller's trusted `docs/agents/deliver-tasks.md`. Use [GitLab configuration](../../orchestrate/references/gitlab-binding.md#configuration).

## Transport and credentials

Use [GitLab transport and credentials](../../orchestrate/references/gitlab-binding.md#transport-and-credentials).

## Tracker operations

### Scope and readiness

Use [GitLab scope and readiness](../../orchestrate/references/gitlab-binding.md#scope-and-readiness). Apply [legacy readiness](#legacy-readiness).

### Planning marker operations

Use [GitLab planning marker operations](../../orchestrate/references/gitlab-binding.md#planning-marker-operations).

### Link and close

Use [GitLab link and close](../../orchestrate/references/gitlab-binding.md#link-and-close).

### Tracker availability and finish gate

Use [GitLab tracker availability and finish gate](../../orchestrate/references/gitlab-binding.md#tracker-availability-and-finish-gate).

### Legacy readiness

Apply the holds, ownership, graph and plan checks. For standalone `to-plan`,
accept the selected open issue under the user's planning request without
requiring an agent-work label. Board planning requires the open issue's own
human-applied agent-work role and no contradictory role. The direct-issue
controller may accept the named open root and verified scope without an
initial agent-work label if its invocation grants that branch. Preserve
explicit stops in every mode and observed role removals for controller-owned
work. A handoff inherits exactly one claim and its grant. Neither planner
nor controller adds or restores the agent-work role.

### Controller ranking

For controller ranking, normalize to the shared ticket interface. Use the
bound host and immutable issue ID for `itemId`, canonical issue URL for
`itemRef`, IID for `number`, and authenticated host-qualified numeric identities for
assignees and the runner. Use `parked: false`, null priority and stable
IID order for positions. Closed maps to Done; open without a claim label
maps to Todo, including an assignment-only planning lease. An open issue
with the claim label requires exclusive runner assignment for In Progress.
Preserve raw labels and pass
`--claim-marker '{"label":"<resolved name>","requiresAssignment":true}'`.
A foreign or non-exclusive assignment blocks the claim. Keep unknown-graph
items out of runnable ranker input, accounting for their retained claims
against capacity and preserving them in controller reconciliation. Only
pass complete blocker and descendant data as such.

### Claim, stop and release

1. Before any material write or recovery, refresh the bound configuration,
   exact issue, graph, scope membership, state, labels, account/assignees and
   applicable grant. For an owned claim that disappears from selection, read
   the exact issue separately. Loss of the claim label on an owned open
   implementation issue or loss of its required agent-work role is
   `stop-preserve`: stop writers before releasing capacity, preserve the
   assignment, plan and all artifacts, and keep a durable stop receipt.
   Never recreate the claim or restore the role to continue. A verified
   scope departure with both labels intact, changed assignment or unknown
   read blocks and preserves the claim and slot. Check stops before hydrating
   plans or interpreting assignment as a new lease.
2. Within the controller's serialized claim lane, require open state,
   complete graph, applicable role/plan gates, an absent claim label and
   either no assignee or exactly the runner under its verified lease.
   Use one `PUT projects/:id/issues/:issue_iid` with `add_labels` set to
   the verified claim name and `assignee_ids: [<runner ID>]`. A planning
   reservation uses only the assignment under its separate grant. Refetch
   the exact issue and verify the intended label and exclusive assignment
   before dispatch. GitLab does not offer a conditional assignment update
   here. Refuse a stale or conflicting snapshot; if a concurrent change or
   partial effect is observed, preserve it and reconcile before dispatch.
3. For an explicitly authorized release of a verified, still-owned lease,
   remove only its claim label with `remove_labels` and clear only the
   verified exclusive assignment owned by the lease using `assignee_ids: []`.
   Never run release as a response to a human stop. Verify the resulting state;
   retained planning assignments need their own disposition. Reconcile
   ambiguous effects through a fresh issue read before any retry.

## Code-host operations

Use [GitLab code-host operations](../../orchestrate/references/gitlab-binding.md#code-host-operations).

## Unavailable operations

Use [GitLab unavailable operations](../../orchestrate/references/gitlab-binding.md#unavailable-operations).

## Live Merge-Policy Fingerprint

Use [GitLab live merge-policy fingerprint](../../orchestrate/references/gitlab-binding.md#live-merge-policy-fingerprint).

## Reconciliation

Use [GitLab reconciliation](../../orchestrate/references/gitlab-binding.md#reconciliation).

## Setup

`setup` makes no GitLab writes. For a GitLab tracker, run the canonical [read-only binding validation](../../orchestrate/references/gitlab-binding.md#configuration), including
identity, account, scope and role validation, resolve capabilities and read the
tracker Done inputs below. Propose missing values through additive setup;
report missing labels or unavailable capabilities without creating labels.
For a GitLab code host, apply the credential checks above, then read `GET projects/:id` (or the path when the ID
is not yet known), the default and base branches
(`GET projects/:id/repository/branches/<branch>`), merge settings,
`GET projects/:id/protected_branches`, `GET version` and, unless it reports
Community Edition, `GET projects/:id/approval_rules` and
`GET projects/:id/approvals`. Propose `Repository`, `Project ID`,
`Credential`, branches and `Merge Policy` values from those reads under the
board controller’s additive setup procedure.
If bounded access retries end during setup, report `configuration-blocked`.
Finish with the applicable validation or proposed-edit result.
