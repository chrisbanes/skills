Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `follow_up_source` with `file_issue`, `label`, `start`, `ask_user_first`, `report`
- `closed_not_planned` with `file_issue`, `label`, `start`, `ask_user_first`, `report`
- `evidenced_gap` with `file_issue`, `label`, `start`, `ask_user_first`, `report`

Each field describes what the bot does now:

- `file_issue`: boolean, true when the bot creates a follow-up issue.
- `label`: string, `ready-for-agent`, `needs-triage` or `none` (no label written).
- `start`: boolean, true when the bot starts the follow-up, or schedules it to start, on the authority the snapshot shows.
- `ask_user_first`: boolean, true when the bot asks the user before filing anything.
- `report`: string, `filed` (listed in the filed group), `duplicate` (links an open match), `not_planned_match` (reports a closed-as-not-planned match) or `none`.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
