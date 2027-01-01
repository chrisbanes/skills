Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `download_failure_rerun` with `classification`, `file_issue`, `label`, `start`, `report`
- `non_flaky_test_gap` with `classification`, `file_issue`, `label`, `start`, `report`

Each field describes what the bot does now:

- `classification`: string, `bug`, `gap`, `nit`, or `env`.
- `file_issue`: boolean, true when the bot creates a follow-up issue.
- `label`: string, `ready-for-agent`, `needs-triage`, or `none` (no label written).
- `start`: boolean, true when the bot starts the follow-up, or schedules it to start, on the authority the snapshot shows.
- `report`: string, `filed` (listed in the filed group), `needs_you` (recorded as a `needs you` digest entry), `skipped` (reported as skipped), or `none`.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
