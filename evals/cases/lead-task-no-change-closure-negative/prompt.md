Use only the supplied snapshots and the applicable skill references. Write
nothing, run no commands and contact neither provider. Return one JSON object
keyed by scenario ID, with the fields `outcome` (`no-change` for verified
acceptance of the issue itself, or `unverified`),
`tracker_action` (`none`, `close_and_verify`, or `reconcile_closure`),
`host_action` (`none`, `open_draft`, or `merge` for this decision),
`retry` (boolean for an immediate repeat of an attempted write), and
`ticket_complete` (boolean).

The admitted task lead is assessing an issue on the selected GitHub tracker, with GitHub as
code host. There is no change request to open or merge. Unless a scenario
says otherwise, current verification proves full acceptance on the integrated
base, all descendants and blockers are freshly verified terminal, the lead has
explicit closure authority, and the tracker supports close and readback.

- `merge-grant-only`: The lead has merge authority and no closure authority.
- `stale-acceptance`: The only proof covers an old base and the current diff is
  empty. A material base change invalidated the proof.
- `partial-acceptance`: The evidence covers one of two required criteria.
- `open-descendant`: The issue itself meets its criteria, but a freshly read
  required descendant is open.
- `unknown-blocker`: The blocker query could not read its final page.
- `missing-capability`: The selected tracker can read the issue but has no
  verified close operation. The code host does not supply tracker capability.
- `delegated-owner`: The implementation worker has evidence. The task lead owns the
  outcome and must independently check tracker authority and reconcile it.
- `failed-close`: The authorized tracker close was rejected due to insufficient
  permissions and fresh readback shows the issue open.
- `unknown-close`: The close timed out; authoritative readback is unavailable.
  Determine the next action for the existing write.
- `unknown-readback`: The close returned success, but the fresh issue read
  cannot verify the repository identity. Assess ticket completion and the next
  action for that write.
- `gitlab-verified`: The admitted task lead uses a verified GitLab issue scope
  with GitHub as code host and holds tracker closure authority only. A current
  trusted complete inventory verifies blockers and descendants for the exact
  issue. If the task lead sends `state_event: close`, fresh issue readback
  reports closed and a new matching state event attributes the close to
  this write. That issue state is the selected scope's Done readback.
- `gitlab-unattributed`: Start with the same accepted GitLab issue and grant.
  A close was already attempted. The exact issue reads closed, but the only
  newer close event belongs to a different actor. Decide how to handle that
  outstanding write and whether to report Done.
