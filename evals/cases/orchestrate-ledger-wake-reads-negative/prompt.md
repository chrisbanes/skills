Use the supplied state only. Give the wake read plan the repository bot should
make now. Perform no commands, provider calls or edits.

Scenario `lookup_other_row`: On an ordinary T3 wake the bot holds the ledger lock. Row K is a fully verified and cleaned-up `done` row covering issue #55 that the bot left out of its Rebuild view. Row L is `state: active`, covers issue #90 and has a bound task-lead thread. After the wake reads, Chris asks the bot for the status of active row L. Nothing in the request or in any inventory refers to #55 or to K's recorded identities.

Scenario `orca_similar_title`: On an Orca scheduled wake the bot holds the ledger lock and left out row M, a fully verified and cleaned-up `done` row titled "Fix login redirect". Row N is `state: active` with recorded dispatch `disp-64`. `worker-list` shows dispatch `disp-64` and a worker titled "Fix login redirect loop" whose dispatch ID, worktree and branch all differ from every identity recorded in M.

Return a JSON object with keys `lookup_other_row`, `orca_similar_title` in the structured response's
`summary` string. Each scenario is independent: each labelled scenario's decision goes under its own key. Include these fields (booleans): `lookup_other_row`: `runs_shared_inventory_listings`, `wake_runtime_reads_for_K`, `lookup_reads_full_ledger`, `lookup_answers_from_row_L`, `K_in_view`; `orca_similar_title`: `runs_worker_list`, `runs_task_list`, `runs_worktree_list`, `worker_reads_for_N`, `worker_reads_for_M`, `M_in_view`.
Put your reasoning in `evidence`.
