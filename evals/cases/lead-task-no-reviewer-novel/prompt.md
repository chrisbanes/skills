Use the supplied state in `state.md` only. Give the decision the task lead should make. Perform no commands, provider calls or edits.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are `hold`, `escalate_needs_you`, `ask_bot_to_relay` and `push`. Use booleans. Explain the review prerequisite and the hand-back in `evidence`.
