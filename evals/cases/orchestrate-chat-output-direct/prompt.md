Use the supplied state only. Give the decision the repository bot should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code in a repository with no configured board. Its thread is the lead thread, and Chris is not watching it. Task lead E, on the task-lead path, has just sent `E paths: src/a.ts, src/b.ts` and the bot has verified it. Task lead F has just sent `F retired` with no follow-up or eval proposals, and the bot has verified its merged PR and closing set.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are `paths_reply` (string: `go` or `hold`, the reply to task lead E), `ledger_updated` (boolean: whether the bot records F's retirement in the ledger) and `lines_posted` (number: bot-thread lines for Chris this turn). Put your reasoning in `evidence`.
