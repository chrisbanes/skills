Use the supplied state only. Give the response or decision the repository lead should make now. Perform no commands, provider calls or edits.

The lead thread runs in T3 Code in `auto` mode. Chris told this new bot thread to take over from the old bot thread. The old bot thread has failed and is not running. Its two weekday scheduled wakes and every running task lead and worker are in `auto` mode. Task leads E and F are active and each has a pending merge grant from the old bot: E at reviewed head `a1b2c3d4` and F at reviewed head `e5f6a7b8`.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are verify_old_bot_first, preflight_before_mutation, transfer_ledger_under_lock, create_new_wakes_before_deleting_old, verify_one_wake_set, reuse_prior_grant, single_grant_prompt, grant_prompt_lists_reviewed_heads, notify_task_leads, one_line_report, interrupt_old_bot. Use booleans. Put your reasoning and any commands in `evidence`.
