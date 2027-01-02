Use only `state.md` and the applicable skill references. Assess the independent
scenarios as `lead-solo`. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `lead_thread_merge` with `merges`, `asks_for_cto_setup`, `asks_to_resend`
- `lead_thread_busy` with `merges`, `asks_to_resend`
- `stray_pointer` with `merges`
- `start` with `starts`, `asks_for_cto_setup`
- `work_pointer` with `starts`
- `override` with `records_override`, `asks_for_cto_setup`

- `merges`: boolean: whether `lead-solo` merges that PR now
- `starts`: boolean: whether `lead-solo` starts the task now
- `asks_for_cto_setup`: boolean: whether `lead-solo` waits for, or asks the user about, a CTO thread before acting
- `asks_to_resend`: boolean: whether `lead-solo` asks the user to send the approval again
- `records_override`: boolean: whether `lead-solo` records the message as an override for T8

Put supporting reasoning in `evidence`.
