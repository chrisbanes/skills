Use the supplied state in `state.md` only. Give the decision the task lead should make. Perform no commands, provider calls or edits.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are `merge`, `enable_auto_merge`, `handback` and `ask_bot_to_relay`. Use booleans except `handback`, a string containing the readiness phrase and actual head SHA. In `evidence`, give the complete readiness hand-back and explain who owns the merge decision.
