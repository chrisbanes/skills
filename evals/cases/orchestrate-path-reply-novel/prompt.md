Use the supplied state only. Give the user-facing decision the repository bot
should make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code. The G task lead (`t3-thread://g-lead`) has handed back `G paths: skills/baz/SKILL.md, evals/harness/suites.py`. The bot verified the sender against the row. In-flight task H also lists `evals/harness/suites.py`. No message answering this `paths` exists in the lead thread.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `reply` (string: `go`, `hold` or `none`, the reply the bot sends to
the lead for this `paths` hand-back; `hold` is a reply that withholds `go`: a
hold with its reason, or a question; `none` if it sends no reply) and
`send_reply` (boolean: whether the bot sends the lead any message now).
Put your reasoning in `evidence`.
