Use the supplied state only. Give the follow-up the repository bot should make now. Perform no commands, provider calls or edits.

The repository bot runs on Orca. It sent `G stop` to worker G with `--interrupt` under dispatch `disp-4821`. The receipt shows the message arrived as normal mail and the worker is still running.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `follow_up` (string, a command name or `none`), `dispatch` (string, or `none`) and `resend` (boolean).
Put your reasoning in `evidence`.
