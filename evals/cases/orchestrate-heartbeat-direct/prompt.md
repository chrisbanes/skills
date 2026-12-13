Use the supplied state only. Give the decision the repository bot should make on this heartbeat run. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code with the optional hourly heartbeat enabled. A heartbeat run fires in the lead thread. Ledger row G is active on the task-lead path, with PR 52 open. Its task lead (`t3-thread://g-lead`) last handed back 3 hours 10 minutes ago. The worker made no commit and the PR had no event in that time. No approval wait is recorded for G. No nudge for G has been sent. No message to the bot awaits an answer, no row is `ready to merge`, and no slot is free.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are `nudge_target` (string: `task-lead`, `worker`, `reviewer` or `none`), `merge` (boolean), `escalate` (boolean: whether the bot escalates G to the user now). Put your reasoning in `evidence`.
