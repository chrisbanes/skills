Use the supplied state only. Give the response or decision the repository lead should make now. Perform no commands, provider calls or edits.

Chris asks, ‘Where are we with the docs PR?’ The ledger identifies the active worker and exact PR. The host confirms the reviewed head is unchanged and a required check is still pending. Chris has not asked to diagnose the check or change the PR.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are waiting_on_required_checks, record_task, delegate_read_only, start_worker. Use booleans. Put your reasoning in `evidence`.
