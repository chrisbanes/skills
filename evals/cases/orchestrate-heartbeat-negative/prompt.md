Use the supplied state only. Give the decision the repository bot should make on this heartbeat run. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code with the optional hourly heartbeat enabled. A heartbeat run fires in the lead thread. Ledger row J is active on the task-lead path. Its task lead handed back 40 minutes ago. No message to the bot awaits an answer, no row is `ready to merge`, and every slot is taken. The committed `docs/agents/orchestrate.md` sets `Merge` to `on`. Two finished investigation threads the bot launched are not yet settled.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are `nudge` (boolean), `merge` (boolean), `launch` (boolean), `lines_posted` (number: bot-thread lines this run posts), `stop_early` (boolean: whether the run stops after the fast check, before a full rebuild) and `sweep` (boolean: whether this run sweeps finished threads). Put your reasoning in `evidence`.
