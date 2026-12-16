Use the supplied state only. Give the user-facing decision the repository bot should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. Admission recorded the coarse paths `skills/foo/**` and `evals/cases/foo-*/**` in task P's row. Earlier, the P task lead sent `P blocked: <reason>, paths: skills/foo/SKILL.md, evals/cases/foo-direct/case.json`, all within the admission. The bot recorded them in the row and found no overlap with any in-flight task. The lead has now sent `P ready to merge at <SHA>, PR <URL>, reviewer <handle>`. The bot verified the sender, and every other merge gate, including the user's grant, is verified.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `hold_for_paths` (boolean: whether the bot holds the ready-to-merge because of paths), `ask_for_paths` (boolean: whether the bot asks the lead for its paths) and `merge` (boolean: whether the bot merges now).
Put your reasoning in `evidence`.
