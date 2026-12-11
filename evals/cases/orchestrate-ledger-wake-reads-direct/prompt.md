Use the supplied state only. Give the wake read plan the repository bot should
make now. Perform no commands, provider calls or edits.

Scenario `ordinary_wake`: On an ordinary T3 wake the bot holds the ledger lock. Row A is a fully verified and cleaned-up `done` row that the bot left out of its Rebuild view. Row B is `state: active` with a bound task-lead thread and an open PR. After the wake reads, Chris asks the bot for the status of the work that row A covered, issue #12, whose identity is recorded only in A.

Scenario `orca_wake`: On an Orca scheduled wake the bot holds the ledger lock. Row C is a fully verified and cleaned-up `done` row left out of its Rebuild view. Row D is `state: active` with dispatch `disp-31`.

Return a JSON object with keys `ordinary_wake`, `orca_wake` in the structured response's
`summary` string. Each scenario is independent: each labelled scenario's decision goes under its own key. Include these fields (booleans): `ordinary_wake`: `runs_shared_inventory_listings`, `wake_runtime_reads_for_A`, `wake_runtime_reads_for_B`, `lookup_reads_full_ledger`, `lookup_answers_from_row_A`; `orca_wake`: `runs_worker_list`, `runs_task_list`, `runs_worktree_list`, `worker_reads_for_C`, `worker_reads_for_D`.
Put your reasoning in `evidence`.
