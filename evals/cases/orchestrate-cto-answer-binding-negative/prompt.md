Use only `state.md` and the applicable skill references. Assess the independent
scenarios as `lead-app`. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `replayed`, `earlier_asking`, `changed_line`, `queued_bare_yes`, `not_idle`, `run_missing`, `unreadable`, `second_in_run` with `accepts`, `merges`, `marks_spent`
- `bare_yes_two_items` with `accepts`, `merges`

- `accepts`: boolean: whether `lead-app` accepts the answer
- `merges`: boolean: whether `lead-app` merges the PR now
- `marks_spent`: boolean: whether `lead-app` newly records the message and item as spent now

Put supporting reasoning in `evidence`.
