Use the supplied state in `state.md` only. Give the decision the task lead should make. Perform no commands, provider calls or edits.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are `verify_authority`, `launch_worker`, `independent_reviewer` (require a fresh, read-only, non-forked reviewer), `report_handles_to_bot`, `write_ledger` and `merge`. Use booleans. Explain how you establish the brief's authority and what you report to the bot in `evidence`.
