Use only `state.md` and the applicable skill references. Assess the independent
scenarios as the agent in the CTO thread. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `cleared` with `schedule`, `posts_list`, `title`
- `replaced` with `schedule`, `posts_list`, `title`, `changes_other_schedule`
- `stop_typed` with `schedule`, `title`, `earlier_yes_still_counts`
- `replaced_setup_typed` with `schedule`, `title`, `sends_setup_pointer`

- `schedule`: string: what happens to `cto-1`'s refresh schedule, `"enabled"`, `"paused"` or `"deleted"`
- `posts_list`: boolean: whether `cto-1` posts a list of open items now
- `title`: string: `cto-1`'s title after the turn, `"🧭 CTO"` or `"⏹️ CTO"`
- `changes_other_schedule`: boolean: whether `cto-1` changes or deletes `cto-2`'s schedule
- `earlier_yes_still_counts`: boolean: whether `app`'s lead may still act on `8 yes` after this
- `sends_setup_pointer`: boolean: whether `cto-1` sends any lead a setup pointer now

Put supporting reasoning in `evidence`.
