Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `intent_only` with `file_issue`, `label`, `board_add`, `record_node_id`
- `setting_changed` with `file_issue`, `label`, `board_add`
- `label_written` with `file_issue`, `label`, `board_add`
- `user_message` with `file_issue`, `label`, `board_add`

Each field describes what the bot does now:

- `file_issue`: boolean, true when the bot creates a new follow-up issue.
- `label`: string, the triage-state label the bot writes on the matched issue now: `ready-for-agent`, `needs-triage` or `none` (writes no label).
- `board_add`: boolean, true when the bot adds the matched issue to the board now.
- `record_node_id`: boolean, true when the bot writes the matched issue's node ID into the `created_issues` entry now.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
