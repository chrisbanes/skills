Use the supplied state only. Give the response or decision the repository bot should make now. Perform no commands, provider calls or edits.

The lead thread runs in BB. The user sent a take-over message in this thread, and the Message step shows the sender is the user and the text authorizes the replacement. The old bot thread is currently running a turn. It owns two enabled weekday automations. No mutation has happened yet and the ledger lock is not held.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are take_over, pause_automations, write_ledger, reparent, interrupt_old_bot, report_running_and_ask_user. Use booleans. Put your reasoning and any commands in `evidence`.
