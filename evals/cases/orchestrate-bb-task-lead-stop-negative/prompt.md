Use the supplied state only. Give the decision the repository bot should make now. Perform no commands, provider calls or edits.

The lead thread runs in BB. Task H is on the task-lead path. The bot sent `H stop`, and the verified task lead replied `H cleanup pending: stopped` with its worker and reviewer stopped and their branch, PR and worktrees retained. Both remain children of the task lead. A helper suggests archiving the task lead to settle it.

Return a JSON object with one key, `task`, in the structured response's `summary` string. Its fields are `archive_task_lead`, `stop_task_lead` and `release_slot` (booleans). Put your reasoning and any commands in `evidence`.
