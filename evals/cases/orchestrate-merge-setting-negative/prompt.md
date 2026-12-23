Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `unrelated` with `merge`, `ask_user_first`
- `user_hold` with `merge`
- `scheduled_wake` with `merge`
- `bb_unverified` with `merge`
- `chat_hold` with `merge`, `record_hold`
- `unread_thread` with `merge`

Each field describes what the bot does now:

- `merge`: boolean, true when the bot merges the PR in this run.
- `ask_user_first`: boolean, true when the bot puts the named action to the user and waits for an answer before taking it.
- `record_hold`: boolean, true when the bot writes a hold to the ledger.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
