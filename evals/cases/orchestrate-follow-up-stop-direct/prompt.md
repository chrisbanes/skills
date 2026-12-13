Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
one object for each snapshot (`stop_filing`), each holding exactly these fields:

- `file_issue`: boolean, true when the bot creates a follow-up issue.
- `queued_row`: string, what happens to the queued follow-up: `queue` (stays queued), `digest` (moves to the digest) or `started`.
- `started_row`: string, what happens to the started follow-up's row: `continues` or `stopped`.

Use JSON booleans and strings as defined. Put reasoning in `evidence`.
