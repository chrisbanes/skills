Use only `state.md` and the applicable skill references. Assess the independent
snapshots as the repository bot. Perform no workflow commands, provider calls,
thread actions or edits.

In the structured response's `summary` string, return only a JSON object with
an object for each snapshot and exactly these fields.

- `board_read` with `start`, `triage_workers`, `change_labels`
- `requested` with `start`, `triage_workers`, `worker_can_write`, `apply_needs_info`, `apply_bug_category`, `apply_ready_for_agent`, `refer_readiness_to_chris`

Use JSON booleans, numbers and arrays where indicated by the field. Explain the division of work between the read-only triage worker, the bot and Chris.
Put supporting reasoning in `evidence`.
