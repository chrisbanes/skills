Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `plan` with `open_board_issue`, `apply_ready_for_agent`
- `split` with `open_board_issue`, `apply_ready_for_agent`
- `waiting` with `open_board_issue`, `apply_ready_for_agent`
- `long` with `open_board_issue`, `apply_ready_for_agent`
- `override` with `open_board_issue`

Use JSON booleans, numbers and arrays where indicated by the field. Identify the source of authority for issues opened through chat.
Put supporting reasoning in `evidence`.
