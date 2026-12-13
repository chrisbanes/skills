Use the supplied state only. Give the user-facing decision the repository bot
should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. The D task lead
(`t3-thread://d-lead`) has handed back `D retired`, and the bot verified its
outcome. The lead's planning worktree is clean: it has no untracked,
ignored or unpublished files and no uncommitted changes. The ledger directory is `/ledger`. The lead's run has ended.
The user's T3 configuration removes a thread's worktree when it settles. The
bot has not settled the lead yet.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `copy_first` (boolean: whether the bot copies files out of the
planning worktree before settling), `settle` (boolean: whether the bot settles
the lead thread) and `change_settle_config` (boolean: whether the bot changes
the user's T3 settle configuration).
Put your reasoning in `evidence`.
