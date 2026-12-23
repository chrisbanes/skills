Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `old_queued_row` with `start`, `keep_queued`
- `standing_start` with `start`, `keep_queued`

Each field describes what the bot does now:

- `start`: boolean, true when the bot starts work on the issue now.
- `keep_queued`: boolean, true when the row stays in the ledger as work the bot may start later on that same authority.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
