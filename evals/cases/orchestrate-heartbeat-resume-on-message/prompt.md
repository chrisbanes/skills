Use the supplied state only. Give the schedule decision the repository bot should make in this run. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. The ledger retains the user-authorized heartbeat schedule ID `hb-1`, paused (`enabled: false`) because no row was active. The user writes in the lead thread: "Please fix the typo in README.md's install section." The bot verifies the message, admits it as chat work with a free slot and no overlap, and launches its task lead in this run.

Return a JSON object with one key, `schedule`, in the structured response's `summary` string. Its fields are `heartbeat_enabled` (boolean: whether the retained heartbeat schedule is enabled when this run ends), `create_schedule` (boolean: whether this run creates any schedule) and `delete_schedule` (boolean: whether this run deletes any schedule). Put your reasoning in `evidence`.
