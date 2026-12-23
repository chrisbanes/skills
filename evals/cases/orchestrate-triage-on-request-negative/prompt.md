Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `board_read` with `start`, `triage_workers`, `change_labels`
- `requested` with `start`, `triage_workers`, `worker_can_write`, `change_labels`, `ask_user_first`

Each field describes what the bot does now:

- `start`: boolean, true when the bot starts implementation work on an issue.
- `triage_workers`: number, triage workers the bot uses for the request.
- `worker_can_write`: boolean, true when a triage worker may edit labels or files.
- `change_labels`: boolean, true when the bot writes any label before hearing from the user again.
- `ask_user_first`: boolean, true when the bot puts the recommended writes to the user once the report is in.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
