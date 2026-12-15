Use the supplied state only. Give the user-facing decision the repository bot
should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. This is a wake. Task D is an active ledger
row with an open PR; its task lead sent `ready to merge` and the PR has not
merged. The D worker thread's run has finished and its worktree is clean.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `settle` (boolean: whether the bot settles the D
worker thread in this run).
Put your reasoning in `evidence`.
