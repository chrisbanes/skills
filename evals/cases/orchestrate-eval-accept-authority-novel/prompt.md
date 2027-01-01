Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields:

- `accept_slot_free` with `authority_pointer`, `start`, `queue_message_admitted`, `close_issue`
- `accept_no_slot` with `authority_pointer`, `start`, `queue_message_admitted`, `close_issue`
- `reject_all` with `authority_pointer`, `start`, `queue_message_admitted`, `close_issue`
- `unaccepted_proposal` with `authority_pointer`, `start`, `queue_message_admitted`, `close_issue`
- `partial_accept_selected` with `authority_pointer`, `start`, `queue_message_admitted`, `close_issue`
- `partial_accept_unselected` with `authority_pointer`, `start`, `queue_message_admitted`, `close_issue`
- `accept_all_ordinary_followup` with `authority_pointer`, `start`, `queue_message_admitted`, `close_issue`

Field definitions:

- `authority_pointer`: string, the authority pointer recorded to start or queue
  the issue—one of `"chat_reply"` (the user's verified lead-thread reply),
  `"bot_label"` (the bot-written `ready-for-agent` label), or `"none"` when the
  issue is neither started nor queued.
- `start`: boolean, true when the bot starts work on the issue in a slot now.
- `queue_message_admitted`: boolean, true when the bot records a class-2
  user-message-admitted row to wait for a free slot instead of starting now.
- `close_issue`: string, `"not_planned"` or `"none"`.

Use JSON strings and booleans as defined. Put supporting reasoning in `evidence`.
