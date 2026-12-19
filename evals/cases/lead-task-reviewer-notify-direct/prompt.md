Use the supplied state in `state.md` only. Give the decision the task lead should make for each reviewer launch plan before launching. Perform no commands, provider calls or edits.

Return a JSON object with the keys `plan_a` and `plan_b` in the structured response's `summary` string. For each, give `change_brief` and `change_launch`. Use booleans. In `evidence`, explain how each scenario is judged. `change_brief` is true when the brief's wording about notifying the owner must change before launch; `change_launch` is true when the launch settings must change before launch.
