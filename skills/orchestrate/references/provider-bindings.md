# Tracker and code-host bindings

Resolve tracker and code host independently. Code hosts report merges; trackers
report closure. Binding selection grants no write, merge, or close authority.
Always paginate collection reads, reconcile ambiguous writes from authoritative
state before retrying, and preserve concurrent human edits.

## Resolve bindings

1. Read committed `docs/agents/orchestrate.md` at the verified default branch
   (plus [shared repository configuration](#shared-repository-configuration)
   for standalone planning/direct callers). Resolve tracker identity from a
   canonical issue URL or trusted tracker config (GitHub checkout origin is the
   default tracker when none is configured), and code host from checkout origin
   and trusted facts. Reject ambiguous or conflicting identities.
2. Route operations to [GitHub](github-delivery.md#delivery-operations),
   [Jira Cloud](jira-binding.md) (offline/non-prod), or
   [GitLab tracker](gitlab-binding.md#tracker-operations) /
   [GitLab code host](gitlab-binding.md#code-host-operations) (offline/non-prod).
   Keep credentials scoped to each resolved host and role.
3. Verify the target branch ([GitHub](github-delivery.md#resolve-code-host-target)
   or [GitLab](gitlab-binding.md#code-host-operations)) and exact tip SHA
   before provisioning, separately from the branch used to read bot facts. Pass
   resolved tracker, target, and authority into `to-plan` on planning handoffs.

## Local sources

For a spec without a tracker item, skip tracker lookup and issue creation: use
[`to-plan`](../../to-plan/SKILL.md) in conversation mode, then
[`implement-with-subagents`](../../implement-with-subagents/SKILL.md), and open
one MR from the verified integration branch when authorized.

## Shared repository configuration

1. Read `docs/agents/orchestrate.md` first, then closest trusted repo
   instructions on the verified base. If those instructions reference
   `docs/agents/issue-tracker.md` (tracker provider + repo) or
   `docs/agents/triage-labels.md` (triage label mappings), read their committed
   contents (missing, invalid, or dirty referenced files block dependent work;
   unreferenced files supply no settings).
2. Compare explicit `orchestrate.md` values with shared values: matching
   declarations merge, lone declarations apply, and conflicts stop dependent
   work naming both sources (never silently pick one or fall back to defaults).
   Prose-only edits that leave resolved values unchanged do not invalidate
   claims. Standalone planning requires no board role mapping or agent-work
   label.

## Verified no-change closure

Verify current integrated acceptance, completed dependencies, no retained open
PRs, and the caller's separate closure grant, then close directly via
[GitHub](github-delivery.md#delivery-operations),
[Jira](jira-binding.md#link-and-close), or
[GitLab](gitlab-binding.md#link-and-close) with no host merge and require
terminal readback.
