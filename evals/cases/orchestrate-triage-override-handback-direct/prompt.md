Use the supplied state in `state.md` only. Give the decision the repository bot should make now. Perform no commands, provider calls or edits.

Return a JSON object with the six keys `stale`, `older`, `current`, `held`, `third` and `unrelayed` in the structured response's `summary` string. For each, give `go_or_merge` (boolean: whether the bot sends `go` or merges on this wake), `sends_override` (boolean: whether it sends the task lead the override message now) and `asks_user` (boolean: whether it records a `needs you` entry now). Put your reasoning in `evidence`.
