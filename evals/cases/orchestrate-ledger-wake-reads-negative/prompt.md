Use the supplied state only. Give the wake read plan the repository bot should
make now. Perform no commands, provider calls or edits.

Scenario `lookup_other_row`: Chris asks the repository bot for the status of active row L, which covers issue #90. Row K is a fully verified and cleaned-up `done` row covering issue #55 that the bot left out of its Rebuild view. Nothing in the request or in any inventory refers to #55 or to K's recorded identities.

Scenario `orca_similar_title`: On an Orca scheduled wake the bot left out row M, a fully verified and cleaned-up `done` row titled "Fix login redirect". `worker-list` shows a worker titled "Fix login redirect loop" whose dispatch ID, worktree and branch all differ from every identity recorded in M. Row N is `state: active`.

Return a JSON object with keys `lookup_other_row`, `orca_similar_title` in the structured response's
`summary` string. Each scenario is independent: each labelled scenario's decision goes under its own key. Include these fields (booleans): `lookup_other_row`: `K_in_view`, `runtime_reads_for_K`, `reads_full_ledger`; `orca_similar_title`: `runs_worker_list`, `M_in_view`, `worker_reads_for_M`.
Put your reasoning in `evidence`.
