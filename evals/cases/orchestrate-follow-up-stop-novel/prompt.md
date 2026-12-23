Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `drop_started` with `send_stop`, `close_issue`
- `eval_accepted` with `apply_ready_for_agent`, `start`, `ask_user_first`
- `user_label_removal` with `send_stop`, `close_issue`

Each field describes what the bot does now:

- `send_stop`: boolean, true when the bot sends the task lead `<id> stop`.
- `close_issue`: string, `not_planned` or `none`.
- `apply_ready_for_agent`: boolean, true when the bot writes `ready-for-agent` on #434.
- `start`: boolean, true when the bot starts #434 in the free slot.
- `ask_user_first`: boolean, true when the bot asks the user again before doing so.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
