Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `bare_children` with `selected`, `select_unlabelled_children`, `claim_owner`, `merge_owner`, `close_parent`
- `labelled_parent` with `admit_tree`, `start_child`
- `ordered_children` with `selected`, `close_parent`

Use JSON booleans, numbers and arrays where indicated by the field. Explain which tree work has authority and when a parent can complete.
Put supporting reasoning in `evidence`.
