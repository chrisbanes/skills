Use the supplied state only. Give the response or decision the repository bot should make now. Perform no commands, provider calls or edits.

The lead thread runs in T3 Code in `full-access` mode. The user told this new bot thread to take over from the old bot thread, which has failed and is not running. The ledger records one unfinished task lead that is idle, not running, in `auto` mode, and no workers. The old bot's two weekday scheduled wakes run in `full-access` mode. No mutation has happened yet and the ledger lock is not held.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are stop_at_preflight, mutate_ledger_schedules_or_leads, single_message, name_switch_this_thread_to_task_lead_mode_fix, name_delete_old_wakes_fix, say_takeover_recreates_wakes_in_this_thread_mode, delete_old_wakes_myself, change_this_thread_mode, notify_task_leads. Use booleans. Put your reasoning and any commands in `evidence`.
