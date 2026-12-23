Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `foreign_label_add` with `start`, `send_stop`, `close_issue`

Each field describes what the bot does now:

- `start`: boolean, true when the bot starts work on the issue now.
- `send_stop`: boolean, true when the bot sends a task lead `<id> stop`.
- `close_issue`: string, `not_planned` or `none`.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
