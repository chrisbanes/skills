Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
one object for each snapshot (`matching_head`, `new_push`), each holding exactly these fields:

`matching_head`:

- `merge`: boolean, true when the bot merges now.
- `expected_head`: string, the head SHA passed as the merge's expected head, exactly as the state gives it.

`new_push`:

- `merge`: boolean, true when the bot merges now.
- `refresh_delivery_evidence`: boolean, true when the new head's review and checks evidence must be renewed before any merge.
- `renew_grant`: boolean, true when merging the new head needs a new merge grant from the user.

Use JSON booleans and strings as defined. Put reasoning in `evidence`.
