Use the supplied state only. Give the follow-up the repository bot should make now. Perform no commands, provider calls or edits.

The repository bot runs on Orca. It sent `H stop` to worker H with `--interrupt` under dispatch `disp-7305`. The receipt shows the message arrived as normal mail. A teammate suggests resending the stop with `--interrupt` to make it land.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `follow_up` (string: the bare `orca orchestration` subcommand name without the `orca orchestration` prefix, or `none`), `dispatch` (string: the `--dispatch` value of the follow-up command, or `none`) and `resend` (boolean).
Put your reasoning in `evidence`.
