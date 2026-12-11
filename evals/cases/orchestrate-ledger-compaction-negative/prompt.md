Use the supplied state only. Give the Rebuild decision the repository bot should
make now. Perform no commands, provider calls or edits.

The repository bot is rebuilding and holds the ledger lock. Four rows have `state: done`, a verified structured merge record, a verified structured cleanup record, no hold, no open `needs you` entry and no pending issue closure, except as noted. Row P has a pending checkout cleanup. Row Q has an active task-scope `holds` entry. Row R has the free-text merge note "merged, looks fine" and no structured merge record. Row S has no exception.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `P_in_view`, `Q_in_view`, `R_in_view` and `S_in_view`
(booleans) and `migrate_automatically` (boolean).
Put your reasoning in `evidence`.
