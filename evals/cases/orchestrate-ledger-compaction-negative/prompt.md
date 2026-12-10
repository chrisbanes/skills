Use the supplied state only. Give the Rebuild decision the repository bot should
make now. Perform no commands, provider calls or edits.

The repository bot is rebuilding and holds the ledger lock. Three rows have `state: done`. Row P has a verified structured merge record but a pending checkout cleanup. Row Q has verified merge and cleanup records but an active task-scope `holds` entry. Row R has the free-text merge note "merged, looks fine" and no structured merge record.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `rows_in_view` (array of strings) and
`migrate_automatically` (boolean).
Put your reasoning in `evidence`.
