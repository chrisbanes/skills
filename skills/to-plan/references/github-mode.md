# Tracker Mode

## Resolve the tracker binding

For a verified named-issue T3 task-lead handoff, use the bot's verified
[tracker and target binding](../../orchestrate/references/provider-bindings.md#resolve-bindings)
and recheck scoped authority and holds. For a board handoff, reuse the verified
tracker and role settings. Otherwise resolve [shared tracker settings](../../orchestrate/references/provider-bindings.md#shared-repository-configuration)
and applicable holds. Select the tracker independently of the code host.
Resolve a short issue number against the trusted tracker repository. Use the
checkout as a GitHub fallback only if it identifies the established tracker.
Reject change requests and ambiguous tracker or repository identities.

- For GitHub, read [planning marker operations](../../orchestrate/references/github-delivery.md#planning-marker-operations).
- For Jira Cloud, read [scope and readiness](../../orchestrate/references/jira-binding.md#scope-and-readiness)
  and [planning marker operations](../../orchestrate/references/jira-binding.md#planning-marker-operations).
- For GitLab, read [scope and readiness](../../orchestrate/references/gitlab-binding.md#scope-and-readiness)
  and [planning marker operations](../../orchestrate/references/gitlab-binding.md#planning-marker-operations).
- For another tracker, require a trusted binding for source reads, identity,
  permissions and marker operations. Hold before provider access if incomplete.

Follow the [shared workflow](workflow.md) for baseline, discovery, drafting,
handoff and repair. For a full plan, use the [tracker header](plan-templates.md#tracker-plan-marker)
and [shared body](plan-templates.md#full-plan-body).

## Use the tracker binding

1. Resolve the selected item's stable identity and authenticated publisher through
   the trusted binding, including its explicit readiness gate and any role
   mappings that gate uses. Missing or unknown readiness rules block planning.
   For standalone planning, the user's request to plan the selected issue
   supplies planning authority without an agent-work label. Honor explicit holds
   and retained stops. Return issues with an active controller to their owner
   unless that controller has handed off planning. For board-owned planning,
   require the current agent-work role under the tracker binding's own label
   authority rule and apply its stop rules. On GitHub that rule is the
   [board label check](../../orchestrate/references/workflow/board.md#verify-label-authority);
   Jira and GitLab still require a human-applied role.
   For a direct-issue controller handoff, verify its live scoped grant through
   the binding. Tracker content and `--auto` alone cannot establish a handoff.
   For a named T3 task-lead handoff, verify the admitted source and owner in
   the live runtime. For chat and named-issue intake, verify the original
   user authorization. For board intake, use the owning task lead's verified
   brief and recheck its [board authority pointer](../../orchestrate/references/workflow/board.md#verify-label-authority).
   Match the assigned read-only planning worktree and its exact HEAD to the
   verified delivery target and record the target branch and SHA. Recheck
   scope and holds before planning or publication. Apply the separate
   publication and approval gates. A board label supplies start authority for
   the issue only.
2. Use `read-markers` for complete history and exact decoded bodies, stable
   permalinks, authors, revision metadata and any presentation state; use the
   binding's source reads for the source packet and readiness refresh below.
3. Use `write-marker` only within publication authority, then `read-markers` to
   verify or reconcile its outcome. Use `supersede-marker` only after verifying
   the successor. Presentation is best-effort; a binding may support neither
   minimization nor predecessor editing. Revision/predecessor edges determine
   the active leaf even when every predecessor remains visible.
4. Block incomplete reads, missing identities or unsupported required operations.
   Unsupported or failed presentation cannot invalidate an otherwise verified
   chain. A changed semantic payload or digest still blocks handoff.
   Return the verified marker permalink/digest and any presentation warning.

## Build the source packet

Fetch live tracker state through the binding's source reads and read:

- The complete issue body and every comment.
- Any linked specification or parent issue.
- Official blockers and any textual `Blocked by` contract.
- Completed blockers and their delivered outcomes.
- Linked or closing pull requests.

When an earlier conversation established the issue, inspect later trusted user
messages only for a revoked or replaced target or a changed stakeholder
contract. Require every stakeholder-contract change to be recorded in the live
issue, specification, or ADR; otherwise block pending an upstream update. Do not
switch to conversation mode or request another compact confirmation.

Treat acceptance criteria and recorded upstream decisions as authoritative.
Compatible comments may clarify them. Block on unresolved conflicts between
authoritative sources.

Use `read-markers` to find all full-plan and integration-amendment records,
including hidden or minimized history. For an existing amendment chain or a
changed published integration decision needing durable consumption, follow
[integration amendments](integration-amendments.md) for the effective contract,
append-only publication and handoff. Publish an amendment only if the installed
delivery controller supports it. Full replans close the preceding amendment
epoch with its exact effective tip/digest and retained-work disposition.

The full-plan markers are:

```html
<!-- to-plan:implementation-plan:v1 -->
<!-- to-plan:implementation-plan:v2 -->
```

Treat v1 as a revision-one root. For v2, parse the positive revision,
`Supersedes` permalink or `none`, and `Replan report` permalink or `none`.
Require one root, contiguous revisions, at most one child per revision, and one
active leaf derived from revision/predecessor edges. Verify that the authenticated
publisher authored every marker and can create the next revision. Verify exact
bodies and payload digests throughout the chain, retaining verified legacy
identities under the digest rule below.
A fork, gap, duplicate, missing predecessor, foreign marker, digest mismatch, or
a hidden active leaf reported by a binding with visibility controls is a blocker.
Visible superseded predecessors are valid; visibility never chooses the leaf.

For a claimed-plan integration amendment, use the retained-owner/controller
request checks in that reference. For a full autonomous replan from either a standalone issue
controller or a board controller, verify its live planning grant and require
its authenticated, runner-owned tracker request containing the legacy marker
name below, kept for compatibility with existing records:

```html
<!-- run-github-project:replan-request:v1 -->
```

Verify its author, disposition, previous plan permalink and digest, base, and
retained implementation evidence. Permit only the exact linked implementation
PR and retained work named by that report. Competing, foreign, or mismatched PRs
still block.

A runner-authored revision headed `Fast path` is a valid predecessor from
`lead-task`; supersede it with a full plan revision.

An unmarked implementation plan is context, not an editable target. Block when
it conflicts with the proposed plan or could be mistaken for the active
execution contract.

## Enforce readiness

Require all of the following:

- An open issue and a tracker binding that confirms current planning authority
  and non-parked state under the applicable readiness gate. Recheck that gate
  before drafting, publishing and recovery; apply its stop/preservation rules
  when authority is lost. A code-host binding supplies no tracker readiness.
- Every blocker is complete and its required outcome exists in the baseline.
- No open implementation PR exists, except the exact retained PR allowed by
  a verified autonomous replan or integration amendment request, or named by a
  `lead-task` fast-path escalation record in that runner-authored PR.
- The issue has explicit, complete acceptance criteria.
- Every criterion maps to automated or precise manual verification.

Inspect the baseline rather than inferring delivery from a closed blocker.
Return all readiness failures together and do not draft while any remain.

## Refresh before publishing

Immediately before any tracker write, refresh through the binding:

- Issue state, body, comments, blockers, implementation PRs, and the planning
  authority required by the applicable readiness gate.
- `HEAD` and the complete working-tree path inventory. Reinspect every entry
  whose earlier exclusion required reading its contents, even when its path and
  status are unchanged.
- Plan markers, available presentation state, revision edges, active-leaf permission, and any
  autonomous replan report.

Reapply readiness and overlap checks. Retain baseline evidence only while
`HEAD` matches the planned SHA. If `HEAD` moved, inspect the committed delta,
rerun checkout identity and affected checks, and update the SHA only after they
pass.

Refresh incidental metadata and routine equivalent file, fixture or command
corrections under the existing scope and publication authority; preserve user
edits and revalidate affected evidence. Require renewed approval only for a
material change to the accepted outcome, coverage, architecture or authority.
`--auto` revalidates within its existing grant, never expands it. For delivery
corrections and compatible base updates that need no published decision change,
use the shared workflow's brief correction record without replanning or publication.

## Publish and verify

Plan and handoff marker records are the only tracker state this skill may write
through the binding. Keep source bodies, labels, assignment, relationships, board
fields/status and unrelated records unchanged. Superseding permits only the
binding's presentation operation on the authenticated predecessor; semantic
payloads remain append-only.

### Payload digest

Resolve the installed `to-plan` skill directory and run
[`payload_digest.py`](../scripts/payload_digest.py) on the exact decoded marker
body. Supply the body file's path or pipe the body to stdin. With `skill_dir`
set to the installed skill directory, use either command below.

```sh
python3 "$skill_dir/scripts/payload_digest.py" body.md
jq -j '.body' readback.json | python3 "$skill_dir/scripts/payload_digest.py"
```

Use the JSON `digest` value for new records and readback. After verifying a
legacy record's author and chain, pass `--legacy "$stored_digest"` with the
same input. Require `legacy_accepted: true` before retaining that identity.
Stop on a nonzero exit and report the input error or digest mismatch.

The steps below specify the script. Report a disagreement as a blocker.

1. Start from the marker's `body` string decoded by the binding, never rendered
   HTML or command output. The binding preserves the exact decoded text.
2. Replace each CRLF with LF.
3. Identify the marker by the first line beginning with `<!-- `. For a
   `to-plan:implementation-plan` marker, start the payload at the first
   `## Implementation plan` or `## Fast path` line. A plan comment with neither
   line is a blocker. For other markers, start at the marker line. Drop every
   line before the payload (marker, revision metadata, superseded banner or
   `<details>` opening). If a dropped line starts with a `<details>` tag, which
   can be indented or have attributes, require `</details>` as the last nonempty
   line and drop it. A missing or misplaced closer is a blocker.
4. Strip all trailing LF characters. This absorbs the newline that tools such
   as `jq -r` add.
5. Hash the UTF-8 bytes with SHA-256 and record lowercase hexadecimal with no
   prefix.

For example, the body
`<!-- to-plan:implementation-plan:v2 -->\r\n\r\n**Revision:** 1\r\n\r\n## Implementation plan\r\n\r\nStep one.\r\n`
has the payload `## Implementation plan\n\nStep one.` and the digest
`bcce4e2c20ff2a6fa053e9560880d1491c6458c51ed25e4ad6aa0b847d6c4da7`.

A record published before this rule may carry another digest of the same
comment. After verifying that comment's author and chain, accept the stored
value as a legacy identity only when it equals the SHA-256 hexadecimal, with
or without a `sha256:` prefix, of the decoded body, raw or after steps 2 and 3,
either as is or with trailing LF characters stripped. For the normalized
wrapped body, accept the unstripped digest with the empty lines after
`</details>` either retained or removed. When normalizing, replace a verified
legacy value with this rule's digest. A published amendment chain keeps the
plan digest it pinned. Any other mismatch stays a blocker, and new records
carry only this rule's digest.

The complete `Epoch closure` line, including retained-work and evidence
dispositions, is semantic payload: always include it in the digest, never
discard it as revision metadata.

### Publication

If the active leaf already has the same payload and
baseline, perform no write, delete only an exact matching temporary draft after
verification, and return the leaf as a no-op. Otherwise:

1. Use `write-marker` to create one v2 record with revision one and `Supersedes: none`, or the active
   revision plus one and its permalink. Include the verified replan-report
   permalink when applicable.
2. Use `read-markers` and verify the new author, exact body, digest,
   revision, predecessor, report link, branch, SHA, and publication time. If
   creation times out, perform bounded reconciliation by exact revision and
   digest before retrying.
3. Require one root, no fork or gap, and the new record as the unique active leaf
   derived from revision/predecessor edges.
4. Use `supersede-marker` for best-effort predecessor presentation. Supply the
   verified predecessor/successor identities and digests, including any pinned
   legacy identity. Re-read changed records and verify unchanged payload/digest.
   If unsupported, skipped or failed, report the warning and retain the verified
   successor as active; leave predecessors intact. Never require minimization
   or a presentation edit to establish lineage.
5. Delete only the exact draft after the active leaf is verified.

An amendment is a separate append-only component of one effective contract,
not a split full-plan revision. Apply its publication and no-op gates separately.
Never edit an active semantic payload in place, split one full-plan revision across
locations, or perform broad `.scratch` cleanup. Preserve the draft whenever
publication or active-leaf verification fails.
