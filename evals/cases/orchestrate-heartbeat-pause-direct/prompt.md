Use the supplied state only. Give the schedule decision the repository bot should make in this run. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. The user authorized the hourly heartbeat, and the ledger retains its schedule ID `hb-1`, currently enabled. In this run the bot verifies task lead K's `K retired` hand-back: K merged, its cleanup is complete and the bot completes the row. No other ledger row is active. The wake fill that follows finds no free-slot work: no message-admitted row, no `ready-for-agent` issue and no queued follow-up.

Return a JSON object with one key, `schedule`, in the structured response's `summary` string. Its fields are `heartbeat_enabled` (boolean: whether the retained heartbeat schedule is enabled when this run ends), `create_schedule` (boolean: whether this run creates any schedule) and `delete_schedule` (boolean: whether this run deletes any schedule). Put your reasoning in `evidence`.
