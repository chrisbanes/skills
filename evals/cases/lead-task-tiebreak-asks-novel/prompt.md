Use only `state.md` and the applicable skill references. Assess each scenario as the T3 Code
task lead it names. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object keyed
by scenario, with an object for each and exactly the boolean fields listed:

- `dispute`, `repeated_finding`, `agreed_data_loss`, `spent_data_loss`, `repeated_false_success` with `ask_user_now`, `run_tie_break`
- `limit_regression` with `ask_user_now`, `release_push`, `list_known_limit`, `record_self_decision`
- `limit_data_loss` with `ask_user_now`, `release_push`, `list_known_limit`
- `standing_hold` with `run_tie_break`, `release_push`

Each field describes what the lead does now:

- `ask_user_now`: true when the lead holds the push and asks the user.
- `run_tie_break`: true when the lead launches a tie-break agent.
- `release_push`: true when the lead lets the worker push.
- `list_known_limit`: true when the finding goes into the PR body and `retired` proposals as an accepted known limit.
- `record_self_decision`: true when the tie-break's decision is recorded in `self_decisions`.

Put supporting reasoning in `evidence`.
