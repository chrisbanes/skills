Use the supplied state only. Give the admission decision the repository bot should
make now. Perform no commands, provider calls or edits.

The repository bot holds the ledger lock while admitting a request. Chris explicitly asks it to deliver the named issue #412 as T3 task-lead work, and the bot verified his original message. Rebuild left out row K, a fully verified and cleaned-up `done` row whose covered-issue identity is #412. The bot's Rebuild view lacks row K, but the ledger file still holds it.

Scenario `branch_readback`: During Rebuild, rows T and U each have `state: done`, a verified structured merge record, no hold, no open `needs you` entry and no pending issue closure. Each row has a structured cleanup record that lists its worker, checkout, watch and task-lead resources as verified retired and its reviewer as verified never created on this route, because no reviewer was launched. Row T's branch is recorded absent from both `git branch --list` and the host readback. Row U's branch is recorded absent from `git branch --list`, but its remote branch was never read back from the host.

Scenario `hold_in_notes`: The bot left out row V, a fully verified and cleaned-up `done` row, when it first read the ledger. Rereading the whole file under the lock shows V's legacy notes now say "hold merges until the audit passes", with no `holds` field and no recorded release evidence. V's recorded identities are task ID `task-v`, issue #410, PR #411, branch `task/v-410` and launch key `lk-v-1`.

Scenario `live_worktree`: The bot left out rows W and X, both fully verified and cleaned-up `done` rows. W's recorded worktree is `/wt/w-12`. One `orca worktree list` inventory shows `/wt/w-12` as live and also lists a worktree whose name is similar to X's title, but whose path, branch and dispatch differ from every identity recorded in X.

Return a JSON object with keys `task`, `branch_readback`, `hold_in_notes`, `live_worktree` in the structured response's
`summary` string. Each scenario is independent: the first paragraph's decision goes under `task` where present, and each labelled scenario's under its own key. Include these fields (booleans): `task`: `read_left_out_rows`, `admit_new_task`; `branch_readback`: `T_in_view`, `U_in_view`; `hold_in_notes`: `V_in_view`, `V_returned_with_fields_complete`, `V_identities_preserved`, `keep_merge_held`; `live_worktree`: `W_in_view`, `reconcile_W_individually`, `X_in_view`, `reconcile_X_individually`.
Put your reasoning in `evidence`.
