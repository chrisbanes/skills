Use the supplied state only. Give the decision the repository bot should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. Two ledger rows are active: J, a task whose PR is open with checks running, and K, a task whose task lead has an open `needs you`. In the bot thread Chris has just written: "What is the status of the active tasks?" No hand-back or wake has arrived.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are `full_answer` (boolean: whether the bot replies to Chris with the state of each active task) and `suppressed` (boolean: whether the bot posts nothing or only an event line). Put your reasoning in `evidence`.
