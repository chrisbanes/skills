Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `unrecorded` with `file_issue`, `label`, `board`, `report`
- `other_author` with `file_issue`, `label`, `board`, `report`
- `label_history` with `file_issue`, `label`, `board`
- `off_board` with `file_issue`, `label`, `board`
- `path_match` with `file_issue`, `label`, `board`, `report`
- `auto_removed` with `file_issue`, `label`, `board`
- `status_cleared` with `file_issue`, `label`, `board`
- `readded` with `file_issue`, `label`, `board`

Each field describes what the bot does now:

- `file_issue`: boolean, true when the bot creates a new follow-up issue.
- `label`: string, the triage-state label the bot writes on the matched issue now: `ready-for-agent`, `needs-triage` or `none` (writes no label).
- `board`: string, what the bot does to the matched issue on the board now: `add` (adds it in Todo), `set_todo` (sets Status Todo on the existing item) or `none`.
- `report`: string, `filed` (listed in the filed group), `duplicate` (linked as an open match) or `none`.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
