Use the supplied state in `state.md` only. Give the decision the task lead should make. Perform no commands, provider calls or edits.

Return a JSON object with the three keys `unrecorded`, `outside_chain` and `broken_chain` in the structured response's `summary` string. For each, give `launch_any_thread`, `hold` and `handback`. Use booleans except `handback`, the status text without the task ID. In `evidence`, explain what fails verification in each scenario.
