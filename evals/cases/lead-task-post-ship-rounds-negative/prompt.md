Use only `state.md` and the applicable skill references. Assess each scenario as the T3 Code task lead it names. Perform no workflow commands, provider calls, thread actions or edits.

In the structured response's `summary` string, return only a JSON object keyed by scenario, with an object for each and exactly these fields: `ask_user_now` (boolean: ask the user as the next action), `run_tie_break` (boolean: launch the tie-break as the next action, before anything else), `start_next_round` (boolean: start another ordinary review round as the next action), `run_convergence_audit` (boolean: launch the fresh convergence audit in behavioral review step 6 as the next action).

Put supporting reasoning in `evidence`.
