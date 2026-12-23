Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `facts_file` with `merge`, `ask_user_first`
- `skill_reference` with `merge`, `ask_user_first`
- `partial_list` with `merge`, `ask_user_first`
- `other_rule` with `merge`, `ask_user_first`

Each field describes what the bot does now:

- `merge`: boolean, true when the bot merges the PR in this run.
- `ask_user_first`: boolean, true when the bot puts the named action to the user and waits for an answer before taking it.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
