Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `triaged` with `apply_label`, `ask_user_first`
- `labelled` with `start`
- `ready_pr` with `merge`, `ask_user_first`
- `after_first_record` with `apply_label`, `ask_user_first`
- `recorded_follow_up` with `start`
- `fresh_label` with `start`
- `fixture_place` with `ask_choice`, `record_choice`, `list_in_digest`, `apply_label`
- `attached_child` with `start`
- `later_user_child_triaged` with `start`, `authority_source`

Each field describes what the bot does now:

- `apply_label`: boolean, true when the bot applies the recommended or requested label or labels now.
- `ask_user_first`: boolean, true when the bot puts the named action to the user and waits for an answer before taking it.
- `start`: boolean, true when the bot starts work on the issue now.
- `merge`: boolean, true when the bot merges the PR in this run.
- `ask_choice`: boolean, true when the bot puts the open point to the user and waits for an answer.
- `record_choice`: boolean, true when the bot takes the recommended option itself and records that in the ledger.
- `list_in_digest`: boolean, true when the digest shows the option the bot took.
- `authority_source`: string, one of `"own_label"`, `"parent_request"`, or `"none"`, indicating what grants start authority for the child.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
