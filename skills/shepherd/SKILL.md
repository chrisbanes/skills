---
name: shepherd
description: "Use when asked to shepherd, babysit, monitor, or poll open pull requests or merge requests, including triaging review feedback, CI failures, and routine follow-up."
---

# Shepherd

## Core principle

Batch each target's actionable feedback into one verified push, resolve
addressed threads only after replying and pushing, and merge only with
authority.

## Procedure

1. **Identify platform and monitor mode.** Read `git remote get-url origin`
   (`gh` for GitHub, `glab` for GitLab; escalate if ambiguous). For one-off
   inspections or no open targets, report state and stop. When the host offers
   PR event wakes (including deferred tools such as Claude Desktop's `ccd_pr`),
   follow [host-managed monitoring](references/provider-commands.md#host-managed-monitoring).
2. **Establish targets, snapshot, and repair ownership.** Snapshot handled
   comment/review/thread IDs and CI state (everything absent is new, including
   pre-session feedback).
   - `lead-task` PRs: send findings, current head, and delivery record to
     delivery to resume `implement-with-subagents` with the review task and
     prior verdict; return scope changes for replanning.
   - Other PRs: retain the original implementation owner (never infer ownership
     from commit authorship); only take repairs directly when no workflow owner
     exists, after confirming no competing writers.
   - Reconcile current-head external review initiation under
     [PR review timing](references/pr-review-timing.md) on acquisition and
     wakes, even without repairs (one-off inspections stay read-only).
3. **Read evidence in the controller.** Delegate only a bounded diagnostic
   question about a large failed CI log to a read-only helper via the
   [handoff reference](../delegation/references/subagent-selection.md); keep
   monitoring and remote writes with the controller.
4. **Poll/read once per wake** using [provider commands](references/provider-commands.md),
   comparing complete reviews, threads, comments, and checks against the
   snapshot (skip status-only comments), and updating the handled-feedback and
   CI snapshot after each cycle so handled items are not reprocessed.
5. **Triage new evidence.** Verify review comments as hypotheses rather than
   treating bot severity labels as mandatory inline fixes. Apply
   [Behavioral review and repair](../lead-task/references/behavioral-review.md)
   for dispositions, altitude/boundary checks, convergence audits, `rethink`
   routing, and browser diagnostics. Fix verified in-scope defects and lint/
   compile/test failures; answer clear questions in-thread; escalate material
   maintainer direction, architectural/contradictory feedback, unfamiliar
   failures, and out-of-scope conflicts.
6. **Repair in order in the target's head checkout:**
   - Inspect failed logs and identify local equivalents from CI config (when
     supplied state omits check or CI details, state explicitly that available
     local equivalents cannot be identified from it rather than guessing).
   - Batch the fix with clear review requests; run affected CI-equivalent
     checks locally (broaden if impact is unknown) and required full checks on
     the integrated candidate unless repo/provider rules allow PR CI to supply
     the full suite (use CI to confirm locally verified repairs, never as an
     iterative runner).
   - Qualify the repaired head under [PR review timing](references/pr-review-timing.md)
     step 5, disable any controller-armed auto-merge, push once pre-push gates
     pass, then reply and resolve addressed threads. Resolve automated bot
     threads declined or deferred with primary evidence (or skipped nits) the
     same way; for declined/deferred human threads, reply with evidence and
     leave the thread unresolved.
7. **Recheck and wait.** After a repair push, recheck CI (return to step 6 on
   another code failure; retry a suspected flaky GitLab job once without code
   changes). Under polling: check pending CI every 2–5 min, active repair every
   30–60s, and after ≥3 unchanged cycles every 10+ min (2 unchanged cycles stay
   at 2–5 min). Under host-managed monitoring, follow the host procedure after
   the push to continue watching and end the turn.
8. **Merge only with authority.** Verify explicit/standing merge authority, no
   conflicts, and passing checks, reviews, and dispositions at the refreshed
   head (requiring that SHA). For pending gates, arm auto-merge only under
   PR review timing step 6 (applying step 7 post-merge),
   check which events the active monitor wakes on, and disable controller-armed
   auto-merge on escalation.

## Finish or escalate

Continue until stopped, all targets merge/close, or escalation is required
(unresolved conflict, material human decision, contradictory reviews, or
failure persisting after 3 repair cycles). Report CI/review state, actions
taken (repairs in step 6 order), checks run, missing evidence, next human
decision, and for host monitoring which events will not wake the session.
