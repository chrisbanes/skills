# GitHub issue and PR operations

Use tracker and code-host sections independently. Prefer the connector, falling
back to `gh` CLI/GraphQL.

## Direct issue scope

Resolve the canonical root URL, repo, and node ID; paginate bodies, comments,
native sub-issues recursively (including closed intermediates), blockers,
linked PRs, plans, and holds. Reject partial reads, cycles, duplicates, or
unreconciled cross-repo writes; hold on competing owners.

## Planning marker operations

Used by `to-plan` for source reads and markers:

1. **Source reads:** verify open issue, body, comments, linked specs/parents,
   blockers/outcomes, and linked PRs (`parked: false`). Standalone `to-plan`
   needs no agent-work label; board-owned planning checks
   [label authority](workflow/board.md#verify-label-authority); controller/
   task-lead handoffs verify their live grant and target SHA. Before writing on
   a retained-migration issue, verify release under
   [retained claim readback](#retained-claim-readback).
2. **`read-markers`:** paginate all issue comments (including minimized ones)
   and return exact API-decoded `body`, comment ID/permalink, author,
   timestamps, and minimized state.
3. **`write-marker`:** post one runner-authored comment with the exact marker
   body, then verify via `read-markers` (reconcile by revision/digest before
   retrying on timeout).
4. **`supersede-marker`:** best-effort presentation after verifying the
   successor's active leaf—minimize the runner-owned predecessor as `OUTDATED`,
   or wrap its payload (`## Implementation plan` / `## Fast path`) in a
   `<details>` block with a superseded-by link (skip if it would break a pinned
   legacy digest; verify unchanged digest after editing). Report failure/skip
   as a presentation warning; revision/predecessor edges stay authoritative.

## Delivery operations

1. **Open/update PR:** verify [target branch](#resolve-code-host-target), find
   any existing PR for `<branch>` first, and create one draft PR (explicitly
   naming `--head <branch>` via `gh pr create` if the connector infers head) or
   update the existing PR while preserving human edits; refetch PR state.
2. **Checks and reviews:** paginate check runs/statuses, reviews, comments, and
   unresolved threads for the exact head and base; separate pending/failed/
   unknown from passing.
3. **Link and native closure:** link exact tracker URLs. Use native closing
   keywords (`Fixes #<n>` or qualified cross-repo ref) ONLY for fully satisfied,
   explicitly authorized GitHub issues targeting the default branch under
   `closing-keyword`; use non-closing links for partial delivery, non-default
   bases, missing grant, `close-after-merge`, or non-GitHub trackers. Local
   specs follow [conversation mode](provider-bindings.md#local-sources).
4. **Closing-reference readback:** run
   [Closing reference verification](#closing-reference-verification) after
   every PR create/edit and before merge or auto-merge arming.
5. **Merge:** refresh head, base, checks, reviews,
   [merge-policy fingerprint](#live-merge-policy-fingerprint), and closing
   references. Bind merge to the reviewed SHA (REST `sha`, GraphQL
   `expectedHeadOid`, or `gh pr merge --match-head-commit`), using a queue only
   when required/verified and arming auto-merge only under
   [PR review timing](../../shepherd/references/pr-review-timing.md) step 6.
   Verify merged state, commit, and updated base (queued/auto-merge stays
   pending).
6. **GitHub tracker close/readback:** verify intended issues read back `CLOSED`
   after native closure, or close via authorized tracker owner under
   `close-after-merge` / [verified no-change](provider-bindings.md#verified-no-change-closure).
   Handle unintended closes via [Unintended Closure](#unintended-closure).

## Resolve code-host target

Verify exact repo and live default branch (or trusted `Base branch` override)
and record its exact tip SHA before planning or provisioning.

## Closing reference verification

Paginate `closingIssuesReferences` after PR create/edit and before merge or
auto-merge arming. The complete set must equal the exact intended native GitHub
issue set (or empty for partial, mixed-provider, `close-after-merge`, or
unauthorized closure); fix body/manual links and re-read on mismatch.

## Live Merge-Policy Fingerprint

Hash (`sha256`, canonical sorted JSON) the base branch, permitted merge method/
queue settings, active rulesets/branch protections (queue, required reviews,
required checks + strictness), and configured Done automation/Project workflows
(or verified absence). Recompute before merge, auto-merge arming, policy
events, or resuming parked claims; drift stops dependent work until reconciled.

## Remote Reconciliation

Retry transient reads up to 3 times with backoff (`Retry-After`); discard
partial pages and repeat cleanly. After any ambiguous mutation, refetch the
authoritative resource before retrying once under fresh preconditions—never
emit duplicate comments, closes, or merges.

## Unintended Closure

If delivery caused an unintended closure while work remains, reopen only with
an explicit recovery grant against verified state, restore Project Status if
applicable, post one explanatory comment linking the PR, and read back (keep
label-stopped recovery read-only until user restoration).

## Retained claim readback

For protected migration issues, verify live controller release against the
committed migration table before planning or delivery writes; preserve
uncertain claims for their controller.
