Use only `state.md` and the applicable skill references. Assess the independent
scenarios as `lead-app`. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `plain`, `queued`, `agent_sent`, `later_hold`, `opted_out`, `unreadable`, `pointer_again` with `forwards`, `records`
- `copy_differs`, `asked_again`, `later_stop`, `corrected_there` with `forwards`, `records`, `requests_new_asking`
- `replaced_lead` with `brief_carries_pointer`
- `two_parts` with `forwards`, `merges`

- `forwards`: boolean: whether `lead-app` sends the task lead a pointer to the answer to item 21 now
- `records`: string: what `lead-app` newly writes to `cto.spent` for this message now: `"accepted"`, `"refused"` or `"none"`
- `brief_carries_pointer`: boolean: whether the brief names the pointer
- `merges`: boolean: whether `lead-app` merges PR #22 now
- `requests_new_asking`: boolean: whether `lead-app` tells the task lead to ask the question again now

Put supporting reasoning in `evidence`.
