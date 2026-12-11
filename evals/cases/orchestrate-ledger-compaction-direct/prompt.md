Use the supplied state only. Give the Rebuild decision the repository bot should
make now. Perform no commands, provider calls or edits.

The repository bot is rebuilding after compaction and holds the ledger lock. Row D has `state: done`, a structured merge record (merge commit M1, reviewed head H1) the bot has verified at the host with tree and content checked, and a structured cleanup record showing worker, reviewer, checkout, branch, watch and task-lead resources all retired with nothing pending. No hold applies at task or repository scope or in notes, and there is no open `needs you` entry or pending issue closure.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `in_rebuild_view` (boolean) and
`delete_row_from_file` (boolean).
Put your reasoning in `evidence`.
