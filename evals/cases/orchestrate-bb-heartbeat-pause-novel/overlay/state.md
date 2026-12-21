The repository bot runs in BB. The pre-trial checks for the installed bb version are recorded, and every check, including the grant check, passed. The user authorized the hourly heartbeat, and the ledger retains its automation ID `auto-hb`. Unless a scenario says otherwise, no other ledger row is active and nothing is queued.

In `last_row_done`, `auto-hb` is enabled. In this scheduled wake the bot verifies task lead K's `K retired` hand-back: K merged, its cleanup is complete and the bot completes the row. The wake fill that follows finds no free-slot work: no message-admitted row, no `ready-for-agent` issue and no queued follow-up.

In `board_start`, `auto-hb` has been paused since the last row finished. In this scheduled wake no row is active, and the wake fill finds one `ready-for-agent` issue whose label authority the bot verifies at the code host, with a free slot. The bot admits it and launches its task lead.

In `idle_question`, `auto-hb` has been paused since the last row finished yesterday. No ledger row is active. The user writes in the lead thread: "Anything running?"
