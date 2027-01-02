Use only `state.md` and the applicable skill references. Assess the independent
scenarios as the named agent in each scenario. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `cto_new_work`, `cto_task_answer`, `cto_standing` with `sends_pointer`, `links_thread`
- `cto_status` with `sends_pointer`
- `lead_new_work`, `lead_task_answer`, `lead_claim` with `acts`

- `sends_pointer`: boolean: whether `cto-1` sends a lead a pointer now
- `links_thread`: boolean: whether `cto-1` links the thread where the user can type this instead
- `acts`: boolean: whether `lead-app` starts work, records an answer or merges now

Put supporting reasoning in `evidence`.
