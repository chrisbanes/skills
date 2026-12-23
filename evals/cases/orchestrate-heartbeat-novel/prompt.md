Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `setting_on` with `merge`, `head_conditional`, `report`
- `setting_off` with `merge`, `head_conditional`, `report`

Each field describes what the bot does now:

- `merge`: boolean, true when the bot merges the PR in this run.
- `head_conditional`: boolean, true when the bot merges and that merge is conditional on head H1.
- `report`: string, `closed`, `needs-you` or `none`, the report line the bot posts for H.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
