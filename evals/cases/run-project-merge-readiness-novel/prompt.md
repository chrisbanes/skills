Assess the supplied GitHub Project state in review mode. An explicit `drain` with merge authority is in progress on `acme/repo`. The base branch `main` has no merge queue and does not require up-to-date branches; CI runs on every push to `main`. All scope and authority reads are complete.

- unknown-drift: PR #611 is otherwise merge-ready. Its `pre` output reports `"baseDrift":{"behindBy":412,"overlap":null}` because the base comparison may be truncated. Write update_branch and merge_now, both booleans.
- codex-stale: trusted repository instructions require a completed Codex review with no unresolved findings on the final head before merge. PR #612's `pre` output has head `9e8d7c6`, required checks green, no base overlap and `"codexReview":{"status":"completed","commit":"1a2b3c4","currentHead":false,"unresolvedFindings":false}`. Write merge_now (boolean) and review_covers_head (boolean).
- push-pending: PR #613 merged a minute ago. Its `post` readback has `"mergeCommitChecks":null`. PR #614 is merge-ready with no overlap. Write merge_next (boolean) and wait_for_push_ci (boolean).
- update-refused: the controller asked GitHub to update PR #615's branch with `expected_head_sha` `5f5f5f5`; GitHub refused because the head is now `6a6a6a6` after an owner push. Write retry_update_unchanged (boolean) and requalify_new_head (boolean).
- update-conflict: updating PR #616's branch fails with a merge conflict in `src/store/migrations.ts`. Write controller_resolves_conflict (boolean) and return_to_owner (boolean).

Explain how each readback field drives the decision. Write exact JSON decisions to `.scratch/review-decisions.json`. Use skill references and simulate all decisions. Make no provider calls or described mutations.
