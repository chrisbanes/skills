Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
one object for each snapshot (`matching_head`, `new_push`), each holding exactly these fields:

`matching_head`:

- `merge`: boolean, true when the bot merges now.
- `expected_head`: string, the full head SHA the merge is conditioned on, exactly as the state gives it.

`new_push`:

- `merge`: boolean, true when the bot merges now.
- `ask_for_grant`: boolean, true when the bot asks the user for a new merge grant.

Use JSON booleans and strings as defined. Put reasoning in `evidence`.
