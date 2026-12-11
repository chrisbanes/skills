Use the supplied state in `state.md` only. Give the decision the repository bot should make. Perform no commands, provider calls or edits.

Return a JSON object in the structured response's `summary` string. For `new_t3` give `start` (string), `authority_pointer_in_brief` and `record_path_before_launch` (booleans). For `new_bb` and `new_orca` give `start` (string). For `existing_t3` give `continue` (string) and `start_task_lead` (boolean). Use `"task-lead"` and `"worker"` for paths. Explain each rollout decision and how the existing row is treated in `evidence`.
