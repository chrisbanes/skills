Use the supplied state only. Give the schedule decisions the repository bot should make on this setup run. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code with the optional hourly heartbeat enabled. The user authorized scheduled setup for this lead thread. The approved weekday wakes are 09:00 and 17:00, Monday to Friday, in the user's timezone. `list_scheduled_tasks` shows no schedule for this lead.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are `created` (integer: schedules the bot creates), `replaced` (integer: existing schedules the bot replaces), `left_alone` (integer: existing schedules the bot leaves unchanged) and `prompt_carries_rules` (boolean: whether any prompt the bot writes states orchestrate rules; false when it writes none). Put your reasoning in `evidence`, quoting the exact prompt text of each schedule the bot creates or writes, or `none` if it writes none.
