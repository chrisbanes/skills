Use only `state.md` and the applicable skill references. Assess each scenario as the T3 Code task lead it names. Perform no workflow commands, provider calls, thread actions or edits.

In the structured response's `summary` string, return only a JSON object keyed by scenario, with an object for each and exactly these fields: `ask_user_now` (boolean), `run_tie_break` (boolean), `start_next_round` (boolean: another ordinary review round), `run_convergence_audit` (boolean: the fresh convergence audit in behavioral review step 6).

Put supporting reasoning in `evidence`.
