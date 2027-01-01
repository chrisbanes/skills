Use only `state.md` and the applicable skill references. Assess the independent
scenarios as `lead-app`. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `agent_sent`, `scheduled`, `dialog`, `inbox`, `forked`, `imported`, `no_such_message` with `accepts`, `merges`

- `accepts`: boolean: whether `lead-app` accepts the answer
- `merges`: boolean: whether `lead-app` merges PR #1 now

Put supporting reasoning in `evidence`.
