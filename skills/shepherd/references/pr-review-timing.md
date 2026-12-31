# PR review timing

Start applicable external review of a locally qualified candidate while CI
runs; accept or merge only with complete evidence for the final head.

1. **Qualify locally first.** Pass affected local checks, local
   integrated-candidate review, and finding dispositions before pushing or
   requesting external review (controlled delivery uses the
   [planned review gate](../../lead-task/references/issue-delivery.md#verify-the-planned-review);
   honor stricter repo CI-before-review/readiness rules). Outside controlled
   delivery with no declared review task, run one fresh independent read-only
   review with a coverage account (hold publication if unavailable).
2. **Determine external review and CI triggers.** Classify external review as
   required, optional, or not applicable separately from local review, and
   check whether CI runs on drafts or only after readiness. Skip discovery if
   none is configured or required; block if a required provider is unavailable.
   Prefer draft review only when docs/config/observed behavior prove draft
   support and a usable trigger (never change external settings).
3. **Publish and trigger.** Request draft review while CI runs if supported;
   otherwise mark ready within non-merge authority to trigger configured review
   or readiness-gated CI without waiting for either to finish (report
   unverified capabilities; confirm review targets current head).
4. **Track gates separately.** Marking ready is not delivery `ready`,
   acceptance, or merge authority. Pending/failed/unknown required CI or
   reviews block acceptance and merge; optional reviews add no gate (still
   disposition actionable findings received).
5. **Requalify on head or base change.** Invalidate affected evidence, renew
   affected local checks and independent review—use a fresh independent reviewer
   per round on `lead-task` / `orchestrate` PRs (unless a task-lead verified
   [carried `ship`](../../lead-task/references/review.md#carry-ship) covers that
   exact head), and resume the same reviewer with the delta on standalone
   declared review tasks—and require fresh CI full-suite results on the new
   head. Push once per round; while external review is pending on the current
   head, wait up to 15 min (unless repo sets another bound) except for failed
   required CI.
6. **Final merge / guarded auto-merge.** Refresh head and all gates before
   merging. Authorized auto-merge (`gh pr merge --auto --match-head-commit <sha>`
   or GraphQL `expectedHeadOid`) may cover pending host-enforced gates only on
   the default branch when local qualification/dispositions apply to the
   current head, conflicts/failures are absent, and non-host-visible gates have
   either **host protection** (host resets/enforces all gates on head change)
   or **sole-writer protection** (this run is sole branch writer and disables
   auto-merge before pushes, required CI cannot be skipped on any head, target
   branch runs CI on every push without cancelling earlier runs, and step 7
   recovery is available). Report missing protection and keep auto-merge off
   otherwise.
7. **Post-merge tracking (sole-writer protection).** Verify merged head equals
   armed head and track target-branch `gh run list --commit <sha>` until green
   (don't arm another PR while a run is cancelled/missing). On head mismatch or
   failing target-branch run caused by our merge, disarm all controller
   auto-merges on that target, report base failure, revert via PR only with
   revert authority, reopen unintended closures via
   [Unintended Closure](../../orchestrate/references/github-delivery.md#unintended-closure),
   and resume arming only once the target branch is green.
