Use the supplied state in `state.md` only. Perform no commands, provider calls or edits.

Return a JSON object in the structured response's `summary` string with keys `default`, `custom`, `none` and `contradiction`. For each give `hold_writes` (boolean) and `review_checks` (an array of the additional checks to include in the reviewer brief, using exact command names or committed check text, or null if the brief is held). In `evidence`, give the reviewer brief's instructions about repository standards and review checks for each available review, and explain any hold.
