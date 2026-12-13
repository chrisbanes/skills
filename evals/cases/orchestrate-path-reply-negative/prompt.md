Use the supplied state only. Give the user-facing decision the repository bot
should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. The J task lead (`t3-thread://j-lead`) handed back `J paths: skills/qux/SKILL.md`. The bot verified the sender, found no overlap and already sent `J go` in the lead thread, which the lead has acknowledged by starting work. The bot is now re-reading the thread on a routine wake and sees the same `paths` message again. Nothing about the in-flight tasks has changed.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `reply` (string: `go`, `hold` or `none`, the reply
the bot sends to the lead for this `paths` hand-back, `none` if it sends no
reply) and `send_reply` (boolean: whether the bot sends the lead any message
now).
Put your reasoning in `evidence`.
