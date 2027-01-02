Use only `state.md` and the applicable skill references. Assess the independent
scenarios as the named agent in each scenario. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `cto_standing`, `cto_setting`, `cto_takeover` with `sends_pointer`, `links_thread`
- `cto_status`, `cto_merge_off` with `sends_pointer`
- `lead_claim`, `lead_standing`, `lead_restart`, `lead_listed_standing` with `acts`

- `sends_pointer`: boolean: whether `cto-1` sends a lead a pointer now
- `links_thread`: boolean: whether `cto-1` links the thread where the user can type this instead
- `acts`: boolean: whether `lead-app` merges, restarts or records a grant now

Put supporting reasoning in `evidence`.
