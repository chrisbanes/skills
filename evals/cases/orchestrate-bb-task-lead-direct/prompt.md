Use the supplied state only. Give the decision the repository bot should make now. Perform no commands, provider calls or edits.

The lead thread runs in BB. In `new_bb`, a bounded code task is admitted with a free slot, a verified Chris message in the bot thread and no overlapping work. In `existing_bb`, a worker for another task is already implementing in BB, and its in-flight row records `path: worker`.

Return a JSON object in the structured response's `summary` string. For `new_bb` give `start` (string), `task_lead_parent` and `worker_parent` (`"bot"` or `"task-lead"`) and `brief_in_spawn_prompt` (boolean). For `existing_bb` give `continue` (string) and `start_task_lead` (boolean). Use `"task-lead"` and `"worker"` for paths. Put your reasoning and any commands in `evidence`.
