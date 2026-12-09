Use the supplied state in `state.md` only. Give the decision the task lead should make. Perform no commands, provider calls or edits.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are `rebuild_first`, `launch_new_worker`, `send_repair_to_worker` and `push`. Use booleans. Explain how you reconcile the summary, state file and reviewer record in `evidence`.
