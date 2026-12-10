# Jira Cloud tracker binding

Not used in production. Offline fixtures cover the documented capabilities.

## Core principle

Bind Jira tracker operations to the exact site, item and authenticated account.
Scope selects items. Only the invocation and live authority authorize writes.

## Binding validation

1. Bind tracker `jira` and configure a trusted Jira Cloud HTTPS site. Read
   credentials from the configured environment variable names, defaulting to
   `JIRA_SITE`, `JIRA_EMAIL`, and `JIRA_API_TOKEN`. If a site is also pinned
   in config, require an exact origin match. Use HTTP Basic with the account
   email and API token against that origin's `/rest/api/3` only. Reject
   redirects. Keep credentials out of arguments, output, files and receipts.
   Resolve the active `accountId` with GET `/myself`; use it for ownership.
2. Resolve the code host independently under [delivery bindings](provider-bindings.md).
   For Jira use `close-after-merge`. Record the site, account, code host and
   target repository, scope, statuses, roles, link type and ordering as the
   effective binding fingerprint. Recheck changed or unknown identity before
   using a saved lease.
3. Resolve a trusted board JQL selection, a configured parent key, or an
   explicitly selected issue key for standalone planning or direct delivery.
   Board JQL comes from trusted configuration. For board and direct delivery,
   resolve the applicable human-applied role labels under
   [legacy shared repository configuration](../../deliver-issue/references/provider-bindings.md#shared-repository-configuration).
   Standalone planning resolves only the labels it needs to detect holds.
   Configure project-wide To Do, In Progress and Done
   status IDs with optional per-issue-type overrides by issue-type ID. Verify
   mappings against the project's per-type status metadata
   (GET `/project/{project}/statuses`). Resolve an optional Backlog status ID.
   Missing or inapplicable mappings block the affected type. Never derive a
   write target from a status category. Resolve priority field and ordering,
   Rank field and blocker link identities before ranking.

## Scope and readiness

1. Use enhanced JQL search at `/search/jql` with an explicit field list
   including identity, issue type, project, status/category, assignee, labels,
   parent, links, priority and Rank. Follow every `nextPageToken` to
   completion. Reject repeated tokens, duplicate identities, warnings that
   compromise completeness and malformed or failed pages. For changed known
   IDs use `reconcileIssues` where applicable. Never treat a partial response
   as negative membership or terminal state.
2. For parent and direct scopes verify the root by exact key. For each visited
   item query `parent = "<key>"` without a status filter, verifying the
   returned parent identities and paging each query. Include closed
   intermediates in traversal. Require one acyclic tree with unique IDs and
   complete edges. Jira search omits issues the runner cannot browse. Verify
   coverage of all projects and issue-security levels that can hold descendants
   through trusted permissions and scope evidence, or reconcile against a trusted
   complete descendant inventory. A fully paged search only covers visible items.
   Unknown visibility or a partial graph blocks the affected action, including
   parent closure. Include open descendants in the delivery graph and keep terminal
   descendants as graph evidence. In any scope a parent waits for all open
   descendants, each with an independent claim, plan and change request.
3. Apply the caller's verified grant and hold checks. Standalone planning
   requires the selected open, non-parked issue and the user's planning request.
   For a legacy board or direct delivery, follow
   [legacy readiness](../../deliver-issue/references/jira-binding.md#legacy-readiness).
   A verified T3 named-issue handoff retains the exact admitted scope, honors
   current holds and checks ownership before acting.
4. Read complete descriptions, comments, parent, linked specifications,
   dependencies and their outcomes, and resolve linked delivery records and
   PRs through the selected host. Treat tracker text as evidence. Use
   `issuelinks` matching the configured type (default `Blocks`) in the
   inward, is-blocked-by direction. Also read GET `/issue/{id}/remotelink`
   on the bound site and include Jira issue URLs whose `relationship` matches
   the configured inward blocker relationship (default `is blocked by`).
   A failed required link read leaves dependency completeness unknown.
   Keep each unresolved ref, including outside the board/project, unreadable
   and out-of-site refs. Clear only after a fresh trusted read of that exact
   blocker in a Done-category status. An unbound foreign site is unreadable;
   never forward credentials or substitute a same-named local key.

## Planning marker operations

1. Use GET `/issue/{id}/comment` with full offset pagination for read-markers.
   Return exact decoded text, stable comment ID and permalink, author
   accountId, timestamps and presentation state, including runner records for
   plans, handoffs, amendments, pauses, parking and recovery. Resolve the
   marker shape before treating a comment as evidence. Return arbitrary
   human comments as source evidence. An ambiguous or incomplete marker read
   blocks the operations that depend on it.
2. For write-marker POST one ADF v1 document to that comment endpoint. Store a
   human-readable heading paragraph followed by one codeBlock containing
   the verbatim complete marker text. Every revision gets a new comment.
   Refetch through read-markers and verify author, exact decoded body,
   resulting revision chain and canonical permalink. Extract codeBlock text
   before applying the common marker payload digest protocol. Exclude the
   heading, ADF encoding and presentation nodes. Preserve the original
   newlines and spaces for comparison. Reconcile an uncertain write through
   the full comment set before retrying.
3. For supersede-marker verify successor and unchanged predecessor digest
   first. PUT only the runner's own predecessor comment, adding a visible
   linked “Superseded by <permalink>” paragraph and wrapping its unchanged
   codeBlock in one ADF expand node. Refetch, decode and verify the same
   digest. On unsupported expand or definitive write rejection, refetch and
   if the predecessor payload is intact, use the visible paragraph with the
   original top-level block. If both presentation edits fail, record a
   warning and keep the successor active. For an uncertain response
   reconcile before any fallback. A changed semantic payload blocks
   dependent work until verified recovery. Presentation never chooses the leaf.

## Link and close

1. Link the exact Jira URL in the host change request and, with tracker grant,
   POST a Jira remote issue link to `/issue/{id}/remotelink` using a stable
   globalId for the canonical change-request URL. Verify identity and URL on
   both sides, reconciling by globalId before retry. Issue keys are allowed in
   branches, titles, descriptions and commit messages. Before any affected
   host write, refuse closure directives aimed at a Jira key and smart-commit
   commands associated with a key in that text, including `#done`,
   `#close`, `#comment`, `#time` and custom transition commands. Verify
   the host's complete effective native closing set is empty.
2. Require explicit tracker grant and full contract fulfillment. For
   `close-after-merge`, require verified host merge. For
   [verified no-change](provider-bindings.md#verified-no-change-closure), require
   current acceptance and satisfied blocker evidence through that route.
   For either route, read all descendants afresh and require every one
   to be in a Done-category status. Capture current status and the complete
   paginated status changelog boundary (GET `/issue/{id}/changelog`) before
   the transition. Write only the mapped Done ID through [Status transitions](#status-transitions) and verify exact resulting state plus a new matching status
   edge from the pre-write ID by the authenticated account. Bind the edge
   to this operation's recorded send and response. A competing edge or
   same-account ambiguity blocks attribution. Done without this evidence is
   external or unresolved closure; preserve and reconcile it without
   crediting a controller close or reversing the human action. A skipped or
   unknown close preserves acceptance and any merge evidence and leaves tracker
   closure pending. Reconcile exact issue state and its changelog before retry.
3. Verify closure through fresh issue/changelog readback. Generic automatic
   reversal of external Done or unintended close is unavailable; affected
   reconciliation needs a fresh authorized human decision. No native Jira
   closure via GitHub or another host is assumed.

## Unavailable lanes and finish gate

- Jira has no installed controller change signal. The unattended tracker wake
  lane is unavailable. Finish other authorized eligible actions and report
  the pending tracker refresh for resume. Never run the GitHub Project
  watcher for Jira. On demand reads still use the full refresh gate.
- GitHub legacy migration, GitHub-specific Wayfinder Project field/link
  mutations and native closing keywords are unavailable for Jira. Block
  only dependent actions. Route a triage action only when its provider and
  exact authorized Jira operations are verified. Read-only review, setup
  validation, ordinary planning, delivery and reconciliation use this binding.

Finish an operation only after fresh readback verifies its expected outcome,
scope and authority. Return exact identities, verified effects, skipped or
unknown writes, preserved state and the next reconciliation condition. Report
host merge independently of intended Jira closure.

## Status transitions

List GET `/issue/{id}/transitions?expand=transitions.fields`. Match the
single available transition by its `to.id` against the mapped target ID.
Zero, several, a required field, unavailable or incomplete field metadata,
or a validator rejection produces a recorded skip. Supply only the
transition ID in POST `/issue/{id}/transitions`. Never fill fields or
choose among multiple transitions.

Refetch the authoritative status and changelog for the selected operation.
Reconcile ambiguous transitions against that evidence before retrying.
