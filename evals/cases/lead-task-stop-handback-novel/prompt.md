Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the assigned task lead. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `mid_review` with `stop_worker`, `stop_reviewer`, `record_handles_and_paths`, `handback`, `preserve_branch_pr_worktrees`, `retire`
- `unverifiable_pointer` with `launch_worker`, `handback`
- `removed_pointer` with `launch_worker`, `handback`
- `valid_board_fast_path` with `passes_issue_preparation`, `route`, `close_issue`
- `valid_board_planning` with `passes_issue_preparation`, `route`, `publish_plan`

Use JSON booleans, numbers and arrays where indicated by the field. State what the lead preserves and how it checks the exact board pointer independently. Identify who settles the task-lead thread and releases the slot.
For `route`, use `fast-path`, `tracker-planning` or `hold`.
Put supporting reasoning in `evidence`.
