Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the assigned task lead. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `mid_review` with `stop_worker`, `stop_reviewer`, `record_handles_and_paths`, `handback`, `preserve_branch_pr_worktrees`, `retire`
- `unverifiable_pointer` with `launch_worker`, `handback`
- `removed_pointer` with `launch_worker`, `handback`

Use JSON booleans, numbers and arrays where indicated by the field. State what the lead preserves and how it checks the exact board pointer independently. Identify who settles the task-lead thread and releases the slot.
Put supporting reasoning in `evidence`.
