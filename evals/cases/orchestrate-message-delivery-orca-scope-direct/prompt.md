Use the supplied state only. Give the delivery decision the repository bot should make now. Perform no commands, provider calls or edits.

The repository bot runs on Orca. Worker D is mid-turn and about to edit the public API. Chris has just ruled that task D may change only tests and explicitly excluded public API edits. The worker has yet to receive the ruling. There is no stop request or safety hold.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `operation` (string: the `orca orchestration` command without flags or arguments), `delivery` (string: the bare `--delivery` value, without the flag) and `interrupt` (boolean).
Put your reasoning in `evidence`.
