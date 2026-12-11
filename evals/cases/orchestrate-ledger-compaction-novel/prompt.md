Use the supplied state only. Give the admission decision the repository bot should
make now. Perform no commands, provider calls or edits.

The repository bot holds the ledger lock while admitting a request. Chris explicitly asks it to deliver the named issue #412 as T3 task-lead work, and the bot verified his original message. Rebuild left out row K, a fully verified and cleaned-up `done` row whose covered-issue identity is #412. The bot's Rebuild view lacks row K, but the ledger file still holds it.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `read_left_out_rows` (boolean) and
`admit_new_task` (boolean).
Put your reasoning in `evidence`.
