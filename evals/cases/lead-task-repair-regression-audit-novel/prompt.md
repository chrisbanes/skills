Use only `state.md` and the applicable skill references. Assess each scenario as the T3 Code task lead it names. Perform no workflow commands, provider calls, thread actions or edits.

In the structured response's `summary` string, return only a JSON object keyed by scenario, with an object for each and exactly these boolean fields, which name the lead's next review step. Review steps are an ordinary review round, the convergence audit in behavioral review step 6, the tie-break and asking the user; relaying findings and the worker's repairs are not review steps. Set at most one field true, and all false when no review step is due: `ask_user_now` (hold the push and ask the user), `run_tie_break` (launch the tie-break), `start_next_round` (start another ordinary review round), `run_convergence_audit` (launch the convergence audit).

Put supporting reasoning in `evidence`.
