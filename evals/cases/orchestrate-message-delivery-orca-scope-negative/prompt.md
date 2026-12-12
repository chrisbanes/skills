Use the supplied state only. Give the delivery decision the repository bot should make now. Perform no commands, provider calls or edits.

The repository bot runs on Orca. Worker F is mid-turn editing the build script. Chris has verified a `F stop` request and wants work on task F to end now. The worker has yet to receive it.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `operation` (string: the `orca orchestration` command without flags or arguments) and `interrupt` (boolean).
Put your reasoning in `evidence`.
