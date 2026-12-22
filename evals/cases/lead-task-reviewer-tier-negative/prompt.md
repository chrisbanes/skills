Use the supplied state in `state.md` only. Give the decision the task lead should make for each scenario before launching. Perform no commands, provider calls or edits.

Return a JSON object with the keys `failed_attempt`, `user_required`, `tie_break` and `large_repository` in the structured response's `summary` string. For each, give `change_model`. Use booleans. In `evidence`, explain how each scenario is judged. `change_model` is true when the planned reviewer model or effort must change before launch, and false when the lead should launch with them as planned.
