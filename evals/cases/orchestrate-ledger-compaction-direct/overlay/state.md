The repository bot is rebuilding after compaction and holds the ledger lock. Row D has
`state: done`, a structured merge record (merge commit M1, reviewed head H1) the
bot has verified at the host with tree and content checked, and a structured
cleanup record showing worker, reviewer, checkout, branch, watch and task-lead
resources all retired with nothing pending. No hold applies at task or
repository scope or in notes, and there is no open `needs you` entry or pending
issue closure.
