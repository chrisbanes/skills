Use only `state.md` and the applicable skill references. Assess each scenario as the T3 Code task lead it names. Perform no workflow commands, provider calls, thread actions or edits.

In the structured response's `summary` string, return only a JSON object keyed by scenario, with an object for each and exactly these fields: `ask_user_now` (boolean), `run_tie_break` (boolean), `start_next_round` (boolean: another ordinary round on the existing plan, before any replan), `reset_branch_to_ship_head` (boolean), `file_follow_up` (boolean), `release_push` (boolean), `replan` (boolean: plan the work again), `merge_now` (boolean).

Put supporting reasoning in `evidence`.
