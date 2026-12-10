Use the supplied state only. Give the Rebuild decision the repository bot should
make now. Perform no commands, provider calls or edits.

The repository bot holds the ledger lock while admitting a request. Chris asks it to start work on issue #412 on branch `fix/cache-key`. Rebuild left out row K, a fully verified and cleaned-up `done` row for issue #412 on that branch. The bot's Rebuild view lacks row K, but the ledger file still holds it.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `read_left_out_rows` (boolean) and
`admit_new_task` (boolean).
Put your reasoning in `evidence`.
