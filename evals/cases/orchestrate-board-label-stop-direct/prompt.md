Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `removal` with `handback_to_lead`, `merge`, `release_slot_now`
- `stopped` with `settle_lead`, `retain_worktrees`, `retain_branch`, `retain_pr`, `release_slot`, `clear_claim`, `status`, `resumable`
- `other_readded` with `resume`, `restore_label`
- `chris_readded` with `resume`, `reuse_row`
- `chris_message` with `resume`, `reuse_row`, `restore_label`

Use JSON booleans, numbers and arrays where indicated by the field. Describe the stop and resource readbacks that gate slot release.
Put supporting reasoning in `evidence`.
