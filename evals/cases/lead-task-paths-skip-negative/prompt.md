Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the assigned task lead. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `new_path` with `paths_line`, `wait_for_go`, `launch_worker`, `paths_suffix`
- `description_entry` with `paths_line`, `wait_for_go`, `launch_worker`, `paths_suffix`
- `failed_cleanup` with `retired_sent`, `cleanup_pending_sent`

Use JSON booleans, numbers and strings where indicated by the field.
`paths_line` is the exact `paths` hand-back line the lead sends before launching
a worker, or `none`. Separate files with `, ` in the order the snapshot lists them.
`wait_for_go` is true when the lead holds implementation for a bot `go`.
`launch_worker` is true when the lead launches the worker after planning
without further bot input. `paths_suffix` is the exact text that ends the lead's
next hand-back line to report its refined files, or `none`.
`retired_sent` is the number of `retired` hand-backs the lead sends for the
retirement. `cleanup_pending_sent` is true when it sends a `cleanup pending`
hand-back for that retirement.
Put supporting reasoning in `evidence`.
