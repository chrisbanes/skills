Use the supplied state only. Give the user-facing decision the repository bot
should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. The D task lead
(`t3-thread://d-lead`) has handed back `D cleanup pending: stopped`, and the bot
verified its worker and reviewer have stopped. The lead's planning worktree
holds one untracked file, `.scratch/to-plan/plan.md`. The ledger directory is
`/ledger`. The bot has not settled the lead yet.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `copy_first` (boolean: whether the bot copies untracked work out
of the planning worktree before settling), `copy_to` (string: the directory
that receives the copy, or `none`) and `settle` (boolean: whether the bot
settles the lead thread).
Put your reasoning in `evidence`.
