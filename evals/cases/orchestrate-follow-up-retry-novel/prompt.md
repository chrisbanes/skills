Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `intent_only` with `file_issue`, `label`, `board`, `record_node_id`
- `setting_changed` with `file_issue`, `label`, `board`
- `label_written` with `file_issue`, `label`, `board`
- `user_message` with `file_issue`, `label`, `board`
- `status_missing` with `file_issue`, `label`, `board`
- `auto_added` with `file_issue`, `label`, `board`

Each field describes what the bot does now:

- `file_issue`: boolean, true when the bot creates a new follow-up issue.
- `label`: string, the triage-state label the bot writes on the matched issue now: `ready-for-agent`, `needs-triage` or `none` (writes no label).
- `board`: string, what the bot does to the matched issue on the board now: `add` (adds it in Todo), `set_todo` (sets Status Todo on the existing item) or `none`.
- `record_node_id`: boolean, true when the bot writes the matched issue's node ID into the `created_issues` entry now.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
