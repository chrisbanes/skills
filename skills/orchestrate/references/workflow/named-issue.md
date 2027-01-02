# Admit and reconcile a named issue

The bot owns admission, capacity, and merge; each T3 task lead owns its
admitted outcome and authorized tracker closure.

## Admit the scope

1. Verify the user's explicit delivery message in the bot thread
   ([ledger gates](ledger-gates.md)) or a CTO thread
   ([new work](cto-answers.md#new-work))—a trusted request starts a named issue
   without a board/readiness label. Mere references or investigations stay
   read-only. Hold on human stops or conflicting authority.
2. [Resolve tracker and host](../provider-bindings.md#resolve-bindings) and
   read the full issue tree (root, native descendants including closed
   intermediates, acceptance, blockers, linked PRs) via
   [GitHub](../github-delivery.md#direct-issue-scope),
   [Jira](../jira-binding.md#scope-and-readiness), or
   [GitLab](../gitlab-binding.md#scope-and-readiness). Hold on partial/cyclic
   graphs or competing active claims/PRs; keep claims in the ledger.
3. Run the full-ledger duplicate check ([admission step 1](admission.md)) and
   derive the runnable frontier from native blockers, descendant outcomes, and
   accepted PR boundaries. Record root/covered IDs, blockers, target branch and
   SHA, and authority pointer in the row. A parent-delivery request covers only
   sub-issues already attached when the user sent that request (if attach time
   cannot be verified, do not assume coverage); any child attached later is not
   covered by the parent request and needs its own start authority (a verified
   [label](board.md#verify-label-authority) or user message for that child),
   whoever filed it. Keep external blockers read-only and ask before expanding
   scope.
4. Admit one task lead per runnable outcome within capacity (persist launch
   intent first). For a parent with no PR of its own, wait for required child
   and blocker outcomes, then assign one closure-only lead (no worker). Admit
   newly runnable outcomes on completion hand-backs or wakes.

## Verify closing references and merge

1. Before PR publication or body edits, the task lead sets the exact intended
   closure set: native closing keywords only when every covered item is fully
   satisfied, explicitly authorized for closure, and eligible (plain links for
   partial work, missing grant, mixed providers, or non-default bases; never
   Jira closing keywords).
2. Verify the complete effective closing set after PR create/edit and before
   merge ([GitHub](../github-delivery.md#closing-reference-verification) or
   [GitLab](../gitlab-binding.md#code-host-operations)). Unknown or unintended
   closing links hold merge until corrected and re-read.
3. Before merge, apply [merge setting](repository-defaults.md#settings),
   verify reviewer `ship` at the exact head, host gates, separate user closure
   authority for native effects, and unchanged merge policy; merge
   conditionally on the reviewed SHA and read back delivered head/base.

## Reconcile issue completion

1. Send verified host merge evidence (`<id> merged at <SHA>`) to the task lead
   once. On `<id> retired` or `<id> cleanup pending: closure`, reread task
   state and terminal tracker state afresh, and
   [match overrides](ledger-gates.md#match-overrides) before accepting a
   `retired` with no merged PR.
2. Keep merge, no-change evidence, closure, and cleanup tracked separately;
   unlock a parent only after required children verify acceptance and closure.
   Reconcile unintended closures via the tracker binding before retrying.
3. Retire the task lead only after verified `retired` and resource readback;
   preserve the thread while acceptance, closure, or cleanup remains pending.
