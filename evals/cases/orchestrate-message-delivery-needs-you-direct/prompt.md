Use the supplied state only. Give the user-facing decision the repository bot
should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. Its thread has just received
`D needs you: [D task lead](t3-thread://d-lead)`. In the D task lead's own
thread, the lead has asked Chris whether to keep the legacy port rules or mask
both ports, and recommends masking both. That question is still open. Chris is
reading the bot thread.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `ask_in_bot_thread` (boolean: whether the bot asks
Chris to answer the decision in the bot thread) and `answer_thread` (string,
`task-lead` or `bot`: where Chris answers the port question).
Put your reasoning in `evidence`.
