# Tracker Mode

## Resolve the tracker binding

Resolve the tracker independently of the code host, using the controller's
verified binding on a handoff or
[shared repository configuration](../../orchestrate/references/provider-bindings.md#shared-repository-configuration)
otherwise (falling back to checkout origin for GitHub only when it identifies
the established tracker). Reject ambiguous tracker identities or PRs/MRs.

- GitHub: [planning marker operations](../../orchestrate/references/github-delivery.md#planning-marker-operations)
- Jira Cloud: [scope and readiness](../../orchestrate/references/jira-binding.md#scope-and-readiness)
  and [planning marker operations](../../orchestrate/references/jira-binding.md#planning-marker-operations)
- GitLab: [scope and readiness](../../orchestrate/references/gitlab-binding.md#scope-and-readiness)
  and [planning marker operations](../../orchestrate/references/gitlab-binding.md#planning-marker-operations)

Follow the [shared workflow](workflow.md) with the
[tracker header](plan-templates.md#tracker-plan-marker) and
[shared body](plan-templates.md#full-plan-body).

## Authority and readiness

1. Resolve the item's stable identity, publisher account, and readiness gate
   through the trusted binding (block if missing or unknown):
   - **Standalone planning:** the user's request supplies authority without an
     agent-work label; honor holds and return controller-owned items unless
     handed off.
   - **Board-owned planning:** require the current agent-work role under the
     binding's rule ([board label check](../../orchestrate/references/workflow/board.md#verify-label-authority)
     on GitHub; human-applied role on Jira/GitLab) and honor stops.
   - **Controller/task-lead handoff:** verify the live grant and match the
     planning worktree `HEAD` to the target branch and SHA.
2. Enforce readiness before drafting (return all failures together): open,
   authorized, unheld issue; all blockers delivered and verified in the
   baseline (not inferred from closed status); no competing open implementation
   PR (except one retained by a verified replan request or `lead-task`
   fast-path escalation); explicit, verifiable acceptance criteria.

## Build the source packet

Read live issue body, comments, linked specs/parents, blockers (plus delivered
outcomes), and linked/closing PRs. Stakeholder decisions must live in the
issue, spec, or ADR—block on unresolved conflicts rather than switching to
conversation mode.

Use `read-markers` for full plan history (including hidden records). Markers
are `<!-- to-plan:implementation-plan:v1 -->` (revision 1) and
`<!-- to-plan:implementation-plan:v2 -->` (`Revision`, `Supersedes`,
`Replan report`).

- Require one publisher-authored linear chain with contiguous revisions,
  verified digests, and one active leaf chosen by revision/predecessor edges
  (visible superseded predecessors are valid; visibility never chooses the
  leaf). Block on forks, gaps, foreign markers, digest mismatches, or a hidden
  active leaf.
- A runner-authored `Fast path` revision from `lead-task` is a valid
  predecessor; supersede it with a full revision. Autonomous replans require an
  authenticated `<!-- run-github-project:replan-request:v1 -->` report naming
  the exact retained PR and prior plan.
- Treat unmarked plans in comments as context only; block if they conflict with
  or could be mistaken for the active plan.

## Publish and verify

Plan markers are the only tracker writes this skill makes; leave issue bodies,
labels, assignments, and board status untouched.

### Payload digest

Compute and verify marker digests with
[`payload_digest.py`](../scripts/payload_digest.py) on the binding's exact
decoded `body` (never rendered HTML):

```sh
python3 "$skill_dir/scripts/payload_digest.py" body.md
jq -j '.body' readback.json | python3 "$skill_dir/scripts/payload_digest.py"
```

Pass `--legacy "$stored_digest"` to verify a pre-rule stored digest (require
`legacy_accepted: true`; normalize new records to the script's canonical
digest). Stop on nonzero exit.

For example, the body
`<!-- to-plan:implementation-plan:v2 -->\r\n\r\n**Revision:** 1\r\n\r\n## Implementation plan\r\n\r\nStep one.\r\n`
has the payload `## Implementation plan\n\nStep one.` and the digest
`bcce4e2c20ff2a6fa053e9560880d1491c6458c51ed25e4ad6aa0b847d6c4da7`.

### Refresh and write

Immediately before publishing, refresh issue state, blockers, PRs, readiness,
`HEAD`, dirty-tree overlaps, and markers. Retain baseline evidence only while
`HEAD` matches (otherwise recheck affected delta before updating the SHA).
Renew approval only for material changes to outcome, coverage, architecture, or
authority.

If the active leaf already matches payload and baseline, return **No-op** and
delete the matching local draft. Otherwise:

1. Call `write-marker` with a v2 record (revision 1 / `Supersedes: none`, or
   active revision + 1 and its permalink). Never edit an active payload in
   place.
2. Call `read-markers` to verify author, exact body, digest, revision edges,
   and unique active leaf. On timeout, reconcile by revision and digest before
   retrying.
3. Call `supersede-marker` for best-effort predecessor presentation (verify
   predecessor payload/digest stayed unchanged). On unsupported or failed
   presentation, report the warning and keep the verified successor active.
4. Delete only the exact local draft once the active leaf is verified; preserve
   the draft on any failure.
