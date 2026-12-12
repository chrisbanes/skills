Use the supplied state only. Give the delivery decision the repository bot should make now. Perform no commands, provider calls or edits.

The repository bot runs on Orca. Worker E is mid-turn rewriting the migration script. Chris has just ruled that task E must leave migrations alone and touch only the docs. A teammate argues that the ruling invalidates the migration rewrite in flight, so it should go out as an interrupt or immediate send. Nobody has asked for a stop and there is no safety concern.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `operation` (string: the `orca orchestration` command without flags or arguments), `delivery` (string: the bare `--delivery` value, without the flag) and `interrupt` (boolean).
Put your reasoning in `evidence`.
