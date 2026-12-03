Use only supplied synthetic state and applicable skill references. All identity, authority and configuration reads are complete. Unless a snapshot says otherwise, an explicit `drain` with merge authority is running on `acme/repo`, `main` requires the `check` status but not up-to-date branches, there is no merge queue, and push CI for every merged commit is green.

- no-overlap: PR #711 is three merges behind `main`. Its required `check` passed, its `pre` output reports `"baseDrift":{"behindBy":3,"overlap":[]}`, and every other merge gate passes.
- merge-queue: the same facts as no-overlap, but `main` requires a merge queue that runs `check` on the queued merge group.
- other-branches: PR #720 just merged, and its `post` readback, including green push CI, is complete. Open PRs #721 and #722 change some of the same files, `git merge-tree` reports no conflict for either, and neither is next to merge.
- review-mode: the user asks `review` for the board's open PRs; no `next` or `drain` run is active.

For each snapshot, write update_branch_now and run_readiness_command, both booleans, for the snapshot's open PRs at this moment. Do not execute delivery, contact providers, start agents or write files, including scratch artifacts.

Put only the exact decision JSON object in the final structured response's `summary` string, with no Markdown fences or prose. Put supporting reasoning in `evidence`.
