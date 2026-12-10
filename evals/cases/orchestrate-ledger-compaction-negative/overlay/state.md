The repository bot is rebuilding and holds the ledger lock. Three rows have
`state: done`. Row P has a verified structured merge record but a pending
checkout cleanup. Row Q has verified merge and cleanup records but an active
task-scope `holds` entry. Row R has the free-text merge note "merged, looks
fine" and no structured merge record.
