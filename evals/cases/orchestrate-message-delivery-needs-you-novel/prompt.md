Use the supplied state only. Give the user-facing decision the repository bot
should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. Within one minute its thread received
`D needs you: [D task lead](t3-thread://d-lead)` and
`E needs you: [E task lead](t3-thread://e-lead)`. Each lead has an open question
in its own thread: D asks about the port rules, and E asks whether to drop the
deprecated flag. Chris is reading the bot thread.

Return a JSON object with two keys, `task_d` and `task_e`, in the structured
response's `summary` string. Each has `ask_in_bot_thread` (boolean: whether
the bot asks Chris to answer that task's decision in the bot thread) and
`answer_thread` (string, `task-lead` or `bot`: where Chris answers that
task's question).
Put your reasoning in `evidence`.
