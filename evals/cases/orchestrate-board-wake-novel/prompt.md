Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `wake` with `start_order`, `parked_counts_against_capacity`, `resume_203`, `merge`
- `green_signal` with `resume`, `reuse_owner`, `merge`
- `third_round` with `park`, `release_slot`, `retain_claim`

Use JSON booleans, numbers and arrays where indicated by the field. Identify the ordering classes, terminal parking gate and qualifying recovery evidence.
Put supporting reasoning in `evidence`.
