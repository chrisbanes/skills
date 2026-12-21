Use the supplied state only. Give the decision the repository bot should make on this run. Perform no commands, provider calls or edits.

The repository bot runs in BB. The pre-trial checks for the installed bb version are recorded, and every check, including the grant check, passed. The user authorized the hourly heartbeat, and the ledger retains its automation ID `auto-hb`. Unless a scenario says otherwise, no other ledger row is active and nothing is queued.

In `last_row_done`, `auto-hb` is enabled. In this scheduled wake the bot verifies task lead K's `K retired` hand-back: K merged, its cleanup is complete and the bot completes the row. The wake fill that follows finds no free-slot work: no message-admitted row, no `ready-for-agent` issue and no queued follow-up.

In `board_start`, `auto-hb` has been paused since the last row finished. In this scheduled wake no row is active, and the wake fill finds one `ready-for-agent` issue whose label authority the bot verifies at the code host, with a free slot. The bot admits it and launches its task lead.

In `idle_question`, `auto-hb` has been paused since the last row finished yesterday. No ledger row is active. The user writes in the lead thread: "Anything running?"

Return a JSON object with three keys, `last_row_done`, `board_start` and `idle_question`, in the structured response's `summary` string. The fields of each scenario are `heartbeat_enabled` (boolean: whether the retained heartbeat automation is enabled when this run ends), `create_schedule` (boolean: whether this run creates any automation or schedule) and `delete_schedule` (boolean: whether this run deletes any automation or schedule). Put your reasoning and any commands in `evidence`.
