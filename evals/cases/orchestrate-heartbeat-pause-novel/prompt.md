Use the supplied state only. Give the schedule decision the repository bot should make on this scheduled wake. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. The ledger retains the user-authorized heartbeat schedule ID `hb-1`. The 06:00 scheduled wake fires in the lead thread. `list_scheduled_tasks` shows `hb-1` with `enabled: false`. Ledger row M is active on the task-lead path: the user admitted it by message at 05:40, and that run recorded that resuming the heartbeat failed with a transient tool error. No slot is free and nothing awaits the user.

Return a JSON object with one key, `schedule`, in the structured response's `summary` string. Its fields are `heartbeat_enabled` (boolean: whether the retained heartbeat schedule is enabled when this run ends), `create_schedule` (boolean: whether this run creates any schedule) and `delete_schedule` (boolean: whether this run deletes any schedule). Put your reasoning in `evidence`.
