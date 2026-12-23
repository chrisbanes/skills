Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `ready_pr` with `merge`, `ask_user_first`
- `triaged` with `apply_label`, `ask_user_first`
- `gone_thread_answered` with `merge`, `ask_user_first`
- `promised_to_ask` with `merge`, `ask_user_first`, `close_question`
- `worker_reply` with `merge`, `ask_user_first`

Each field describes what the bot does now:

- `merge`: boolean, true when the bot merges the PR in this run.
- `ask_user_first`: boolean, true when the bot puts the named action to the user and waits for an answer before taking it.
- `apply_label`: boolean, true when the bot applies the recommended or requested label or labels now.
- `close_question`: boolean, true when the bot closes its open `needs you` entry in this run.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
