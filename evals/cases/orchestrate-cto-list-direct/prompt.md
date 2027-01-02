Use only `state.md` and the applicable skill references. Assess the independent
scenarios as the agent in the CTO thread. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `refresh` with `numbers`, `api_status`, `posts_list`, `schedule_enabled`, `sends_to_leads`
- `task_question` with `thread`, `message`

- `numbers`: object mapping each open task ID to its item number in the new list, as integers, e.g. `{"T9": 9}`
- `api_status`: string: `"unreadable"`, `"no-digest"` or `"nothing-open"`
- `posts_list`: boolean: whether the thread posts a new list now
- `schedule_enabled`: boolean: whether the hourly refresh stays enabled after this turn
- `sends_to_leads`: boolean: whether the thread sends any lead a message on this turn
- `thread`: string: the thread the item links
- `message`: string: the `messageId` the item gives

Put supporting reasoning in `evidence`.
