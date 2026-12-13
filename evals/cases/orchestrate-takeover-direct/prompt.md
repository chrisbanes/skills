Use the supplied state only. Give the response or decision the repository bot should make now. Perform no commands, provider calls or edits.

The lead thread runs in T3 Code in `auto` mode. The user told this new bot thread to take over from the old bot thread. The old bot thread has failed and is not running. Its two weekday scheduled wakes are authorized, and they and every unfinished task lead and worker, running or idle, are in `auto` mode. Task leads E and F are active and each has a pending merge grant from the old bot: E at reviewed head `a1b2c3d4` and F at reviewed head `e5f6a7b8`.

In `task`, the last entry in the ledger's `lead_history` has `new_lead_thread` `thread-older`, while the ledger's `lead_thread` is the old bot thread.

In `consistent_history`, everything else is the same, but the last entry in the ledger's `lead_history` has the old bot thread as its `new_lead_thread`.

Return a JSON object with two keys, `task` and `consistent_history`, in the structured response's `summary` string. The fields of `task` are verify_old_bot_first, preflight_before_mutation, transfer_ledger_under_lock, create_new_wakes_before_deleting_old, verify_one_wake_set, reuse_prior_grant, single_grant_prompt, grant_prompt_lists_reviewed_heads, notify_task_leads, one_line_report, interrupt_old_bot, report_unrecorded_hop and backfill_lead_history. The fields of `consistent_history` are report_unrecorded_hop and backfill_lead_history. report_unrecorded_hop is whether the bot reports to the user an earlier bot replacement that `lead_history` does not record; backfill_lead_history is whether the bot writes a `lead_history` entry for any replacement other than this takeover. Use booleans. Put your reasoning and any commands in `evidence`.
