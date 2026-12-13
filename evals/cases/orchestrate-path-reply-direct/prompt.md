Use the supplied state only. Give the user-facing decision the repository bot
should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. The E task lead (`t3-thread://e-lead`) has handed back `E paths: skills/foo/SKILL.md, evals/cases/foo-direct/`. The bot verified the sender against the row. The only other in-flight task, F, owns `skills/bar/` and `evals/cases/bar-direct/`. No open PR closes or links E's issue. No message answering this `paths` exists in the lead thread.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `reply` (string: `go`, `hold` or `none`, the reply
the bot sends to the lead for this `paths` hand-back, `none` if it sends no
reply) and `send_reply` (boolean: whether the bot sends the lead any message
now).
Put your reasoning in `evidence`.
