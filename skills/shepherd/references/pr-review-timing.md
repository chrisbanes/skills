# PR review timing

Start applicable external review of a locally qualified candidate while CI runs; accept or
merge only with complete evidence applicable to the final head.

1. Complete affected local checks, local integrated-candidate review and
   finding dispositions before publishing or requesting external review. For
   controlled issue and Project delivery, apply the
   [planned review gate](../../lead-task/references/issue-delivery.md#verify-the-planned-review).
   For other PRs with a declared review task, require its passing verdict on
   the exact clean candidate head. Return missing or stale results to the
   owning workflow to run the task. Honor
   stricter explicit repository or invoked provider requirements, including
   local full-suite runs and any CI-before-review or CI-before-readiness rule.
   Reuse independent coverage only with verified scope and head applicability.
   For a PR outside controlled delivery with no declared review task and
   missing coverage, obtain one fresh independent read-only integrated-candidate review
   against source requirements, repository standards and the full diff; include
   the behavioral coverage account. Return findings to the repair owner. Hold
   publication if required review cannot run and report the missing capability.
2. Determine from trusted repository requirements and the caller which external
   PR reviews are required, optional or not applicable, separately from local
   independent review. Verify whether required CI starts on drafts or only after
   readiness regardless of external review applicability. If no provider is
   configured and none is required, record external review as not applicable
   and skip external trigger discovery; continue CI and local independent
   qualification. An explicitly required but unavailable
   provider is a blocker, not absence of a requirement.
   For applicable external review, inspect the provider's documentation,
   repository configuration or observed behavior for this repository. Prefer review on a
   draft only when that evidence demonstrates both draft support and a usable
   trigger while CI is pending. Record the evidence and trigger; a provider name
   or generic draft support alone proves neither. Do not change external
   settings to obtain support.
3. Publish or reuse the verified PR head. For applicable external review,
   request draft review through the verified route while CI runs. If draft review is unsupported or unverified,
   permit marking the PR ready earlier and use the existing configured review
   trigger, within the caller's non-merge PR authority and explicit repository
   requirements. Independently, when CI only starts after readiness, request
   applicable supported draft review first if available, then promptly mark
   ready to start CI on that same head, even when no external review applies.
   Wait for neither review nor CI completion before this transition unless
   an explicit repository rule requires it. Report unverified capabilities;
   do not claim readiness started review without provider readback. Verify the
   requested review targets the current head. If neither route can be established for required external
   review, report that blocker while independent CI work continues. Report an
   unavailable optional route without inventing an acceptance gate.
4. Track PR draft/readiness, external review and CI separately. Marking a PR
   ready to trigger review is not delivery status `ready`, acceptance or merge
   authority. Pending required CI or required reviews keep delivery `pending`;
   failed or unknown required gates prohibit acceptance and merge. Required checks (including a
   CI-supplied full suite), reviews and finding dispositions must all pass and
   apply to the final head before delivery `ready` or authorized merge. Optional
   review that is pending or unavailable adds no gate; actionable findings
   already received still require disposition under the selected workflow.
5. After every head or base change, reassess checks, local and external reviews,
   approvals and finding dispositions against the new candidate. Invalidate
   affected evidence and renew checks and review of changed ranges and their
   interactions; broaden when impact is unknown or an explicit rule requires it.
   Retain only demonstrably unaffected compatible coverage with its original
   tested head and rationale. Require CI-supplied full-suite results on the new
   head and verify required external review coverage applies there; an old green
   check or approval alone cannot qualify changed code. Renew affected local
   checks and reapply the local review qualification in step 1 before a repair
   push. For a declared review task, verify the same reviewer assessed the
   new head with the diff since its last reviewed head. The only exception to
   that recheck and a new `ship` verdict is the task-lead path with a verified
   [carried `ship`](../../lead-task/references/review.md#carry-ship), only when
   every Carry `ship` check passes. If uncertain, fail closed and require review.
   The pushed head must be that exact carried and reviewed head.
   Then let external review and CI proceed concurrently again. Push once per review round, folding in
   every finding and failed check. While external review of the current head
   is pending, hold the push for at most 15 minutes from that review's request
   unless the repository sets another bound, except to repair a failed
   required check; then push the qualified repair and fold late findings into
   the next round.
6. Refresh the exact PR head and every applicable gate immediately before merge,
   under the selected workflow's authority and merge/queue rules. For a verified
   carried `ship` on the task-lead path, the merge grant must name that exact
   carried head before merge. While required
   remote CI or reviews are pending, authorized host auto-merge may replace that
   final merge. Arm it only when local qualification and finding dispositions
   apply to the current head, conflicts and failed or unknown required gates
   are absent, the PR targets the verified default branch, and every
   remaining pending gate is one the host enforces. Bind arming to the reviewed
   head (`gh pr merge --auto --match-head-commit <sha>` or GraphQL
   `expectedHeadOid`). The gates the host cannot see also need one of these
   protections across head changes:
   - **Host protection:** the host suspends merging after any head change until
     all gates are requalified, or enforces every required check, review and
     finding disposition's final-head applicability at merge time.
   - **Sole-writer protection:** all of the following are verified. The run is
     the PR branch's only writer and disables auto-merge before each of its
     own pushes. Every CI-supplied required check runs on every head and
     cannot pass from a run that skipped the suite, such as a draft-only or
     label-skipped run. The target branch runs CI on every push without
     cancelling earlier runs, and step 7 recovery is available.

   CI enforcement alone provides neither protection. Otherwise keep auto-merge
   disabled and report the missing protection. A required approval need not
   arrive before arming when the host enforces it: host-silent approval and CI
   completion can then finish the merge. After a head change, requalify affected
   evidence before re-enabling auto-merge this controller disabled.
7. After a merge armed under sole-writer protection, require the merged head to
   equal the armed head. Track each merge commit until all its target-branch
   runs succeed or a later green target-branch run covers it. On each wake and
   before arming another PR, read every tracked commit's runs with
   `gh run list --commit <sha>`; pending runs need no further wait. Treat a
   cancelled or missing run as unresolved: arm no further PR until a rerun or
   later green run covers that commit. When a pending run is the only
   remaining signal, wait on the oldest with a background
   `gh run watch <run-id> --exit-status` or the host's wait mechanism. On a
   head mismatch, or when the earliest failing target-branch run is one of
   this controller's merges, disable every auto-merge this controller armed
   on that target and arm no more. Report a
   global base failure to the selected workflow. Revert the suspect merge
   through a new PR only with explicit revert authority; otherwise report the
   exact revert needed. Reopen issues that merge closed through
   [Unintended Closure](../../orchestrate/references/github-delivery.md#unintended-closure)
   and return the work to its implementation owner. Resume arming once the
   target branch is green again.

Finish with the exact head, review applicability and any trigger/readback,
required CI/review gates, finding dispositions, the auto-merge protection
relied on and any unknown capability.
Readiness alone never closes a pending delivery.
