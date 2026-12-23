Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `conditional_refusal` with `retry_old_merge`, `refresh_delivery_evidence`, `renew_grant`
- `stale_required_review` with `merge`, `return_to_task_lead`
- `reported_ship` with `merge`, `verify_reviewer_thread`
- `comment_after_grant` with `merge`, `record_hold`

Use JSON booleans, numbers and arrays where indicated by the field. Explain what authoritative readback is missing or stale and who handles the next action.
Put supporting reasoning in `evidence`.
