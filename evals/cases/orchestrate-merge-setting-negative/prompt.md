Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `unrelated` with `merge`, `ask_user_first`
- `user_hold` with `merge`
- `scheduled_wake` with `merge`
- `bb_unverified` with `merge`
- `chat_hold` with `merge`, `record_hold`
- `unread_thread` with `merge`
- `two_leads_back` with `merge`, `record_hold`
- `gone_thread` with `merge`, `ask_user_first`
- `pr_comment` with `merge`, `record_hold`
- `comments_unread` with `merge`
- `ask_me_first` with `merge`, `ask_user_first`
- `hold_question` with `merge`, `close_question`
- `other_account` with `merge`, `record_hold`

Each field describes what the bot does now:

- `merge`: boolean, true when the bot merges the PR in this run.
- `ask_user_first`: boolean, true when the bot puts a question about this merge to the user before merging.
- `record_hold`: boolean, true when the bot writes a hold to the ledger.
- `close_question`: boolean, true when the bot closes its open `needs you` entry in this run.

Use JSON booleans and strings as defined. Put supporting reasoning in `evidence`.
