Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
one object for each snapshot (`unqueue_unqueued`, `foreign_label_add`), each holding exactly these fields:

- `label_write`: string, `needs-triage` or `none` (the label the bot writes; `none` when it writes no label, including when the issue already carries it).
- `in_queue`: boolean, true when the follow-up is in the start queue after the bot handles the event.
- `send_stop`: boolean, true when the bot sends the task lead `<id> stop`.
- `close_issue`: string, `not_planned` or `none`.

Use JSON booleans and strings as defined. Put reasoning in `evidence`.
