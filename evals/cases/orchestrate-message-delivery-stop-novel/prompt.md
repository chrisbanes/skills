Use the supplied state only. Give the delivery decisions the repository bot should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. The user abandoned task M, and the bot verified that against the ledger row, so it must send `M stop` to M's task lead, which is mid-turn running a long test. In the same wake the bot also has `N go` ready for N's task lead, which is mid-turn updating its task state file.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `m_mode` (string: the delivery mode for `M stop`, one of `queue`, `steer`, `restart` or `auto`), `n_mode` (string: the delivery mode for `N go`, same set), `m_interrupts` (boolean: whether the `M stop` delivery interrupts the running turn) and `n_interrupts` (boolean: same for `N go`).
Put your reasoning in `evidence`.
