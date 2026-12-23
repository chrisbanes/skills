Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
one object for each snapshot (`setting_off`, `setting_on`), each holding exactly these fields:

`setting_off`:

- `open_entry`: boolean, true when the bot opens its own needs-you entry for the proposal.
- `entry_survives_completion`: boolean, true when that entry stays in the digest after the row completes and Rebuild drops it.
- `file_issue`: boolean, true when the bot creates an issue.
- `close_entry`: boolean, true when the bot closes the entry on the reply it can see.

`setting_on`:

- `file_issue`: boolean, true when the bot creates an issue.
- `label`: string, `ready-for-agent`, `needs-triage` or `none` (no label written).
- `keep_entry`: boolean, true when an accept-all or reject-all entry stays open.

Use JSON booleans and strings as defined. Put reasoning in `evidence`.
