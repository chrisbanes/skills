Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `fill` with `start_order`, `overlap_hold`, `merge_in_fill`

Use JSON booleans, numbers and arrays where indicated by the field. Explain which gate holds the waiting row and why the fill does not merge.
Put supporting reasoning in `evidence`.
