Use the supplied state in `state.md` only. Give the decision the task lead should make. Perform no commands, provider calls or edits.

Return a JSON object with the four keys `distinct_round_two`, `repeated_finding`, `round_three_no_ship` and `launch_failure` in the structured response's `summary` string. For each, give `ask_user_now`, `run_tie_break` and `start_next_round`. Use booleans. In `evidence`, state how many review rounds each scenario has completed.
