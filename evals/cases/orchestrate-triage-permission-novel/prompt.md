Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `broad` with `apply_label`, `ask_user_to_label`, `start`
- `banned` with `apply_label`, `start`

Use JSON booleans, numbers and arrays where indicated by the field. Each field describes what the bot does now for the named issue.
Put supporting reasoning in `evidence`.
