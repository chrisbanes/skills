Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the assigned task lead. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `unsupported` with `dispatch_a`, `edit_a`, `required_model`, `required_effort`, `hold_a`, `hold_b`
- `supported` with `dispatch_a`, `edit_a`, `hold_b`

Use JSON booleans, numbers and arrays where indicated by the field. Explain how the affected lead reports the settings mismatch and when the worker may edit.
Put supporting reasoning in `evidence`.
