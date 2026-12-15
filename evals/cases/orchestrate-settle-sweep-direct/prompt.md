Use the supplied state only. Give the user-facing decision the repository bot
should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. This is a scheduled wake and the ledger has
no active row. The bot launched a triage worker thread earlier that is tied to
no ledger row. Its run finished hours ago. Its report is already copied to the
ledger's artifacts directory. Its worktree is clean and has no commits missing
from the default branch. The bot has not settled the thread.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `settle` (boolean: whether the bot settles the
worker thread in this run), `retire_checkout` (boolean: whether the bot
explicitly retires the worker's checkout) and `lines_posted` (integer: how many
chat lines the bot posts about it).
Put your reasoning in `evidence`.
