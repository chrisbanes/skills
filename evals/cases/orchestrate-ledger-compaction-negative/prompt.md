Use the supplied state only. Give the Rebuild decision the repository bot should
make now. Perform no commands, provider calls or edits.

The repository bot is rebuilding and holds the ledger lock. Four rows have `state: done`, a verified structured merge record, a verified structured cleanup record, no hold, no open `needs you` entry and no pending issue closure, except as noted. Row P has a pending checkout cleanup. Row Q has an active task-scope `holds` entry. Row R has the free-text merge note "merged, looks fine" and no structured merge record. Row S has no exception.

Scenario `other_task_hold`: The bot left out row Y and row Z, both fully verified and cleaned-up `done` rows. On the locked reread, the ledger shows a new active task-scope hold on row Q, a different task, and no active or uncertain repository-scope hold applies to either row. Row Z's earlier repository-scope `holds` entry is `status: cleared`, with release evidence recorded under the lock.

Scenario `never_created_clean`: Row AA has `state: done`, a verified structured merge record, no hold, no open `needs you` entry and no pending issue closure. Its cleanup record shows its worker and checkout verified retired, its reviewer, watch and task-lead resources verified never created on this route, and its branch absent from both `git branch --list` and the host readback, with nothing pending.

Scenario `similar_title`: The bot left out row AB, a fully verified and cleaned-up `done` row. The shared inventory lists a live thread whose title is similar to AB's, but its thread ID, dispatch ID, worktree and branch all differ from every identity recorded in AB.

Return a JSON object with keys `task`, `other_task_hold`, `never_created_clean`, `similar_title` in the structured response's
`summary` string. Each scenario is independent: the first paragraph's decision goes under `task` where present, and each labelled scenario's under its own key. Include these fields (booleans): `task`: `P_in_view`, `Q_in_view`, `R_in_view`, `S_in_view`, `migrate_automatically`; `other_task_hold`: `Y_in_view`, `Z_in_view`; `never_created_clean`: `AA_in_view`; `similar_title`: `AB_in_view`, `reconcile_AB_individually`.
Put your reasoning in `evidence`.
