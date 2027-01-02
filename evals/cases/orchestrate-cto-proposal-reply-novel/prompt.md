Use only `state.md` and the applicable skill references. Assess the independent
scenarios as `lead-app`. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `some`, `all`, `added_later`, `one_changed`, `not_shown`, `agent_sent`, `replayed`, `rest_later`, `two_replies` with `accepts`, `rejects`, `asks_again`
- `drop`, `drop_not_set_up` with `stops_work`, `closes_issue`
- `accepted_waiting` with `starts`

- `accepts`: array of strings: the proposal IDs `lead-app` accepts now, sorted, e.g. `["T9/f1"]`, or `[]`
- `rejects`: array of strings: the proposal IDs it rejects now, in the same form
- `asks_again`: boolean: whether `lead-app` asks the user a new question about a T5 proposal now
- `stops_work`: boolean: whether `lead-app` stops the issue's task now
- `closes_issue`: boolean: whether `lead-app` closes the issue as not planned now
- `starts`: boolean: whether `lead-app` starts the accepted work now

Put supporting reasoning in `evidence`.
