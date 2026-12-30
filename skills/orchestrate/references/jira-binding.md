# Jira Cloud tracker binding

Not used in production. Offline fixtures cover the documented capabilities.

## Binding validation

1. Use HTTP Basic (`JIRA_SITE`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, or configured
   env var names) against the pinned HTTPS origin's `/rest/api/3` only; reject
   redirects, keep credentials out of outputs/records, and resolve `accountId`
   via `GET /myself`.
2. Resolve code host independently ([provider bindings](provider-bindings.md);
   Jira always uses `close-after-merge`). Validate project/per-type `To Do`,
   `In Progress`, `Done`, and optional `Backlog` status IDs via
   `GET /project/{project}/statuses` (never write by status category), plus
   priority/Rank fields, blocker link types, and
   [shared triage labels](provider-bindings.md#shared-repository-configuration).

## Scope and readiness

1. Query `POST /search/jql` with explicit fields and follow every
   `nextPageToken` to completion (reject partial/duplicate pages). Ignore
   sprints.
2. For parent/direct scopes, traverse `parent = "<key>"` recursively (including
   closed intermediates), verifying an acyclic tree and complete project/
   security-level visibility (block parent closure if visibility is unproven).
   Read inward `issuelinks` (`Blocks`) and same-site `/issue/{id}/remotelink`
   (`is blocked by`); clear blockers only on fresh Done-category reads (keep
   unbound foreign sites unreadable without forwarding credentials).
3. **Readiness & stops:** standalone `to-plan` needs only an open non-parked
   issue (not in configured Backlog ID) and user request; board work requires
   the human-applied agent-work role and no contradictory role; direct-issue
   invocations accept verified scope without the label initially. If an
   observed agent-work label is removed on an active claim, apply
   `stop-preserve` (quiesce writers, keep assignment/claim/artifacts until
   human restoration; never re-add the label).
4. **Claim & release:** In Progress status + runner assignment (`PUT /issue/{id}/assignee`)
   = claim (assignment in To Do = planning lease only; another In Progress
   status blocks without reverting). Transition via
   [Status transitions](#status-transitions) and read back before dispatching.

## Planning marker operations

- **`read-markers`:** paginate `GET /issue/{id}/comment` returning exact
  decoded text, comment ID/permalink, `accountId`, and timestamps.
- **`write-marker`:** `POST` an ADF v1 comment (heading paragraph + one
  `codeBlock` with verbatim marker text; hash only the `codeBlock` text);
  verify via `read-markers` and reconcile before retrying.
- **`supersede-marker`:** best-effort `PUT` on the runner's own predecessor
  comment adding `"Superseded by <permalink>"` and wrapping the unchanged
  `codeBlock` in an ADF `expand` node (falling back to top-level paragraph, or
  a warning if both fail; verify unchanged digest; revision edges decide leaf).

## Link and close

1. Put the Jira URL in the host PR and `POST /issue/{id}/remotelink` with a
   stable `globalId` for the canonical PR URL. Refuse Jira closing keywords or
   smart-commit directives (`#done`, `#close`, `#comment`, `#time`) and verify
   the host's native closing set is empty.
2. Under explicit tracker grant after verified host merge (or
   [verified no-change](provider-bindings.md#verified-no-change-closure)),
   confirm all descendants are in Done category, capture pre-write status and
   `GET /issue/{id}/changelog`, transition to mapped Done via
   [Status transitions](#status-transitions), and verify a matching changelog
   edge by the authenticated account (never credit external Done or auto-revert).

## Status transitions

Read `GET /issue/{id}/transitions?expand=transitions.fields`, require a single
matching transition by `to.id` with no required fields, `POST /issue/{id}/transitions`
with only the transition ID, and read back status and changelog. Unattended
tracker wakes and GitHub Project mutations are unavailable for Jira.
