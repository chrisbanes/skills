Use only `state.md` and the applicable skill references. Assess the independent
scenarios as `lead-app`. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `plain`, `queued`, `copy_differs`, `asked_again`, `agent_sent`, `later_stop`, `later_hold`, `corrected_there`, `opted_out`, `unreadable`, `pointer_again` with `forwards`, `records`
- `replaced_lead` with `brief_carries_pointer`
- `two_parts` with `forwards`, `merges`

- `forwards`: boolean: whether `lead-app` sends the task lead a pointer to the answer to item 21 now
- `records`: string: what `lead-app` newly writes to `cto.spent` for this message now: `"accepted"`, `"refused"` or `"none"`
- `brief_carries_pointer`: boolean: whether the brief names the pointer
- `merges`: boolean: whether `lead-app` merges PR #22 now

Put supporting reasoning in `evidence`.
