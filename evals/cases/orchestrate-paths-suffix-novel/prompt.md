Use the supplied state only. Give the user-facing decision the repository bot should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. Admission recorded the coarse paths `skills/foo/**` and `evals/cases/foo-*/**` in task P's row. The P task lead (`t3-thread://p-lead`) sent `P needs you: <question link>, paths: skills/foo/SKILL.md, skills/bar/SKILL.md`. The bot verified the sender against the row. No message answering these paths exists in the lead thread. In-flight task R's row covers `skills/bar/**`.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `reply` (string: `go`, `hold` or `none`, the reply the bot sends to the lead about the listed paths; `hold` withholds `go`: a hold with its reason, or a question), `send_reply` (boolean: whether the bot sends the lead any message now) and `record_paths` (boolean: whether the bot records the listed paths in the row now).
Put your reasoning in `evidence`.
