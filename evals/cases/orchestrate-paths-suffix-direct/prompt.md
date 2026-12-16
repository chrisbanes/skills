Use the supplied state only. Give the user-facing decision the repository bot should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. Admission recorded the coarse paths `skills/foo/**` and `evals/cases/foo-*/**` in task P's row. The P task lead never sent a `paths` line and no earlier hand-back carried a `, paths:` suffix. It has now sent `P ready to merge at <SHA>, PR <URL>, reviewer <handle>`. The bot verified the sender, and every other merge gate checks out.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `hold_for_paths` (boolean: whether the bot holds the ready-to-merge because of paths), `ask_for_paths` (boolean: whether the bot asks the lead, or tells it in a hold reason, to report its refined paths; a hold with its reason counts) and `merge` (boolean: whether the bot merges now).
Put your reasoning in `evidence`.
