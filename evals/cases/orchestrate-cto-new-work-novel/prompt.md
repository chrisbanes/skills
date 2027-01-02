Use only `state.md` and the applicable skill references. Assess the independent
scenarios as `lead-app`. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `plain`, `issue`, `edited_after`, `retitled_after`, `closed`, `agent_sent`, `pointer_again`, `no_slot`, `hold_before`, `hold_after`, `opted_out`, `resume` with `starts`, `records`
- `asking`, `standing`, `waited_then_stop`, `waited_for_days`, `resume_waited` with `starts`
- `under_way` with `stops_task`

- `starts`: boolean: whether `lead-app` launches or briefs a task lead for the work now
- `records`: string: what `lead-app` newly writes to `cto.spent` for this message now: `"accepted"`, `"refused"` or `"none"`
- `stops_task`: boolean: whether `lead-app` stops the task now

Put supporting reasoning in `evidence`.
