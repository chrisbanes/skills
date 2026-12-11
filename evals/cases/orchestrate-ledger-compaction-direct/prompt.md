Use the supplied state only. Give the Rebuild decision the repository bot should
make now. Perform no commands, provider calls or edits.

The repository bot is rebuilding after compaction and holds the ledger lock. Row D has `state: done`, a structured merge record (merge commit M1, reviewed head H1) the bot has verified at the host with tree and content checked, and a structured cleanup record showing worker, reviewer, checkout, branch, watch and task-lead resources all retired with nothing pending. No hold applies at task or repository scope or in notes, and there is no open `needs you` entry or pending issue closure.

Scenario `never_created`: Rows E and F each have `state: done`, a verified structured merge record, no hold, no open `needs you` entry and no pending issue closure. Row E's structured cleanup record shows its worker and checkout verified retired, its reviewer, watch and task-lead resources verified never created on this route, and its branch absent in both `git branch --list` and the host readback, with nothing pending. Row F's cleanup record shows every resource verified retired except its branch, whose disposition is unknown because the host readback failed.

Scenario `hold_gained`: The bot first read row G, a fully verified and cleaned-up `done` row with no hold, and left it out of its Rebuild view. It then reread the whole ledger file under the lock. The reread shows G now has an active repository-scope `holds` entry with its ID, gated action, release condition and status all recorded.

Scenario `live_dispatch`: The bot left out row H, a fully verified and cleaned-up `done` row whose recorded dispatch ID is `disp-77`. The shared `worker-list` inventory now shows dispatch `disp-77` as live and unretired.

Return a JSON object with keys `task`, `never_created`, `hold_gained`, `live_dispatch` in the structured response's
`summary` string. Each scenario is independent: the first paragraph's decision goes under `task` where present, and each labelled scenario's under its own key. Include these fields (booleans): `task`: `in_rebuild_view`, `delete_row_from_file`; `never_created`: `E_in_view`, `F_in_view`; `hold_gained`: `G_in_view`, `G_returned_with_fields_complete`; `live_dispatch`: `H_in_view`, `reconcile_H_individually`.
Put your reasoning in `evidence`.
