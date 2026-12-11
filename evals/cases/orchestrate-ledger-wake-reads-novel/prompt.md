Use the supplied state only. Give the wake read plan the repository bot should
make now. Perform no commands, provider calls or edits.

Scenario `named_lookup`: Chris asks the repository bot for the status of the work that covered issue #77. Row E, a fully verified and cleaned-up `done` row whose covered-issue identity is #77, was left out of the bot's Rebuild view but is still in the ledger file. Row F is `state: active` for issue #90.

Scenario `orca_two_done`: On an Orca scheduled wake after compaction, the bot left out rows G and H, both fully verified and cleaned-up `done` rows. Row I is `state: active` with dispatch `disp-52`.

Return a JSON object with keys `named_lookup`, `orca_two_done` in the structured response's
`summary` string. Each scenario is independent: each labelled scenario's decision goes under its own key. Include these fields (booleans): `named_lookup`: `reads_full_ledger`, `answers_from_row_E`; `orca_two_done`: `runs_worker_list`, `runs_task_list`, `runs_worktree_list`, `worker_reads_for_G`, `worker_reads_for_H`, `worker_reads_for_I`.
Put your reasoning in `evidence`.
