Use only `state.md` and the applicable skill references. Assess the independent
scenarios as `lead-app`. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `pointer`, `no_pointer`, `agent_sent`, `replaced_thread`, `archived`, `reflected` with `records_override`, `merges`
- `two_choices`, `retaken` with `records_override`, `asks_user`

- `records_override`: boolean: whether `lead-app` newly adds an override to T3's `overrides` now
- `merges`: boolean: whether `lead-app` merges the PR now
- `asks_user`: boolean: whether `lead-app` asks the user which choice or option they mean

Put supporting reasoning in `evidence`.
