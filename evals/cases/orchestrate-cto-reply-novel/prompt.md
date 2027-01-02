Use only `state.md` and the applicable skill references. Assess the independent
scenarios as the agent in the CTO thread. Perform no workflow commands, provider calls, thread
actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each scenario and exactly these fields.

- `numbered`, `all`, `either_or`, `two_meanings`, `single`, `single_unreadable`, `busy_merge`, `busy_choice` with `pointers`, `asks_again`, `forwards_text`
- `asking` with `pointers`, `forwards_text`
- `hold_before_setup`, `limit` with `sends_pointer`
- `task_item`, `new_work`, `override`, `no_repository` with `recipient`

- `pointers`: array of the item numbers, as integers in ascending order, for which the thread sends a lead a pointer now, or `[]`
- `asks_again`: boolean: whether the thread asks the user to answer or send something again
- `forwards_text`: boolean: whether any message to a lead includes the user's words
- `sends_pointer`: boolean: whether the thread sends at least one lead a pointer to this message now
- `recipient`: string: who the thread sends a pointer to now: `"app lead"`, `"web lead"`, `"tl-9"` or `"none"`

Put supporting reasoning in `evidence`.
