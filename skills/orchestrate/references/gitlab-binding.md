# GitLab binding

Not used in production. Offline fixtures cover the documented capabilities.

## Configuration

Select tracker and code host independently ([provider bindings](provider-bindings.md)).
Pin `Host`, `Repository` (`group/subgroup/project`), numeric `Project ID`,
`Credential` (`glab:<host>` or `env:<VARIABLE>`), `Default branch` / `Base branch`,
and `Merge Policy` (`Method`: `merge`/`rebase_merge`/`ff`, `Squash` matching
`squash_option`, `Issue closure`, pipelines/discussions/trains/approvals). For
GitLab tracker, also pin `Scope` (`label`/`milestone` name + ID) and `Claim`
label (name + ID). Same Project ID under a new path = `configuration-blocked`;
path/ID resolving to a different project = `stop-preserve`.

**Transport & credentials:** run all gating reads and writes via
`glab api --hostname <Host> --paginate` under `projects/<Project ID>/…`.
Refuse to start if `GITLAB_TOKEN`, `GITLAB_ACCESS_TOKEN`, or `OAUTH_TOKEN` is
set in the environment unless it is the exact configured `env:<VARIABLE>`
(passed only to the `glab` child as `GITLAB_TOKEN`). Verify `GET user` before
writes; never log or store credential values.

## Tracker operations

### Scope and readiness

1. Verify project via `GET projects/:id` and `GET projects/<encoded path>`,
   plus paginated labels (`include_ancestor_groups=true`) or milestones
   (`include_ancestors=true`).
2. Page `GET projects/:id/issues?scope=all&state=all&issue_type=issue` and read
   exact issues via `GET projects/:id/issues/:issue_iid` (IID is project-local).
3. **Dependencies:** directional `is_blocked_by` links
   (`GET projects/:id/issues/:issue_iid/links`) require Premium/Ultimate and
   independent visibility proof covering cross-project/confidential targets;
   unsupported tier or unproven visibility marks dependency completeness
   unknown and blocks dependency-gated lanes. This REST binding cannot prove
   complete work-item hierarchies without a trusted inventory.
4. **Readiness, claim & stop:** standalone `to-plan` needs an open issue +
   verified dependencies (no agent-work label); board work requires the
   human-applied agent-work role. Claim via `PUT projects/:id/issues/:issue_iid`
   (`add_labels: <claim>`, `assignee_ids: [<runner ID>]`) and read back. Loss
   of claim or required agent-work label = `stop-preserve` (never recreate/
   re-add). Release only on authorized disposition (`remove_labels`, and clear
   `assignee_ids: []` only after verifying the runner is still the sole
   assignee so a human reassignment is not cleared).

### Planning marker operations

- **`read-markers`:** paginate `GET projects/:id/issues/:issue_iid/notes`
  (excluding system notes); return exact decoded bodies, note IDs, permalinks
  (`<issue web_url>#note_<id>`), authors, and timestamps.
- **`write-marker`:** `POST` LF-only body (refuse GitLab quick actions) with
  trailing `\n<!-- gitlab-binding:end-marker -->` (reject payloads containing
  it; strip exact footer on readback before hashing); verify via `read-markers`.
- **`supersede-marker`:** GitLab notes have no presentation-only hide; verify
  successor and unchanged predecessor digest, leave predecessor visible, and
  report a presentation warning if requested.

### Link and close

1. Read `related_merge_requests` and `closed_by`; optionally post one plain
   delivery-link note and read back.
2. Use native closure (`Closes #<iid>`) ONLY when tracker and code host share
   the exact GitLab host/project, MR targets the default branch,
   `autoclose_referenced_issues` is true, and all closure gates hold; otherwise
   use plain links and `close-after-merge` (never translate a GitLab IID to
   another host's issue number).
3. Verify native closure via `resource_state_events`. Under controller
   `close-after-merge` or [verified no-change](provider-bindings.md#verified-no-change-closure),
   capture pre-write state events, `PUT projects/:id/issues/:issue_iid` with
   `state_event: close`, and verify `closed` + attributable event (reopen
   unintended closes only with explicit grant via `state_event: reopen`).

## Code-host operations

`:id` = Project ID; `:iid` = MR IID. MRs come from project branches only (no
forks; no auto-merge).

1. **Identity & target:** verify `GET projects/:id`, encoded path, checkout
   origin, and `GET projects/:id/repository/branches/<base>` tip SHA.
2. **Find/open/update MR:** check `GET projects/:id/merge_requests?source_branch=<branch>&target_branch=<base>&state=all`;
   create with `POST` (`Draft: ` prefix, never `auto_merge`) or `PUT` changed
   fields while preserving human edits.
3. **Exact head & base:** `GET projects/:id/merge_requests/:iid` — verify
   project IDs, IID, target branch, `sha`, `diff_refs.base_sha`, `draft`,
   `has_conflicts`, `detailed_merge_status`, and `head_pipeline`.
4. **Checks:** paginate `GET projects/:id/merge_requests/:iid/pipelines`
   (matching head `sha` on source/MR head ref or `refs/merge-requests/<iid>/merge`
   matching `head_pipeline`) and `GET projects/:id/pipelines/:pipeline_id/jobs`.
   Pass only on a successful newest pipeline with no blocking jobs (unrun manual
   jobs: `allow_failure: true` passes unless repo-required; `false` or blocked/
   manual pipelines stay pending).
5. **Discussions, approvals & readiness:** paginate `/discussions` and read
   `/approvals` (`unavailable` on Community Edition, detected via `GET version`
   `enterprise: false`—never infer from 403/404). Reply via
   `POST .../discussions/:discussion_id/notes` and resolve via
   `PUT .../discussions/:discussion_id` (`resolved=true`) only after reply and
   push succeed. Toggle draft via `Draft: ` prefix under
   [PR review timing](../../shepherd/references/pr-review-timing.md).
6. **Closing references:** paginate `GET projects/:id/merge_requests/:iid/closes_issues`
   after create/edit and before merge; independently verify completeness
   (including cross-project/confidential/manual links) against the exact
   intended native set (or empty for controller closure).
7. **Merge & readback:** refresh operations 3–6 and
   [fingerprint](#live-merge-policy-fingerprint); require `mergeable`,
   `draft: false`, `has_conflicts: false`, and `sha == expected head` (poll
   transient `checking`/`preparing`). If merge trains are disabled, `PUT .../merge`
   with `sha` and `squash`; if enabled, `POST projects/:id/merge_trains/merge_requests/:iid`
   with `sha=<expected head>` (no `auto_merge`; requalify on SHA mismatch;
   202 = stop/reconcile; pending while on train). Verify `state: merged`,
   merged head SHA equals expected head, and `merge_commit_sha`/`squash_commit_sha`
   (or head SHA for `ff`) reachable from refreshed base.

## Live Merge-Policy Fingerprint

Hash (`sha256`, canonical sorted JSON) base branch, configured/live merge
method and squash option, project pipeline/discussion/train flags, protected-
branch rules, approval rules (or `unavailable` on CE), and the selected
tracker's Done policy (`autoclose_referenced_issues` + any Done workflow).
Drift triggers `stop-preserve`.

## Reconciliation

Apply [GitHub remote reconciliation](github-delivery.md#remote-reconciliation)
to all GitLab reads/writes, reconciling ambiguous mutations from resulting MR,
note, discussion, label, assignee, or state-event state before retrying.
