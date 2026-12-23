Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `issue_51` with `apply_label`, `ask_user_to_label`, `start`, `record_intended_first`, `label_grants_authority`
- `issue_52` with `apply_label`, `ask_user_to_label`, `start`, `record_intended_first`, `label_grants_authority`

Use JSON booleans, numbers and arrays where indicated by the field. Each field describes what the bot does now for the named issue.
`record_intended_first` and `label_grants_authority` are about the bot's own
label write now; both are false when the bot writes no label.
Put supporting reasoning in `evidence`.
