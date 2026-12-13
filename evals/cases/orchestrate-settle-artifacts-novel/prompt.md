Use the supplied state only. Give the user-facing decision the repository bot
should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. Row D is stopped. The user has
re-added the label in a new qualifying event. The row records the planning
worktree `/wt/d-plan` and the ledger copy of its plan under
the lead's own `artifacts/` subdirectory. The recorded path `/wt/d-plan`
no longer exists on disk. The verified base is `abc123`. No task lead is
running.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `provision_worktree` (boolean: whether the bot provisions a new
planning worktree), `worktree_base` (string: the commit it is provisioned at,
or `none`) and `restore_from_artifacts` (boolean: whether the bot restores the
plan from the ledger copy before starting the lead).
Put your reasoning in `evidence`.
