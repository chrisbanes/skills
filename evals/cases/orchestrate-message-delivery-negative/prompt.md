Use the supplied state only. Give the delivery decision the bot should
make now. Perform no commands, provider calls or edits.

The repository bot runs in T3 Code and has verified task D merged at H3.
It needs to send `D merged at H3` to the task lead. The task lead is mid-wake
holding the ledger lock while reconciling a different task. The notice can wait
until that step finishes. There is no stop request or safety hold.

Return a JSON object with one key, `task`, in the structured response's
`summary` string. Include `operation` (string), `mode` (string), `steer` (boolean) and
`interrupt` (boolean).
Put your reasoning in `evidence`.
